# Analise CloudWatch

Script Python que, a partir de um **correlationId**, consulta uma **fonte de logs** (AWS CloudWatch, Datadog ou outro provider) em um intervalo de tempo e envia os resultados para uma **LLM** para análise de troubleshooting. Tanto a fonte de logs quanto a LLM são abstraídas: CloudWatch e Datadog vêm como providers de exemplo; qualquer outra fonte pode ser plugada implementando a interface.

## Requisitos

- Python 3.11+
- Credenciais AWS configuradas (perfil ou variáveis de ambiente)
- Chave de API da LLM que for usar (ex.: `OPENAI_API_KEY` ou `ANTHROPIC_API_KEY`)

## Instalação

```bash
pip install -r requirements.txt
```

Opcional: instale só o provedor de LLM que for usar:

```bash
pip install boto3 openai        # para OpenAI
pip install boto3 anthropic    # para Anthropic
```

## Uso

### Via módulo (recomendado)

```bash
python -m src <correlation_id> <log_group1> [log_group2 ...] --minutes-ago 60 --llm openai
```

Ou com **perfil** (log groups definidos em `config.json`):

```bash
python -m src <correlation_id> --profile api --minutes-ago 60
```

### Perfis (config.json)

Em cenários em que só determinados log groups importam, use **perfis** no `config.json` na raiz do projeto (ou em outro caminho com `--config` / `ANALISE_CLOUDWATCH_CONFIG`).

Exemplo de `config.json`:

```json
{
  "profiles": {
    "api": {
      "log_groups": ["/app/api", "/aws/lambda/api-handler"],
      "description": "API REST e Lambda handler"
    },
    "worker": {
      "log_groups": ["/app/worker", "/aws/lambda/processor"],
      "description": "Workers e processadores"
    }
  }
}
```

Cada perfil pode definir os campos abaixo. Os argumentos da CLI têm prioridade sobre o perfil. O `config.json.example` traz todos os atributos em cada perfil para referência.

| Atributo | Tipo | Uso |
|----------|------|-----|
| `description` | string | Texto de ajuda do perfil |
| `log_source` | string | `"cloudwatch"`, `"datadog"` ou `"mock"` (default: `cloudwatch`) |
| `log_groups` | array | Lista de log groups (obrigatório para CloudWatch) |
| `source_options` | object ou null | Opções do provider (ex.: Datadog: `attribute_name`, `limit`, `indexes`) |
| `aws_region` | string ou null | Região AWS |
| `aws_profile` | string ou null | Perfil AWS |
| `llm` | string ou null | Provedor da LLM: `openai`, `anthropic`, `mock` |
| `llm_model` | string ou null | Modelo da LLM (ex.: `gpt-4o`, `claude-3-5-sonnet-20241022`) |
| `json_logs` | boolean ou null | Logs em JSON (CloudWatch); default `true` |
| `limit_per_group` | number ou null | Limite de eventos por log group; default `500` |
| `highlight_errors` | boolean ou null | Destacar linhas de erro com `[ERRO]`; default `true` |
| `error_patterns` | array ou null | Padrões (substrings ou `regex:...`) que marcam erro nos logs |

**Destaque de erros nos logs:** por padrão, linhas que contêm indicadores de erro (ex.: `ERROR`, `Exception`, `500`, `failed`) são prefixadas com `[ERRO] ` antes de enviar à LLM, para a análise priorizar essas ocorrências. Use `highlight_errors: false` no perfil ou `--no-highlight-errors` na CLI para desativar. Use `error_patterns` no perfil para listar substrings (ou itens `regex:...`) que marcam erro.

**Listar perfis disponíveis:**

```bash
python -m src --list-profiles
```

**Usar um perfil:**

```bash
python -m src "req-123" --profile api --minutes-ago 60
```

### Exemplos

**Últimos 60 minutos, um log group, OpenAI:**

```bash
python -m src "abc-123-xzy" /aws/lambda/minha-funcao --minutes-ago 60 --llm openai
```

