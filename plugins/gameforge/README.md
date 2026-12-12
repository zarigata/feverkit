# FeverKit GameForge (Cursor)
A first-party native Cursor plugin (not a VS Code extension), using the [official plugin template](https://github.com/cursor/plugin-template). Four skills, three commands, three specialist agent definitions, a scoped rule, and an offline GLB helper. The coding model remains Cursor's selected model; no separate LLM is bundled.

## Install
In a Cursor version supporting plugins, use Customize / Plugins to import the FeverKit GitHub marketplace repository (https://github.com/zarigata/feverkit), then select GameForge. If remote import is unavailable, use the plugin development/local-folder workflow for this directory. For older clients, copy the skills to .cursor/skills and the rule to .cursor/rules in your project after reviewing them; use the commands as prompts. Do not overwrite existing files. See https://github.com/cursor/plugins for format and client guidance. The native plugin and integrations have not yet been smoke-tested in Cursor.

Open a Godot project or an empty game folder. Use /gameforge-build, /gameforge-assets or /gameforge-test (or select the corresponding plugin command from Cursor). Tell the agent your genre, target platform and desired art style. It should record intent and build a playable slice with evidence, not simply generate a design document.

## Optional real engine / art integrations
Godot MCP Toolkit: https://github.com/NPGameDev/godot-mcp-toolkit . Follow its matching release instructions, enable its Godot editor addon, and inspect the generated MCP client entry. For Cursor merge that reviewed entry into .cursor/mcp.json (project scope). Node 22+ required for the current npm bridge; prefer the version pinned by the addon. Start read-only for inspection; enable writes only for the authorized project. Use its runtime input/screenshots tools when supported.

MCP for Blender: https://github.com/ahujasid/mcp-for-blender . Install the reviewed matching release and enable its Blender addon; use the upstream Cursor client instructions. Prefer a pinned version or installed absolute executable. Localhost only; keep permissions explicit. The plugin does not automatically launch unpinned package managers or mutate your MCP settings. See examples/mcp.example.json for command shape only (replace versions before use).

Use GUT or GdUnit4, GDScript Toolkit, Terrain3D, Cyclops, Godot Voxel, official demo projects and Khronos glTF Validator selectively; the FeverKit game profile lists all ten.

## Offline asset helper
From the plugin folder:
```sh
python3 scripts/generate_glb.py examples/crate.json /path/to/game/assets/props/crate.glb
```
The output is a real GLB 2.0 file with geometry, normals, indexed triangles, materials and nodes. It refuses to overwrite existing files. For complex/organic/rigged art use Blender; the helper creates simple modular props only. Import the GLB in Godot and inspect visuals/collisions. The sample is original procedural geometry, not a downloaded model.

## Completion standard
Persist brief, plan, state, asset provenance and evidence under .gameforge/ in the target project. Require a playable vertical slice, actual engine import, tests and visual review; report unavailable tools and untested targets. The plugin is guidance and tooling, not a guarantee that an LLM will autonomously create a finished game.

## First-party Observer MCP

Use [GameForge Observer](observer/README.md) for owned game execution, live runtime state, screenshots, input, FPS/memory, console diagnostics and non-visual X-ray. Complement it with editor MCP and Blender for deeper authoring.
