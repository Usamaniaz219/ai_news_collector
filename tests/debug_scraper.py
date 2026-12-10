import sys
import os
import logging
from datetime import datetime, timezone

# Add the root directory to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.scrapers.anthropic_scraper import AnthropicScraper

def debug_anthropic():
    logging.basicConfig(level=logging.INFO)
    scraper = AnthropicScraper()
    # Look back far enough to get articles
    all_articles = scraper.fetch_articles()
    print(f"Total articles in RSS: {len(all_articles)}")
    
    if all_articles:
        # Check dates
        now = datetime.now(timezone.utc)
        print(f"Current time (UTC): {now}")
        for a in all_articles[:3]:
            print(f"  Title: {a.title} | Published: {a.published_at}")
        
        # Try to enrich one
        print("\nAttempting to enrich the first article...")
        enriched = scraper.enrich_with_markdown([all_articles[0]])
        article = enriched[0]
        
        if article.markdown_content and "Content extraction failed:" in article.markdown_content:
            print(f"ERROR FOUND: {article.markdown_content}")
        elif article.markdown_content:
            print(f"SUCCESS: Markdown length: {len(article.markdown_content)}")
            print(f"Snippet: {article.markdown_content[:200]}...")
        else:
            print("ERROR: markdown_content is None.")

    try:
        from bs4 import BeautifulSoup  # noqa: F401 - availability check
        print("bs4 imported successfully.")
    except ImportError:
        print("ERROR: bs4 is NOT installed.")

if __name__ == "__main__":
    debug_anthropic()
