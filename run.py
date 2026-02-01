#!/usr/bin/env python3
"""
Ponto de entrada: analisa logs CloudWatch por correlationId com LLM.
Uso: python run.py <correlation_id> <log_group1> [log_group2 ...] --minutes-ago 60 --llm openai
"""

from src.analyze import main

if __name__ == "__main__":
    raise SystemExit(main())
