"""
Abstração de LLM para análise de troubleshooting.
Compatível com qualquer provedor (OpenAI, Anthropic, etc.) via implementação da interface.
"""

from .base import LLMProvider, LLMResponse
from .openai_provider import OpenAIProvider
from .anthropic_provider import AnthropicProvider
from .factory import get_provider, register_provider

__all__ = [
    "LLMProvider",
    "LLMResponse",
    "OpenAIProvider",
    "AnthropicProvider",
    "get_provider",
    "register_provider",
]
