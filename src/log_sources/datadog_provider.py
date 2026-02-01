"""
Provedor de logs: Datadog (exemplo).
Consulta logs via Logs API com filtro por atributo (ex.: @correlation_id:value).
Requer DD_API_KEY e DD_APP_KEY no ambiente (ou em options).

Nota: O endpoint e o corpo da requisição seguem a documentação do Datadog.
Se a API mudar, ajuste url/body neste módulo ou use o SDK oficial (datadog-api-client).
"""

import os
from datetime import datetime
from typing import Any

from .base import LogSourceProvider


class DatadogLogSource(LogSourceProvider):
    """
    Fonte de logs: Datadog Logs.
    Usa attribute_name (ex.: correlation_id), indexes (opcional), limit em options.
    """

    def __init__(
        self,
        api_key: str | None = None,
        app_key: str | None = None,
        base_url: str = "https://api.datadoghq.com",
    ):
        self._api_key = api_key or os.environ.get("DD_API_KEY")
        self._app_key = app_key or os.environ.get("DD_APP_KEY")
        self._base_url = base_url.rstrip("/")

    @property
    def name(self) -> str:
        return "datadog"

    def fetch_logs_text(
        self,
        correlation_id: str,
        start_time_ms: int,
        end_time_ms: int,
        options: dict,
    ) -> str:
        api_key = options.get("api_key") or self._api_key
        app_key = options.get("app_key") or self._app_key
        if not api_key or not app_key:
            raise ValueError(
                "Datadog provider exige DD_API_KEY e DD_APP_KEY no ambiente ou em options do perfil."
            )
        attribute = options.get("attribute_name", "correlation_id")
        limit = options.get("limit", 500)
        indexes = options.get("indexes")  # lista de index names ou None = todos

        # Query: @attribute:value (Datadog search syntax)
        filter_query = f"@{attribute}:{correlation_id}"
        # Time: API usa segundos
        time_from = start_time_ms // 1000
        time_to = end_time_ms // 1000

        try:
            import urllib.request
            import json as json_mod
        except ImportError:
            raise ImportError("urllib e json são da stdlib") from None

        url = f"{self._base_url}/api/v2/logs/events/list"
        body: dict[str, Any] = {
            "filter": {
                "query": filter_query,
                "from": datetime.utcfromtimestamp(time_from).isoformat() + "Z",
                "to": datetime.utcfromtimestamp(time_to).isoformat() + "Z",
            },
            "sort": "timestamp",
            "page": {"limit": min(limit, 1000)},
        }
        if indexes:
            body["filter"]["indexes"] = indexes

        data = json_mod.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "DD-API-KEY": api_key,
                "DD-APPLICATION-KEY": app_key,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                out = json_mod.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            msg = e.read().decode() if e.fp else str(e)
            raise RuntimeError(f"Datadog API error ({e.code}): {msg}") from e
        except OSError as e:
            raise RuntimeError(f"Erro ao chamar Datadog: {e}") from e

        events = out.get("data", []) or []
        if not events:
            return ""

        lines = []
        current_service = None
        for ev in events:
            attrs = ev.get("attributes", {})
            ts = attrs.get("timestamp") or ""
            service = attrs.get("service", {}).get("name") or "unknown"
            message = attrs.get("message") or str(attrs)
            if isinstance(message, dict):
                import json as json_mod2
                message = json_mod2.dumps(message)
            if service != current_service:
                current_service = service
                lines.append(f"\n--- Service: {service} ---")
            lines.append(f"[{ts}] {message}")
        return (lines[0].lstrip() if lines else "") + "\n".join(lines[1:] if lines else [])
