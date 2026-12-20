"""Unit tests for the two tools (no model involved)."""
import os

import pytest

from luau_helper import tools as toolbox
from luau_helper.tools.api_lookup import lookup_roblox_api, load_dump
from luau_helper.tools.luau_lint import lint_luau

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "mini-api.json")


@pytest.fixture(autouse=True)
def mini_dump(monkeypatch):
    monkeypatch.setenv("API_DUMP_PATH", FIXTURE)   # маленький кусок настоящего дампа
    load_dump.cache_clear()
    yield
    load_dump.cache_clear()


def test_lookup_member_found_through_inheritance():
    # Touched объявлен в BasePart, а спрашиваем у Part: Part -> FormFactorPart -> BasePart
    r = lookup_roblox_api("Part", "Touched")
    assert r["ok"] and r["member"]["defined_in"] == "BasePart"
    assert r["member"]["member_type"] == "Event"


def test_lookup_method_parameters_and_deprecation():
    r = lookup_roblox_api("TweenService", "Create")
    assert [p["name"] for p in r["member"]["parameters"]] == ["instance", "tweenInfo", "propertyTable"]
    assert r["member"]["return_type"] == "Tween"
    assert "Deprecated" in lookup_roblox_api("Instance", "Remove")["member"]["tags"]


def test_lookup_unknown_class_and_member_suggest_names():
    r = lookup_roblox_api("TweenServce")
    assert not r["ok"] and "TweenService" in r["did_you_mean"]
    r = lookup_roblox_api("Players", "LocalPlayr")
    assert not r["ok"] and "LocalPlayer" in r["did_you_mean"]


def test_lint_finds_deprecated_calls_and_server_localplayer():
    code = "local p = game.Players.LocalPlayer\nwait(1)\nspawn(function() end)\nscript.Parent.Touched:connect(f)\n"
    rules = {f["rule"] for f in lint_luau(code, "server")["findings"]}
    assert {"localplayer-on-server", "deprecated-wait", "deprecated-spawn", "lowercase-connect"} <= rules


def test_lint_clean_code_and_loop_rule():
    good = "while true do\n  task.wait(1)\n  print('tick')\nend\n"
    assert lint_luau(good, "server")["findings"] == []
    bad = "while true do\n  counter += 1\nend\n"
    assert [f["rule"] for f in lint_luau(bad)["findings"]] == ["loop-without-yield"]
    # task.wait и :WaitForChild не путаем с устаревшим wait()
    assert lint_luau("task.wait(2)\nlocal h = char:WaitForChild('Humanoid')")["findings"] == []


def test_execute_validates_arguments_and_never_raises():
    assert "invalid arguments" in toolbox.execute("lookup_roblox_api", {"class_name": "Players; drop"})["error"]
    assert "invalid arguments" in toolbox.execute("lint_luau", {"code": "  "})["error"]
    assert "invalid arguments" in toolbox.execute("lint_luau", {"code": "x", "context": "moon"})["error"]
    assert "unknown tool" in toolbox.execute("delete_files", {})["error"]


def test_missing_dump_is_reported_as_tool_error(monkeypatch):
    monkeypatch.setenv("API_DUMP_PATH", "no/such/file.json")
    load_dump.cache_clear()
    r = toolbox.execute("lookup_roblox_api", {"class_name": "Players"})
    assert not r["ok"] and "fetch_api_dump" in r["error"]


# ---- week 15: input validation edge cases ----

@pytest.mark.parametrize("args, fragment", [
    ({"code": "x" * 20_001}, "too long"),
    ({"code": "wait()", "context": "browser"}, "context must be one of"),
    ({"code": "   "}, "non-empty"),
    ({"code": "wait()", "extra": 1}, "unknown argument"),
    ({"code": 123}, "non-empty string"),
])
def test_lint_rejects_bad_arguments(args, fragment):
    r = toolbox.execute("lint_luau", args)
    assert r["ok"] is False and fragment in r["error"]


@pytest.mark.parametrize("args", [
    {"class_name": "Players; DROP TABLE"},
    {"class_name": "../../etc/passwd"},
    {"class_name": "Players", "member": "a b"},
    {"class_name": ""},
    {},
])
def test_lookup_rejects_unsafe_or_missing_names(args):
    r = toolbox.execute("lookup_roblox_api", args)
    assert r["ok"] is False and "invalid arguments" in r["error"]


def test_lint_reports_line_numbers_for_each_finding():
    r = lint_luau("local a = 1\nwait(1)\nspawn(f)\n", "server")
    assert [f["line"] for f in r["findings"]] == [2, 3]


# ---- week 16: regressions found by the evaluation (eval/cases.json, C10 and C11) ----

@pytest.mark.parametrize("code", [
    'print("please wait(5) seconds")',                 # внутри строки
    "print('spawn(f) and :connect(x)')",
    '--[[\nwait(1)\nspawn(f)\n]]\nprint(1)',            # блочный комментарий
    '--[==[ wait(1) ]==] print(1)',
    'local s = [[ wait(1) ]]',                          # длинная строка
    'print("quote \\" wait(1)")',                       # экранированная кавычка не закрывает строку
])
def test_lint_ignores_code_inside_strings_and_comments(code):
    assert lint_luau(code)["findings"] == []


def test_lint_line_numbers_survive_masking():
    code = '--[[ one\ntwo ]]\nlocal s = "a\\\nb"\nwait(1)\n'
    assert [(f["line"], f["rule"]) for f in lint_luau(code)["findings"]] == [(5, "deprecated-wait")]


def test_lint_unterminated_string_or_comment_does_not_crash_or_shift_lines():
    assert [f["line"] for f in lint_luau('local s = "oops\nwait(1)')["findings"]] == [2]
    assert lint_luau("--[[ never closed\nwait(1)")["findings"] == []


def test_lint_still_finds_code_next_to_a_string():
    r = lint_luau('print("x") wait(1)')
    assert [f["rule"] for f in r["findings"]] == ["deprecated-wait"]
