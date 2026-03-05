from app.scrapers.openai_scraper import OpenAIScraper, OpenAIArticle
from datetime import datetime, timezone
import logging

# Configure logging to see what's happening
logging.basicConfig(level=logging.INFO)

def test_repro():
    # Test without proxies first, should trigger Playwright fallback if 403 occurs
    scraper = OpenAIScraper("https://openai.com/news/rss.xml")
    
    # Try fetching a specific article
    articles = scraper.fetch_articles()
    if articles:
        # Take the first 2 articles to test fallback
        test_articles = articles[:2]
        print(f"Testing {len(test_articles)} articles...")
        scraper.enrich_with_markdown(test_articles)
        
        for article in test_articles:
            if article.markdown_content:
                print(f"Success for: {article.title} (Length: {len(article.markdown_content)})")
            else:
                print(f"Failed to get markdown content for: {article.title}")
    else:
        print("Failed to fetch articles from RSS.")


if __name__ == "__main__":
    test_repro()
