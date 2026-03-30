from pydantic import BaseModel

class EmailContent(BaseModel):
    """
    Pydantic model for the generated email content.
    """
    subject: str
    body: str
    recipient: str
    article_ids: list[int] = []
