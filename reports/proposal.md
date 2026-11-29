# Project Proposal — Semester Week 10

> Submitted late, in semester Week 13 (I started the project late; see reports/week-10.md to week-12.md).

## Project Title

Luau Helper — a tool-using AI agent for Roblox Luau developers

## Problem Description

I make games in Roblox Studio and write Luau scripts. The Roblox engine API is large: about 950 classes, each with many properties, methods and events. Some of these are deprecated (`wait()`, `spawn()`, `:connect()`, `:Remove()`).

General chat models often invent members that do not exist or suggest deprecated calls. They also miss mistakes that are typical for Roblox, such as:
- using `Players.LocalPlayer` in a server Script, where it is `nil`;
- writing a `while true do` loop without a wait, which freezes the game.

Luau Helper answers API questions from the **official Roblox API dump**, not from the model's memory. It checks pasted code with a **deterministic rule-based checker**, and the model explains the results. This matters because wrong API advice costs debugging time, and beginners cannot tell an invented method from a real one.

## Target Users

- Roblox developers, from beginners to intermediate scripters (including me and the people I build games with).
- Students learning Luau who want quick, grounded answers about the engine API and feedback on small scripts.

## Selected Difficulty

C — an agent that chooses and uses tools.

## Expected Functionality

- Chat in the terminal (Russian or English) about Roblox Luau scripting.
- Look up a class or a member (method, property, event) and report the facts: parameters, return type, inherited-from class, tags such as Deprecated or ReadOnly, security.
- Check a pasted Luau snippet for common mistakes. Report line numbers, severity and a suggested fix, and let the model explain them in plain language.
- Answer general questions that need no tool (for example "what is a RemoteEvent?") directly.
- Handle unknown classes or members honestly, with "did you mean …" suggestions instead of invented answers.
- Handle invalid tool arguments, tool failures (for example a missing API dump) and model or API failures without crashing.
- Log every tool call (tool, arguments, success, duration) to `logs/tool_calls.jsonl`.

## Proposed Functions

```python
def lookup_roblox_api(class_name: str, member: str | None = None) -> dict:
    """Finds a class (and optionally a member, searching up the inheritance chain) in the Roblox API dump."""

def lint_luau(code: str, context: str = "unknown") -> dict:
    """Checks Luau code with rules; context is 'server', 'client' or 'unknown'. Returns findings with line numbers."""

def run_agent(user_text: str, model, history: list | None = None) -> AgentResult:
    """Runs the loop LLM -> tool selection -> tool execution -> LLM, at most 4 tool rounds, and returns the answer."""

class ModelClient:
    def complete(self, messages: list, tools: list | None = None) -> dict:
        """Calls the LLM (OpenAI-compatible API) and returns {"text", "tool_calls"}; raises LLMError on API failure."""

def log_tool_call(name: str, args: dict, result: dict, duration_ms: float) -> None:
    """Appends one JSON line per tool call to logs/tool_calls.jsonl."""
```

| Function | Purpose | Input | Output | Dependencies |
| --- | --- | --- | --- | --- |
| `lookup_roblox_api` | Grounded API facts | class name, optional member | `{ok, class, member{parameters, return_type, defined_in, tags, security}}` or `{ok: false, error, did_you_mean}` | `data/api-dump.json` (downloaded by `scripts/fetch_api_dump.py`) |
| `lint_luau` | Find typical Roblox mistakes | code, context | `{ok, findings[{line, rule, severity, message, suggestion}]}` | none (regular expressions) |
| `run_agent` | Agent loop with bounded tool rounds | user text, model, history | `AgentResult(answer, tool_calls, rounds, stopped)` | tool registry, model client, logger |
| `ModelClient.complete` | Call the LLM with tool definitions | messages, tool schemas | text and tool calls | `openai` package, Groq API key |
| `log_tool_call` | Tool execution log | call data | a JSON line | file system |

## Proposed Agent Tools

1. **`lookup_roblox_api`**. The model's own knowledge of the Roblox API can be outdated or invented. The tool gives real data: exact parameters and return types, which class actually defines a member, and whether it is deprecated. The model must answer API questions from this result.
2. **`lint_luau`**. Finding mistakes like "LocalPlayer on the server" or "a loop without a wait" should be repeatable and verifiable, not guessed. The tool returns exact line numbers, and the model turns them into an explanation and a fixed version.

