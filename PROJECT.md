# Luau Helper — tool-using AI agent for Roblox Luau (level C)

Final project for CSS 4007. The course instructions are in [README.md](README.md), the proposal is in [reports/proposal.md](reports/proposal.md), and the weekly reports are in [reports/](reports/).

Luau Helper is a terminal chat for Roblox developers. An LLM (Groq, `openai/gpt-oss-120b`) decides whether to answer directly or to call one of two tools:

| Tool | What it does | Data |
| --- | --- | --- |
| `lookup_roblox_api(class_name, member?)` | Finds a class or a member (with inheritance): parameters, return or value type, defining class, tags such as Deprecated, security. Unknown names get "did you mean …". | official Roblox API dump, `data/api-dump.json` |
| `lint_luau(code, context?)` | Rule-based check of Luau code: deprecated `wait`/`spawn`/`delay`, `:connect`, `:Remove`, `Instance.new` with a parent, `LocalPlayer` on the server, `while true do` without a wait. | rules in code |

```text
User → LLM → tool selection → argument validation → tool execution → log → LLM → answer   (≤ 4 tool rounds)
```

Guardrails in the agent loop (`src/luau_helper/agent.py`): input longer than 20 000 characters is rejected before the model is called; at most 3 tool calls per model reply and 4 tool rounds per question; a repeated call with the same tool and arguments is not executed again; tool results sent to the model are cut at 8 000 characters; only the last 20 messages of the history are kept; unknown tools and invalid arguments come back as `ok: false`; any model/client failure ends the question with a friendly answer and leaves the chat usable. `AgentResult.trace` records every step, and `python -m luau_helper --trace` prints it.

## Setup

Python 3.12+.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1               # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                   # then put your Groq key into LLM_API_KEY
python scripts/fetch_api_dump.py         # downloads data/api-dump.json (~8 MB)
```

## Run

```powershell
$env:PYTHONPATH = "src"                  # Linux/macOS: export PYTHONPATH=src
python -m luau_helper
```

Ask, for example, "Какие параметры у TweenService:Create?". You can also paste code between two lines that contain only three backticks. Each tool call is printed as `[tool] …` and appended to `logs/tool_calls.jsonl`.

## Tests

```powershell
python -m pytest -q      # 74 offline tests: tools, validation, agent loop, guardrails, evaluation cases (scripted fake model)
npm test                 # starter checks from the instructor repository
npm run validate         # proposal / weekly report completeness
```

## Evaluation

`eval/cases.json` has 32 requests: 14 API lookups, 15 code checks, 3 questions that need no tool.

```powershell
python scripts/fetch_api_dump.py          # the real Roblox API dump (also needed for lookup cases in pytest)
python scripts/evaluate.py                # tools mode: runs the expected tool call of each case, checks the facts; no model
python scripts/evaluate.py --live         # live mode: real model chooses the tool; needs LLM_API_KEY
```

Results are written to `eval/results-<mode>.md`. Tools mode before the week 16 fix: 27/29 (`eval/results-tools-before-fix.md`), after: 29/29 (`eval/results-tools.md`). The lint cases also run in pytest (`tests/test_eval_cases.py`).

## Code map

| File | Role |
| --- | --- |
| `src/luau_helper/agent.py` | Agent loop: tool schemas to the model, tool calls executed, results back as `tool` messages, round limit |
| `src/luau_helper/llm.py` | Groq/OpenAI-compatible client. API failures become `LLMError`. |
| `src/luau_helper/tools/__init__.py` | Tool registry. `execute()` validates arguments and never raises. |
| `src/luau_helper/tools/api_lookup.py` | Tool 1 |
| `src/luau_helper/tools/luau_lint.py` | Tool 2 (comments and string contents are masked before the rules run) |
| `src/luau_helper/logs.py` | JSONL tool execution log |
| `src/luau_helper/__main__.py` | Terminal chat |
| `tests/` | pytest tests, fake model, small fixture cut from the real API dump |

## AI assistance

Claude (Anthropic; Claude Code and chat) was used as a coding assistant: first version of the code and tests, the evaluation script, the linter fix, and the weekly reports. The author ran everything locally, ran the live evaluation with his own Groq key, and is responsible for explaining the implementation. Details: `reports/final-report.md`.
