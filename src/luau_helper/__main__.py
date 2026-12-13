"""Command-line chat: python -m luau_helper [--trace]   (run from the repository root with PYTHONPATH=src).
--trace prints the execution steps of every answer (model replies, tool calls, guards).

Консольный чат. Пустая строка или 'exit' — выход. Код можно вставлять несколькими строками:
начни с ``` и закончи ``` — всё между ними уйдёт одним сообщением.
"""
import sys

from dotenv import load_dotenv

from .agent import run_agent
from .llm import LLMError, ModelClient


def read_message():
    first = input("\nyou> ")
    if first.strip() != "```":
        return first
    lines = []
    while True:
        line = input("... ")
        if line.strip() == "```":
            return "\n".join(lines)
        lines.append(line)


def main():
    load_dotenv()
    try:
        model = ModelClient()
    except LLMError as e:
        print(f"Setup problem: {e}")
        return 1
    print(f"Luau Helper ({model.model}). Ask about the Roblox API or paste code between ``` lines. 'exit' quits.")
    history = []
    while True:
        try:
            text = read_message()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if text.strip().lower() in ("", "exit", "quit"):
            return 0
        result = run_agent(text, model, history)
        for c in result.tool_calls:
            print(f"  [tool] {c['name']}({c['arguments']}) -> {'ok' if c['ok'] else 'error'}")
        if "--trace" in sys.argv:
            for t in result.trace:
                print(f"  [trace] {t}")
        print(f"\nhelper> {result.answer}")


if __name__ == "__main__":
    sys.exit(main())
