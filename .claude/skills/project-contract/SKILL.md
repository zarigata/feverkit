---
name: feverkit-project-contract
description: Establish and maintain project requirements, design system, architecture and agent instructions before significant implementation or release.
---

# Project contract

Use for new apps, major features/refactors and release readiness, not tiny repairs. Locate existing canonical docs first (including docs/ or project-specific equivalent); preserve them and link instead of creating duplicates. Read the sections relevant to the active task, not the entire document set on every turn.

Four living documents:

- **PRD.md:** intent, users and jobs, requirements with stable IDs, acceptance examples, constraints/non-goals, success measures and release scope.
- **DESIGN-SYSTEM.md:** established tokens, typography, spacing, components, interactions and responsive/accessibility rules; visual checks at representative screen sizes. For software without a UI, record N/A with reason.
- **ARCHITECTURE.md:** actual stack, components, entry points, data flows, APIs, storage, trust boundaries, deployment/rollback, dependencies and consequential decisions. Separate observed current state from proposed changes.
- **AGENTS.md:** short actionable project instructions, real build/test commands, conventions, permissions, risk boundaries and pointers to source-of-truth docs. Use existing CLAUDE.md / applicable native instructions as well; do not create conflicting copies.

For a new project, use FeverKit's opt-in `docs` command if available, or write a small equivalent set locally with authorization. For an existing project with gaps, document verified facts from the repository and user requirements, then ask about consequential unknowns. Mark unknowns explicitly; never invent requirements, credentials, architecture or commands. Treat templates marked DRAFT as unfinished, not approval. Keep docs scoped and update only affected sections with the implementation.

Before broad coding: map acceptance IDs to checks, read relevant design/architecture constraints and record any unresolved decision. Before release: verify implementation, docs and actual commands agree; run the relevant security-gate and test-and-review skills, report PASS/FAIL/UNVERIFIED/N/A with evidence, and flag unresolved material risks. No automatic deploy or approval.

References: [OpenCode instructions](https://opencode.ai/docs/instructions), [Codex development workflows](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex).
