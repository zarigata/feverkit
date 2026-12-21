"""Opt-in, non-overwriting starter documents; no discovery of private content."""
from pathlib import Path

# Recognize conventional alternatives; the agent still checks project-specific docs.
TEMPLATES = {
    'PRD.md': (('PRD.md', 'PRODUCT-REQUIREMENTS.md', 'PRODUCT_REQUIREMENTS.md'), """# Product requirements (DRAFT)

> Incomplete scaffold. Fill from confirmed requirements; unknown is not approved.

## Purpose and users
- Problem / intended users / workflows: TBD
- Success measures: TBD

## Scope and non-goals
- Included / excluded / constraints: TBD

## Requirements and acceptance
| ID | User need / behavior | Acceptance example and expected result | Priority |
| --- | --- | --- | --- |
| R-01 | TBD | TBD | TBD |

## Release
- Risks, dependencies, accessibility/privacy requirements, unresolved decisions: TBD
- Acceptance evidence and release decision: TBD
"""),
    'DESIGN-SYSTEM.md': (('DESIGN-SYSTEM.md', 'DESIGN_SYSTEM.md'), """# Design system (DRAFT)

> Record existing approved design; do not invent branding. If no UI, mark N/A with reason.

## Visual tokens
- Palette and semantic contrast: TBD
- Typography, spacing, radii, elevation, icons: TBD

## Components and behavior
- Reusable components and states (idle, focus, loading, empty, error, disabled): TBD
- Responsive layouts, keyboard navigation, accessibility and motion: TBD
- Screens or storybook examples and visual verification commands: TBD
"""),
    'ARCHITECTURE.md': (('ARCHITECTURE.md', 'SYSTEM-ARCHITECTURE.md', 'SYSTEM_ARCHITECTURE.md'), """# Architecture (DRAFT)

> Separate observed current state from proposed design. Cite repository paths; omit secrets.

## System and boundaries
- Stack, versions, entry points and component responsibilities: TBD
- Data flows, external integrations and trust boundaries: TBD
- API/storage contracts, identity, tenancy and security controls: TBD

## Operation
- Local build/test, dependencies, deployment environments: TBD
- Failure handling, monitoring, migrations, backup/rollback: TBD

## Decisions
| Decision | Current evidence | Alternatives / tradeoffs | Status |
| --- | --- | --- | --- |
| TBD | TBD | TBD | Unknown |
"""),
    'AGENTS.md': (('AGENTS.md', 'AI-AGENTS.md', 'AI_AGENTS.md'), """# Project agent instructions (DRAFT)

Complete with project-specific facts and commands. Follow more specific nested instructions.
- Read the relevant requirements, design system and architecture docs or their existing equivalents.
- Before broad changes: state acceptance criteria, inspect the code, preserve existing work and clarify material ambiguity.
- Project conventions / directories / authorized boundaries: TBD
- Build, lint, typecheck, test and UI verification commands: TBD (discover from manifests; never invent success).
- Prefer small maintainable changes, reproduce bugs, run relevant checks and report gaps.
- For release, perform stack-aware security review and document evidence, risks and rollback.
- Do not expose secrets, install unreviewed software, push or deploy without explicit authorization.
"""),
}


def scaffold_docs(project: Path, execute: bool = False):
    """Dry-run by default; preserve all recognized documents, including symlinks."""
    if not project.is_dir():
        raise ValueError('Project directory does not exist')
    jobs = []
    for canonical, (aliases, body) in TEMPLATES.items():
        # Read no existing documents. Recognize root and docs/ filenames case-insensitively.
        # Do not follow a docs symlink: an external docs directory is not safe to inspect.
        found = []
        for folder in (project, project / 'docs'):
            if folder.is_symlink() or not folder.is_dir():
                continue
            names = {name.casefold() for name in aliases}
            found.extend(p for p in folder.iterdir() if p.name.casefold() in names)
        if found:
            print('PRESERVE', ', '.join(str(p.relative_to(project)) for p in sorted(found)))
            continue
        jobs.append((project / canonical, body))
    for path, body in jobs:
        print('CREATE' if execute else 'PLAN', path.name)
        if execute:
            # Exclusive creation protects even if a file appears after discovery.
            try:
                with path.open('x', encoding='utf-8') as handle:
                    handle.write(body)
            except FileExistsError:
                print('PRESERVE', path.name)
    if not execute:
        print('Preview only. Add --yes to create missing drafts.')
    else:
        print('Drafts are NOT approved requirements or release evidence.')
