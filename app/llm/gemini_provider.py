
import logging
from typing import Any

from google import genai
from google.genai import types

from app.core.config import get_settings
from app.llm.base import LLMProvider

logger = logging.getLogger(__name__)


class GeminiProvider(LLMProvider):

    def __init__(self) -> None:
        settings = get_settings()

        self.client = genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
        )
        self.model = settings.gemini_model

    async def generate_structured_output(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[Any],
        operation: str = "unspecified",
    ) -> Any:
        settings = get_settings()
        response = await self.client.aio.models.generate_content(
            model=self.model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                response_mime_type="application/json",
                response_schema=response_model,
                max_output_tokens=settings.gemini_max_output_tokens,
            ),
        )

        usage = response.usage_metadata

        if usage is not None:
            logger.info(
                "LLM usage | operation=%s | model=%s | input_tokens=%s "
                "| output_tokens=%s | total_tokens=%s",
                operation,
                self.model,
                usage.prompt_token_count,
                usage.candidates_token_count,
                usage.total_token_count,
            )

        if response.parsed is not None:
            return response.parsed

        return response_model.model_validate_json(response.text)
