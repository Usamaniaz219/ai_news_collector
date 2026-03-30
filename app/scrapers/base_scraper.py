import logging
from typing import Optional
from curl_cffi import requests as curl_requests
from playwright.sync_api import sync_playwright

logger = logging.getLogger(__name__)

class BaseScraper:
    """
    Base class for web scrapers providing common session management
    and Javascript-rendering fallback capabilities.
    """

    def __init__(self, timeout: int = 15, proxies: Optional[dict] = None):
        """
        Initializes the BaseScraper.

        Args:
            timeout (int): Timeout for HTTP requests in seconds.
            proxies (dict, optional): Dictionary mapping protocol to proxy URL.
        """
        self.timeout = timeout
        self.proxies = proxies
        
        self.session = curl_requests.Session()
        if proxies:
            self.session.proxies.update(proxies)
            
        self.impersonate = "chrome124"
        
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "en-US,en;q=0.9",
        }

    def _fetch_with_playwright(self, url: str) -> Optional[bytes]:
        """
        Fallback method to fetch content using Playwright when standard requests fail.
        
        Args:
            url (str): The URL to fetch.
            
        Returns:
            Optional[bytes]: The HTML content as bytes if successful, None otherwise.
        """
        logger.info(f"Attempting Playwright fallback for: {url}")
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(user_agent=self.headers["User-Agent"])
                page = context.new_page()
                
                response = page.goto(url, wait_until="networkidle", timeout=self.timeout * 1000)
                
                if response and response.status == 200:
                    content = page.content().encode('utf-8')
                    browser.close()
                    return content
                else:
                    status = response.status if response else "No response"
                    logger.error(f"Playwright fallback failed for {url} with status: {status}")
                    browser.close()
                    return None
        except Exception as e:
            logger.error(f"Error in Playwright fallback for {url}: {e}")
            return None
