
# LLM Chat Backbone

A one-day backbone for a company chat service: reliable LLM calls, streaming,
tool use, budgeted memory and a secured, tested FastAPI backend.

## Providers

| Role                           | Provider                           | SDK                                     | Env var            |
| ------------------------------ | ---------------------------------- | --------------------------------------- | ------------------ |
| `ask_openai(prompt)`         | Groq (`openai/gpt-oss-120b`)     | `openai` (OpenAI-compatible base_url) | `GROQ_API_KEY`   |
| `ask_claude(prompt, system)` | Gemini (`gemini-3.5-flash-lite`) | `google-genai`                        | `GEMINI_API_KEY` |

`ask_claude` keeps the spec's name but uses Gemini — swap the body of
`app/llm/gemini_provider.py` for the `anthropic` SDK when a key is available.
Set `GEMINI_MODEL` to any current lite model; the name is not hard-coded.


| Task                     | Where it lives                                                                                          | Proof                                            |
| ------------------------ | ------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| 1 - SDK, streaming, cost | `app/llm/groq_provider.py`,`gemini_provider.py`,`usage.py`,`tokens.py`,`api/routes_stream.py` | `demo_sdk`,`demo_stream`,`GET /usage`      |
| 2 - Retries, async       | `app/llm/retry.py`,`async_runner.py`                                                                | `tests/test_retry.py`,`demo_async`           |
| 3 - Tools, memory        | `app/tools/*`,`app/memory/conversation.py`                                                          | `tests/test_tools.py`,`tests/test_memory.py` |
| 4 - Secured API + tests | `app/security.py`,`app/errors.py`,`api/routes_sessions.py`,`tests/test_api.py`                  | 401 / 403 / 404 / 413 / 422 / 502 covered        |

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # paste GROQ_API_KEY and GEMINI_API_KEY
uvicorn app.main:app --reload --port 8000
```

## Demos

| Script                            | Shows                                        |
| --------------------------------- | -------------------------------------------- |
| `python -m scripts.demo_sdk`    | Both providers, answer + model + token usage |
| `python -m scripts.demo_stream` | TTFT streaming vs non-streaming              |
| `python -m scripts.demo_async`  | Sequential vs`gather`+`Semaphore(3)`     |
| `python -m scripts.demo_tools`  | 3 parallel tool calls incl. an error result  |
| `python -m scripts.demo_memory` | 15 turns, early fact survives summarisation  |

## Endpoints

| Method | Path                        | Auth          | Notes                      |
| ------ | --------------------------- | ------------- | -------------------------- |
| GET    | `/health`                 | public        | liveness                   |
| GET    | `/usage`                  | `x-api-key` | today's tokens + cost      |
| POST   | `/chat/stream`            | `x-api-key` | SSE streaming              |
| POST   | `/sessions`               | `x-api-key` | 201, returns`session_id` |
| POST   | `/sessions/{id}/chat`     | `x-api-key` | 404 / 413 / 502            |
| GET    | `/sessions/{id}/messages` | `x-api-key` | full stored history        |

Errors are always `{"error": {"code", "message", "details"}}`.
CORS is limited to the first two entries of `CORS_ORIGINS`.

## Reliability

`app/llm/retry.py` retries **only** 429 and 5xx with
`wait_exponential_jitter(initial=1, max=20, jitter=0.5)` and
`stop_after_attempt(5)`. 401/403/404 fail immediately. Every retry logs
`attempt N failed (429) -> wait X.XXs`.

**Exponential backoff + jitter, in 4 lines:**

1. Delay after failure *n* is `base * 2^(n-1)` → 1 s, 2 s, 4 s, 8 s.
2. Growing delays give an overloaded provider room to drain its queue.
3. Jitter (0–0.5 s random) de-synchronises clients so retries don't stampede.
4. `stop_after_attempt(5)` caps total wait at ~15 s, then a 502 is returned.

## Memory budget

System 500 tokens · history 3000 tokens · output reserve 1000 tokens.
`Conversation.build_messages()` triggers `_compact()` when history exceeds the
budget: the newest turns are kept, older turns are folded into a summary stored
in the system message so early facts (names, order ids) survive.

## Tests

**bash**

```
pytest --cov=app --cov-report=term-missing
```
