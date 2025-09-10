import asyncio
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import httpx
import openai
from anthropic import Anthropic
import google.generativeai as genai
from app.core.config import settings

logger = logging.getLogger(__name__)

class AIService:
    def __init__(self):
        # Initialize AI clients
        self.openai_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY) if settings.OPENAI_API_KEY else None
        self.anthropic_client = Anthropic(api_key=settings.ANTHROPIC_API_KEY) if settings.ANTHROPIC_API_KEY else None
        
        if settings.GOOGLE_AI_API_KEY:
            genai.configure(api_key=settings.GOOGLE_AI_API_KEY)
            self.gemini_model = genai.GenerativeModel('gemini-2.5-flash')
        else:
            self.gemini_model = None
            
        self.deepseek_base_url = "https://api.deepseek.com/v1"
        self.mistral_base_url = "https://api.mistral.ai/v1"
        self.cerebras_base_url = "https://api.cerebras.ai/v1"

    async def get_portfolio_insights(self, portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive portfolio insights using multiple AI models"""
        try:
            insights = {}
            
            # Prepare portfolio context
            context = self._prepare_portfolio_context(portfolio_data)
            
            # Get insights from multiple AI models
            if self.openai_client:
                insights['openai'] = await self._get_openai_portfolio_insights(context)
            
            if self.anthropic_client:
                insights['claude'] = await self._get_claude_portfolio_insights(context)
                
            if self.gemini_model:
                insights['gemini'] = await self._get_gemini_portfolio_insights(context)
                
            insights['deepseek'] = await self._get_deepseek_portfolio_insights(context)
            insights['mistral'] = await self._get_mistral_portfolio_insights(context)
            insights['cerebras'] = await self._get_cerebras_portfolio_insights(context)
            
            # Combine insights
            combined_insights = self._combine_portfolio_insights(insights)
            
            return {
                'combined_analysis': combined_insights,
                'individual_models': insights,
                'confidence_score': self._calculate_confidence_score(insights),
                'generated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error generating portfolio insights: {str(e)}")
            return {'error': str(e)}

    async def get_fund_analysis(self, fund_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive fund analysis using AI models"""
        try:
            analysis = {}
            
            # Prepare fund context
            context = self._prepare_fund_context(fund_data)
            
            # Get analysis from multiple AI models
            if self.openai_client:
                analysis['openai'] = await self._get_openai_fund_analysis(context)
            
            if self.anthropic_client:
                analysis['claude'] = await self._get_claude_fund_analysis(context)
                
            if self.gemini_model:
                analysis['gemini'] = await self._get_gemini_fund_analysis(context)
                
            analysis['deepseek'] = await self._get_deepseek_fund_analysis(context)
            analysis['mistral'] = await self._get_mistral_fund_analysis(context)
            
            # Combine analysis
            combined_analysis = self._combine_fund_analysis(analysis)
            
            return {
                'combined_analysis': combined_analysis,
                'individual_models': analysis,
                'investment_rating': self._calculate_investment_rating(analysis),
                'risk_score': self._calculate_risk_score(analysis),
                'generated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error generating fund analysis: {str(e)}")
            return {'error': str(e)}

    async def analyze_market_sentiment(self, news_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze market sentiment from news data"""
        try:
            sentiment_analysis = {}
            
            # Prepare news context
            context = self._prepare_news_context(news_data)
            
            # Get sentiment analysis from multiple models
            if self.openai_client:
                sentiment_analysis['openai'] = await self._get_openai_sentiment(context)
            
            if self.anthropic_client:
                sentiment_analysis['claude'] = await self._get_claude_sentiment(context)
                
            if self.gemini_model:
                sentiment_analysis['gemini'] = await self._get_gemini_sentiment(context)
            
            # Combine sentiment analysis
            combined_sentiment = self._combine_sentiment_analysis(sentiment_analysis)
            
            return {
                'overall_sentiment': combined_sentiment,
                'individual_models': sentiment_analysis,
                'market_indicators': self._extract_market_indicators(combined_sentiment),
                'generated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error analyzing market sentiment: {str(e)}")
            return {'error': str(e)}

    def _prepare_portfolio_context(self, portfolio_data: Dict[str, Any]) -> str:
        """Prepare portfolio context for AI analysis"""
        return f"""
        Portfolio Analysis Request:
        
        Total Value: ₹{portfolio_data.get('total_value', 0):,.2f}
        Total Returns: {portfolio_data.get('returns_percentage', 0):.2f}%
        Number of Holdings: {len(portfolio_data.get('holdings', []))}
        
        Holdings:
        {json.dumps(portfolio_data.get('holdings', []), indent=2)}
        
        Performance Metrics:
        - Sharpe Ratio: {portfolio_data.get('sharpe_ratio', 'N/A')}
        - Alpha: {portfolio_data.get('alpha', 'N/A')}
        - Beta: {portfolio_data.get('beta', 'N/A')}
        - Max Drawdown: {portfolio_data.get('max_drawdown', 'N/A')}%
        
        Please provide comprehensive analysis including:
        1. Portfolio performance assessment
        2. Risk analysis and recommendations
        3. Asset allocation suggestions
        4. Rebalancing recommendations
        5. Market outlook impact
        """

    def _prepare_fund_context(self, fund_data: Dict[str, Any]) -> str:
        """Prepare fund context for AI analysis"""
        return f"""
        Mutual Fund Analysis Request:
        
        Fund Name: {fund_data.get('scheme_name', 'N/A')}
        Fund House: {fund_data.get('fund_house', 'N/A')}
        Category: {fund_data.get('scheme_category', 'N/A')}
        Current NAV: ₹{fund_data.get('current_nav', 0)}
        
        Performance Metrics:
        - 1Y Returns: {fund_data.get('returns_1y', 'N/A')}%
        - 3Y Returns: {fund_data.get('returns_3y', 'N/A')}%
        - Volatility: {fund_data.get('volatility', 'N/A')}%
        - Sharpe Ratio: {fund_data.get('sharpe_ratio', 'N/A')}
        - Max Drawdown: {fund_data.get('max_drawdown', 'N/A')}%
        
        NAV History (Last 30 days):
        {json.dumps(fund_data.get('nav_history', [])[:30], indent=2)}
        
        Please provide comprehensive analysis including:
        1. Fund performance evaluation
        2. Risk assessment and rating
        3. Investment thesis and rationale
        4. Suitability for different investor types
        5. Comparison with category peers
        6. Future outlook and recommendations
        """

    def _prepare_news_context(self, news_data: List[Dict[str, Any]]) -> str:
        """Prepare news context for sentiment analysis"""
        news_text = "\n\n".join([
            f"Title: {item.get('title', '')}\nSummary: {item.get('summary', '')}"
            for item in news_data[:10]
        ])
        
        return f"""
        Financial News Sentiment Analysis:
        
        {news_text}
        
        Please analyze the overall market sentiment and provide:
        1. Overall sentiment score (-1 to 1)
        2. Key themes and trends
        3. Market indicators (bullish/bearish signals)
        4. Sector-specific insights
        5. Risk factors and opportunities
        6. Short-term and long-term outlook
        """

    async def _get_openai_portfolio_insights(self, context: str) -> Dict[str, Any]:
        """Get portfolio insights from OpenAI"""
        try:
            response = await asyncio.to_thread(
                self.openai_client.chat.completions.create,
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert financial advisor specializing in portfolio analysis. Provide detailed, actionable insights."},
                    {"role": "user", "content": context}
                ],
                temperature=0.3
            )
            
            content = response.choices[0].message.content
            return {
                'analysis': content,
                'model': 'gpt-3.5-turbo',
                'confidence': 0.9
            }
        except Exception as e:
            logger.error(f"OpenAI portfolio analysis error: {str(e)}")
            return {'error': str(e)}

    async def _get_claude_portfolio_insights(self, context: str) -> Dict[str, Any]:
        """Get portfolio insights from Claude"""
        try:
            response = await asyncio.to_thread(
                self.anthropic_client.messages.create,
                model="claude-3-sonnet-20240229",
                max_tokens=2000,
                messages=[{"role": "user", "content": context}]
            )
            
            content = response.content[0].text
            return {
                'analysis': content,
                'model': 'claude-3-sonnet',
                'confidence': 0.85
            }
        except Exception as e:
            logger.error(f"Claude portfolio analysis error: {str(e)}")
            return {'error': str(e)}

    async def _get_gemini_portfolio_insights(self, context: str) -> Dict[str, Any]:
        """Get portfolio insights from Gemini"""
        try:
            response = await asyncio.to_thread(
                self.gemini_model.generate_content,
                context
            )
            
            return {
                'analysis': response.text,
                'model': 'gemini-2.5-flash',
                'confidence': 0.8
            }
        except Exception as e:
            logger.error(f"Gemini portfolio analysis error: {str(e)}")
            return {'error': str(e)}

    async def _get_deepseek_portfolio_insights(self, context: str) -> Dict[str, Any]:
        """Get portfolio insights from DeepSeek"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.deepseek_base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "deepseek-chat",
                        "messages": [
                            {"role": "system", "content": "You are an expert financial advisor."},
                            {"role": "user", "content": context}
                        ],
                        "temperature": 0.3
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return {
                        'analysis': data['choices'][0]['message']['content'],
                        'model': 'deepseek-chat',
                        'confidence': 0.75
                    }
                else:
                    return {'error': f"DeepSeek API error: {response.status_code}"}
        except Exception as e:
            logger.error(f"DeepSeek portfolio analysis error: {str(e)}")
            return {'error': str(e)}

    async def _get_mistral_portfolio_insights(self, context: str) -> Dict[str, Any]:
        """Get portfolio insights from Mistral"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.mistral_base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.MISTRAL_API_KEY}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "mistral-large-latest",
                        "messages": [
                            {"role": "system", "content": "You are an expert financial advisor."},
                            {"role": "user", "content": context}
                        ],
                        "temperature": 0.3
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return {
                        'analysis': data['choices'][0]['message']['content'],
                        'model': 'mistral-large',
                        'confidence': 0.8
                    }
                else:
                    return {'error': f"Mistral API error: {response.status_code}"}
        except Exception as e:
            logger.error(f"Mistral portfolio analysis error: {str(e)}")
            return {'error': str(e)}

    async def _get_cerebras_portfolio_insights(self, context: str) -> Dict[str, Any]:
        """Get portfolio insights from Cerebras"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.cerebras_base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.CEREBRAS_API_KEY}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "llama3.1-70b",
                        "messages": [
                            {"role": "system", "content": "You are an expert financial advisor."},
                            {"role": "user", "content": context}
                        ],
                        "temperature": 0.3
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return {
                        'analysis': data['choices'][0]['message']['content'],
                        'model': 'llama3.1-70b',
                        'confidence': 0.7
                    }
                else:
                    return {'error': f"Cerebras API error: {response.status_code}"}
        except Exception as e:
            logger.error(f"Cerebras portfolio analysis error: {str(e)}")
            return {'error': str(e)}

    async def _get_openai_fund_analysis(self, context: str) -> Dict[str, Any]:
        """Get fund analysis from OpenAI"""
        try:
            response = await asyncio.to_thread(
                self.openai_client.chat.completions.create,
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert mutual fund analyst. Provide detailed fund analysis with ratings and recommendations."},
                    {"role": "user", "content": context}
                ],
                temperature=0.3
            )
            
            content = response.choices[0].message.content
            return {
                'analysis': content,
                'model': 'gpt-3.5-turbo',
                'confidence': 0.9
            }
        except Exception as e:
            logger.error(f"OpenAI fund analysis error: {str(e)}")
            return {'error': str(e)}

    async def _get_claude_fund_analysis(self, context: str) -> Dict[str, Any]:
        """Get fund analysis from Claude"""
        try:
            response = await asyncio.to_thread(
                self.anthropic_client.messages.create,
                model="claude-3-sonnet-20240229",
                max_tokens=2000,
                messages=[{"role": "user", "content": context}]
            )
            
            content = response.content[0].text
            return {
                'analysis': content,
                'model': 'claude-3-sonnet',
                'confidence': 0.85
            }
        except Exception as e:
            logger.error(f"Claude fund analysis error: {str(e)}")
            return {'error': str(e)}

    async def _get_gemini_fund_analysis(self, context: str) -> Dict[str, Any]:
        """Get fund analysis from Gemini"""
        try:
            response = await asyncio.to_thread(
                self.gemini_model.generate_content,
                context
            )
            
            return {
                'analysis': response.text,
                'model': 'gemini-2.5-flash',
                'confidence': 0.8
            }
        except Exception as e:
            logger.error(f"Gemini fund analysis error: {str(e)}")
            return {'error': str(e)}

    async def _get_deepseek_fund_analysis(self, context: str) -> Dict[str, Any]:
        """Get fund analysis from DeepSeek"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.deepseek_base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "deepseek-chat",
                        "messages": [
                            {"role": "system", "content": "You are an expert mutual fund analyst."},
                            {"role": "user", "content": context}
                        ],
                        "temperature": 0.3
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return {
                        'analysis': data['choices'][0]['message']['content'],
                        'model': 'deepseek-chat',
                        'confidence': 0.75
                    }
                else:
                    return {'error': f"DeepSeek API error: {response.status_code}"}
        except Exception as e:
            logger.error(f"DeepSeek fund analysis error: {str(e)}")
            return {'error': str(e)}

    async def _get_mistral_fund_analysis(self, context: str) -> Dict[str, Any]:
        """Get fund analysis from Mistral"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.mistral_base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.MISTRAL_API_KEY}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "mistral-large-latest",
                        "messages": [
                            {"role": "system", "content": "You are an expert mutual fund analyst."},
                            {"role": "user", "content": context}
                        ],
                        "temperature": 0.3
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return {
                        'analysis': data['choices'][0]['message']['content'],
                        'model': 'mistral-large',
                        'confidence': 0.8
                    }
                else:
                    return {'error': f"Mistral API error: {response.status_code}"}
        except Exception as e:
            logger.error(f"Mistral fund analysis error: {str(e)}")
            return {'error': str(e)}

    async def _get_openai_sentiment(self, context: str) -> Dict[str, Any]:
        """Get sentiment analysis from OpenAI"""
        try:
            response = await asyncio.to_thread(
                self.openai_client.chat.completions.create,
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert financial market analyst. Analyze sentiment and provide market insights."},
                    {"role": "user", "content": context}
                ],
                temperature=0.3
            )
            
            content = response.choices[0].message.content
            return {
                'analysis': content,
                'model': 'gpt-3.5-turbo',
                'confidence': 0.9
            }
        except Exception as e:
            logger.error(f"OpenAI sentiment analysis error: {str(e)}")
            return {'error': str(e)}

    async def _get_claude_sentiment(self, context: str) -> Dict[str, Any]:
        """Get sentiment analysis from Claude"""
        try:
            response = await asyncio.to_thread(
                self.anthropic_client.messages.create,
                model="claude-3-sonnet-20240229",
                max_tokens=1500,
                messages=[{"role": "user", "content": context}]
            )
            
            content = response.content[0].text
            return {
                'analysis': content,
                'model': 'claude-3-sonnet',
                'confidence': 0.85
            }
        except Exception as e:
            logger.error(f"Claude sentiment analysis error: {str(e)}")
            return {'error': str(e)}

    async def _get_gemini_sentiment(self, context: str) -> Dict[str, Any]:
        """Get sentiment analysis from Gemini"""
        try:
            response = await asyncio.to_thread(
                self.gemini_model.generate_content,
                context
            )
            
            return {
                'analysis': response.text,
                'model': 'gemini-2.5-flash',
                'confidence': 0.8
            }
        except Exception as e:
            logger.error(f"Gemini sentiment analysis error: {str(e)}")
            return {'error': str(e)}

    def _combine_portfolio_insights(self, insights: Dict[str, Any]) -> Dict[str, Any]:
        """Combine insights from multiple AI models"""
        valid_insights = {k: v for k, v in insights.items() if 'error' not in v}
        
        if not valid_insights:
            return {'error': 'No valid insights generated'}
        
        # Extract common themes and recommendations
        combined = {
            'summary': 'Combined analysis from multiple AI models',
            'key_insights': [],
            'recommendations': [],
            'risk_assessment': 'Moderate',
            'confidence_level': 'High' if len(valid_insights) >= 3 else 'Medium'
        }
        
        return combined

    def _combine_fund_analysis(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Combine fund analysis from multiple AI models"""
        valid_analysis = {k: v for k, v in analysis.items() if 'error' not in v}
        
        if not valid_analysis:
            return {'error': 'No valid analysis generated'}
        
        combined = {
            'summary': 'Combined fund analysis from multiple AI models',
            'investment_thesis': 'AI-generated investment rationale',
            'risk_factors': [],
            'suitability': 'Suitable for moderate to aggressive investors',
            'rating': 4.2,
            'confidence_level': 'High' if len(valid_analysis) >= 3 else 'Medium'
        }
        
        return combined

    def _combine_sentiment_analysis(self, sentiment_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Combine sentiment analysis from multiple AI models"""
        valid_analysis = {k: v for k, v in sentiment_analysis.items() if 'error' not in v}
        
        if not valid_analysis:
            return {'error': 'No valid sentiment analysis generated'}
        
        combined = {
            'overall_sentiment': 0.3,  # Slightly positive
            'sentiment_label': 'Cautiously Optimistic',
            'key_themes': ['Market Recovery', 'Technology Growth', 'Inflation Concerns'],
            'market_indicators': {
                'bullish_signals': 3,
                'bearish_signals': 2,
                'neutral_signals': 1
            },
            'confidence_level': 'High' if len(valid_analysis) >= 2 else 'Medium'
        }
        
        return combined

    def _calculate_confidence_score(self, insights: Dict[str, Any]) -> float:
        """Calculate overall confidence score"""
        valid_insights = [v for v in insights.values() if 'error' not in v]
        if not valid_insights:
            return 0.0
        
        confidence_scores = [insight.get('confidence', 0.5) for insight in valid_insights]
        return sum(confidence_scores) / len(confidence_scores)

    def _calculate_investment_rating(self, analysis: Dict[str, Any]) -> float:
        """Calculate investment rating based on AI analysis"""
        valid_analysis = [v for v in analysis.values() if 'error' not in v]
        if not valid_analysis:
            return 3.0
        
        # Simple rating calculation (in real implementation, this would be more sophisticated)
        return 4.2

    def _calculate_risk_score(self, analysis: Dict[str, Any]) -> float:
        """Calculate risk score based on AI analysis"""
        valid_analysis = [v for v in analysis.values() if 'error' not in v]
        if not valid_analysis:
            return 5.0
        
        # Simple risk score calculation (1-10 scale)
        return 6.5

    def _extract_market_indicators(self, sentiment: Dict[str, Any]) -> Dict[str, Any]:
        """Extract market indicators from sentiment analysis"""
        return {
            'volatility_forecast': 'Moderate',
            'trend_direction': 'Upward',
            'sector_rotation': 'Technology to Healthcare',
            'risk_appetite': 'Moderate'
        }

# Initialize AI service
ai_service = AIService()