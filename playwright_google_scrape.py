from playwright.sync_api import sync_playwright
import json
import time
from datetime import datetime
import re
from pathlib import Path

class GoogleFinanceScraper:
    def __init__(self, headless=True):
        self.headless = headless
        self.playwright = None
        self.browser = None
        self.page = None
        self.context = None
    
    def __enter__(self):
        self.playwright = sync_playwright().start()
        # Launch browser with more realistic settings
        self.browser = self.playwright.chromium.launch(
            headless=self.headless,
            args=[
                '--no-sandbox',
                '--disable-blink-features=AutomationControlled',
                '--disable-web-security',
                '--allow-running-insecure-content',
                '--disable-dev-shm-usage'
            ]
        )
        
        # Create context with realistic user agent and settings
        self.context = self.browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080}
        )
        
        self.page = self.context.new_page()
        
        # Add stealth settings
        self.page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
        """)
        
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.context:
            self.context.close()
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
    
    def format_ticker(self, ticker):
        """Convert 'EXCHANGE: TICKER' to 'TICKER:EXCHANGE' format"""
        if ':' not in ticker:
            return ticker
        parts = ticker.split(':')
        if len(parts) >= 2:
            return f"{parts[1].strip()}:{parts[0].strip()}"
        return ticker
    
    def create_charts_directory(self):
        """Create directory for storing chart images"""
        charts_dir = Path('scraped_data/charts')
        charts_dir.mkdir(parents=True, exist_ok=True)
        return charts_dir
    
    def capture_time_series_chart(self, ticker, time_period='1Y'):
        """Capture time series chart for different time periods"""
        print(f"\n📈 Capturing time series chart for {ticker} ({time_period})...")
        
        chart_data = {
            'ticker': ticker,
            'time_period': time_period,
            'capture_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'chart_saved': False,
            'chart_path': None
        }
        
        try:
            # Create charts directory
            charts_dir = self.create_charts_directory()
            
            # Time period buttons mapping - improved selectors
            time_period_selectors = {
                '1D': [
                    'button:has-text("1D")', 
                    '[data-period="1D"]', 
                    'button[aria-label*="1 day"]',
                    'div[role="button"]:has-text("1D")',
                    '.time-period-1D'
                ],
                '5D': [
                    'button:has-text("5D")', 
                    '[data-period="5D"]', 
                    'button[aria-label*="5 day"]',
                    'div[role="button"]:has-text("5D")',
                    '.time-period-5D'
                ],
                '1M': [
                    'button:has-text("1M")', 
                    '[data-period="1M"]', 
                    'button[aria-label*="1 month"]',
                    'div[role="button"]:has-text("1M")',
                    '.time-period-1M'
                ],
                '6M': [
                    'button:has-text("6M")', 
                    '[data-period="6M"]', 
                    'button[aria-label*="6 month"]',
                    'div[role="button"]:has-text("6M")',
                    '.time-period-6M'
                ],
                '1Y': [
                    'button:has-text("1Y")', 
                    '[data-period="1Y"]', 
                    'button[aria-label*="1 year"]',
                    'div[role="button"]:has-text("1Y")',
                    '.time-period-1Y'
                ],
                '5Y': [
                    'button:has-text("5Y")', 
                    '[data-period="5Y"]', 
                    'button[aria-label*="5 year"]',
                    'div[role="button"]:has-text("5Y")',
                    '.time-period-5Y'
                ],
                'MAX': [
                    'button:has-text("Max")', 
                    '[data-period="MAX"]', 
                    'button[aria-label*="maximum"]',
                    'div[role="button"]:has-text("Max")',
                    '.time-period-MAX'
                ]
            }
            
            # Click on the desired time period
            period_clicked = False
            if time_period in time_period_selectors:
                for selector in time_period_selectors[time_period]:
                    try:
                        # Wait for element to be available
                        self.page.wait_for_selector(selector, timeout=5000)
                        element = self.page.query_selector(selector)
                        if element and element.is_visible() and element.is_enabled():
                            element.click()
                            time.sleep(3)  # Wait for chart to update
                            period_clicked = True
                            print(f"Selected {time_period} time period")
                            break
                    except Exception:
                        continue
            
            if not period_clicked:
                print(f"Could not select {time_period} period, using default")
            
            # Wait for chart to load/update
            time.sleep(5)
            
            # Improved chart selectors
            chart_selectors = [
                'svg[width][height]',  # SVG charts
                'canvas[width][height]',  # Canvas charts
                'div[data-ved] svg',  # Google's chart SVGs
                '.chart-container svg',
                '.chart-container canvas',
                'div[style*="position: relative"] svg',
                'div[style*="position: relative"] canvas',
                '.price-chart',
                '#chart-container',
                'div[class*="chart"] svg',
                'div[class*="chart"] canvas'
            ]
            
            chart_element = None
            
            # Find the chart element with better validation
            for selector in chart_selectors:
                try:
                    elements = self.page.query_selector_all(selector)
                    for element in elements:
                        if element.is_visible():
                            # Check if this looks like a chart
                            bounding_box = element.bounding_box()
                            if bounding_box and bounding_box['width'] > 200 and bounding_box['height'] > 100:
                                chart_element = element
                                print(f"Found chart element: {selector}")
                                break
                    if chart_element:
                        break
                except Exception as e:
                    print(f"Error with selector {selector}: {str(e)}")
                    continue
            
            # If no specific chart element found, try to capture chart area by locating chart container
            if not chart_element:
                try:
                    # Look for chart container by common patterns
                    container_selectors = [
                        'div[data-ved]',
                        'div[class*="chart"]',
                        'div[id*="chart"]',
                        'div[style*="position: relative"]'
                    ]
                    
                    for selector in container_selectors:
                        containers = self.page.query_selector_all(selector)
                        for container in containers:
                            if container.is_visible():
                                box = container.bounding_box()
                                if box and box['width'] > 400 and box['height'] > 250:
                                    # Check if it contains SVG or Canvas
                                    has_chart = (
                                        container.query_selector('svg') or 
                                        container.query_selector('canvas')
                                    )
                                    if has_chart:
                                        chart_element = container
                                        print(f"Found chart container: {selector}")
                                        break
                        if chart_element:
                            break
                            
                except Exception as e:
                    print(f"Error finding chart container: {str(e)}")
            
            # Capture the chart
            if chart_element:
                try:
                    # Generate filename
                    safe_ticker = re.sub(r'[^\w\-_.]', '_', ticker)
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    chart_filename = f'chart_{safe_ticker}_{time_period}_{timestamp}.png'
                    chart_path = charts_dir / chart_filename
                    
                    # Capture screenshot of chart element
                    chart_element.screenshot(path=str(chart_path))
                    
                    chart_data['chart_saved'] = True
                    chart_data['chart_path'] = str(chart_path)
                    chart_data['chart_filename'] = chart_filename
                    
                    print(f"Chart saved: {chart_path}")
                    
                    # Also capture full page screenshot for reference
                    full_page_filename = f'fullpage_{safe_ticker}_{time_period}_{timestamp}.png'
                    full_page_path = charts_dir / full_page_filename
                    self.page.screenshot(path=str(full_page_path), full_page=True)
                    
                    chart_data['full_page_path'] = str(full_page_path)
                    print(f"Full page saved: {full_page_path}")
                    
                except Exception as e:
                    print(f"Failed to save chart: {str(e)}")
                    chart_data['error'] = str(e)
            else:
                print("Could not locate chart element")
                chart_data['error'] = "Chart element not found"
            
            return chart_data
            
        except Exception as e:
            print(f"Error capturing chart for {ticker}: {str(e)}")
            chart_data['error'] = str(e)
            return chart_data
    
    def capture_multiple_timeframe_charts(self, ticker, timeframes=['1D', '1M', '6M', '1Y', '5Y']):
        """Capture charts for multiple timeframes"""
        print(f"\n📊 Capturing multiple timeframe charts for {ticker}...")
        
        all_charts = {}
        
        try:
            formatted_ticker = self.format_ticker(ticker)
            url = f'https://www.google.com/finance/quote/{formatted_ticker}'
            
            print(f"Navigating to chart page: {url}")
            self.page.goto(url, wait_until='domcontentloaded', timeout=30000)
            time.sleep(5)
            
            # Scroll to chart area
            self.page.evaluate("window.scrollTo(0, 400)")
            time.sleep(2)
            
            for timeframe in timeframes:
                print(f"\nCapturing {timeframe} chart...")
                chart_data = self.capture_time_series_chart(ticker, timeframe)
                all_charts[timeframe] = chart_data
                
                # Brief pause between captures
                time.sleep(3)
            
            print(f"\nCompleted capturing {len(timeframes)} charts for {ticker}")
            return all_charts
            
        except Exception as e:
            print(f"Error capturing multiple charts: {str(e)}")
            return {'error': str(e)}
    
    def extract_chart_data_points(self, ticker):
        """Attempt to extract actual data points from the chart (if available in DOM)"""
        print(f"\n📉 Extracting chart data points for {ticker}...")
        
        try:
            data_points = []
            
            # Strategy 1: Look for data attributes or JSON in the page
            try:
                scripts = self.page.query_selector_all('script')
                for script in scripts:
                    try:
                        script_content = script.inner_html()
                        # Look for JSON data that might contain chart points
                        if ('data' in script_content and 
                            ('price' in script_content.lower() or 'chart' in script_content.lower())):
                            # Extract JSON-like patterns
                            json_patterns = re.findall(r'\{[^{}]*"[^"]*":[^{}]*\}', script_content)
                            for pattern in json_patterns[:5]:  # Check first 5 matches
                                try:
                                    data = json.loads(pattern)
                                    if isinstance(data, dict) and any('price' in str(k).lower() for k in data.keys()):
                                        data_points.append(data)
                                except json.JSONDecodeError:
                                    continue
                    except Exception:
                        continue
            except Exception:
                pass
            
            # Strategy 2: Look for data-* attributes on chart elements
            try:
                chart_elements = self.page.query_selector_all('[data-*]')
                for elem in chart_elements:
                    if elem.is_visible():
                        # Get all data attributes
                        element_data = self.page.evaluate('''(element) => {
                            const data = {};
                            for (let attr of element.attributes) {
                                if (attr.name.startsWith('data-')) {
                                    data[attr.name] = attr.value;
                                }
                            }
                            return data;
                        }''', elem)
                        
                        if element_data and any('price' in k.lower() or 'value' in k.lower() for k in element_data.keys()):
                            data_points.append(element_data)
            except Exception:
                pass
            
            # Strategy 3: Try to access chart libraries' data (if exposed)
            try:
                chart_data = self.page.evaluate('''() => {
                    const data = {};
                    
                    # Check for Google Charts
                    if (window.google && window.google.visualization) {
                        data.hasGoogleCharts = true;
                    }
                    
                    # Check for D3/Chart.js data
                    if (window.d3) {
                        data.hasD3 = true;
                    }
                    
                    # Look for chart containers with data
                    const chartContainers = document.querySelectorAll('[class*="chart"], canvas, svg');
                    data.chartElementsFound = chartContainers.length;
                    
                    return data;
                }''')
                
                if chart_data:
                    data_points.append(chart_data)
            except Exception:
                pass
            
            print(f"Extracted {len(data_points)} potential data points")
            return data_points if data_points else []
            
        except Exception as e:
            print(f"Error extracting chart data points: {str(e)}")
            return []
    
    def display_data(self, data, title):
        """Display data in console with formatted output"""
        print(f"\n{'-' * 80}")
        print(f"{title}")
        print(f"{'-' * 80}")
        
        if isinstance(data, dict):
            for key, value in data.items():
                if key not in ['scrape_timestamp', 'error']:
                    display_key = key.replace('_', ' ').title()
                    # Handle different value types
                    if isinstance(value, str) and len(value) > 150:
                        display_value = value[:150] + "... [Content continues]"
                    else:
                        display_value = str(value)
                    print(f"{display_key:.<35} {display_value}")
        elif isinstance(data, list):
            for i, item in enumerate(data[:10], 1):  # Show first 10 items
                if isinstance(item, dict):
                    print(f"\nRecord {i}:")
                    for k, v in item.items():
                        if k not in ['scrape_timestamp', 'error']:
                            print(f"  {k}: {v}")
                else:
                    print(f"Record {i}: {item}")
            if len(data) > 10:
                print(f"\n... and {len(data) - 10} more items")
        
        print(f"{'-' * 80}")

    def display_complete_results(self, ticker, results):
        """Display comprehensive results for a ticker"""
        print(f"\n{'=' * 100}")
        print(f"COMPLETE RESULTS FOR: {ticker}")
        print(f"{'=' * 100}")
        
        # 1. Stock Details
        stock_details = results.get('stock_details', {})
        if stock_details:
            print(f"\n--- STOCK DETAILS ---")
            for key, value in stock_details.items():
                if key not in ['ticker', 'scrape_timestamp', 'error'] and value != 'N/A':
                    display_key = key.replace('_', ' ').title()
                    print(f"{display_key}: {value}")
        
        # 2. Chart Information
        charts_data = results.get('charts', {})
        if charts_data:
            print(f"\n--- CHARTS CAPTURED ---")
            total_charts = 0
            successful_charts = 0
            for timeframe, chart_info in charts_data.items():
                if timeframe != 'error':  # Skip error key
                    total_charts += 1
                    if chart_info.get('chart_saved'):
                        successful_charts += 1
                        print(f"{timeframe}: ✓ {chart_info.get('chart_filename', 'N/A')}")
                    else:
                        print(f"{timeframe}: ✗ Failed - {chart_info.get('error', 'Unknown error')}")
            
            print(f"Successfully captured: {successful_charts}/{total_charts} charts")
        
        # 3. Company Description
        description = results.get('company_description', 'N/A')
        if description != 'N/A':
            print(f"\n--- COMPANY DESCRIPTION ---")
            print(f"Description Length: {len(description)} characters")
            print(f"Description: {description}")
        
        # 4. Company Statistics
        company_stats = results.get('company_stats', {})
        if company_stats:
            print(f"\n--- COMPANY STATISTICS ---")
            for key, value in company_stats.items():
                if key not in ['ticker', 'scrape_timestamp', 'error']:
                    display_key = key.replace('_', ' ').title()
                    print(f"{display_key}: {value}")
        
        # 5. Income Statement
        income_statement = results.get('income_statement', {})
        if income_statement and 'financial_items' in income_statement:
            items = income_statement['financial_items']
            print(f"\n--- INCOME STATEMENT ({len(items)} items) ---")
            for i, item in enumerate(items[:15], 1):  # Show first 15 items
                metric = item.get('metric', 'Unknown')
                print(f"{i:2}. {metric}")
                for key, value in item.items():
                    if key != 'metric':
                        print(f"    {key}: {value}")
            if len(items) > 15:
                print(f"    ... and {len(items) - 15} more income statement items")
        
        # 6. Balance Sheet
        balance_sheet = results.get('balance_sheet', {})
        if balance_sheet and 'financial_items' in balance_sheet:
            items = balance_sheet['financial_items']
            print(f"\n--- BALANCE SHEET ({len(items)} items) ---")
            for i, item in enumerate(items[:15], 1):  # Show first 15 items
                metric = item.get('metric', 'Unknown')
                print(f"{i:2}. {metric}")
                for key, value in item.items():
                    if key != 'metric':
                        print(f"    {key}: {value}")
            if len(items) > 15:
                print(f"    ... and {len(items) - 15} more balance sheet items")
        
        # 7. Cash Flow
        cash_flow = results.get('cash_flow', {})
        if cash_flow and 'financial_items' in cash_flow:
            items = cash_flow['financial_items']
            print(f"\n--- CASH FLOW STATEMENT ({len(items)} items) ---")
            for i, item in enumerate(items[:15], 1):  # Show first 15 items
                metric = item.get('metric', 'Unknown')
                print(f"{i:2}. {metric}")
                for key, value in item.items():
                    if key != 'metric':
                        print(f"    {key}: {v}")
            if len(items) > 15:
                print(f"    ... and {len(items) - 15} more cash flow items")
        
        # Summary
        total_financial_items = (
            len(income_statement.get('financial_items', [])) +
            len(balance_sheet.get('financial_items', [])) +
            len(cash_flow.get('financial_items', []))
        )
        
        total_charts_captured = 0
        if charts_data:
            total_charts_captured = len([c for c in charts_data.values() if isinstance(c, dict) and c.get('chart_saved')])
        
        print(f"\n--- SUMMARY ---")
        print(f"Company Name: {stock_details.get('company_name', 'N/A')}")
        print(f"Current Price: {stock_details.get('current_price', 'N/A')}")
        print(f"Price Change: {stock_details.get('price_change', 'N/A')} ({stock_details.get('percentage_change', 'N/A')})")
        print(f"Description Length: {len(description) if description != 'N/A' else 0} characters")
        print(f"Company Stats: {len(company_stats)} fields")
        print(f"Total Financial Items: {total_financial_items}")
        print(f"Charts Captured: {total_charts_captured}")
        print(f"Scrape Time: {results.get('scrape_timestamp', 'Unknown')}")
        
        print(f"\n{'=' * 100}")
        
    def display_financial_summary(self, financial_data, statement_type):
        """Display summary of financial statement data"""
        if not financial_data or 'financial_items' not in financial_data:
            print(f"No {statement_type} data available")
            return
        
        items = financial_data['financial_items']
        if not items:
            print(f"No {statement_type} items found")
            return
        
        print(f"\n{statement_type.upper()} SUMMARY ({len(items)} items):")
        print("-" * 60)
        
        # Display first few items with their values
        for i, item in enumerate(items[:10], 1):
            metric = item.get('metric', 'Unknown')
            print(f"{i:2}. {metric}")
            
            # Show the values (excluding metric key)
            values = {k: v for k, v in item.items() if k != 'metric'}
            if values:
                # Display up to 3 most recent periods
                value_items = list(values.items())[:3]
                value_str = " | ".join([f"{k}: {v}" for k, v in value_items])
                print(f"    {value_str}")
        
        if len(items) > 10:
            print(f"    ... and {len(items) - 10} more items")
        print("-" * 60)
    
    def clean_text(self, text):
        """Clean and normalize text data"""
        if not text:
            return 'N/A'
        # Remove extra whitespace and normalize
        cleaned = re.sub(r'\s+', ' ', text.strip())
        # Remove special characters that might cause issues
        cleaned = re.sub(r'[\u200b\u200c\u200d\ufeff]', '', cleaned)
        return cleaned if cleaned else 'N/A'
    
    def extract_price_components(self, price_text):
        """Extract current price and change information separately"""
        if not price_text:
            return 'N/A', 'N/A', 'N/A'
        
        # Clean the text
        text = self.clean_text(price_text)
        
        # Try to extract price (usually the first number with currency symbol or decimal)
        price_pattern = r'([₹$£€¥₩]+[\d,]+\.?\d*|[\d,]+\.?\d*\s*[₹$£€¥₩]+|[\d,]+\.?\d+)'
        price_match = re.search(price_pattern, text)
        current_price = price_match.group(1) if price_match else 'N/A'
        
        # Extract change amount (usually with + or - sign)
        change_pattern = r'([+\-][\d,]+\.?\d*)'
        change_match = re.search(change_pattern, text)
        price_change = change_match.group(1) if change_match else 'N/A'
        
        # Extract percentage change (usually with % sign)
        percent_pattern = r'([+\-][\d,]+\.?\d*%)'
        percent_match = re.search(percent_pattern, text)
        percentage_change = percent_match.group(1) if percent_match else 'N/A'
        
        return current_price, price_change, percentage_change
    
    def safe_wait_and_scroll(self, delay=2):
        """Safely wait and perform natural scrolling"""
        try:
            time.sleep(delay)
            # Smooth scroll to trigger dynamic content loading
            self.page.evaluate("""
                window.scrollBy({
                    top: window.innerHeight * 0.3,
                    behavior: 'smooth'
                });
            """)
            time.sleep(1)
        except Exception as e:
            print(f"Scroll error: {str(e)}")
    
    def wait_for_element(self, selector, timeout=10000):
        """Wait for element with error handling"""
        try:
            self.page.wait_for_selector(selector, timeout=timeout)
            return True
        except Exception:
            return False
    
    def scrape_stock_details(self, ticker):
        """Scrape basic stock details from the header with improved price extraction"""
        print(f"\n🔍 Scraping stock details for {ticker}...")
        stock_details = {
            'ticker': ticker,
            'scrape_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        try:
            # Wait for page to load completely
            selectors_to_wait = ['[data-last-price]', '.YMlKec', 'h1', '.zzDege']
            page_loaded = False
            for selector in selectors_to_wait:
                if self.wait_for_element(selector, 15000):
                    page_loaded = True
                    break
            
            if not page_loaded:
                print("Page may not have loaded completely, continuing...")
            
            # Company name - improved selectors
            name_selectors = [
                'h1.zzDege',
                'h1[class*="zzDege"]',
                '.zzDege h1',
                'h1[data-attrid]',
                'h1',
                'div.zzDege',
                'span.zzDege'
            ]
            
            for selector in name_selectors:
                try:
                    element = self.page.query_selector(selector)
                    if element and element.is_visible():
                        text = element.inner_text().strip()
                        if text and len(text) > 1:
                            stock_details['company_name'] = self.clean_text(text)
                            print(f"Found company name: {text}")
                            break
                except Exception:
                    continue
            
            # Current price - improved selectors
            price_selectors = [
                '[data-last-price]',
                '.YMlKec',
                'div.YMlKec',
                'span.YMlKec',
                '[data-price]',
                '.price-value'
            ]
            
            for selector in price_selectors:
                try:
                    element = self.page.query_selector(selector)
                    if element and element.is_visible():
                        text = element.inner_text().strip()
                        if text and any(char.isdigit() for char in text):
                            current_price, _, _ = self.extract_price_components(text)
                            stock_details['current_price'] = current_price
                            print(f"Found price: {current_price}")
                            break
                except Exception:
                    continue
            
            # Price change and percentage
            change_selectors = [
                '.NydbP',
                'span.NydbP',
                'div.NydbP',
                '[data-change]',
                '.price-change'
            ]
            
            change_elements = []
            for selector in change_selectors:
                try:
                    elements = self.page.query_selector_all(selector)
                    visible_elements = [e for e in elements if e.is_visible()]
                    if visible_elements:
                        change_elements = visible_elements
                        break
                except Exception:
                    continue
            
            if change_elements:
                try:
                    if len(change_elements) >= 1:
                        text = change_elements[0].inner_text().strip()
                        if text:
                            stock_details['price_change'] = self.clean_text(text)
                            print(f"Found price change: {text}")
                    
                    if len(change_elements) >= 2:
                        text = change_elements[1].inner_text().strip()
                        if text:
                            stock_details['percentage_change'] = self.clean_text(text)
                            print(f"Found percentage change: {text}")
                except Exception:
                    pass
            
            # Market status
            status_selectors = ['.P2Luy', 'div.P2Luy', 'span.P2Luy', '[data-status]', '.market-status']
            
            for selector in status_selectors:
                try:
                    element = self.page.query_selector(selector)
                    if element and element.is_visible():
                        text = element.inner_text().strip()
                        if text:
                            stock_details['market_status'] = self.clean_text(text)
                            print(f"Found market status: {text}")
                            break
                except Exception:
                    continue
            
            fields_found = len([v for k, v in stock_details.items() if k not in ['ticker', 'scrape_timestamp', 'error'] and v != 'N/A'])
            print(f"Stock details scraped: {fields_found} fields found")
            
            return stock_details
            
        except Exception as e:
            print(f"Error scraping stock details for {ticker}: {str(e)}")
            stock_details['error'] = str(e)
            return stock_details
    
    def scrape_complete_company_description(self, ticker):
        """Enhanced company description scraping with better strategies"""
        print(f"\n🔍 Scraping complete company description for {ticker}...")
        
        try:
            # Scroll down to load more content
            self.page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.4)")
            time.sleep(3)
            
            # Multiple strategies for finding company description
            description = None
            
            # Strategy 1: Look for expandable description sections
            expandable_selectors = [
                'div[data-expandable="true"]',
                '.bLLb2d',
                'div.bLLb2d',
                '.Ov6jvd',
                'div[class*="expandable"]',
                'div[class*="description"]'
            ]
            
            for selector in expandable_selectors:
                try:
                    elements = self.page.query_selector_all(selector)
                    for element in elements:
                        if element.is_visible():
                            # Check if there's a "Show more" or expandable button
                            show_more_buttons = element.query_selector_all('button, .show-more, [role="button"]')
                            for button in show_more_buttons:
                                try:
                                    button_text = button.inner_text().lower()
                                    if 'more' in button_text or 'expand' in button_text:
                                        print("Found expandable description, clicking to expand...")
                                        button.click()
                                        time.sleep(2)
                                        break
                                except Exception:
                                    continue
                            
                            # Now get the full text
                            desc_text = element.inner_text().strip()
                            if desc_text and len(desc_text) > 100:
                                description = self.clean_text(desc_text)
                                print(f"Found company description via expandable: {len(desc_text)} characters")
                                break
                    
                    if description:
                        break
                except Exception:
                    continue
            
            # Strategy 2: Look for description in about section
            if not description:
                about_selectors = [
                    'div[data-about]',
                    '.about-section',
                    'div[class*="about"]',
                    'section[class*="about"]'
                ]
                
                for selector in about_selectors:
                    try:
                        element = self.page.query_selector(selector)
                        if element and element.is_visible():
                            desc_text = element.inner_text().strip()
                            if desc_text and len(desc_text) > 50:
                                description = self.clean_text(desc_text)
                                print(f"Found company description in about section: {len(desc_text)} characters")
                                break
                    except Exception:
                        continue
            
            # Strategy 3: Look for any substantial text content
            if not description:
                text_selectors = [
                    'div p',
                    'div span',
                    '.text-content',
                    'div[class*="description"]',
                    'div[class*="summary"]'
                ]
                
                for selector in text_selectors:
                    try:
                        elements = self.page.query_selector_all(selector)
                        for element in elements:
                            if element.is_visible():
                                desc_text = element.inner_text().strip()
                                # Look for substantial descriptions (business description usually > 200 chars)
                                if (desc_text and len(desc_text) > 200 and 
                                    '.' in desc_text and not desc_text.isdigit() and
                                    not desc_text.startswith('₹') and not desc_text.startswith('(')):
                                    description = self.clean_text(desc_text)
                                    print(f"Found company description via text search: {len(desc_text)} characters")
                                    break
                        if description:
                            break
                    except Exception:
                        continue
            
            return description if description else 'N/A'
            
        except Exception as e:
            print(f"Error scraping company description: {str(e)}")
            return 'N/A'
    
    def scrape_company_stats(self, ticker):
        """Enhanced statistics scraping"""
        print(f"\n📊 Scraping company statistics for {ticker}...")
        stats = {}
        
        try:
            # Scroll to load stats section
            self.page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.6)")
            time.sleep(3)
            
            # Look for statistics tables/sections
            stats_selectors = [
                'table[class*="W3Tgbb"]',
                '.gyFHrc',
                'div.gyFHrc',
                '[data-ved] table',
                'div[data-attrid*="stats"]',
                'table',
                'div[role="table"]'
            ]
            
            for selector in stats_selectors:
                try:
                    containers = self.page.query_selector_all(selector)
                    for container in containers:
                        if not container.is_visible():
                            continue
                        
                        # Extract key-value pairs from tables
                        rows = container.query_selector_all('tr, div[class*="row"]')
                        for row in rows:
                            try:
                                cells = row.query_selector_all('td, th, .mfs7Fc, .P6K39c, div[role="cell"]')
                                if len(cells) >= 2:
                                    label = self.clean_text(cells[0].inner_text())
                                    value = self.clean_text(cells[1].inner_text())
                                    
                                    if (label and value and value != 'N/A' and 
                                        label != value and len(label) > 2):
                                        clean_label = re.sub(r'[^\w\s]', '', label).replace(' ', '_').lower()
                                        clean_label = re.sub(r'_+', '_', clean_label).strip('_')
                                        if clean_label:
                                            stats[clean_label] = value
                            except Exception:
                                continue
                except Exception:
                    continue
            
            print(f"Company stats scraped: {len(stats)} fields found")
            return stats
            
        except Exception as e:
            print(f"Error scraping company statistics: {str(e)}")
            return {}
    
    def click_financial_tab(self, tab_name):
        """Click on financial tabs (Income Statement, Balance Sheet, Cash Flow)"""
        print(f"🔄 Switching to {tab_name} tab...")
        
        try:
            # Improved tab selectors with more generic patterns
            tab_selectors = {
                'income_statement': [
                    'div[role="tab"]:has-text("Income")',
                    'button:has-text("Income")',
                    'div:has-text("Income statement")',
                    'a:has-text("Income")',
                    '.tab-income',
                    '[data-tab="income"]'
                ],
                'balance_sheet': [
                    'div[role="tab"]:has-text("Balance")',
                    'button:has-text("Balance")',
                    'div:has-text("Balance sheet")',
                    'a:has-text("Balance")',
                    '.tab-balance',
                    '[data-tab="balance"]'
                ],
                'cash_flow': [
                    'div[role="tab"]:has-text("Cash")',
                    'button:has-text("Cash")',
                    'div:has-text("Cash flow")',
                    'a:has-text("Cash")',
                    '.tab-cashflow',
                    '[data-tab="cashflow"]'
                ]
            }
            
            selectors = tab_selectors.get(tab_name, [])
            
            # Try each selector until one works
            for selector in selectors:
                try:
                    self.page.wait_for_selector(selector, timeout=5000)
                    element = self.page.query_selector(selector)
                    if element and element.is_visible():
                        # Check if it's clickable
                        if element.is_enabled():
                            element.click()
                            time.sleep(3)  # Wait for tab to load
                            print(f"Successfully clicked {tab_name} tab")
                            return True
                        else:
                            # Try JavaScript click if regular click doesn't work
                            self.page.evaluate(f"document.querySelector('{selector}').click()")
                            time.sleep(3)
                            print(f"Successfully clicked {tab_name} tab (via JavaScript)")
                            return True
                except Exception:
                    continue
            
            # Fallback: look for text-based tab selection using Playwright's text locators
            try:
                tab_texts = {
                    'income_statement': ['Income statement', 'Income', 'P&L'],
                    'balance_sheet': ['Balance sheet', 'Balance'],
                    'cash_flow': ['Cash flow', 'Cash']
                }
                texts_to_try = tab_texts.get(tab_name, [])
                for text in texts_to_try:
                    try:
                        # Use Playwright's get_by_text method
                        elements = self.page.get_by_text(text, exact=False).all()
                        for element in elements:
                            if element.is_visible() and element.is_enabled():
                                element.click()
                                time.sleep(3)
                                print(f"Successfully clicked {tab_name} tab (via text: {text})")
                                return True
                    except Exception:
                        continue
            except Exception:
                pass
            
            print(f"Could not find or click {tab_name} tab")
            return False
            
        except Exception as e:
            print(f"Error clicking {tab_name} tab: {str(e)}")
            return False

    def scrape_financial_data_from_active_tab(self, tab_type):
        """Scrape financial data from the currently active tab"""
        print(f"📊 Extracting {tab_type} data from active tab...")
        financial_items = []
        try:
            # Wait for financial data to load
            time.sleep(3)
            
            # Multiple strategies to find financial tables
            table_selectors = [
                'table',
                'div[role="table"]',
                '.financial-table',
                'div[class*="table"]',
                '.data-table',
                'div[data-table]',
                'div[class*="financial"]'
            ]
            
            financial_tables = []
            for selector in table_selectors:
                try:
                    tables = self.page.query_selector_all(selector)
                    visible_tables = [t for t in tables if t.is_visible()]
                    financial_tables.extend(visible_tables)
                except Exception:
                    continue
            
            if not financial_tables:
                print(f"No financial tables found for {tab_type}")
                return financial_items
            
            for table in financial_tables:
                try:
                    # Extract headers (time periods)
                    headers = []
                    header_selectors = ['th', 'td[role="columnheader"]', '.header-cell', 'div[role="columnheader"]']
                    for header_sel in header_selectors:
                        try:
                            header_elements = table.query_selector_all(header_sel)
                            for elem in header_elements:
                                if elem.is_visible():
                                    header_text = self.clean_text(elem.inner_text())
                                    if header_text and len(header_text) > 0 and header_text not in headers:
                                        headers.append(header_text)
                        except Exception:
                            continue
                    
                    # Extract rows
                    rows = table.query_selector_all('tr, div[role="row"]')
                    for row in rows:
                        try:
                            cells = row.query_selector_all('td, th, div[role="cell"], div[role="gridcell"]')
                            if len(cells) >= 2:
                                # First cell is usually the metric name
                                metric_name = self.clean_text(cells[0].inner_text())
                                if metric_name and len(metric_name) > 3:
                                    row_data = {'metric': metric_name}
                                    # Extract values for different periods
                                    for i, cell in enumerate(cells[1:], 1):
                                        try:
                                            value = self.clean_text(cell.inner_text())
                                            if value and value != 'N/A':
                                                period_key = headers[i-1] if (i-1) < len(headers) else f'period_{i}'
                                                row_data[period_key] = value
                                        except Exception:
                                            continue
                                    if len(row_data) > 1:  # Has metric name + at least one value
                                        financial_items.append(row_data)
                        except Exception:
                            continue
                except Exception:
                    continue
            
            # Remove duplicates based on metric name
            seen_metrics = set()
            unique_items = []
            for item in financial_items:
                metric = item.get('metric', '')
                if metric and metric not in seen_metrics:
                    seen_metrics.add(metric)
                    unique_items.append(item)
            
            print(f"Extracted {len(unique_items)} financial items from {tab_type}")
            return unique_items
        
        except Exception as e:
            print(f"Error extracting financial data: {str(e)}")
            return financial_items
    
    def scrape_all_financial_statements(self, ticker):
        """Scrape all financial statements from the same page using tab navigation"""
        print(f"\n💰 Scraping all financial statements for {ticker}...")
        financial_data = {
            'ticker': ticker,
            'scrape_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        try:
            # Navigate to the main stock page first
            formatted_ticker = self.format_ticker(ticker)
            main_url = f'https://www.google.com/finance/quote/{formatted_ticker}?hl=en'
            print(f"🌐 Navigating to: {main_url}")
            self.page.goto(main_url, wait_until='domcontentloaded', timeout=30000)
            time.sleep(5)
            
            # Scroll down to find financial section
            self.page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.8)")
            time.sleep(3)
            
            # 1. Scrape Income Statement
            print("\n--- INCOME STATEMENT ---")
            if self.click_financial_tab('income_statement'):
                income_items = self.scrape_financial_data_from_active_tab('Income Statement')
                financial_data['income_statement'] = {
                    'financial_items': income_items,
                    'items_count': len(income_items)
                }
            else:
                financial_data['income_statement'] = {'error': 'Could not access Income Statement tab'}
            
            # 2. Scrape Balance Sheet
            print("\n--- BALANCE SHEET ---")
            if self.click_financial_tab('balance_sheet'):
                balance_items = self.scrape_financial_data_from_active_tab('Balance Sheet')
                financial_data['balance_sheet'] = {
                    'financial_items': balance_items,
                    'items_count': len(balance_items)
                }
            else:
                financial_data['balance_sheet'] = {'error': 'Could not access Balance Sheet tab'}
            
            # 3. Scrape Cash Flow Statement
            print("\n--- CASH FLOW ---")
            if self.click_financial_tab('cash_flow'):
                cashflow_items = self.scrape_financial_data_from_active_tab('Cash Flow')
                financial_data['cash_flow'] = {
                    'financial_items': cashflow_items,
                    'items_count': len(cashflow_items)
                }
            else:
                financial_data['cash_flow'] = {'error': 'Could not access Cash Flow tab'}
            
            # Summary
            total_items = (
                len(financial_data.get('income_statement', {}).get('financial_items', [])) +
                len(financial_data.get('balance_sheet', {}).get('financial_items', [])) +
                len(financial_data.get('cash_flow', {}).get('financial_items', []))
            )
            
            print(f"\n✅ Financial statements scraping completed")
            print(f"Total financial items extracted: {total_items}")
            return financial_data
        except Exception as e:
            print(f"❌ Error scraping financial statements: {str(e)}")
            financial_data['error'] = str(e)
            return financial_data
    
    def scrape_ticker(self, ticker, capture_charts=True, chart_timeframes=['1D', '1M', '6M', '1Y', '5Y']):
        """Main method to scrape all data for a single ticker including charts"""
        print(f"\n{'='*100}")
        print(f"🎯 PROCESSING TICKER: {ticker}")
        print(f"{'='*100}")
        results = {
            'ticker': ticker,
            'scrape_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        formatted_ticker = self.format_ticker(ticker)
        main_url = f'https://www.google.com/finance/quote/{formatted_ticker}?hl=en'
        try:
            # Navigate to main stock page
            print(f"🌐 Navigating to: {main_url}")
            max_retries = 3
            navigation_successful = False
            for attempt in range(max_retries):
                try:
                    self.page.goto(main_url, wait_until='domcontentloaded', timeout=30000)
                    time.sleep(5)
                    navigation_successful = True
                    break
                except Exception as nav_error:
                    if attempt < max_retries - 1:
                        print(f"Navigation attempt {attempt + 1} failed, retrying...")
                        time.sleep(5)
                    else:
                        print(f"All navigation attempts failed: {str(nav_error)}")
                        raise nav_error
            if not navigation_successful:
                raise Exception("Failed to navigate to main page")
            # Check if page loaded correctly
            page_title = self.page.title()
            print(f"📄 Page title: {page_title}")
            # 1. Scrape basic stock details
            try:
                results['stock_details'] = self.scrape_stock_details(ticker)
                # Display stock details immediately
                if results['stock_details']:
                    self.display_data(results['stock_details'], f"STOCK DETAILS - {ticker}")
            except Exception as e:
                print(f"Failed to scrape stock details: {str(e)}")
                results['stock_details'] = {'ticker': ticker, 'error': str(e)}
            # 2. Capture time series charts (if requested)
            if capture_charts:
                try:
                    charts_data = self.capture_multiple_timeframe_charts(ticker, chart_timeframes)
                    results['charts'] = charts_data
                    # Extract chart data points if possible
                    chart_data_points = self.extract_chart_data_points(ticker)
                    if chart_data_points:
                        results['chart_data_points'] = chart_data_points
                    print(f"Chart data points extracted: {len(chart_data_points)} items")
                except Exception as e:
                    print(f"Failed to capture charts: {str(e)}")
                    results['charts'] = {'error': str(e)}
            # 3. Scrape complete company description
            try:
                company_description = self.scrape_complete_company_description(ticker)
                results['company_description'] = company_description
                print(f"\n--- COMPANY DESCRIPTION ---")
                print(f"Description Length: {len(company_description) if company_description != 'N/A' else 0} characters")
                if company_description != 'N/A':
                    # Only show first 500 characters in console preview
                    preview = company_description[:500] + "..." if len(company_description) > 500 else company_description
                    print(f"Description Preview: {preview}")
                else:
                    print("No description found")
            except Exception as e:
                print(f"Failed to scrape company description: {str(e)}")
                results['company_description'] = 'N/A'
            # 4. Scrape company statistics
            try:
                company_stats = self.scrape_company_stats(ticker)
                results['company_stats'] = company_stats
                if company_stats:
                    self.display_data(company_stats, f"COMPANY STATISTICS - {ticker}")
                else:
                    print("No company statistics found")
            except Exception as e:
                print(f"Failed to scrape company stats: {str(e)}")
                results['company_stats'] = {}
            # 5. Scrape all financial statements
            try:
                financial_data = self.scrape_all_financial_statements(ticker)
                results.update(financial_data)
                # Display financial data summaries immediately
                if 'income_statement' in results:
                    self.display_financial_summary(results['income_statement'], 'Income Statement')
                if 'balance_sheet' in results:
                    self.display_financial_summary(results['balance_sheet'], 'Balance Sheet')
                if 'cash_flow' in results:
                    self.display_financial_summary(results['cash_flow'], 'Cash Flow')
            except Exception as e:
                print(f"Failed to scrape financial statements: {str(e)}")
                results['financial_error'] = str(e)
            # Display complete results summary
            self.display_complete_results(ticker, results)
            print(f"\nCompleted scraping for {ticker}")
            print(f"{'='*100}")
            return results
        except Exception as e:
            print(f"Error processing {ticker}: {str(e)}")
            return {
                'ticker': ticker,
                'error': str(e),
                'scrape_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
    
    def export_to_json(self, all_results, filename=None):
        """Export all results to JSON format"""
        try:
            if not filename:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f'google_finance_data_{timestamp}.json'
            output_dir = Path('scraped_data')
            output_dir.mkdir(exist_ok=True)
            json_path = output_dir / filename
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(all_results, f, indent=2, ensure_ascii=False)
            print(f"JSON export saved: {json_path}")
            return json_path
        except Exception as e:
            print(f"Failed to export JSON: {str(e)}")
            return None

    def create_summary_report(self, all_results, filename=None):
        """Create a summary report of all scraped data including chart information"""
        try:
            if not filename:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f'scraping_summary_{timestamp}.txt'
            output_dir = Path('scraped_data')
            output_dir.mkdir(exist_ok=True)
            summary_path = output_dir / filename
            
            with open(summary_path, 'w', encoding='utf-8') as f:
                f.write("Google Finance Scraper Summary Report\n")
                f.write("=" * 40 + "\n\n")
                f.write(f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                
                total_tickers = len(all_results)
                successful_tickers = len([r for r in all_results if 'error' not in r])
                failed_tickers = total_tickers - successful_tickers
                
                f.write(f"Total Tickers Attempted: {total_tickers}\n")
                f.write(f"Successful Scrapes: {successful_tickers}\n")
                f.write(f"Failed Scrapes: {failed_tickers}\n\n")
                
                for result in all_results:
                    f.write("-" * 40 + "\n")
                    ticker = result.get('ticker', 'N/A')
                    f.write(f"Ticker: {ticker}\n")
                    f.write("-" * 40 + "\n")
                    
                    if 'error' in result:
                        f.write(f"Status: FAILED\n")
                        f.write(f"Error: {result['error']}\n\n")
                        continue
                    
                    f.write(f"Status: SUCCESS\n")
                    
                    # Stock Details
                    stock_details = result.get('stock_details', {})
                    if stock_details:
                        f.write(f"Company: {stock_details.get('company_name', 'N/A')}\n")
                        f.write(f"Price: {stock_details.get('current_price', 'N/A')}\n")
                    
                    # Charts
                    charts_data = result.get('charts', {})
                    if charts_data:
                        successful_charts = sum(1 for c in charts_data.values() if isinstance(c, dict) and c.get('chart_saved'))
                        total_charts = len([c for c in charts_data.values() if isinstance(c, dict)])
                        f.write(f"Charts Captured: {successful_charts}/{total_charts}\n")
                        for timeframe, chart_info in charts_data.items():
                            if isinstance(chart_info, dict) and chart_info.get('chart_saved'):
                                f.write(f"  - {timeframe} chart saved to: {chart_info['chart_path']}\n")
                    
                    # Financial Data
                    income_items = result.get('income_statement', {}).get('financial_items', [])
                    balance_items = result.get('balance_sheet', {}).get('financial_items', [])
                    cash_items = result.get('cash_flow', {}).get('financial_items', [])
                    
                    f.write(f"Financial Statements Extracted:\n")
                    f.write(f"  - Income Statement: {len(income_items)} items\n")
                    f.write(f"  - Balance Sheet: {len(balance_items)} items\n")
                    f.write(f"  - Cash Flow Statement: {len(cash_items)} items\n\n")
            
            print(f"Summary report saved: {summary_path}")
            return summary_path
        except Exception as e:
            print(f"Failed to create summary report: {str(e)}")
            return None

if __name__ == "__main__":
    # Example usage:
    TICKERS_TO_SCRAPE = [
        # "GOOG",    # Google
        # "AAPL",    # Apple
        # "TSLA",    # Tesla
        "NSE:HDFCBANK",  # HDFC Bank (India)
    ]

    all_scraped_results = []

    for ticker in TICKERS_TO_SCRAPE:
        try:
            with GoogleFinanceScraper(headless=True) as scraper:
                results = scraper.scrape_ticker(ticker)
                all_scraped_results.append(results)
        except Exception as e:
            print(f"An unexpected error occurred for {ticker}: {str(e)}")
            all_scraped_results.append({
                'ticker': ticker,
                'error': f"Unexpected error: {str(e)}",
                'scrape_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })

    # Export all results to JSON
    json_export_path = GoogleFinanceScraper().export_to_json(all_scraped_results)
    print(f"\nFinal JSON export path: {json_export_path}")

    # Create and save a summary report
    summary_report_path = GoogleFinanceScraper().create_summary_report(all_scraped_results)
    print(f"Final summary report path: {summary_report_path}")