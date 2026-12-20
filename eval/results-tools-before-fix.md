# Evaluation results (tools mode) — BEFORE the lint fix

Cases run: 29, passed: 27, failed: 2.

| id | tool | check | result |
|---|---|---|---|
| L01 | lookup_roblox_api | Какие параметры у TweenService:Create и что он возвращает? | PASS |
| L02 | lookup_roblox_api | Где объявлено событие Touched у Part? | PASS |
| L03 | lookup_roblox_api | Is Instance:Remove() still recommended? | PASS |
| L04 | lookup_roblox_api | What type is Players.LocalPlayer and where is it defined? | PASS |
| L05 | lookup_roblox_api | Есть ли у Instance метод Clone2? | PASS |
| L06 | lookup_roblox_api | Что есть у tweenservice? | PASS |
| L07 | lookup_roblox_api | Покажи класс TweenServce | PASS |
| L08 | lookup_roblox_api | How do I send data from the server to one client with a Remo | PASS |
| L09 | lookup_roblox_api | Какого типа Humanoid.Health? | PASS |
| L10 | lookup_roblox_api | Какое событие срабатывает, когда игрок заходит в игру? | PASS |
| L11 | lookup_roblox_api | Что умеет Debris? | PASS |
| L12 | lookup_roblox_api | Is CFrame a property of Part? | PASS |
| L13 | lookup_roblox_api | Как получить DataStore по имени? | PASS |
| L14 | lookup_roblox_api | Is there a class called SuperPart? | PASS |
| C01 | lint_luau | Check this server script: local p = game.Players.LocalPlayer | PASS |
| C02 | lint_luau | Check my code for old functions | PASS |
| C03 | lint_luau | Why does my game freeze? while true do print(1) end | PASS |
| C04 | lint_luau | Is this loop fine? while true do ... task.wait() end | PASS |
| C05 | lint_luau | Проверь: part.Touched:connect(f) | PASS |
| C06 | lint_luau | Check: part:Remove() | PASS |
| C07 | lint_luau | Check: Instance.new('Part', workspace) | PASS |
| C08 | lint_luau | Check this clean script | PASS |
| C09 | lint_luau | Check: a commented-out wait | PASS |
| C10 | lint_luau | Check: a string that contains 'wait(' | FAIL |
| C11 | lint_luau | Check: wait inside a block comment | FAIL |
| C12 | lint_luau | Check a client script with LocalPlayer | PASS |
| C13 | lint_luau | Check: loop, then wait afterwards | PASS |
| C14 | lint_luau | Check: loop yields with RunService | PASS |
| C15 | lint_luau | Check: wait is a method name, not the global | PASS |

## Failures

- **C10** (Check: a string that contains 'wait('): expected no findings, got [(1, 'deprecated-wait')]
- **C11** (Check: wait inside a block comment): expected no findings, got [(2, 'deprecated-wait'), (3, 'deprecated-spawn')]
