from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import asyncio
import aiohttp
import openai
import google.generativeai as genai
from anthropic import Anthropic
from mistralai import Mistral
from groq import Groq
import json
import logging
from datetime import datetime, timedelta
import os
from dataclasses import dataclass
import statistics
import yfinance as yf
import pandas as pd
import numpy as np
from textblob import TextBlob
import traceback
import time
from huggingface_hub import InferenceClient


from dotenv import load_dotenv
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize API router
router = APIRouter(prefix="/api/v1", tags=["ai-insights"])

# AI Client configurations
@dataclass
@dataclass
class AIClients:
    openai_client: openai.AsyncOpenAI = None
    anthropic_client: Anthropic = None
    mistral_client: Mistral = None
    groq_client: Groq = None
    
    def __post_init__(self):
        # Initialize clients with API keys from environment
        if os.getenv("OPENAI_API_KEY"):
            self.openai_client = openai.AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # FIXED: Use ANTHROPIC_API_KEY instead of CLAUDE_API_KEY
        if os.getenv("ANTHROPIC_API_KEY"):
            self.anthropic_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        
        if os.getenv("MISTRAL_API_KEY"):
            self.mistral_client = Mistral(api_key=os.getenv("MISTRAL_API_KEY"))
        
        if os.getenv("GROQ_API_KEY"):
            self.groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        
        # FIXED: Use consistent environment variable name
        if os.getenv("GOOGLE_API_KEY"):
            genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

        if os.getenv("HUGGINGFACEHUB_API_TOKEN"):
            self.huggingface_client = InferenceClient(api_key=os.getenv("HUGGINGFACEHUB_API_TOKEN"))
        
        if os.getenv("DEEPSEEK_API_KEY"):
            # Note: Remove the incorrect DeepSeek import - use HTTP calls instead
            pass
            # self.deepseek_client = DeepSeek(api_key=os.getenv("DEEPSEEK_API_KEY"))
# Initialize AI clients
ai_clients = AIClients()

@dataclass
class MarketDataProvider:
    """Configuration for market data providers"""
    name: str
    base_url: str
    api_key: str
    endpoints: Dict[str, str]
    headers: Dict[str, str]
    priority: int  # Lower number = higher priority

