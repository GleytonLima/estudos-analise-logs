"""
Carrega perfis de análise a partir de config.json.
Cada perfil define quais log groups consultar (e opcionalmente outros defaults).
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class AnalysisProfile:
    """Perfil de análise: fonte de logs, log groups (ou options) e opcionais aplicados por cenário."""

    name: str
    log_groups: list[str]
    log_source: str = "cloudwatch"
    source_options: dict | None = None
    description: str | None = None
    aws_region: str | None = None
    aws_profile: str | None = None
    llm: str | None = None
    llm_model: str | None = None
    json_logs: bool | None = None
    limit_per_group: int | None = None
    highlight_errors: bool | None = None
    error_patterns: list[str] | None = None


def _find_config_path() -> Path | None:
    """Procura config.json no diretório atual ou no diretório do projeto."""
    env_path = os.environ.get("ANALISE_CLOUDWATCH_CONFIG")
    if env_path:
        p = Path(env_path)
        if p.is_file():
            return p
        if p.is_dir():
            candidate = p / "config.json"
            if candidate.is_file():
                return candidate
        return None
    cwd = Path.cwd()
    for directory in [cwd, cwd.parent]:
        candidate = directory / "config.json"
        if candidate.is_file():
            return candidate
    return None


def load_config(config_path: Path | None = None) -> dict:
    """
    Carrega o arquivo config.json.
    Se config_path for None, usa _find_config_path().
    """
    path = config_path or _find_config_path()
    if not path or not path.is_file():
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def get_profile(profile_name: str, config_path: Path | None = None) -> AnalysisProfile:
    """
    Retorna o perfil pelo nome.
    Raises:
        ValueError: Se o perfil não existir ou não tiver log_groups.
    """
    config = load_config(config_path)
    profiles = config.get("profiles") or {}
    if profile_name not in profiles:
        available = ", ".join(sorted(profiles.keys())) or "(nenhum definido)"
        raise ValueError(
            f"Perfil '{profile_name}' não encontrado em config.json. "
            f"Perfis disponíveis: {available}"
        )
    raw = profiles[profile_name]
    if not isinstance(raw, dict):
        raise ValueError(f"Perfil '{profile_name}' deve ser um objeto com 'log_groups'.")
    log_groups_raw = raw.get("log_groups")
    if log_groups_raw is None or not isinstance(log_groups_raw, list):
        raise ValueError(f"Perfil '{profile_name}' deve ter 'log_groups' (lista).")
    log_groups = [str(g).strip() for g in log_groups_raw if g]
    log_source = (raw.get("log_source") or "cloudwatch").strip().lower()
    if not log_groups and log_source == "cloudwatch":
        raise ValueError(f"Perfil '{profile_name}' tem 'log_groups' vazia (obrigatório para cloudwatch).")
    source_options = raw.get("source_options")
    if source_options is not None and not isinstance(source_options, dict):
        source_options = None
    error_patterns = raw.get("error_patterns")
    if error_patterns is not None and not isinstance(error_patterns, list):
        error_patterns = None
    if error_patterns is not None:
        error_patterns = [str(p).strip() for p in error_patterns if p]

    highlight_errors = raw.get("highlight_errors")
    if highlight_errors is not None and not isinstance(highlight_errors, bool):
        highlight_errors = None

    return AnalysisProfile(
        name=profile_name,
        log_groups=log_groups,
        log_source=log_source,
        source_options=source_options,
        description=raw.get("description"),
        aws_region=raw.get("aws_region"),
        aws_profile=raw.get("aws_profile"),
        llm=raw.get("llm"),
        llm_model=raw.get("llm_model"),
        json_logs=raw.get("json_logs") if "json_logs" in raw else None,
        limit_per_group=raw.get("limit_per_group"),
        highlight_errors=highlight_errors,
        error_patterns=error_patterns if error_patterns else None,
    )


def list_profiles(config_path: Path | None = None) -> dict[str, AnalysisProfile]:
    """Retorna todos os perfis carregados do config (nome -> AnalysisProfile)."""
    config = load_config(config_path)
    profiles = config.get("profiles") or {}
    result = {}
    for name in profiles:
        try:
            result[name] = get_profile(name, config_path)
        except ValueError:
            continue
    return result
