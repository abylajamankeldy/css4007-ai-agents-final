"""Tool execution log: one JSON line per tool call in logs/tool_calls.jsonl.

Журнал вызовов инструментов — требование уровня C ("Record tool execution logs").
"""
import json
import os
from datetime import datetime, timezone

LOG_PATH = os.environ.get("TOOL_LOG_PATH", os.path.join("logs", "tool_calls.jsonl"))


def log_tool_call(name, args, result, duration_ms, path=None):
    path = path or os.environ.get("TOOL_LOG_PATH", LOG_PATH)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    entry = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), "tool": name, "arguments": args,
             "ok": bool(result.get("ok")), "duration_ms": duration_ms,
             "error": result.get("error"), "summary": _summary(result)}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _summary(result):
    if not result.get("ok"):
        return None
    if "findings" in result:
        return result["summary"]
    if "member" in result:
        return f"{result['class']}.{result['member']['name']} ({result['member']['member_type']})"
    return f"{result.get('class')}: {result.get('members_total')} members"
