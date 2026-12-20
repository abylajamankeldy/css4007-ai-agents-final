"""The evaluation set (eval/cases.json) is also a regression test.

Lint cases need no data and always run. Lookup cases need the real API dump (data/api-dump.json,
downloaded by scripts/fetch_api_dump.py); they are skipped when the dump is not there (for example in CI).
"""
import importlib.util
import json
import os

import pytest

from luau_helper import tools as toolbox

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("evaluate", os.path.join(ROOT, "scripts", "evaluate.py"))
evaluate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluate)

CASES = json.load(open(os.path.join(ROOT, "eval", "cases.json"), encoding="utf-8"))
HAS_DUMP = os.path.exists(os.path.join(ROOT, "data", "api-dump.json"))


def test_case_set_is_well_formed_and_large_enough():
    ids = [c["id"] for c in CASES]
    assert len(ids) == len(set(ids)) and len(CASES) >= 20
    for c in CASES:
        assert c["tool"] is None or c["tool"] in toolbox.TOOLS
        assert c["request"].strip()
        if c["tool"]:
            assert toolbox.TOOLS[c["tool"]].validate_args(c["args"]) is None, c["id"]


@pytest.mark.parametrize("case", [c for c in CASES if c["tool"] == "lint_luau"], ids=lambda c: c["id"])
def test_lint_cases(case):
    assert evaluate.check_result(toolbox.execute(case["tool"], case["args"]), case["expect"]) == []


@pytest.mark.skipif(not HAS_DUMP, reason="needs data/api-dump.json (python scripts/fetch_api_dump.py)")
@pytest.mark.parametrize("case", [c for c in CASES if c["tool"] == "lookup_roblox_api"], ids=lambda c: c["id"])
def test_lookup_cases_on_the_real_dump(case, monkeypatch):
    monkeypatch.delenv("API_DUMP_PATH", raising=False)
    monkeypatch.chdir(ROOT)
    from luau_helper.tools.api_lookup import load_dump
    load_dump.cache_clear()
    assert evaluate.check_result(toolbox.execute(case["tool"], case["args"]), case["expect"]) == []
    load_dump.cache_clear()
