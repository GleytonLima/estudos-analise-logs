"""
Orquestrador: busca logs no CloudWatch por correlationId e envia para LLM para análise.
"""

import argparse
import sys
from datetime import datetime, timezone, timedelta

from pathlib import Path

from .config import get_profile, list_profiles
from .log_highlighter import highlight_errors_in_logs
from .log_sources import get_log_source
from .prompts import SYSTEM_PROMPT_TROUBLESHOOTING, build_user_prompt
from .llm import get_provider


def parse_time_to_ms(value: str) -> int:
    """Converte string de tempo para epoch em milissegundos."""
    value = value.strip()
    if value.isdigit():
        sec = int(value)
        return sec * 1000 if sec < 1e12 else sec  # se já for ms, mantém
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(dt.timestamp() * 1000)
    except ValueError:
        raise ValueError(
            f"Tempo inválido: {value}. Use epoch (segundos/ms) ou ISO (ex: 2025-01-31T12:00:00Z)."
        ) from None


def run(
    correlation_id: str,
    log_groups: list[str],
    start_time_ms: int,
    end_time_ms: int,
    log_source: str = "cloudwatch",
    source_options: dict | None = None,
    llm_provider: str = "openai",
    llm_model: str | None = None,
    aws_profile: str | None = None,
    aws_region: str | None = None,
    json_logs: bool = True,
    limit_per_group: int = 500,
    max_tokens: int = 4096,
    temperature: float = 0.2,
    highlight_errors: bool = True,
    error_patterns: list[str] | None = None,
) -> str:
    """
    Busca logs por correlationId na fonte configurada e retorna a análise da LLM.
    """
    if log_source == "cloudwatch":
        options = {
            "log_groups": log_groups,
            "json_logs": json_logs,
            "limit_per_group": limit_per_group,
            "aws_profile": aws_profile,
            "aws_region": aws_region,
        }
        source = get_log_source("cloudwatch", aws_profile=aws_profile, aws_region=aws_region)
    else:
        options = dict(source_options or {})
        if log_groups:
            options.setdefault("indexes", log_groups)
        options.setdefault("limit", limit_per_group)
        source = get_log_source(log_source)
    logs_text = source.fetch_logs_text(
        correlation_id=correlation_id,
        start_time_ms=start_time_ms,
        end_time_ms=end_time_ms,
        options=options,
    )
    if not logs_text.strip():
        return (
            "Nenhum evento encontrado para o correlationId informado no intervalo e log groups indicados. "
            "Verifique o ID, o intervalo de tempo e os nomes dos log groups."
        )
    if highlight_errors:
        logs_text = highlight_errors_in_logs(logs_text, patterns=error_patterns)
    provider_kwargs = {}
    if llm_model:
        provider_kwargs["model"] = llm_model
    provider = get_provider(llm_provider, **provider_kwargs)
    user_prompt = build_user_prompt(correlation_id, logs_text)
    response = provider.analyze(
        system_prompt=SYSTEM_PROMPT_TROUBLESHOOTING,
        user_content=user_prompt,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return response.content


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Analisa logs CloudWatch por correlationId com LLM para troubleshooting."
    )
    parser.add_argument(
        "correlation_id",
        nargs="?",
        default=None,
        help="ID de correlação da requisição a analisar (obrigatório exceto com --list-profiles).",
    )
    parser.add_argument(
        "log_groups",
        nargs="*",
        default=None,
        help="Nomes dos log groups (opcional se usar --profile). Ex: /aws/lambda/my-fn /app/api.",
    )
    parser.add_argument(
        "--profile",
        "-p",
        metavar="NAME",
        help="Nome do perfil em config.json (define log_groups e opcionalmente region, llm, etc.).",
    )
    parser.add_argument(
        "--config",
        "-c",
        metavar="PATH",
        type=Path,
        help="Caminho do config.json (default: procura no diretório atual ou ANALISE_CLOUDWATCH_CONFIG).",
    )
    parser.add_argument(
        "--source",
        "-s",
        choices=["cloudwatch", "datadog", "mock"],
        default="cloudwatch",
        help="Fonte dos logs: cloudwatch, datadog ou mock (default: cloudwatch).",
    )
    parser.add_argument(
        "--list-profiles",
        action="store_true",
        help="Lista os perfis definidos em config.json e encerra.",
    )
    group = parser.add_mutually_exclusive_group(required=False)
    group.add_argument(
        "--start",
        "--start-time",
        "--from",
        dest="start_time",
        metavar="TIME",
        help="Período absoluto (de): início do intervalo. Epoch (s/ms) ou ISO (ex: 2025-01-31T10:00:00Z). Use com --end/--to.",
    )
    group.add_argument(
        "--minutes-ago",
        type=int,
        metavar="N",
        help="Período relativo: últimos N minutos até agora.",
    )
    parser.add_argument(
        "--end",
        "--end-time",
        "--to",
        dest="end_time",
        metavar="TIME",
        default=None,
        help="Período absoluto (até): fim do intervalo. Obrigatório com --start/--from; ignorado com --minutes-ago.",
    )
    parser.add_argument(
        "--llm",
        choices=["openai", "anthropic", "mock"],
        default="openai",
        help="Provedor da LLM (default: openai). Use 'mock' para testar sem API.",
    )
    parser.add_argument(
        "--llm-model",
        help="Modelo da LLM (ex: gpt-4o, claude-3-5-sonnet-20241022). Usa default do provedor se omitido.",
    )
    parser.add_argument(
        "--aws-profile",
        help="Perfil AWS para credenciais.",
    )
    parser.add_argument(
        "--aws-region",
        help="Região AWS (ex: us-east-1).",
    )
    parser.add_argument(
        "--no-json-logs",
        action="store_true",
        help="Logs não são JSON; usar busca textual por correlationId.",
    )
    parser.add_argument(
        "--no-highlight-errors",
        action="store_true",
        help="Não destacar linhas de erro com [ERRO] nos logs enviados à LLM.",
    )
    parser.add_argument(
        "--limit-per-group",
        type=int,
        default=500,
        help="Máximo de eventos por log group (default: 500).",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=4096,
        help="Máximo de tokens na resposta da LLM (default: 4096).",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.2,
        help="Temperatura da LLM (default: 0.2).",
    )
    args = parser.parse_args()

    if args.list_profiles:
        config_path = args.config
        try:
            profiles = list_profiles(config_path)
        except Exception as e:
            print(f"Erro ao carregar config: {e}", file=sys.stderr)
            return 1
        if not profiles:
            print("Nenhum perfil encontrado (config.json vazio ou inexistente).", file=sys.stderr)
            return 0
        for name, profile in sorted(profiles.items()):
            desc = f"  — {profile.description}" if profile.description else ""
            print(f"{name} (source: {profile.log_source}){desc}")
            for lg in profile.log_groups:
                print(f"    {lg}")
        return 0

    if not args.correlation_id:
        print("Erro: informe o correlation_id (ou use --list-profiles para listar perfis).", file=sys.stderr)
        return 1
    if not (args.minutes_ago is not None or args.start_time is not None):
        print("Erro: informe o período: --minutes-ago N (relativo) ou --start/--from e --end/--to (absoluto).", file=sys.stderr)
        return 1

    # Resolver log_groups: por perfil ou por argumentos
    if args.profile:
        try:
            profile = get_profile(args.profile, args.config)
        except ValueError as e:
            print(f"Erro: {e}", file=sys.stderr)
            return 1
        log_groups = profile.log_groups
        aws_profile = args.aws_profile or profile.aws_profile
        aws_region = args.aws_region or profile.aws_region
        llm_provider = args.llm if args.llm != "openai" else (profile.llm or "openai")
        llm_model = args.llm_model or profile.llm_model
        log_source = profile.log_source or args.source
        source_options = profile.source_options
        json_logs = False if args.no_json_logs else (profile.json_logs if profile.json_logs is not None else True)
        limit_per_group = args.limit_per_group if args.limit_per_group != 500 else (profile.limit_per_group or 500)
        highlight_errors = not args.no_highlight_errors and (profile.highlight_errors if profile.highlight_errors is not None else True)
        error_patterns = profile.error_patterns
        log_source = profile.log_source
        source_options = profile.source_options
    else:
        if not args.log_groups:
            print(
                "Erro: informe os log groups como argumentos ou use --profile com um perfil de config.json.",
                file=sys.stderr,
            )
            return 1
        log_groups = args.log_groups
        aws_profile = args.aws_profile
        aws_region = args.aws_region
        llm_provider = args.llm
        llm_model = args.llm_model
        json_logs = not args.no_json_logs
        limit_per_group = args.limit_per_group
        highlight_errors = not args.no_highlight_errors
        error_patterns = None
        log_source = args.source
        source_options = None

    if args.minutes_ago is not None:
        end_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        start_ms = end_ms - args.minutes_ago * 60 * 1000
    else:
        if not args.end_time:
            print("Erro: --end/--to é obrigatório quando se usa --start/--from (período absoluto).", file=sys.stderr)
            return 1
        start_ms = parse_time_to_ms(args.start_time)
        end_ms = parse_time_to_ms(args.end_time)
    if start_ms >= end_ms:
        print("Erro: início do intervalo deve ser anterior ao fim.", file=sys.stderr)
        return 1

    try:
        result = run(
            correlation_id=args.correlation_id,
            log_groups=log_groups,
            start_time_ms=start_ms,
            end_time_ms=end_ms,
            log_source=log_source,
            source_options=source_options,
            llm_provider=llm_provider,
            llm_model=llm_model,
            aws_profile=aws_profile,
            aws_region=aws_region,
            json_logs=json_logs,
            limit_per_group=limit_per_group,
            max_tokens=args.max_tokens,
            temperature=args.temperature,
            highlight_errors=highlight_errors,
            error_patterns=error_patterns,
        )
        print(result)
        return 0
    except Exception as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
