# Final Report

## Fork URL and Final Commit Hash

- Fork: https://github.com/abylajamankeldy/css4007-ai-agents-final
- Last code commit before this report: `dcb8a6a` (the final submitted commit is the head of `main` at submission; `git log -1` shows it).

## Demonstrated Level and Functionality

Level **C** (an agent that chooses and uses tools). **Luau Helper** is a terminal chat for Roblox developers. The model (Groq, `openai/gpt-oss-120b`) decides whether to answer directly or to call a tool:

- `lookup_roblox_api(class_name, member?)` – facts about the Roblox engine API from the official API dump (978 classes): parameters, return or value type, the class where a member is defined (inheritance is followed), tags such as Deprecated, and "did you mean" for unknown names.
- `lint_luau(code, context?)` – rule-based check of Luau code: deprecated `wait`/`spawn`/`delay`, `:connect`, `:Remove`, `Instance.new` with a parent argument, `LocalPlayer` in a server script, `while true do` without a yield.

Also implemented: argument validation (`validate_args`), tool errors returned as `ok: false` and explained to the user, a JSONL log of every tool call, and several guardrails from the A-level list (see below). I do not claim A level: there is no multi-step planning state and no research paper.

## Setup and Execution

See `PROJECT.md`. Short version (Python 3.12+, PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env                  # put the Groq key into LLM_API_KEY
python scripts/fetch_api_dump.py        # downloads data/api-dump.json
$env:PYTHONPATH = "src"
python -m luau_helper --trace           # chat; --trace prints the steps of each question
python -m pytest -q                     # 74 tests
python scripts/evaluate.py              # tools mode, 29 cases
python scripts/evaluate.py --live       # real model, 32 cases
```

`.env` is in `.gitignore`; no key is committed.

## Architecture and Decisions

`User → model → tool choice → argument validation → tool execution → log → model → answer`, at most 4 tool rounds. Files: `agent.py` (loop and guardrails), `llm.py` (client; every API failure becomes `LLMError`), `tools/__init__.py` (registry; `execute()` never raises), `tools/api_lookup.py`, `tools/luau_lint.py`, `logs.py`, `__main__.py`.

Decisions:
- **Facts come from the tool, not from the model.** The system prompt tells the model to answer API questions from `lookup_roblox_api` only; the tool reads the real dump.
- **The tools do not call the model**, so they can be tested without network.
- **A fake scripted model** is used in the 74 tests, so tests are fast and deterministic.
- **The linter is regex-based on purpose** (small, testable). Comments and string contents are masked first so that `wait(` inside a string or comment is not reported. A full Luau parser was out of scope.
- **Guardrails**: input over 20 000 characters is rejected before the model is called; at most 3 tool calls per model reply and 4 rounds per question (the last round has no tools); a repeated identical tool call is not executed again; tool results are cut at 8 000 characters before going to the model; the history keeps the last 20 messages; any model failure ends the question with a friendly answer and the chat continues.

## Evaluation Results and Limitations

`eval/cases.json`: 32 requests (14 API lookups, 15 code checks, 3 that need no tool).

- **Tools mode (no model).** First run 27/29: two false positives of the linter (`wait(` inside a string, C10, and inside a block comment, C11). Fixed with masking; result 29/29 (`eval/results-tools-before-fix.md`, `eval/results-tools.md`). Regression tests were added; the test count went 13 → 35 → 74.
- **Live mode (real model).**
  - Run 1: 19/32. Nine of the failures were a bug in my evaluation script (the code of the lint cases was not sent to the model), two were too strict expectations (L07: the model corrected the typo itself; L12: `CFrame` is declared in `BasePart`). I fixed the script, not the model.
  - Run 2, after the fix: 24 of 32 passed, one real miss, seven not evaluated. **L08** ("How do I send data from the server to one client with a RemoteEvent?") – the model answered from its own knowledge and did not call `lookup_roblox_api`. C12–C15 and N01–N03 failed with `rate limit reached` (free Groq tier); that is not a statement about the model, and the script now retries on this error.
  - I have not recorded one clean run of all 32 cases without rate-limit gaps. The numbers above are what the runs showed.

Limitations: the linter does not understand Luau syntax fully (a `while true do` loop that yields only inside a called function is still reported); the model sometimes answers "how do I" questions without checking the API (L08); the system prompt was not tuned after the live run.

## Tool Selection Evidence (C/A)

The model chooses the tool by itself; there is no keyword routing in the code (`agent.py` only offers the tool schemas). Evidence:
- `logs/tool_calls.jsonl` (written locally by each chat) records tool name, arguments, result status and time for each call.
- `python -m luau_helper --trace` prints the steps, for example: `model_reply (tools_offered, 1 tool call) → tool_call lookup_roblox_api ok → model_reply (0 tool calls) → answered`.
- `python scripts/evaluate.py --live` compares the tool the model chose with the expected tool for 32 requests, including 3 requests where no tool is expected. Result: see the previous section.
- Tool execution examples: `TweenService.Create` → parameters `instance`, `tweenInfo`, `propertyTable`, returns `Tween`; `Part.Touched` is defined in `BasePart`; `Instance.Clone2` → `did_you_mean: Clone`; a server script with `LocalPlayer`, `wait` and `while true do` without a yield gives three findings.

## State, Multi-step Trace, and Guardrails (A)

Not an A-level submission. The guardrails listed above are implemented and covered by 22 tests added in week 15 (round limit, call limit per step, input size, history trimming, result truncation, duplicate calls, model failure, trace order).

## Research Paper and Presentation (A)

Not applicable (level C).

## AI Assistance Disclosure

I used **Claude (Anthropic; Claude Code and the Claude chat)** as a coding assistant. It wrote most of the first version of the code and tests, the evaluation script and the weekly reports, and it fixed the linter bug and the evaluation-script bugs described above, working in my repository fork. My own work: choosing the project and level, setting up the Groq key and the environment, running the code and the tests on my computer, running the live evaluation, finding and reporting the errors that appeared (corrupted `python-dotenv`, invalid API key, rate limit), and studying the code with explanation videos made with Claude before the defense. I am responsible for being able to explain the implementation; generated code was run and tested, not only read. The weekly commit dates are the real dates; week 14 has no commits.
