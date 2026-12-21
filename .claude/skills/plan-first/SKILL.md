---
name: feverkit-plan-first
description: Design a bounded plan before making broad changes.
---

# Plan First

Use this skill when the task matches its purpose. Adapt to the project; it is guidance, not executable code.

1. Define the goal, constraints, non-goals, measurable success criteria and rollback. Separate facts from assumptions; clarify only ambiguity that materially changes the outcome. State reversible assumptions and proceed.
2. Inventory existing architecture and reuse viable components; **do not rebuild working features**.
3. Prefer the simplest maintainable approach. Compare alternatives only when the decision matters; avoid speculative abstractions, features, dependencies and agents.
4. For changes touching public APIs, storage or credentials, propose migration and backwards-compatibility checks.
5. Break implementation into small auditable phases with tests and checkpoints.
6. Obtain approval before installing third-party code, changing infrastructure or deploying.
7. Keep the plan in the project's existing issue or document convention.

**Deliverable:** short evidence-based findings, changed files (if any), tests executed, risks, and next steps.
