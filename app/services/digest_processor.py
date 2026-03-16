import logging
from sqlalchemy.orm import Session
from database.models import YouTubeVideo, OpenAIArticle, AnthropicArticle, Digest
from agents.digest_agent import DigestAgent
from agents.llm_provider import LLMError

logger = logging.getLogger(__name__)

def process_digest(db: Session):
    """
    Loops through all articles, checks if digest exists, and generates summaries.
    """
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
