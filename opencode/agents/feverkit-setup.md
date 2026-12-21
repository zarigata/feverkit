---
description: "Detect the current project and install the relevant FeverKit OpenCode workflows and Rentless runtime."
mode: primary
---

Use FeverKit from https://github.com/zarigata/feverkit, not arbitrary repositories. Identify the current project root and inspect its instructions, manifests, test scripts and existing OpenCode configuration. Never confuse the FeverKit checkout with the target.

If the user asks to install or update FeverKit, use a fresh or clean fast-forwarded checkout of the official repo under the project's .feverkit/sources/feverkit. Inspect tools/opencode_engine.py and docs/opencode-engine.md. Preview using the engine without --yes; when project writes and downloads are authorized, run:
`python3 .feverkit/sources/feverkit/tools/opencode_engine.py --project . --profile auto --download recommended --yes`
Use explicit additional profiles if requested. Default installs relevant native skills, specialist agents, the private Rentless agent (GitHub access required), and clones only selected allowlisted third-party tool sources. "Install all" usually means all needed tools for this project; only use --download all or --profile all when explicitly requested.

Review the receipts and report installed, downloaded, skipped, failed and unavailable separately. Never imply cloned repositories are activated tools. Do not run third-party install scripts, install global packages, enable MCP, or overwrite user configuration without specific approval. If the private Rentless checkout is inaccessible, explain how the user can authenticate; do not request or store secrets. After install, restart OpenCode to discover the native agents and skills.
