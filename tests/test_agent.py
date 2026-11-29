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
