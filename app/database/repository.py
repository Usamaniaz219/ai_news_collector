from datetime import datetime
import logging
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from database.models import YouTubeVideo, OpenAIArticle, AnthropicArticle
from database.session import SessionLocal

logger = logging.getLogger(__name__)

def create_youtube_video(video_data) -> bool:
    """
    Inserts a YouTube video into the database.
    """
    db = SessionLocal()
    try:
        db_video = YouTubeVideo(
            video_id=video_data.video_id,
            title=video_data.title,
            url=video_data.url,
            description=getattr(video_data, 'description', None),
            transcript=getattr(video_data, 'transcript', None),
            duration_seconds=getattr(video_data, 'duration_seconds', None),
            is_live=getattr(video_data, 'is_live', False),
            is_vod=getattr(video_data, 'is_vod', False),
            published_at=video_data.published_at if hasattr(video_data, 'published_at') else datetime.utcnow()
        )
        db.add(db_video)
        db.commit()
        return True
    except IntegrityError:
        db.rollback()
        logger.info(f"YouTube video already exists: {video_data.video_id}")
        return False
    except Exception as e:
        db.rollback()
        logger.error(f"Error saving YouTube video: {e}")
        return False
    finally:
        db.close()

def create_openai_article(article_data) -> bool:
    """
    Inserts an OpenAI article into the database.
    """
    db = SessionLocal()
    try:
        db_article = OpenAIArticle(
            title=article_data.title,
            link=article_data.link,
            published_at=article_data.published_at,
            summary=article_data.summary,
            markdown_content=getattr(article_data, 'markdown_content', None)
        )
        db.add(db_article)
        db.commit()
        return True
    except IntegrityError:
        db.rollback()
        logger.info(f"OpenAI article already exists: {article_data.link}")
        return False
    except Exception as e:
        db.rollback()
        logger.error(f"Error saving OpenAI article: {e}")
        return False
    finally:
        db.close()

def create_anthropic_article(article_data) -> bool:
    """
    Inserts an Anthropic article into the database.
    """
    db = SessionLocal()
    try:
        db_article = AnthropicArticle(
            title=article_data.title,
            link=article_data.link,
            published_at=article_data.published_at,
            summary=article_data.summary,
            markdown_content=getattr(article_data, 'markdown_content', None)
        )
        db.add(db_article)
        db.commit()
        return True
    except IntegrityError:
        db.rollback()
        logger.info(f"Anthropic article already exists: {article_data.link}")
        return False
    except Exception as e:
        db.rollback()
        logger.error(f"Error saving Anthropic article: {e}")
        return False
    finally:
        db.close()
