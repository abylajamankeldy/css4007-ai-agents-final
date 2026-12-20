"""Tool 2: check a Luau snippet for common Roblox mistakes (rule-based, no model involved).

Each rule looks at code lines (comments removed) and reports
{line, rule, severity, message, suggestion}. The agent passes the findings back to the
model, which explains them; the model must not invent problems the tool did not report.

Инструмент 2: простой «линтер» Luau на правилах. Не модель — обычный код,
поэтому результат проверяемый и одинаковый при каждом запуске.
"""
import re

MAX_CODE = 20_000            # символов; длиннее — просим прислать кусок поменьше
CONTEXTS = ("server", "client", "unknown")

SCHEMA = {
    "name": "lint_luau",
    "description": ("Check a Roblox Luau code snippet for common mistakes: deprecated wait/spawn/delay, "
                    "lower-case :connect, :Remove, Instance.new with a parent argument, LocalPlayer used in "
                    "server scripts, endless while-true loops without a wait. Use it whenever the user shares code."),
    "parameters": {
        "type": "object",
        "properties": {
            "code": {"type": "string", "description": "The Luau source code to check"},
            "context": {"type": "string", "enum": list(CONTEXTS),
                        "description": "Where the script runs: server (Script), client (LocalScript) or unknown"},
        },
        "required": ["code"],
        "additionalProperties": False,
    },
}

# правило: (id, регулярка, важность, сообщение, совет)
LINE_RULES = [
    ("deprecated-wait", re.compile(r"(?<![\w.:])wait\s*\("), "warning",
     "global wait() is deprecated and can throttle", "use task.wait()"),
    ("deprecated-spawn", re.compile(r"(?<![\w.:])spawn\s*\("), "warning",
     "global spawn() is deprecated", "use task.spawn()"),
    ("deprecated-delay", re.compile(r"(?<![\w.:])delay\s*\("), "warning",
     "global delay() is deprecated", "use task.delay()"),
    ("lowercase-connect", re.compile(r":connect\s*\("), "warning",
     ":connect is the deprecated lower-case alias", "use :Connect()"),
    ("deprecated-remove", re.compile(r":[Rr]emove\s*\(\s*\)"), "warning",
     ":Remove() is deprecated", "use :Destroy() (or set Parent = nil if you reuse the object)"),
    ("instance-new-parent", re.compile(r"Instance\.new\s*\(\s*[\"'][^\"']+[\"']\s*,"), "info",
     "Instance.new with a parent argument parents the object before its properties are set",
     "create it, set properties, then set .Parent last"),
]
LOCAL_PLAYER = re.compile(r"\bLocalPlayer\b")
WHILE_TRUE = re.compile(r"^\s*while\s+true\s+do\b")
YIELD = re.compile(r"\b(task\.wait|wait|Wait|Heartbeat|RenderStepped|Stepped)\b")


def validate_args(args):
    if not isinstance(args, dict):
        return "arguments must be a JSON object"
    extra = set(args) - {"code", "context"}
    if extra:
        return f"unknown argument(s): {', '.join(sorted(extra))}"
    code = args.get("code")
    if not isinstance(code, str) or not code.strip():
        return "code must be a non-empty string"
    if len(code) > MAX_CODE:
        return f"code is too long ({len(code)} characters, limit {MAX_CODE}); send a smaller part"
    ctx = args.get("context", "unknown")
    if ctx not in CONTEXTS:
        return f"context must be one of {', '.join(CONTEXTS)}"
    return None


def _mask(code):
    """Blank out comments and string contents, keeping line breaks and positions.

    Without this, `wait(` inside "a string" or inside a --[[ block comment ]] was reported as code
    (found by the week 16 evaluation, cases C10 and C11).
    Замазываем комментарии и содержимое строк пробелами: номера строк не сдвигаются.
    """
    out, i, n = [], 0, len(code)
    long_open = re.compile(r"\[(=*)\[")

    def blank(text):
        return "".join(ch if ch == "\n" else " " for ch in text)

    while i < n:
        c = code[i]
        if code.startswith("--", i):
            m = long_open.match(code, i + 2)
            if m:                                           # --[[ ... ]]  или  --[==[ ... ]==]
                end = code.find("]" + m.group(1) + "]", m.end())
                end = n if end < 0 else end + len(m.group(1)) + 2
                out.append(blank(code[i:end]))
                i = end
            else:                                           # -- до конца строки
                end = code.find("\n", i)
                end = n if end < 0 else end
                out.append(blank(code[i:end]))
                i = end
        elif c in "\"'":                                    # обычная строка; \" внутри не закрывает её
            j = i + 1
            while j < n and code[j] != c and code[j] != "\n":
                j += 2 if code[j] == "\\" else 1
            j = min(j, n)
            if j < n and code[j] == c:                      # строка закрыта
                out.append(c + blank(code[i + 1:j]) + c)
                i = j + 1
            else:                                           # не закрыта до конца строки: перевод строки не трогаем
                out.append(c + blank(code[i + 1:j]))
                i = j
        elif c == "[" and long_open.match(code, i):         # длинная строка [[ ... ]]
            m = long_open.match(code, i)
            end = code.find("]" + m.group(1) + "]", m.end())
            end = n if end < 0 else end + len(m.group(1)) + 2
            out.append("[[" + blank(code[i + 2:end - 2]) + "]]" if end - i >= 4 else blank(code[i:end]))
            i = end
        else:
            out.append(c)
            i += 1
    return "".join(out)


def lint_luau(code, context="unknown"):
    lines = _mask(code).splitlines()
    findings = []
    for n, line in enumerate(lines, start=1):
        for rule, rx, sev, msg, tip in LINE_RULES:
            if rx.search(line):
                findings.append(dict(line=n, rule=rule, severity=sev, message=msg, suggestion=tip))
        if context == "server" and LOCAL_PLAYER.search(line):
            findings.append(dict(line=n, rule="localplayer-on-server", severity="error",
                                 message="Players.LocalPlayer is nil in a server Script",
                                 suggestion="get the player from an event (PlayerAdded, RemoteEvent) or use a LocalScript"))
        if WHILE_TRUE.match(line) and not _loop_yields(lines, n - 1):
            findings.append(dict(line=n, rule="loop-without-yield", severity="error",
                                 message="while true do loop with no wait inside will freeze the game",
                                 suggestion="add task.wait() inside the loop or use RunService.Heartbeat"))
    return {"ok": True, "context": context, "lines_checked": len(lines),
            "findings": findings, "summary": f"{len(findings)} finding(s)"}


def _loop_yields(lines, start):
    """Look inside the loop body: from the line after 'while true do' to its matching 'end'."""
    depth = 0
    for line in lines[start:]:
        depth += len(re.findall(r"\b(do|then|function)\b", line))
        depth -= len(re.findall(r"\bend\b", line))
        if YIELD.search(line):
            return True
        if depth <= 0:
            return False
    return False


def run(args):
    return lint_luau(args["code"], args.get("context", "unknown"))
