"""
Provedor mock de LLM para testes.
Retorna uma análise fixa sem chamar API externa.
"""

from .base import LLMProvider, LLMResponse


class MockLLMProvider(LLMProvider):
    """LLM mock para testar o fluxo principal sem API."""

    def __init__(self, response: str | None = None, model: str = "mock-model"):
        self._response = response or (
            "**Resumo:** [MOCK] Requisição analisada com sucesso (provider mock).\n"
            "**Linha do tempo:** Eventos simulados.\n"
            "**Causa raiz:** N/A (dados mock).\n"
            "**Evidências:** Logs mock utilizados para validar o pipeline.\n"
            "**Recomendações:** Executar com fonte e LLM reais para análise real."
        )
        self._model = model

    @property
    def name(self) -> str:
        return "mock"

    def analyze(
        self,
        system_prompt: str,
        user_content: str,
        *,
        max_tokens: int = 4096,
        temperature: float = 0.2,
    ) -> LLMResponse:
        return LLMResponse(
            content=self._response,
            model=self._model,
            finish_reason="stop",
            usage={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
        )
