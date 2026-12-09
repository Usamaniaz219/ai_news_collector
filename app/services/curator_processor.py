import json
import logging
import os
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from database.models import Digest
from models.user_profile import UserProfile
from models.curator import CuratedFeed, RankedArticle
from agents.curator_agent import CuratorAgent

logger = logging.getLogger(__name__)

def load_user_profile() -> UserProfile:
    """
    Loads the user profile from the data directory.
    """
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
    profile_path = os.path.join(data_dir, "user_profile.json")
    if not os.path.exists(profile_path):
        example_path = os.path.join(data_dir, "user_profile.example.json")
        if not os.path.exists(example_path):
            logger.error(f"User profile not found at {profile_path}")
            raise FileNotFoundError(f"User profile not found at {profile_path}")
        logger.warning(
            f"{profile_path} not found, using {example_path}. "
            "Copy it to user_profile.json and add your own details."
        )
        profile_path = example_path
    
    with open(profile_path, "r") as f:
        data = json.load(f)
        return UserProfile(**data)

def process_curated_feed(db: Session, hours_back: int = 192) -> CuratedFeed:
    """
    Orchestrates the curation process:
    1. Loads user profile.
    2. Fetches recent digest entries.
    3. Ranks them using CuratorAgent.
    4. Returns top 10 articles.
    """
    logger.info(f"Starting curated feed processing for the last {hours_back} hours.")
    
    try:
        user_profile = load_user_profile()
    except Exception as e:
        logger.error(f"Failed to load user profile: {e}")
        return CuratedFeed(articles=[])

    # 1. Fetch digest entries from last 24 hours
    since_time = datetime.now(timezone.utc) - timedelta(hours=hours_back)
    digest_entries = db.query(Digest).filter(Digest.created_at >= since_time).all()

    if not digest_entries:
        logger.warning("No digest entries found in the last 24 hours.")
        return CuratedFeed(articles=[])

    logger.info(f"Found {len(digest_entries)} digest entries to curate.")

    # 2. Prepare data for CuratorAgent
    articles_data = []
    for entry in digest_entries:
        articles_data.append({
            "article_id": entry.article_id,
            "article_type": entry.article_type,
            "title": entry.title,
            "summary": entry.summary,
            "url": entry.url,
            "category": entry.category
        })

    # 3. Send data to CuratorAgent
    curator_agent = CuratorAgent()
    curated_feed = curator_agent.rank_articles(user_profile, articles_data)

    # 4. Trim to top 10
    curated_feed.articles = curated_feed.articles[:10]
    
    logger.info(f"Curated feed generated with {len(curated_feed.articles)} articles.")
    return curated_feed
