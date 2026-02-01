"""
Abstração de fonte de logs (CloudWatch, Datadog, etc.).
Cada provider implementa a interface LogSourceProvider.
"""

from .base import LogSourceProvider
from .factory import get_log_source, register_log_source

__all__ = ["LogSourceProvider", "get_log_source", "register_log_source"]
