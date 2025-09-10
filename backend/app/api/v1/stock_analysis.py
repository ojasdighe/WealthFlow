from fastapi import FastAPI, HTTPException, Query, APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import asyncio
import json
import time
import re
from datetime import datetime, timedelta
from pathlib import Path
import logging
from playwright.async_api import async_playwright
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create the main app and router
app = FastAPI(
    title="Google Finance Scraper API",
    description="A comprehensive FastAPI service for scraping Google Finance data using Playwright",
    version="2.0.0"
)

# API v1 router
api_v1_router = APIRouter(prefix="/api/v1", tags=["v1"])

# Pydantic models
class CompanyInfo(BaseModel):
    symbol: str
    company_name: str
    about: str
    ceo: str
    employees: str
    website: str
    headquarters: str
    founded: str
    primary_exchange: str

class QuoteData(BaseModel):
    symbol: str
    company_name: str
    current_price: str
    price_change: str
    percentage_change: str
    previous_close: str
    day_range: str
    year_range: str
    market_cap: str
    avg_volume: str
    pe_ratio: str
    dividend_yield: str
    market_status: str
    timestamp: str

class ComprehensiveResponse(BaseModel):
    symbol: str
    quote: QuoteData
    company_info: CompanyInfo
    charts: Dict[str, Any]
    timestamp: str

class ScrapeRequest(BaseModel):
    symbols: List[str]
    include_charts: bool = True
    include_company_info: bool = True
    chart_timeframes: List[str] = ['1D', '1M', '6M', '1Y', '5Y']

class SearchResult(BaseModel):
    symbol: str
    name: str
    exchange: str
    url: str

