# Semester Week 16 Progress Report

## Completed Work

Week 16 is "Evaluation and Improvement": run the tests, record results, analyse failures, improve the code, update the documentation.

- **Evaluation set.** `eval/cases.json` has 32 requests: 14 API lookups (parameters, inheritance, deprecation, types, unknown names), 15 code checks (each lint rule, clean code, edge cases) and 3 questions that need no tool.
- **Evaluation script.** `scripts/evaluate.py` has two modes:
  - tools mode (no model): runs the expected tool call of each case against the real tools and the real Roblox API dump (978 classes) and checks the facts (defined-in class, parameter names, return type, tags, line numbers of findings);
  - `--live` mode: sends the request to the real model and checks which tool it chose and with which arguments.
- **Results of tools mode.** First run: 27 of 29 passed (`eval/results-tools-before-fix.md`). After the fix: 29 of 29 (`eval/results-tools.md`).
- **Failures analysed and fixed.** Both failures were false positives of `lint_luau`: it reported `wait(` and `spawn(` that were inside a string (C10) or inside a `--[[ ... ]]` block comment (C11). The old code only removed `--` to the end of the line. The linter now masks comments and string contents (short strings with escapes, long strings, block comments with `=` levels) before the rules run. Line numbers do not change.
- **Tests.** 35 → 74 offline tests: regressions for strings, comments, escaped quotes, unterminated strings; line numbers after masking; the evaluation cases also run as pytest tests (lint cases always, lookup cases when `data/api-dump.json` exists).
- **Documentation.** `PROJECT.md` has an Evaluation section and the new test count.

## Important Commits

- Commit hash: 1430f6f
- Description: Week 16: evaluation set (32 cases), evaluate.py, fix lint false positives in strings and comments
- Link: https://github.com/abylajamankeldy/css4007-ai-agents-final/commit/1430f6f

## Current Functionality

Chat in the terminal with two tools (`lookup_roblox_api`, `lint_luau`), the guardrails from week 15 (limits, duplicate calls, input size, trace), and now a repeatable evaluation. Tools mode passes 29 of 29 cases and `python -m pytest -q` passes 74 tests.

## Problems Encountered

- The tools-mode evaluation checks the tools, not the model. Whether the model chooses the right tool and arguments for the 32 requests is measured only by `--live` mode. I have not run it yet: it needs a Groq key and the run has not been done. The week 16 table of live results is therefore **not** part of this report.
- Expected values in the cases came from my knowledge of the Roblox API and were checked against the dump; a wrong expectation would look like a tool failure. All 14 lookup cases agreed with the dump.
- The linter is still regex-based, so it does not understand Luau syntax fully (for example a `while true do` loop that yields only inside a called function is reported).

## Solutions

- The evaluation cases are saved in the repository, so the live run can be repeated with one command and compared with tools mode.
- The masking scanner is small and tested on edge cases instead of adding a full Luau parser.
- Known limits of the linter are documented here and are a possible topic for the defense.

## What I Learned

- An evaluation set finds bugs that unit tests written by the same person do not: I had not thought of `wait(` inside a string when I wrote the rules.
- It is useful to separate "does the tool give correct facts" from "does the model choose the tool", because the failures need different fixes.
- Keeping the "before" results next to the "after" results makes the improvement visible.
- Regex rules need the input cleaned first (comments and strings), otherwise they match text that is not code.

## Next Week

Week 17 is the final submission and defense. Remaining work: run `python scripts/evaluate.py --live` with the Groq key and record the table with the failures, fix what it shows, update `PROJECT.md` (final README, AI-use statement, demo script), run the full test suite and note the final commit hash.
