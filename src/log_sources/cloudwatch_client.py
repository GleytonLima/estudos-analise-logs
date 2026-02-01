"""
Cliente para consultar logs do AWS CloudWatch por correlationId.
Suporta múltiplos log groups e intervalo de tempo em milissegundos.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Iterator

import boto3
from botocore.exceptions import ClientError


@dataclass
class LogEvent:
    """Evento de log retornado do CloudWatch."""

    log_group: str
    log_stream: str
    timestamp: int
    message: str
    event_id: str

    @property
    def timestamp_iso(self) -> str:
        """Timestamp em formato ISO para exibição."""
        return datetime.utcfromtimestamp(self.timestamp / 1000).isoformat() + "Z"


class CloudWatchLogsClient:
    """
    Cliente para buscar eventos de log no CloudWatch por correlationId.
    """

    def __init__(self, profile: str | None = None, region: str | None = None):
        """
        Args:
            profile: Nome do perfil AWS (opcional).
            region: Região AWS (opcional; usa padrão do ambiente se não informado).
        """
        kwargs = {}
        if profile:
            kwargs["profile_name"] = profile
        if region:
            kwargs["region_name"] = region
        self._client = boto3.client("logs", **kwargs)

    def _build_filter_pattern(self, correlation_id: str, json_logs: bool = True) -> str:
        """Monta o padrão de filtro para correlationId."""
        if json_logs:
            # Logs em JSON com campo correlationId
            return f'{{ $.correlationId = "{correlation_id}" }}'
        # Busca textual (correlationId aparece em qualquer lugar da mensagem)
        return f'"{correlation_id}"'

    def fetch_events(
        self,
        correlation_id: str,
        log_group_names: list[str],
        start_time_ms: int,
        end_time_ms: int,
        json_logs: bool = True,
        limit_per_group: int | None = None,
    ) -> Iterator[LogEvent]:
        """
        Busca eventos que contenham o correlationId nos log groups indicados.

        Args:
            correlation_id: ID de correlação a buscar.
            log_group_names: Lista de nomes de log groups.
            start_time_ms: Início do intervalo (epoch em milissegundos).
            end_time_ms: Fim do intervalo (epoch em milissegundos).
            json_logs: Se True, usa filtro JSON; se False, busca textual.
            limit_per_group: Limite de eventos por log group (opcional).

        Yields:
            LogEvent para cada evento encontrado.
        """
        pattern = self._build_filter_pattern(correlation_id, json_logs=json_logs)

        for log_group in log_group_names:
            count = 0
            next_token = None
            try:
                while True:
                    params = {
                        "logGroupName": log_group,
                        "filterPattern": pattern,
                        "startTime": start_time_ms,
                        "endTime": end_time_ms,
                    }
                    if next_token:
                        params["nextToken"] = next_token
                    response = self._client.filter_log_events(**params)
                    for event in response.get("events", []):
                        yield LogEvent(
                            log_group=log_group,
                            log_stream=event.get("logStreamName", ""),
                            timestamp=event["timestamp"],
                            message=event["message"].strip(),
                            event_id=event.get("eventId", ""),
                        )
                        count += 1
                        if limit_per_group is not None and count >= limit_per_group:
                            break
                    next_token = response.get("nextToken")
                    if not next_token or (
                        limit_per_group is not None and count >= limit_per_group
                    ):
                        break
            except ClientError as e:
                raise RuntimeError(
                    f"Erro ao consultar log group '{log_group}': {e.response['Error']['Message']}"
                ) from e

    def fetch_events_as_text(
        self,
        correlation_id: str,
        log_group_names: list[str],
        start_time_ms: int,
        end_time_ms: int,
        json_logs: bool = True,
        limit_per_group: int | None = 500,
    ) -> str:
        """
        Busca eventos e retorna um único texto formatado para envio à LLM.
        Ordena por timestamp e agrupa por log group para facilitar análise.
        """
        events = list(
            self.fetch_events(
                correlation_id=correlation_id,
                log_group_names=log_group_names,
                start_time_ms=start_time_ms,
                end_time_ms=end_time_ms,
                json_logs=json_logs,
                limit_per_group=limit_per_group,
            )
        )
        events.sort(key=lambda e: (e.timestamp, e.log_group, e.log_stream))

        lines = []
        current_group = None
        for e in events:
            if e.log_group != current_group:
                current_group = e.log_group
                lines.append(f"\n--- Log Group: {e.log_group} ---")
            lines.append(f"[{e.timestamp_iso}] {e.log_stream}\n{e.message}")
        return (lines[0].lstrip() if lines else "") + "\n".join(lines[1:] if lines else [])
