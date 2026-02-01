"""
Factory para obter o provedor de LLM configurado.
Permite registrar provedores customizados.
"""

from .base import LLMProvider

_REGISTRY: dict[str, type[LLMProvider]] = {}


def register_provider(name: str, provider_class: type[LLMProvider]) -> None:
    """Registra um provedor para uso via get_provider(name)."""
    _REGISTRY[name] = provider_class


def get_provider(name: str, **kwargs) -> LLMProvider:
    """
    Retorna uma instância do provedor pelo nome.

    Args:
        name: 'openai', 'anthropic' ou nome de provedor registrado.
        **kwargs: Argumentos repassados ao construtor do provedor.

    Raises:
        ValueError: Se o nome não for reconhecido.
    """
    from .openai_provider import OpenAIProvider
    from .anthropic_provider import AnthropicProvider
    from .mock_provider import MockLLMProvider

    builtin = {
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "mock": MockLLMProvider,
    }
    cls = _REGISTRY.get(name) or builtin.get(name)
    if cls is None:
        raise ValueError(
            f"Provedor desconhecido: {name}. "
            f"Disponíveis: {list(builtin.keys()) + list(_REGISTRY.keys())}"
        )
    return cls(**kwargs)
