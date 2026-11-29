# Architecture documentation

This folder holds the detailed architecture decisions for VoltShare. The high-level overview lives in the [root README](../../README.md).

## Contents

| Document | Status | Description |
| --- | --- | --- |
| Context & container views | Planned | C4-style views of the system and its boundaries |
| Architecture Decision Records | Planned | One ADR per significant technical choice |
| Service design | Planned | Responsibility, owned data and dependencies per service |

## Conventions

- One Architecture Decision Record (ADR) per significant choice, named `ADR-000-title.md`.
- Diagrams are written as Mermaid so they render directly on GitHub.
- Each service under `services/` documents its responsibility, API and data ownership here.

## To be filled in Hito 2

- [ ] Final technology stack (languages, frameworks, databases, broker)
- [ ] Cloud provider and deployment model
- [ ] Service boundaries and data ownership
- [ ] Security and multi-tenancy model
