# NexDuctor Product Knowledge Base

> A curated knowledge base that feeds the NexDuctor spec factory with the conventions, vocabulary, and quality bar required to turn thin PRDs into well-formed Epics, Features, and User Stories.

## What this repo is

The Product Knowledge Base (PKB) is the source of truth that the spec factory injects into every LLM prompt as enrichment context. Without it, the model has no way to know what a "good" Epic looks like for this organization — it would either hallucinate conventions or stop to ask clarifying questions for context that is, in fact, already documented. With it, the model can:

- Spot gaps in a thin PRD before any work begins.
- Produce specs that match NexDuctor's house style (Epic → Feature → User Story).
- Apply org-specific conventions (monorepo layout, Postgres + SQLite-for-tests, mandatory PR tests).

In this POC version the PKB is hand-edited markdown. The production target is vector search over a real knowledge base.

## Repository contents

| File               | Purpose                                                                  |
| ------------------ | ------------------------------------------------------------------------ |
| `.prd.md`          | The current product requirements document for the PKB itself.            |
| `manifest.json`    | The structured Epic + Feature + Story bundle derived from the PRD.       |
| `story_schema.json`| Acceptance metadata and the gate that promotes the bundle for implementation. |
| `README.md`        | This file — entry point and project docstring.                           |

## Vocabulary

- **Epic** — a single user-recognizable deliverable (e.g. "User notifications"). One sentence summarizes outcome + audience.
- **Feature** — a chunk of work inside an Epic that delivers user-visible value on its own. Most epics have 2–5 features.
- **User story** — an "As a …, I want …, so that …" statement scoped to one PR, implementable and testable in a single agent-team run.

## Conventions

- Monorepo layout: `orchestrator/`, `dashboard/`, `runner/`, `spec-runner/`. Specs touching the dashboard must name the affected pages or components.
- Backend store is Postgres; SQLite is reserved for tests. New tables ship with a migration in `orchestrator/migrations/<name>.sql`.
- Every PR must include tests — the implementation runner enforces this in its bootstrap prompt.

## How the PKB is consumed

1. A thin PRD lands in `.prd.md`.
2. The spec factory reads this README plus the PRD and emits a structured `manifest.json`.
3. A readiness gate stamps `story_schema.json` once acceptance criteria are explicit and measurable.
4. The implementation runner picks up the gated bundle and dispatches an agent team.

See `.prd.md` for the current scope, open questions, and next steps for the PKB itself.
