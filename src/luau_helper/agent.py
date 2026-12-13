"""The agent loop: User request -> LLM -> (tool selection -> tool execution -> LLM)* -> answer.

The model decides whether to call a tool and which one; the code only executes what the
model asked for, validates the arguments, logs every call and stops after MAX_TOOL_ROUNDS.

Петля агента. Модель сама решает: ответить сразу или вызвать инструмент.
Код выполняет инструмент, отдаёт результат обратно модели и повторяет — но не больше MAX_TOOL_ROUNDS раз.
"""
import json
import time
from dataclasses import dataclass, field

from . import tools as toolbox
from .llm import LLMError
from .logs import log_tool_call

MAX_TOOL_ROUNDS = 4
MAX_CALLS_PER_STEP = 3         # сколько инструментов можно вызвать за один ответ модели
MAX_INPUT_CHARS = 20_000       # длиннее — не отправляем модели вообще
MAX_HISTORY_MESSAGES = 20      # в истории держим только последние сообщения
MAX_TOOL_RESULT_CHARS = 8_000  # результат инструмента обрезаем, чтобы не раздувать контекст

SYSTEM_PROMPT = """You are Luau Helper, an assistant for Roblox developers writing Luau.
Rules:
- For facts about the Roblox engine API (classes, methods, properties, events, parameters, deprecation)
  call lookup_roblox_api and answer from its result. Never invent members that the tool did not return.
- When the user shares Luau code, call lint_luau and explain the findings it reports. Do not claim
  problems the tool did not report; you may add general advice, clearly marked as advice.
- If a tool returns ok=false, tell the user what was not found or what failed (use did_you_mean if present).
- General questions that need no lookup (concepts, how-to explanations) can be answered directly.
- Answer in the user's language (Russian or English). Keep code examples in Luau."""


@dataclass
class AgentResult:
    answer: str
    tool_calls: list = field(default_factory=list)   # [{name, arguments, ok}]
    rounds: int = 0
    stopped: str = "answered"                         # answered | tool_limit | model_error | rejected
    trace: list = field(default_factory=list)         # [{step, event, ...}] — шаги выполнения для отладки


def run_agent(user_text, model, history=None, max_rounds=MAX_TOOL_ROUNDS):
    """Answer one user message. `history` (list of prior user/assistant messages) is extended in place."""
    if not isinstance(user_text, str) or not user_text.strip():
        return AgentResult(answer="Please type a question or paste some Luau code.", stopped="answered")
    if len(user_text) > MAX_INPUT_CHARS:
        return AgentResult(answer=f"The message is too long ({len(user_text)} characters, limit {MAX_INPUT_CHARS}). "
                                  "Please send a smaller piece of code.", stopped="rejected")
    history = history if history is not None else []
    history.append({"role": "user", "content": user_text.strip()})
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history
    calls_log, trace, seen_calls = [], [], set()

    for rnd in range(max_rounds + 1):
        offer_tools = rnd < max_rounds
        try:
            # в последнем раунде инструменты не даём: модель обязана ответить по тому, что уже собрано
            reply = model.complete(messages, toolbox.schemas() if offer_tools else None)
            if not isinstance(reply, dict) or "tool_calls" not in reply or "text" not in reply:
                raise LLMError("the model returned a malformed reply")
        except LLMError as e:
            history.pop()                              # неудачный вопрос не оставляем в истории
            trace.append({"step": rnd, "event": "model_error", "error": str(e)})
            return AgentResult(answer=f"Sorry, the model is unavailable right now ({e}).",
                               tool_calls=calls_log, rounds=rnd, stopped="model_error", trace=trace)
        except Exception as e:                         # неожиданный сбой клиента не должен ронять чат
            history.pop()
            trace.append({"step": rnd, "event": "model_error", "error": f"{type(e).__name__}: {e}"})
            return AgentResult(answer="Sorry, something went wrong while talking to the model. Please try again.",
                               tool_calls=calls_log, rounds=rnd, stopped="model_error", trace=trace)
        trace.append({"step": rnd, "event": "model_reply", "tools_offered": offer_tools,
                      "tool_calls": len(reply["tool_calls"])})

        if not reply["tool_calls"]:
            answer = reply["text"].strip() or "(the model returned an empty answer)"
            history.append({"role": "assistant", "content": answer})
            del history[:-MAX_HISTORY_MESSAGES]        # держим только хвост истории
            trace.append({"step": rnd, "event": "final", "stopped": "answered" if rnd < max_rounds else "tool_limit"})
            return AgentResult(answer=answer, tool_calls=calls_log, rounds=rnd,
                               stopped="answered" if rnd < max_rounds else "tool_limit", trace=trace)

        messages.append({"role": "assistant", "content": reply["text"] or "",
                         "tool_calls": [{"id": c["id"], "type": "function",
                                         "function": {"name": c["name"], "arguments": c["arguments"]}}
                                        for c in reply["tool_calls"]]})
        for index, call in enumerate(reply["tool_calls"]):
            started = time.perf_counter()
            guard = None
            try:
                args = json.loads(call["arguments"] or "{}")
            except json.JSONDecodeError:
                args, result, guard = None, {"ok": False, "error": "arguments are not valid JSON"}, "bad_json"
            else:
                key = (call["name"], json.dumps(args, sort_keys=True, ensure_ascii=False))
                if index >= MAX_CALLS_PER_STEP:
                    result, guard = {"ok": False, "error": f"too many tool calls in one step (limit {MAX_CALLS_PER_STEP})"}, "step_limit"
                elif key in seen_calls:
                    result, guard = {"ok": False, "error": "duplicate call: this tool was already run with the same "
                                                           "arguments, use the earlier result"}, "duplicate"
                else:
                    seen_calls.add(key)
                    result = toolbox.execute(call["name"], args)
            ms = round((time.perf_counter() - started) * 1000, 1)
            log_tool_call(call["name"], args, result, ms)
            calls_log.append({"name": call["name"], "arguments": args, "ok": bool(result.get("ok"))})
            trace.append({"step": rnd, "event": "tool_call", "name": call["name"], "ok": bool(result.get("ok")),
                          "ms": ms, "guard": guard})
            content = json.dumps(result, ensure_ascii=False)
            if len(content) > MAX_TOOL_RESULT_CHARS:
                content = content[:MAX_TOOL_RESULT_CHARS] + '... [truncated]'
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": content})

    # сюда не дойдём: последний раунд идёт без инструментов
    return AgentResult(answer="Stopped: tool limit reached.", tool_calls=calls_log, rounds=max_rounds, stopped="tool_limit", trace=trace)