# Enhanced Google Finance Scraper Class
class EnhancedGoogleFinanceScraper:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    async def __aenter__(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=[
                '--no-sandbox',
                '--disable-blink-features=AutomationControlled',
                '--disable-web-security',
                '--allow-running-insecure-content',
                '--disable-dev-shm-usage',
                '--disable-extensions',
                '--disable-plugins',
                '--disable-gpu'
            ]
        )
        
        self.context = await self.browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080}
        )
        
        self.page = await self.context.new_page()
        
        await self.page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
        """)
        
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    def format_ticker(self, ticker: str) -> str:
        """Convert ticker format for Google Finance URL"""
        if ':' in ticker:
            return ticker
        # Common Indian stocks
        indian_stocks = ['INFY', 'TCS', 'RELIANCE', 'HDFCBANK', 'ICICIBANK', 'KOTAKBANK', 'SBIN', 'ITC', 'HINDUNILVR', 'BHARTIARTL']
        if ticker.upper() in indian_stocks:
            return f"{ticker}:NSE"
        # Default to NASDAQ for US stocks
        return f"{ticker}:NASDAQ"

    def clean_text(self, text: str) -> str:
        """Clean and normalize text data"""
        if not text:
            return 'N/A'
        cleaned = re.sub(r'\s+', ' ', text.strip())
        cleaned = re.sub(r'[\u200b\u200c\u200d\ufeff]', '', cleaned)
        return cleaned if cleaned else 'N/A'

    def extract_numerical_value(self, text: str) -> str:
        """Extract numerical values from text"""
        if not text:
            return 'N/A'
        
        # Remove common prefixes/suffixes and clean
        cleaned = text.replace('$', '').replace('₹', '').replace(',', '').strip()
        
        # Handle ranges (e.g., "10.50 - 12.30")
        if ' - ' in cleaned:
            return cleaned
        
        # Extract first numerical value found
        match = re.search(r'[\d,]+\.?\d*', cleaned)
        if match:
            return match.group()
        
        return text.strip() if text.strip() else 'N/A'

    async def scrape_comprehensive_data(self, symbol: str) -> Dict[str, Any]:
        """Scrape comprehensive financial data for a symbol"""
        logger.info(f"Scraping comprehensive data for {symbol}")
        
        try:
            formatted_symbol = self.format_ticker(symbol)
            url = f'https://www.google.com/finance/quote/{formatted_symbol}'
            
            logger.info(f"Navigating to: {url}")
            await self.page.goto(url, wait_until='domcontentloaded', timeout=30000)
            await asyncio.sleep(5)
            
            # Initialize data structures
            quote_data = self._initialize_quote_data(symbol)
            company_info = self._initialize_company_info(symbol)
            
            # Wait for page to load
            try:
                await self.page.wait_for_selector('div.zzDege, div.YMlKec, h1', timeout=10000)
            except:
                pass
            
            # Extract basic quote information
            await self._extract_basic_quote(quote_data)
            
            # Extract enhanced financial metrics
            await self._extract_financial_metrics(quote_data)
            
            # Extract company information
            await self._extract_company_information(company_info)
            
            # Extract market status
            await self._extract_market_status(quote_data)
            
            return {
                'quote': quote_data,
                'company_info': company_info,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
        except Exception as e:
            logger.error(f"Error scraping comprehensive data for {symbol}: {str(e)}")
            return {
                'quote': self._initialize_quote_data(symbol, error=str(e)),
                'company_info': self._initialize_company_info(symbol),
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }

    def _initialize_quote_data(self, symbol: str, error: str = None) -> Dict[str, Any]:
        """Initialize quote data structure"""
        data = {
            'symbol': symbol,
            'company_name': 'N/A',
            'current_price': 'N/A',
            'price_change': 'N/A',
            'percentage_change': 'N/A',
            'previous_close': 'N/A',
            'day_range': 'N/A',
            'year_range': 'N/A',
            'market_cap': 'N/A',
            'avg_volume': 'N/A',
            'pe_ratio': 'N/A',
            'dividend_yield': 'N/A',
            'market_status': 'N/A',
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        if error:
            data['error'] = error
        return data

    def _initialize_company_info(self, symbol: str) -> Dict[str, Any]:
        """Initialize company info structure"""
        return {
            'symbol': symbol,
            'company_name': 'N/A',
            'about': 'N/A',
            'ceo': 'N/A',
            'employees': 'N/A',
            'website': 'N/A',
            'headquarters': 'N/A',
            'founded': 'N/A',
            'primary_exchange': 'N/A'
        }

    async def _extract_basic_quote(self, quote_data: Dict[str, Any]):
        """Extract basic quote information"""
        # Company name
        name_selectors = [
            'div.zzDege',
            'h1.zzDege', 
            'div[data-attrid="title"] h1',
            'h1'
        ]
        
        for selector in name_selectors:
            try:
                element = await self.page.query_selector(selector)
                if element and await element.is_visible():
                    text = await element.inner_text()
                    if text and len(text.strip()) > 1 and not self._is_numeric(text):
                        quote_data['company_name'] = self.clean_text(text)
                        logger.info(f"Found company name: {text}")
                        break
            except:
                continue

        # Current price
        price_selectors = [
            'div.YMlKec.fxKbKc',
            'div.YMlKec',
            '[data-last-price]'
        ]
        
        for selector in price_selectors:
            try:
                element = await self.page.query_selector(selector)
                if element and await element.is_visible():
                    text = await element.inner_text()
                    if text and any(char.isdigit() for char in text):
                        quote_data['current_price'] = text.replace(',', '').strip()
                        logger.info(f"Found current price: {text}")
                        break
            except:
                continue

        # Price change and percentage change
        await self._extract_price_changes(quote_data)

    async def _extract_price_changes(self, quote_data: Dict[str, Any]):
        """Extract price and percentage changes"""
        # Percentage change
        percentage_selectors = [
            'div.enJeMd div.JwB6zf',
            'div.JwB6zf',
            '.JwB6zf'
        ]
        
        for selector in percentage_selectors:
            try:
                element = await self.page.query_selector(selector)
                if element and await element.is_visible():
                    text = await element.inner_text()
                    if text and '%' in text:
                        quote_data['percentage_change'] = text.strip()
                        logger.info(f"Found percentage change: {text}")
                        break
            except:
                continue

        # Price change
        price_change_selectors = [
            'span.P2Luy.ZYVHBb',
            'span.P2Luy',
            '.P2Luy'
        ]
        
        for selector in price_change_selectors:
            try:
                element = await self.page.query_selector(selector)
                if element and await element.is_visible():
                    text = await element.inner_text()
                    if text and ('+' in text or '-' in text) and '%' not in text:
                        value_parts = text.split()
                        if value_parts:
                            price_change = value_parts[0].replace('$', '').replace('₹', '')
                            quote_data['price_change'] = price_change
                            logger.info(f"Found price change: {price_change}")
                            break
            except:
                continue

    async def _extract_financial_metrics(self, quote_data: Dict[str, Any]):
        """Extract comprehensive financial metrics"""
        # Scroll to load more content
        await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.6)")
        await asyncio.sleep(3)

        # Define metric mappings
        metric_mappings = {
            'previous_close': ['prev close', 'previous close', 'prev. close'],
            'day_range': ['day range', "day's range", 'range'],
            'year_range': ['52 week range', '52-week range', '52wk range', 'year range'],
            'market_cap': ['market cap', 'mkt cap', 'market capitalization'],
            'avg_volume': ['avg volume', 'average volume', 'vol avg'],
            'pe_ratio': ['p/e ratio', 'pe ratio', 'price/earnings'],
            'dividend_yield': ['dividend yield', 'div yield', 'yield']
        }

        # Method 1: Extract from statistics tables
        await self._extract_from_stats_tables(quote_data, metric_mappings)
        
        # Method 2: Extract from text patterns if not found in tables
        if any(quote_data[key] == 'N/A' for key in metric_mappings.keys()):
            await self._extract_from_text_patterns(quote_data, metric_mappings)

    async def _extract_from_stats_tables(self, quote_data: Dict[str, Any], metric_mappings: Dict[str, List[str]]):
        """Extract metrics from statistics tables"""
        try:
            # Look for statistics sections
            stats_sections = await self.page.query_selector_all('div.gyFHrc, table, .stats-table')
            
            for section in stats_sections:
                if not await section.is_visible():
                    continue
                
                # Get all text content from the section
                section_text = await section.inner_text()
                section_text_lower = section_text.lower()
                
                # Look for table rows
                rows = await section.query_selector_all('tr, .row, div[class*="row"]')
                
                for row in rows:
                    try:
                        row_text = await row.inner_text()
                        row_text_lower = row_text.lower()
                        
                        # Check each metric
                        for metric_key, search_terms in metric_mappings.items():
                            if quote_data[metric_key] != 'N/A':
                                continue
                                
                            for term in search_terms:
                                if term in row_text_lower:
                                    # Extract value from the same row
                                    cells = await row.query_selector_all('td, th, div')
                                    if len(cells) >= 2:
                                        # Try different cell combinations
                                        for i in range(len(cells)):
                                            cell_text = await cells[i].inner_text()
                                            if term in cell_text.lower():
                                                # Value should be in next cell or same cell after the term
                                                if i + 1 < len(cells):
                                                    value_cell = await cells[i + 1].inner_text()
                                                    if value_cell and value_cell.strip():
                                                        quote_data[metric_key] = self.clean_text(value_cell)
                                                        logger.info(f"Found {metric_key}: {value_cell}")
                                                        break
                                                else:
                                                    # Extract from same cell after the term
                                                    parts = cell_text.split(term, 1)
                                                    if len(parts) > 1:
                                                        value = parts[1].strip().strip(':').strip()
                                                        if value:
                                                            quote_data[metric_key] = self.clean_text(value)
                                                            logger.info(f"Found {metric_key}: {value}")
                                                            break
                                    break
                    except:
                        continue
        except Exception as e:
            logger.debug(f"Error extracting from stats tables: {e}")

    async def _extract_from_text_patterns(self, quote_data: Dict[str, Any], metric_mappings: Dict[str, List[str]]):
        """Extract metrics using text pattern matching"""
        try:
            # Get all page text
            page_text = await self.page.inner_text('body')
            lines = page_text.split('\n')
            
            for line in lines:
                line_lower = line.lower()
                
                for metric_key, search_terms in metric_mappings.items():
                    if quote_data[metric_key] != 'N/A':
                        continue
                        
                    for term in search_terms:
                        if term in line_lower:
                            # Extract value after the term
                            parts = line.split(term, 1)
                            if len(parts) > 1:
                                value_part = parts[1].strip().strip(':').strip()
                                # Extract first meaningful value
                                value_match = re.search(r'[\d,]+\.?\d*[KMBTkmbt%$₹\-\s]*', value_part)
                                if value_match:
                                    value = value_match.group().strip()
                                    if value:
                                        quote_data[metric_key] = self.clean_text(value)
                                        logger.info(f"Found {metric_key} from text: {value}")
                                        break
        except Exception as e:
            logger.debug(f"Error extracting from text patterns: {e}")

    async def _extract_company_information(self, company_info: Dict[str, Any]):
        """Extract comprehensive company information"""
        # Scroll to load company information section
        await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.8)")
        await asyncio.sleep(3)

        # Extract About section
        await self._extract_about_section(company_info)
        
        # Extract company details (CEO, employees, etc.)
        await self._extract_company_details(company_info)

    async def _extract_about_section(self, company_info: Dict[str, Any]):
        """Extract company about/description section"""
        description_selectors = [
            '.bLLb2d',
            'div.bLLb2d',
            '.Ov6jvd',
            '[data-attrid*="description"]',
            '.gyFHrc'
        ]
        
        for selector in description_selectors:
            try:
                elements = await self.page.query_selector_all(selector)
                for element in elements:
                    if await element.is_visible():
                        # Try to expand "Show more" if present
                        show_more_buttons = await element.query_selector_all('button, .show-more, [role="button"]')
                        for button in show_more_buttons:
                            try:
                                button_text = (await button.inner_text()).lower()
                                if 'more' in button_text or 'expand' in button_text:
                                    await button.click()
                                    await asyncio.sleep(2)
                                    break
                            except:
                                continue
                        
                        desc_text = await element.inner_text()
                        if desc_text and len(desc_text.strip()) > 50:
                            company_info['about'] = self.clean_text(desc_text)
                            logger.info(f"Found company description")
                            return
            except:
                continue

    async def _extract_company_details(self, company_info: Dict[str, Any]):
        """Extract detailed company information"""
        # Define detail mappings
        detail_mappings = {
            'ceo': ['ceo', 'chief executive officer', 'chief executive'],
            'employees': ['employees', 'employee count', 'headcount', 'staff'],
            'website': ['website', 'web site', 'site', 'www'],
            'headquarters': ['headquarters', 'hq', 'head office', 'location'],
            'founded': ['founded', 'established', 'inception', 'started'],
            'primary_exchange': ['exchange', 'listed on', 'trading on', 'stock exchange']
        }

        try:
            # Get page content for text extraction
            page_text = await self.page.inner_text('body')
            lines = page_text.split('\n')
            
            # Also look for structured data in lists or tables
            info_sections = await self.page.query_selector_all('div.gyFHrc, .company-info, .details-section, table')
            
            for section in info_sections:
                try:
                    if not await section.is_visible():
                        continue
                        
                    section_text = await section.inner_text()
                    section_lines = section_text.split('\n')
                    
                    # Process each line in the section
                    for line in section_lines:
                        line_lower = line.lower()
                        
                        for detail_key, search_terms in detail_mappings.items():
                            if company_info[detail_key] != 'N/A':
                                continue
                                
                            for term in search_terms:
                                if term in line_lower and ':' in line:
                                    # Extract value after colon
                                    parts = line.split(':', 1)
                                    if len(parts) > 1:
                                        value = parts[1].strip()
                                        if value and len(value) > 1:
                                            company_info[detail_key] = self.clean_text(value)
                                            logger.info(f"Found {detail_key}: {value}")
                                            break
                except:
                    continue
            
            # Fallback: search in general page text
            for line in lines:
                line_lower = line.lower()
                
                for detail_key, search_terms in detail_mappings.items():
                    if company_info[detail_key] != 'N/A':
                        continue
                        
                    for term in search_terms:
                        if term in line_lower:
                            # Try to extract value from context
                            if ':' in line:
                                parts = line.split(':', 1)
                                if len(parts) > 1:
                                    value = parts[1].strip()
                                    if value and len(value) > 1:
                                        company_info[detail_key] = self.clean_text(value)
                                        logger.info(f"Found {detail_key} from general text: {value}")
                                        break
                            
        except Exception as e:
            logger.debug(f"Error extracting company details: {e}")

    async def _extract_market_status(self, quote_data: Dict[str, Any]):
        """Extract market status information"""
        try:
            # Look for market status indicators
            status_elements = await self.page.query_selector_all('xpath=//div[contains(text(), "Closed:") or contains(text(), "Market") or contains(text(), "Open")]')
            
            for element in status_elements:
                try:
                    status_text = await element.inner_text()
                    status_lower = status_text.lower()
                    
                    if 'closed' in status_lower:
                        quote_data['market_status'] = 'Market closed'
                        logger.info(f"Found market status: Market closed")
                        return
                    elif 'open' in status_lower and 'market' in status_lower:
                        quote_data['market_status'] = 'Market open'
                        logger.info(f"Found market status: Market open")
                        return
                except:
                    continue
                    
        except Exception as e:
            logger.debug(f"Error extracting market status: {e}")

    def _is_numeric(self, text: str) -> bool:
        """Check if text is primarily numeric"""
        if not text:
            return False
        numeric_chars = sum(1 for c in text if c.isdigit() or c in '.,')
        return numeric_chars / len(text) > 0.5

    async def capture_chart_info(self, symbol: str, timeframes: List[str]) -> Dict[str, Any]:
        """Capture chart information metadata"""
        chart_data = {}
        
        try:
            await self.page.evaluate("window.scrollTo(0, 400)")
            await asyncio.sleep(2)
            
            for timeframe in timeframes:
                chart_info = {
                    'timeframe': timeframe,
                    'available': False,
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
                
                time_selectors = [
                    f'button:has-text("{timeframe}")',
                    f'[data-period="{timeframe}"]',
                    f'div[role="button"]:has-text("{timeframe}")',
                    f'span:has-text("{timeframe}")'
                ]
                
                for selector in time_selectors:
                    try:
                        await self.page.wait_for_selector(selector, timeout=3000)
                        element = await self.page.query_selector(selector)
                        if element and await element.is_visible():
                            chart_info['available'] = True
                            break
                    except:
                        continue
                
                chart_data[timeframe] = chart_info
            
            return chart_data
            
        except Exception as e:
            logger.error(f"Error capturing chart info: {str(e)}")
            return {}

    async def search_symbols(self, query: str) -> List[Dict[str, Any]]:
        """Search for symbols on Google Finance"""
        try:
            search_url = f'https://www.google.com/search?q=site:google.com/finance+{query}'
            await self.page.goto(search_url, wait_until='domcontentloaded', timeout=30000)
            await asyncio.sleep(3)
            
            results = []
            result_selectors = [
                'a[href*="/finance/quote/"]',
                '.g a[href*="finance"]'
            ]
            
            for selector in result_selectors:
                try:
                    elements = await self.page.query_selector_all(selector)
                    for element in elements[:10]:
                        if await element.is_visible():
                            try:
                                href = await element.get_attribute('href')
                                text = await element.inner_text()
                                
                                if '/finance/quote/' in href:
                                    symbol_match = re.search(r'/finance/quote/([^?]+)', href)
                                    if symbol_match:
                                        symbol = symbol_match.group(1)
                                        exchange = 'N/A'
                                        if ':' in symbol:
                                            parts = symbol.split(':')
                                            exchange = parts[1] if len(parts) > 1 else 'N/A'
                                        
                                        results.append({
                                            'symbol': symbol,
                                            'name': self.clean_text(text),
                                            'exchange': exchange,
                                            'url': href
                                        })
                            except:
                                continue
                    
                    if results:
                        break
                except:
                    continue
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching symbols: {str(e)}")
            return []

# API v1 Endpoints
@api_v1_router.post("/scrape")
async def scrape_symbols(request: ScrapeRequest):
    """Scrape comprehensive data for multiple symbols"""
    try:
        results = {}
        
        async with EnhancedGoogleFinanceScraper() as scraper:
            for symbol in request.symbols:
                try:
                    # Get comprehensive data
                    data = await scraper.scrape_comprehensive_data(symbol)
                    
                    # Add company info if requested
                    if request.include_company_info:
                        data['company_info'] = data.get('company_info', scraper._initialize_company_info(symbol))
                    
                    # Add charts if requested
                    charts = {}
                    if request.include_charts:
                        charts = await scraper.capture_chart_info(symbol, request.chart_timeframes)
                    
                    results[symbol] = {
                        **data,
                        'charts': charts
                    }
                    
                except Exception as e:
                    results[symbol] = {
                        'error': str(e),
                        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    }
        
        return JSONResponse(content={
            'status': 'completed',
            'results': results,
            'total_symbols': len(request.symbols),
            'successful': len([r for r in results.values() if 'error' not in r]),
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })
        
    except Exception as e:
        logger.error(f"Error in batch scrape: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_v1_router.get("/comprehensive/{symbol}")
async def get_comprehensive_data(symbol: str):
    """Get comprehensive data for a single symbol"""
    try:
        async with EnhancedGoogleFinanceScraper() as scraper:
            data = await scraper.scrape_comprehensive_data(symbol)
            charts = await scraper.capture_chart_info(symbol, ['1D', '1M', '6M', '1Y', '5Y'])
            
            return JSONResponse(content={
                'symbol': symbol,
                **data,
                'charts': charts
            })
            
    except Exception as e:
        logger.error(f"Error getting comprehensive data for {symbol}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_v1_router.get("/quote/{symbol}")
async def get_quote(symbol: str):
    """Get enhanced quote information for a symbol"""
    try:
        async with EnhancedGoogleFinanceScraper() as scraper:
            data = await scraper.scrape_comprehensive_data(symbol)
            return JSONResponse(content=data['quote'])
            
    except Exception as e:
        logger.error(f"Error getting quote for {symbol}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_v1_router.get("/company/{symbol}")
async def get_company_info(symbol: str):
    """Get company information for a symbol"""
    try:
        async with EnhancedGoogleFinanceScraper() as scraper:
            data = await scraper.scrape_comprehensive_data(symbol)
            return JSONResponse(content=data['company_info'])
            
    except Exception as e:
        logger.error(f"Error getting company info for {symbol}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_v1_router.get("/search")
async def search_symbols(q: str = Query(..., description="Search query for symbols")):
    """Search for symbols"""
    try:
        async with EnhancedGoogleFinanceScraper() as scraper:
            results = await scraper.search_symbols(q)
            
            return JSONResponse(content={
                'query': q,
                'results': results,
                'count': len(results),
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })
            
    except Exception as e:
        logger.error(f"Error searching for symbols: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_v1_router.get("/market-status")
async def get_market_status():
    """Get current market status"""
    try:
        current_time = datetime.now()
        
        # Enhanced market hours logic
        markets = {
            'US_NYSE': {
                'status': 'open' if 9 <= current_time.hour < 16 and current_time.weekday() < 5 else 'closed',
                'next_open': '9:30 AM ET',
                'next_close': '4:00 PM ET',
                'timezone': 'America/New_York'
            },
            'US_NASDAQ': {
                'status': 'open' if 9 <= current_time.hour < 16 and current_time.weekday() < 5 else 'closed',
                'next_open': '9:30 AM ET',
                'next_close': '4:00 PM ET',
                'timezone': 'America/New_York'
            },
            'India_NSE': {
                'status': 'open' if 9 <= current_time.hour < 15 and current_time.weekday() < 5 else 'closed',
                'next_open': '9:15 AM IST',
                'next_close': '3:30 PM IST',
                'timezone': 'Asia/Kolkata'
            },
            'India_BSE': {
                'status': 'open' if 9 <= current_time.hour < 15 and current_time.weekday() < 5 else 'closed',
                'next_open': '9:15 AM IST',
                'next_close': '3:30 PM IST',
                'timezone': 'Asia/Kolkata'
            }
        }
        
        return JSONResponse(content={
            'markets': markets,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'note': 'Market status is approximate and does not account for holidays'
        })
        
    except Exception as e:
        logger.error(f"Error getting market status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_v1_router.get("/metrics/{symbol}")
async def get_financial_metrics(symbol: str):
    """Get specific financial metrics for a symbol"""
    try:
        async with EnhancedGoogleFinanceScraper() as scraper:
            data = await scraper.scrape_comprehensive_data(symbol)
            quote = data['quote']
            
            metrics = {
                'symbol': symbol,
                'current_price': quote.get('current_price', 'N/A'),
                'previous_close': quote.get('previous_close', 'N/A'),
                'day_range': quote.get('day_range', 'N/A'),
                'year_range': quote.get('year_range', 'N/A'),
                'market_cap': quote.get('market_cap', 'N/A'),
                'avg_volume': quote.get('avg_volume', 'N/A'),
                'pe_ratio': quote.get('pe_ratio', 'N/A'),
                'dividend_yield': quote.get('dividend_yield', 'N/A'),
                'timestamp': quote.get('timestamp')
            }
            
            return JSONResponse(content=metrics)
            
    except Exception as e:
        logger.error(f"Error getting financial metrics for {symbol}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_v1_router.get("/analysis/{symbol}")
async def get_analysis(symbol: str):
    """Get comprehensive analysis for a symbol"""
    try:
        async with EnhancedGoogleFinanceScraper() as scraper:
            data = await scraper.scrape_comprehensive_data(symbol)
            
            quote = data['quote']
            company = data['company_info']
            
            # Basic analysis calculations
            analysis = {
                'symbol': symbol,
                'company_name': quote.get('company_name', 'N/A'),
                'current_metrics': {
                    'price': quote.get('current_price', 'N/A'),
                    'change': quote.get('price_change', 'N/A'),
                    'change_percent': quote.get('percentage_change', 'N/A'),
                    'market_status': quote.get('market_status', 'N/A')
                },
                'valuation_metrics': {
                    'market_cap': quote.get('market_cap', 'N/A'),
                    'pe_ratio': quote.get('pe_ratio', 'N/A'),
                    'dividend_yield': quote.get('dividend_yield', 'N/A')
                },
                'trading_metrics': {
                    'day_range': quote.get('day_range', 'N/A'),
                    'year_range': quote.get('year_range', 'N/A'),
                    'avg_volume': quote.get('avg_volume', 'N/A')
                },
                'company_info': {
                    'about': company.get('about', 'N/A'),
                    'ceo': company.get('ceo', 'N/A'),
                    'employees': company.get('employees', 'N/A'),
                    'headquarters': company.get('headquarters', 'N/A'),
                    'founded': company.get('founded', 'N/A'),
                    'website': company.get('website', 'N/A'),
                    'exchange': company.get('primary_exchange', 'N/A')
                },
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            return JSONResponse(content=analysis)
            
    except Exception as e:
        logger.error(f"Error getting analysis for {symbol}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_v1_router.get("/debug/{symbol}")
async def debug_scrape(symbol: str):
    """Debug endpoint to analyze page elements and extraction results"""
    try:
        async with EnhancedGoogleFinanceScraper() as scraper:
            formatted_symbol = scraper.format_ticker(symbol)
            url = f'https://www.google.com/finance/quote/{formatted_symbol}'
            
            await scraper.page.goto(url, wait_until='domcontentloaded', timeout=30000)
            await asyncio.sleep(5)
            
            debug_info = {
                'url': url,
                'page_title': await scraper.page.title(),
                'elements_found': {},
                'extraction_results': {}
            }
            
            # Test extraction
            data = await scraper.scrape_comprehensive_data(symbol)
            debug_info['extraction_results'] = data
            
            # Check specific selectors
            selectors_to_check = {
                'company_name': 'div.zzDege, h1.zzDege',
                'price_current': 'div.YMlKec.fxKbKc, div.YMlKec',
                'percentage_change': 'div.enJeMd div.JwB6zf, div.JwB6zf',
                'price_change': 'span.P2Luy.ZYVHBb, span.P2Luy',
                'stats_sections': 'div.gyFHrc',
                'tables': 'table, tbody',
                'market_status': 'xpath=//div[contains(text(), "Closed:") or contains(text(), "Market")]'
            }
            
            for key, selector in selectors_to_check.items():
                try:
                    if selector.startswith('xpath='):
                        xpath_query = selector.replace('xpath=', '')
                        elements = await scraper.page.query_selector_all(f'xpath={xpath_query}')
                    else:
                        elements = await scraper.page.query_selector_all(selector)
                    
                    element_texts = []
                    for elem in elements[:5]:
                        try:
                            if await elem.is_visible():
                                text = await elem.inner_text()
                                if text and text.strip():
                                    element_texts.append(text.strip()[:200])
                        except:
                            continue
                    
                    debug_info['elements_found'][key] = {
                        'count': len(elements),
                        'visible_count': len(element_texts),
                        'sample_texts': element_texts
                    }
                except Exception as e:
                    debug_info['elements_found'][key] = f"Error: {str(e)}"
            
            # Check for financial terms
            financial_terms = [
                'Market cap', 'P/E ratio', 'EPS', 'Dividend yield', 'Volume',
                '52-week', 'Previous close', 'Day range', 'CEO', 'Employees'
            ]
            
            page_content = await scraper.page.content()
            found_terms = []
            for term in financial_terms:
                if term.lower() in page_content.lower():
                    found_terms.append(term)
            
            debug_info['financial_terms_found'] = found_terms
            debug_info['page_size'] = len(page_content)
            
            return JSONResponse(content=debug_info)
            
    except Exception as e:
        logger.error(f"Debug error for {symbol}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_v1_router.get("/health")
async def health_check():
    """Health check endpoint"""
    return JSONResponse(content={
        "status": "healthy",
        "version": "2.0.0",
        "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "features": [
            "Enhanced financial metrics extraction",
            "Comprehensive company information",
            "Previous close, Day/Year range, Market cap",
            "P/E ratio, Dividend yield, Average volume", 
            "Company details: CEO, Employees, Website, HQ, Founded",
            "Primary exchange information",
            "About section extraction"
        ]
    })

# Include the v1 router in the main app
app.include_router(api_v1_router)

# Root endpoint
@app.get("/")
async def root():
    """API root endpoint"""
    return JSONResponse(content={
        "message": "Enhanced Google Finance Scraper API",
        "version": "2.0.0",
        "api_version": "v1",
        "documentation": "/docs",
        "redoc": "/redoc",
        "endpoints": {
            "v1": {
                "scrape_multiple": "POST /api/v1/scrape",
                "comprehensive_data": "GET /api/v1/comprehensive/{symbol}",
                "basic_quote": "GET /api/v1/quote/{symbol}",
                "company_info": "GET /api/v1/company/{symbol}",
                "financial_metrics": "GET /api/v1/metrics/{symbol}",
                "analysis": "GET /api/v1/analysis/{symbol}",
                "search": "GET /api/v1/search?q={query}",
                "market_status": "GET /api/v1/market-status",
                "debug": "GET /api/v1/debug/{symbol}",
                "health": "GET /api/v1/health"
            }
        },
        "new_features": [
            "Previous close price extraction",
            "Day and year range extraction", 
            "Market capitalization",
            "Average volume",
            "P/E ratio and dividend yield",
            "Primary exchange information",
            "Company CEO, employee count",
            "Website and headquarters",
            "Company founding year",
            "Enhanced about section"
        ]
    })

# # Error handlers
# @app.exception_handler(HTTPException)
# async def http_exception_handler(request, exc):
#     return JSONResponse(
#         status_code=exc.status_code,
#         content={
#             "error": exc.detail,
#             "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
#         }
#     )

# @app.exception_handler(Exception)
# async def general_exception_handler(request, exc):
#     logger.error(f"Unhandled exception: {str(exc)}")
#     return JSONResponse(
#         status_code=500,
#         content={
#             "error": "Internal server error",
#             "detail": str(exc),
#             "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
#         }
#     )

# if __name__ == "__main__":
#     uvicorn.run(
#         app,
#         host="0.0.0.0",
#         port=8000,
#         log_level="info"
#     )