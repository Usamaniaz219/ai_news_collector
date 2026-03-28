import logging
import json
from agents.llm_provider import LLMProvider

logger = logging.getLogger(__name__)

class BaseAgent:
    """
    Base class for AI agents, providing centralized access to the LLMProvider
    and standardized methods for making LLM calls.
    """
    def __init__(self):
        self.llm_provider = LLMProvider()

    def _call_llm(self, system_instruction: str, user_content: str, response_format: str = "text") -> str:
        """
        Unified method to call the LLM across different providers (OpenAI, DeepSeek, Gemini).
        
        Args:
            system_instruction (str): The system prompt.
            user_content (str): The user prompt/content.
            response_format (str): Expected format, either "text" or "json".
            
        Returns:
            str: The text response from the LLM.
        """
        provider = self.llm_provider.provider
        model = self.llm_provider.model
        client = self.llm_provider.client

        try:
            if provider in ("openai", "deepseek"):
                kwargs = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": user_content}
                    ]
                }
                if response_format == "json":
                    kwargs["response_format"] = {"type": "json_object"}
                    
                response = client.chat.completions.create(**kwargs)
                return response.choices[0].message.content

            elif provider == "gemini":
                prompt = f"{system_instruction}\n\n{user_content}"
                if response_format == "json":
                    prompt += "\n\nReturn only valid JSON."
                    
                kwargs = {
                    "model": model,
                    "contents": prompt
                }
                if response_format == "json":
                    kwargs["config"] = {"response_mime_type": "application/json"}
                    
                response = client.models.generate_content(**kwargs)
                return response.text.strip()
                
            else:
                raise ValueError(f"Unsupported provider: {provider}")
                
        except Exception as e:
            logger.error(f"Error calling LLM (provider={provider}, model={model}): {e}")
            raise
