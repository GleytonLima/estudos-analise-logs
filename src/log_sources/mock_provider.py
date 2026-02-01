"""
Provedor mock de fonte de logs para testes.
Retorna texto de log fixo sem chamar CloudWatch/Datadog.
"""

from .base import LogSourceProvider


class MockLogSource(LogSourceProvider):
    """Fonte de logs mock para testar o fluxo principal sem AWS/Datadog."""

    def __init__(self, logs_text: str | None = None):
        self._logs_text = logs_text or (
            "--- Log Group: mock/app ---\n"
            "[2025-01-31T12:00:00.000Z] stream-1\n"
            '{"level":"INFO","correlationId":"%s","message":"Request received"}\n'
            "[2025-01-31T12:00:01.000Z] stream-1\n"
            '{"level":"ERROR","correlationId":"%s","message":"Something failed"}\n'
            "[2025-01-31T12:00:02.000Z] stream-1\n"
            '{"level":"INFO","correlationId":"%s","message":"Response sent"}'
        )

    @property
    def name(self) -> str:
        return "mock"

    def fetch_logs_text(
        self,
        correlation_id: str,
        start_time_ms: int,
        end_time_ms: int,
        options: dict,
    ) -> str:
        if "%s" in self._logs_text:
            return self._logs_text % (correlation_id, correlation_id, correlation_id)
        return self._logs_text
