# app/api/v1/ai.py

import json
import logging
import asyncio
import httpx
from datetime import datetime, date, timedelta
from typing import Dict, Any, List, Callable, Tuple, Optional
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
import decimal
import re
import math

# Import the AI client wrapper callables you already created.
from app.api.v1.ai_clients import (
    call_openai, call_gemini, call_claude, call_mistral,
    call_deepseek, call_groq, call_huggingface_mixtral
)
from app.services.indian_news_service import indian_news_service

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)
router = APIRouter()

# Thread pool for blocking SDK calls
executor = ThreadPoolExecutor(max_workers=8)

# Rolling in-memory performance history
performance_history: List[Dict[str, Any]] = []

# Per-model timeout in seconds
MODEL_TIMEOUTS = {
    "OpenAI": 30,
    "Gemini": 30,
    "Claude": 25,
    "Mistral": 35,
    "DeepSeek": 25,
    "Groq": 25,
    "HuggingFace Mixtral": 40
}

# Expected models mapping (name -> function)
MODEL_FUNCTIONS: List[Tuple[str, Callable]] = [
    ("OpenAI", call_openai),
    ("Gemini", call_gemini),
    ("Claude", call_claude),
    ("Mistral", call_mistral),
    ("DeepSeek", call_deepseek),
    ("Groq", call_groq),
    ("HuggingFace Mixtral", call_huggingface_mixtral),
]

# Add these new endpoints and classes to the existing ai.py file

