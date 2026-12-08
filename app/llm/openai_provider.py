from typing import Any

from openai import AsyncOpenAI

from app.core.config import get_settings
from app.llm.base import LLMProvider


class OpenAIProvider(LLMProvider):

    def __init__(self) -> None:
        settings = get_settings()

        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key.get_secret_value(),
        )
        self.model = settings.openai_model

    async def generate_structured_output(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[Any],
    ) -> Any:
        response = await self.client.responses.parse(
            model=self.model,
            input=[
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            text_format=response_model,
        )

        return response.output_parsed