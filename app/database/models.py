from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime, timezone

Base = declarative_base()

class YouTubeVideo(Base):
    """
    SQLAlchemy model for YouTube videos.
    """
    __tablename__ = "youtube_videos"

    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(String, unique=True, index=True, nullable=False)
    title = Column(String, nullable=False)
    url = Column(String, nullable=False)
    description = Column(Text)
    transcript = Column(Text, nullable=True)
    duration_seconds = Column(Integer)
    is_live = Column(Boolean, default=False)
    is_vod = Column(Boolean, default=False)
    published_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class OpenAIArticle(Base):
    """
    SQLAlchemy model for OpenAI articles.
    """
    __tablename__ = "openai_articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    link = Column(String, unique=True, index=True, nullable=False)
    published_at = Column(DateTime(timezone=True), nullable=False)
    summary = Column(Text)
    markdown_content = Column(Text)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class AnthropicArticle(Base):
    """
    SQLAlchemy model for Anthropic articles.
    """
    __tablename__ = "anthropic_articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    link = Column(String, unique=True, index=True, nullable=False)
    published_at = Column(DateTime(timezone=True), nullable=False)
    summary = Column(Text)
    markdown_content = Column(Text)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class Digest(Base):
    """
    SQLAlchemy model for accumulated digests.
    """
    __tablename__ = "digest"

    id = Column(Integer, primary_key=True, index=True)
    article_type = Column(String, index=True, nullable=False)
    article_id = Column(Integer, index=True, nullable=False)
    url = Column(String, nullable=False)
    title = Column(String, nullable=False)
    summary = Column(Text, nullable=False)
    category = Column(String, nullable=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