**Intervalo explícito (ISO), vários log groups, Anthropic:**

```bash
python -m src "req-456" /app/api /app/worker /aws/lambda/processor \
  --start "2025-01-31T10:00:00Z" --end "2025-01-31T11:00:00Z" \
  --llm anthropic --llm-model claude-3-5-sonnet-20241022
```

**Com perfil e região AWS:**

```bash
python -m src "req-789" /app/logs --minutes-ago 30 \
  --aws-profile default --aws-region us-east-1 --llm openai
```

**Logs não-JSON (busca textual por correlationId):**

```bash
python -m src "id-xyz" /app/legacy --minutes-ago 120 --no-json-logs --llm openai
```

**Usando perfil do config.json:**

```bash
python -m src "req-abc" --profile api --minutes-ago 30
```

### Variáveis de ambiente

| Variável           | Uso                          |
|--------------------|------------------------------|
| `OPENAI_API_KEY`   | Provedor OpenAI              |
| `ANTHROPIC_API_KEY`| Provedor Anthropic           |
| `AWS_PROFILE`      | Perfil AWS (alternativa a `--aws-profile`) |
| `AWS_DEFAULT_REGION` | Região AWS (alternativa a `--aws-region`) |

## Fonte de logs (providers)

A fonte de logs é plugável. Por padrão usa **CloudWatch**; com `--source datadog` (ou `log_source` no perfil) usa **Datadog**.

- **CloudWatch**: exige `log_groups` no perfil ou na CLI. Opções: `json_logs`, `limit_per_group`, `aws_profile`, `aws_region`.
- **Datadog**: usa API de logs com filtro por atributo (ex.: `@correlation_id:value`). Defina `DD_API_KEY` e `DD_APP_KEY` no ambiente. No perfil use `log_source: "datadog"` e opcionalmente `source_options`: `attribute_name` (default `correlation_id`), `limit`, `indexes`.

Para adicionar outro provider (ex.: Elasticsearch), implemente `LogSourceProvider` em `src/log_sources/` e registre com `register_log_source("nome", Classe)`.

## Estrutura do projeto

```
analise-cloudwatch/
├── config.json             # Perfis de análise (log_source, log_groups, etc.)
├── config.json.example     # Exemplo com cloudwatch e datadog
├── src/
│   ├── __init__.py
│   ├── analyze.py          # CLI e orquestrador
│   ├── config.py           # Carrega perfis de config.json
│   ├── log_highlighter.py  # Destaca linhas de erro com [ERRO] nos logs
│   ├── log_sources/        # Providers de fonte de logs
│   │   ├── base.py         # Interface LogSourceProvider
│   │   ├── cloudwatch_client.py   # Cliente AWS CloudWatch
│   │   ├── cloudwatch_provider.py
│   │   ├── datadog_provider.py
│   │   └── factory.py
│   ├── prompts.py          # Prompts de troubleshooting
│   └── llm/
│       ├── __init__.py
│       ├── base.py         # Interface abstrata LLMProvider
│       ├── openai_provider.py
│       ├── anthropic_provider.py
│       └── factory.py     # get_provider / register_provider
├── run.py
├── requirements.txt
└── README.md
```

## Usar outra LLM

1. Crie um módulo em `src/llm/` (ex.: `meu_provider.py`).
2. Implemente a interface `LLMProvider` (método `analyze` e propriedade `name`).
3. Registre no factory:

```python
from src.llm import register_provider
from src.llm.meu_provider import MeuProvider

register_provider("meu", MeuProvider)
```

4. Use com `--llm meu` (e parâmetros adicionais via código ou env).

## Formato dos logs no CloudWatch

Para **logs em JSON** com campo `correlationId`, o script usa o filtro:

`{ $.correlationId = "seu-correlation-id" }`

Se os logs não forem JSON, use `--no-json-logs` para buscar o valor do correlationId como texto em qualquer lugar da mensagem.
