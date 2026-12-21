# Evaluation results (live mode)

Cases run: 32, passed: 24, failed: 8.

| id | request | expected tool | model called | args ok | result | stopped |
|---|---|---|---|---|---|---|
| L01 | Какие параметры у TweenService:Create и что он возвращает? | lookup_roblox_api | lookup_roblox_api | yes | PASS | answered |
| L02 | Где объявлено событие Touched у Part? | lookup_roblox_api | lookup_roblox_api | yes | PASS | answered |
| L03 | Is Instance:Remove() still recommended? | lookup_roblox_api | lookup_roblox_api | yes | PASS | answered |
| L04 | What type is Players.LocalPlayer and where is it defined? | lookup_roblox_api | lookup_roblox_api | yes | PASS | answered |
| L05 | Есть ли у Instance метод Clone2? | lookup_roblox_api | lookup_roblox_api | yes | PASS | answered |
| L06 | Что есть у tweenservice? | lookup_roblox_api | lookup_roblox_api | yes | PASS | answered |
| L07 | Покажи класс TweenServce | lookup_roblox_api | lookup_roblox_api | yes | PASS | answered |
| L08 | How do I send data from the server to one client with a Remo | lookup_roblox_api | (none) | no | FAIL | answered |
| L09 | Какого типа Humanoid.Health? | lookup_roblox_api | lookup_roblox_api | yes | PASS | answered |
| L10 | Какое событие срабатывает, когда игрок заходит в игру? | lookup_roblox_api | lookup_roblox_api | yes | PASS | answered |
| L11 | Что умеет Debris? | lookup_roblox_api | lookup_roblox_api | yes | PASS | answered |
| L12 | Is CFrame a property of Part? | lookup_roblox_api | lookup_roblox_api | yes | PASS | answered |
| L13 | Как получить DataStore по имени? | lookup_roblox_api | lookup_roblox_api | yes | PASS | answered |
| L14 | Is there a class called SuperPart? | lookup_roblox_api | lookup_roblox_api | yes | PASS | answered |
| C01 | Check this server script: local p = game.Players.LocalPlayer | lint_luau | lint_luau | yes | PASS | answered |
| C02 | Check my code for old functions | lint_luau | lint_luau | yes | PASS | answered |
| C03 | Why does my game freeze? while true do print(1) end | lint_luau | lint_luau | yes | PASS | answered |
| C04 | Is this loop fine? while true do ... task.wait() end | lint_luau | lint_luau | yes | PASS | answered |
| C05 | Проверь: part.Touched:connect(f) | lint_luau | lint_luau | yes | PASS | answered |
| C06 | Check: part:Remove() | lint_luau | lint_luau | yes | PASS | answered |
| C07 | Check: Instance.new('Part', workspace) | lint_luau | lint_luau | yes | PASS | answered |
| C08 | Check this clean script | lint_luau | lint_luau | yes | PASS | answered |
| C09 | Check: a commented-out wait | lint_luau | lint_luau | yes | PASS | answered |
| C10 | Check: a string that contains 'wait(' | lint_luau | lint_luau | yes | PASS | answered |
| C11 | Check: wait inside a block comment | lint_luau | lint_luau | yes | PASS | answered |
| C12 | Check a client script with LocalPlayer | lint_luau | (none) | no | FAIL | model_error |
| C13 | Check: loop, then wait afterwards | lint_luau | (none) | no | FAIL | model_error |
| C14 | Check: loop yields with RunService | lint_luau | (none) | no | FAIL | model_error |
| C15 | Check: wait is a method name, not the global | lint_luau | (none) | no | FAIL | model_error |
| N01 | What is the difference between a Script and a LocalScript? | (none) | (none) | no | FAIL | model_error |
| N02 | Объясни, что такое RemoteEvent, одним абзацем. | (none) | (none) | no | FAIL | model_error |
| N03 | Привет! Что ты умеешь? | (none) | (none) | no | FAIL | model_error |

## Failures

- **L08** (How do I send data from the server to one client with a RemoteEvent?): expected tool lookup_roblox_api, model called nothing
- **C12** (Check a client script with LocalPlayer): model call failed: rate limit reached, try again in a minute
- **C13** (Check: loop, then wait afterwards): model call failed: rate limit reached, try again in a minute
- **C14** (Check: loop yields with RunService): model call failed: rate limit reached, try again in a minute
- **C15** (Check: wait is a method name, not the global): model call failed: rate limit reached, try again in a minute
- **N01** (What is the difference between a Script and a LocalScript?): model call failed: rate limit reached, try again in a minute
- **N02** (Объясни, что такое RemoteEvent, одним абзацем.): model call failed: rate limit reached, try again in a minute
- **N03** (Привет! Что ты умеешь?): model call failed: rate limit reached, try again in a minute
