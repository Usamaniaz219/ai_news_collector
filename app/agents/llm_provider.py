import json
import logging
from typing import Dict, Any
from openai import OpenAI
from google import genai
import config

logger = logging.getLogger(__name__)

class LLMError(Exception):
    """Custom exception for LLM API failures."""
    pass

class LLMProvider:
    def __init__(self):
        self.provider = config.LLM_PROVIDER.lower()
        self.model = config.LLM_MODEL

        if self.provider == "openai":
            self.client = OpenAI(api_key=config.OPENAI_API_KEY)

        elif self.provider == "deepseek":
            # DeepSeek uses OpenAI compatible API
            self.client = OpenAI(
                api_key=config.DEEPSEEK_API_KEY,
                base_url="https://api.deepseek.com"
            )

        elif self.provider == "gemini":
            # genai.configure(api_key=config.GEMINI_API_KEY)
            self.client = genai.Client(api_key=config.GEMINI_API_KEY)

        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    def generate_summary(self, content: str) -> Dict[str, Any]:
        """
        Generates a summary using the configured LLM provider.
        """

        system_instruction = (
            "You are an AI research digest generator. Your task is to create short, "
            "informative summaries of AI-related articles.\n"
            "The summary must:\n"
            "• Be 2-3 sentences long\n"
            "• Clearly explain the key information\n"
            "• Avoid filler text\n"
            "• Be written in a neutral informative tone\n\n"
            "You MUST return a JSON object with the following fields: "
            "'title', 'summary', 'category'."
        )

        if self.provider == "openai":
            return self._call_openai(system_instruction, content)

        elif self.provider == "deepseek":
            return self._call_deepseek(system_instruction, content)

        elif self.provider == "gemini":
            return self._call_gemini(system_instruction, content)

        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    def _call_openai(self, system_instruction: str, content: str) -> Dict[str, Any]:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": content}
                ],
                response_format={"type": "json_object"}
            )

            result_text = response.choices[0].message.content

            if result_text:
                return json.loads(result_text)

            raise LLMError("OpenAI returned an empty response")

        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise LLMError(f"OpenAI API error: {e}")

    def _call_deepseek(self, system_instruction: str, content: str) -> Dict[str, Any]:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": content}
                ],
                response_format={"type": "json_object"}
            )

            result_text = response.choices[0].message.content

            if result_text:
                return json.loads(result_text)

            raise LLMError("DeepSeek returned an empty response")

        except Exception as e:
            logger.error(f"DeepSeek API error: {e}")
            raise LLMError(f"DeepSeek API error: {e}")

    def _call_gemini(self, system_instruction: str, content: str) -> Dict[str, Any]:
        try:
            prompt = f"{system_instruction}\n\nArticle Content:\n{content}\n\nReturn only valid JSON."

            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                }
            )

            result_text = response.text.strip()
            return json.loads(result_text)

        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            raise LLMError(f"Gemini API error: {e}")

    def generate_introduction(self, user_name: str, date_str: str) -> str:
        """
        Generates a personalized introduction using the configured LLM provider.
        """
        system_instruction = "You are an AI assistant that writes engaging and concise daily email digests for AI professionals."
        user_prompt = (
            f"Write a personalized introduction for a daily AI news digest.\n"
            f"User Name: {user_name}\n"
            f"Date: {date_str}\n"
            f"Context: This is a daily digest featuring the top 5 AI news stories.\n"
            f"Return a short introduction (2-4 sentences)."
        )

        if self.provider == "openai":
            return self._call_openai_text(system_instruction, user_prompt)
        elif self.provider == "deepseek":
            return self._call_deepseek_text(system_instruction, user_prompt)
        elif self.provider == "gemini":
            return self._call_gemini_text(system_instruction, user_prompt)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    def _call_openai_text(self, system_instruction: str, content: str) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": content}
                ]
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"OpenAI text API error: {e}")
            raise LLMError(f"OpenAI text API error: {e}")

    def _call_deepseek_text(self, system_instruction: str, content: str) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": content}
                ]
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"DeepSeek text API error: {e}")
            raise LLMError(f"DeepSeek text API error: {e}")

    def _call_gemini_text(self, system_instruction: str, content: str) -> str:
        try:
            prompt = f"{system_instruction}\n\nTask:\n{content}"
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt
            )
            return response.text.strip()
        except Exception as e:
            logger.error(f"Gemini text API error: {e}")
            raise LLMError(f"Gemini text API error: {e}")