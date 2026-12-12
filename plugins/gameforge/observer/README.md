# GameForge Observer MCP (0.1.0)
First-party local Python stdio MCP server and debug-only Godot 4 runtime autoload. No Python packages, network listener, cloud API or global desktop input required. Inspired by the capabilities of [Godot MCP Toolkit](https://github.com/NPGameDev/godot-mcp-toolkit), [Godot MCP](https://github.com/Coding-Solo/godot-mcp), [Playwright MCP](https://github.com/microsoft/playwright-mcp), [MCP for Blender](https://github.com/ahujasid/mcp-for-blender), and [PyAutoGUI](https://github.com/asweigart/pyautogui). Independently implemented; no upstream source copied. These projects remain useful; Observer is not yet proven to exceed their breadth.

## Install explicitly
Requires Python 3.10+ and Godot 4.x, recommended 4.4+. Close the Godot editor or save changes before modifying project.godot. Use a clean git checkpoint.
```sh
python3 /absolute/feverkit/plugins/gameforge/observer/server.py --project /absolute/game --install
```
This installs one autoload and backs up project.godot; nothing downloads. Restore the backup/remove the autoload and addon to uninstall (review subsequent project edits first). The autoload is inert without an Observer-owned debug process and environment variable. Do not ship the addon in production.

## Client configuration
Cursor project .cursor/mcp.json, Claude Code .mcp.json, and other stdio MCP clients with the same shape (merge rather than overwrite):
```json
{"mcpServers":{"gameforge-observer":{"command":"python3","args":["/absolute/feverkit/plugins/gameforge/observer/server.py","--project","/absolute/game"]}}}
```
Claude Code CLI: `claude mcp add gameforge-observer -- python3 /absolute/feverkit/plugins/gameforge/observer/server.py --project /absolute/game`
Codex CLI: `codex mcp add gameforge-observer -- python3 /absolute/feverkit/plugins/gameforge/observer/server.py --project /absolute/game`
Use --godot /absolute/Godot executable if discovery fails. Use an absolute Python executable if GUI PATH differs; Windows paths need JSON escaping. Restart/reload the MCP client. Client-specific registration and image support vary.

## Workflow
1. observer_status, observer_install (if approved), observer_import, observer_launch.
2. observer_snapshot for structured state; observer_screenshot for actual rendered PNG and optional image content; observer_input for keyboard/action/click/move. The process is owned by this server; no attaching to arbitrary desktop apps.
3. If a vision model is absent or a visual fix repeats, use observer_xray at the problem coordinate. Combine overlapping Control and projected mesh bounds, visibility, UI clipping, focus, mouse filter, z-index, collision masks, scene/script provenance, source lines and logs. Compare snapshots before/after input. Coordinates are viewport coordinates, not resized PNG pixels; screenshot metadata contains both sizes. Overlap is a candidate, not proof of occlusion, rendering order or actual click interception.
4. observer_profile samples real engine FPS, frame intervals, memory, render counters and node counts; observer_logs shows console tail. Zero counters can mean unavailable metrics, especially headless. Not GPU timing or a full profiler trace. observer_assert gives concrete pass/fail observations, not automatic subjective visual scores.
5. observer_files and observer_read expose bounded project source and asset inventory. observer_asset makes real original modular GLB geometry via the first-party generator, without overwrite; for complex rigged art use Blender with the existing GameForge skill. Import and check actual game placement before claiming success.
6. observer_diagnose combines runtime state, suspicious controls and console errors. Fix source with your coding agent, restart/reimport as needed, repeat input and compare evidence. observer_stop stops only its owned process.

## Design tradeoffs
Runtime mailbox is a private temporary directory inherited by the launched game, with random request names and atomic response publication; same-user malicious processes are outside the threat model. No arbitrary eval, unrestricted shell or external uploads. Source paths are allowlisted and symlinks rejected; review game code before executing it. MCP client permissions still matter. PNGs are stored in .gameforge/evidence; ignore this directory if desired. Console temporary files are removed on server exit. Do not expose this server to remote untrusted clients.

## Known limits / roadmap
This initial implementation covers runtime rather than full editor mutation. It does not attach to an independently launched Godot editor, implement GPU frame capture, exact pixel occlusion, accessibility trees for custom-drawn UI, input recording/replay, arbitrary asset generation, Blender control directly, or non-Godot runtime adapters. Projected mesh boxes are approximate (near-plane clipping, subviewports, occlusion, transparent materials). A text-only model can diagnose structure but cannot verify aesthetics. Native editor tooling and Blender MCP remain complementary. No universal best-MCP claim without comparative benchmarks. See tests and CI; real rendered screenshot/interactive workflows need a graphical smoke test.

## Runtime CI
The separate Observer Godot workflow downloads the official pinned Godot 4.4.1 Linux binary, starts a temporary fixture, verifies live node data, key and action input, X-ray, profiling, GLB creation, and confirms headless screenshot failure is explicit. This does not replace graphical cross-platform testing.

Use observer_checkpoint before a failing interaction and observer_compare afterward to see observed node changes, text, positions, focus and metrics without a vision model. Baselines are bounded and retained in server memory, including across owned game restarts. Sprite2D bounds are also included. Snapshot truncation is reported.
