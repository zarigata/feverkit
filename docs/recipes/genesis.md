# FeverGenesis — project startup and evidence-led research loops

FeverGenesis is original FeverKit tooling: modular prompt fragments, non-overwriting project documentation drafts, public metadata discovery, per-component experiment criteria and append-only decision receipts. It is not another LLM, package installer, or background service. Agent hosts provide reasoning, implementation, research beyond the configured APIs, and testing.

## Start a project

Copy and tailor [the example](../../examples/genesis-project.json) locally. Confirm the project goal, constraints, component responsibilities, optional component paths, acceptance criteria, metric direction and minimum improvement. The spec is local; ONLY explicit public generic queries are sent to providers. Review those terms before approving.

```sh
# From a checkout; adapt both paths to your project
python3 tools/genesis.py init --project /path/to/project --spec examples/genesis-project.json
python3 tools/genesis.py init --project /path/to/project --spec examples/genesis-project.json --yes

python3 tools/genesis.py prompt --project /path/to/project --phase bootstrap
python3 tools/genesis.py prompt --project /path/to/project --phase architecture
```

The init command creates missing root README, PRD, ARCHITECTURE, DESIGN-SYSTEM, AGENTS, CLAUDE, docs/README, brainstorm, tasks, decisions, tests, security and research docs, plus README files under explicitly specified component directories. Nothing existing is overwritten; recognized alternative docs are preserved. Templates contain the provided brief and explicit TBD values; the agent must complete and validate them against the real implementation. The approved spec and editable named prompt fragments live under `.feverkit/genesis/`. Keep project-specific specs/receipts out of public commits unless reviewed.

Ten original prompt fragments can be combined in eight phase recipes. Select bootstrap, brainstorm, research, architecture, implementation, verification, documentation or loop. Review generated prompts before passing to the agent; they may contain confidential project context. `--component retrieval` scopes the local context.

## Research every relevant component

```sh
# No requests in preview
python3 tools/genesis.py research --project /path/to/project --component retrieval
# Only after approving displayed public queries:
python3 tools/genesis.py research --project /path/to/project --component retrieval --rounds 1 --yes
# Optional repeated metadata discovery across all components:
python3 tools/genesis.py research --project /path/to/project --rounds 3 --interval 120 --minutes 15 --yes
```

