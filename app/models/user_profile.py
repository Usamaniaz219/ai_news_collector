from pydantic import BaseModel
from typing import List

class UserProfile(BaseModel):
    """
    Pydantic model for user preferences and profile information.
    """
    name: str
    email: str
    interests: List[str]
    background: str
    goals: List[str]
    expertise_level: str
