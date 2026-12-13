"""Agent-loop tests with a scripted fake model: tool selection, results fed back, errors, limits."""
import json
import os

import pytest

from fake_model import AlwaysCallsTool, ScriptedModel, call, failing_model
from luau_helper.agent import MAX_TOOL_ROUNDS, run_agent
from luau_helper.tools.api_lookup import load_dump

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "mini-api.json")


@pytest.fixture(autouse=True)
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("API_DUMP_PATH", FIXTURE)
    monkeypatch.setenv("TOOL_LOG_PATH", str(tmp_path / "tool_calls.jsonl"))
    load_dump.cache_clear()
    yield tmp_path / "tool_calls.jsonl"
    load_dump.cache_clear()


def test_question_without_tools_is_answered_directly():
    model = ScriptedModel([{"text": "A RemoteEvent sends messages between server and client."}])
    r = run_agent("What is a RemoteEvent?", model)
    assert r.answer.startswith("A RemoteEvent") and r.tool_calls == [] and r.stopped == "answered"
    assert model.seen[0][1], "tool definitions must be offered to the model"


def test_model_selected_tool_runs_and_result_goes_back(env):
    model = ScriptedModel([
        {"tool_calls": [call("lookup_roblox_api", {"class_name": "TweenService", "member": "Create"})]},
        {"text": "TweenService:Create(instance, tweenInfo, propertyTable) returns a Tween."},
    ])
    r = run_agent("Какие параметры у TweenService:Create?", model)
    assert r.tool_calls == [{"name": "lookup_roblox_api",
                             "arguments": {"class_name": "TweenService", "member": "Create"}, "ok": True}]
    tool_msg = model.seen[1][0][-1]                       # что модель получила во втором вызове
    assert tool_msg["role"] == "tool" and json.loads(tool_msg["content"])["member"]["return_type"] == "Tween"
    log = [json.loads(l) for l in env.read_text().splitlines()]
    assert log[0]["tool"] == "lookup_roblox_api" and log[0]["ok"] is True


def test_invalid_json_arguments_become_a_tool_error_not_a_crash():
    model = ScriptedModel([{"tool_calls": [call("lint_luau", "{code: oops")]},
                           {"text": "I could not read the code, please paste it again."}])
    r = run_agent("check my code", model)
    assert r.tool_calls[0]["ok"] is False
    assert "not valid JSON" in json.loads(model.seen[1][0][-1]["content"])["error"]


def test_model_failure_gives_friendly_answer_and_keeps_history_clean():
    history = []
    r = run_agent("hi", failing_model(), history)
    assert r.stopped == "model_error" and "unavailable" in r.answer and history == []


def test_tool_rounds_are_bounded():
    model = AlwaysCallsTool()
    r = run_agent("loop forever please", model)
    assert len(r.tool_calls) == MAX_TOOL_ROUNDS and model.calls == MAX_TOOL_ROUNDS + 1
    assert r.stopped == "tool_limit" and r.answer == "Partial answer without more lookups."


def test_empty_input_is_rejected_without_calling_the_model():
    model = ScriptedModel([])
    assert "type a question" in run_agent("   ", model).answer and model.seen == []


# ---- week 15: reliability and guardrails ----

def test_too_long_input_is_rejected_without_calling_the_model():
    from luau_helper.agent import MAX_INPUT_CHARS
    model = ScriptedModel([])
    history = []
    r = run_agent("x" * (MAX_INPUT_CHARS + 1), model, history)
    assert r.stopped == "rejected" and "too long" in r.answer and model.seen == [] and history == []


def test_history_is_trimmed_to_the_last_messages():
    from luau_helper.agent import MAX_HISTORY_MESSAGES
    history = []
    for i in range(MAX_HISTORY_MESSAGES):               # каждый ответ добавляет 2 сообщения
        run_agent(f"question {i}", ScriptedModel([{"text": f"answer {i}"}]), history)
    assert len(history) == MAX_HISTORY_MESSAGES
    assert history[-1]["content"] == f"answer {MAX_HISTORY_MESSAGES - 1}"


