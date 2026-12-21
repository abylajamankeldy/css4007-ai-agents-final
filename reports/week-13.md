# Semester Week 13 Progress Report

## Completed Work

Week 13 is "Tool Integration" (level C: at least two tools, tool selection by the model, real tool execution).

- Two tools: `lookup_roblox_api` (facts about Roblox classes and members from the official API dump, with inheritance and "did you mean") and `lint_luau` (rule-based check of Luau code).
- Tool registry with argument validation: `execute()` checks the arguments and never raises; errors come back as `ok: false`.
- Agent loop: the tool schemas are sent to the model (Groq, `openai/gpt-oss-120b`), the model chooses, the tool runs, the result goes back to the model as a `tool` message.
- JSONL log of every tool call (`logs/tool_calls.jsonl`).
- 13 offline tests (tools, validation, loop with a scripted fake model) and a GitHub Actions workflow.

## Important Commits

- Commit hash: 31e535a
- Description: Luau Helper: Groq client, two tools, agent loop, logs, tests, CI
- Link: https://github.com/abylajamankeldy/css4007-ai-agents-final/commit/31e535a

## Current Functionality

Terminal chat. The model decides whether to call a tool; `[tool] ...` lines show which tool and arguments were used.

## Problems Encountered

The proposal and the reports for weeks 10–12 were submitted late (also on 29 November); this week's commit contains the first working code of the project.

## Solutions

Reports for the missed weeks state this directly and do not claim work in those weeks.

## What I Learned

How tool calling works: the model returns a tool name and JSON arguments, my code validates and executes them, and the result is returned as a message. Argument validation belongs in the code, not in the prompt.

## Next Week

Complete the tool-calling workflow and tool error handling (week 14 plan); in practice this was done in weeks 15–16.
