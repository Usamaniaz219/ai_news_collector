import logging
from datetime import datetime
from typing import List, Optional

from models.curator import RankedArticle
from models.email import EmailContent
from agents.base_agent import BaseAgent

logger = logging.getLogger(__name__)

class EmailAgent(BaseAgent):
    """
    Agent responsible for generating the daily email digest using LLM.
    Inherits from BaseAgent for LLM interactions.
    """
    def __init__(self):
        super().__init__()

    def generate_email(self, user_name: str, user_email: str, articles: List[RankedArticle]) -> EmailContent:
        """
        Generates a personalized daily digest email.
        """
        date_str = datetime.now().strftime("%B %d")
        
        # 1. Select top 5 articles
        top_articles = sorted(articles, key=lambda x: x.score, reverse=True)[:5]
        
        # 2. Generate Introduction
        introduction = self._generate_introduction(user_name, date_str)
        
        # 3. Build Email Body
        subject = f"Daily AI Digest – {date_str}"
        body = self._build_body(user_name, introduction, top_articles)
        
        return EmailContent(subject=subject, body=body, recipient=user_email)

    def _generate_introduction(self, user_name: str, date_str: str) -> str:
        """
        Generates a personalized introduction using the LLM provider.
        """
        system_prompt = "You are an AI assistant that writes engaging and concise daily email digests for AI professionals."
        user_prompt = (
            f"Write a personalized introduction for a daily AI news digest.\n"
            f"User Name: {user_name}\n"
            f"Date: {date_str}\n"
            f"Context: This is a daily digest featuring the top 5 AI news stories.\n"
            f"Return a short introduction (2-4 sentences)."
        )

        try:
            # Reusing the provider abstraction through BaseAgent
            response = self._call_llm(
                system_instruction=system_prompt,
                user_content=user_prompt,
                response_format="text"
            )
            return response
            
        except Exception as e:
            logger.error(f"Failed to generate introduction: {e}")
            return f"Hey {user_name}, here is your daily digest of AI news for {date_str}. Today’s top stories highlight the latest breakthroughs and updates in the field."

    def _build_body(self, user_name: str, introduction: str, articles: List[RankedArticle]) -> str:
        """
        Structures the full email body as Markdown.
        """
        body = f"# Hey {user_name},\n\n{introduction}\n\n## 🚀 Top 5 AI News for Today\n\n"
        
        for i, article in enumerate(articles, 1):
            body += f"### {i}. {article.title}\n"
            body += f"**Relevance Score:** {article.score}/100\n\n"
            body += f"{article.summary}\n\n"
            body += f"[Read the full article here]({article.url})\n\n"
            body += "---\n\n"
            
        return body.strip()
