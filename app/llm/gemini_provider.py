
import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from google import genai
from google.genai import types

from app.core.config import get_settings
from app.llm.base import LLMProvider

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TokenUsage:
    operation: str
    model: str
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None


class GeminiProvider(LLMProvider):

    def __init__(
        self,
        usage_callback: Callable[[TokenUsage], None] | None = None,
    ) -> None:
        settings = get_settings()

        self.client = genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
        )
        self.model = settings.gemini_model
        self.usage_callback = usage_callback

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
            token_usage = TokenUsage(
                operation=operation,
                model=self.model,
                input_tokens=usage.prompt_token_count,
                output_tokens=usage.candidates_token_count,
                total_tokens=usage.total_token_count,
            )
            logger.info(
                "LLM usage | operation=%s | model=%s | input_tokens=%s "
                "| output_tokens=%s | total_tokens=%s",
                operation,
                self.model,
                usage.prompt_token_count,
                usage.candidates_token_count,
                usage.total_token_count,
            )
            if self.usage_callback is not None:
                self.usage_callback(token_usage)

        if response.parsed is not None:
            return response.parsed

        return response_model.model_validate_json(response.text)
