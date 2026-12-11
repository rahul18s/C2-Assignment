# Secure Knowledge Assistant

Team-scoped RAG assistant. Application code lives in this `assistant/` folder; assessment materials (including the evaluation answer key) live in the parent directory [`C2 Level _ Assessment /`](../C2%20Level%20_%20Assessment%20/).

Employees ask policy questions; the server answers with **citations** or **`I don't know`**, enforces **team ACL from API keys only** (never from the question), and logs audits without secrets.

### OpenAI API key (optional)

You do **not** need an OpenAI account to install the project, run **`docker compose up --build`**, or pass **`pytest -m "not integration"`**. The Docker image runs `ska-index --fake-embeddings` and defaults to a fake LLM (`SKA_USE_FAKE_LLM=true`). Locally: `ska-index --fake-embeddings` and `SKA_USE_FAKE_LLM=true` in `.env` — no network calls.

Set **`OPENAI_API_KEY` in your own `.env`** only for production-like retrieval and answers (`ska-index` without `--fake-embeddings`, `SKA_USE_FAKE_LLM=false`). Each person uses their own key.

Demo API keys for team ACL (`hr_key`, `finance_key`, `general_key`) are configured via **`SKA_API_KEYS_JSON`** — see `.env.example`.

## Architecture

### System overview

```mermaid
flowchart TB
  subgraph clients [Clients]
    MCP[MCP client e.g. Claude Desktop]
    HTTP[Company app POST /ask]
    CLI[ska-ask CLI]
  end

  subgraph ska [Secure Knowledge Assistant]
    Auth[API key to team resolve_team]
    MCPtools[MCP: search_knowledge list_sources get_document_section]
    API[FastAPI ska-api]
    Agent[LangGraph agent retrieve grade rewrite once generate or refuse]
    KS[KnowledgeService]
    Retriever[Embed query team filter vector search rerank]
    ACL[Python ACL policy before doc text]
    Audit[JSONL audit team query outcome]
  end

  subgraph data [Data on disk]
    Corpus[(data/corpus 12 markdown docs)]
    Index[(Chroma index + manifest)]
    Logs[(data/logs/audit.jsonl)]
  end

  MCP --> MCPtools
  HTTP --> API
  CLI --> Agent
  API --> Auth
  MCPtools --> Auth
  Auth --> KS
  API --> Agent
  Agent --> KS
  KS --> Retriever
  KS --> ACL
  Retriever --> Index
  ACL --> Corpus
  Agent --> Audit
  API --> Audit
  Audit --> Logs
  Corpus --> Index
```

### LangGraph agent (`POST /ask` and `ska-ask`)

```mermaid
flowchart LR
  START((start)) --> retrieve[retrieve top chunks]
  retrieve --> grade{relevance grade}
  grade -->|above threshold| generate[generate with citations]
  grade -->|below once| rewrite[rewrite query once]
  grade -->|still weak| refuse[refuse I don't know]
  rewrite --> retrieve
  generate --> END((end))
  refuse --> END
```

**Security boundaries:** team is resolved once from `api_key`; Chroma queries include a metadata team filter; `get_document_section` returns the same **404** for missing and forbidden docs; revoked keys return **401**.

## Quick start

```bash
cd assistant
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
# OPENAI_API_KEY can stay empty — see "OpenAI API key (optional)" above

docker compose up --build

curl -s http://127.0.0.1:6565/health
curl -s -X POST http://127.0.0.1:6565/ask \
  -H "X-API-Key: hr_key" \
  -H "Content-Type: application/json" \
  -d '{"question":"How many days of annual leave do employees get?"}'
```

| Entry point | Command |
| --- | --- |
| HTTP API | `ska-api --port 6565` |
| CLI agent | `ska-ask --key hr_key "…"` |
| MCP (stdio) | `ska-mcp` — see MCP configuration below |
| Build index | `ska-index` (`ska-index --granularity subsection` for finer handbook chunks) |
| Evaluation | `ska-eval full` → `reports/evaluation.md` |

## MCP configuration (stdio)

Add to your MCP client config (adjust the path to your virtualenv):

```json
{
  "mcpServers": {
    "secure-knowledge-assistant": {
      "command": "/path/to/assistant/.venv/bin/ska-mcp",
      "args": []
    }
  }
}
```

Each tool expects `api_key` (e.g. `hr_key`). Team is never taken from the natural-language query.

Optional HTTP transport: `ska-mcp --transport streamable-http --port 8000`.

## Evaluation reports

| Report | Contents |
| --- | --- |
| [`reports/evaluation.md`](reports/evaluation.md) | Retrieval hit@5, agent answer/refusal vs answer key |
| [`reports/chunking_experiment.md`](reports/chunking_experiment.md) | `##` section vs `###` subsection chunking on handbook questions |

The answer key [`test_questions_all.md`](../C2%20Level%20_%20Assessment%20/test_questions_all.md) is **never** indexed — see `ska.paths.ANSWER_KEY_PATH`.

Regenerate reports (offline smoke):

```bash
cd assistant
source .venv/bin/activate
pip install -e ".[dev]"
python scripts/verify_phase7.py
```

With OpenAI (`ska-index` + `OPENAI_API_KEY`):

```bash
ska-eval full
ska-eval attacks --base-url http://127.0.0.1:6565   # with ska-api running
```

## Development and tests

```bash
cd assistant
source .venv/bin/activate
pip install -e ".[dev]"

pytest tests/ -v -m "not integration"
```

Build a local index without OpenAI:

```bash
ska-index --fake-embeddings
```

Do not commit `.env`, `data/index/`, `data/logs/`, or local virtualenvs — see `.gitignore`.