class EnhancedMarketDataFetcher:
    """Enhanced market data fetcher with multiple provider fallbacks"""
    
    def __init__(self):
        self.providers = self._initialize_providers()
        self.session = None
        
    def _initialize_providers(self) -> List[MarketDataProvider]:
        """Initialize all available market data providers"""
        providers = []
        
        # Alpha Vantage
        if os.getenv("ALPHA_VANTAGE_API_KEY"):
            providers.append(MarketDataProvider(
                name="AlphaVantage",
                base_url="https://www.alphavantage.co",
                api_key=os.getenv("ALPHA_VANTAGE_API_KEY"),
                endpoints={
                    "quote": "/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={api_key}",
                    "forex": "/query?function=FX_DAILY&from_symbol={from_symbol}&to_symbol={to_symbol}&apikey={api_key}",
                    "commodity": "/query?function=COMMODITY_DAILY&symbol={symbol}&apikey={api_key}"
                },
                headers={"User-Agent": "WealthFlow-AI/1.0"},
                priority=1
            ))
        
        # Twelve Data
        if os.getenv("TWELVE_DATA_API_KEY"):
            providers.append(MarketDataProvider(
                name="TwelveData",
                base_url="https://api.twelvedata.com",
                api_key=os.getenv("TWELVE_DATA_API_KEY"),
                endpoints={
                    "quote": "/quote?symbol={symbol}&apikey={api_key}",
                    "forex": "/quote?symbol={from_symbol}/{to_symbol}&apikey={api_key}",
                    "indices": "/quote?symbol={symbol}&apikey={api_key}"
                },
                headers={"User-Agent": "WealthFlow-AI/1.0"},
                priority=2
            ))
        
        # Polygon.io
        if os.getenv("POLYGON_API_KEY"):
            providers.append(MarketDataProvider(
                name="Polygon",
                base_url="https://api.polygon.io",
                api_key=os.getenv("POLYGON_API_KEY"),
                endpoints={
                    "quote": "/v2/last/trade/{symbol}?apikey={api_key}",
                    "forex": "/v1/last_quote/currencies/{from_symbol}/{to_symbol}?apikey={api_key}",
                    "indices": "/v2/last/trade/{symbol}?apikey={api_key}"
                },
                headers={"User-Agent": "WealthFlow-AI/1.0"},
                priority=3
            ))
        
        # Financial Modeling Prep
        if os.getenv("FMP_API_KEY"):
            providers.append(MarketDataProvider(
                name="FMP",
                base_url="https://financialmodelingprep.com/api/v3",
                api_key=os.getenv("FMP_API_KEY"),
                endpoints={
                    "quote": "/quote/{symbol}?apikey={api_key}",
                    "forex": "/fx/{from_symbol}{to_symbol}?apikey={api_key}",
                    "indices": "/quote/{symbol}?apikey={api_key}"
                },
                headers={"User-Agent": "WealthFlow-AI/1.0"},
                priority=4
            ))
        
        # Sort by priority
        return sorted(providers, key=lambda x: x.priority)
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=10),
            connector=aiohttp.TCPConnector(limit=100)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def _fetch_from_provider(self, provider: MarketDataProvider, endpoint: str, **kwargs) -> Optional[Dict[str, Any]]:
        """Fetch data from a specific provider with error handling"""
        try:
            url = provider.base_url + endpoint.format(api_key=provider.api_key, **kwargs)
            
            async with self.session.get(url, headers=provider.headers) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"Successfully fetched data from {provider.name}")
                    return {"provider": provider.name, "data": data, "status": "success"}
                else:
                    logger.warning(f"{provider.name} returned status {response.status}")
                    return None
                    
        except asyncio.TimeoutError:
            logger.warning(f"Timeout fetching from {provider.name}")
            return None
        except Exception as e:
            logger.warning(f"Error fetching from {provider.name}: {e}")
            return None
    
    async def _fetch_with_fallback(self, endpoint_type: str, **kwargs) -> Optional[Dict[str, Any]]:
        """Fetch data with provider fallback mechanism"""
        for provider in self.providers:
            if endpoint_type in provider.endpoints:
                result = await self._fetch_from_provider(
                    provider, 
                    provider.endpoints[endpoint_type], 
                    **kwargs
                )
                if result:
                    return result
        
        logger.error(f"All providers failed for {endpoint_type}")
        return None
    
    async def get_indian_indices(self) -> Dict[str, float]:
        """Fetch Indian market indices with fallback providers"""
        indices_data = {}
        
        # Indian indices symbols mapping for different providers
        indian_symbols = {
            "nifty_50": ["^NSEI", "NIFTY", "NSE:NIFTY"],
            "bank_nifty": ["^NSEBANK", "BANKNIFTY", "NSE:BANKNIFTY"], 
            "sensex": ["^BSESN", "SENSEX", "BSE:SENSEX"]
        }
        
        for index_name, symbols in indian_symbols.items():
            change_percent = 0.0
            
            for symbol in symbols:
                try:
                    # Try TwelveData first for Indian indices
                    if any(p.name == "TwelveData" for p in self.providers):
                        result = await self._fetch_with_fallback("indices", symbol=symbol)
                        
                        if result and result["data"]:
                            data = result["data"]
                            
                            # Parse TwelveData response
                            if isinstance(data, dict):
                                current_price = float(data.get("close", 0))
                                previous_close = float(data.get("previous_close", current_price))
                                
                                if previous_close > 0:
                                    change_percent = ((current_price - previous_close) / previous_close) * 100
                                    break
                    
                    # Try FMP as fallback
                    if change_percent == 0.0:
                        result = await self._fetch_with_fallback("quote", symbol=symbol)
                        
                        if result and result["data"]:
                            data = result["data"]
                            
                            if isinstance(data, list) and len(data) > 0:
                                quote = data[0]
                                change_percent = float(quote.get("changesPercentage", 0))
                                break
                            elif isinstance(data, dict):
                                change_percent = float(data.get("changesPercentage", 0))
                                break
                                
                except Exception as e:
                    logger.warning(f"Error fetching {index_name} with symbol {symbol}: {e}")
                    continue
            
            indices_data[index_name] = change_percent
        
        return indices_data
    
    async def get_currency_data(self) -> Dict[str, float]:
        """Fetch USD/INR exchange rate"""
        try:
            # Try multiple currency endpoints
            result = await self._fetch_with_fallback("forex", from_symbol="USD", to_symbol="INR")
            
            if result and result["data"]:
                data = result["data"]
                
                # Handle different response formats
                if isinstance(data, dict):
                    # TwelveData format
                    if "close" in data:
                        return {"usd_inr": float(data["close"])}
                    # FMP format
                    elif "ask" in data:
                        return {"usd_inr": float(data["ask"])}
                    # Alpha Vantage format
                    elif "Realtime Currency Exchange Rate" in data:
                        rate_data = data["Realtime Currency Exchange Rate"]
                        return {"usd_inr": float(rate_data["5. Exchange Rate"])}
        
        except Exception as e:
            logger.warning(f"Error fetching USD/INR: {e}")
        
        # Fallback to approximate current rate
        return {"usd_inr": 83.0}
    
    async def get_commodity_data(self) -> Dict[str, float]:
        """Fetch commodity prices (crude oil, gold)"""
        commodities = {}
        
        try:
            # Crude Oil (WTI)
            oil_symbols = ["CL=F", "CRUDE_OIL", "WTI"]
            for symbol in oil_symbols:
                try:
                    result = await self._fetch_with_fallback("quote", symbol=symbol)
                    if result and result["data"]:
                        data = result["data"]
                        
                        if isinstance(data, list) and len(data) > 0:
                            commodities["crude_oil"] = float(data[0].get("price", 70.0))
                            break
                        elif isinstance(data, dict):
                            commodities["crude_oil"] = float(data.get("close", data.get("price", 70.0)))
                            break
                except Exception as e:
                    logger.warning(f"Error fetching crude oil with {symbol}: {e}")
                    continue
            
            # Gold
            gold_symbols = ["GC=F", "GOLD", "XAUUSD"]
            for symbol in gold_symbols:
                try:
                    result = await self._fetch_with_fallback("quote", symbol=symbol)
                    if result and result["data"]:
                        data = result["data"]
                        
                        if isinstance(data, list) and len(data) > 0:
                            commodities["gold_price"] = float(data[0].get("price", 2000.0))
                            break
                        elif isinstance(data, dict):
                            commodities["gold_price"] = float(data.get("close", data.get("price", 2000.0)))
                            break
                except Exception as e:
                    logger.warning(f"Error fetching gold with {symbol}: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Error fetching commodity data: {e}")
        
        # Set defaults if not found
        if "crude_oil" not in commodities:
            commodities["crude_oil"] = 70.0
        if "gold_price" not in commodities:
            commodities["gold_price"] = 2000.0
        
        return commodities
    
    async def get_vix_data(self) -> float:
        """Fetch VIX (volatility index) or calculate proxy"""
        try:
            # Try to get actual VIX
            vix_symbols = ["^VIX", "VIX", "CBOE:VIX"]
            
            for symbol in vix_symbols:
                try:
                    result = await self._fetch_with_fallback("quote", symbol=symbol)
                    if result and result["data"]:
                        data = result["data"]
                        
                        if isinstance(data, list) and len(data) > 0:
                            return float(data[0].get("price", 15.0))
                        elif isinstance(data, dict):
                            return float(data.get("close", data.get("price", 15.0)))
                except Exception as e:
                    logger.warning(f"Error fetching VIX with {symbol}: {e}")
                    continue
        
        except Exception as e:
            logger.warning(f"Error fetching VIX data: {e}")
        
        # Return default VIX level
        return 15.0
    
    async def get_commodities(self) -> Dict[str, float]:
        return await self.get_currency_data()

# Pydantic models for API responses
class RecommendationModel(BaseModel):
    title: str
    detail: str
    sector: str
    impact: str = Field(..., description="high, medium, low")
    timeframe: str = Field(..., description="short_term, medium_term, long_term")
    risk_level: str = Field(..., description="low, medium, high")
    confidence: float = Field(..., ge=0, le=100)
    model_count: int = 0
    avg_confidence: float = 0

class RiskModel(BaseModel):
    title: str
    reason: str
    impact: str = Field(..., description="high, medium, low")
    probability: str = Field(..., description="high, medium, low")
    mitigation: str
    confidence: float = Field(..., ge=0, le=100)

class OpportunityModel(BaseModel):
    theme: str
    tip: str
    entry_strategy: str
    potential_returns: str
    sentiment: str
    confidence: float = Field(..., ge=0, le=100)

class SectorInsightModel(BaseModel):
    sector: str
    outlook: str = Field(..., description="Positive, Negative, Neutral")
    rationale: str
    key_stocks: List[str]
    confidence: float = Field(..., ge=0, le=100)

class MarketDataModel(BaseModel):
    nifty_50_change: float
    bank_nifty_change: float
    sensex_change: float
    vix_level: float
    dollar_inr: float
    crude_oil: float
    gold_price: float

class AIModelResult(BaseModel):
    model: str
    status: str = Field(..., description="ok, error, timeout")
    elapsed_seconds: float
    recommendations: List[RecommendationModel] = []
    risks: List[RiskModel] = []
    opportunities: List[OpportunityModel] = []
    sector_insights: List[SectorInsightModel] = []
    market_outlook: str = ""
    error: Optional[str] = None