Both are registered with the model as function tools (JSON Schema). The **model decides** whether to call none, one or both. The code validates the arguments (identifier format, allowed context values, code length) before running anything. Unknown tool names are rejected.

## Model Selection

- `openai/gpt-oss-120b` on **Groq**, through Groq's OpenAI-compatible API, using the `openai` Python package. It supports function/tool calling, is fast, and I already have a Groq API key from earlier homeworks.
- The model name, base URL and key come from `.env`, so another OpenAI-compatible provider can be used without code changes.
- Tests use a scripted fake model and need no network.

## Architecture

```text
user (terminal chat)
   │  question or ```code```
   ▼
run_agent ──► ModelClient.complete(messages + tool schemas) ──► Groq LLM
   ▲                    │ tool_calls?
   │                    ├─ no  → final answer → user
   │                    └─ yes → validate arguments → execute tool → log to logs/tool_calls.jsonl
   │                                   │
   └────── tool result (JSON) appended as a "tool" message ◄┘   (at most 4 rounds, then answer without tools)

tools: lookup_roblox_api  ← data/api-dump.json (official Roblox API dump)
       lint_luau          ← rule set (deprecated calls, LocalPlayer on server, loop without wait, …)
```

Language: Python 3.12+. Structure: `src/luau_helper/` (agent, model client, tools, logs, CLI), `tests/` (pytest with a fake model), `scripts/fetch_api_dump.py`.

## Example Requests

1. "Какие параметры у TweenService:Create и что он возвращает?" — calls `lookup_roblox_api(TweenService, Create)` and answers: instance, tweenInfo, propertyTable → Tween.
2. "Где объявлено событие Touched у Part?" — calls the lookup tool, which walks the inheritance chain and answers: it is defined in BasePart, and Part inherits it.
3. "Check this server script: ```local p = game.Players.LocalPlayer  while true do p.Character... end```" — calls `lint_luau(context="server")`, reports LocalPlayer = nil on the server and the loop without a wait, and suggests a fix.
4. "Does Instance have a method called Clone2?" — the lookup returns not found with a suggestion, and the agent says it does not exist instead of inventing it.
5. "What is the difference between a Script and a LocalScript?" — a conceptual question; the agent answers directly without tools.

## Evaluation Plan

- **Automated tests (pytest, offline):**
  - Tool unit tests: lookup with inheritance, deprecated tags, not-found suggestions, lint rules, argument validation.
  - Agent-loop tests with a scripted fake model: no-tool answer, tool selected and executed, result returned to the model, invalid JSON arguments, model/API failure, round limit, empty input.
  - The target is 8 or more tests; there are 13 already. CI runs them on every push.
- **Live evaluation (week 16):** a fixed set of about 20 real requests run against Groq. For each request I record:
  - whether the correct tool was chosen (or none);
  - whether the arguments were correct;
  - whether the answer matches the tool result (no invented members);
  - whether errors were handled.
  The results go in a table in `reports/week-16.md`, with the logs as evidence.
- **Manual checks:** unseen-test style inputs, such as a wrong class name, very long code, an unknown tool requested by a prompt, and no network.

## Weekly Milestones

- **Week 10–12:** missed — the project was not started (documented honestly in the weekly reports).
- **Week 13 (tool integration):** proposal; Groq integration; tools `lookup_roblox_api` and `lint_luau`; LLM tool selection loop with argument validation, tool error handling and JSONL logs; terminal chat; 13 offline tests; CI.
- **Week 14 (agent workflow):**
  - Multi-turn conversation polish.
  - Structured "code review" output (JSON with findings and fixed code) validated against a schema.
  - More lint rules.
  - Tool execution examples saved from real runs.
- **Week 15 (reliability):**
  - Retry and backoff for rate limits.
  - A grounding check: warn if the answer mentions API members that the tool did not return.
  - Limits on input size.
  - Tests for failure paths and prompt-injection-like inputs (asking for unknown tools).
- **Week 16 (evaluation):** run the live evaluation set, record results and failures, fix the weak spots, update the documentation.
- **Week 17 (final):** final README, test results, AI-use statement, demo script and defense.
