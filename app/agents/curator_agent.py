import logging
import json
from typing import List, Dict, Any
from agents.base_agent import BaseAgent
from models.user_profile import UserProfile
from models.curator import CuratedFeed, RankedArticle

logger = logging.getLogger(__name__)

class CuratorAgent(BaseAgent):
    """
    Agent responsible for curating and ranking articles based on a user profile.
    Inherits from BaseAgent for LLM interactions.
    """
    def __init__(self):
        super().__init__()

    def rank_articles(self, user_profile: UserProfile, articles: List[Dict[str, Any]]) -> CuratedFeed:
        """
        Ranks a list of articles based on a user profile using an LLM.
        """
        if not articles:
            return CuratedFeed(articles=[])

        system_prompt = (
            "You are an AI content curator. Your task is to rank AI-related articles based on their relevance to a specific user profile.\n"
            "Analyze the user profile (interests, background, goals, expertise level) and compare it with each article's title, summary, and category.\n"
            "Assign a relevance score from 0 to 100 for each article.\n"
            "Provide a short reasoning for each ranking (why it aligns or doesn't align with the user profile).\n"
            "Consider topic relevance, technical depth, usefulness to user goals, and alignment with expertise level.\n\n"
            "You MUST return a JSON object that matches the following structure:\n"
            "{\n"
            "  \"articles\": [\n"
            "    {\n"
            "      \"article_id\": int,\n"
            "      \"article_type\": string,\n"
            "      \"title\": string,\n"
            "      \"summary\": string,\n"
            "      \"url\": string,\n"
            "      \"score\": int,\n"
            "      \"reasoning\": string\n"
            "    }\n"
            "  ]\n"
            "}\n"
            "The list should be sorted by score in descending order."
        )

        user_content = f"### USER PROFILE:\n{user_profile.model_dump_json(indent=2)}\n\n"
        user_content += "### ARTICLES TO RANK:\n"
        for article in articles:
            user_content += f"- ID: {article.get('article_id')}\n"
            user_content += f"  Type: {article.get('article_type')}\n"
            user_content += f"  Title: {article.get('title')}\n"
            user_content += f"  Category: {article.get('category')}\n"
            user_content += f"  Summary: {article.get('summary')}\n"
            user_content += f"  URL: {article.get('url')}\n\n"

        try:
            result_text = self._call_llm(
                system_instruction=system_prompt,
                user_content=user_content,
                response_format="json"
            )
            data = json.loads(result_text)
            return CuratedFeed(**data)
        except Exception as e:
            logger.error(f"Failed to rank articles: {e}")
            return CuratedFeed(articles=[])
