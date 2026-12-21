"""Evaluation set for Luau Helper (eval/cases.json).

Two modes:
  python scripts/evaluate.py            tools mode: runs the expected tool call of each case against the
                                        real tools and the real Roblox API dump and checks the facts.
                                        No model and no network needed (needs data/api-dump.json).
  python scripts/evaluate.py --live     live mode: sends the request text to the real model (needs
                                        LLM_API_KEY in .env) and checks which tool the model chose and
                                        with which arguments. Tool results are checked as in tools mode.

Writes eval/results-<mode>.md and eval/results-<mode>.json.

Оценка проекта. Режим tools проверяет сами инструменты на настоящем дампе API (без модели).
Режим --live проверяет ещё и выбор инструмента моделью — для него нужен ключ Groq.
"""
import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from luau_helper import tools as toolbox          # noqa: E402


def check_result(result, expect):
    """Return a list of problems (empty list = the case passed)."""
    problems = []
    if "ok" in expect and result.get("ok") != expect["ok"]:
        problems.append(f"ok is {result.get('ok')}, expected {expect['ok']} ({result.get('error', '')})")
        return problems
    m = result.get("member") or {}
    if "class" in expect and result.get("class") != expect["class"]:
        problems.append(f"class is {result.get('class')}, expected {expect['class']}")
    if "member_defined_in" in expect and m.get("defined_in") != expect["member_defined_in"]:
        problems.append(f"defined_in is {m.get('defined_in')}, expected {expect['member_defined_in']}")
    if "member_type" in expect and m.get("member_type") != expect["member_type"]:
        problems.append(f"member_type is {m.get('member_type')}, expected {expect['member_type']}")
    if "param_names" in expect and [p["name"] for p in m.get("parameters", [])] != expect["param_names"]:
        problems.append(f"parameters are {[p['name'] for p in m.get('parameters', [])]}")
    if "return_type" in expect and m.get("return_type") != expect["return_type"]:
        problems.append(f"return_type is {m.get('return_type')}, expected {expect['return_type']}")
    if "value_type" in expect and m.get("value_type") != expect["value_type"]:
        problems.append(f"value_type is {m.get('value_type')}, expected {expect['value_type']}")
    if "value_type_in" in expect and m.get("value_type") not in expect["value_type_in"]:
        problems.append(f"value_type is {m.get('value_type')}, expected one of {expect['value_type_in']}")
    for tag in expect.get("tags_include", []):
        if tag not in (m.get("tags") or []):
            problems.append(f"tag {tag} missing (tags: {m.get('tags')})")
    if "did_you_mean_includes" in expect and expect["did_you_mean_includes"] not in result.get("did_you_mean", []):
        problems.append(f"did_you_mean {result.get('did_you_mean')} lacks {expect['did_you_mean_includes']}")
    for name in expect.get("members_include", []):
        if name not in [x["name"] for x in result.get("members", [])]:
            problems.append(f"member {name} not listed")
    findings = result.get("findings")
    if expect.get("no_findings") and findings:
        problems.append(f"expected no findings, got {[(f['line'], f['rule']) for f in findings]}")
    if "rules" in expect and sorted(f["rule"] for f in findings or []) != sorted(expect["rules"]):
        problems.append(f"rules are {sorted(f['rule'] for f in findings or [])}, expected {sorted(expect['rules'])}")
    if "lines" in expect and sorted(f["line"] for f in findings or []) != sorted(expect["lines"]):
        problems.append(f"lines are {sorted(f['line'] for f in findings or [])}, expected {sorted(expect['lines'])}")
    return problems


def args_match(expected, got):
    """Model arguments match when the class/member names are equal ignoring case; lint code just has to be given."""
    if not isinstance(got, dict):
        return False
    for key in ("class_name", "member"):
        if key in expected and str(got.get(key, "")).lower() != str(expected[key]).lower():
            return False
    if "code" in expected and not str(got.get("code", "")).strip():
        return False
    return True


def run_tools_case(case):
    if case["tool"] is None:
        return {"tool_ok": True, "args_ok": True, "problems": [], "note": "no tool expected (live mode only)",
                "skipped": True}
    result = toolbox.execute(case["tool"], case["args"])
    return {"tool_ok": True, "args_ok": True, "problems": check_result(result, case["expect"]), "skipped": False}


