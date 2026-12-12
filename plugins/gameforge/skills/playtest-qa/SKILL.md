---
name: playtest-qa
description: Play and test a Godot game, collect visual evidence and fix regressions.
---

Map acceptance criteria to test cases and expected observable outcomes. Use installed Godot version; detect runner and command instead of assuming. Import headlessly with timeout, fail on parse/resource errors, run GUT or GdUnit4 with project's documented command. Launch real game in GUI or connected Godot MCP, capture screenshot before and after meaningful input, inspect image rather than infer from a path, and assert runtime state. Exercise the main loop, controls, camera/physics, menus, failure/restart, persistence, target aspect ratios, audio and performance as applicable. Record actual build/version, commands, exit status, stdout/stderr location, screenshots and observed outcomes. A headless run alone is not a visual pass; absent GUI means BLOCKED. Fix the smallest root cause, rerun affected case and regression suite. Stop after three failures without new evidence; report blocker and next command. Do not remove assertions or disable failing features to obtain a green result.
