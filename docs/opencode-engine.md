# FeverKit OpenCode Engine

FeverKit has a native project-scoped OpenCode setup engine. It selects from the existing canonical manifests, copies the first-party skills and specialist agents for the detected stack, downloads relevant external tool source repositories, and installs the authenticated private Rentless supervisor. It does not copy private Rentless code into this public repository.

## One command after clone

Run from your current project:

```sh
git clone https://github.com/zarigata/feverkit.git .feverkit/sources/feverkit
python3 .feverkit/sources/feverkit/tools/opencode_engine.py --project . --profile auto --download recommended --yes
```

To preview omit `--yes`. For a checkout elsewhere, use its absolute path. Repeat the engine after updating its source; Rentless automatically refreshes the official first-party checkouts on each supervised invocation. The private Rentless repository requires an authenticated GitHub account with access. Configure Git's credential helper outside the project; never paste tokens into a prompt. Use `--no-rentless` for native FeverKit only.

After restarting OpenCode, select the **feverkit-setup** agent or use `/feverkit`. For initial bootstrap give a coding agent this message:

> Inspect my current project. Clone the official FeverKit repo to .feverkit/sources/feverkit (or fast-forward the clean existing checkout). Read docs/opencode-engine.md and run its setup engine with --project . --profile auto --download recommended --yes. Install Rentless too. Keep everything project-local, do not execute third-party installers or change my global environment, and tell me exactly what was installed, downloaded or failed.

## Selection policy

- Always include core planning, testing, repository scouting and security skills.
- Detect root application/framework/container/agent/firmware markers. Use explicit profiles for ambiguous or nested/monorepo stacks, SaaS, robotics, marketing, or career work. Multiple profiles are supported.
- Recommended downloads are purposefully small: core planning/context/security, frontend tests and UI critique for fullstack, Godot-specific MCP/testing/lint/asset sources when project.godot exists, evaluation/routing for agent projects, and scanning for DevOps. Python/Node markers add Ruff/Biome respectively. Godot gets a first-party GameForge Observer copy, but it must be intentionally configured before use.
- `--profile auto --download all` downloads all non-reference catalog entries that are applicable to detected profiles. Use sparingly; some candidates are alternatives or large, not mandatory.
- `--download none` installs only native files and, unless disabled, Rentless.
- `--tool TOOL_ID` adds a specific allowlisted catalog item; repeat as needed.
- `--profile all` selects all profiles, only for intentional broad exploration.

Examples:

```sh
python3 .feverkit/sources/feverkit/tools/opencode_engine.py --project . --profile game --download recommended --yes
python3 .feverkit/sources/feverkit/tools/opencode_engine.py --project . --profile fullstack,saas --tool playwright-mcp --yes
python3 .feverkit/sources/feverkit/tools/opencode_engine.py --project . --profile auto --download none --no-rentless --yes
```

## Project layout after setup

```text
.opencode/
  agents/feverkit-*.md         Native specialist subagents + setup agent
  agents/rentless.md           Primary Rentless agent (private repo)
  commands/feverkit.md        Native command
  commands/rentless.md        Native command
  skills/feverkit-*/SKILL.md   First-party workflow instructions
  skills/rentless-super/      Private skill
.feverkit/
  opencode-plan.json          Selected profiles, files and downloads
  opencode-receipt.json       Download status, origin and commit SHA
  opencode-files.json         Hash ownership for safe file upgrades
  sources/feverkit/           Official source checkout
  sources/rentless-super/     Private source checkout
  vendor/<catalog-id>/        Downloaded third-party repositories
  gameforge/                  Optional Godot observer + asset generator source
.rentless/
  bin/rentless.py             Foreground loop supervisor
  install.json                Managed file hashes
  runs/<run-id>/              Task state and per-round evidence
```

The engine never overwrites an unmanaged or locally customized native agent/skill. Existing vendor checkouts are preserved only when clean and the origin matches the catalog URL. Existing vendor revisions are recorded, not silently upgraded; review/update separately. Previously installed native files are retained when switching profiles, rather than deleting potentially customized files. It does not rewrite opencode.json, enable MCPs or install Python/NPM packages system-wide.

### Optional Godot live MCP (explicit activation)

Once the engine copies the first-party GameForge observer, review its README and use the following from your game root if you authorize modifying the debug-only Godot autoload and registering a local MCP. The OpenCode V2 CLI writes its own project MCP configuration; check your CLI version and help first.

```sh
python3 .feverkit/gameforge/observer/server.py --project "$PWD" --install
opencode mcp add gameforge-observer -- python3 "$PWD/.feverkit/gameforge/observer/server.py" --project "$PWD"
opencode mcp list
```

Playtest in a disposable/debug project first. The setup engine does not launch the game or enable this tool automatically.

## Working with Rentless

The native `rentless` OpenCode agent plans, crafts, verifies and reviews. For an actual multi-session workflow use the installed supervisor:

```sh
python3 .rentless/bin/rentless.py run --task "Implement and test feature X" --rounds 10
python3 .rentless/bin/rentless.py run --task "Continue finding edge cases and fixing regressions" --minutes 180 --mode unlimited
python3 .rentless/bin/rentless.py run --task "Improve the project within scope" --unlimited
```

Each supervisor invocation refreshes the official sources and detects the target again (unless `--offline`). Ctrl-C stops; use the run ID plus `--resume RUN_ID --rounds N` to resume. Downloading source code is not proof a tool is usable. Read the receipt. If a necessary upstream installer/dependency/MCP activation is needed, review its exact version, permissions, scripts and license, then obtain authorization before executing. The engine never auto-runs arbitrary third-party code.

## Tests

`python3 -m unittest discover -s tests -v` includes preview, native install, repeatability, profile selection, mocked download/activation boundaries, partial-failure receipts and symlink safety. Live GitHub credentials, upstream runtime installations and OpenCode provider calls are not required by the offline suite.
