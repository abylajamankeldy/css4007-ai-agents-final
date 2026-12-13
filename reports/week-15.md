# Semester Week 15 Progress Report

## Completed Work

Week 15 is "Reliability and Guardrails". For level C this means failure handling, better validation and more tests. I worked on the agent loop (`src/luau_helper/agent.py`):

- **Input limit.** A message longer than 20 000 characters is rejected before the model is called.
- **Limits on tool use.** At most 3 tool calls per model reply and 4 tool rounds per question (the round limit already existed). Extra calls in one reply are not executed; each of them still gets a `tool` message with an error, because the API needs an answer for every tool call id.
- **Duplicate calls.** If the model asks for the same tool with the same arguments again in one question, the second call is not executed and the model is told to use the earlier result.
- **Result size.** A tool result is cut at 8 000 characters before it goes back to the model.
- **History size.** Only the last 20 messages are kept, so a long chat does not grow without limit.
- **Failures.** A model or client exception (not only `LLMError`) and a malformed model reply end the question with a friendly answer. The failed question is removed from the history, so the next question works normally.
- **Execution trace.** `AgentResult.trace` lists every step (model reply, tool call with its guard if one fired, final state). `python -m luau_helper --trace` prints it.
- **Tests.** 13 → 35 offline tests. New agent tests cover each limit, duplicates, unknown tool, arguments that are not a JSON object, truncation, unexpected exception, malformed reply, recovery after a failure and the trace. New tool tests check bad arguments for both tools (too long code, wrong context, unsafe class names) and line numbers of lint findings.
- `PROJECT.md` now lists these guardrails.

## Important Commits

- Commit hash: be1b996
- Description: Week 15: guardrails, input validation, execution trace, 22 new tests
- Link: https://github.com/abylajamankeldy/css4007-ai-agents-final/commit/be1b996

## Current Functionality

Everything from week 13 (chat in the terminal, two tools `lookup_roblox_api` and `lint_luau`, logs in `logs/tool_calls.jsonl`) plus the guardrails above. The agent never executes a tool that is not in the registry, never runs a tool with invalid arguments, and always ends a question with an answer, including when the model fails.

## Problems Encountered

- A model reply with several tool calls has to answer every call id, so the limit per step cannot simply skip the extra calls.
- Deciding what counts as a duplicate: the same tool with the same arguments, compared after sorting the JSON keys.
- The tests use a fake model, so they check the agent's behaviour but not how a real model reacts to the error messages.

## Solutions

- Extra and duplicate calls are answered with `{"ok": false, "error": ...}` and are logged like other tool calls, so the model sees why nothing was returned.
- The duplicate key is `(tool name, json.dumps(args, sort_keys=True))`.
- The real model is checked in the live evaluation planned for week 16.

## What I Learned

- A guardrail is code outside the model: limits and validation are enforced by the program, and the prompt only asks the model to behave.
- Every tool call must get a tool message in return, otherwise the next API request is invalid.
- Failures should end in a normal answer and a clean state, so one error does not damage the next question.
- A trace of steps makes it easier to see why the agent stopped.

## Next Week

Week 16 is evaluation: about 20 real requests against Groq with a table (tool chosen, arguments, answer matches the tool result, errors handled), then fixes for what the evaluation shows. I also need to check the live behaviour of the new guardrail messages with the real model.
