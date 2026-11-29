"""Tool registry: the only tools the model may call.

Каждый инструмент = схема (что видит модель) + validate_args (проверка аргументов) + run (выполнение).
Модель может попросить что угодно, но выполняется только то, что есть в этом словаре.
"""
from . import api_lookup, luau_lint

TOOLS = {
    api_lookup.SCHEMA["name"]: api_lookup,
    luau_lint.SCHEMA["name"]: luau_lint,
}


def schemas():
    """Tool definitions in the OpenAI-compatible format that Groq accepts."""
    return [{"type": "function", "function": t.SCHEMA} for t in TOOLS.values()]


def execute(name, args):
    """Validate and run one tool call. Never raises: errors come back as {"ok": False, "error": ...}."""
    tool = TOOLS.get(name)
    if tool is None:
        return {"ok": False, "error": f"unknown tool '{name}'"}
    problem = tool.validate_args(args)
    if problem:
        return {"ok": False, "error": f"invalid arguments: {problem}"}
    try:
        return tool.run(args)
    except Exception as e:                        # инструмент упал — сообщаем модели, а не падаем сами
        return {"ok": False, "error": f"tool failed: {type(e).__name__}: {e}"}
