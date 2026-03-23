from pydantic import BaseModel
from typing import List, Optional

class RankedArticle(BaseModel):
    """
    Pydantic model for a single ranked article in the curated feed.
    """
    article_id: int
    article_type: str
    title: str
    summary: str
    url: str
    score: int
    reasoning: str

class CuratedFeed(BaseModel):
    """
    Pydantic model for the entire curated feed.
    """
    articles: List[RankedArticle]