class MergedInsights(BaseModel):
    market_outlook: str
    recommendations: List[RecommendationModel]
    risks: List[RiskModel]
    opportunities: List[OpportunityModel]
    sector_insights: List[SectorInsightModel]
    model_count: int
    successful_models: int
    generated_at: datetime
    market_data: MarketDataModel

class AIInsightsResponse(BaseModel):
    merged_insights: MergedInsights
    per_model_results: List[AIModelResult]
    performance_metrics: Dict[str, Any]

# Updated fetch_market_data function
async def fetch_market_data() -> MarketDataModel:
    """Fetch current market data using enhanced multi-provider system"""
    try:
        async with EnhancedMarketDataFetcher() as fetcher:
            # Fetch all data concurrently
            indices_task = fetcher.get_indian_indices()
            currency_task = fetcher.get_currency_data()
            commodity_task = fetcher.get_commodity_data()
            vix_task = fetcher.get_vix_data()
            
            # Wait for all tasks to complete
            indices_data, currency_data, commodity_data, vix_level = await asyncio.gather(
                indices_task, currency_task, commodity_task, vix_task,
                return_exceptions=True
            )
            
            # Handle exceptions and extract data
            nifty_change = indices_data.get("nifty_50", 0.0) if isinstance(indices_data, dict) else 0.0
            bank_nifty_change = indices_data.get("bank_nifty", 0.0) if isinstance(indices_data, dict) else 0.0
            sensex_change = indices_data.get("sensex", 0.0) if isinstance(indices_data, dict) else 0.0
            
            usd_inr = currency_data.get("usd_inr", 83.0) if isinstance(currency_data, dict) else 83.0
            
            crude_oil = commodity_data.get("crude_oil", 70.0) if isinstance(commodity_data, dict) else 70.0
            gold_price = commodity_data.get("gold_price", 2000.0) if isinstance(commodity_data, dict) else 2000.0
            
            vix_value = vix_level if isinstance(vix_level, (int, float)) else 15.0
            
            logger.info(f"Market data fetched successfully: Nifty: {nifty_change:+.2f}%, USD/INR: {usd_inr:.2f}")
            
            return MarketDataModel(
                nifty_50_change=nifty_change,
                bank_nifty_change=bank_nifty_change,
                sensex_change=sensex_change,
                vix_level=abs(vix_value),
                dollar_inr=usd_inr,
                crude_oil=crude_oil,
                gold_price=gold_price
            )
    
    except Exception as e:
        logger.error(f"Error in enhanced market data fetching: {e}")
        # Return default values as fallback
        return MarketDataModel(
            nifty_50_change=0.0,
            bank_nifty_change=0.0,
            sensex_change=0.0,
            vix_level=15.0,
            dollar_inr=83.0,
            crude_oil=70.0,
            gold_price=2000.0
        )


# Additional utility functions for market data validation
def validate_market_data(data: MarketDataModel) -> bool:
    """Validate market data for reasonable ranges"""
    try:
        # Check for reasonable ranges
        if not (-20 <= data.nifty_50_change <= 20):
            logger.warning(f"Unusual Nifty change: {data.nifty_50_change}%")
        
        if not (-20 <= data.bank_nifty_change <= 20):
            logger.warning(f"Unusual Bank Nifty change: {data.bank_nifty_change}%")
        
        if not (75 <= data.dollar_inr <= 95):
            logger.warning(f"Unusual USD/INR rate: {data.dollar_inr}")
        
        if not (5 <= data.vix_level <= 80):
            logger.warning(f"Unusual VIX level: {data.vix_level}")
        
        if not (30 <= data.crude_oil <= 150):
            logger.warning(f"Unusual crude oil price: {data.crude_oil}")
        
        if not (1500 <= data.gold_price <= 3000):
            logger.warning(f"Unusual gold price: {data.gold_price}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error validating market data: {e}")
        return False


# Cache mechanism for market data
class MarketDataCache:
    """Simple cache for market data to reduce API calls"""
    
    def __init__(self, ttl_minutes: int = 5):
        self.cache = {}
        self.ttl = timedelta(minutes=ttl_minutes)
    
    def get(self, key: str) -> Optional[MarketDataModel]:
        """Get cached data if still valid"""
        if key in self.cache:
            data, timestamp = self.cache[key]
            if datetime.now() - timestamp < self.ttl:
                return data
        return None
    
    def set(self, key: str, data: MarketDataModel):
        """Cache market data with timestamp"""
        self.cache[key] = (data, datetime.now())
    
    def clear(self):
        """Clear all cached data"""
        self.cache.clear()

# Global cache instance
market_data_cache = MarketDataCache(ttl_minutes=5)

# Updated market data endpoint with caching
async def fetch_market_data_with_cache() -> MarketDataModel:
    """Fetch market data with caching to reduce API calls"""
    cache_key = "current_market_data"
    
    # Try cache first
    cached_data = market_data_cache.get(cache_key)
    if cached_data:
        logger.info("Using cached market data")
        return cached_data
    
    # Fetch fresh data
    fresh_data = await fetch_market_data()
    
    # Validate and cache
    if validate_market_data(fresh_data):
        market_data_cache.set(cache_key, fresh_data)
        logger.info("Fresh market data cached")
    
    return fresh_data

# AI Analysis prompt generator
def generate_market_analysis_prompt(market_data: MarketDataModel) -> str:
    """Generate comprehensive market analysis prompt for AI models"""
    return f"""
You are an expert financial analyst providing investment insights for Indian retail investors. 
Analyze the current market conditions and provide actionable investment recommendations.

CURRENT MARKET DATA:
- Nifty 50: {market_data.nifty_50_change:+.2f}% today
- Bank Nifty: {market_data.bank_nifty_change:+.2f}% today  
- Sensex: {market_data.sensex_change:+.2f}% today
- VIX (Fear Index): {market_data.vix_level:.1f}
- USD/INR: ₹{market_data.dollar_inr:.2f}
- Crude Oil: ${market_data.crude_oil:.2f}/barrel
- Gold: ${market_data.gold_price:.2f}/oz

ANALYSIS REQUIREMENTS:
Provide a comprehensive analysis in JSON format with these sections:

1. MARKET_OUTLOOK (150 words): Current market sentiment and short-term direction
2. RECOMMENDATIONS (3-5 items): Specific actionable investment recommendations
3. RISKS (2-4 items): Key market risks and mitigation strategies  
4. OPPORTUNITIES (2-4 items): Investment themes and entry strategies
5. SECTOR_INSIGHTS (3-5 sectors): Sector-wise outlook and stock picks

JSON FORMAT:
{{
    "market_outlook": "Detailed market analysis...",
    "recommendations": [
        {{
            "title": "Investment recommendation title",
            "detail": "Detailed explanation and rationale",
            "sector": "technology/banking/pharma/auto/fmcg/energy/infrastructure/metals",
            "impact": "high/medium/low",
            "timeframe": "short_term/medium_term/long_term",
            "risk_level": "low/medium/high", 
            "confidence": 85
        }}
    ],
    "risks": [
        {{
            "title": "Risk factor title",
            "reason": "Why this is a risk",
            "impact": "high/medium/low",
            "probability": "high/medium/low",
            "mitigation": "How to mitigate this risk",
            "confidence": 80
        }}
    ],
    "opportunities": [
        {{
            "theme": "Investment theme/opportunity",
            "tip": "Specific investment tip",
            "entry_strategy": "When and how to enter",
            "potential_returns": "Expected returns percentage",
            "sentiment": "Positive/Negative/Neutral",
            "confidence": 75
        }}
    ],
    "sector_insights": [
        {{
            "sector": "Technology/Banking/Pharma/Auto/FMCG/Energy/Infrastructure/Metals",
            "outlook": "Positive/Negative/Neutral",
            "rationale": "Why this outlook for the sector",
            "key_stocks": ["STOCK1", "STOCK2", "STOCK3"],
            "confidence": 90
        }}
    ]
}}

GUIDELINES:
- Focus on Indian markets (NSE/BSE listed stocks)
- Consider retail investor perspective (₹10k-₹10L investment range)
- Include both fundamental and technical analysis
- Mention specific stock symbols where relevant
- Consider current market volatility and global factors
- Provide confidence scores (0-100) for each insight
- Balance risk and reward in recommendations
- Consider different investment timeframes
- Include defensive and growth opportunities
"""

