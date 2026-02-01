"""
Factory para obter o provedor de fonte de logs.
Permite registrar provedores customizados.
"""

from .base import LogSourceProvider

_REGISTRY: dict[str, type[LogSourceProvider]] = {}


def register_log_source(name: str, provider_class: type[LogSourceProvider]) -> None:
    """Registra um provedor para uso via get_log_source(name)."""
    _REGISTRY[name] = provider_class


def get_log_source(name: str, **kwargs) -> LogSourceProvider:
    """
    Retorna uma instância do provedor pelo nome.

    Args:
        name: 'cloudwatch', 'datadog' ou nome de provedor registrado.
        **kwargs: Argumentos repassados ao construtor do provedor.

    Raises:
        ValueError: Se o nome não for reconhecido.
    """
    from .cloudwatch_provider import CloudWatchLogSource
    from .datadog_provider import DatadogLogSource
    from .mock_provider import MockLogSource

    builtin: dict[str, type[LogSourceProvider]] = {
        "cloudwatch": CloudWatchLogSource,
        "datadog": DatadogLogSource,
        "mock": MockLogSource,
    }
    cls = _REGISTRY.get(name) or builtin.get(name)
    if cls is None:
        raise ValueError(
            f"Fonte de logs desconhecida: {name}. "
            f"Disponíveis: {list(builtin.keys()) + list(_REGISTRY.keys())}"
        )
    return cls(**kwargs)
