"""Model client: one function that sends messages (+ tool definitions) to the LLM.

Groq exposes an OpenAI-compatible API, so the official `openai` package works with
base_url = https://api.groq.com/openai/v1. Any other OpenAI-compatible provider works too.

Клиент модели. Возвращает {"text": ..., "tool_calls": [{"id", "name", "arguments"}]}.
Любая ошибка API превращается в LLMError — агент ловит её и отвечает пользователю по-человечески.
"""
import os

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"


class LLMError(Exception):
    """The model could not be reached or returned an unusable response."""


class ModelClient:
    def __init__(self, api_key=None, model=None, base_url=None, timeout=30.0):
        from openai import OpenAI                 # импорт здесь, чтобы тесты с фальшивой моделью не требовали сеть
        key = api_key or os.environ.get("LLM_API_KEY")
        if not key:
            raise LLMError("LLM_API_KEY is not set (copy .env.example to .env and add your key)")
        self.model = model or os.environ.get("LLM_MODEL") or DEFAULT_MODEL
        self.client = OpenAI(api_key=key, base_url=base_url or os.environ.get("LLM_BASE_URL") or DEFAULT_BASE_URL,
                             timeout=timeout, max_retries=1)

    def complete(self, messages, tools=None):
        import openai
        try:
            resp = self.client.chat.completions.create(
                model=self.model, messages=messages, temperature=0.2,
                **({"tools": tools, "tool_choice": "auto"} if tools else {}))
        except openai.AuthenticationError as e:
            raise LLMError("the API key was rejected (401)") from e
        except openai.RateLimitError as e:
            raise LLMError("rate limit reached, try again in a minute") from e
        except (openai.APIConnectionError, openai.APITimeoutError) as e:
            raise LLMError("cannot reach the model API (network or timeout)") from e
        except openai.APIError as e:
            raise LLMError(f"model API error: {e}") from e
        if not resp.choices:
            raise LLMError("the model returned no choices")
        msg = resp.choices[0].message
        calls = [{"id": c.id, "name": c.function.name, "arguments": c.function.arguments or "{}"}
                 for c in (msg.tool_calls or [])]
        return {"text": msg.content or "", "tool_calls": calls}
