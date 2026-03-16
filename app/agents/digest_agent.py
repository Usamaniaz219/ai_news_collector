import logging
from typing import Any, Dict

from agents.llm_provider import LLMProvider

logger = logging.getLogger(__name__)

class DigestAgent:
    def __init__(self):
        self.llm_provider = LLMProvider()

    def process_article(self, article: Any) -> Dict[str, Any]:
        """
        Loads all available article content and sends it to the LLM.
        """
        content_parts = []
        
        title = getattr(article, "title", "Untitled")
        if title:
            content_parts.append(f"Title: {title}")
            
        description = getattr(article, "description", None)
        if description:
            content_parts.append(f"Description: {description}")
            
        markdown_content = getattr(article, "markdown_content", None)
        if markdown_content:
            content_parts.append(f"Content:\n{markdown_content}")
            
        transcript = getattr(article, "transcript", None)
        if transcript:
            content_parts.append(f"Transcript:\n{transcript}")

        combined_content = "\n\n".join(content_parts)
        
        if not combined_content.strip():
            logger.warning("No content available to summarize.")
            return {
                "title": title,
                "summary": "Content extraction failed or no content available.",
                "category": "Error"
            }

        return self.llm_provider.generate_summary(combined_content)