def run_live_case(case, model):
    from luau_helper.agent import run_agent
    request = case["request"]
    code = (case.get("args") or {}).get("code")
    if code and code not in request:                      # в запросе должен быть сам код, иначе проверять модели нечего
        request += "\n```lua\n" + code + "\n```"
    for attempt in range(4):                              # лимит запросов Groq: ждём и повторяем, это не ошибка модели
        r = run_agent(request, model, [])
        err = next((t.get("error", "") for t in r.trace if t.get("event") == "model_error"), "")
        if r.stopped != "model_error" or "rate limit" not in err:
            break
        time.sleep(25)
    calls = r.tool_calls
    if r.stopped == "model_error":                       # сбой API — это не результат выбора инструмента
        err = next((t.get("error") for t in r.trace if t.get("event") == "model_error"), "unknown")
        return {"tool_ok": False, "args_ok": False, "problems": [f"model call failed: {err}"], "answer": r.answer[:160],
                "chosen": [], "stopped": r.stopped, "skipped": False}
    if case["tool"] is None:
        return {"tool_ok": not calls, "args_ok": True, "answer": r.answer[:160], "chosen": [c["name"] for c in calls],
                "problems": [] if not calls else [f"model called {[c['name'] for c in calls]}, expected no tool"],
                "stopped": r.stopped, "skipped": False}
    first = next((c for c in calls if c["name"] == case["tool"]), None)
    problems = []
    if first is None:
        problems.append(f"expected tool {case['tool']}, model called {[c['name'] for c in calls] or 'nothing'}")
        return {"tool_ok": False, "args_ok": False, "problems": problems, "answer": r.answer[:160],
                "chosen": [c["name"] for c in calls], "stopped": r.stopped, "skipped": False}
    args_ok = any(args_match(a, first["arguments"]) for a in [case["args"], *case.get("args_alt", [])])
    if not args_ok:
        problems.append(f"arguments {first['arguments']} do not match {case['args']}")
    return {"tool_ok": True, "args_ok": args_ok, "problems": problems, "answer": r.answer[:160],
            "chosen": [c["name"] for c in calls], "stopped": r.stopped, "skipped": False}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true", help="use the real model (needs LLM_API_KEY)")
    ap.add_argument("--cases", default=os.path.join(ROOT, "eval", "cases.json"))
    ap.add_argument("--ids", default="", help="comma-separated case ids to run, e.g. L08,C12 (writes results-<mode>-subset.*)")
    opts = ap.parse_args()
    cases = json.load(open(opts.cases, encoding="utf-8"))
    if opts.ids:
        wanted = {i.strip() for i in opts.ids.split(",")}
        cases = [c for c in cases if c["id"] in wanted]
    mode = ("live" if opts.live else "tools") + ("-subset" if opts.ids else "")

    model = None
    if opts.live:
        from dotenv import load_dotenv
        from luau_helper.llm import ModelClient
        load_dotenv()
        model = ModelClient()

    rows = []
    for case in cases:
        started = time.perf_counter()
        out = run_live_case(case, model) if opts.live else run_tools_case(case)
        out.update(id=case["id"], request=case["request"], tool=case["tool"],
                   seconds=round(time.perf_counter() - started, 2))
        out["passed"] = out["skipped"] or (out["tool_ok"] and out["args_ok"] and not out["problems"])
        rows.append(out)
        print(f"[{len(rows)}/{len(cases)}] {out['id']} {'PASS' if out['passed'] else 'FAIL'} ({out['seconds']} s)", flush=True)
        if opts.live:
            time.sleep(3.0)                              # не упираемся в лимит запросов Groq

    run_rows = [r for r in rows if not r["skipped"]]
    passed = sum(r["passed"] for r in run_rows)
    lines = [f"# Evaluation results ({mode} mode)", "",
             f"Cases run: {len(run_rows)}, passed: {passed}, failed: {len(run_rows) - passed}.", ""]
    if opts.live:
        lines += ["| id | request | expected tool | model called | args ok | result | stopped |", "|---|---|---|---|---|---|---|"]
        for r in rows:
            lines.append(f"| {r['id']} | {r['request'][:60]} | {r['tool'] or '(none)'} | {', '.join(r.get('chosen', [])) or '(none)'} "
                         f"| {'yes' if r['args_ok'] else 'no'} | {'PASS' if r['passed'] else 'FAIL'} | {r.get('stopped', '')} |")
    else:
        lines += ["| id | tool | check | result |", "|---|---|---|---|"]
        for r in run_rows:
            lines.append(f"| {r['id']} | {r['tool']} | {r['request'][:60]} | {'PASS' if r['passed'] else 'FAIL'} |")
    failed = [r for r in run_rows if not r["passed"]]
    if failed:
        lines += ["", "## Failures", ""]
        lines += [f"- **{r['id']}** ({r['request'][:70]}): " + "; ".join(r["problems"]) for r in failed]
    os.makedirs(os.path.join(ROOT, "eval"), exist_ok=True)
    out_md = os.path.join(ROOT, "eval", f"results-{mode}.md")
    open(out_md, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    json.dump(rows, open(os.path.join(ROOT, "eval", f"results-{mode}.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("\n".join(lines))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
