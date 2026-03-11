import io
import logging
import requests
from curl_cffi import requests as curl_requests
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from typing import List, Optional
from pydantic import BaseModel
from docling.document_converter import DocumentConverter
from docling.datamodel.base_models import DocumentStream
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from bs4 import BeautifulSoup
from docling.datamodel.base_models import InputFormat

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AnthropicArticle(BaseModel):
    """
    Represents an article from the Anthropic News RSS feed.
    """
    title: str
    link: str
    published_at: datetime
    summary: Optional[str] = None
    markdown_content: Optional[str] = None

class AnthropicScraper:
    """
    A utility class for scraping Anthropic news articles from their RSS feed
    using standard XML parsing and robust content fetching.
    """

    def __init__(self, rss_url: str = "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_news.xml", proxies: Optional[dict] = None):
        """
        Initializes the AnthropicScraper.

        Args:
            rss_url (str): The URL of the Anthropic News RSS feed (default provided).
            proxies (dict, optional): Dictionary mapping protocol to proxy URL.
        """
        self.rss_url = rss_url
        self.timeout = 15
        self.proxies = proxies
        self.session = curl_requests.Session()
        if proxies:
            self.session.proxies.update(proxies)
        
        # Use a modern browser profile for impersonation
        self.impersonate = "chrome124"
        
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "en-US,en;q=0.9",
        }
        
        # RSS specific headers
        self.rss_headers = self.headers.copy()
        self.rss_headers["Accept"] = "application/rss+xml, application/xml;q=0.9, */*;q=0.8"

    def _fetch_with_playwright(self, url: str) -> Optional[bytes]:
        """
        Fallback method to fetch content using Playwright when standard requests fail.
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

    def fetch_articles(self) -> List[AnthropicArticle]:
        """
        Fetches and parses all articles from the RSS feed.

        Returns:
            List[AnthropicArticle]: A list of parsed Pydantic models representing the articles.
        """
        articles: List[AnthropicArticle] = []
        try:
            logger.info(f"Fetching RSS feed from: {self.rss_url}")
            # GitHub raw doesn't usually need impersonation, but keeping it consistent
            response = self.session.get(
                self.rss_url, 
                headers=self.rss_headers, 
                timeout=self.timeout,
                impersonate=self.impersonate
            )
            response.raise_for_status()

            # Parse XML response
            try:
                root = ET.fromstring(response.content)
            except ET.ParseError as xml_err:
                logger.error(f"Failed to parse RSS XML: {xml_err}")
                return articles

            # Find all <item> elements
            for item in root.findall(".//item"):
                try:
                    title_elem = item.find("title")
                    link_elem = item.find("link")
                    pubdate_elem = item.find("pubDate")
                    desc_elem = item.find("description")

                    if title_elem is None or title_elem.text is None:
                        continue
                    if link_elem is None or link_elem.text is None:
                        continue
                    if pubdate_elem is None or pubdate_elem.text is None:
                        continue

                    title = title_elem.text.strip()
                    link = link_elem.text.strip()
                    pubdate_text = pubdate_elem.text.strip()
                    
                    try:
                        published_at = parsedate_to_datetime(pubdate_text)
                    except (TypeError, ValueError):
                        logger.warning(f"Skipping item '{title}' due to invalid date: {pubdate_text}")
                        continue

                    summary = desc_elem.text.strip() if (desc_elem is not None and desc_elem.text) else None
                    print("summary",summary)
                    article = AnthropicArticle(
                        title=title,
                        link=link,
                        published_at=published_at,
                        summary=summary
                    )
                    articles.append(article)
                    
                except Exception as item_err:
                    logger.warning(f"Error parsing an individual item: {item_err}")
                    continue

        except Exception as e:
            logger.error(f"Unexpected error retrieving articles: {e}")

        logger.info(f"Total articles fetched: {len(articles)}")
        return articles

    def enrich_with_markdown(self, articles: List[AnthropicArticle]) -> List[AnthropicArticle]:
        """
        Iterates over the provided articles, fetches their content, and populates markdown_content.
        Uses specific selectors for Anthropic blog to ensure high quality content.
        """
        converter = DocumentConverter()
        
        for article in articles:
            try:
                logger.info(f"Processing: {article.link}")
                content = None
                
                try:
                    # Attempt fetch with curl_cffi first
                    response = self.session.get(
                        article.link, 
                        headers=self.headers, 
                        timeout=self.timeout,
                        impersonate=self.impersonate
                    )
                    
                    if response.status_code == 403:
                        logger.warning(f"403 Forbidden for {article.link}. Trying Playwright fallback...")
                        content = self._fetch_with_playwright(article.link)
                    else:
                        response.raise_for_status()
                        content = response.content
                except Exception as req_err:
                    logger.warning(f"Request failed for {article.link}: {req_err}. Trying Playwright fallback...")
                    content = self._fetch_with_playwright(article.link)

                if not content:
                    logger.error(f"Could not retrieve content for {article.link}")
                    continue

                # Parse HTML and target specific container for cleaner extraction
                soup = BeautifulSoup(content, 'html.parser')
                
                # List of potential selectors for the main content
                selectors = [
                    'div[class*="Post-module--post-content"]',
                    'article',
                    'main',
                    '.post-content'
                ]
                
                main_container = None
                for selector in selectors:
                    main_container = soup.select_one(selector)
                    if main_container:
                        logger.info(f"Found content with selector: {selector}")
                        break
                
                # If no specific container found, use the whole body or article content
                target_html = str(main_container) if main_container else content.decode('utf-8', errors='ignore')

                logger.info(f"Converting with Docling: {article.title}")
                result = converter.convert_string(target_html, format=InputFormat.HTML)
                article.markdown_content = result.document.export_to_markdown()
                
                if not article.markdown_content or len(article.markdown_content.strip()) < 50:
                    logger.warning(f"Extracted content too short for {article.title}, attempting full page conversion.")
                    result_full = converter.convert_string(content.decode('utf-8', errors='ignore'), format=InputFormat.HTML)
                    article.markdown_content = result_full.document.export_to_markdown()

                logger.info(f"Conversion successful for: {article.title}")
            except Exception as e:
                logger.error(f"Failed to convert {article.link} to markdown: {str(e)}")
                article.markdown_content = f"Content extraction failed: {str(e)}"
                
        return articles

    def get_articles(self, start_date: datetime, end_date: datetime) -> List[AnthropicArticle]:
        """
        Fetches articles from the RSS feed that fall within the specified timeframe.

        Args:
            start_date (datetime): The start datetime (inclusive).
            end_date (datetime): The end datetime (inclusive).

        Returns:
            List[AnthropicArticle]: Parsed articles published within the timeframe.
        """
        # Ensure start_date and end_date are timezone-aware
        if start_date.tzinfo is None:
            start_date = start_date.replace(tzinfo=timezone.utc)
        if end_date.tzinfo is None:
            end_date = end_date.replace(tzinfo=timezone.utc)

        all_articles = self.fetch_articles()
        filtered_articles = [
            article for article in all_articles 
            if start_date <= article.published_at <= end_date
        ]
        
        if filtered_articles:
            logger.info(f"Enriching {len(filtered_articles)} articles with markdown.")
            return self.enrich_with_markdown(filtered_articles)
        return filtered_articles

    def get_articles_by_hours(self, hours: int) -> List[AnthropicArticle]:
        """
        Fetches articles published within the last N hours.
        """
        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(hours=hours)
        all_articles = self.fetch_articles()
        
        filtered_articles = [
            article for article in all_articles 
            if start_date <= article.published_at <= end_date
        ]
        return filtered_articles

if __name__ == "__main__":
    scraper = AnthropicScraper()
    print("Fetching articles from the last 30 days (for testing)...")
    # Using a larger window for testing since RSS might not be updated daily
    recent_articles = scraper.get_articles_by_hours(24*30)
    
    if not recent_articles:
        print("No articles found recently.")
    else:
        # Take just one for testing
        test_articles = recent_articles[:1]
        print(f"Enriching {len(test_articles)} article(s) with markdown content...")
        scraper.enrich_with_markdown(test_articles)
        
        for article in test_articles:
            status = "Success" if article.markdown_content else "Failed"
            print(f"- {article.title} ({article.published_at}) | Markdown: {status}")
            if article.markdown_content:
                print(f"  Content length: {len(article.markdown_content)} chars")
