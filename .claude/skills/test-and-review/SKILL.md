---
name: feverkit-test-and-review
description: Implement with tests, evidence, and independent review.
---

# Test And Review

Use this skill when the task matches its purpose. Adapt to the project; it is guidance, not executable code.

1. Record the expected behavior and reproduce the failure before editing. For bugs, prefer a check that fails for the predicted cause; if not feasible, record why and use a repeatable observation.
2. Write focused acceptance and regression checks, including an unchanged control where useful.
3. Make the smallest correct, maintainable implementation. Preserve unrelated code and user edits; reuse existing patterns. Do not sacrifice safety or readability to minimize line count.
4. Review every changed hunk against the task: remove speculative code and unnecessary complexity introduced by your own change. Check edge cases, security, resource usage, regressions, accessibility and logs; rerun affected checks after simplifying.
5. State exactly which commands passed, failed or could not run. Never manufacture success.
6. For UI changes, use actual browser/device screenshots where available; for games, test controls and rendering.
7. Report changed files, impact and rollback.

**Deliverable:** short evidence-based findings, changed files (if any), tests executed, risks, and next steps.
