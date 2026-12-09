# Observability one-shot — decisions

One-shot (no prompts, 2026-12-09): add an **observability** kind of behaviour to
tests/contract (what gluon's dashboards, alerts and log pipeline read from a service),
then bring the 7 Rust ports up to it. Each choice below was made without asking; review
and overturn any.

## Setup

- Survey of the live all-Rust cluster: only user-service-rs serves `/metrics`; the other
  7 ports build `Metrics` but never serve it or record journey counters. Scope widened to
  "harness + all 7 ports" (asked once, before prompting was switched off).
- Kind name `observability`, id letter `O`, ordered functional, docs, observability, wire.
  In the bar (wire stays out of it).

## tests/contract track `observability_20261209`

- **Row granularity: one row per metric family**, not per area. Each row then cites exactly
  the dashboards/rules that read it, and a removed panel retires exactly one row.
- **Owed = consumer-queried ∩ Scala-exposed.** A dashboard query for a family Scala never
  exposed (e.g. `payments_uncaptured_count`) is a dashboard bug, not a port obligation.
- **Labels owed = consumers' labels ∩ Scala's labels**, minus scrape labels (`service`,
  `pod`, `job`, `instance`, `le`) and `error_type` (only present after a failure).
- **JVM / cats-effect runtime families are never owed** (no other runtime can expose them);
  the dashboards' runtime panels stay Scala-only.
- **Types and label names only — no bucket bounds, help text or values** (those are wire).
- **Drift guard:** a unit check recomputes each service's owed families from the consumer
  files and the latest capture and compares with the rows; a consumer edit that adds or
  drops a family fails CI until the catalogue follows.
- **Consumer citation is a CI rule:** every O row's `Consumer` cell cites backticked gluon
  paths; `behaviours check` fails when one no longer exists.
- **Checks scrape after the service's functional checks in the same session** (session
  harness; modules run alphabetically, `_functional` before `_observability`). Families
  appear only once recorded, in Scala and Rust alike, so the functional traffic is what
  makes them visible. Run alone, the module reports families absent — documented in the
  module.
- **Logs: one row per service** — Filebeat decodes only lines starting `{"@timestamp"`;
  Kibana's saved search shows `level`, `message`, `logger_name`, `trace_id`, `span_id`.
  `service.name` comes from the pod label (Filebeat), so it is not the service's to log.
- **Traces: no rows.** Tempo is queried ad hoc; no dashboard or rule depends on span names.
- **USER-W5 → USER-F14** (the outbox envelope notification-service decodes: functional).
  **USER-W6 stays wire**: a switch resets the service DB, so no implementation reads the
  other's stored hashes. NOTIF-W20/USER-W8 (whole-scrape byte shape) stay wire, optional.
- **Log row checks a traced line exists**, not that every line is traced (startup lines
  have no span).
- **Result:** 85 O rows (77 metric + 8 log). user-service-rs green (7/7); cart-service-rs
  red as expected (no metrics port; no `trace_id` on log lines).
