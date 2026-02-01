"""
Provedor para modelos OpenAI (GPT-4, etc.).
Use OPENAI_API_KEY no ambiente ou passando no construtor.
"""

import os
from .base import LLMProvider, LLMResponse


class OpenAIProvider(LLMProvider):
    """Integração com API OpenAI (Chat Completions)."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gpt-4o-mini",
        base_url: str | None = None,
    ):
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self._model = model
        self._base_url = base_url

    @property
    def name(self) -> str:
        return "openai"

    def analyze(
        self,
        system_prompt: str,
        user_content: str,
        *,
        max_tokens: int = 4096,
        temperature: float = 0.2,
    ) -> LLMResponse:
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError(
                "Instale o pacote openai: pip install openai"
            ) from None

        client_kwargs = {"api_key": self._api_key}
        if self._base_url:
            client_kwargs["base_url"] = self._base_url
        client = OpenAI(**client_kwargs)

        response = client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        choice = response.choices[0]
        usage = None
        if response.usage:
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }
        return LLMResponse(
            content=choice.message.content or "",
            model=response.model,
            finish_reason=getattr(choice, "finish_reason", None),
            usage=usage,
        )
