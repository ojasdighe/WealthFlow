from fastapi import APIRouter, HTTPException, Query, BackgroundTasks
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError
from pydantic import BaseModel, HttpUrl
from typing import Optional, List, Dict, Any
import asyncio
import logging
import json
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/scraper", tags=["scraper"])

class ScrapeRequest(BaseModel):
    url: HttpUrl
    wait_for_selector: Optional[str] = None
    timeout: Optional[int] = 30000
    custom_selectors: Optional[Dict[str, str]] = None

class ScrapeResponse(BaseModel):
    success: bool
    data: Dict[str, Any]
    message: Optional[str] = None
    url: str
    timestamp: str

class ScrapedFinanceData(BaseModel):
    stock_price: Optional[str] = None
    stock_change: Optional[str] = None
    stock_symbol: Optional[str] = None
    company_name: Optional[str] = None
    market_cap: Optional[str] = None
    pe_ratio: Optional[str] = None
    additional_info: Optional[Dict[str, str]] = None
    page_title: Optional[str] = None
    timestamp: str
    selectors_found: Dict[str, bool] = {}

async def scrape_google_finance(url: str, timeout: int = 30000, wait_for_selector: Optional[str] = None, custom_selectors: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """
    Scrape Google Finance data using multiple selector strategies
    """
    
    # Updated selectors based on current Google Finance structure
    # These are more flexible patterns that adapt to Google's frequent changes
    DEFAULT_SELECTORS = {
        # Stock price selectors (multiple fallbacks)
        "stock_price": [
            "div[data-symbol] div[jsname] div:first-child",  # Current price container
            ".YMlKec",  # Price display class
            "[data-attrid='kc:/finance/stock quote/price'] .qn8eN",  # Alternative price selector
            ".fxKbKc",  # Another price class
        ],
        
        # Stock change selectors
        "stock_change": [
            ".SEGxAb .P2Luy",  # Change amount and percentage
            ".P6K39c",  # Alternative change selector
            "[data-attrid='kc:/finance/stock quote/price change']",
        ],
        
        # Company name selectors
        "company_name": [
            ".zzDege",  # Company name class
            "h1[data-attrid]",  # H1 with data attribute
            ".qn8eN .tNxQIb .rBt48e",  # Nested company name
        ],
        
        # Stock symbol selectors  
        "stock_symbol": [
            ".HfMUG",  # Symbol class
            "[data-symbol]",  # Element with data-symbol attribute
        ],
        
        # Market data selectors
        "market_cap": [
            "td:contains('Market cap') + td",
            ".gyFHrc:contains('Market cap') + .XQBYPb",
        ],
        
        "pe_ratio": [
            "td:contains('P/E ratio') + td", 
            ".gyFHrc:contains('P/E ratio') + .XQBYPb",
        ],
        
        # Main content containers (your original selectors with alternatives)
        "main_content_1": [
            "#yDmH0d > c-wiz.zQTmif.SSPGKf.u5wqUe > div > div.e1AOyf > div > main > div.Gfxi4 > div.yWOrNb > div.VfPpkd-WsjYwc.VfPpkd-WsjYwc-OWXEXe-INsAgc.KC1dQ.Usd1Ac.AaN0Dd.QZMA8b > c-wiz > div",
            "main .Gfxi4 .yWOrNb",  # Simplified version
            ".VfPpkd-WsjYwc c-wiz > div",  # Fallback
        ],
        
        "main_content_2": [
            "#yDmH0d > c-wiz.zQTmif.SSPGKf.u5wqUe > div > div.e1AOyf > div > main > div.Gfxi4 > div.HKO5Mb > div > div.eYanAe",
            "main .Gfxi4 .HKO5Mb .eYanAe",  # Simplified version
            ".HKO5Mb .eYanAe",  # Fallback
        ]
    }
    
    # Merge custom selectors if provided
    if custom_selectors:
        for key, value in custom_selectors.items():
            if isinstance(value, str):
                DEFAULT_SELECTORS[key] = [value]
            elif isinstance(value, list):
                DEFAULT_SELECTORS[key] = value

    async with async_playwright() as p:
        browser = None
        try:
            # Launch browser with stealth settings
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-accelerated-2d-canvas',
                    '--no-first-run',
                    '--no-zygote',
                    '--disable-gpu',
                    '--disable-web-security',
                    '--disable-features=VizDisplayCompositor',
                    '--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                ]
            )
            
            # Create new page with enhanced settings
            page = await browser.new_page()
            
            # Set additional headers
            await page.set_extra_http_headers({
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            })
            
            # Navigate with retry logic
            logger.info(f"Navigating to: {url}")
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    await page.goto(str(url), wait_until='networkidle', timeout=timeout)
                    break
                except PlaywrightTimeoutError:
                    if attempt == max_retries - 1:
                        raise
                    logger.warning(f"Navigation attempt {attempt + 1} failed, retrying...")
                    await asyncio.sleep(2)
            
            # Wait for dynamic content
            await asyncio.sleep(3)
            
            # Wait for specific selector if provided
            if wait_for_selector:
                try:
                    await page.wait_for_selector(wait_for_selector, timeout=10000)
                    logger.info(f"Successfully waited for selector: {wait_for_selector}")
                except Exception as e:
                    logger.warning(f"Failed to wait for selector {wait_for_selector}: {e}")
            
            # Get page title and URL
            page_title = await page.title()
            current_url = page.url
            logger.info(f"Page title: {page_title}")
            
            # Initialize result dictionary
            scraped_data = {
                "page_title": page_title,
                "url": current_url,
                "timestamp": datetime.now().isoformat(),
                "selectors_found": {},
                "extracted_data": {}
            }
            
            # Function to try multiple selectors
            async def try_selectors(selector_list: List[str], data_key: str) -> Optional[str]:
                for selector in selector_list:
                    try:
                        element = await page.query_selector(selector)
                        if element:
                            text_content = await element.text_content()
                            inner_html = await element.inner_html()
                            
                            scraped_data["selectors_found"][f"{data_key}_selector"] = selector
                            scraped_data["extracted_data"][f"{data_key}_text"] = text_content.strip() if text_content else ""
                            scraped_data["extracted_data"][f"{data_key}_html"] = inner_html
                            
                            logger.info(f"Found {data_key} using selector: {selector}")
                            return text_content.strip() if text_content else ""
                    except Exception as e:
                        logger.debug(f"Selector {selector} failed for {data_key}: {e}")
                        continue
                
                scraped_data["selectors_found"][f"{data_key}_selector"] = "not_found"
                logger.warning(f"No working selector found for {data_key}")
                return None
            
            # Extract data using multiple selector strategies
            for data_type, selectors in DEFAULT_SELECTORS.items():
                result = await try_selectors(selectors, data_type)
                scraped_data[data_type] = result
            
            # Get page screenshot for debugging (optional)
            try:
                screenshot_buffer = await page.screenshot(full_page=False)
                scraped_data["has_screenshot"] = True
                logger.info("Screenshot captured successfully")
            except Exception as e:
                scraped_data["has_screenshot"] = False
                logger.warning(f"Failed to capture screenshot: {e}")
            
            # Get all text content for fallback analysis
            try:
                body_text = await page.evaluate("() => document.body.innerText")
                scraped_data["page_text_length"] = len(body_text) if body_text else 0
                
                # Extract any numbers that might be stock prices (fallback)
                import re
                price_patterns = re.findall(r'\$?[\d,]+\.?\d*', body_text)
                scraped_data["potential_prices"] = price_patterns[:10]  # First 10 matches
                
            except Exception as e:
                logger.warning(f"Failed to get page text: {e}")
            
            # Print results to console
            print("\n" + "="*50)
            print("SCRAPED DATA RESULTS")
            print("="*50)
            print(f"URL: {current_url}")
            print(f"Title: {page_title}")
            print(f"Timestamp: {scraped_data['timestamp']}")
            print("\nExtracted Data:")
            for key, value in scraped_data["extracted_data"].items():
                if value:
                    print(f"  {key}: {value}")
            
            print("\nSelector Success Status:")
            for key, value in scraped_data["selectors_found"].items():
                print(f"  {key}: {value}")
            print("="*50)
            
            return scraped_data
            
        except Exception as e:
            logger.error(f"Scraping failed: {e}")
            return {
                "error": str(e),
                "url": str(url),
                "timestamp": datetime.now().isoformat(),
                "page_title": None,
                "success": False
            }
        finally:
            if browser:
                await browser.close()