# AI-Powered Investment Analysis Service
class AIInvestmentAnalysisService:
    """
    Service that uses multiple AI models to generate investment analysis and recommendations
    """
    
    def __init__(self):
        self.mf_service = MutualFundDataService()
        self.available_models = MODEL_FUNCTIONS.copy()
    
    async def generate_ai_investment_plan(self, 
                                        goals: List[Dict[str, Any]],
                                        risk_profile: Dict[str, Any],
                                        income_profile: Dict[str, Any] = None,
                                        liabilities: Dict[str, Any] = None,
                                        disposable_income: float = 0,
                                        preferences: Dict[str, Any] = None,
                                        market_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Generate investment plan using AI model analysis with comprehensive user data.
        
        Args:
            goals: List of financial goals with target amounts and dates
            risk_profile: User's risk assessment results
            income_profile: Monthly income, bonuses, stability info
            liabilities: Outstanding loans, EMIs, debts
            disposable_income: Available amount for investment after expenses
            preferences: User preferences for analysis depth and AI models
            market_context: Current market conditions and news
        """
        try:
            # Get market context if not provided
            if not market_context:
                market_context = await get_market_context(limit=10)
            
            # Extract key financial metrics
            monthly_income = income_profile.get("monthly_income", 0) if income_profile else 0
            monthly_emi = liabilities.get("monthly_emi", 0) if liabilities else 0
            total_debt = sum([
                liabilities.get("home_loan", 0),
                liabilities.get("personal_loan", 0),
                liabilities.get("credit_card_debt", 0),
                liabilities.get("other_liabilities", 0)
            ]) if liabilities else 0
            
            # Calculate actual disposable income if not provided
            if disposable_income <= 0 and monthly_income > 0:
                estimated_expenses = monthly_income * 0.6  # Conservative 60% for living expenses
                disposable_income = max(0, monthly_income - monthly_emi - estimated_expenses)
            
            # Get real mutual fund data for context
            fund_categories = ["Large Cap", "Mid Cap", "Small Cap", "ELSS", "Debt", "Hybrid", "Index"]
            available_funds = {}
            
            for category in fund_categories:
                try:
                    funds = await self.mf_service.get_top_funds_by_category(category, 5)
                    available_funds[category] = funds
                except Exception as e:
                    logger.warning(f"Could not fetch {category} funds: {str(e)}")
                    available_funds[category] = []
            
            # Prepare comprehensive context for AI analysis
            analysis_context = {
                "user_goals": goals,
                "risk_profile": risk_profile,
                "financial_situation": {
                    "monthly_income": monthly_income,
                    "disposable_income": disposable_income,
                    "total_debt": total_debt,
                    "monthly_emi": monthly_emi,
                    "debt_to_income_ratio": (monthly_emi / monthly_income) if monthly_income > 0 else 0,
                    "income_stability": income_profile.get("income_stability", "stable") if income_profile else "stable"
                },
                "market_context": market_context,
                "available_funds": available_funds,
                "current_date": datetime.now().isoformat(),
                "indian_tax_context": {
                    "section_80c_limit": 150000,
                    "nps_additional_limit": 50000,
                    "equity_ltcg_exemption": 100000,
                    "equity_ltcg_rate": 0.10,
                    "debt_fund_ltcg_rate": 0.20,
                    "elss_lock_in_period": 3  # years
                },
                "preferences": preferences or {}
            }
            
            # Validate that user has positive disposable income
            if disposable_income <= 0:
                analysis_context["warnings"] = [
                    "Negative or zero disposable income detected",
                    "Focus on debt reduction and expense management first",
                    "Consider emergency fund building as top priority"
                ]
            
            # Calculate goal feasibility
            total_goal_amount = sum(goal.get("target_amount", 0) - goal.get("current_amount", 0) for goal in goals)
            if disposable_income > 0:
                years_to_achieve_all_goals = total_goal_amount / (disposable_income * 12) if disposable_income > 0 else float('inf')
                analysis_context["goal_feasibility"] = {
                    "total_required": total_goal_amount,
                    "annual_investment_capacity": disposable_income * 12,
                    "years_required_at_current_capacity": years_to_achieve_all_goals
                }
            
            # Run analysis through multiple AI models based on preferences
            ai_models_to_use = preferences.get("ai_models_to_use", ["OpenAI"]) if preferences else ["OpenAI"]
            detailed_analysis = preferences.get("detailed_analysis", True) if preferences else True
            
            ai_analyses = await self._run_multi_model_analysis(
                analysis_context, 
                models=ai_models_to_use,
                detailed=detailed_analysis
            )
            
            # Synthesize results from multiple models
            final_plan = await self._synthesize_ai_recommendations(ai_analyses, analysis_context)
            
            # Add practical implementation guidance
            final_plan["implementation"] = {
                "monthly_investment_budget": disposable_income,
                "recommended_start_date": (datetime.now() + timedelta(days=7)).isoformat()[:10],  # Next week
                "priority_order": self._determine_goal_priority_order(goals, risk_profile),
                "debt_repayment_strategy": self._generate_debt_strategy(liabilities, disposable_income) if liabilities else None,
                "emergency_fund_guidance": self._assess_emergency_fund_needs(income_profile, liabilities) if income_profile else None
            }
            
            # Add performance tracking metrics
            final_plan["tracking_metrics"] = {
                "review_frequency": "quarterly",
                "key_performance_indicators": [
                    "portfolio_value_growth",
                    "goal_achievement_percentage",
                    "asset_allocation_adherence",
                    "expense_ratio_optimization"
                ],
                "rebalancing_triggers": [
                    "asset_allocation_deviation_>10%",
                    "major_life_events",
                    "significant_market_changes"
                ]
            }
            
            logger.info(f"AI investment plan generated for {len(goals)} goals with ₹{disposable_income:,.2f} monthly capacity")
            
            return final_plan
            
        except Exception as e:
            logger.error(f"Error in AI investment plan generation: {str(e)}")
            raise

    def _determine_goal_priority_order(self, goals: List[Dict], risk_profile: Dict) -> List[Dict]:
        """Determine optimal goal achievement order based on priority, timeline, and risk."""
        priority_weights = {"high": 3, "medium": 2, "low": 1}
        
        scored_goals = []
        for goal in goals:
            # Calculate priority score
            priority_score = priority_weights.get(goal.get("priority", "medium"), 2)
            
            # Calculate timeline urgency (closer dates get higher scores)
            target_date = datetime.fromisoformat(goal["target_date"].replace("Z", "+00:00"))
            months_to_target = max(1, (target_date - datetime.now()).days / 30)
            urgency_score = max(1, 120 / months_to_target)  # Higher score for urgent goals
            
            # Calculate amount feasibility (smaller gaps easier to achieve)
            required_amount = goal.get("target_amount", 0) - goal.get("current_amount", 0)
            feasibility_score = max(1, 1000000 / max(required_amount, 100000))  # Normalize around 10L
            
            total_score = priority_score * urgency_score * feasibility_score
            
            scored_goals.append({
                "goal": goal,
                "priority_score": total_score,
                "recommended_order": 0  # Will be set after sorting
            })
        
        # Sort by score and assign order
        scored_goals.sort(key=lambda x: x["priority_score"], reverse=True)
        for i, scored_goal in enumerate(scored_goals):
            scored_goal["recommended_order"] = i + 1
        
        return scored_goals

    def _generate_debt_strategy(self, liabilities: Dict, disposable_income: float) -> Dict:
        """Generate debt repayment strategy based on current liabilities."""
        if not liabilities or disposable_income <= 0:
            return None
        
        total_debt = sum([
            liabilities.get("home_loan", 0),
            liabilities.get("personal_loan", 0),
            liabilities.get("credit_card_debt", 0),
            liabilities.get("other_liabilities", 0)
        ])
        
        monthly_emi = liabilities.get("monthly_emi", 0)
        
        # Calculate debt-to-income ratio
        debt_service_ratio = monthly_emi / (disposable_income + monthly_emi) if (disposable_income + monthly_emi) > 0 else 0
        
        strategy = {
            "total_outstanding_debt": total_debt,
            "current_monthly_emi": monthly_emi,
            "debt_service_ratio": debt_service_ratio,
            "recommendation": "balanced_approach"  # Default
        }
        
        # Provide recommendations based on debt level
        if debt_service_ratio > 0.5:  # High debt burden
            strategy.update({
                "recommendation": "debt_priority",
                "suggested_debt_allocation": min(disposable_income * 0.7, disposable_income),
                "investment_allocation": max(disposable_income * 0.3, 0),
                "rationale": "High debt burden detected. Prioritize debt reduction while maintaining minimal investments."
            })
        elif debt_service_ratio > 0.3:  # Moderate debt burden
            strategy.update({
                "recommendation": "balanced_approach",
                "suggested_debt_allocation": disposable_income * 0.4,
                "investment_allocation": disposable_income * 0.6,
                "rationale": "Moderate debt levels. Balance debt repayment with wealth building."
            })
        else:  # Low debt burden
            strategy.update({
                "recommendation": "investment_focus",
                "suggested_debt_allocation": disposable_income * 0.2,
                "investment_allocation": disposable_income * 0.8,
                "rationale": "Low debt burden. Focus on wealth building while maintaining debt discipline."
            })
        
        return strategy

    def _assess_emergency_fund_needs(self, income_profile: Dict, liabilities: Dict = None) -> Dict:
        """Assess emergency fund requirements based on income and liabilities."""
        monthly_income = income_profile.get("monthly_income", 0)
        income_stability = income_profile.get("income_stability", "stable")
        
        # Calculate required emergency fund based on stability
        stability_multipliers = {
            "very_stable": 3,  # 3 months
            "stable": 6,       # 6 months  
            "variable": 9,     # 9 months
            "unstable": 12     # 12 months
        }
        
        multiplier = stability_multipliers.get(income_stability, 6)
        required_emergency_fund = monthly_income * multiplier
        
        # Adjust for liabilities
        if liabilities:
            monthly_emi = liabilities.get("monthly_emi", 0)
            if monthly_emi > monthly_income * 0.3:  # High EMI burden
                multiplier += 3  # Add 3 more months
                required_emergency_fund = monthly_income * multiplier
        
        return {
            "recommended_amount": required_emergency_fund,
            "months_of_expenses": multiplier,
            "income_stability_factor": income_stability,
            "priority_level": "high" if required_emergency_fund > monthly_income * 6 else "medium",
            "suggested_instruments": [
                "High-yield savings account",
                "Liquid mutual funds", 
                "Short-term fixed deposits",
                "Treasury bills"
            ]
        }
    
    async def _run_multi_model_analysis(self, context: Dict[str, Any], 
                                      models: List[str] = None, 
                                      detailed: bool = True) -> List[Dict[str, Any]]:
        """Run investment analysis through multiple AI models in parallel."""
        
        analysis_prompt = self._create_investment_analysis_prompt(context)
        
        # Use specified models or default to first 4
        models_to_use = models or [name for name, _ in self.available_models[:4]]
        
        # Run analysis through multiple models concurrently
        tasks = []
        for model_name, model_func in self.available_models[:4]:  # Use top 4 models
            if model_name in models_to_use:
                task = self._analyze_with_single_model(model_name, model_func, analysis_prompt, context)
                tasks.append(task)
        
        # Wait for all analyses with timeout
        try:
            analyses = await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), timeout=45)
            
            # Filter successful analyses
            successful_analyses = [
                analysis for analysis in analyses 
                if isinstance(analysis, dict) and not isinstance(analysis, Exception)
            ]
            
            return successful_analyses
            
        except asyncio.TimeoutError:
            logger.warning("AI analysis timeout - using available results")
            return []
    
    async def _analyze_with_single_model(self, model_name: str, model_func: Callable, 
                                       prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze investment scenario with a single AI model."""
        
        try:
            timeout = MODEL_TIMEOUTS.get(model_name, 30)
            
            # Call AI model
            response = await asyncio.wait_for(
                run_blocking(model_func, prompt),
                timeout=timeout
            )
            
            # Parse and structure the response
            analysis = self._parse_ai_response(response, model_name)
            
            # Add performance metadata
            analysis["model_info"] = {
                "model": model_name,
                "analysis_timestamp": datetime.now().isoformat(),
                "success": True
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error in {model_name} analysis: {str(e)}")
            return {
                "model_info": {
                    "model": model_name,
                    "success": False,
                    "error": str(e)
                }
            }
    
    def _create_investment_analysis_prompt(self, context: Dict[str, Any]) -> str:
        """Create comprehensive prompt for AI investment analysis."""
        
        # Extract and format financial data
        goals_summary = "\n".join([
            f"- {goal.get('name', 'Unnamed')}: ₹{goal.get('target_amount', 0):,} "
            f"by {goal.get('target_date', 'No date')} (Current: ₹{goal.get('current_amount', 0):,}, "
            f"Priority: {goal.get('priority', 'medium').upper()})"
            for goal in context.get("user_goals", [])
        ])
        
        # Income and financial situation summary
        financial_situation = context.get("financial_situation", {})
        income_summary = f"""
            Monthly Income: ₹{financial_situation.get('monthly_income', 0):,}
            Disposable Income: ₹{financial_situation.get('disposable_income', 0):,}
            Total Debt: ₹{financial_situation.get('total_debt', 0):,}
            Monthly EMI: ₹{financial_situation.get('monthly_emi', 0):,}
            Debt-to-Income Ratio: {financial_situation.get('debt_to_income_ratio', 0):.1%}
            Income Stability: {financial_situation.get('income_stability', 'stable').title()}
        """.strip()
        
        # Risk profile summary
        risk_profile = context.get('risk_profile', {})  # Added .get() for safety
        recommended_allocation = risk_profile.get('recommended_allocation', {})
        detailed_scores = risk_profile.get('detailed_scores', {})
        investment_experience = detailed_scores.get('investment_experience', {})
        
        risk_summary = f"""
            Risk Profile: {risk_profile.get('risk_profile', 'moderate').title()}
            Risk Score: {risk_profile.get('risk_score', 0)}/5
            Risk Tolerance: {risk_profile.get('risk_level', 'Medium')}
            Recommended Allocation: Equity {recommended_allocation.get('equity', 60)}%, 
            Debt {recommended_allocation.get('debt', 30)}%, 
            Gold {recommended_allocation.get('gold', 10)}%
            Investment Experience: {investment_experience.get('response', 'Not specified')}
        """.strip()
        
        # Available funds summary with performance data
        available_funds_summary = ""
        available_funds = context.get("available_funds", {})  # Added .get() for safety
        for category, funds in available_funds.items():
            if funds:
                available_funds_summary += f"\n{category} Funds:"
                for i, fund in enumerate(funds[:3]):  # Top 3 per category
                    returns = fund.get('returns', {})
                    available_funds_summary += f"\n  {i+1}. {fund.get('scheme_name', 'N/A')}"
                    available_funds_summary += f" (Nav: ₹{fund.get('current_nav', 0)}, "
                    available_funds_summary += f"1Y: {returns.get('1yr', 'N/A')}%, "
                    available_funds_summary += f"3Y: {returns.get('3yr', 'N/A')}%)"
        
        # Goal feasibility analysis
        goal_feasibility = context.get("goal_feasibility", {})
        feasibility_summary = ""
        if goal_feasibility:
            years_required = goal_feasibility.get('years_required_at_current_capacity', 0)
            feasibility_summary = f"""
    Total Goal Amount Required: ₹{goal_feasibility.get('total_required', 0):,}
    Annual Investment Capacity: ₹{goal_feasibility.get('annual_investment_capacity', 0):,}
    Years Required at Current Capacity: {years_required:.1f} years
            """.strip()
        
        # Market context summary
        market_context = context.get("market_context", {})
        market_summary = market_context.get("summary", "No market context available")
        
        # Warnings if any
        warnings = context.get("warnings", [])
        warnings_text = "\n".join([f"⚠️ {warning}" for warning in warnings]) if warnings else ""
        
        prompt = f"""
    You are an expert Indian investment advisor with 15+ years of experience. Analyze this comprehensive investment scenario and provide detailed, actionable recommendations.

    FINANCIAL GOALS:
    {goals_summary}

    INCOME & FINANCIAL SITUATION:
    {income_summary}

    RISK PROFILE:
    {risk_summary}

    AVAILABLE MUTUAL FUNDS WITH PERFORMANCE:
    {available_funds_summary}

    GOAL FEASIBILITY ANALYSIS:
    {feasibility_summary}

    CURRENT MARKET CONTEXT:
    {market_summary}

    INDIAN TAX & REGULATORY CONTEXT:
    - Section 80C limit: ₹1,50,000 (saves up to ₹46,800 tax at 30% bracket)
    - NPS additional limit: ₹50,000 (saves up to ₹15,600 tax)
    - Equity LTCG: 10% on gains >₹1L (hold >1 year)
    - Debt LTCG: 20% with indexation (hold >3 years)
    - ELSS lock-in: 3 years minimum
    - Standard deduction: ₹50,000

    {warnings_text}

    Provide a comprehensive investment plan with specific fund recommendations:

    ## 1. EXECUTIVE SUMMARY
    - Overall investment strategy and philosophy
    - Key recommendations in 3-4 bullet points
    - Expected timeline to achieve all goals

    ## 2. DETAILED FINANCIAL ANALYSIS
    - Assessment of current financial health
    - Disposable income utilization strategy
    - Debt management recommendations (if applicable)
    - Emergency fund status and recommendations

    ## 3. GOAL-SPECIFIC STRATEGY
    For each financial goal, provide:
    - Recommended timeline and feasibility assessment
    - Specific asset allocation for that goal
    - Monthly SIP requirement using compound interest formula
    - Milestone tracking approach

    ## 4. SPECIFIC MUTUAL FUND RECOMMENDATIONS
    From the available funds data, recommend exact funds with:
    - Fund name and category
    - Allocation percentage and monthly SIP amount
    - Rationale for selection (performance, consistency, expense ratio)
    - Expected returns and risk assessment
    - Exit strategy and review triggers

    ## 5. ASSET ALLOCATION STRATEGY
    - Detailed allocation across equity/debt/gold
    - Rationale for deviation from standard risk profile (if any)
    - Rebalancing frequency and triggers
    - Geographic diversification (domestic vs international)

    ## 6. TAX OPTIMIZATION PLAN
    - Section 80C utilization through ELSS funds
    - NPS allocation strategy
    - Capital gains tax planning
    - Systematic withdrawal vs dividend strategy
    - Tax loss harvesting opportunities

    ## 7. IMPLEMENTATION ROADMAP
    - Month 1-3: Immediate actions and fund selections
    - Month 4-12: SIP setup and monitoring
    - Year 2-3: Review and rebalancing schedule
    - Long-term: Goal-based portfolio evolution

    ## 8. RISK MANAGEMENT
    - Diversification across fund categories
    - Market volatility mitigation strategies
    - Liquidity management for emergencies
    - Insurance gap analysis (if applicable)

    ## 9. MONITORING & REVIEW FRAMEWORK
    - KPIs for tracking progress
    - Quarterly review checklist
    - Annual rebalancing strategy
    - Life event trigger points for plan revision

    ## 10. ALTERNATIVE SCENARIOS
    - Conservative scenario (lower returns)
    - Optimistic scenario (higher returns)
    - Goal modification strategies if needed
    - Plan B options for each goal

    Focus on:
    - Specific fund names from the provided data
    - Precise monthly SIP calculations
    - Realistic timelines based on current financial capacity
    - Tax-efficient implementation
    - Regular monitoring and adjustment protocols

    Format with clear sections, specific numbers, and actionable recommendations. Assume the investor will implement this plan systematically.
    """
    
        return prompt
    
    def _parse_ai_response(self, response: str, model_name: str) -> Dict[str, Any]:
        """Parse AI model response into structured investment analysis."""
        
        try:
            # Extract key sections from AI response
            sections = {
                "investment_strategy": self._extract_section(response, ["INVESTMENT STRATEGY", "STRATEGY"]),
                "asset_allocation": self._extract_section(response, ["ASSET ALLOCATION", "ALLOCATION"]),
                "fund_recommendations": self._extract_section(response, ["FUND SELECTION", "FUND RECOMMENDATIONS", "FUNDS"]),
                "sip_calculation": self._extract_section(response, ["SIP CALCULATION", "SIP", "MONTHLY INVESTMENT"]),
                "tax_optimization": self._extract_section(response, ["TAX OPTIMIZATION", "TAX PLANNING"]),
                "goal_mapping": self._extract_section(response, ["GOAL MAPPING", "GOAL ALIGNMENT"]),
                "monitoring_plan": self._extract_section(response, ["MONITORING PLAN", "MONITORING"]),
                "risk_mitigation": self._extract_section(response, ["RISK MITIGATION", "RISKS"])
            }
            
            # Extract numerical recommendations
            numerical_analysis = self._extract_numerical_recommendations(response)
            
            return {
                "analysis_sections": sections,
                "numerical_recommendations": numerical_analysis,
                "full_response": response,
                "model": model_name
            }
            
        except Exception as e:
            logger.error(f"Error parsing {model_name} response: {str(e)}")
            return {
                "analysis_sections": {},
                "numerical_recommendations": {},
                "full_response": response,
                "model": model_name,
                "parse_error": str(e)
            }
    
    def _extract_section(self, text: str, section_keywords: List[str]) -> str:
        """Extract specific section from AI response."""
        
        text_upper = text.upper()
        
        for keyword in section_keywords:
            # Find section start
            start_idx = text_upper.find(keyword.upper())
            if start_idx == -1:
                continue
            
            # Find section end (next major section or end of text)
            next_sections = ["INVESTMENT STRATEGY", "ASSET ALLOCATION", "FUND SELECTION", 
                           "SIP CALCULATION", "TAX OPTIMIZATION", "GOAL MAPPING", 
                           "MONITORING PLAN", "RISK MITIGATION"]
            
            end_idx = len(text)
            for next_section in next_sections:
                if next_section.upper() != keyword.upper():
                    next_idx = text_upper.find(next_section.upper(), start_idx + len(keyword))
                    if next_idx != -1 and next_idx < end_idx:
                        end_idx = next_idx
            
            # Extract section content
            section_text = text[start_idx:end_idx].strip()
            
            # Clean up the section text
            lines = section_text.split('\n')
            cleaned_lines = []
            for line in lines[1:]:  # Skip header line
                line = line.strip()
                if line and not line.startswith('#'):
                    cleaned_lines.append(line)
            
            return '\n'.join(cleaned_lines[:10])  # Limit to first 10 lines
        
        return "No specific analysis found"
    
    def _extract_numerical_recommendations(self, text: str) -> Dict[str, Any]:
        """Extract numerical recommendations from AI response."""
        
        recommendations = {}
        
        # Extract percentages for asset allocation
        equity_match = re.search(r'equity[:\s]*(\d+)%', text, re.IGNORECASE)
        if equity_match:
            recommendations['equity_percentage'] = int(equity_match.group(1))
        
        debt_match = re.search(r'debt[:\s]*(\d+)%', text, re.IGNORECASE)
        if debt_match:
            recommendations['debt_percentage'] = int(debt_match.group(1))
        
        # Extract SIP amounts
        sip_matches = re.findall(r'₹\s*([0-9,]+)', text)
        if sip_matches:
            # Convert to numbers and take reasonable SIP amounts
            sip_amounts = []
            for match in sip_matches:
                try:
                    amount = int(match.replace(',', ''))
                    if 500 <= amount <= 100000:  # Reasonable SIP range
                        sip_amounts.append(amount)
                except:
                    pass
            
            if sip_amounts:
                recommendations['suggested_monthly_sip'] = sip_amounts[0]
                recommendations['total_monthly_investment'] = sum(sip_amounts[:3])
        
        # Extract time horizons
        year_matches = re.findall(r'(\d+)\s*year', text, re.IGNORECASE)
        if year_matches:
            recommendations['investment_horizon_years'] = [int(y) for y in year_matches[:3]]
        
        return recommendations
    
    async def _synthesize_ai_recommendations(self, analyses: List[Dict[str, Any]], 
                                           context: Dict[str, Any]) -> Dict[str, Any]:
        """Synthesize recommendations from multiple AI models into final plan."""
        
        if not analyses:
            # Create a basic plan if no AI analyses are available
            return await self._create_fallback_plan(context)
        
        # Calculate consensus on numerical recommendations
        consensus_numbers = self._calculate_numerical_consensus(analyses)
        
        # Aggregate textual recommendations
        aggregated_analysis = self._aggregate_textual_analysis(analyses)
        
        # Generate final recommendations using real fund data
        final_recommendations = await self._generate_final_fund_recommendations(
            consensus_numbers, context
        )
        
        # Calculate actual SIP requirements
        sip_calculations = await self._calculate_accurate_sip_requirements(
            context["user_goals"], consensus_numbers
        )
        
        return {
            "investment_plan": {
                "overview": {
                    "total_goals": len(context["user_goals"]),
                    "total_target_amount": sum(g.get("target_amount", 0) for g in context["user_goals"]),
                    "total_current_amount": sum(g.get("current_amount", 0) for g in context["user_goals"]),
                    "investment_needed": sum(g.get("target_amount", 0) - g.get("current_amount", 0) for g in context["user_goals"]),
                    "risk_profile": context["risk_profile"].get("risk_profile", "moderate"),
                    "analysis_models_used": [a.get("model") for a in analyses if a.get("model")]
                },
                "ai_consensus": {
                    "recommended_allocation": consensus_numbers.get("allocation", {}),
                    "monthly_sip_required": consensus_numbers.get("monthly_sip", 0),
                    "investment_strategy": aggregated_analysis.get("strategy_summary", ""),
                    "key_recommendations": aggregated_analysis.get("key_points", [])
                },
                "fund_recommendations": final_recommendations,
                "sip_calculations": sip_calculations,
                "goal_specific_mapping": await self._create_goal_specific_mapping(
                    context["user_goals"], final_recommendations, sip_calculations
                ),
                "tax_optimization_plan": self._create_tax_optimization_plan(
                    final_recommendations, consensus_numbers
                ),
                "monitoring_and_review": {
                    "review_frequency": "Quarterly",
                    "rebalancing_triggers": [
                        "5% deviation from target allocation",
                        "Significant life events",
                        "Major market corrections (>15%)",
                        "Goal timeline changes"
                    ],
                    "performance_tracking": [
                        "Monthly NAV tracking",
                        "Quarterly return analysis vs benchmark",
                        "Annual goal progress review",
                        "Tax harvesting opportunities"
                    ]
                }
            },
            "ai_analysis_details": {
                "models_consulted": len(analyses),
                "successful_analyses": len([a for a in analyses if a.get("model_info", {}).get("success")]),
                "analysis_timestamp": datetime.now().isoformat(),
                "market_conditions_considered": bool(context.get("market_context"))
            },
            "disclaimers": [
                "Investment recommendations based on AI analysis of current data",
                "Past performance does not guarantee future results",
                "Please consult with a SEBI registered investment advisor",
                "Review and adjust plan based on changing circumstances",
                "Consider your complete financial situation before investing"
            ]
        }

    async def _create_fallback_plan(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Create a basic investment plan when AI analysis is not available."""
        
        risk_profile = context["risk_profile"]
        goals = context["user_goals"]
        
        # Use risk profile allocation or defaults
        allocation = risk_profile.get("recommended_allocation", {
            "equity": 60,
            "debt": 30,
            "gold": 10
        })
        
        # Simple SIP calculation
        total_required = sum(g.get("target_amount", 0) - g.get("current_amount", 0) for g in goals)
        avg_years = sum((datetime.fromisoformat(g["target_date"].replace('Z', '+00:00')) - datetime.now()).days / 365 for g in goals) / len(goals) if goals else 5
        
        # Basic SIP using 12% return assumption
        monthly_return = 0.01  # 12% annual = 1% monthly (simplified)
        months = max(12, avg_years * 12)
        future_value_factor = ((1 + monthly_return) ** months - 1) / monthly_return
        basic_sip = total_required / future_value_factor if future_value_factor > 0 else total_required / months
        
        return {
            "investment_plan": {
                "overview": {
                    "total_goals": len(goals),
                    "total_target_amount": sum(g.get("target_amount", 0) for g in goals),
                    "investment_needed": total_required,
                    "risk_profile": risk_profile.get("risk_profile", "moderate")
                },
                "basic_recommendations": {
                    "allocation": allocation,
                    "monthly_sip_required": round(basic_sip),
                    "strategy": "Balanced approach based on risk profile"
                },
                "note": "Basic plan generated due to AI analysis unavailability"
            }
        }
    
    def _calculate_numerical_consensus(self, analyses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate consensus on numerical recommendations."""
        
        equity_percentages = []
        debt_percentages = []
        sip_amounts = []
        
        for analysis in analyses:
            numerical = analysis.get("numerical_recommendations", {})
            
            if "equity_percentage" in numerical:
                equity_percentages.append(numerical["equity_percentage"])
            
            if "debt_percentage" in numerical:
                debt_percentages.append(numerical["debt_percentage"])
            
            if "suggested_monthly_sip" in numerical:
                sip_amounts.append(numerical["suggested_monthly_sip"])
        
        consensus = {}
        
        if equity_percentages:
            consensus["allocation"] = {
                "equity": round(sum(equity_percentages) / len(equity_percentages)),
                "debt": round(sum(debt_percentages) / len(debt_percentages)) if debt_percentages else 100 - round(sum(equity_percentages) / len(equity_percentages)),
                "gold": 10  # Standard allocation
            }
        
        if sip_amounts:
            consensus["monthly_sip"] = round(sum(sip_amounts) / len(sip_amounts))
        
        return consensus
    
    def _aggregate_textual_analysis(self, analyses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Aggregate textual analysis from multiple models."""
        
        all_strategies = []
        key_points = set()
        
        for analysis in analyses:
            sections = analysis.get("analysis_sections", {})
            
            # Collect strategy summaries
            strategy = sections.get("investment_strategy", "")
            if strategy and len(strategy) > 50:
                all_strategies.append(strategy[:200])  # First 200 chars
            
            # Extract key points from all sections
            for section_content in sections.values():
                if section_content:
                    # Extract bullet points or key phrases
                    lines = section_content.split('\n')
                    for line in lines[:3]:  # Top 3 lines per section
                        line = line.strip('- •').strip()
                        if len(line) > 20 and len(line) < 150:
                            key_points.add(line)
        
        return {
            "strategy_summary": " | ".join(all_strategies[:3]) if all_strategies else "AI analysis completed",
            "key_points": list(key_points)[:8]  # Top 8 unique points
        }
    
    async def _generate_final_fund_recommendations(self, consensus: Dict[str, Any], 
                                                 context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate final fund recommendations using real data and AI consensus."""
        
        recommendations = []
        allocation = consensus.get("allocation", {"equity": 60, "debt": 30, "gold": 10})
        available_funds = context.get("available_funds", {})
        
        # Equity recommendations
        equity_percentage = allocation.get("equity", 60)
        if equity_percentage > 0 and available_funds.get("Large Cap"):
            large_cap_fund = available_funds["Large Cap"][0]
            recommendations.append({
                "scheme_code": large_cap_fund.get("scheme_code"),
                "fund_name": large_cap_fund.get("scheme_name"),
                "category": "Equity - Large Cap",
                "allocation_percentage": min(equity_percentage, 50),
                "current_nav": large_cap_fund.get("current_nav"),
                "historical_returns": large_cap_fund.get("returns", {}),
                "rationale": "Large cap equity for stable growth and lower volatility",
                "risk_level": "Medium",
                "recommended_sip": round(consensus.get("monthly_sip", 5000) * min(equity_percentage, 50) / 100)
            })
        
        # Mid cap for aggressive profiles
        if equity_percentage > 60 and available_funds.get("Mid Cap"):
            mid_cap_fund = available_funds["Mid Cap"][0]
            mid_cap_allocation = min(equity_percentage - 50, 30)
            recommendations.append({
                "scheme_code": mid_cap_fund.get("scheme_code"),
                "fund_name": mid_cap_fund.get("scheme_name"),
                "category": "Equity - Mid Cap",
                "allocation_percentage": mid_cap_allocation,
                "current_nav": mid_cap_fund.get("current_nav"),
                "historical_returns": mid_cap_fund.get("returns", {}),
                "rationale": "Mid cap equity for higher growth potential",
                "risk_level": "High",
                "recommended_sip": round(consensus.get("monthly_sip", 5000) * mid_cap_allocation / 100)
            })
        
        # Debt/ELSS recommendations
        debt_percentage = allocation.get("debt", 30)
        if debt_percentage > 0:
            # ELSS for tax saving
            if available_funds.get("ELSS"):
                elss_fund = available_funds["ELSS"][0]
                elss_allocation = min(debt_percentage, 25)
                recommendations.append({
                    "scheme_code": elss_fund.get("scheme_code"),
                    "fund_name": elss_fund.get("scheme_name"),
                    "category": "Tax Saving - ELSS",
                    "allocation_percentage": elss_allocation,
                    "current_nav": elss_fund.get("current_nav"),
                    "historical_returns": elss_fund.get("returns", {}),
                    "rationale": "Tax-saving equity fund with Section 80C benefits",
                    "risk_level": "Medium-High",
                    "recommended_sip": min(12500, round(consensus.get("monthly_sip", 5000) * elss_allocation / 100)),
                    "tax_benefits": "Up to ₹46,800 annual tax savings",
                    "lock_in_period": "3 years"
                })
            
            # Debt fund for remaining allocation
            remaining_debt = debt_percentage - (25 if available_funds.get("ELSS") else 0)
            if remaining_debt > 0 and available_funds.get("Debt"):
                debt_fund = available_funds["Debt"][0]
                recommendations.append({
                    "scheme_code": debt_fund.get("scheme_code"),
                    "fund_name": debt_fund.get("scheme_name"),
                    "category": "Debt Fund",
                    "allocation_percentage": remaining_debt,
                    "current_nav": debt_fund.get("current_nav"),
                    "historical_returns": debt_fund.get("returns", {}),
                    "rationale": "Stable income with capital preservation",
                    "risk_level": "Low-Medium",
                    "recommended_sip": round(consensus.get("monthly_sip", 5000) * remaining_debt / 100)
                })
        
        return recommendations
    
    async def _calculate_accurate_sip_requirements(self, goals: List[Dict[str, Any]], 
                                                 consensus: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate accurate SIP requirements for each goal."""
        
        goal_calculations = []
        total_monthly_required = 0
        
        expected_return = 0.12  # 12% annual assumption
        monthly_return = expected_return / 12
        
        for goal in goals:
            remaining_amount = goal.get("target_amount", 0) - goal.get("current_amount", 0)
            target_date = goal.get("target_date")
            
            if remaining_amount <= 0:
                continue
            
            try:
                if isinstance(target_date, str):
                    target_dt = datetime.fromisoformat(target_date.replace('Z', '+00:00'))
                else:
                    target_dt = target_date
                    
                months_remaining = max(1, (target_dt.year - datetime.now().year) * 12 + 
                                     (target_dt.month - datetime.now().month))
                
                # SIP calculation using future value of annuity
                if monthly_return > 0 and months_remaining > 0:
                    future_value_factor = ((1 + monthly_return) ** months_remaining - 1) / monthly_return
                    required_monthly_sip = remaining_amount / future_value_factor
                else:
                    required_monthly_sip = remaining_amount / months_remaining
                
                required_monthly_sip = max(500, round(required_monthly_sip))
                total_monthly_required += required_monthly_sip
                
                goal_calculations.append({
                    "goal_name": goal.get("name", "Unnamed Goal"),
                    "target_amount": goal.get("target_amount", 0),
                    "current_amount": goal.get("current_amount", 0),
                    "remaining_amount": remaining_amount,
                    "months_remaining": months_remaining,
                    "years_remaining": round(months_remaining / 12, 1),
                    "required_monthly_sip": required_monthly_sip,
                    "expected_corpus": round(required_monthly_sip * future_value_factor),
                    "total_investment": round(required_monthly_sip * months_remaining),
                    "expected_returns": round(required_monthly_sip * future_value_factor - required_monthly_sip * months_remaining)
                })
                
            except Exception as e:
                logger.error(f"Error calculating SIP for goal {goal.get('name')}: {str(e)}")
                continue
        
        return {
            "goal_wise_calculations": goal_calculations,
            "total_monthly_sip_required": total_monthly_required,
            "total_annual_investment": total_monthly_required * 12,
            "calculation_assumptions": {
                "expected_annual_return": "12%",
                "compounding_frequency": "Monthly",
                "inflation_not_considered": "Returns are nominal, not real"
            }
        }
    
    async def _create_goal_specific_mapping(self, goals: List[Dict[str, Any]], 
                                          recommendations: List[Dict[str, Any]], 
                                          sip_calculations: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Map each goal to specific investment recommendations."""
        
        goal_mappings = []
        goal_calcs = sip_calculations.get("goal_wise_calculations", [])
        
        for i, goal in enumerate(goals):
            goal_calc = goal_calcs[i] if i < len(goal_calcs) else {}
            years_remaining = goal_calc.get("years_remaining", 5)
            
            # Filter recommendations based on time horizon
            suitable_funds = []
            for rec in recommendations:
                if years_remaining < 3:
                    # Short term - only debt funds
                    if "Debt" in rec.get("category", ""):
                        suitable_funds.append(rec)
                elif years_remaining < 7:
                    # Medium term - exclude high risk
                    if "Mid Cap" not in rec.get("category", ""):
                        suitable_funds.append(rec)
                else:
                    # Long term - all funds
                    suitable_funds.append(rec)
            
            goal_mapping = {
                "goal_details": {
                    "name": goal.get("name", "Unnamed Goal"),
                    "target_amount": goal.get("target_amount", 0),
                    "target_date": goal.get("target_date"),
                    "priority": goal.get("priority", "medium"),
                    "time_horizon": f"{years_remaining} years"
                },
                "investment_calculation": goal_calc,
                "recommended_funds": suitable_funds[:3],  # Top 3 suitable funds
                "allocation_strategy": self._get_goal_allocation_strategy(years_remaining),
                "specific_actions": [
                    f"Start SIP of ₹{goal_calc.get('required_monthly_sip', 0):,} across recommended funds",
                    f"Review allocation every 6 months",
                    f"Consider step-up SIP by 10% annually",
                    f"Switch to conservative funds 2 years before target date"
                ]
            }
            
            goal_mappings.append(goal_mapping)
        
        return goal_mappings
    
    def _get_goal_allocation_strategy(self, years_remaining: float) -> str:
        """Get allocation strategy based on time horizon."""
        if years_remaining < 2:
            return "Conservative: 80% debt, 20% equity for capital preservation"
        elif years_remaining < 5:
            return "Balanced: 50% equity, 50% debt with gradual shift to debt"
        elif years_remaining < 10:
            return "Growth-oriented: 70% equity, 30% debt for wealth creation"
        else:
            return "Aggressive: 80% equity, 20% debt for maximum long-term growth"
    
    def _create_tax_optimization_plan(self, recommendations: List[Dict[str, Any]], 
                                    consensus: Dict[str, Any]) -> Dict[str, Any]:
        """Create detailed tax optimization plan."""
        
        elss_recommendation = None
        for rec in recommendations:
            if "ELSS" in rec.get("category", ""):
                elss_recommendation = rec
                break
        
        return {
            "section_80c_optimization": {
                "elss_investment": {
                    "fund_name": elss_recommendation.get("fund_name") if elss_recommendation else "None selected",
                    "monthly_sip": elss_recommendation.get("recommended_sip", 0) if elss_recommendation else 0,
                    "annual_investment": (elss_recommendation.get("recommended_sip", 0) * 12) if elss_recommendation else 0,
                    "tax_saving": min(46800, (elss_recommendation.get("recommended_sip", 0) * 12 * 0.3)) if elss_recommendation else 0,
                    "effective_cost": (elss_recommendation.get("recommended_sip", 0) * 12 * 0.7) if elss_recommendation else 0
                },
                "additional_80c_options": [
                    "PPF: ₹1.5L limit, 15-year lock-in, tax-free returns",
                    "NSC: 5-year term, 6.8% interest, TDS applicable",
                    "Tax Saver FD: 5-year lock-in, lower returns than ELSS"
                ]
            },
            "capital_gains_optimization": {
                "equity_funds": {
                    "strategy": "Hold >1 year for LTCG benefit",
                    "exemption": "₹1,00,000 annual exemption",
                    "tax_rate": "10% on gains above ₹1L"
                },
                "debt_funds": {
                    "strategy": "Hold >3 years for indexation benefit",
                    "tax_rate": "20% with indexation on LTCG",
                    "short_term": "Added to income, taxed as per slab"
                },
                "tax_loss_harvesting": "Book losses before March 31 to offset gains"
            },
            "systematic_withdrawal_plan": {
                "benefit": "Only capital gains portion taxed",
                "strategy": "Use SWP instead of dividend options for better tax efficiency"
            }
        }


# Add new endpoints to the router

@router.get("/risk-questionnaire")
async def get_risk_questionnaire():
    """Get the complete risk assessment questionnaire."""
    try:
        questionnaire = IndianRiskProfileCalculator.get_questionnaire()
        
        return JSONResponse(content={
            "success": True,
            "questionnaire": questionnaire,
            "total_questions": len(questionnaire),
            "estimated_time": "3-5 minutes",
            "instructions": [
                "Answer all questions honestly for accurate assessment",
                "Consider your long-term financial situation",
                "There are no right or wrong answers",
                "Your responses will determine suitable investment strategy"
            ],
            "generated_at": datetime.now().isoformat()
        })
    except Exception as e:
        logger.exception("Error fetching risk questionnaire")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": str(e),
                "message": "Failed to fetch questionnaire. Please try again."
            }
        )

@router.post("/investment-plan")
async def generate_investment_plan(plan_request: Dict[str, Any]):
    """
    Generate AI-powered investment plan based on goals, risk profile, income, and liabilities.
    Expected request format:
    {
      "income_profile": {
        "monthly_income": 100000,
        "bonus_income": 200000,
        "other_income": 50000,
        "income_stability": "stable"
      },
      "financial_goals": [
        {
          "name": "House Purchase",
          "target_amount": 5000000,
          "current_amount": 500000,
          "target_date": "2030-12-31",
          "priority": "high"
        }
      ],
      "liabilities": {
        "home_loan": 2000000,
        "personal_loan": 300000,
        "credit_card_debt": 50000,
        "other_liabilities": 100000,
        "monthly_emi": 25000
      },
      "risk_profile": {
        // Complete risk profile from /risk-profile endpoint
      },
      "preferences": {
        "include_market_analysis": true,
        "ai_models_to_use": ["OpenAI", "Claude", "Gemini"],
        "detailed_analysis": true
      }
    }
    """
    try:
        income_profile = plan_request.get("income_profile", {})
        financial_goals = plan_request.get("financial_goals", [])
        liabilities = plan_request.get("liabilities", {})
        risk_profile = plan_request.get("risk_profile", {})
        preferences = plan_request.get("preferences", {})
        
        # Validate required fields
        if not financial_goals:
            raise HTTPException(status_code=400, detail="At least one financial goal is required")
        
        if not risk_profile:
            raise HTTPException(status_code=400, detail="Risk profile assessment is required")
        
        if not income_profile:
            raise HTTPException(status_code=400, detail="Income profile is required")
        
        # Validate income profile structure
        required_income_fields = ["monthly_income"]
        missing_income_fields = [field for field in required_income_fields if not income_profile.get(field)]
        if missing_income_fields:
            raise HTTPException(
                status_code=400,
                detail=f"Income profile missing required fields: {', '.join(missing_income_fields)}"
            )
        
        # Validate goals structure
        for i, goal in enumerate(financial_goals):
            required_fields = ["name", "target_amount", "target_date"]
            missing_fields = [field for field in required_fields if not goal.get(field)]
            if missing_fields:
                raise HTTPException(
                    status_code=400,
                    detail=f"Goal {i+1} missing required fields: {', '.join(missing_fields)}"
                )
        
        # Calculate disposable income
        monthly_income = income_profile.get("monthly_income", 0)
        monthly_emi = liabilities.get("monthly_emi", 0)
        estimated_expenses = monthly_income * 0.6  # Assume 60% for living expenses
        disposable_income = monthly_income - monthly_emi - estimated_expenses
        
        if disposable_income <= 0:
            logger.warning(f"Negative disposable income calculated: {disposable_income}")
        
        # Initialize AI Investment Analysis Service
        ai_service = AIInvestmentAnalysisService()
        
        # Get market context if requested
        market_context = None
        if preferences.get("include_market_analysis", True):
            try:
                market_context = await get_market_context(limit=10)
            except Exception as e:
                logger.warning(f"Could not fetch market context: {str(e)}")
                market_context = {"summary": "Market context unavailable", "sample_news": []}
        
        # Generate AI-powered investment plan
        investment_plan = await ai_service.generate_ai_investment_plan(
            goals=financial_goals,
            risk_profile=risk_profile,
            income_profile=income_profile,
            liabilities=liabilities,
            disposable_income=disposable_income,
            market_context=market_context,
            preferences=preferences
        )
        
        logger.info(f"AI investment plan generated for {len(financial_goals)} goals with disposable income: ₹{disposable_income:,.2f}")
        
        return JSONResponse(content={
            "success": True,
            "plan": investment_plan,
            "financial_summary": {
                "monthly_income": monthly_income,
                "total_liabilities": sum([
                    liabilities.get("home_loan", 0),
                    liabilities.get("personal_loan", 0),
                    liabilities.get("credit_card_debt", 0),
                    liabilities.get("other_liabilities", 0)
                ]),
                "monthly_emi": monthly_emi,
                "estimated_disposable_income": disposable_income
            },
            "generated_at": datetime.now().isoformat(),
            "validity_period": "6 months (review recommended)",
            "next_steps": [
                "Review recommended fund allocations based on your income capacity",
                "Consider debt repayment strategy if EMI burden is high",
                "Set up SIP mandates with chosen funds within disposable income limits",
                "Create calendar reminders for quarterly reviews",
                "Consider consulting with SEBI registered advisor",
                "Start with smaller amounts and gradually increase as income grows"
            ]
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error generating AI investment plan")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": str(e),
                "message": "Failed to generate investment plan. Please try again."
            }
        )
    
@router.get("/mutual-funds/top-performers/{category}")
async def get_top_performers_by_category(category: str, limit: int = 10):
    """Get top performing mutual funds by category."""
    try:
        # Validate category
        valid_categories = ["large cap", "mid cap", "small cap", "elss", "debt", "hybrid", "index"]
        if category.lower() not in valid_categories:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid category. Valid options: {', '.join(valid_categories)}"
            )
        
        # Get top performers
        top_funds = await MutualFundDataService.get_top_funds_by_category(category, limit)
        
        if not top_funds:
            return JSONResponse(content={
                "success": True,
                "category": category,
                "funds": [],
                "message": f"No funds found for category '{category}' or data temporarily unavailable",
                "generated_at": datetime.now().isoformat()
            })
        
        # Enhance with additional analysis
        enhanced_funds = []
        for fund in top_funds:
            returns = fund.get("returns", {})
            
            # Calculate volatility indicator (simplified)
            volatility_level = "Low"
            if "Mid Cap" in fund.get("scheme_name", "") or "Small Cap" in fund.get("scheme_name", ""):
                volatility_level = "High"
            elif "Large Cap" in fund.get("scheme_name", ""):
                volatility_level = "Medium"
            
            enhanced_fund = {
                **fund,
                "performance_rating": "★★★★★" if returns.get("3yr", 0) > 15 else "★★★★☆" if returns.get("3yr", 0) > 12 else "★★★☆☆",
                "volatility_level": volatility_level,
                "investment_minimum": 500,  # Standard SIP minimum
                "expense_ratio_category": "Low" if category.lower() == "index" else "Medium",
                "suitable_for": f"{category.title()} category investors with appropriate risk tolerance"
            }
            enhanced_funds.append(enhanced_fund)
        
        return JSONResponse(content={
            "success": True,
            "category": category.title(),
            "funds": enhanced_funds,
            "total_funds": len(enhanced_funds),
            "selection_criteria": [
                "Historical returns (3-year weighted higher)",
                "Consistency of performance",
                "Fund size and liquidity",
                "Expense ratio consideration"
            ],
            "generated_at": datetime.now().isoformat(),
            "data_source": "mfapi.in"
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Error fetching top performers for category {category}")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": str(e),
                "message": f"Failed to fetch top performers for {category}. Please try again."
            }
        )

@router.post("/portfolio-analysis")
async def analyze_portfolio(portfolio_data: Dict[str, Any]):
    """
    Analyze existing portfolio using AI models.
    Expected request format:
    {
      "current_investments": [
        {
          "scheme_code": "101",
          "scheme_name": "HDFC Top 100 Fund",
          "invested_amount": 100000,
          "current_value": 120000,
          "monthly_sip": 5000,
          "investment_date": "2023-01-01"
        }
      ],
      "risk_profile": {
        // Risk profile data
      },
      "goals": [
        // Financial goals
      ]
    }
    """
    try:
        current_investments = portfolio_data.get("current_investments", [])
        risk_profile = portfolio_data.get("risk_profile", {})
        goals = portfolio_data.get("goals", [])
        
        if not current_investments:
            raise HTTPException(status_code=400, detail="Current investments data is required")
        
        # Calculate portfolio metrics
        total_invested = sum(inv.get("invested_amount", 0) for inv in current_investments)
        total_current_value = sum(inv.get("current_value", 0) for inv in current_investments)
        total_gains = total_current_value - total_invested
        overall_return_percentage = (total_gains / total_invested * 100) if total_invested > 0 else 0
        
        # Analyze asset allocation
        equity_value = 0
        debt_value = 0
        
        for investment in current_investments:
            scheme_name = investment.get("scheme_name", "").lower()
            current_value = investment.get("current_value", 0)
            
            if any(keyword in scheme_name for keyword in ["equity", "large cap", "mid cap", "small cap", "elss"]):
                equity_value += current_value
            elif any(keyword in scheme_name for keyword in ["debt", "bond", "gilt", "liquid"]):
                debt_value += current_value
        
        current_allocation = {
            "equity_percentage": round(equity_value / total_current_value * 100, 1) if total_current_value > 0 else 0,
            "debt_percentage": round(debt_value / total_current_value * 100, 1) if total_current_value > 0 else 0,
            "other_percentage": round((total_current_value - equity_value - debt_value) / total_current_value * 100, 1) if total_current_value > 0 else 0
        }
        
        # Get AI analysis
        ai_service = AIInvestmentAnalysisService()
        
        # Create analysis prompt for current portfolio
        portfolio_analysis_prompt = f"""
Analyze this Indian investor's current portfolio:

CURRENT PORTFOLIO:
Total Invested: ₹{total_invested:,}
Current Value: ₹{total_current_value:,}
Overall Returns: {overall_return_percentage:.2f}%
Current Allocation: {current_allocation['equity_percentage']}% Equity, {current_allocation['debt_percentage']}% Debt

INDIVIDUAL HOLDINGS:
""" + "\n".join([
    f"- {inv.get('scheme_name', 'Unknown')}: Invested ₹{inv.get('invested_amount', 0):,}, "
    f"Current ₹{inv.get('current_value', 0):,}, SIP ₹{inv.get('monthly_sip', 0):,}"
    for inv in current_investments
]) + f"""

RISK PROFILE: {risk_profile.get('risk_profile', 'Unknown')}
RECOMMENDED ALLOCATION: {risk_profile.get('recommended_allocation', {})}

Provide analysis on:
1. PORTFOLIO PERFORMANCE: Overall and fund-wise performance assessment
2. ASSET ALLOCATION: Current vs recommended allocation analysis
3. DIVERSIFICATION: Portfolio diversification quality and gaps
4. FUND QUALITY: Assessment of individual fund selections
5. REBALANCING NEEDS: Specific rebalancing recommendations
6. OPTIMIZATION: Suggestions for better returns and lower risk
7. TAX EFFICIENCY: Tax optimization opportunities
8. ACTION PLAN: Specific next steps for portfolio improvement

Be specific with numerical recommendations and rationale.
"""
        
        # Get AI analysis (using fewer models for faster response)
        ai_analyses = []
        for model_name, model_func in MODEL_FUNCTIONS[:2]:  # Use top 2 models
            try:
                analysis = await asyncio.wait_for(
                    run_blocking(model_func, portfolio_analysis_prompt),
                    timeout=MODEL_TIMEOUTS.get(model_name, 30)
                )
                ai_analyses.append({
                    "model": model_name,
                    "analysis": analysis,
                    "timestamp": datetime.now().isoformat()
                })
            except Exception as e:
                logger.warning(f"Portfolio analysis failed for {model_name}: {str(e)}")
        
        # Performance analysis
        portfolio_metrics = {
            "total_invested": total_invested,
            "current_value": total_current_value,
            "absolute_gains": total_gains,
            "percentage_returns": overall_return_percentage,
            "current_allocation": current_allocation,
            "recommended_allocation": risk_profile.get("recommended_allocation", {}),
            "allocation_deviation": {
                "equity": current_allocation["equity_percentage"] - risk_profile.get("recommended_allocation", {}).get("equity", 60),
                "debt": current_allocation["debt_percentage"] - risk_profile.get("recommended_allocation", {}).get("debt", 30)
            },
            "monthly_sip_total": sum(inv.get("monthly_sip", 0) for inv in current_investments),
            "number_of_funds": len(current_investments)
        }
        
        # Generate recommendations
        recommendations = []
        
        # Allocation recommendations
        equity_deviation = abs(portfolio_metrics["allocation_deviation"]["equity"])
        if equity_deviation > 10:
            if portfolio_metrics["allocation_deviation"]["equity"] > 0:
                recommendations.append("Consider reducing equity allocation - currently overweight by {:.1f}%".format(equity_deviation))
            else:
                recommendations.append("Consider increasing equity allocation - currently underweight by {:.1f}%".format(equity_deviation))
        
        # Diversification recommendations
        if len(current_investments) < 3:
            recommendations.append("Portfolio lacks diversification - consider adding more fund categories")
        elif len(current_investments) > 8:
            recommendations.append("Portfolio may be over-diversified - consider consolidating similar funds")
        
        # Performance recommendations
        if overall_return_percentage < 8:
            recommendations.append("Portfolio performance below inflation - review fund selections")
        
        return JSONResponse(content={
            "success": True,
            "portfolio_analysis": {
                "summary": portfolio_metrics,
                "ai_analysis": ai_analyses,
                "key_recommendations": recommendations,
                "performance_rating": "Excellent" if overall_return_percentage > 15 else "Good" if overall_return_percentage > 12 else "Average" if overall_return_percentage > 8 else "Below Average",
                "risk_alignment": "Aligned" if equity_deviation < 10 else "Misaligned",
                "diversification_score": min(10, len(current_investments) * 1.2),
                "next_review_date": (datetime.now() + pd.DateOffset(months=3)).isoformat()
            },
            "generated_at": datetime.now().isoformat()
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error in portfolio analysis")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": str(e),
                "message": "Failed to analyze portfolio. Please try again."
            }
        )

@router.post("/sip-calculator")
async def calculate_sip_requirements(sip_request: Dict[str, Any]):
    """
    Calculate SIP requirements using AI-enhanced analysis.
    Expected request format:
    {
      "goal_amount": 5000000,
      "time_horizon_years": 10,
      "current_amount": 0,
      "expected_return": 12,
      "step_up_percentage": 10,
      "inflation_rate": 6
    }
    """
    try:
        goal_amount = sip_request.get("goal_amount")
        time_horizon = sip_request.get("time_horizon_years")
        current_amount = sip_request.get("current_amount", 0)
        expected_return = sip_request.get("expected_return", 12)
        step_up_percentage = sip_request.get("step_up_percentage", 0)
        inflation_rate = sip_request.get("inflation_rate", 6)
        
        if not goal_amount or not time_horizon:
            raise HTTPException(status_code=400, detail="Goal amount and time horizon are required")
        
        if goal_amount <= 0 or time_horizon <= 0:
            raise HTTPException(status_code=400, detail="Goal amount and time horizon must be positive")
        
        # Adjust goal amount for inflation
        real_goal_amount = goal_amount * ((1 + inflation_rate/100) ** time_horizon)
        net_goal_amount = real_goal_amount - current_amount
        
        # Calculate basic SIP
        monthly_return = expected_return / 100 / 12
        months = time_horizon * 12
        
        if monthly_return > 0:
            # Basic SIP calculation
            future_value_factor = ((1 + monthly_return) ** months - 1) / monthly_return
            basic_sip = net_goal_amount / future_value_factor
            
            # Step-up SIP calculation (approximate)
            if step_up_percentage > 0:
                step_up_factor = 1 + (step_up_percentage / 100)
                # Simplified step-up calculation
                adjusted_sip = basic_sip * 0.8  # Start with 20% less and step up
            else:
                adjusted_sip = basic_sip
        else:
            basic_sip = net_goal_amount / months
            adjusted_sip = basic_sip
        
        # Calculate total investment and returns
        if step_up_percentage > 0:
            # Approximate total investment with step-up
            total_investment = adjusted_sip * months * (1 + step_up_percentage/200)
        else:
            total_investment = basic_sip * months
        
        expected_corpus = current_amount * ((1 + monthly_return) ** months) + (basic_sip * future_value_factor if monthly_return > 0 else basic_sip * months)
        
        # AI-powered recommendations
        ai_service = AIInvestmentAnalysisService()
        
        sip_analysis_prompt = f"""
Analyze this SIP calculation for an Indian investor:

GOAL: ₹{goal_amount:,} in {time_horizon} years
INFLATION-ADJUSTED GOAL: ₹{real_goal_amount:,}
CURRENT SAVINGS: ₹{current_amount:,}
REQUIRED SIP: ₹{basic_sip:,.0f} per month
EXPECTED RETURN: {expected_return}% annually
STEP-UP: {step_up_percentage}% annually

Provide specific advice on:
1. SIP STRATEGY: Is this SIP amount realistic and achievable?
2. ASSET ALLOCATION: Recommended fund types for this goal and timeline
3. STEP-UP BENEFITS: How step-up SIP can help achieve the goal faster
4. RISK CONSIDERATIONS: Market risks and mitigation strategies
5. ALTERNATIVE APPROACHES: Other investment strategies to consider
6. MILESTONE TRACKING: How to monitor progress effectively

Be practical and specific to Indian investment landscape.
"""
        
        # Get AI recommendation
        try:
            ai_recommendation = await asyncio.wait_for(
                run_blocking(MODEL_FUNCTIONS[0][1], sip_analysis_prompt),
                timeout=25
            )
        except Exception as e:
            logger.warning(f"AI SIP analysis failed: {str(e)}")
            ai_recommendation = "AI analysis temporarily unavailable"
        
        # Create scenarios
        scenarios = []
        
        # Conservative scenario (expected_return - 2%)
        conservative_return = max(expected_return - 2, 6)
        conservative_monthly_return = conservative_return / 100 / 12
        conservative_fv_factor = ((1 + conservative_monthly_return) ** months - 1) / conservative_monthly_return if conservative_monthly_return > 0 else months
        conservative_sip = net_goal_amount / conservative_fv_factor if conservative_monthly_return > 0 else net_goal_amount / months
        
        scenarios.append({
            "scenario": "Conservative",
            "expected_return": conservative_return,
            "required_sip": round(conservative_sip),
            "total_investment": round(conservative_sip * months),
            "expected_corpus": round(current_amount * ((1 + conservative_monthly_return) ** months) + conservative_sip * conservative_fv_factor if conservative_monthly_return > 0 else current_amount + conservative_sip * months)
        })
        
        # Optimistic scenario (expected_return + 2%)
        optimistic_return = min(expected_return + 2, 18)
        optimistic_monthly_return = optimistic_return / 100 / 12
        optimistic_fv_factor = ((1 + optimistic_monthly_return) ** months - 1) / optimistic_monthly_return if optimistic_monthly_return > 0 else months
        optimistic_sip = net_goal_amount / optimistic_fv_factor if optimistic_monthly_return > 0 else net_goal_amount / months
        
        scenarios.append({
            "scenario": "Optimistic",
            "expected_return": optimistic_return,
            "required_sip": round(optimistic_sip),
            "total_investment": round(optimistic_sip * months),
            "expected_corpus": round(current_amount * ((1 + optimistic_monthly_return) ** months) + optimistic_sip * optimistic_fv_factor if optimistic_monthly_return > 0 else current_amount + optimistic_sip * months)
        })
        
        return JSONResponse(content={
            "success": True,
            "sip_calculation": {
                "inputs": {
                    "goal_amount": goal_amount,
                    "inflation_adjusted_goal": round(real_goal_amount),
                    "time_horizon_years": time_horizon,
                    "current_amount": current_amount,
                    "expected_return": expected_return,
                    "step_up_percentage": step_up_percentage
                },
                "basic_sip_required": round(basic_sip),
                "step_up_sip_required": round(adjusted_sip) if step_up_percentage > 0 else round(basic_sip),
                "total_investment": round(total_investment),
                "expected_corpus": round(expected_corpus),
                "wealth_creation": round(expected_corpus - total_investment),
                "scenarios": scenarios,
                "ai_recommendations": ai_recommendation,
                "key_insights": [
                    f"Monthly SIP of ₹{basic_sip:,.0f} can help achieve your goal",
                    f"Step-up SIP reduces initial burden by starting at ₹{adjusted_sip:,.0f}" if step_up_percentage > 0 else "Consider step-up SIP to reduce initial burden",
                    f"Inflation will increase your goal to ₹{real_goal_amount:,.0f}",
                    f"Total wealth creation potential: ₹{expected_corpus - total_investment:,.0f}"
                ]
            },
            "generated_at": datetime.now().isoformat()
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error in SIP calculation")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": str(e),
                "message": "Failed to calculate SIP requirements. Please try again."
            }
        )

@router.post("/goal-progress")
async def track_goal_progress(progress_data: Dict[str, Any]):
    """
    Track progress towards financial goals using AI analysis.
    Expected request format:
    {
      "goal": {
        "name": "House Purchase",
        "target_amount": 5000000,
        "target_date": "2030-12-31",
        "priority": "high"
      },
      "current_investments": [
        {
          "scheme_name": "HDFC Top 100 Fund",
          "invested_amount": 120000,
          "current_value": 135000,
          "monthly_sip": 10000
        }
      ],
      "additional_info": {
        "income_growth_rate": 8,
        "expense_inflation": 6
      }
    }
    """
    try:
        goal = progress_data.get("goal", {})
        current_investments = progress_data.get("current_investments", [])
        additional_info = progress_data.get("additional_info", {})
        
        if not goal or not goal.get("target_amount") or not goal.get("target_date"):
            raise HTTPException(status_code=400, detail="Goal with target amount and date is required")
        
        # Calculate current progress
        total_invested = sum(inv.get("invested_amount", 0) for inv in current_investments)
        total_current_value = sum(inv.get("current_value", 0) for inv in current_investments)
        monthly_sip_total = sum(inv.get("monthly_sip", 0) for inv in current_investments)
        
        target_amount = goal.get("target_amount", 0)
        target_date = goal.get("target_date")
        
        # Parse target date
        if isinstance(target_date, str):
            target_dt = datetime.fromisoformat(target_date.replace('Z', '+00:00'))
        else:
            target_dt = target_date
            
        months_remaining = max(1, (target_dt.year - datetime.now().year) * 12 + 
                             (target_dt.month - datetime.now().month))
        years_remaining = months_remaining / 12
        
        # Calculate progress metrics
        progress_percentage = (total_current_value / target_amount) * 100 if target_amount > 0 else 0
        
        # Project future value with current SIP
        expected_return = 0.12  # 12% assumption
        monthly_return = expected_return / 12
        
        if monthly_return > 0 and months_remaining > 0:
            # Future value of current corpus
            future_current_value = total_current_value * ((1 + monthly_return) ** months_remaining)
            
            # Future value of ongoing SIPs
            sip_future_value = monthly_sip_total * (((1 + monthly_return) ** months_remaining - 1) / monthly_return) if monthly_sip_total > 0 else 0
            
            projected_corpus = future_current_value + sip_future_value
        else:
            projected_corpus = total_current_value + (monthly_sip_total * months_remaining)
        
        # Calculate shortfall/surplus
        shortfall = max(0, target_amount - projected_corpus)
        surplus = max(0, projected_corpus - target_amount)
        
        # Calculate required additional SIP if shortfall exists
        additional_sip_required = 0
        if shortfall > 0 and months_remaining > 0:
            if monthly_return > 0:
                future_value_factor = ((1 + monthly_return) ** months_remaining - 1) / monthly_return
                additional_sip_required = shortfall / future_value_factor
            else:
                additional_sip_required = shortfall / months_remaining
        
        # AI-powered progress analysis
        progress_analysis_prompt = f"""
Analyze this financial goal progress for an Indian investor:

GOAL: {goal.get('name', 'Financial Goal')}
TARGET: ₹{target_amount:,} by {target_date}
TIME REMAINING: {years_remaining:.1f} years ({months_remaining} months)

CURRENT STATUS:
- Total Invested: ₹{total_invested:,}
- Current Value: ₹{total_current_value:,}
- Progress: {progress_percentage:.1f}% of target
- Monthly SIP: ₹{monthly_sip_total:,}

PROJECTIONS:
- Projected Corpus: ₹{projected_corpus:,}
- Shortfall: ₹{shortfall:,}
- Additional SIP Needed: ₹{additional_sip_required:,.0f}

Provide analysis on:
1. PROGRESS ASSESSMENT: Is the investor on track to meet the goal?
2. COURSE CORRECTION: What changes are needed if any?
3. OPTIMIZATION: Ways to accelerate goal achievement
4. RISK FACTORS: Potential obstacles and mitigation
5. MILESTONE PLANNING: Key checkpoints for tracking
6. ALTERNATIVE STRATEGIES: Other approaches to consider

Be specific and actionable.
"""
        
        # Get AI analysis
        try:
            ai_analysis = await asyncio.wait_for(
                run_blocking(MODEL_FUNCTIONS[0][1], progress_analysis_prompt),
                timeout=25
            )
        except Exception as e:
            logger.warning(f"AI progress analysis failed: {str(e)}")
            ai_analysis = "AI analysis temporarily unavailable"
        
        # Generate status and recommendations
        if progress_percentage >= 100:
            status = "Goal Achieved"
            urgency = "none"
        elif projected_corpus >= target_amount * 0.95:
            status = "On Track"
            urgency = "low"
        elif projected_corpus >= target_amount * 0.85:
            status = "Slightly Behind"
            urgency = "medium"
        elif projected_corpus >= target_amount * 0.70:
            status = "Behind Track"
            urgency = "high"
        else:
            status = "Significantly Behind"
            urgency = "critical"
        
        recommendations = []
        
        if shortfall > 0:
            recommendations.append(f"Increase monthly SIP by ₹{additional_sip_required:,.0f} to meet goal")
            
            if additional_sip_required > monthly_sip_total * 0.5:
                recommendations.append("Consider extending goal timeline or reducing target amount")
            
            recommendations.append("Look for additional income sources or reduce expenses")
            recommendations.append("Consider step-up SIP with salary increments")
        
        if years_remaining < 3:
            recommendations.append("Consider shifting to less volatile funds as goal approaches")
        
        if len(current_investments) < 2:
            recommendations.append("Diversify across different fund categories")
        
        return JSONResponse(content={
            "success": True,
            "goal_progress": {
                "goal_details": goal,
                "progress_summary": {
                    "current_progress_percentage": round(progress_percentage, 2),
                    "projected_achievement_percentage": round((projected_corpus / target_amount) * 100, 2) if target_amount > 0 else 0,
                    "status": status,
                    "urgency_level": urgency,
                    "months_remaining": months_remaining,
                    "years_remaining": round(years_remaining, 1)
                },
                "financial_metrics": {
                    "total_invested": total_invested,
                    "current_value": total_current_value,
                    "gains_so_far": total_current_value - total_invested,
                    "projected_corpus": round(projected_corpus),
                    "shortfall_amount": round(shortfall),
                    "surplus_amount": round(surplus),
                    "monthly_sip_current": monthly_sip_total,
                    "additional_sip_required": round(additional_sip_required)
                },
                "ai_analysis": ai_analysis,
                "recommendations": recommendations,
                "milestones": [
                    {
                        "milestone": "25% of goal",
                        "target_amount": target_amount * 0.25,
                        "achieved": total_current_value >= target_amount * 0.25,
                        "projected_date": (datetime.now() + pd.DateOffset(months=int(months_remaining * 0.25))).isoformat()
                    },
                    {
                        "milestone": "50% of goal", 
                        "target_amount": target_amount * 0.50,
                        "achieved": total_current_value >= target_amount * 0.50,
                        "projected_date": (datetime.now() + pd.DateOffset(months=int(months_remaining * 0.50))).isoformat()
                    },
                    {
                        "milestone": "75% of goal",
                        "target_amount": target_amount * 0.75,
                        "achieved": total_current_value >= target_amount * 0.75,
                        "projected_date": (datetime.now() + pd.DateOffset(months=int(months_remaining * 0.75))).isoformat()
                    }
                ],
                "next_review_date": (datetime.now() + pd.DateOffset(months=3)).isoformat()
            },
            "generated_at": datetime.now().isoformat()
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error in goal progress tracking")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": str(e),
                "message": "Failed to track goal progress. Please try again."
            }
        )

# Risk Profile Calculator for Indian Context
class IndianRiskProfileCalculator:
    """
    Risk Profile Calculator tailored for Indian retail investors
    considering local market conditions, tax implications, and investment culture.
    """
    
    QUESTIONNAIRE = [
        {
            "id": "age",
            "question": "What is your age?",
            "type": "range",
            "options": [
                {"value": "18-25", "score": 5, "label": "18-25 years"},
                {"value": "26-35", "score": 4, "label": "26-35 years"},
                {"value": "36-45", "score": 3, "label": "36-45 years"},
                {"value": "46-55", "score": 2, "label": "46-55 years"},
                {"value": "55+", "score": 1, "label": "Above 55 years"}
            ],
            "weight": 0.15
        },
        {
            "id": "investment_horizon",
            "question": "What is your primary investment time horizon?",
            "type": "single",
            "options": [
                {"value": "less_than_2", "score": 1, "label": "Less than 2 years"},
                {"value": "2_to_5", "score": 2, "label": "2 to 5 years"},
                {"value": "5_to_10", "score": 3, "label": "5 to 10 years"},
                {"value": "10_to_20", "score": 4, "label": "10 to 20 years"},
                {"value": "more_than_20", "score": 5, "label": "More than 20 years"}
            ],
            "weight": 0.20
        },
        {
            "id": "income_stability",
            "question": "How would you describe your income stability?",
            "type": "single",
            "options": [
                {"value": "very_stable", "score": 5, "label": "Very stable with regular increments"},
                {"value": "stable", "score": 4, "label": "Stable government/corporate job"},
                {"value": "moderate", "score": 3, "label": "Moderate with occasional fluctuations"},
                {"value": "variable", "score": 2, "label": "Variable (business/freelance)"},
                {"value": "uncertain", "score": 1, "label": "Uncertain or irregular"}
            ],
            "weight": 0.15
        },
        {
            "id": "emergency_fund",
            "question": "Do you have an emergency fund covering 6-12 months of expenses?",
            "type": "single",
            "options": [
                {"value": "yes_12_months", "score": 5, "label": "Yes, 12+ months covered"},
                {"value": "yes_6_months", "score": 4, "label": "Yes, 6-12 months covered"},
                {"value": "partial", "score": 3, "label": "Partially covered (3-6 months)"},
                {"value": "minimal", "score": 2, "label": "Minimal coverage (1-3 months)"},
                {"value": "no", "score": 1, "label": "No emergency fund"}
            ],
            "weight": 0.15
        },
        {
            "id": "risk_tolerance",
            "question": "If your investment portfolio declined 30% in a year, what would you do?",
            "type": "single",
            "options": [
                {"value": "buy_more", "score": 5, "label": "Buy more to take advantage of low prices"},
                {"value": "hold_steady", "score": 4, "label": "Hold steady and wait for recovery"},
                {"value": "slightly_concerned", "score": 3, "label": "Feel concerned but continue investing"},
                {"value": "reduce_investments", "score": 2, "label": "Reduce future investments"},
                {"value": "sell_all", "score": 1, "label": "Sell everything to prevent further losses"}
            ],
            "weight": 0.25
        },
        {
            "id": "investment_experience",
            "question": "What is your experience with investments in India?",
            "type": "single",
            "options": [
                {"value": "expert", "score": 5, "label": "Expert (10+ years in mutual funds/stocks)"},
                {"value": "experienced", "score": 4, "label": "Experienced (5-10 years)"},
                {"value": "intermediate", "score": 3, "label": "Intermediate (2-5 years)"},
                {"value": "beginner", "score": 2, "label": "Beginner (less than 2 years)"},
                {"value": "none", "score": 1, "label": "No investment experience"}
            ],
            "weight": 0.10
        }
    ]
    
    RISK_PROFILES = {
        "conservative": {
            "range": (1.0, 2.4),
            "description": "Conservative Investor",
            "characteristics": [
                "Prefers capital preservation over growth",
                "Comfortable with FD and debt fund returns (6-8%)",
                "Cannot tolerate significant portfolio fluctuations",
                "Suitable for goals within 3 years"
            ],
            "recommended_allocation": {
                "equity": 20,
                "debt": 70,
                "gold": 10
            },
            "expected_return": "7-9% annually",
            "risk_level": "Low",
            "suitable_products": [
                "Debt Mutual Funds",
                "Fixed Deposits",
                "Conservative Hybrid Funds",
                "Liquid Funds",
                "Government Bonds"
            ]
        },
        "moderate": {
            "range": (2.4, 3.6),
            "description": "Moderate Investor",
            "characteristics": [
                "Balanced approach between growth and stability",
                "Can tolerate moderate volatility for better returns",
                "Suitable for medium-term goals (3-7 years)",
                "Open to learning about different investment options"
            ],
            "recommended_allocation": {
                "equity": 60,
                "debt": 30,
                "gold": 10
            },
            "expected_return": "10-13% annually",
            "risk_level": "Medium",
            "suitable_products": [
                "Balanced Advantage Funds",
                "Large Cap Equity Funds",
                "Hybrid Funds",
                "ELSS (Tax Saving Funds)",
                "Index Funds"
            ]
        },
        "aggressive": {
            "range": (3.6, 5.0),
            "description": "Aggressive Investor",
            "characteristics": [
                "Focused on long-term wealth creation",
                "Can handle high volatility for superior returns",
                "Suitable for long-term goals (7+ years)",
                "Willing to take calculated risks"
            ],
            "recommended_allocation": {
                "equity": 80,
                "debt": 10,
                "gold": 10
            },
            "expected_return": "14-18% annually",
            "risk_level": "High",
            "suitable_products": [
                "Mid Cap and Small Cap Funds",
                "Sectoral Funds",
                "International Equity Funds",
                "Direct Equity Investments",
                "Growth-oriented Mutual Funds"
            ]
        }
    }
    
    @classmethod
    def calculate_risk_score(cls, responses: Dict[str, str]) -> Dict[str, Any]:
        """Calculate risk score based on questionnaire responses."""
        total_score = 0.0
        total_weight = 0.0
        detailed_scores = {}
        
        for question in cls.QUESTIONNAIRE:
            question_id = question["id"]
            user_response = responses.get(question_id)
            
            if not user_response:
                continue
            
            # Find matching option
            selected_option = None
            for option in question["options"]:
                if option["value"] == user_response:
                    selected_option = option
                    break
            
            if selected_option:
                weighted_score = selected_option["score"] * question["weight"]
                total_score += weighted_score
                total_weight += question["weight"]
                
                detailed_scores[question_id] = {
                    "question": question["question"],
                    "response": selected_option["label"],
                    "score": selected_option["score"],
                    "weight": question["weight"],
                    "weighted_score": weighted_score
                }
        
        # Normalize score to 1-5 scale
        normalized_score = total_score / total_weight if total_weight > 0 else 2.5
        
        # Determine risk profile
        risk_profile = "moderate"  # default
        for profile_name, profile_data in cls.RISK_PROFILES.items():
            min_score, max_score = profile_data["range"]
            if min_score <= normalized_score <= max_score:
                risk_profile = profile_name
                break
        
        profile_data = cls.RISK_PROFILES[risk_profile]
        
        return {
            "risk_score": round(normalized_score, 2),
            "risk_profile": risk_profile,
            "profile_description": profile_data["description"],
            "characteristics": profile_data["characteristics"],
            "recommended_allocation": profile_data["recommended_allocation"],
            "expected_return": profile_data["expected_return"],
            "risk_level": profile_data["risk_level"],
            "suitable_products": profile_data["suitable_products"],
            "detailed_scores": detailed_scores,
            "assessment_date": datetime.now().isoformat(),
            "validity_months": 12
        }
    
    @classmethod
    def get_questionnaire(cls) -> List[Dict[str, Any]]:
        """Get the risk assessment questionnaire."""
        return cls.QUESTIONNAIRE

# MF API Service for real mutual fund data
class MutualFundDataService:
    """
    Service to fetch real mutual fund data from mfapi.in
    """
    
    BASE_URL = "https://api.mfapi.in"
    
    @classmethod
    async def get_all_schemes(cls) -> List[Dict[str, Any]]:
        """Fetch all mutual fund schemes."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{cls.BASE_URL}/mf")
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"Failed to fetch schemes: {response.status_code}")
                    return []
        except Exception as e:
            logger.error(f"Error fetching MF schemes: {str(e)}")
            return []
    
    @classmethod
    async def get_scheme_details(cls, scheme_code: str) -> Dict[str, Any]:
        """Fetch scheme details and NAV history."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{cls.BASE_URL}/mf/{scheme_code}")
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"Failed to fetch scheme {scheme_code}: {response.status_code}")
                    return {}
        except Exception as e:
            logger.error(f"Error fetching scheme {scheme_code}: {str(e)}")
            return {}
    
    @classmethod
    def calculate_returns(cls, nav_data: List[Dict[str, Any]], periods: List[int] = [365, 1095, 1825]) -> Dict[str, float]:
        """Calculate returns for given periods (in days)."""
        returns = {}
        
        if not nav_data or len(nav_data) < 2:
            return returns
        
        try:
            # Sort by date (most recent first)
            sorted_data = sorted(nav_data, key=lambda x: datetime.strptime(x['date'], '%d-%m-%Y'), reverse=True)
            current_nav = float(sorted_data[0]['nav'])
            
            for days in periods:
                target_date = datetime.now() - pd.Timedelta(days=days)
                
                # Find closest NAV to target date
                closest_nav_data = None
                min_diff = float('inf')
                
                for nav_entry in sorted_data:
                    nav_date = datetime.strptime(nav_entry['date'], '%d-%m-%Y')
                    diff = abs((nav_date - target_date).days)
                    if diff < min_diff:
                        min_diff = diff
                        closest_nav_data = nav_entry
                
                if closest_nav_data:
                    old_nav = float(closest_nav_data['nav'])
                    if old_nav > 0:
                        period_return = ((current_nav - old_nav) / old_nav) * 100
                        
                        if days == 365:
                            returns['1yr'] = round(period_return, 2)
                        elif days == 1095:
                            # Annualized 3-year return
                            annualized_return = ((current_nav / old_nav) ** (365 / days) - 1) * 100
                            returns['3yr'] = round(annualized_return, 2)
                        elif days == 1825:
                            # Annualized 5-year return
                            annualized_return = ((current_nav / old_nav) ** (365 / days) - 1) * 100
                            returns['5yr'] = round(annualized_return, 2)
        
        except Exception as e:
            logger.error(f"Error calculating returns: {str(e)}")
        
        return returns
    
    @classmethod
    async def get_top_funds_by_category(cls, category_filter: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top performing funds by category."""
        try:
            all_schemes = await cls.get_all_schemes()
            
            # Filter by category
            filtered_schemes = [
                scheme for scheme in all_schemes 
                if category_filter.lower() in scheme.get('schemeName', '').lower()
            ]
            
            # Get detailed data for top schemes
            detailed_funds = []
            for scheme in filtered_schemes[:limit * 2]:  # Fetch more to account for data issues
                scheme_data = await cls.get_scheme_details(scheme['schemeCode'])
                if scheme_data and scheme_data.get('data'):
                    nav_data = scheme_data['data']
                    returns = cls.calculate_returns(nav_data)
                    
                    if returns:  # Only include if we have return data
                        fund_info = {
                            "scheme_code": scheme['schemeCode'],
                            "scheme_name": scheme['schemeName'],
                            "current_nav": float(nav_data[0]['nav']) if nav_data else 0,
                            "nav_date": nav_data[0]['date'] if nav_data else '',
                            "returns": returns,
                            "category": category_filter
                        }
                        detailed_funds.append(fund_info)
                
                if len(detailed_funds) >= limit:
                    break
            
            # Sort by 3-year returns if available, otherwise by 1-year returns
            detailed_funds.sort(
                key=lambda x: x['returns'].get('3yr', x['returns'].get('1yr', 0)), 
                reverse=True
            )
            
            return detailed_funds[:limit]
            
        except Exception as e:
            logger.error(f"Error fetching top funds for category {category_filter}: {str(e)}")
            return []

# Enhanced Investment Plan Generator with real data
class InvestmentPlanGenerator:
    """
    Enhanced Investment Plan Generator that creates detailed, actionable investment strategies
    using real mutual fund data from mfapi.in
    """
    
    def __init__(self):
        self.mf_service = MutualFundDataService()
    
    async def generate_investment_plan(self, goals: List[Dict[str, Any]], risk_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Generate investment plan based on goals and risk profile using real MF data."""
        if not goals:
            return {"error": "No goals provided"}
        
        try:
            # Calculate aggregate metrics
            total_target = sum(goal.get("target_amount", 0) for goal in goals)
            total_current = sum(goal.get("current_amount", 0) for goal in goals)
            remaining_amount = total_target - total_current
            
            # Calculate required monthly SIP
            monthly_sip_needed = await self._calculate_total_sip_requirement(goals)
            
            # Get risk profile allocation
            risk_allocation = risk_profile.get("recommended_allocation", {"equity": 60, "debt": 30, "gold": 10})
            
            # Generate specific instrument recommendations with real data
            instrument_recommendations = await self._generate_real_fund_recommendations(
                risk_allocation, remaining_amount, monthly_sip_needed
            )
            
            # Generate goal-specific mapping
            goal_mapping = await self._map_goals_to_real_instruments(goals, instrument_recommendations)
            
            return {
                "investment_plan": {
                    "overview": {
                        "risk_profile": risk_profile.get("risk_profile", "moderate"),
                        "total_investment_needed": remaining_amount,
                        "monthly_sip_required": monthly_sip_needed,
                        "expected_annual_return": risk_profile.get("expected_return", "10-13% annually"),
                        "risk_level": risk_profile.get("risk_level", "Medium")
                    },
                    "asset_allocation": risk_allocation,
                    "instrument_recommendations": instrument_recommendations,
                    "goal_mapping": goal_mapping,
                    "tax_optimization": self._generate_tax_strategy(),
                    "monitoring_strategy": {
                        "review_frequency": "Quarterly",
                        "rebalancing_threshold": "5% deviation from target allocation",
                        "performance_benchmark": "Category average and benchmark indices",
                        "key_metrics_to_track": [
                            "NAV growth",
                            "Portfolio allocation vs target",
                            "Goal progress tracking",
                            "Tax implications"
                        ]
                    }
                },
                "generated_at": datetime.now().isoformat(),
                "data_source": "mfapi.in",
                "disclaimer": "Past performance does not guarantee future results. Please consult with a financial advisor."
            }
            
        except Exception as e:
            logger.error(f"Error generating investment plan: {str(e)}")
            return {
                "error": f"Failed to generate investment plan: {str(e)}",
                "generated_at": datetime.now().isoformat()
            }
    
    async def _calculate_total_sip_requirement(self, goals: List[Dict[str, Any]]) -> float:
        """Calculate total monthly SIP required across all goals with proper financial math."""
        total_sip = 0
        
        for goal in goals:
            remaining = goal.get("target_amount", 0) - goal.get("current_amount", 0)
            target_date = goal.get("target_date")
            
            if remaining <= 0:
                continue
                
            if target_date:
                try:
                    # Parse target date
                    if isinstance(target_date, str):
                        if target_date.endswith('Z'):
                            target_dt = datetime.fromisoformat(target_date.replace('Z', '+00:00'))
                        else:
                            target_dt = datetime.fromisoformat(target_date)
                    else:
                        target_dt = target_date
                    
                    months_remaining = max(1, (target_dt.year - datetime.now().year) * 12 + 
                                         (target_dt.month - datetime.now().month))
                    
                    # Use SIP formula: FV = PMT * [((1 + r)^n - 1) / r]
                    # Where FV = Future Value (remaining amount), PMT = SIP amount, r = monthly return, n = months
                    expected_annual_return = 0.12  # 12% assumption
                    monthly_return = expected_annual_return / 12
                    
                    if months_remaining > 0 and monthly_return > 0:
                        # Calculate required SIP using future value of annuity formula
                        future_value_factor = ((1 + monthly_return) ** months_remaining - 1) / monthly_return
                        required_sip = remaining / future_value_factor
                        total_sip += max(500, required_sip)  # Minimum 500 per goal
                    else:
                        # If very short term, just divide by months
                        total_sip += remaining / max(1, months_remaining)
                        
                except Exception as e:
                    logger.error(f"Error calculating SIP for goal {goal.get('name', 'unnamed')}: {str(e)}")
                    # Fallback calculation
                    total_sip += remaining / 60  # Assume 5 years
            else:
                # Default to 5 years if no target date
                total_sip += remaining / 60
        
        return round(total_sip, 0)
    
    async def _generate_real_fund_recommendations(self, allocation: Dict[str, int], 
                                                total_amount: float, monthly_sip: float) -> List[Dict[str, Any]]:
        """Generate recommendations using real mutual fund data."""
        recommendations = []
        
        try:
            # Equity allocation
            equity_percent = allocation.get("equity", 60) / 100
            equity_amount = total_amount * equity_percent
            equity_monthly = monthly_sip * equity_percent
            
            if equity_amount > 0:
                # Get real large cap funds
                large_cap_funds = await self.mf_service.get_top_funds_by_category("Large Cap", 5)
                if large_cap_funds:
                    best_large_cap = large_cap_funds[0]  # Top performer
                    
                    recommendations.append({
                        "scheme_code": best_large_cap["scheme_code"],
                        "instrument_name": best_large_cap["scheme_name"],
                        "category": "Equity",
                        "subcategory": "Large Cap Equity",
                        "current_nav": best_large_cap["current_nav"],
                        "lump_sum_allocation": round(equity_amount * 0.7, 0),
                        "monthly_sip_allocation": round(equity_monthly * 0.7, 0),
                        "percentage_of_portfolio": round(equity_percent * 70, 1),
                        "historical_returns": best_large_cap["returns"],
                        "nav_date": best_large_cap["nav_date"],
                        "rationale": "Top-performing large cap fund for stable equity exposure"
                    })
                
                # Add mid-cap for aggressive profiles
                if allocation.get("equity", 60) >= 70:
                    mid_cap_funds = await self.mf_service.get_top_funds_by_category("Mid Cap", 3)
                    if mid_cap_funds:
                        best_mid_cap = mid_cap_funds[0]
                        
                        recommendations.append({
                            "scheme_code": best_mid_cap["scheme_code"],
                            "instrument_name": best_mid_cap["scheme_name"],
                            "category": "Equity",
                            "subcategory": "Mid Cap Equity",
                            "current_nav": best_mid_cap["current_nav"],
                            "lump_sum_allocation": round(equity_amount * 0.3, 0),
                            "monthly_sip_allocation": round(equity_monthly * 0.3, 0),
                            "percentage_of_portfolio": round(equity_percent * 30, 1),
                            "historical_returns": best_mid_cap["returns"],
                            "nav_date": best_mid_cap["nav_date"],
                            "rationale": "Higher growth potential through mid-cap exposure"
                        })
            
            # Debt allocation
            debt_percent = allocation.get("debt", 30) / 100
            debt_amount = total_amount * debt_percent
            debt_monthly = monthly_sip * debt_percent
            
            if debt_amount > 0:
                # Get ELSS funds for tax saving
                elss_funds = await self.mf_service.get_top_funds_by_category("ELSS", 3)
                if elss_funds:
                    best_elss = elss_funds[0]
                    elss_amount = min(debt_amount * 0.6, 150000)  # Max 1.5L for 80C
                    
                    recommendations.append({
                        "scheme_code": best_elss["scheme_code"],
                        "instrument_name": best_elss["scheme_name"],
                        "category": "Tax Saving",
                        "subcategory": "ELSS",
                        "current_nav": best_elss["current_nav"],
                        "lump_sum_allocation": round(elss_amount, 0),
                        "monthly_sip_allocation": round(min(debt_monthly * 0.6, 12500), 0),
                        "percentage_of_portfolio": round((elss_amount / total_amount) * 100, 1),
                        "historical_returns": best_elss["returns"],
                        "nav_date": best_elss["nav_date"],
                        "rationale": "Tax-saving equity fund with Section 80C benefits",
                        "tax_benefit": "Up to ₹46,800 tax saving annually (at 30% tax bracket)",
                        "lock_in_period": "3 years"
                    })
                
                # Get debt funds
                debt_funds = await self.mf_service.get_top_funds_by_category("Debt", 3)
                if debt_funds:
                    best_debt = debt_funds[0]
                    remaining_debt = debt_amount - (elss_amount if elss_funds else 0)
                    
                    if remaining_debt > 0:
                        recommendations.append({
                            "scheme_code": best_debt["scheme_code"],
                            "instrument_name": best_debt["scheme_name"],
                            "category": "Debt",
                            "subcategory": "Debt Fund",
                            "current_nav": best_debt["current_nav"],
                            "lump_sum_allocation": round(remaining_debt, 0),
                            "monthly_sip_allocation": round(debt_monthly * 0.4, 0),
                            "percentage_of_portfolio": round((remaining_debt / total_amount) * 100, 1),
                            "historical_returns": best_debt["returns"],
                            "nav_date": best_debt["nav_date"],
                            "rationale": "Stable income generation with lower volatility"
                        })
        
        except Exception as e:
            logger.error(f"Error generating real fund recommendations: {str(e)}")
            # Return empty list if there's an error
            recommendations = []
        
        return recommendations
    
    async def _map_goals_to_real_instruments(self, goals: List[Dict[str, Any]], 
                                           recommendations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Map individual goals to specific real instruments based on time horizon."""
        goal_mapping = []
        
        for goal in goals:
            target_date = goal.get("target_date")
            if not target_date:
                continue
            
            try:
                if isinstance(target_date, str):
                    if target_date.endswith('Z'):
                        target_dt = datetime.fromisoformat(target_date.replace('Z', '+00:00'))
                    else:
                        target_dt = datetime.fromisoformat(target_date)
                else:
                    target_dt = target_date
                    
                years_remaining = (target_dt - datetime.now()).days / 365
                
                # Filter recommendations based on time horizon
                suitable_instruments = []
                if years_remaining < 3:
                    # Conservative for short term - prefer debt funds
                    suitable_instruments = [r for r in recommendations 
                                          if r.get("category") in ["Debt", "Tax Saving"]]
                elif years_remaining < 7:
                    # Balanced for medium term - all except high-risk
                    suitable_instruments = [r for r in recommendations 
                                          if r.get("subcategory") != "Mid Cap Equity"]
                else:
                    # All instruments for long term
                    suitable_instruments = recommendations
                
                # Calculate required investment for this goal
                remaining_amount = goal.get("target_amount", 0) - goal.get("current_amount", 0)
                monthly_sip = await self._calculate_goal_specific_sip(goal)
                
                goal_mapping.append({
                    "goal_name": goal.get("name"),
                    "target_amount": goal.get("target_amount", 0),
                    "current_amount": goal.get("current_amount", 0),
                    "remaining_amount": remaining_amount,
                    "time_horizon": f"{years_remaining:.1f} years",
                    "monthly_sip_required": monthly_sip,
                    "recommended_instruments": [
                        {
                            "name": r["instrument_name"],
                            "category": r["category"],
                            "allocation_percentage": round(100 / len(suitable_instruments), 1) if suitable_instruments else 0,
                            "monthly_sip": round(monthly_sip / len(suitable_instruments), 0) if suitable_instruments else 0,
                            "scheme_code": r.get("scheme_code", ""),
                            "current_nav": r.get("current_nav", 0),
                            "historical_returns": r.get("historical_returns", {})
                        } for r in suitable_instruments[:3]
                    ],
                    "strategy": self._get_strategy_for_timeline(years_remaining),
                    "priority": goal.get("priority", "medium")
                })
                
            except Exception as e:
                logger.error(f"Error mapping goal {goal.get('name', 'unnamed')}: {str(e)}")
                continue
        
        return goal_mapping
    
    async def _calculate_goal_specific_sip(self, goal: Dict[str, Any]) -> float:
        """Calculate SIP required for a specific goal."""
        remaining = goal.get("target_amount", 0) - goal.get("current_amount", 0)
        target_date = goal.get("target_date")
        
        if remaining <= 0 or not target_date:
            return 0
        
        try:
            if isinstance(target_date, str):
                if target_date.endswith('Z'):
                    target_dt = datetime.fromisoformat(target_date.replace('Z', '+00:00'))
                else:
                    target_dt = datetime.fromisoformat(target_date)
            else:
                target_dt = target_date
                
            months_remaining = max(1, (target_dt.year - datetime.now().year) * 12 + 
                                 (target_dt.month - datetime.now().month))
            
            # Use SIP formula with 12% expected return
            monthly_return = 0.12 / 12
            future_value_factor = ((1 + monthly_return) ** months_remaining - 1) / monthly_return
            required_sip = remaining / future_value_factor
            
            return round(max(500, required_sip), 0)
            
        except Exception as e:
            logger.error(f"Error calculating SIP for goal: {str(e)}")
            return round(remaining / 60, 0)  # Fallback to 5-year average
    
    def _get_strategy_for_timeline(self, years: float) -> str:
        """Get investment strategy based on timeline."""
        if years < 2:
            return "Capital preservation through liquid and ultra-short term funds"
        elif years < 5:
            return "Balanced approach with gradual shift to debt as goal approaches"
        elif years < 10:
            return "Growth-oriented with equity focus and periodic rebalancing"
        else:
            return "Aggressive growth strategy with maximum equity allocation"
    
    def _generate_tax_strategy(self) -> Dict[str, Any]:
        """Generate comprehensive tax optimization strategy."""
        return {
            "section_80c": {
                "instruments": ["ELSS Mutual Funds", "PPF", "NSC", "Tax Saver FDs"],
                "annual_limit": 150000,
                "recommended_allocation": "ELSS funds for growth + tax benefits",
                "tax_savings": "Up to ₹46,800 annually at 30% tax bracket"
            },
            "section_80ccd": {
                "instrument": "NPS (National Pension System)",
                "additional_limit": 50000,
                "tax_savings": "Up to ₹15,600 additional tax savings"
            },
            "capital_gains_optimization": {
                "equity_ltcg": "Hold equity funds >1 year for 10% tax on gains >₹1L",
                "debt_indexation": "Hold debt funds >3 years for indexation benefits",
                "tax_loss_harvesting": "Book losses to offset gains, especially in March"
            },
            "systematic_withdrawal": {
                "strategy": "Use SWP for tax-efficient regular income",
                "benefit": "Only capital gains portion taxed, not entire withdrawal"
            }
        }

# Utility functions
def _serialize_for_json(obj):
    """Custom serializer for objects that aren't JSON serializable by default"""
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    elif isinstance(obj, decimal.Decimal):
        return float(obj)
    elif hasattr(obj, '__dict__'):
        return obj.__dict__
    else:
        return str(obj)

async def run_blocking(func, *args, **kwargs):
    """Run a blocking function in an executor so it doesn't block asyncio."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(executor, lambda: func(*args, **kwargs))

# Market Context Functions
async def get_market_context(limit=20) -> Dict[str, Any]:
    """Fetch latest Indian market news and summary."""
    try:
        news_items = await indian_news_service.get_indian_financial_news(limit)
        market_summary = await indian_news_service.get_indian_market_summary()
        return {
            "summary": market_summary,
            "sample_news": [
                {
                    "title": n.get("title"),
                    "summary": n.get("summary"),
                    "sentiment": n.get("sentiment_label"),
                    "impact": n.get("market_impact"),
                    "source": n.get("source"),
                    "published_date": n.get("published_date")
                } for n in news_items[:10]
            ],
            "market_indices": {
                "nifty_50": "Latest Nifty 50 trends",
                "sensex": "BSE Sensex movements",
                "bank_nifty": "Banking sector performance"
            },
            "economic_indicators": {
                "inflation": "Current inflation rate",
                "interest_rates": "RBI policy rates",
                "gdp_growth": "Economic growth indicators"
            }
        }
    except Exception as e:
        logger.error(f"Error fetching market context: {str(e)}")
        return {
            "summary": "Market context unavailable",
            "sample_news": [],
            "market_indices": {},
            "economic_indicators": {}
        }

def _now_iso() -> str:
    """Return current time in ISO format."""
    return datetime.utcnow().isoformat()

# Risk Profile Assessment Endpoint
@router.post("/risk-profile")
async def assess_risk_profile(assessment_data: Dict[str, Any]):
    """
    Assess user's risk profile based on questionnaire responses.
    Expected request format:
    {
      "responses": {
        "age": "26-35",
        "investment_horizon": "5_to_10",
        "income_stability": "stable",
        "emergency_fund": "yes_6_months",
        "risk_tolerance": "hold_steady",
        "investment_experience": "intermediate"
      },
      "user_profile": {
        "name": "John Doe",
        "email": "john@example.com"
      }
    }
    """
    try:
        responses = assessment_data.get("responses", {})
        user_profile = assessment_data.get("user_profile", {})
        
        if not responses:
            raise HTTPException(status_code=400, detail="Questionnaire responses are required")
        
        # Validate required questions are answered
        required_questions = ["age", "investment_horizon", "risk_tolerance"]
        missing_questions = [q for q in required_questions if q not in responses]
        if missing_questions:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required responses: {', '.join(missing_questions)}"
            )
        
        # Calculate risk profile
        risk_assessment = IndianRiskProfileCalculator.calculate_risk_score(responses)
        
        # Add user context
        risk_assessment["user_profile"] = user_profile
        risk_assessment["completed_questions"] = len(responses)
        risk_assessment["total_questions"] = len(IndianRiskProfileCalculator.QUESTIONNAIRE)
        risk_assessment["completion_percentage"] = round(
            (len(responses) / len(IndianRiskProfileCalculator.QUESTIONNAIRE)) * 100,
            1
        )
        
        # Add validation warnings
        warnings = []
        if len(responses) < len(IndianRiskProfileCalculator.QUESTIONNAIRE):
            warnings.append(f"Only {len(responses)}/{len(IndianRiskProfileCalculator.QUESTIONNAIRE)} questions answered. Complete assessment for more accurate results.")
        
        if not user_profile.get("name"):
            warnings.append("User profile incomplete. Consider adding personal details for better tracking.")
        
        risk_assessment["warnings"] = warnings
        
        logger.info(f"Risk profile calculated: {risk_assessment['risk_profile']} (score: {risk_assessment['risk_score']}) for user {user_profile.get('name', 'anonymous')}")
        
        return JSONResponse(content={
            "success": True,
            "risk_assessment": risk_assessment,
            "next_steps": [
                "Review your risk profile and recommended allocation",
                "Define your financial goals with specific timelines",
                "Generate personalized investment plan using real mutual fund data",
                "Start systematic investment based on recommendations"
            ],
            "generated_at": datetime.now().isoformat()
        })
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error in risk profile assessment")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": str(e),
                "message": "Failed to assess risk profile. Please try again."
            }
        )

# Mutual Fund Data Endpoints
@router.get("/mutual-funds/categories")
async def get_fund_categories():
    """Get available mutual fund categories."""
    try:
        categories = [
            {
                "name": "Large Cap",
                "description": "Funds investing primarily in large-cap stocks",
                "risk_level": "Medium",
                "suitable_for": "Moderate to aggressive investors"
            },
            {
                "name": "Mid Cap",
                "description": "Funds investing primarily in mid-cap stocks",
                "risk_level": "High",
                "suitable_for": "Aggressive investors with long-term horizon"
            },
            {
                "name": "Small Cap",
                "description": "Funds investing primarily in small-cap stocks",
                "risk_level": "Very High",
                "suitable_for": "Aggressive investors willing to take high risks"
            },
            {
                "name": "ELSS",
                "description": "Equity Linked Savings Scheme with tax benefits",
                "risk_level": "Medium to High",
                "suitable_for": "Tax-saving investors with 3+ year horizon"
            },
            {
                "name": "Debt",
                "description": "Funds investing in debt securities",
                "risk_level": "Low to Medium",
                "suitable_for": "Conservative investors seeking stable returns"
            },
            {
                "name": "Hybrid",
                "description": "Funds investing in both equity and debt",
                "risk_level": "Medium",
                "suitable_for": "Balanced investors seeking diversification"
            }
        ]
        
        return JSONResponse(content={
            "success": True,
            "categories": categories,
            "total_categories": len(categories),
            "generated_at": datetime.now().isoformat()
        })
    except Exception as e:
        logger.exception("Error fetching fund categories")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": str(e),
                "message": "Failed to fetch fund categories. Please try again."
            }
        )

# Mutual Fund Search Endpoint
@router.get("/mutual-funds/search")
async def search_mutual_funds(query: str = Query(...), limit: int = 10):
    """
    Search for mutual funds based on a query string.
    """
    try:
        # Get all schemes
        all_schemes = await MutualFundDataService.get_all_schemes()
        
        # Filter schemes by name using regex for better matching
        pattern = re.compile(re.escape(query), re.IGNORECASE)
        matching_schemes = [
            scheme for scheme in all_schemes
            if pattern.search(scheme.get('schemeName', ''))
        ]
        
        # Fetch detailed data for the top matches
        detailed_funds = []
        for scheme in matching_schemes[:limit * 2]: # Fetch more in case some fail
            scheme_data = await MutualFundDataService.get_scheme_details(scheme['schemeCode'])
            if scheme_data and scheme_data.get('data'):
                nav_data = scheme_data['data']
                returns = MutualFundDataService.calculate_returns(nav_data)
                
                fund_info = {
                    "scheme_code": scheme['schemeCode'],
                    "scheme_name": scheme['schemeName'],
                    "current_nav": float(nav_data[0]['nav']) if nav_data else 0,
                    "nav_date": nav_data[0]['date'] if nav_data else '',
                    "returns": returns,
                    "isin": scheme.get('isin', ''),
                    "fund_house": scheme.get('fundHouse', ''),
                    "scheme_type": scheme.get('schemeType', '')
                }
                detailed_funds.append(fund_info)
            
            if len(detailed_funds) >= limit:
                break
        
        return JSONResponse(content={
            "success": True,
            "query": query,
            "results": detailed_funds,
            "total_results": len(detailed_funds),
            "generated_at": datetime.now().isoformat()
        })
    except Exception as e:
        logger.exception(f"Error searching for mutual funds with query '{query}'")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": str(e),
                "message": "Failed to search mutual funds. Please try again."
            }
        )

# Mutual Fund Details Endpoint
@router.get("/mutual-funds/{scheme_code}")
async def get_fund_details(scheme_code: str):
    """
    Get detailed information for a specific mutual fund scheme.
    """
    try:
        scheme_data = await MutualFundDataService.get_scheme_details(scheme_code)
        if not scheme_data:
            raise HTTPException(
                status_code=404,
                detail=f"Mutual fund with scheme code '{scheme_code}' not found."
            )
            
        nav_data = scheme_data.get('data', [])
        returns = MutualFundDataService.calculate_returns(nav_data)
        
        # Extract metadata from scheme_data
        scheme_info = scheme_data.get('meta', {})
        scheme_info['returns'] = returns
        scheme_info['nav_data'] = nav_data[:10]  # Return only recent 10 NAV points
        
        return JSONResponse(content={
            "success": True,
            "scheme_details": scheme_info,
            "generated_at": datetime.now().isoformat()
        })
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Error fetching details for scheme {scheme_code}")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": str(e),
                "message": "Failed to fetch scheme details. Please try again."
            }
        )
# Health Check Endpoint
@router.get("/health")
async def health_check():
    """
    Performs a health check of all internal and external services.
    """
    try:
        # Check mfapi.in status
        mf_api_status = "unreachable"
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(MutualFundDataService.BASE_URL)
                mf_api_status = "healthy" if response.status_code == 200 else "unhealthy"
        except Exception:
            pass # Keep as unreachable
            
        # Check indian news service status
        news_service_status = "unreachable"
        try:
            news_items = await indian_news_service.get_indian_financial_news(1)
            news_service_status = "healthy" if news_items is not None else "unhealthy"
        except Exception:
            pass # Keep as unreachable
            
        return JSONResponse(content={
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "services": {
                "mfapi_in": mf_api_status,
                "news_service": news_service_status,
                "risk_calculator": "operational",
                "investment_planner": "operational"
            },
            "features": [
                "Risk Profile Assessment",
                "Investment Plan Generation",
                "Real Mutual Fund Data",
                "Portfolio Analysis",
                "SIP Calculator",
                "Goal Progress Tracking"
            ],
            "data_sources": [
                "mfapi.in for mutual fund data",
                "Indian news service for market context"
            ]
        })
        
    except Exception as e:
        logger.exception("Error in health check")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
        )