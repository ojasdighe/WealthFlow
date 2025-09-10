import asyncio
import logging
from typing import List, Dict, Any
from datetime import datetime, timedelta
import httpx
import feedparser
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
import re

logger = logging.getLogger(__name__)

class NewsService:
    def __init__(self):
        self.news_sources = {
            'economic_times': 'https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms',
            'moneycontrol': 'https://www.moneycontrol.com/rss/business.xml',
            'business_standard': 'https://www.business-standard.com/rss/markets-106.rss',
            'livemint': 'https://www.livemint.com/rss/markets',
            'financial_express': 'https://www.financialexpress.com/market/rss/',
        }
        
        self.google_finance_rss = 'https://news.google.com/rss/search?q=indian+stock+market+finance&hl=en-IN&gl=IN&ceid=IN:en'

    async def get_financial_news(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top financial news from multiple sources"""
        try:
            all_news = []
            
            # Fetch from primary sources
            for source_name, rss_url in self.news_sources.items():
                try:
                    news_items = await self._fetch_rss_news(rss_url, source_name)
                    all_news.extend(news_items)
                except Exception as e:
                    logger.warning(f"Failed to fetch from {source_name}: {str(e)}")
            
            # Fallback to Google Finance if primary sources fail
            if len(all_news) < 5:
                try:
                    google_news = await self._fetch_rss_news(self.google_finance_rss, 'google_finance')
                    all_news.extend(google_news)
                except Exception as e:
                    logger.warning(f"Failed to fetch from Google Finance: {str(e)}")
            
            # Sort by publication date and limit results
            all_news.sort(key=lambda x: x.get('published_date', datetime.min), reverse=True)
            
            # Add sentiment analysis to each news item
            for news_item in all_news[:limit]:
                sentiment = await self._analyze_news_sentiment(news_item)
                news_item.update(sentiment)
            
            return all_news[:limit]
            
        except Exception as e:
            logger.error(f"Error fetching financial news: {str(e)}")
            return []

    async def _fetch_rss_news(self, rss_url: str, source_name: str) -> List[Dict[str, Any]]:
        """Fetch news from RSS feed"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(rss_url)
                response.raise_for_status()
                
                # Parse RSS feed
                feed = feedparser.parse(response.content)
                
                news_items = []
                for entry in feed.entries[:15]:  # Limit per source
                    try:
                        # Extract and clean content
                        title = self._clean_text(entry.get('title', ''))
                        summary = self._clean_text(entry.get('summary', entry.get('description', '')))
                        
                        # Parse publication date
                        pub_date = datetime.now()
                        if hasattr(entry, 'published_parsed') and entry.published_parsed:
                            pub_date = datetime(*entry.published_parsed[:6])
                        elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                            pub_date = datetime(*entry.updated_parsed[:6])
                        
                        news_item = {
                            'title': title,
                            'summary': summary,
                            'link': entry.get('link', ''),
                            'source': source_name,
                            'published_date': pub_date,
                            'author': entry.get('author', ''),
                            'category': self._extract_category(title, summary)
                        }
                        
                        # Only include recent news (last 7 days)
                        if (datetime.now() - pub_date).days <= 7:
                            news_items.append(news_item)
                            
                    except Exception as e:
                        logger.warning(f"Error parsing news entry: {str(e)}")
                        continue
                
                return news_items
                
        except Exception as e:
            logger.error(f"Error fetching RSS from {rss_url}: {str(e)}")
            return []

    async def _analyze_news_sentiment(self, news_item: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze sentiment of news item"""
        try:
            # Combine title and summary for analysis
            text = f"{news_item.get('title', '')} {news_item.get('summary', '')}"
            
            # Simple keyword-based sentiment analysis
            sentiment_score = self._calculate_sentiment_score(text)
            
            # Determine sentiment label
            if sentiment_score > 0.1:
                sentiment_label = 'Positive'
                sentiment_color = 'green'
            elif sentiment_score < -0.1:
                sentiment_label = 'Negative'
                sentiment_color = 'red'
            else:
                sentiment_label = 'Neutral'
                sentiment_color = 'gray'
            
            # Extract key themes
            themes = self._extract_themes(text)
            
            # Market impact assessment
            market_impact = self._assess_market_impact(text, sentiment_score)
            
            return {
                'sentiment_score': round(sentiment_score, 3),
                'sentiment_label': sentiment_label,
                'sentiment_color': sentiment_color,
                'themes': themes,
                'market_impact': market_impact,
                'volatility_indicator': self._assess_volatility(text),
                'sector_impact': self._identify_sector_impact(text)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing sentiment: {str(e)}")
            return {
                'sentiment_score': 0.0,
                'sentiment_label': 'Neutral',
                'sentiment_color': 'gray',
                'themes': [],
                'market_impact': 'Low',
                'volatility_indicator': 'Stable',
                'sector_impact': []
            }

    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        if not text:
            return ""
        
        # Remove HTML tags
        soup = BeautifulSoup(text, 'html.parser')
        text = soup.get_text()
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Limit length
        if len(text) > 500:
            text = text[:500] + "..."
        
        return text

    def _extract_category(self, title: str, summary: str) -> str:
        """Extract news category based on content"""
        text = f"{title} {summary}".lower()
        
        categories = {
            'stocks': ['stock', 'share', 'equity', 'nse', 'bse', 'sensex', 'nifty'],
            'mutual_funds': ['mutual fund', 'mf', 'sip', 'nav', 'amc'],
            'banking': ['bank', 'rbi', 'interest rate', 'credit', 'loan'],
            'economy': ['gdp', 'inflation', 'economy', 'economic', 'fiscal'],
            'corporate': ['company', 'earnings', 'revenue', 'profit', 'quarterly'],
            'policy': ['policy', 'government', 'regulation', 'sebi', 'budget'],
            'global': ['global', 'international', 'us', 'china', 'fed']
        }
        
        for category, keywords in categories.items():
            if any(keyword in text for keyword in keywords):
                return category
        
        return 'general'

    def _calculate_sentiment_score(self, text: str) -> float:
        """Calculate sentiment score using keyword analysis"""
        text = text.lower()
        
        positive_words = [
            'gain', 'rise', 'up', 'high', 'surge', 'rally', 'bull', 'positive',
            'growth', 'increase', 'strong', 'good', 'better', 'profit', 'success',
            'optimistic', 'confident', 'recovery', 'boom', 'soar', 'jump'
        ]
        
        negative_words = [
            'fall', 'drop', 'down', 'low', 'crash', 'bear', 'negative', 'decline',
            'decrease', 'weak', 'bad', 'worse', 'loss', 'fail', 'pessimistic',
            'concern', 'worry', 'recession', 'crisis', 'plunge', 'tumble'
        ]
        
        positive_count = sum(1 for word in positive_words if word in text)
        negative_count = sum(1 for word in negative_words if word in text)
        
        total_words = len(text.split())
        if total_words == 0:
            return 0.0
        
        # Normalize by text length
        sentiment_score = (positive_count - negative_count) / max(total_words / 10, 1)
        
        # Clamp between -1 and 1
        return max(-1.0, min(1.0, sentiment_score))

    def _extract_themes(self, text: str) -> List[str]:
        """Extract key themes from news text"""
        text = text.lower()
        themes = []
        
        theme_keywords = {
            'Market Rally': ['rally', 'surge', 'bull market', 'all-time high'],
            'Market Correction': ['correction', 'fall', 'bear market', 'decline'],
            'Earnings Season': ['earnings', 'quarterly', 'results', 'profit'],
            'Policy Changes': ['policy', 'rbi', 'government', 'regulation'],
            'Global Impact': ['global', 'international', 'fed', 'china'],
            'Sector Rotation': ['sector', 'banking', 'it', 'pharma', 'auto'],
            'Economic Data': ['gdp', 'inflation', 'cpi', 'economic'],
            'Corporate Action': ['merger', 'acquisition', 'ipo', 'buyback']
        }
        
        for theme, keywords in theme_keywords.items():
            if any(keyword in text for keyword in keywords):
                themes.append(theme)
        
        return themes[:3]  # Limit to top 3 themes

    def _assess_market_impact(self, text: str, sentiment_score: float) -> str:
        """Assess potential market impact"""
        text = text.lower()
        
        high_impact_keywords = [
            'rbi', 'interest rate', 'policy', 'budget', 'gdp', 'inflation',
            'sensex', 'nifty', 'market crash', 'bull market', 'bear market'
        ]
        
        medium_impact_keywords = [
            'earnings', 'quarterly', 'banking', 'it sector', 'auto sector',
            'global market', 'fed', 'crude oil'
        ]
        
        if any(keyword in text for keyword in high_impact_keywords):
            return 'High'
        elif any(keyword in text for keyword in medium_impact_keywords):
            return 'Medium'
        elif abs(sentiment_score) > 0.3:
            return 'Medium'
        else:
            return 'Low'

    def _assess_volatility(self, text: str) -> str:
        """Assess volatility indicator"""
        text = text.lower()
        
        high_volatility_keywords = [
            'volatile', 'uncertainty', 'crisis', 'crash', 'surge', 'plunge'
        ]
        
        if any(keyword in text for keyword in high_volatility_keywords):
            return 'High'
        elif any(word in text for word in ['change', 'shift', 'move']):
            return 'Moderate'
        else:
            return 'Stable'

    def _identify_sector_impact(self, text: str) -> List[str]:
        """Identify sectors that might be impacted"""
        text = text.lower()
        sectors = []
        
        sector_keywords = {
            'Banking': ['bank', 'rbi', 'interest rate', 'credit'],
            'IT': ['it', 'software', 'tech', 'digital'],
            'Pharma': ['pharma', 'drug', 'healthcare', 'medicine'],
            'Auto': ['auto', 'car', 'vehicle', 'automobile'],
            'Energy': ['oil', 'gas', 'energy', 'power'],
            'FMCG': ['fmcg', 'consumer', 'goods'],
            'Real Estate': ['real estate', 'property', 'housing'],
            'Metals': ['steel', 'metal', 'mining', 'commodity']
        }
        
        for sector, keywords in sector_keywords.items():
            if any(keyword in text for keyword in keywords):
                sectors.append(sector)
        
        return sectors[:3]  # Limit to top 3 sectors

    async def get_market_summary(self) -> Dict[str, Any]:
        """Get overall market sentiment summary"""
        try:
            news_items = await self.get_financial_news(20)
            
            if not news_items:
                return {'error': 'No news data available'}
            
            # Calculate overall sentiment
            sentiment_scores = [item.get('sentiment_score', 0) for item in news_items]
            avg_sentiment = sum(sentiment_scores) / len(sentiment_scores)
            
            # Count sentiment distribution
            positive_count = sum(1 for score in sentiment_scores if score > 0.1)
            negative_count = sum(1 for score in sentiment_scores if score < -0.1)
            neutral_count = len(sentiment_scores) - positive_count - negative_count
            
            # Extract top themes
            all_themes = []
            for item in news_items:
                all_themes.extend(item.get('themes', []))
            
            theme_counts = {}
            for theme in all_themes:
                theme_counts[theme] = theme_counts.get(theme, 0) + 1
            
            top_themes = sorted(theme_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            
            # Market indicators
            market_indicators = {
                'overall_sentiment': avg_sentiment,
                'sentiment_label': 'Positive' if avg_sentiment > 0.1 else 'Negative' if avg_sentiment < -0.1 else 'Neutral',
                'positive_news': positive_count,
                'negative_news': negative_count,
                'neutral_news': neutral_count,
                'top_themes': [theme[0] for theme in top_themes],
                'market_mood': self._determine_market_mood(avg_sentiment, top_themes),
                'volatility_outlook': self._assess_overall_volatility(news_items),
                'generated_at': datetime.now().isoformat()
            }
            
            return market_indicators
            
        except Exception as e:
            logger.error(f"Error generating market summary: {str(e)}")
            return {'error': str(e)}

    def _determine_market_mood(self, avg_sentiment: float, top_themes: List[tuple]) -> str:
        """Determine overall market mood"""
        if avg_sentiment > 0.2:
            return 'Bullish'
        elif avg_sentiment < -0.2:
            return 'Bearish'
        elif any('rally' in theme[0].lower() for theme in top_themes[:3]):
            return 'Cautiously Optimistic'
        elif any('correction' in theme[0].lower() for theme in top_themes[:3]):
            return 'Cautiously Pessimistic'
        else:
            return 'Mixed'

    def _assess_overall_volatility(self, news_items: List[Dict[str, Any]]) -> str:
        """Assess overall market volatility outlook"""
        volatility_indicators = [item.get('volatility_indicator', 'Stable') for item in news_items]
        
        high_count = volatility_indicators.count('High')
        moderate_count = volatility_indicators.count('Moderate')
        
        if high_count > len(volatility_indicators) * 0.3:
            return 'High'
        elif moderate_count > len(volatility_indicators) * 0.4:
            return 'Moderate'
        else:
            return 'Low'

# Initialize news service
news_service = NewsService()