import asyncio
import aiohttp
import feedparser
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging
from textblob import TextBlob
import re
from urllib.parse import urljoin, urlparse
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
import json

logger = logging.getLogger(__name__)

class IndianNewsService:
    def __init__(self):
        # Free and reliable Indian finance news RSS feeds
        self.indian_news_sources = {
            'Economic Times': {
                'market_feed': 'https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms',
                'stocks_feed': 'https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms',
                'policy_feed': 'https://economictimes.indiatimes.com/news/economy/policy/rssfeeds/1715249553.cms'
            },
            'Business Standard': {
                'markets_feed': 'https://www.business-standard.com/rss/markets-106.rss',
                'finance_feed': 'https://www.business-standard.com/rss/finance-101.rss',
                'companies_feed': 'https://www.business-standard.com/rss/companies-101.rss'
            },
            'Financial Express': {
                'market_feed': 'https://www.financialexpress.com/market/rss/',
                'economy_feed': 'https://www.financialexpress.com/economy/rss/'
            },
            'Mint': {
                'markets_feed': 'https://www.livemint.com/rss/markets',
                'money_feed': 'https://www.livemint.com/rss/money',
                'companies_feed': 'https://www.livemint.com/rss/companies'
            },
            'Zee Business': {
                'market_feed': 'https://www.zeebiz.com/market-news.xml',
                'stocks_feed': 'https://www.zeebiz.com/stocks.xml'
            },
            'Money Control': {
                'news_feed': 'https://www.moneycontrol.com/rss/results.xml',
                'market_feed': 'https://www.moneycontrol.com/rss/marketoutlook.xml'
            }
        }
        
        # Indian market keywords for filtering and analysis
        self.indian_market_keywords = {
            'indices': ['sensex', 'nifty', 'bse', 'nse', 'midcap', 'smallcap'],
            'sectors': ['banking', 'it', 'pharma', 'auto', 'fmcg', 'energy', 'telecom', 'metals'],
            'policy': ['rbi', 'sebi', 'budget', 'gst', 'policy', 'government'],
            'companies': ['reliance', 'tcs', 'hdfc', 'sbi', 'icici', 'infosys', 'wipro', 'itc'],
            'currency': ['rupee', 'inr', 'dollar', 'currency', 'forex'],
            'general': ['indian market', 'mumbai', 'dalal street', 'stock exchange']
        }
        
        # Session for HTTP requests
        self.session = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={'User-Agent': 'Mozilla/5.0 (compatible; IndianNewsBot/1.0)'}
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def get_indian_financial_news(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Fetch real Indian financial news from multiple sources"""
        try:
            all_news = []
            
            # Create session if not exists
            if not self.session:
                self.session = aiohttp.ClientSession(
                    timeout=aiohttp.ClientTimeout(total=30),
                    headers={'User-Agent': 'Mozilla/5.0 (compatible; IndianNewsBot/1.0)'}
                )
            
            # Fetch from all RSS sources
            tasks = []
            for source_name, feeds in self.indian_news_sources.items():
                for feed_type, feed_url in feeds.items():
                    task = asyncio.create_task(
                        self._fetch_rss_feed(feed_url, source_name, feed_type)
                    )
                    tasks.append(task)
            
            # Execute all fetch tasks concurrently
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            for result in results:
                if isinstance(result, Exception):
                    logger.warning(f"RSS fetch failed: {result}")
                    continue
                
                if isinstance(result, list):
                    all_news.extend(result)
            
            # Remove duplicates and filter
            unique_news = self._remove_duplicates(all_news)
            filtered_news = self._filter_indian_finance_news(unique_news)
            
            # Sort by date and limit
            sorted_news = sorted(
                filtered_news,
                key=lambda x: self._parse_date(x.get('published_date', '')),
                reverse=True
            )[:limit]
            
            logger.info(f"Fetched {len(sorted_news)} Indian financial news articles")
            return sorted_news
            
        except Exception as e:
            logger.error(f"Error fetching Indian financial news: {e}")
            return []

    async def _fetch_rss_feed(self, feed_url: str, source_name: str, feed_type: str) -> List[Dict[str, Any]]:
        """Fetch and parse RSS feed"""
        try:
            async with self.session.get(feed_url) as response:
                if response.status != 200:
                    logger.warning(f"HTTP {response.status} for {feed_url}")
                    return []
                
                content = await response.text()
                
                # Parse RSS feed
                feed = feedparser.parse(content)
                
                if not feed.entries:
                    logger.warning(f"No entries found in RSS feed: {feed_url}")
                    return []
                
                news_items = []
                
                for entry in feed.entries[:15]:  # Limit per feed
                    try:
                        news_item = self._process_rss_entry(entry, source_name, feed_type)
                        if news_item:
                            news_items.append(news_item)
                    except Exception as e:
                        logger.warning(f"Error processing RSS entry: {e}")
                        continue
                
                logger.info(f"Fetched {len(news_items)} items from {source_name} ({feed_type})")
                return news_items
                
        except asyncio.TimeoutError:
            logger.warning(f"Timeout fetching RSS feed: {feed_url}")
            return []
        except Exception as e:
            logger.error(f"Error fetching RSS feed {feed_url}: {e}")
            return []

    def _process_rss_entry(self, entry: Any, source_name: str, feed_type: str) -> Optional[Dict[str, Any]]:
        """Process individual RSS entry"""
        try:
            title = getattr(entry, 'title', '').strip()
            if not title:
                return None
            
            # Get description/summary
            description = ''
            if hasattr(entry, 'description'):
                description = entry.description
            elif hasattr(entry, 'summary'):
                description = entry.summary
            elif hasattr(entry, 'content'):
                if isinstance(entry.content, list) and entry.content:
                    description = entry.content[0].get('value', '')
                else:
                    description = str(entry.content)
            
            # Clean HTML from description
            description = self._clean_html(description)
            
            # Get link
            link = getattr(entry, 'link', '')
            
            # Get published date
            published_date = self._extract_published_date(entry)
            
            # Combine content for analysis
            full_content = f"{title} {description}".lower()
            
            # Perform sentiment analysis and extraction
            sentiment = self._analyze_sentiment(full_content)
            themes = self._extract_themes(full_content)
            sector_impact = self._extract_sector_impact(full_content)
            companies = self._extract_indian_companies(full_content)
            market_impact = self._assess_market_impact(full_content, sentiment['score'])
            volatility = self._assess_volatility(full_content)
            currency_impact = self._assess_currency_impact(full_content)
            
            return {
                'title': self._clean_text(title),
                'summary': self._clean_text(description)[:400] + ('...' if len(description) > 400 else ''),
                'link': link,
                'source': source_name,
                'published_date': published_date.isoformat() if published_date else datetime.now().isoformat(),
                'sentiment_score': sentiment['score'],
                'sentiment_label': sentiment['label'],
                'themes': themes,
                'market_impact': market_impact,
                'volatility_indicator': volatility,
                'sector_impact': sector_impact,
                'indian_companies': companies,
                'currency_impact': currency_impact,
                'feed_type': feed_type
            }
            
        except Exception as e:
            logger.warning(f"Error processing RSS entry: {e}")
            return None

    def _extract_published_date(self, entry: Any) -> Optional[datetime]:
        """Extract published date from RSS entry"""
        date_fields = ['published', 'updated', 'pubDate', 'date']
        
        for field in date_fields:
            if hasattr(entry, field):
                date_str = getattr(entry, field)
                if date_str:
                    try:
                        if hasattr(date_str, 'timetuple'):
                            return datetime(*date_str.timetuple()[:6])
                        else:
                            return datetime.fromisoformat(str(date_str).replace('Z', '+00:00'))
                    except:
                        continue
        
        return datetime.now()

    def _clean_html(self, text: str) -> str:
        """Remove HTML tags and clean text"""
        if not text:
            return ''
        
        try:
            soup = BeautifulSoup(text, 'html.parser')
            cleaned = soup.get_text()
        except:
            # Fallback regex cleaning
            cleaned = re.sub(r'<[^>]+>', '', text)
        
        # Clean up whitespace and entities
        cleaned = re.sub(r'\s+', ' ', cleaned)
        cleaned = re.sub(r'&[a-zA-Z0-9#]+;', ' ', cleaned)
        
        return cleaned.strip()

    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        if not text:
            return ''
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        return text

    def _analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment using TextBlob with Indian market context"""
        try:
            blob = TextBlob(text)
            base_sentiment = blob.sentiment.polarity
            
            # Enhance with Indian market-specific keywords
            positive_keywords = [
                'gain', 'rise', 'up', 'surge', 'rally', 'bullish', 'positive', 'growth', 
                'strong', 'buy', 'optimistic', 'boost', 'record', 'high', 'profit', 
                'increase', 'outperform', 'beat', 'upgrade', 'momentum'
            ]
            
            negative_keywords = [
                'fall', 'drop', 'down', 'decline', 'crash', 'bearish', 'negative', 
                'weak', 'sell', 'pessimistic', 'loss', 'low', 'decrease', 'concern', 
                'worry', 'risk', 'underperform', 'miss', 'downgrade', 'volatile'
            ]
            
            # Count keyword occurrences
            words = text.lower().split()
            positive_count = sum(1 for word in words if word in positive_keywords)
            negative_count = sum(1 for word in words if word in negative_keywords)
            
            # Adjust sentiment based on keywords
            keyword_adjustment = (positive_count - negative_count) / max(len(words) / 10, 1)
            adjusted_sentiment = base_sentiment + (keyword_adjustment * 0.3)
            
            # Normalize to [-1, 1] range
            final_sentiment = max(-1, min(1, adjusted_sentiment))
            
            # Determine label
            if final_sentiment > 0.3:
                label = 'Very Positive'
            elif final_sentiment > 0.1:
                label = 'Positive'
            elif final_sentiment > -0.1:
                label = 'Neutral'
            elif final_sentiment > -0.3:
                label = 'Negative'
            else:
                label = 'Very Negative'
            
            return {
                'score': round(final_sentiment, 3),
                'label': label
            }
            
        except Exception as e:
            logger.warning(f"Sentiment analysis failed: {e}")
            return {'score': 0.0, 'label': 'Neutral'}

    def _extract_themes(self, text: str) -> List[str]:
        """Extract themes from news content"""
        theme_keywords = {
            'Index Movement': ['sensex', 'nifty', 'index', 'bse', 'nse', 'benchmark'],
            'Banking Sector': ['bank', 'banking', 'sbi', 'hdfc', 'icici', 'axis', 'kotak'],
            'IT Sector': ['it', 'software', 'technology', 'tcs', 'infosys', 'wipro', 'tech mahindra'],
            'RBI Policy': ['rbi', 'reserve bank', 'monetary policy', 'repo rate', 'interest rate', 'mpc'],
            'FII Activity': ['fii', 'foreign institutional', 'dii', 'institutional investor', 'flows'],
            'Earnings': ['earnings', 'results', 'quarterly', 'q1', 'q2', 'q3', 'q4', 'profit', 'revenue'],
            'IPO News': ['ipo', 'initial public offering', 'listing', 'public issue'],
            'Currency': ['rupee', 'dollar', 'currency', 'exchange rate', 'forex', 'inr'],
            'Commodity': ['gold', 'silver', 'crude oil', 'commodity', 'metals'],
            'Global Impact': ['global', 'international', 'us market', 'china', 'trade war', 'fed'],
            'Auto Sector': ['auto', 'automobile', 'car', 'maruti', 'tata motors', 'bajaj auto'],
            'Pharma Sector': ['pharma', 'drug', 'medicine', 'healthcare', 'sun pharma', 'dr reddy'],
            'Energy Sector': ['energy', 'power', 'oil', 'gas', 'reliance', 'ongc', 'renewable'],
            'Real Estate': ['real estate', 'property', 'housing', 'realty', 'dlf', 'godrej']
        }
        
        themes = []
        text_lower = text.lower()
        
        for theme, keywords in theme_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                themes.append(theme)
        
        return themes if themes else ['General Market']

    def _extract_sector_impact(self, text: str) -> List[str]:
        """Extract sector impacts from content"""
        sector_keywords = {
            'Banking': ['bank', 'banking', 'sbi', 'hdfc', 'icici', 'axis', 'credit', 'loan'],
            'IT': ['it', 'software', 'technology', 'tcs', 'infosys', 'wipro', 'digital'],
            'Pharma': ['pharma', 'drug', 'medicine', 'healthcare', 'sun pharma', 'dr reddy', 'cipla'],
            'Auto': ['auto', 'automobile', 'car', 'maruti', 'tata motors', 'bajaj auto', 'hero motocorp'],
            'FMCG': ['fmcg', 'consumer goods', 'hindustan unilever', 'itc', 'nestle', 'britannia'],
            'Energy': ['energy', 'power', 'oil', 'gas', 'reliance', 'ongc', 'ntpc', 'renewable'],
            'Telecom': ['telecom', 'mobile', 'airtel', 'jio', 'vodafone', 'broadband'],
            'Metals': ['metal', 'steel', 'mining', 'tata steel', 'hindalco', 'vedanta', 'aluminum'],
            'Real Estate': ['real estate', 'property', 'housing', 'realty', 'dlf', 'godrej properties']
        }
        
        sectors = []
        text_lower = text.lower()
        
        for sector, keywords in sector_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                sectors.append(sector)
        
        return sectors

    def _extract_indian_companies(self, text: str) -> List[str]:
        """Extract Indian companies mentioned in text"""
        indian_companies = [
            'TCS', 'Reliance', 'HDFC Bank', 'Infosys', 'Hindustan Unilever', 'ICICI Bank',
            'State Bank of India', 'SBI', 'Bharti Airtel', 'ITC', 'Kotak Mahindra Bank',
            'Wipro', 'Asian Paints', 'Maruti Suzuki', 'Bajaj Finance', 'Nestle India',
            'HCL Technologies', 'Axis Bank', 'Larsen & Toubro', 'L&T', 'Sun Pharma',
            'Tata Motors', 'Tech Mahindra', 'IndusInd Bank', 'Britannia', 'ONGC',
            'JSW Steel', 'Bajaj Auto', 'Cipla', 'NTPC', 'Power Grid', 'Coal India',
            'Dr Reddy', 'Eicher Motors', 'Hero MotoCorp', 'Mahindra', 'UltraTech Cement',
            'Grasim', 'Titan Company', 'Tata Steel', 'Hindalco', 'Vedanta'
        ]
        
        mentioned_companies = []
        text_lower = text.lower()
        
        for company in indian_companies:
            if company.lower() in text_lower:
                mentioned_companies.append(company)
        
        return mentioned_companies[:10]  # Limit to top 10

    def _assess_market_impact(self, text: str, sentiment_score: float) -> str:
        """Assess market impact level"""
        high_impact_keywords = [
            'rbi', 'policy', 'budget', 'election', 'gdp', 'inflation', 'global',
            'sensex', 'nifty', 'crash', 'rally', 'record', 'historic', 'major'
        ]
        
        medium_impact_keywords = [
            'earnings', 'results', 'ipo', 'merger', 'acquisition', 'quarterly',
            'sector', 'index', 'stocks', 'shares'
        ]
        
        text_lower = text.lower()
        
        # Check for high impact keywords
        if any(keyword in text_lower for keyword in high_impact_keywords):
            return 'High'
        
        # Check sentiment magnitude
        if abs(sentiment_score) > 0.4:
            return 'High'
        
        # Check for medium impact
        if any(keyword in text_lower for keyword in medium_impact_keywords):
            return 'Medium'
        
        if abs(sentiment_score) > 0.2:
            return 'Medium'
        
        return 'Low'

    def _assess_volatility(self, text: str) -> str:
        """Assess volatility indicator"""
        high_volatility_keywords = [
            'volatile', 'swing', 'fluctuation', 'uncertainty', 'risk', 'concern',
            'worry', 'panic', 'crash', 'surge', 'dramatic', 'sharp'
        ]
        
        low_volatility_keywords = [
            'stable', 'steady', 'consistent', 'gradual', 'moderate', 'calm'
        ]
        
        text_lower = text.lower()
        
        if any(keyword in text_lower for keyword in high_volatility_keywords):
            return 'High'
        
        if any(keyword in text_lower for keyword in low_volatility_keywords):
            return 'Low'
        
        return 'Moderate'

    def _assess_currency_impact(self, text: str) -> str:
        """Assess currency impact"""
        currency_keywords = ['rupee', 'dollar', 'currency', 'exchange rate', 'forex', 'inr']
        
        if not any(keyword in text.lower() for keyword in currency_keywords):
            return 'Neutral'
        
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['strengthen', 'gain', 'appreciate', 'rise']):
            return 'Positive'
        
        if any(word in text_lower for word in ['weaken', 'fall', 'depreciate', 'decline']):
            return 'Negative'
        
        return 'Mixed'

    def _filter_indian_finance_news(self, news_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Filter news to keep only Indian finance-related content"""
        filtered_news = []
        
        for news_item in news_list:
            title = news_item.get('title', '').lower()
            summary = news_item.get('summary', '').lower()
            content = f"{title} {summary}"
            
            # Check for Indian market relevance
            if self._is_indian_finance_relevant(content):
                filtered_news.append(news_item)
        
        return filtered_news

    def _is_indian_finance_relevant(self, content: str) -> bool:
        """Check if content is relevant to Indian finance"""
        indian_keywords = [
            'sensex', 'nifty', 'bse', 'nse', 'india', 'indian', 'mumbai', 'rbi',
            'rupee', 'sebi', 'dalal street', 'stock exchange', 'market', 'shares',
            'equity', 'mutual fund', 'investment'
        ]
        
        # At least one Indian keyword should be present
        has_indian_context = any(keyword in content for keyword in indian_keywords)
        
        # Should contain finance-related terms
        finance_keywords = [
            'stock', 'share', 'market', 'trade', 'invest', 'profit', 'loss',
            'earning', 'revenue', 'financial', 'economy', 'bank', 'fund'
        ]
        
        has_finance_context = any(keyword in content for keyword in finance_keywords)
        
        return has_indian_context and has_finance_context

    def _remove_duplicates(self, news_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate news articles"""
        seen_titles = set()
        unique_news = []
        
        for news_item in news_list:
            title = news_item.get('title', '').strip()
            
            # Create a normalized version for comparison
            normalized_title = re.sub(r'[^\w\s]', '', title.lower())[:50]
            
            if normalized_title not in seen_titles:
                seen_titles.add(normalized_title)
                unique_news.append(news_item)
        
        return unique_news

    def _parse_date(self, date_str: str) -> datetime:
        """Parse date string to datetime object"""
        try:
            return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        except:
            return datetime.now()

    async def get_indian_market_summary(self) -> Dict[str, Any]:
        """Generate comprehensive Indian market summary"""
        try:
            # Get latest news
            news_data = await self.get_indian_financial_news(30)
            
            if not news_data:
                return {
                    'error': 'No Indian market news available',
                    'generated_at': datetime.now().isoformat()
                }
            
            # Calculate overall sentiment
            sentiment_scores = [item['sentiment_score'] for item in news_data]
            overall_sentiment = sum(sentiment_scores) / len(sentiment_scores)
            
            # Count sentiment distribution
            positive_count = sum(1 for score in sentiment_scores if score > 0.1)
            negative_count = sum(1 for score in sentiment_scores if score < -0.1)
            neutral_count = len(sentiment_scores) - positive_count - negative_count
            
            # Extract top themes
            all_themes = []
            for item in news_data:
                all_themes.extend(item.get('themes', []))
            
            theme_frequency = {}
            for theme in all_themes:
                theme_frequency[theme] = theme_frequency.get(theme, 0) + 1
            
            top_themes = sorted(theme_frequency.items(), key=lambda x: x[1], reverse=True)[:5]
            top_themes = [theme for theme, _ in top_themes]
            
            # Determine market mood
            if overall_sentiment > 0.2:
                market_mood = 'Optimistic'
            elif overall_sentiment < -0.2:
                market_mood = 'Cautious'
            else:
                market_mood = 'Mixed'
            
            # Assess volatility outlook
            volatility_indicators = [item.get('volatility_indicator', 'Moderate') for item in news_data]
            high_vol_count = volatility_indicators.count('High')
            
            if high_vol_count > len(volatility_indicators) * 0.4:
                volatility_outlook = 'High Volatility Expected'
            elif high_vol_count < len(volatility_indicators) * 0.2:
                volatility_outlook = 'Low Volatility Expected'
            else:
                volatility_outlook = 'Moderate Volatility Expected'
            
            # Generate sector sentiments
            sector_sentiments = self._calculate_sector_sentiments(news_data)
            
            return {
                'overall_sentiment': round(overall_sentiment, 3),
                'sentiment_label': self._get_sentiment_label(overall_sentiment),
                'positive_news': positive_count,
                'negative_news': negative_count,
                'neutral_news': neutral_count,
                'top_themes': top_themes,
                'market_mood': market_mood,
                'volatility_outlook': volatility_outlook,
                'sector_sentiments': sector_sentiments,
                'news_count': len(news_data),
                'generated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error generating market summary: {e}")
            return {
                'error': f'Failed to generate market summary: {str(e)}',
                'generated_at': datetime.now().isoformat()
            }

    def _calculate_sector_sentiments(self, news_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate sentiment for each sector"""
        sectors = ['Banking', 'IT', 'Pharma', 'Auto', 'FMCG', 'Energy', 'Telecom', 'Metals']
        sector_sentiments = {}
        
        for sector in sectors:
            sector_news = [item for item in news_data if sector in item.get('sector_impact', [])]
            
            if sector_news:
                avg_sentiment = sum(item['sentiment_score'] for item in sector_news) / len(sector_news)
                
                sector_sentiments[sector] = {
                    'average_sentiment': round(avg_sentiment, 3),
                    'sentiment_label': self._get_sentiment_label(avg_sentiment),
                    'news_count': len(sector_news)
                }
        
        return sector_sentiments

    def _get_sentiment_label(self, score: float) -> str:
        """Convert sentiment score to label"""
        if score > 0.3:
            return 'Very Positive'
        elif score > 0.1:
            return 'Positive'
        elif score > -0.1:
            return 'Neutral'
        elif score > -0.3:
            return 'Negative'
        else:
            return 'Very Negative'

    async def close(self):
        """Close the HTTP session"""
        if self.session:
            await self.session.close()


# Create global instance
indian_news_service = IndianNewsService()