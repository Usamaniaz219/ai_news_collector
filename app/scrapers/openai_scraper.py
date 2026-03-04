import logging
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from typing import List, Optional
from pydantic import BaseModel
from docling.document_converter import DocumentConverter

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OpenAIArticle(BaseModel):
    """
    Represents an article from the OpenAI News RSS feed.
    """
    title: str
    link: str
    published_at: datetime
    summary: Optional[str] = None
    markdown_content: Optional[str] = None

class OpenAIScraper:
    """
    A utility class for scraping OpenAI news articles from their official RSS feed
    using standard XML parsing, avoiding heavy HTML scraping.
    """

    def __init__(self, rss_url: str):
        """
        Initializes the OpenAIScraper.

        Args:
            rss_url (str): The URL of the OpenAI News RSS feed.
        """
        self.rss_url = rss_url
        self.timeout = 10
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }

    def fetch_articles(self) -> List[OpenAIArticle]:
        """
        Fetches and parses all articles from the RSS feed.

        Returns:
            List[OpenAIArticle]: A list of parsed Pydantic models representing the articles.
        """
        articles: List[OpenAIArticle] = []
        try:
            response = requests.get(self.rss_url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()

            # Parse XML response
            try:
                root = ET.fromstring(response.content)
            except ET.ParseError as xml_err:
                logger.error(f"Failed to parse RSS XML: {xml_err}")
                return articles

            # Find all <item> elements matching the RSS structure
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
                        # Convert RFC 822 format string to datetime
                        published_at = parsedate_to_datetime(pubdate_text)
                    except (TypeError, ValueError):
                        logger.warning(f"Skipping item '{title}' due to invalid date: {pubdate_text}")
                        continue

                    summary = desc_elem.text.strip() if (desc_elem is not None and desc_elem.text) else None

                    article = OpenAIArticle(
                        title=title,
                        link=link,
                        published_at=published_at,
                        summary=summary
                    )
                    articles.append(article)
                    
                except Exception as item_err:
                    logger.warning(f"Error parsing an individual item: {item_err}")
                    continue

        except requests.RequestException as req_err:
            logger.error(f"Failed to fetch RSS feed from {self.rss_url}: {req_err}")
        except Exception as e:
            logger.error(f"Unexpected error retrieving articles: {e}")

        return articles

    def enrich_with_markdown(self, articles: List[OpenAIArticle]) -> List[OpenAIArticle]:
        """
        Iterates over the provided articles, fetches their content using Docling,
        and populates the markdown_content field.

        Args:
            articles (List[OpenAIArticle]): The list of articles to enrich.

        Returns:
            List[OpenAIArticle]: Updated articles with markdown content where successful.
        """
        converter = DocumentConverter()
        
        for article in articles:
            try:
                logger.info(f"Converting to markdown: {article.link}")
                result = converter.convert(article.link)
                # Docling's export_to_markdown generally extracts the main content and avoids navigation
                article.markdown_content = result.document.export_to_markdown()
            except Exception as e:
                logger.error(f"Failed to convert {article.link} to markdown: {e}")
                article.markdown_content = None
                
        return articles

    def get_articles(self, start_date: datetime, end_date: datetime) -> List[OpenAIArticle]:
        """
        Fetches articles from the RSS feed that fall within the specified timeframe.

        Args:
            start_date (datetime): The start datetime (inclusive).
            end_date (datetime): The end datetime (inclusive).

        Returns:
            List[OpenAIArticle]: Parsed articles published within the timeframe.
        """
        # Ensure start_date and end_date are timezone-aware if the articles are
        if start_date.tzinfo is None:
            start_date = start_date.replace(tzinfo=timezone.utc)
        if end_date.tzinfo is None:
            end_date = end_date.replace(tzinfo=timezone.utc)

        all_articles = self.fetch_articles()
        filtered_articles = [
            article for article in all_articles 
            if start_date <= article.published_at <= end_date
        ]
        return filtered_articles

    def get_articles_by_hours(self, hours: int) -> List[OpenAIArticle]:
        """
        Fetches articles published within the last N hours.

        Args:
            hours (int): The number of hours to look back.

        Returns:
            List[OpenAIArticle]: Articles published in the last N hours.
        """
        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(hours=hours)
        return self.get_articles(start_date, end_date)

if __name__ == "__main__":
    # Use the correct current RSS URL
    scraper = OpenAIScraper("https://openai.com/news/rss.xml")
    
    print("Fetching articles from the last 24 hours...")
    recent_articles = scraper.get_articles_by_hours(48)
    
    if not recent_articles:
        print("No articles found in the last 24 hours.")
    else:
        print("Enriching articles with markdown content...")
        scraper.enrich_with_markdown(recent_articles)
        
        for article in recent_articles:
            status = "Success" if article.markdown_content else "Failed"
            print(f"- {article.title} ({article.published_at}) | Markdown: {status}")
            if article.markdown_content:
                print(f"  Content length: {len(article.markdown_content)} chars")
