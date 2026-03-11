import sys
import os
from datetime import datetime, timezone, timedelta

# Add the root directory to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.scrapers.anthropic_scraper import AnthropicScraper
from app.scrapers.openai_scraper import OpenAIScraper

def test_scrapers():
    print("Testing AnthropicScraper...")
    ant_scraper = AnthropicScraper()
    # Look back 30 days to ensure we find something
    ant_articles = ant_scraper.get_articles_by_hours(24 * 30)
    print(f"Anthropic articles found: {len(ant_articles)}")
    if ant_articles:
        sample = ant_articles[0]
        print(f"Sample Title: {sample.title}")
        print(f"Sample Markdown Length: {len(sample.markdown_content) if sample.markdown_content else 0}")
        print(f"Sample Markdown Snippet:\n{sample.markdown_content[:200] if sample.markdown_content else 'N/A'}...")

    print("\nTesting OpenAIScraper...")
    oi_scraper = OpenAIScraper("https://openai.com/news/rss.xml")
    oi_articles = oi_scraper.get_articles_by_hours(24 * 7)
    print(f"OpenAI articles found: {len(oi_articles)}")
    if oi_articles:
        sample = oi_articles[0]
        print(f"Sample Title: {sample.title}")
        print(f"Sample Markdown Length: {len(sample.markdown_content) if sample.markdown_content else 0}")
        print(f"Sample Markdown Snippet:\n{sample.markdown_content[:200] if sample.markdown_content else 'N/A'}...")

if __name__ == "__main__":
    test_scrapers()