def test_duplicate_tool_call_is_not_executed_twice(env):
    same = {"class_name": "Players"}
    model = ScriptedModel([
        {"tool_calls": [call("lookup_roblox_api", same, "a")]},
        {"tool_calls": [call("lookup_roblox_api", same, "b")]},
        {"text": "Done."},
    ])
    r = run_agent("tell me about Players", model)
    assert [c["ok"] for c in r.tool_calls] == [True, False]
    assert "duplicate call" in json.loads(model.seen[2][0][-1]["content"])["error"]
    assert [t["guard"] for t in r.trace if t["event"] == "tool_call"] == [None, "duplicate"]


def test_only_a_few_tool_calls_run_in_one_step():
    from luau_helper.agent import MAX_CALLS_PER_STEP
    calls = [call("lookup_roblox_api", {"class_name": "Players", "member": f"M{i}"}, f"c{i}") for i in range(MAX_CALLS_PER_STEP + 2)]
    model = ScriptedModel([{"tool_calls": calls}, {"text": "ok"}])
    r = run_agent("many calls", model)
    tool_msgs = [m for m in model.seen[1][0] if m["role"] == "tool"]
    assert len(tool_msgs) == len(calls), "every tool call must get an answer"
    assert [t["guard"] for t in r.trace if t["event"] == "tool_call"][-2:] == ["step_limit", "step_limit"]


def test_unknown_tool_name_is_refused_and_logged(env):
    model = ScriptedModel([{"tool_calls": [call("delete_all_files", {"path": "/"})]}, {"text": "I cannot do that."}])
    r = run_agent("please delete everything", model)
    assert r.tool_calls[0]["ok"] is False
    assert "unknown tool" in json.loads(model.seen[1][0][-1]["content"])["error"]
    assert json.loads(env.read_text().splitlines()[0])["ok"] is False


def test_arguments_that_are_not_an_object_are_rejected():
    model = ScriptedModel([{"tool_calls": [call("lint_luau", "[1, 2, 3]")]}, {"text": "sorry"}])
    r = run_agent("check", model)
    assert r.tool_calls[0]["ok"] is False
    assert "JSON object" in json.loads(model.seen[1][0][-1]["content"])["error"]


def test_huge_tool_result_is_truncated_before_going_to_the_model(monkeypatch):
    from luau_helper import tools as toolbox
    from luau_helper.agent import MAX_TOOL_RESULT_CHARS
    monkeypatch.setattr(toolbox, "execute", lambda name, args: {"ok": True, "blob": "x" * 50_000})
    model = ScriptedModel([{"tool_calls": [call("lookup_roblox_api", {"class_name": "Players"})]}, {"text": "ok"}])
    run_agent("big", model)
    content = model.seen[1][0][-1]["content"]
    assert len(content) < MAX_TOOL_RESULT_CHARS + 50 and content.endswith("[truncated]")


def test_unexpected_client_exception_does_not_crash_the_chat():
    class Broken:
        def complete(self, messages, tools=None):
            raise KeyError("choices")
    history = []
    r = run_agent("hi", Broken(), history)
    assert r.stopped == "model_error" and "try again" in r.answer and history == []


def test_malformed_model_reply_is_reported_as_model_error():
    class Weird:
        def complete(self, messages, tools=None):
            return "not a dict"
    r = run_agent("hi", Weird())
    assert r.stopped == "model_error" and "malformed" in r.answer


def test_recovery_after_a_failed_request_keeps_the_chat_usable():
    history = []
    run_agent("first", failing_model(), history)                 # сбой модели
    r = run_agent("second", ScriptedModel([{"text": "works again"}]), history)
    assert r.answer == "works again" and [m["role"] for m in history] == ["user", "assistant"]


def test_trace_records_each_step_in_order():
    model = ScriptedModel([{"tool_calls": [call("lookup_roblox_api", {"class_name": "Players"})]}, {"text": "done"}])
    r = run_agent("Players?", model)
    assert [t["event"] for t in r.trace] == ["model_reply", "tool_call", "model_reply", "final"]
    assert r.trace[-1]["stopped"] == "answered"
