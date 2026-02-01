"""
Provedor de logs: AWS CloudWatch.
Usa log_groups (lista), json_logs, limit_per_group, aws_profile, aws_region em options.
"""

from .base import LogSourceProvider
from .cloudwatch_client import CloudWatchLogsClient


class CloudWatchLogSource(LogSourceProvider):
    """Fonte de logs: AWS CloudWatch Logs."""

    def __init__(self, aws_profile: str | None = None, aws_region: str | None = None):
        self._profile = aws_profile
        self._region = aws_region

    @property
    def name(self) -> str:
        return "cloudwatch"

    def fetch_logs_text(
        self,
        correlation_id: str,
        start_time_ms: int,
        end_time_ms: int,
        options: dict,
    ) -> str:
        log_groups = options.get("log_groups") or []
        if not log_groups:
            raise ValueError("CloudWatch provider exige 'log_groups' em options.")
        profile = options.get("aws_profile") or self._profile
        region = options.get("aws_region") or self._region
        client = CloudWatchLogsClient(profile=profile, region=region)
        return client.fetch_events_as_text(
            correlation_id=correlation_id,
            log_group_names=log_groups,
            start_time_ms=start_time_ms,
            end_time_ms=end_time_ms,
            json_logs=options.get("json_logs", True),
            limit_per_group=options.get("limit_per_group", 500),
        )