# Individual AI model handlers
async def query_openai(prompt: str) -> Dict[str, Any]:
    """Query OpenAI GPT-4 for market insights"""
    try:
        start_time = time.time()
        response = await ai_clients.openai_client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=2000,
            timeout=30
        )
        
        content = response.choices[0].message.content.strip()
        
        # Extract JSON from response
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "{" in content:
            start = content.find("{")
            end = content.rfind("}") + 1
            content = content[start:end]
        
        result = json.loads(content)
        elapsed = time.time() - start_time
        
        return {
            "model": "OpenAI GPT-4 Turbo",
            "status": "ok", 
            "elapsed_seconds": elapsed,
            "data": result,
            "error": None
        }
    except Exception as e:
        return {
            "model": "OpenAI GPT-4 Turbo",
            "status": "error",
            "elapsed_seconds": 0,
            "data": {},
            "error": str(e)
        }

async def query_gemini(prompt: str) -> Dict[str, Any]:
    """Query Google Gemini for market insights"""
    try:
        start_time = time.time()
        model = genai.GenerativeModel('gemini-pro')
        
        response = await asyncio.wait_for(
            asyncio.to_thread(model.generate_content, prompt),
            timeout=30
        )
        
        content = response.text.strip()
        
        # Extract JSON from response
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "{" in content:
            start = content.find("{")
            end = content.rfind("}") + 1
            content = content[start:end]
        
        result = json.loads(content)
        elapsed = time.time() - start_time
        
        return {
            "model": "Google Gemini Pro",
            "status": "ok",
            "elapsed_seconds": elapsed, 
            "data": result,
            "error": None
        }
    except Exception as e:
        return {
            "model": "Google Gemini Pro",
            "status": "error",
            "elapsed_seconds": 0,
            "data": {},
            "error": str(e)
        }

async def query_claude(prompt: str) -> Dict[str, Any]:
    """Query Anthropic Claude for market insights"""
    try:
        start_time = time.time()
        response = await asyncio.wait_for(
            asyncio.to_thread(
                ai_clients.anthropic_client.messages.create,
                model="claude-3-sonnet-20240229",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            ),
            timeout=30
        )
        
        content = response.content[0].text.strip()
        
        # Extract JSON from response
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "{" in content:
            start = content.find("{")
            end = content.rfind("}") + 1
            content = content[start:end]
        
        result = json.loads(content)
        elapsed = time.time() - start_time
        
        return {
            "model": "Anthropic Claude 3 Sonnet",
            "status": "ok",
            "elapsed_seconds": elapsed,
            "data": result, 
            "error": None
        }
    except Exception as e:
        return {
            "model": "Anthropic Claude 3 Sonnet",
            "status": "error",
            "elapsed_seconds": 0,
            "data": {},
            "error": str(e)
        }

async def query_mistral(prompt: str) -> Dict[str, Any]:
    """Query Mistral AI for market insights"""
    try:
        start_time = time.time()
        response = await asyncio.wait_for(
            asyncio.to_thread(
                ai_clients.mistral_client.chat,
                model="mistral-large-latest",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=2000
            ),
            timeout=30
        )
        
        content = response.choices[0].message.content.strip()
        
        # Extract JSON from response
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "{" in content:
            start = content.find("{")
            end = content.rfind("}") + 1
            content = content[start:end]
        
        result = json.loads(content)
        elapsed = time.time() - start_time
        
        return {
            "model": "Mistral Large",
            "status": "ok",
            "elapsed_seconds": elapsed,
            "data": result,
            "error": None
        }
    except Exception as e:
        return {
            "model": "Mistral Large", 
            "status": "error",
            "elapsed_seconds": 0,
            "data": {},
            "error": str(e)
        }

async def query_groq(prompt: str) -> Dict[str, Any]:
    """Query Groq Llama for market insights"""
    try:
        start_time = time.time()
        response = await asyncio.wait_for(
            asyncio.to_thread(
                ai_clients.groq_client.chat.completions.create,
                messages=[{"role": "user", "content": prompt}],
                model="mixtral-8x7b-32768",
                temperature=0.3,
                max_tokens=2000
            ),
            timeout=30
        )
        
        content = response.choices[0].message.content.strip()
        
        # Extract JSON from response  
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "{" in content:
            start = content.find("{")
            end = content.rfind("}") + 1
            content = content[start:end]
        
        result = json.loads(content)
        elapsed = time.time() - start_time
        
        return {
            "model": "Groq Mixtral-8x7B",
            "status": "ok",
            "elapsed_seconds": elapsed,
            "data": result,
            "error": None
        }
    except Exception as e:
        return {
            "model": "Groq Mixtral-8x7B",
            "status": "error", 
            "elapsed_seconds": 0,
            "data": {},
            "error": str(e)
        }

