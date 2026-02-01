"""
Provedor para modelos Anthropic (Claude).
Use ANTHROPIC_API_KEY no ambiente ou passando no construtor.
"""

import os
from .base import LLMProvider, LLMResponse


class AnthropicProvider(LLMProvider):
    """Integração com API Anthropic (Claude)."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "claude-3-5-sonnet-20241022",
    ):
        self._api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        self._model = model

    @property
    def name(self) -> str:
        return "anthropic"

    def analyze(
        self,
        system_prompt: str,
        user_content: str,
        *,
        max_tokens: int = 4096,
        temperature: float = 0.2,
    ) -> LLMResponse:
        try:
            from anthropic import Anthropic
        except ImportError:
            raise ImportError(
                "Instale o pacote anthropic: pip install anthropic"
            ) from None

        client = Anthropic(api_key=self._api_key)
        response = client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_content}],
            temperature=temperature,
        )
        content = ""
        for block in response.content:
            if hasattr(block, "text"):
                content += block.text
        usage = None
        if response.usage:
            usage = {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            }
        return LLMResponse(
            content=content,
            model=response.model,
            finish_reason=response.stop_reason,
            usage=usage,
        )
