# Semester Week 17 Progress Report

## Completed Work

Week 17 is the final submission (21–22 December 2026).

- **Live evaluation with the real model.** `python scripts/evaluate.py --live` was run on the 32 cases. The first run (19/32) showed a bug in my own evaluation script, not in the model: nine code-check requests such as "Check this clean script" carried the code only in the expected arguments and not in the text sent to the model, so the model had nothing to check. The script now sends the code in a fenced block, accepts equivalent arguments (L07, L12) and counts a failed API call as a failure with its error text (before, the three no-tool cases "passed" while every call had failed with `model_error`).
- **Rate limit.** The second run lost seven cases (C12–C15, N01–N03) to the free-tier Groq rate limit. The script now waits and retries, prints progress per case and has `--ids` to rerun selected cases.
- **Final documents.** `reports/final-report.md`, this report, `reports/week-14.md` (honest, no work that week) and `PROJECT.md` with the AI-use statement.

## Important Commits

- Commit hash: 739ea64
- Description: evaluate --live: report model API failures as failures with the error text
- Link: https://github.com/abylajamankeldy/css4007-ai-agents-final/commit/739ea64

- Commit hash: dfadc7f
- Description: evaluate --live: send the code with lint requests, accept equivalent arguments
- Link: https://github.com/abylajamankeldy/css4007-ai-agents-final/commit/dfadc7f

- Commit hash: b339dbd, dcb8a6a
- Description: rate-limit retry; progress output and `--ids`
- Link: https://github.com/abylajamankeldy/css4007-ai-agents-final/commit/dcb8a6a

## Current Functionality

Terminal chat with two tools chosen by the model, argument validation, a JSONL log, guardrails (limits, duplicate calls, input size, trace), 74 offline tests, and a repeatable evaluation in two modes (tools: 29/29; live: see the final report).

## Problems Encountered

- `python-dotenv` in my virtual environment was corrupted (null bytes) and had to be reinstalled.
- The first live run failed completely with `401 Invalid API Key`: the key in `.env` was wrong. The script reported this as 3 passed / 29 failed, which exposed the evaluation bug described above.
- The free Groq tier rate-limited the second run.

## Solutions

Reinstalled the package, replaced the key, fixed the evaluation script, added retry and progress output. Every change is a separate commit.

## What I Learned

- A failed API call must never count as a test result: it says nothing about the thing being tested.
- An evaluation can have bugs too; a result that looks bad (19/32) has to be analysed before the model or the tools are blamed.
- A live evaluation depends on external limits (rate limit), so the harness needs retries and a way to rerun a subset.

## Next Week

The project is submitted. Remaining: the oral defense and the unseen test.
