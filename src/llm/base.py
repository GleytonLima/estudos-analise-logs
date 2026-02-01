"""
Interface abstrata para provedores de LLM.
Qualquer LLM (OpenAI, Anthropic, Claude, etc.) pode ser integrado implementando esta interface.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMResponse:
    """Resposta padronizada da LLM."""

    content: str
    model: str
    finish_reason: str | None = None
    usage: dict | None = None  # tokens, etc.


class LLMProvider(ABC):
    """
    Provedor abstrato de LLM.
    Implemente este protocolo para integrar qualquer modelo (OpenAI, Anthropic, etc.).
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Nome identificador do provedor (ex: 'openai', 'anthropic')."""
        ...

    @abstractmethod
    def analyze(
        self,
        system_prompt: str,
        user_content: str,
        *,
        max_tokens: int = 4096,
        temperature: float = 0.2,
    ) -> LLMResponse:
        """
        Envia conteúdo para a LLM e retorna a análise.

        Args:
            system_prompt: Instruções de sistema (papel, formato esperado).
            user_content: Conteúdo do usuário (logs formatados).
            max_tokens: Limite de tokens na resposta.
            temperature: Temperatura (0 = mais determinístico).

        Returns:
            LLMResponse com o texto da análise.
        """
        ...
