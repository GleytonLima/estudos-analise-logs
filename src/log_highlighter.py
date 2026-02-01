"""
Destaca ocorrências de erros nos logs antes de enviar à LLM.
Linhas que batem com os padrões recebem um prefixo [ERRO] para facilitar a análise.
"""

import re
from typing import Sequence

# Padrões padrão: substrings que indicam erro (busca case-insensitive)
DEFAULT_ERROR_PATTERNS = [
    "ERROR",
    "Exception",
    "Traceback",
    "FATAL",
    "Error:",
    "failed",
    "panic",
    "Fatal",
    " 500 ",
    " 502 ",
    " 503 ",
    " 504 ",
    "Internal Server Error",
    "NullPointerException",
    "OutOfMemoryError",
    "TimeoutError",
    "Connection refused",
    "ECONNREFUSED",
    "ETIMEDOUT",
]


def highlight_errors_in_logs(
    logs_text: str,
    patterns: Sequence[str] | None = None,
    marker: str = "[ERRO] ",
    case_sensitive: bool = False,
) -> str:
    """
    Prefixa com marker as linhas que contêm algum dos padrões de erro.

    Args:
        logs_text: Texto dos logs (uma ou mais linhas).
        patterns: Lista de substrings ou regex (string começando com "regex:").
                  Se None, usa DEFAULT_ERROR_PATTERNS.
        marker: Prefixo para linhas que indicam erro (default: "[ERRO] ").
        case_sensitive: Se False, a busca por substring é case-insensitive.

    Returns:
        Mesmo texto com linhas de erro prefixadas por marker.
    """
    if not logs_text.strip():
        return logs_text
    use_patterns = list(patterns) if patterns else DEFAULT_ERROR_PATTERNS
    compiled_regexes: list[tuple[bool, re.Pattern[str] | None, str]] = []
    for p in use_patterns:
        p = p.strip()
        if not p:
            continue
        if p.lower().startswith("regex:"):
            try:
                compiled_regexes.append((True, re.compile(p[6:].strip()), p))
            except re.error:
                compiled_regexes.append((False, None, p))
        else:
            compiled_regexes.append((False, None, p))

    lines = logs_text.split("\n")
    result: list[str] = []
    for line in lines:
        is_error = False
        text_to_match = line if case_sensitive else line.lower()
        for is_regex, regex, raw in compiled_regexes:
            if is_regex and regex:
                if regex.search(line):
                    is_error = True
                    break
            else:
                needle = raw if case_sensitive else raw.lower()
                if needle in text_to_match:
                    is_error = True
                    break
        result.append((marker + line) if is_error else line)
    return "\n".join(result)
