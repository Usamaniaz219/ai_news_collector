import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any

from config import YOUTUBE_CHANNELS
from scrapers.youtube_scraper import YouTubeScraper
from scrapers.anthropic_scraper import AnthropicScraper
from scrapers.openai_scraper import OpenAIScraper
from database import repository
from database.session import SessionLocal
from services.digest_processor import process_digest, cleanup_old_digests
from services.curator_processor import process_curated_feed
from services.email_processor import generate_email
from services.email_sender import send_email

# Configure logging
logger = logging.getLogger(__name__)

def run_scrapers(hours_back: int = 48) -> Dict[str, List[Any]]:
    """
    Orchestrates all scrapers and collects results from a specific timeframe.

    Args:
        hours_back (int): The number of hours to look back for content. Defaults to 24.

    Returns:
        Dict[str, List[Any]]: A dictionary containing results from each scraper.
    """
    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(hours=hours_back)

    logger.info(f"Starting scraping pipeline. Timeframe: {start_time} to {end_time}")

    results = {
        "youtube": [],
        "anthropic": [],
        "openai": []
    }

    # 1. YouTube Scraper
    try:
        logger.info("Running YouTube Scraper...")
        yt_scraper = YouTubeScraper()
        for channel_id in YOUTUBE_CHANNELS:
            logger.info(f"Fetching videos for channel: {channel_id}")
            channel_videos = yt_scraper.get_videos(channel_id, start_time, end_time)
            results["youtube"].extend(channel_videos)
    except Exception as e:
        logger.error(f"YouTube Scraper failed: {e}")

    # 2. Anthropic Scraper
    try:
        logger.info("Running Anthropic Scraper...")
        ant_scraper = AnthropicScraper()
        results["anthropic"] = ant_scraper.get_articles(start_time, end_time)
    except Exception as e:
        logger.error(f"Anthropic Scraper failed: {e}")

    # 3. OpenAI Scraper
    try:
        logger.info("Running OpenAI Scraper...")
        # Use a default RSS URL if not provided
        oi_scraper = OpenAIScraper("https://openai.com/news/rss.xml")
        results["openai"] = oi_scraper.get_articles(start_time, end_time)
    except Exception as e:
        logger.error(f"OpenAI Scraper failed: {e}")

    logger.info("Scraping pipeline completed.")
    total_count = sum(len(v) for v in results.values())
    logger.info(f"Total items collected: {total_count}")

    # 4. Store in Database
   
    
    logger.info("Storing results in database...")
    
    for video in results["youtube"]:
        repository.create_youtube_video(video)

    for article in results["anthropic"]:
        repository.create_anthropic_article(article)

    for article in results["openai"]:
        repository.create_openai_article(article)

    logger.info("Database storage completed.")

    return results

def run_digest_processor():
    """
    Runner function to trigger digest generation.
    """
    logger.info("Starting digest processor runner...")
    db = SessionLocal()
    try:
        process_digest(db)
        logger.info("Digest processor completed.")
    except Exception as e:
        logger.error(f"Digest processor failed: {e}")
def run_cleanup():
    """
    Runner function to purge digest entries older than 48 hours.
    Can be called standalone or is automatically triggered inside run_digest_processor.
    """
    logger.info("Running digest cleanup...")
    db = SessionLocal()
    try:
        removed = cleanup_old_digests(db)
        print(f"\n--- DIGEST CLEANUP: {removed} outdated entries removed ---")
    except Exception as e:
        logger.error(f"Cleanup failed: {e}")
    finally:
        db.close()

def run_curator():
    """
    Runner function to execute the curator pipeline.
    """
    logger.info("Starting curator pipeline runner...")
    db = SessionLocal()
    try:
        curated_feed = process_curated_feed(db)
        
        if not curated_feed.articles:
            print("\n--- NO CURATED ARTICLES FOUND ---")
            return

        print(f"\n--- PERSONALIZED TOP {len(curated_feed.articles)} DIGEST FEED ---")
        for i, article in enumerate(curated_feed.articles, 1):
            print(f"{i}. [{article.score}/100] {article.title}")
            print(f"   URL: {article.url}")
            print(f"   Reasoning: {article.reasoning}")
            print(f"   Summary: {article.summary[:150]}...")
            print("-" * 30)
            
    except Exception as e:
        logger.error(f"Curator pipeline failed: {e}")
    finally:
        db.close()

def run_email_pipeline():
    """
    Runner function to execute the email generation pipeline.
    """
    logger.info("Starting email generation pipeline runner...")
    db = SessionLocal()
    try:
        email_content = generate_email(db)
        
        print("\n" + "="*50)
        print(f"RECIPIENT: {email_content.recipient}")
        print(f"SUBJECT: {email_content.subject}")
        print("="*50)
        print(f"\n{email_content.body}")
        print("="*50 + "\n")
        
        # 2. Send the Email
        logger.info("Sending the generated email...")
        success = send_email(email_content)
        
        if success:
            logger.info("Email pipeline finished successfully.")
            if email_content.article_ids:
                repository.update_digest_sent_status(email_content.article_ids)
                logger.info(f"Marked {len(email_content.article_ids)} articles as sent in the database.")
        else:
            logger.error("Email pipeline failed during delivery.")
            
    except Exception as e:
        logger.error(f"Email pipeline failed: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    # Simple test run
    run_scrapers(hours_back=72)
    run_digest_processor()
    run_curator()
    run_email_pipeline()