@router.post("/scrape", response_model=ScrapeResponse)
async def scrape_page(request: ScrapeRequest, background_tasks: BackgroundTasks):
    """
    Scrape data from a webpage using the specified selectors
    """
    try:
        logger.info(f"Starting scrape request for URL: {request.url}")
        
        scraped_data = await scrape_google_finance(
            url=str(request.url),
            timeout=request.timeout,
            wait_for_selector=request.wait_for_selector,
            custom_selectors=request.custom_selectors
        )
        
        if "error" in scraped_data:
            return ScrapeResponse(
                success=False,
                data=scraped_data,
                message=f"Scraping failed: {scraped_data['error']}",
                url=str(request.url),
                timestamp=scraped_data["timestamp"]
            )
        
        return ScrapeResponse(
            success=True,
            data=scraped_data,
            message="Scraping completed successfully",
            url=scraped_data["url"],
            timestamp=scraped_data["timestamp"]
        )
        
    except Exception as e:
        logger.error(f"Scrape endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(e)}")

@router.get("/scrape/google-finance")
async def scrape_google_finance_endpoint(
    symbol: str = Query(..., description="Stock symbol (e.g., AAPL, GOOGL)"),
    timeout: int = Query(30000, description="Timeout in milliseconds"),
    wait_for_content: bool = Query(True, description="Wait for dynamic content to load")
):
    """
    Scrape Google Finance for a specific stock symbol
    """
    try:
        finance_url = f"https://www.google.com/finance/quote/{symbol}:NASDAQ"
        
        # Try different exchanges if NASDAQ doesn't work
        exchanges = ["NASDAQ", "NYSE", "TSE"]
        
        for exchange in exchanges:
            url = f"https://www.google.com/finance/quote/{symbol}:{exchange}"
            
            scraped_data = await scrape_google_finance(
                url=url,
                timeout=timeout,
                wait_for_selector=".YMlKec" if wait_for_content else None
            )
            
            if not scraped_data.get("error") and scraped_data.get("stock_price"):
                return ScrapeResponse(
                    success=True,
                    data=scraped_data,
                    message=f"Successfully scraped {symbol} from {exchange}",
                    url=url,
                    timestamp=scraped_data["timestamp"]
                )
        
        # If all exchanges fail, return the last attempt
        return ScrapeResponse(
            success=False,
            data=scraped_data,
            message=f"Could not find data for symbol {symbol} on any exchange",
            url=url,
            timestamp=scraped_data.get("timestamp", datetime.now().isoformat())
        )
        
    except Exception as e:
        logger.error(f"Google Finance scrape error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to scrape Google Finance: {str(e)}")

@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "playwright-scraper", "timestamp": datetime.now().isoformat()}