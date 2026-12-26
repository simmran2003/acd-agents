from abc import ABC, abstractmethod
from typing import Any


class LLMProvider(ABC):

    @abstractmethod
    async def generate_structured_output(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[Any],
        operation: str = "unspecified",
    ) -> Any:
        """Generate a structured response using the configured LLM."""
        raise NotImplementedError