"""
Interface abstrata para provedores de fonte de logs.
CloudWatch, Datadog ou qualquer outro backend pode ser integrado implementando esta interface.
"""

from abc import ABC, abstractmethod


class LogSourceProvider(ABC):
    """
    Provedor abstrato de fonte de logs.
    Implemente este protocolo para integrar CloudWatch, Datadog, etc.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Nome identificador do provedor (ex: 'cloudwatch', 'datadog')."""
        ...

    @abstractmethod
    def fetch_logs_text(
        self,
        correlation_id: str,
        start_time_ms: int,
        end_time_ms: int,
        options: dict,
    ) -> str:
        """
        Busca logs que contenham o correlation_id no intervalo e retorna texto formatado.

        Args:
            correlation_id: ID de correlação a buscar.
            start_time_ms: Início do intervalo (epoch em milissegundos).
            end_time_ms: Fim do intervalo (epoch em milissegundos).
            options: Opções específicas do provider (ex.: log_groups, json_logs, limit_per_group para CloudWatch).

        Returns:
            Texto dos logs formatado para envio à LLM (agrupado por origem, ordenado por tempo).
        """
        ...
