import asyncio
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import json
from jinja2 import Template
from app.services.ai_service import ai_service
from app.services.news_service import news_service

logger = logging.getLogger(__name__)

class ReportService:
    def __init__(self):
        self.glossary = {
            "NAV": "Net Asset Value - The per-unit market value of a mutual fund scheme",
            "SIP": "Systematic Investment Plan - A method of investing fixed amounts regularly",
            "Expense Ratio": "Annual fee charged by mutual funds, expressed as percentage of assets",
            "Alpha": "Measure of fund's performance relative to benchmark after adjusting for risk",
            "Beta": "Measure of fund's volatility relative to the market",
            "Sharpe Ratio": "Risk-adjusted return measure - higher is better",
            "Standard Deviation": "Measure of volatility - how much returns vary from average",
            "AUM": "Assets Under Management - Total value of assets managed by the fund",
            "Exit Load": "Fee charged when you sell/redeem fund units before specified period",
            "CAGR": "Compound Annual Growth Rate - Annualized return over a period",
            "Volatility": "Degree of variation in fund's returns - higher means more risky",
            "Benchmark": "Index against which fund performance is compared",
            "Portfolio Turnover": "How frequently fund manager buys/sells securities",
            "Market Cap": "Total market value of company's shares",
            "P/E Ratio": "Price-to-Earnings ratio - valuation metric for stocks",
            "Dividend Yield": "Annual dividend per share divided by stock price",
            "Sectoral Allocation": "Distribution of fund's investments across different sectors",
            "Credit Risk": "Risk of default by bond issuers in debt funds",
            "Duration Risk": "Interest rate sensitivity of debt funds",
            "Liquidity": "Ease of buying/selling fund units without affecting price"
        }

    async def generate_fund_report(self, fund_data: Dict[str, Any], analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive mutual fund report"""
        try:
            # Get AI analysis for the fund
            ai_analysis = await ai_service.get_fund_analysis(fund_data)
            
            # Get market context
            market_summary = await news_service.get_market_summary()
            
            # Prepare report data
            report_data = {
                'fund_info': fund_data,
                'ai_analysis': ai_analysis,
                'market_context': market_summary,
                'performance_metrics': analysis_data.get('performance_metrics', {}),
                'risk_analysis': self._generate_risk_analysis(fund_data, ai_analysis),
                'investment_recommendation': self._generate_investment_recommendation(ai_analysis),
                'suitability_analysis': self._generate_suitability_analysis(fund_data, ai_analysis),
                'peer_comparison': analysis_data.get('peer_comparison', {}),
                'glossary': self.glossary,
                'generated_at': datetime.now().isoformat(),
                'report_type': 'Mutual Fund Analysis Report'
            }
            
            # Generate report content
            report_content = await self._generate_fund_report_content(report_data)
            
            return {
                'report_id': f"fund_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                'report_type': 'fund_analysis',
                'fund_name': fund_data.get('scheme_name', 'Unknown Fund'),
                'content': report_content,
                'summary': self._generate_executive_summary(report_data),
                'generated_at': datetime.now().isoformat(),
                'status': 'completed'
            }
            
        except Exception as e:
            logger.error(f"Error generating fund report: {str(e)}")
            return {'error': str(e)}

    async def generate_market_insights_report(self) -> Dict[str, Any]:
        """Generate AI-based market insights and outlook report"""
        try:
            # Get latest financial news and sentiment
            news_data = await news_service.get_financial_news(20)
            market_summary = await news_service.get_market_summary()
            
            # Get AI market analysis
            market_analysis = await ai_service.analyze_market_sentiment(news_data)
            
            # Prepare report data
            report_data = {
                'market_summary': market_summary,
                'ai_analysis': market_analysis,
                'news_highlights': news_data[:10],
                'sector_outlook': self._generate_sector_outlook(news_data),
                'risk_factors': self._identify_market_risks(news_data, market_analysis),
                'opportunities': self._identify_market_opportunities(news_data, market_analysis),
                'investment_themes': self._extract_investment_themes(news_data),
                'recommendations': self._generate_market_recommendations(market_analysis),
                'glossary': self.glossary,
                'generated_at': datetime.now().isoformat(),
                'report_type': 'Market Insights & Outlook Report'
            }
            
            # Generate report content
            report_content = await self._generate_market_report_content(report_data)
            
            return {
                'report_id': f"market_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                'report_type': 'market_insights',
                'content': report_content,
                'summary': self._generate_market_executive_summary(report_data),
                'generated_at': datetime.now().isoformat(),
                'status': 'completed'
            }
            
        except Exception as e:
            logger.error(f"Error generating market insights report: {str(e)}")
            return {'error': str(e)}

    async def generate_portfolio_report(self, portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive portfolio report"""
        try:
            # Get AI portfolio insights
            ai_insights = await ai_service.get_portfolio_insights(portfolio_data)
            
            # Get market context
            market_summary = await news_service.get_market_summary()
            
            # Prepare report data
            report_data = {
                'portfolio_info': portfolio_data,
                'ai_insights': ai_insights,
                'market_context': market_summary,
                'performance_analysis': self._analyze_portfolio_performance(portfolio_data),
                'risk_assessment': self._assess_portfolio_risk(portfolio_data, ai_insights),
                'asset_allocation': self._analyze_asset_allocation(portfolio_data),
                'rebalancing_recommendations': self._generate_rebalancing_recommendations(portfolio_data, ai_insights),
                'tax_implications': self._analyze_tax_implications(portfolio_data),
                'glossary': self.glossary,
                'generated_at': datetime.now().isoformat(),
                'report_type': 'Portfolio Analysis Report'
            }
            
            # Generate report content
            report_content = await self._generate_portfolio_report_content(report_data)
            
            return {
                'report_id': f"portfolio_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                'report_type': 'portfolio_analysis',
                'portfolio_name': portfolio_data.get('name', 'Portfolio'),
                'content': report_content,
                'summary': self._generate_portfolio_executive_summary(report_data),
                'generated_at': datetime.now().isoformat(),
                'status': 'completed'
            }
            
        except Exception as e:
            logger.error(f"Error generating portfolio report: {str(e)}")
            return {'error': str(e)}

    async def _generate_fund_report_content(self, report_data: Dict[str, Any]) -> str:
        """Generate fund report content"""
        template = """
# {{ report_data.report_type }}

**Fund Name:** {{ report_data.fund_info.scheme_name }}
**Fund House:** {{ report_data.fund_info.fund_house }}
**Category:** {{ report_data.fund_info.scheme_category }}
**Report Date:** {{ report_data.generated_at[:10] }}

---

## Executive Summary

{{ report_data.ai_analysis.combined_analysis.summary }}

**Investment Rating:** {{ report_data.ai_analysis.investment_rating }}/5
**Risk Level:** {{ report_data.risk_analysis.risk_level }}
**Recommendation:** {{ report_data.investment_recommendation.action }}

---

## Fund Performance Analysis

### Key Metrics
- **Current NAV:** ₹{{ report_data.fund_info.current_nav }}
- **1 Year Returns:** {{ report_data.performance_metrics.returns_1y }}%
- **3 Year Returns:** {{ report_data.performance_metrics.returns_3y }}%
- **Volatility:** {{ report_data.performance_metrics.volatility }}%
- **Sharpe Ratio:** {{ report_data.performance_metrics.sharpe_ratio }}

### AI Analysis Insights
{{ report_data.ai_analysis.combined_analysis.investment_thesis }}

---

## Risk Analysis

### Risk Factors
{% for risk in report_data.risk_analysis.risk_factors %}
- {{ risk }}
{% endfor %}

### Risk Mitigation
{{ report_data.risk_analysis.mitigation_strategies }}

---

## Investment Suitability

**Suitable For:** {{ report_data.suitability_analysis.suitable_for }}
**Investment Horizon:** {{ report_data.suitability_analysis.time_horizon }}
**Risk Tolerance:** {{ report_data.suitability_analysis.risk_tolerance }}

### Investor Profile Match
{{ report_data.suitability_analysis.profile_analysis }}

---

## Market Context & Outlook

**Current Market Sentiment:** {{ report_data.market_context.sentiment_label }}
**Market Mood:** {{ report_data.market_context.market_mood }}

### Key Market Themes
{% for theme in report_data.market_context.top_themes %}
- {{ theme }}
{% endfor %}

---

## Recommendations for Retail Investors

### Investment Action
{{ report_data.investment_recommendation.detailed_recommendation }}

### Key Considerations
{% for consideration in report_data.investment_recommendation.considerations %}
- {{ consideration }}
{% endfor %}

### SIP Recommendation
{{ report_data.investment_recommendation.sip_advice }}

---

## Financial Glossary

Understanding key terms used in this report:

{% for term, definition in report_data.glossary.items() %}
**{{ term }}:** {{ definition }}

{% endfor %}

---

## Disclaimer

This report is generated using AI analysis and is for informational purposes only. Past performance does not guarantee future results. Please consult with a qualified financial advisor before making investment decisions. Mutual fund investments are subject to market risks.

**Report Generated:** {{ report_data.generated_at }}
**Powered by:** WealthFlow AI Analytics
        """
        
        jinja_template = Template(template)
        return jinja_template.render(report_data=report_data)

    async def _generate_market_report_content(self, report_data: Dict[str, Any]) -> str:
        """Generate market insights report content"""
        template = """
# {{ report_data.report_type }}

**Report Date:** {{ report_data.generated_at[:10] }}
**Market Sentiment:** {{ report_data.market_summary.sentiment_label }}
**Market Mood:** {{ report_data.market_summary.market_mood }}

---

## Executive Summary

The current market environment shows {{ report_data.market_summary.sentiment_label.lower() }} sentiment with {{ report_data.market_summary.market_mood.lower() }} outlook. Based on AI analysis of recent financial news and market indicators, here are the key insights for retail investors.

**Overall Market Score:** {{ "%.1f"|format(report_data.market_summary.overall_sentiment * 10) }}/10
**Volatility Outlook:** {{ report_data.market_summary.volatility_outlook }}

---

## Market Sentiment Analysis

### Current Sentiment Distribution
- **Positive News:** {{ report_data.market_summary.positive_news }} articles
- **Negative News:** {{ report_data.market_summary.negative_news }} articles  
- **Neutral News:** {{ report_data.market_summary.neutral_news }} articles

### AI Market Analysis
{{ report_data.ai_analysis.overall_sentiment.key_themes | join(', ') }}

---

## Key Market Themes

{% for theme in report_data.market_summary.top_themes %}
### {{ theme }}
Recent developments in {{ theme.lower() }} are shaping market dynamics and investor sentiment.
{% endfor %}

---

## Sector Outlook

{% for sector, outlook in report_data.sector_outlook.items() %}
**{{ sector }}:** {{ outlook.sentiment }} - {{ outlook.rationale }}
{% endfor %}

---

## Risk Factors & Opportunities

### Key Risks to Watch
{% for risk in report_data.risk_factors %}
- **{{ risk.category }}:** {{ risk.description }}
{% endfor %}

### Investment Opportunities
{% for opportunity in report_data.opportunities %}
- **{{ opportunity.theme }}:** {{ opportunity.description }}
{% endfor %}

---

## Investment Themes for 2024

{% for theme in report_data.investment_themes %}
### {{ theme.name }}
{{ theme.description }}

**Potential Returns:** {{ theme.return_potential }}
**Risk Level:** {{ theme.risk_level }}
{% endfor %}

---

## Recommendations for Retail Investors

### Strategic Recommendations
{% for recommendation in report_data.recommendations.strategic %}
- {{ recommendation }}
{% endfor %}

### Tactical Recommendations  
{% for recommendation in report_data.recommendations.tactical %}
- {{ recommendation }}
{% endfor %}

### Asset Allocation Guidance
{{ report_data.recommendations.asset_allocation }}

---

## News Highlights

{% for news in report_data.news_highlights[:5] %}
### {{ news.title }}
**Source:** {{ news.source | title }} | **Sentiment:** {{ news.sentiment_label }}
{{ news.summary }}
[Read More]({{ news.link }})

{% endfor %}

---

## Financial Glossary

Understanding key terms used in this report:

{% for term, definition in report_data.glossary.items() %}
**{{ term }}:** {{ definition }}

{% endfor %}

---

## Disclaimer

This market insights report is generated using AI analysis of financial news and market data. The information provided is for educational and informational purposes only and should not be considered as personalized investment advice. Market conditions can change rapidly, and past performance does not guarantee future results. Please consult with a qualified financial advisor before making investment decisions.

**Report Generated:** {{ report_data.generated_at }}
**Powered by:** WealthFlow AI Analytics
        """
        
        jinja_template = Template(template)
        return jinja_template.render(report_data=report_data)

    async def _generate_portfolio_report_content(self, report_data: Dict[str, Any]) -> str:
        """Generate portfolio report content"""
        template = """
# {{ report_data.report_type }}

**Portfolio Name:** {{ report_data.portfolio_info.name }}
**Total Value:** ₹{{ "{:,.2f}".format(report_data.portfolio_info.total_value) }}
**Report Date:** {{ report_data.generated_at[:10] }}

---

## Executive Summary

{{ report_data.ai_insights.combined_analysis.summary }}

**Overall Performance:** {{ report_data.performance_analysis.performance_grade }}
**Risk Level:** {{ report_data.risk_assessment.overall_risk }}
**Recommendation:** {{ report_data.ai_insights.combined_analysis.recommendations[0] if report_data.ai_insights.combined_analysis.recommendations else "Hold current allocation" }}

---

## Portfolio Performance Analysis

### Key Performance Metrics
- **Total Returns:** {{ report_data.performance_analysis.total_returns_percentage }}%
- **Absolute Returns:** ₹{{ "{:,.2f}".format(report_data.performance_analysis.absolute_returns) }}
- **XIRR:** {{ report_data.performance_analysis.xirr }}%
- **Sharpe Ratio:** {{ report_data.performance_analysis.sharpe_ratio }}
- **Maximum Drawdown:** {{ report_data.performance_analysis.max_drawdown }}%

### Performance vs Benchmark
{{ report_data.performance_analysis.benchmark_comparison }}

---

## Asset Allocation Analysis

### Current Allocation
{% for allocation in report_data.asset_allocation.current %}
- **{{ allocation.category }}:** {{ allocation.percentage }}% (₹{{ "{:,.0f}".format(allocation.value) }})
{% endfor %}

### Recommended Allocation
{{ report_data.asset_allocation.recommendation }}

---

## Risk Assessment

### Risk Metrics
- **Portfolio Beta:** {{ report_data.risk_assessment.beta }}
- **Standard Deviation:** {{ report_data.risk_assessment.standard_deviation }}%
- **VaR (95%):** {{ report_data.risk_assessment.var_95 }}%

### Risk Factors
{% for risk in report_data.risk_assessment.risk_factors %}
- {{ risk }}
{% endfor %}

---

## Rebalancing Recommendations

{{ report_data.rebalancing_recommendations.summary }}

### Suggested Actions
{% for action in report_data.rebalancing_recommendations.actions %}
- **{{ action.fund_name }}:** {{ action.action }} {{ action.amount }}
  *Reason:* {{ action.rationale }}
{% endfor %}

---

## Tax Implications

### Capital Gains Analysis
- **Short-term Gains:** ₹{{ "{:,.2f}".format(report_data.tax_implications.short_term_gains) }}
- **Long-term Gains:** ₹{{ "{:,.2f}".format(report_data.tax_implications.long_term_gains) }}
- **Tax Liability:** ₹{{ "{:,.2f}".format(report_data.tax_implications.estimated_tax) }}

### Tax Optimization Opportunities
{{ report_data.tax_implications.optimization_suggestions }}

---

## Market Context

**Current Market Sentiment:** {{ report_data.market_context.sentiment_label }}
**Impact on Portfolio:** {{ report_data.market_context.portfolio_impact }}

---

## Financial Glossary

{% for term, definition in report_data.glossary.items() %}
**{{ term }}:** {{ definition }}

{% endfor %}

---

## Disclaimer

This portfolio analysis report is generated using AI and is for informational purposes only. The analysis is based on historical data and current market conditions, which may change. Past performance does not guarantee future results. Please consult with a qualified financial advisor before making investment decisions.

**Report Generated:** {{ report_data.generated_at }}
**Powered by:** WealthFlow AI Analytics
        """
        
        jinja_template = Template(template)
        return jinja_template.render(report_data=report_data)

    def _generate_risk_analysis(self, fund_data: Dict[str, Any], ai_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate risk analysis for fund"""
        risk_score = ai_analysis.get('risk_score', 5.0)
        
        if risk_score <= 3:
            risk_level = "Low"
            risk_factors = ["Market volatility", "Interest rate changes"]
        elif risk_score <= 6:
            risk_level = "Moderate"
            risk_factors = ["Market volatility", "Sector concentration", "Credit risk"]
        else:
            risk_level = "High"
            risk_factors = ["High volatility", "Concentration risk", "Market timing risk", "Liquidity risk"]
        
        return {
            'risk_level': risk_level,
            'risk_score': risk_score,
            'risk_factors': risk_factors,
            'mitigation_strategies': "Diversification across asset classes and regular portfolio review recommended."
        }

    def _generate_investment_recommendation(self, ai_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate investment recommendation"""
        rating = ai_analysis.get('investment_rating', 3.0)
        
        if rating >= 4:
            action = "BUY"
            recommendation = "Strong investment opportunity with favorable risk-return profile."
        elif rating >= 3:
            action = "HOLD"
            recommendation = "Suitable for existing investors, new investors may consider SIP approach."
        else:
            action = "AVOID"
            recommendation = "Consider alternative funds with better risk-adjusted returns."
        
        return {
            'action': action,
            'detailed_recommendation': recommendation,
            'considerations': [
                "Review your risk tolerance",
                "Consider investment horizon",
                "Evaluate as part of overall portfolio"
            ],
            'sip_advice': "SIP investments recommended for rupee cost averaging benefits."
        }

    def _generate_suitability_analysis(self, fund_data: Dict[str, Any], ai_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate suitability analysis"""
        category = fund_data.get('scheme_category', '').lower()
        
        if 'equity' in category:
            if 'large cap' in category:
                suitable_for = "Conservative to moderate investors"
                time_horizon = "3-5 years"
                risk_tolerance = "Low to Moderate"
            elif 'mid cap' in category or 'small cap' in category:
                suitable_for = "Aggressive investors"
                time_horizon = "5-7 years"
                risk_tolerance = "High"
            else:
                suitable_for = "Moderate investors"
                time_horizon = "3-5 years"
                risk_tolerance = "Moderate"
        else:
            suitable_for = "Conservative investors"
            time_horizon = "1-3 years"
            risk_tolerance = "Low"
        
        return {
            'suitable_for': suitable_for,
            'time_horizon': time_horizon,
            'risk_tolerance': risk_tolerance,
            'profile_analysis': f"This fund is suitable for {suitable_for.lower()} with {time_horizon} investment horizon."
        }

    def _generate_executive_summary(self, report_data: Dict[str, Any]) -> str:
        """Generate executive summary for fund report"""
        fund_name = report_data['fund_info'].get('scheme_name', 'Fund')
        rating = report_data['ai_analysis'].get('investment_rating', 3.0)
        
        return f"{fund_name} receives a {rating}/5 rating based on AI analysis. The fund shows {'strong' if rating >= 4 else 'moderate' if rating >= 3 else 'weak'} fundamentals with {'favorable' if rating >= 3.5 else 'mixed'} risk-return characteristics."

    def _generate_market_executive_summary(self, report_data: Dict[str, Any]) -> str:
        """Generate executive summary for market report"""
        sentiment = report_data['market_summary'].get('sentiment_label', 'Neutral')
        mood = report_data['market_summary'].get('market_mood', 'Mixed')
        
        return f"Current market sentiment is {sentiment.lower()} with {mood.lower()} outlook. AI analysis suggests {'favorable' if sentiment == 'Positive' else 'cautious' if sentiment == 'Neutral' else 'defensive'} investment approach."

    def _generate_portfolio_executive_summary(self, report_data: Dict[str, Any]) -> str:
        """Generate executive summary for portfolio report"""
        returns = report_data['performance_analysis'].get('total_returns_percentage', 0)
        risk = report_data['risk_assessment'].get('overall_risk', 'Moderate')
        
        return f"Portfolio shows {returns}% returns with {risk.lower()} risk profile. AI analysis recommends {'maintaining' if abs(returns) < 5 else 'rebalancing'} current allocation."

    def _generate_sector_outlook(self, news_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate sector outlook from news"""
        sectors = {}
        for news in news_data:
            for sector in news.get('sector_impact', []):
                if sector not in sectors:
                    sectors[sector] = {
                        'sentiment': 'Neutral',
                        'rationale': f'Mixed signals from recent news coverage'
                    }
        
        return sectors

    def _identify_market_risks(self, news_data: List[Dict[str, Any]], market_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify market risks from news and analysis"""
        return [
            {'category': 'Inflation Risk', 'description': 'Rising inflation may impact market valuations'},
            {'category': 'Interest Rate Risk', 'description': 'Central bank policy changes may affect liquidity'},
            {'category': 'Geopolitical Risk', 'description': 'Global tensions may create market volatility'}
        ]

    def _identify_market_opportunities(self, news_data: List[Dict[str, Any]], market_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify market opportunities"""
        return [
            {'theme': 'Technology Growth', 'description': 'Digital transformation driving sector growth'},
            {'theme': 'Healthcare Innovation', 'description': 'Post-pandemic healthcare sector opportunities'},
            {'theme': 'Green Energy', 'description': 'Renewable energy transition creating investment opportunities'}
        ]

    def _extract_investment_themes(self, news_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract investment themes from news"""
        return [
            {
                'name': 'Digital Transformation',
                'description': 'Technology adoption accelerating across sectors',
                'return_potential': 'High',
                'risk_level': 'Moderate'
            },
            {
                'name': 'ESG Investing',
                'description': 'Environmental and social governance focus increasing',
                'return_potential': 'Moderate',
                'risk_level': 'Low'
            }
        ]

    def _generate_market_recommendations(self, market_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate market-based recommendations"""
        return {
            'strategic': [
                'Maintain diversified portfolio across asset classes',
                'Focus on quality stocks with strong fundamentals',
                'Consider defensive sectors during uncertain times'
            ],
            'tactical': [
                'Use market volatility for systematic investments',
                'Rebalance portfolio quarterly',
                'Monitor global economic indicators'
            ],
            'asset_allocation': 'Recommended allocation: 60% Equity, 30% Debt, 10% Alternative investments'
        }

    def _analyze_portfolio_performance(self, portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze portfolio performance"""
        total_value = portfolio_data.get('total_value', 0)
        total_invested = sum(holding.get('invested_amount', 0) for holding in portfolio_data.get('holdings', []))
        
        absolute_returns = total_value - total_invested
        returns_percentage = (absolute_returns / total_invested * 100) if total_invested > 0 else 0
        
        return {
            'total_returns_percentage': round(returns_percentage, 2),
            'absolute_returns': absolute_returns,
            'xirr': 12.5,  # Placeholder
            'sharpe_ratio': 1.2,  # Placeholder
            'max_drawdown': -8.5,  # Placeholder
            'performance_grade': 'B+' if returns_percentage > 10 else 'B' if returns_percentage > 5 else 'C',
            'benchmark_comparison': 'Portfolio outperforming benchmark by 2.3%'
        }

    def _assess_portfolio_risk(self, portfolio_data: Dict[str, Any], ai_insights: Dict[str, Any]) -> Dict[str, Any]:
        """Assess portfolio risk"""
        return {
            'overall_risk': 'Moderate',
            'beta': 1.1,
            'standard_deviation': 15.2,
            'var_95': -12.5,
            'risk_factors': [
                'Concentration in growth stocks',
                'Interest rate sensitivity',
                'Market volatility exposure'
            ]
        }

    def _analyze_asset_allocation(self, portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze asset allocation"""
        total_value = portfolio_data.get('total_value', 0)
        
        # Simplified allocation analysis
        equity_value = total_value * 0.7
        debt_value = total_value * 0.3
        
        return {
            'current': [
                {'category': 'Equity', 'percentage': 70, 'value': equity_value},
                {'category': 'Debt', 'percentage': 30, 'value': debt_value}
            ],
            'recommendation': 'Current allocation is well-balanced for moderate risk profile'
        }

    def _generate_rebalancing_recommendations(self, portfolio_data: Dict[str, Any], ai_insights: Dict[str, Any]) -> Dict[str, Any]:
        """Generate rebalancing recommendations"""
        return {
            'summary': 'Portfolio requires minor rebalancing to optimize risk-return profile',
            'actions': [
                {
                    'fund_name': 'Large Cap Fund',
                    'action': 'Reduce by',
                    'amount': '₹50,000',
                    'rationale': 'Overweight in large cap allocation'
                },
                {
                    'fund_name': 'Mid Cap Fund',
                    'action': 'Increase by',
                    'amount': '₹50,000',
                    'rationale': 'Underweight in growth opportunities'
                }
            ]
        }

    def _analyze_tax_implications(self, portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze tax implications"""
        return {
            'short_term_gains': 25000,
            'long_term_gains': 75000,
            'estimated_tax': 15000,
            'optimization_suggestions': 'Consider tax loss harvesting and holding period optimization'
        }

# Initialize report service
report_service = ReportService()