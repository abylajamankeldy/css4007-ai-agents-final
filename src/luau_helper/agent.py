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
    stopped: str = "answered"                         # answered | tool_limit | model_error


def run_agent(user_text, model, history=None, max_rounds=MAX_TOOL_ROUNDS):
    """Answer one user message. `history` (list of prior user/assistant messages) is extended in place."""
    if not isinstance(user_text, str) or not user_text.strip():
        return AgentResult(answer="Please type a question or paste some Luau code.", stopped="answered")
    history = history if history is not None else []
    history.append({"role": "user", "content": user_text.strip()})
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history
    calls_log = []

    for rnd in range(max_rounds + 1):
        try:
            # в последнем раунде инструменты не даём: модель обязана ответить по тому, что уже собрано
            reply = model.complete(messages, toolbox.schemas() if rnd < max_rounds else None)
        except LLMError as e:
            history.pop()                              # неудачный вопрос не оставляем в истории
            return AgentResult(answer=f"Sorry, the model is unavailable right now ({e}).",
                               tool_calls=calls_log, rounds=rnd, stopped="model_error")

        if not reply["tool_calls"]:
            answer = reply["text"].strip() or "(the model returned an empty answer)"
            history.append({"role": "assistant", "content": answer})
            return AgentResult(answer=answer, tool_calls=calls_log, rounds=rnd,
                               stopped="answered" if rnd < max_rounds else "tool_limit")

        messages.append({"role": "assistant", "content": reply["text"] or "",
                         "tool_calls": [{"id": c["id"], "type": "function",
                                         "function": {"name": c["name"], "arguments": c["arguments"]}}
                                        for c in reply["tool_calls"]]})
        for call in reply["tool_calls"]:
            started = time.perf_counter()
            try:
                args = json.loads(call["arguments"] or "{}")
            except json.JSONDecodeError:
                args, result = None, {"ok": False, "error": "arguments are not valid JSON"}
            else:
                result = toolbox.execute(call["name"], args)
            ms = round((time.perf_counter() - started) * 1000, 1)
            log_tool_call(call["name"], args, result, ms)
            calls_log.append({"name": call["name"], "arguments": args, "ok": bool(result.get("ok"))})
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result, ensure_ascii=False)})

    # сюда не дойдём: последний раунд идёт без инструментов
    return AgentResult(answer="Stopped: tool limit reached.", tool_calls=calls_log, rounds=max_rounds, stopped="tool_limit")
