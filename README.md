# NEXUS

NEXUS is a local-first personal AI operating system. This repository contains its
Phase 1 backend: a FastAPI service, configurable chat model, SQLite conversation
history, and a small registry of safe tools. It runs in mock mode by default and
does not require a GPU or a hosted API key.

## Requirements

- Python 3.12 or newer
- Ollama for local inference (optional), or credentials for an OpenAI-compatible
  service (optional)

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload
```

The service listens on `http://127.0.0.1:8000`; interactive API documentation
is available at `/docs`. The default `mock` provider is deterministic and is
useful for trying the API without network access or credentials.

## Configuration

NEXUS reads configuration from environment variables. Copy `.env.example` to
`.env` and export its values in your shell (or load them with your preferred
environment-file tool); `.env` is intentionally not loaded implicitly.

| Variable | Description | Default |
| --- | --- | --- |
| `NEXUS_LLM_PROVIDER` | `mock`, `ollama`, or `openai` | `mock` |
| `NEXUS_LLM_BASE_URL` | Provider base URL; Ollama and OpenAI-compatible defaults are provided | Provider default |
| `NEXUS_LLM_MODEL` | Model name | `llama3.2` (Ollama), `gpt-4o-mini` (OpenAI-compatible) |
| `NEXUS_LLM_API_KEY` | Optional API key for an OpenAI-compatible provider | Unset |
| `NEXUS_DATABASE_PATH` | SQLite database file | `./nexus.db` |
| `NEXUS_WORKSPACE` | Root directory available to read-only file tools | `.` |
| `NEXUS_REQUEST_TIMEOUT` | Provider request timeout in seconds (1–300) | `30` |

For Ollama, start its local service and set `NEXUS_LLM_PROVIDER=ollama`. For an
OpenAI-compatible endpoint, set `NEXUS_LLM_PROVIDER=openai`, configure
`NEXUS_LLM_BASE_URL` if needed, and supply credentials through the environment.
API keys are never stored in source code or logged.

## API

- `GET /health` — service health
- `POST /api/conversations` — send a message; optionally pass an existing
  `conversation_id` to continue a conversation
- `GET /api/conversations/{conversation_id}` — retrieve persisted messages
- `GET /api/tools` — list registered tools
- `POST /api/tools/{name}` — execute a registered tool with
  `{"arguments": {...}}`

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/conversations \
  -H 'Content-Type: application/json' \
  -d '{"message":"What is 6 * 7?"}'

curl -X POST http://127.0.0.1:8000/api/tools/calculator \
  -H 'Content-Type: application/json' \
  -d '{"arguments":{"expression":"6 * 7"}}'
```

The initial tools are a basic arithmetic calculator, workspace inspection,
directory listing, and UTF-8 text-file reading. File tools resolve paths and
restrict access to the configured workspace. Shell execution and destructive
operations are not available.

## Development and tests

```bash
python -m pip install -r requirements-dev.txt
pytest
```

The test suite uses temporary SQLite databases and workspaces.

## Architecture and scope

- `api/` exposes the REST interface and validates requests with Pydantic.
- `core/` contains validated settings, the provider abstraction, and conversation
  orchestration.
- `memory/` stores conversation turns in SQLite.
- `tools/` contains the extensible registry and safe initial tools.
- `security/` configures structured JSON logging.
- `tests/` covers the service, persistence, and tool safety.

Voice, desktop automation, and MCP/browser integrations are future extensions;
they are not implemented or exposed as working features in this phase.