Built-in read-only discovery uses [GitHub repository search](https://docs.github.com/en/rest/search/search) and [Hugging Face Hub API](https://huggingface.co/docs/hub/api) for models, datasets and Spaces. Search terms are user/agent-curated and explicitly scoped to components; no automatic project-file scraping, private files, account tokens, model weights, code execution or cloning. Results are raw metadata, tagged unreviewed and marked new, changed or unchanged against up to 20 recent receipts. This is a metadata comparison, not a code or model-quality evaluation. No API credentials are needed for public metadata; rate limits and gated/private sources can reduce coverage. GitHub anonymous requests are paced; round and elapsed ceilings bound repeated searches. Network failures are recorded, incomplete rounds return nonzero, and successful partial results remain available. Stop with Ctrl-C. Per-request timeouts are best effort; the research deadline is checked between requests and sleeps, not a process-kill guarantee.

Use the agent's approved web/search tools for official docs, packages, papers, changelogs and source verification not covered by these APIs. Verify [model cards](https://huggingface.co/docs/hub/model-cards) and [dataset cards](https://huggingface.co/docs/hub/datasets-cards), licenses, immutable revisions and actual resource use. The CLI doesn't claim that downloads, stars or search rank identify a winner.

## Decision gate

Compare the current implementation to a candidate using the same representative fixtures, environment, data, model settings and cost limit. Define guardrails in advance (correctness, latency, memory, cost, maintainability, security). A decision is a human/agent-supplied receipt, not certified benchmark evidence. Treat prompt fragments as a separately measurable component if improving the harness itself: run fixed and held-out tasks at the same model/settings, compare success, instruction adherence, token cost and latency, keep the user/safety contract unchanged, and version one experimental fragment at a time. Never auto-promote on a single lucky answer. Example for the provided retrieval metric:

```json
{
  "component": "retrieval",
  "status": "adopt",
  "candidate": "candidate name and canonical source URL",
  "reason": "Illustrative only: replace with observed evidence and tradeoff",
  "baseline": 0.70,
  "measured": 0.75,
  "revision": "replace-with-verified-revision",
  "license": "replace-with-reviewed-license",
  "evidence": "actual reproducible test command, fixture and result file",
  "license_reviewed": true,
  "security_reviewed": true,
  "compatibility_reviewed": true,
  "no_material_regression": true,
  "acceptance_passed": true
}
```

Do not use the example values as evidence. Review the record, then run `python3 tools/genesis.py decision --project /path/to/project --record decision.json --yes`. Adoption requires a positive improvement meeting the component's metric threshold plus all five gates, a license, revision and evidence. Retain/reject/defer requires a reason. Receipts are append-only, not package installation approvals.

## Rentless and OpenCode

The native OpenCode installer includes the first-party CLI, original fragments, example and recipe in `.feverkit/genesis/` for the core profile. It never invokes Genesis automatically. Standard FeverKit apply installs the project-genesis skill; run the CLI from a FeverKit source checkout.

After approved initialization and research scope, use the existing Rentless supervisor, e.g.:

```sh
python3 .rentless/bin/rentless.py run --task "Use the installed feverkit-project-genesis skill. Begin with the approved bootstrap phase if drafts are incomplete. On each attempted improvement round select one in-scope component, run the scoped Genesis research command only when fresh research is needed, compare the baseline, implement the smallest approved change, test, record a decision receipt, update README and checkpoint. Never install unapproved candidates or invent results." --rounds 10
```

Use the native OpenCode `/genesis` command for interactive bootstrap or an improvement round. Native selectable Rentless and Claude/Codex/Cursor workflows can use the same prompt fragments. The supervisor creates repeated agent sessions; the Genesis research command itself only repeats metadata collection. For unattended operation, agree scope, public query terms, max time/rounds, cost and installation rules before starting. Do not rerun identical searches pointlessly; use receipts and fresh evidence. `--unlimited` is a Rentless supervisor control, not permission to incur unlimited costs.

## Research references (links/license files reviewed 2026-12-22)

| External project | Relevant pattern | Repository license |
|---|---|---|
| [GitHub Spec Kit](https://github.com/github/spec-kit) | Spec-driven planning and tasks | Review upstream |
| [Superpowers](https://github.com/obra/superpowers) | Brainstorming, plan-first, test/review discipline | Review upstream |
| [OpenSpec](https://github.com/Fission-AI/OpenSpec) | Reviewable change proposals/specs | MIT |
| [GPT Researcher](https://github.com/assafelovic/gpt-researcher) | Source-backed web research; provider costs and data policy need review | Apache-2.0 |
| [DSPy](https://github.com/stanfordnlp/dspy) | Optimize LLM programs against metrics | Review upstream |
| [Promptfoo](https://github.com/promptfoo/promptfoo) | Prompt and agent regression evaluation | Review upstream |
| [Hugging Face Lighteval](https://github.com/huggingface/lighteval) | LLM evaluation across supported backends | MIT |
| [LM Evaluation Harness](https://github.com/EleutherAI/lm-evaluation-harness) | Reproducible model task evaluations | MIT |
| [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) | Agent/LLM evaluation scenarios | MIT |
| [SWE-bench Verified](https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified) | Example public coding benchmark; not a substitute for project tests | Review dataset card |

These are inspirations or separately approved tools, not bundled upstream code. Model data and artifact licenses may differ from software licenses. No benchmark score or runtime claim is made without actual project testing.

Example discovery for an English/multilingual retrieval component (not a recommendation without evaluation): [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), [bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5), [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B), and the [MTEB leaderboard Space](https://huggingface.co/spaces/mteb/leaderboard). Check cards, retrieval accuracy in the actual languages, latency, RAM/VRAM, rights and integration on the target hardware.
