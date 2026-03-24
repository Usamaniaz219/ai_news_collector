import logging
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from database.models import YouTubeVideo, OpenAIArticle, AnthropicArticle, Digest
from agents.digest_agent import DigestAgent
from agents.llm_provider import LLMError

logger = logging.getLogger(__name__)

def cleanup_old_digests(db: Session) -> int:
    """
    Deletes Digest entries that are older than 48 hours.
    
    Returns:
        int: Number of deleted rows.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(hours=48)
    try:
        deleted_count = db.query(Digest).filter(Digest.created_at < cutoff).delete(synchronize_session=False)
        db.commit()
        logger.info(f"Digest cleanup complete. Removed {deleted_count} outdated entries (older than 48 hours).")
        return deleted_count
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to clean up old digests: {e}")
        return 0

def process_digest(db: Session):
    """
    Cleans up old digest entries (>48h), then loops through all articles,
    checks if a digest exists, and generates summaries for new ones.
    """
    # 1. Purge stale entries first
    cleanup_old_digests(db)
    
    agent = DigestAgent()
    
    sources = [
        {"type": "youtube", "model": YouTubeVideo, "url_field": "url"},
        {"type": "openai", "model": OpenAIArticle, "url_field": "link"},
        {"type": "anthropic", "model": AnthropicArticle, "url_field": "link"}
    ]
    
    for source in sources:
        article_type = source["type"]
        model = source["model"]
        url_field = source["url_field"]
        
        logger.info(f"Checking {article_type} for new content...")
        
        try:
            items = db.query(model).all()
        except Exception as e:
            logger.error(f"Database error querying {article_type}: {e}")
            continue
            
        for item in items:
            try:
                existing = db.query(Digest).filter(
                    Digest.article_type == article_type,
                    Digest.article_id == item.id
                ).first()
                
                if existing:
                    continue

                logger.info(f"Generating digest for {article_type} ID {item.id}")
                result = agent.process_article(item)
                
                original_url = getattr(item, url_field, "")
                
                new_digest = Digest(
                    article_type=article_type,
                    article_id=item.id,
                    url=original_url,
                    title=result.get("title", "Untitled"),
                    summary=result.get("summary", ""),
                    category=result.get("category", "")
                )
                
                db.add(new_digest)
                db.commit()
                logger.info(f"Successfully processed {article_type} ID {item.id}")
                
            except LLMError as e:
                logger.warning(f"Temporary LLM failure for {article_type} ID {item.id}: {e}. Skipping for retry.")
                db.rollback()
                continue
            except Exception as e:
                logger.error(f"Permanent or unexpected failure for {article_type} ID {item.id}: {e}")
                db.rollback()
                continue