async def query_deepseek(prompt: str) -> Dict[str, Any]:
    """Query DeepSeek via API for market insights"""
    try:
        start_time = time.time()
        
        # DeepSeek API endpoint (replace with actual endpoint)
        async with aiohttp.ClientSession() as session:
            headers = {
                "Authorization": f"Bearer {os.getenv('DEEPSEEK_API_KEY')}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": "deepseek-chat",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "max_tokens": 2000
            }
            
            async with session.post(
                "https://api.deepseek.com/v1/chat/completions",
                json=payload,
                headers=headers,
                timeout=30
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    content = data["choices"][0]["message"]["content"].strip()
                    
                    # Extract JSON from response
                    if "```json" in content:
                        content = content.split("```json")[1].split("```")[0].strip()
                    elif "{" in content:
                        start = content.find("{")
                        end = content.rfind("}") + 1
                        content = content[start:end]
                    
                    result = json.loads(content)
                    elapsed = time.time() - start_time
                    
                    return {
                        "model": "DeepSeek V3",
                        "status": "ok",
                        "elapsed_seconds": elapsed,
                        "data": result,
                        "error": None
                    }
                else:
                    raise Exception(f"API returned status {response.status}")
                    
    except Exception as e:
        return {
            "model": "DeepSeek V3",
            "status": "error",
            "elapsed_seconds": 0,
            "data": {},
            "error": str(e)
        }

# Insight merger and consensus builder
def merge_insights(results: List[Dict[str, Any]]) -> MergedInsights:
    """Merge insights from multiple AI models with consensus weighting"""
    
    successful_results = [r for r in results if r["status"] == "ok" and r["data"]]
    
    if not successful_results:
        # Return empty insights if no models succeeded
        return MergedInsights(
            market_outlook="Unable to generate market outlook due to AI model failures.",
            recommendations=[],
            risks=[],
            opportunities=[],
            sector_insights=[],
            model_count=len(results),
            successful_models=0,
            generated_at=datetime.now(),
            market_data=MarketDataModel(
                nifty_50_change=0, bank_nifty_change=0, sensex_change=0,
                vix_level=15, dollar_inr=83, crude_oil=70, gold_price=2000
            )
        )
    
    # Merge market outlooks
    outlooks = [r["data"].get("market_outlook", "") for r in successful_results if r["data"].get("market_outlook")]
    merged_outlook = " ".join(outlooks) if outlooks else "Market outlook unavailable."
    
    # Aggregate recommendations with confidence weighting
    all_recommendations = []
    for result in successful_results:
        recs = result["data"].get("recommendations", [])
        for rec in recs:
            # Normalize the recommendation structure
            normalized_rec = RecommendationModel(
                title=rec.get("title", "Unknown"),
                detail=rec.get("detail", ""),
                sector=rec.get("sector", "general"),
                impact=rec.get("impact", "medium"),
                timeframe=rec.get("timeframe", "medium_term"),
                risk_level=rec.get("risk_level", "medium"),
                confidence=float(rec.get("confidence", 50)),
                model_count=1
            )
            all_recommendations.append(normalized_rec)
    
    # Group similar recommendations
    merged_recommendations = []
    processed_titles = set()
    
    for rec in all_recommendations:
        if rec.title not in processed_titles:
            similar_recs = [r for r in all_recommendations if r.title == rec.title]
            if similar_recs:
                # Calculate average confidence
                avg_confidence = statistics.mean([r.confidence for r in similar_recs])
                model_count = len(similar_recs)
                
                merged_rec = rec.model_copy()
                merged_rec.avg_confidence = avg_confidence
                merged_rec.model_count = model_count
                merged_rec.confidence = avg_confidence
                
                merged_recommendations.append(merged_rec)
                processed_titles.add(rec.title)
    
    # Sort by confidence and model agreement
    merged_recommendations.sort(key=lambda x: (x.model_count, x.avg_confidence), reverse=True)
    
    # Similar processing for risks, opportunities, and sector insights
    all_risks = []
    for result in successful_results:
        risks = result["data"].get("risks", [])
        for risk in risks:
            all_risks.append(RiskModel(
                title=risk.get("title", "Unknown Risk"),
                reason=risk.get("reason", ""),
                impact=risk.get("impact", "medium"),
                probability=risk.get("probability", "medium"),
                mitigation=risk.get("mitigation", ""),
                confidence=float(risk.get("confidence", 50))
            ))
    
    all_opportunities = []
    for result in successful_results:
        opps = result["data"].get("opportunities", [])
        for opp in opps:
            all_opportunities.append(OpportunityModel(
                theme=opp.get("theme", "Unknown Opportunity"),
                tip=opp.get("tip", ""),
                entry_strategy=opp.get("entry_strategy", ""),
                potential_returns=opp.get("potential_returns", "Unknown"),
                sentiment=opp.get("sentiment", "Neutral"),
                confidence=float(opp.get("confidence", 50))
            ))
    
    all_sector_insights = []
    for result in successful_results:
        sectors = result["data"].get("sector_insights", [])
        for sector in sectors:
            all_sector_insights.append(SectorInsightModel(
                sector=sector.get("sector", "Unknown"),
                outlook=sector.get("outlook", "Neutral"),
                rationale=sector.get("rationale", ""),
                key_stocks=sector.get("key_stocks", []),
                confidence=float(sector.get("confidence", 50))
            ))
    
    # Get market data (this should be passed from the main function)
    market_data = MarketDataModel(
        nifty_50_change=0, bank_nifty_change=0, sensex_change=0,
        vix_level=15, dollar_inr=83, crude_oil=70, gold_price=2000
    )
    
    return MergedInsights(
        market_outlook=merged_outlook,
        recommendations=merged_recommendations[:10],  # Top 10 recommendations
        risks=all_risks[:8],  # Top 8 risks
        opportunities=all_opportunities[:8],  # Top 8 opportunities  
        sector_insights=all_sector_insights[:10],  # Top 10 sector insights
        model_count=len(results),
        successful_models=len(successful_results),
        generated_at=datetime.now(),
        market_data=market_data
    )

# Performance metrics calculator
def calculate_performance_metrics(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate performance metrics for the AI models"""
    
    successful_results = [r for r in results if r["status"] == "ok"]
    total_results = len(results)
    
    if not successful_results:
        return {
            "overall_performance": 0,
            "consensus_percent": 0,
            "avg_confidence": 0,
            "response_times": {},
            "success_rates": {}
        }
    
    # Calculate metrics
    overall_performance = (len(successful_results) / total_results) * 100
    
    # Calculate consensus by comparing recommendation titles
    all_rec_titles = []
    for result in successful_results:
        recs = result["data"].get("recommendations", [])
        titles = [rec.get("title", "") for rec in recs]
        all_rec_titles.extend(titles)
    
    if all_rec_titles:
        unique_titles = set(all_rec_titles)
        consensus_count = sum(1 for title in unique_titles if all_rec_titles.count(title) > 1)
        consensus_percent = (consensus_count / len(unique_titles)) * 100
    else:
        consensus_percent = 0
    
    # Calculate average confidence
    all_confidences = []
    for result in successful_results:
        for section in ["recommendations", "risks", "opportunities", "sector_insights"]:
            items = result["data"].get(section, [])
            confidences = [float(item.get("confidence", 50)) for item in items if "confidence" in item]
            all_confidences.extend(confidences)
    
    avg_confidence = statistics.mean(all_confidences) if all_confidences else 0
    
    # Response times and success rates by model
    response_times = {r["model"]: r["elapsed_seconds"] for r in results}
    success_rates = {r["model"]: "ok" if r["status"] == "ok" else "error" for r in results}
    
    return {
        "overall_performance": overall_performance,
        "consensus_percent": consensus_percent,
        "avg_confidence": avg_confidence,
        "response_times": response_times,
        "success_rates": success_rates,
        "total_models": total_results,
        "successful_models": len(successful_results)
    }

# Main API endpoints
@router.get("/insights", response_model=AIInsightsResponse)
async def get_ai_insights():
    """Get comprehensive AI-powered market insights from multiple models"""
    
    try:
        logger.info("Starting AI insights generation...")
        
        # Fetch current market data
        market_data = await fetch_market_data_with_cache()
        logger.info(f"Market data fetched: {market_data}")
        
        # Generate analysis prompt
        prompt = generate_market_analysis_prompt(market_data)
        
        # Query all available AI models concurrently
        tasks = []
        
        if ai_clients.openai_client:
            tasks.append(query_openai(prompt))
        if ai_clients.anthropic_client:
            tasks.append(query_claude(prompt))
        if ai_clients.mistral_client:
            tasks.append(query_mistral(prompt))
        if ai_clients.groq_client:
            tasks.append(query_groq(prompt))
        if os.getenv("GOOGLE_API_KEY"):
            tasks.append(query_gemini(prompt))
        if os.getenv("DEEPSEEK_API_KEY"):
            tasks.append(query_deepseek(prompt))
        
        if not tasks:
            raise HTTPException(status_code=500, detail="No AI models configured")
        
        logger.info(f"Querying {len(tasks)} AI models...")
        
        # Execute all queries concurrently with timeout
        results = await asyncio.wait_for(asyncio.gather(*tasks), timeout=60)
        
        logger.info(f"Received {len(results)} results from AI models")
        
        # Process results and build API response models
        per_model_results = []
        for result in results:
            try:
                model_result = AIModelResult(
                    model=result["model"],
                    status=result["status"],
                    elapsed_seconds=result["elapsed_seconds"],
                    error=result.get("error")
                )
                
                if result["status"] == "ok" and result["data"]:
                    # Parse recommendations
                    recs = result["data"].get("recommendations", [])
                    model_result.recommendations = [
                        RecommendationModel(
                            title=rec.get("title", ""),
                            detail=rec.get("detail", ""),
                            sector=rec.get("sector", "general"),
                            impact=rec.get("impact", "medium"),
                            timeframe=rec.get("timeframe", "medium_term"),
                            risk_level=rec.get("risk_level", "medium"),
                            confidence=float(rec.get("confidence", 50))
                        ) for rec in recs
                    ]
                    
                    # Parse risks
                    risks = result["data"].get("risks", [])
                    model_result.risks = [
                        RiskModel(
                            title=risk.get("title", ""),
                            reason=risk.get("reason", ""),
                            impact=risk.get("impact", "medium"),
                            probability=risk.get("probability", "medium"),
                            mitigation=risk.get("mitigation", ""),
                            confidence=float(risk.get("confidence", 50))
                        ) for risk in risks
                    ]
                    
                    # Parse opportunities
                    opps = result["data"].get("opportunities", [])
                    model_result.opportunities = [
                        OpportunityModel(
                            theme=opp.get("theme", ""),
                            tip=opp.get("tip", ""),
                            entry_strategy=opp.get("entry_strategy", ""),
                            potential_returns=opp.get("potential_returns", ""),
                            sentiment=opp.get("sentiment", "Neutral"),
                            confidence=float(opp.get("confidence", 50))
                        ) for opp in opps
                    ]
                    
                    # Parse sector insights
                    sectors = result["data"].get("sector_insights", [])
                    model_result.sector_insights = [
                        SectorInsightModel(
                            sector=sector.get("sector", ""),
                            outlook=sector.get("outlook", "Neutral"),
                            rationale=sector.get("rationale", ""),
                            key_stocks=sector.get("key_stocks", []),
                            confidence=float(sector.get("confidence", 50))
                        ) for sector in sectors
                    ]
                    
                    # Market outlook
                    model_result.market_outlook = result["data"].get("market_outlook", "")
                
                per_model_results.append(model_result)
                
            except Exception as e:
                logger.error(f"Error processing result from {result['model']}: {e}")
                # Create error result
                error_result = AIModelResult(
                    model=result["model"],
                    status="error",
                    elapsed_seconds=result.get("elapsed_seconds", 0),
                    error=f"Processing error: {str(e)}"
                )
                per_model_results.append(error_result)
        
        # Merge insights from all successful models
        merged_insights = merge_insights(results)
        merged_insights.market_data = market_data
        
        # Calculate performance metrics
        performance_metrics = calculate_performance_metrics(results)
        
        logger.info(f"Successfully generated insights with {merged_insights.successful_models}/{merged_insights.model_count} models")
        
        return AIInsightsResponse(
            merged_insights=merged_insights,
            per_model_results=per_model_results,
            performance_metrics=performance_metrics
        )
        
    except asyncio.TimeoutError:
        logger.error("Timeout while querying AI models")
        raise HTTPException(status_code=504, detail="Request timeout while generating insights")
    
    except Exception as e:
        logger.error(f"Error generating AI insights: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Failed to generate insights: {str(e)}")

@router.get("/models-status")
async def get_models_status():
    """Get the status of all configured AI models"""
    
    models_status = []
    
    # Check each model's availability
    if ai_clients.openai_client and os.getenv("OPENAI_API_KEY"):
        models_status.append({
            "model": "gpt-4-turbo-preview",
            "status": "configured",
            "icon": "🤖",
            "provider": "OpenAI"
        })
    else:
        models_status.append({
            "model": "OpenAI GPT-4 Turbo", 
            "status": "not_configured",
            "icon": "🤖",
            "provider": "OpenAI"
        })
    
    # FIXED: Use ANTHROPIC_API_KEY consistently
    if ai_clients.anthropic_client and os.getenv("ANTHROPIC_API_KEY"):
        models_status.append({
            "model": "Anthropic Claude 3 Sonnet",
            "status": "configured", 
            "icon": "🧠",
            "provider": "Anthropic"
        })
    else:
        models_status.append({
            "model": "Anthropic Claude 3 Sonnet",
            "status": "not_configured",
            "icon": "🧠", 
            "provider": "Anthropic"
        })
        # FIXED: Use MISTRAL_API_KEY consistently
    if ai_clients.mistral_client and os.getenv("MISTRAL_API_KEY"):
        models_status.append({
            "model": "Mistral Large",
            "status": "configured",
            "icon": "🌪️",
            "provider": "Mistral AI"
        })
    else:
        models_status.append({
            "model": "Mistral Large",
            "status": "not_configured", 
            "icon": "🌪️",
            "provider": "Mistral AI"
        })
    
    if ai_clients.groq_client and os.getenv("GROQ_API_KEY"):
        models_status.append({
            "model": "Groq Mixtral-8x7B",
            "status": "configured",
            "icon": "⚡",
            "provider": "Groq"
        })
    else:
        models_status.append({
            "model": "Groq Mixtral-8x7B", 
            "status": "not_configured",
            "icon": "⚡",
            "provider": "Groq"
        })
    
    if os.getenv("GOOGLE_API_KEY"):
        models_status.append({
            "model": "gemini-2.5-flash",
            "status": "configured",
            "icon": "🔮",
            "provider": "Google"
        })
    else:
        models_status.append({
            "model": "gemini-2.5-flash",
            "status": "not_configured",
            "icon": "🔮", 
            "provider": "Google"
        })
    
    if os.getenv("DEEPSEEK_API_KEY"):
        models_status.append({
            "model": "DeepSeek V3",
            "status": "configured",
            "icon": "🔍",
            "provider": "DeepSeek"
        })
    else:
        models_status.append({
            "model": "DeepSeek V3",
            "status": "not_configured",
            "icon": "🔍",
            "provider": "DeepSeek"  
        })
    
    configured_count = len([m for m in models_status if m["status"] == "configured"])
    
    return {
        "data": models_status,
        "summary": {
            "total_models": len(models_status),
            "configured_models": configured_count,
            "configuration_rate": (configured_count / len(models_status)) * 100
        }
    }

@router.get("/performance") 
async def get_ai_performance():
    """Get AI model performance metrics and historical data"""
    
    try:
        # This would typically fetch from a database of historical performance
        # For now, we'll return mock data that matches the expected structure
        
        return {
            "data": {
                "overall_performance": 87.5,
                "consensus_percent": 73.2,
                "avg_confidence": 82.4,
                "model_reliability": {
                    "OpenAI GPT-4 Turbo": 95.2,
                    "Anthropic Claude 3 Sonnet": 92.1,
                    "Google Gemini Pro": 89.7,
                    "Mistral Large": 86.3,
                    "Groq Mixtral-8x7B": 84.9,
                    "DeepSeek V3": 81.5
                },
                "avg_response_time": {
                    "OpenAI GPT-4 Turbo": 3.2,
                    "Anthropic Claude 3 Sonnet": 2.8,
                    "Google Gemini Pro": 2.1,
                    "Mistral Large": 1.9,
                    "Groq Mixtral-8x7B": 0.8,
                    "DeepSeek V3": 2.5
                },
                "last_updated": datetime.now().isoformat()
            }
        }
    
    except Exception as e:
        logger.error(f"Error fetching AI performance: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch performance metrics")

@router.get("/market-data")
async def get_market_data():
    """Get current market data used for AI analysis"""
    
    try:
        market_data = await fetch_market_data()
        
        return {
            "data": market_data,
            "timestamp": datetime.now().isoformat(),
            "source": "Yahoo Finance"
        }
    
    except Exception as e:
        logger.error(f"Error fetching market data: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch market data")

@router.post("/insights/refresh")
async def refresh_insights():
    """Force refresh of AI insights (same as GET /insights but as POST for explicit refresh)"""
    
    return await get_ai_insights()

# Additional utility endpoints for retail investors

@router.get("/sectors/analysis")
async def get_sector_analysis():
    """Get detailed sector-wise analysis for Indian markets"""
    
    try:
        # Define major Indian market sectors
        indian_sectors = [
            "Banking & Financial Services",
            "Information Technology", 
            "Pharmaceuticals",
            "Fast Moving Consumer Goods (FMCG)",
            "Automobiles",
            "Energy & Power",
            "Infrastructure & Construction",
            "Metals & Mining",
            "Telecommunications",
            "Retail & E-commerce"
        ]
        
        market_data = await fetch_market_data()
        
        # Generate sector-specific prompt
        sector_prompt = f"""
        Analyze the current outlook for major Indian market sectors based on recent market conditions.
        
        Current Market Context:
        - Nifty 50: {market_data.nifty_50_change:+.2f}%
        - Bank Nifty: {market_data.bank_nifty_change:+.2f}%
        - VIX: {market_data.vix_level:.1f}
        - USD/INR: ₹{market_data.dollar_inr:.2f}
        
        Provide analysis for these sectors: {', '.join(indian_sectors)}
        
        Return JSON format with sector analysis including outlook, key drivers, top stocks, and investment thesis.
        """
        
        # Use the most reliable model (OpenAI) for sector analysis
        if ai_clients.openai_client:
            result = await query_openai(sector_prompt)
            
            if result["status"] == "ok":
                return {
                    "data": result["data"],
                    "market_context": market_data,
                    "generated_at": datetime.now().isoformat()
                }
        
        return {
            "data": {
                "sectors": [
                    {
                        "name": sector,
                        "outlook": "Neutral",
                        "rationale": "Analysis unavailable - please try again later",
                        "key_stocks": [],
                        "confidence": 0
                    } for sector in indian_sectors
                ]
            },
            "market_context": market_data,
            "generated_at": datetime.now().isoformat()
        }
    
    except Exception as e:
        logger.error(f"Error generating sector analysis: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate sector analysis")

@router.get("/risk-assessment")
async def get_risk_assessment():
    """Get comprehensive risk assessment for current market conditions"""
    
    try:
        market_data = await fetch_market_data()
        
        # Calculate risk metrics
        market_risk_level = "Low"
        if market_data.vix_level > 25:
            market_risk_level = "High"
        elif market_data.vix_level > 20:
            market_risk_level = "Medium"
        
        # Generate risk-focused prompt
        risk_prompt = f"""
        Conduct a comprehensive risk assessment for Indian retail investors based on current market conditions.
        
        Market Data:
        - VIX Level: {market_data.vix_level:.1f}
        - USD/INR: ₹{market_data.dollar_inr:.2f}  
        - Crude Oil: ${market_data.crude_oil:.2f}
        - Market Changes: Nifty {market_data.nifty_50_change:+.2f}%, Bank Nifty {market_data.bank_nifty_change:+.2f}%
        
        Provide detailed risk analysis covering:
        1. Market risks (systematic and unsystematic)
        2. Sector-specific risks
        3. Macroeconomic risks
        4. Global risks affecting Indian markets
        5. Risk mitigation strategies for retail investors
        
        Return in JSON format with risk categories, impact levels, and mitigation strategies.
        """
        
        # Query multiple models for risk assessment
        tasks = []
        if ai_clients.openai_client:
            tasks.append(query_openai(risk_prompt))
        if ai_clients.anthropic_client:
            tasks.append(query_claude(risk_prompt))
        
        if tasks:
            results = await asyncio.gather(*tasks)
            successful_results = [r for r in results if r["status"] == "ok"]
            
            if successful_results:
                # Merge risk assessments
                all_risks = []
                for result in successful_results:
                    risks = result["data"].get("risks", [])
                    all_risks.extend(risks)
                
                return {
                    "data": {
                        "overall_risk_level": market_risk_level,
                        "vix_level": market_data.vix_level,
                        "detailed_risks": all_risks,
                        "risk_factors": {
                            "market_volatility": market_data.vix_level,
                            "currency_risk": abs(market_data.dollar_inr - 82) / 82 * 100,
                            "commodity_risk": "Medium" if market_data.crude_oil > 80 else "Low"
                        }
                    },
                    "generated_at": datetime.now().isoformat()
                }
        
        # Fallback response
        return {
            "data": {
                "overall_risk_level": market_risk_level,
                "vix_level": market_data.vix_level,
                "message": "Risk assessment unavailable - AI models not responding"
            },
            "generated_at": datetime.now().isoformat()
        }
    
    except Exception as e:
        logger.error(f"Error generating risk assessment: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate risk assessment")

@router.get("/investment-themes")
async def get_investment_themes():
    """Get current investment themes and trending opportunities"""
    
    try:
        market_data = await fetch_market_data()
        
        themes_prompt = f"""
        Identify the top investment themes and trending opportunities in Indian markets for retail investors.
        
        Current Market Context:
        - Market Performance: Nifty {market_data.nifty_50_change:+.2f}%, Bank Nifty {market_data.bank_nifty_change:+.2f}%
        - USD/INR: ₹{market_data.dollar_inr:.2f}
        - Crude Oil: ${market_data.crude_oil:.2f}
        - Gold: ${market_data.gold_price:.2f}
        
        Focus on:
        1. Emerging investment themes (AI, Clean Energy, Digital India, etc.)
        2. Sectoral rotations and opportunities
        3. Value vs Growth opportunities
        4. Small/Mid/Large cap themes
        5. Thematic ETFs and mutual fund categories
        
        Provide actionable themes with entry strategies, risk levels, and expected timeframes.
        Return in JSON format with theme details, rationale, and implementation strategies.
        """
        
        if ai_clients.openai_client:
            result = await query_openai(themes_prompt)
            
            if result["status"] == "ok":
                return {
                    "data": result["data"],
                    "market_context": {
                        "nifty_change": market_data.nifty_50_change,
                        "bank_nifty_change": market_data.bank_nifty_change,
                        "usd_inr": market_data.dollar_inr,
                        "vix": market_data.vix_level
                    },
                    "generated_at": datetime.now().isoformat()
                }
        
        return {
            "data": {
                "themes": [
                    {
                        "name": "Digital Transformation",
                        "description": "Technology and digitization trends in India",
                        "sectors": ["IT", "Fintech", "E-commerce"],
                        "risk_level": "Medium",
                        "timeframe": "Long Term"
                    },
                    {
                        "name": "Infrastructure Development", 
                        "description": "Government infrastructure spending and development",
                        "sectors": ["Construction", "Cement", "Steel"],
                        "risk_level": "Medium",
                        "timeframe": "Medium Term"
                    }
                ],
                "message": "AI-generated themes unavailable - showing default themes"
            },
            "generated_at": datetime.now().isoformat()
        }
    
    except Exception as e:
        logger.error(f"Error generating investment themes: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate investment themes")

# Health check endpoint
@router.get("/health")
async def health_check():
    """Health check endpoint for the AI insights service"""
    
    # Check if at least one AI model is configured
    configured_models = 0
    model_status = {}
    
    if ai_clients.openai_client and os.getenv("OPENAI_API_KEY"):
        configured_models += 1
        model_status["openai"] = "configured"
    else:
        model_status["openai"] = "not_configured"
    
    # FIXED: Use ANTHROPIC_API_KEY consistently
    if ai_clients.anthropic_client and os.getenv("ANTHROPIC_API_KEY"):
        configured_models += 1
        model_status["anthropic"] = "configured"
    else:
        model_status["anthropic"] = "not_configured"
    
    if ai_clients.mistral_client and os.getenv("MISTRAL_API_KEY"):
        configured_models += 1
        model_status["mistral"] = "configured"
    else:
        model_status["mistral"] = "not_configured"
    
    if ai_clients.groq_client and os.getenv("GROQ_API_KEY"):
        configured_models += 1
        model_status["groq"] = "configured"
    else:
        model_status["groq"] = "not_configured"
    
    # FIXED: Use GOOGLE_API_KEY consistently
    if os.getenv("GOOGLE_API_KEY"):
        configured_models += 1
        model_status["gemini"] = "configured"
    else:
        model_status["gemini"] = "not_configured"

    if os.getenv("DEEPSEEK_API_KEY"):
        configured_models += 1
        model_status["deepseek"] = "configured"
    else:
        model_status["deepseek"] = "not_configured"
    
    return {
        "status": "healthy" if configured_models > 0 else "unhealthy",
        "configured_models": configured_models,
        "total_models": 6,  # FIXED: Should be 6, not 7
        "model_status": model_status,
        "timestamp": datetime.now().isoformat(),
        "service": "AI Market Insights API"
    }

def debug_environment_setup():
    """Debug function to check environment setup"""
    print("=== Environment Variables Debug ===")
    
    required_vars = [
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",  # Not CLAUDE_API_KEY
        "MISTRAL_API_KEY", 
        "GROQ_API_KEY",
        "GOOGLE_API_KEY",
        "DEEPSEEK_API_KEY"
    ]
    
    configured = []
    missing = []
    
    for var in required_vars:
        if os.getenv(var):
            configured.append(var)
            print(f"✓ {var}: {'*' * 20}")  # Hide actual key
        else:
            missing.append(var)
            print(f"✗ {var}: NOT SET")
    
    print(f"\nConfigured: {len(configured)}/{len(required_vars)}")
    print(f"Missing: {missing}")
    
    # Test client initialization
    print("\n=== Client Initialization Test ===")
    try:
        test_clients = AIClients()
        print(f"OpenAI client: {'✓' if test_clients.openai_client else '✗'}")
        print(f"Anthropic client: {'✓' if test_clients.anthropic_client else '✗'}")
        print(f"Mistral client: {'✓' if test_clients.mistral_client else '✗'}")
        print(f"Groq client: {'✓' if test_clients.groq_client else '✗'}")
        print(f"Gemini client: {'✓' if os.getenv('GOOGLE_API_KEY') else '✗'}")
        print(f"DeepSeek client: {'✓' if os.getenv('DEEPSEEK_API_KEY') else '✗'}")
        print("\n")
        print("Client initialization successful.")
        del test_clients
    except Exception as e:
        print(f"Client initialization error: {e}")
    
    print("=== End Debug ===\n")
