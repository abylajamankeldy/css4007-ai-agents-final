"""A scripted stand-in for the LLM so tests run offline and give the same result every time.

Фальшивая модель: заранее записанные ответы по очереди. Запоминает, что ей прислали,
чтобы тест мог проверить, вернулся ли результат инструмента обратно в модель.
"""
import json

from luau_helper.llm import LLMError


def call(name, args, call_id="call_1"):
    return {"id": call_id, "name": name, "arguments": args if isinstance(args, str) else json.dumps(args)}


class ScriptedModel:
    def __init__(self, replies):
        self.replies = list(replies)            # каждый элемент: dict(text, tool_calls) или исключение
        self.seen = []                          # (messages, tools) каждого вызова

    def complete(self, messages, tools=None):
        self.seen.append(([dict(m) for m in messages], tools))
        if not self.replies:
            raise AssertionError("the fake model ran out of scripted replies")
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return {"text": r.get("text", ""), "tool_calls": r.get("tool_calls", [])}


class AlwaysCallsTool:
    """A misbehaving model that asks for a tool forever (to test the round limit)."""

    def __init__(self):
        self.calls = 0

    def complete(self, messages, tools=None):
        self.calls += 1
        if tools is None:                        # в последнем раунде инструментов нет — модель вынуждена ответить
            return {"text": "Partial answer without more lookups.", "tool_calls": []}
        return {"text": "", "tool_calls": [call("lookup_roblox_api", {"class_name": "Players"}, f"c{self.calls}")]}


def failing_model():
    return ScriptedModel([LLMError("cannot reach the model API (network or timeout)")])
