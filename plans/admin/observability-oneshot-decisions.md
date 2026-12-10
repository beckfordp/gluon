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
- **Fix found while porting payment:** the first cut stripped `_count` from every series,
  dropping gauges named `*_count` (`payments_uncaptured_count`, `db_client_connection_count`)
  from the owed set. Resolved against the Scala exposition; ids regenerated (O rows are
  cited only by the generated checks).
- **Result:** 93 O rows (85 metric + 8 log). user-service-rs green (7/7); cart-service-rs
  red as expected (no metrics port; no `trace_id` on log lines).

## gluon-rs

- **`telemetry::serve`** (`observed`, `run`) and **`telemetry::metrics::DbMetrics`** lifted
  from user-service-rs so each port wires the same thing; user-service-rs left as is.
- `large_futures`: boxed at the port's call site (boxing inside `serve::run` didn't shrink
  the caller's future).

## Ports

- **One `Metrics` per process**, shared by API, store and Kafka consumers: the consumers
  already recorded `purekafka.*` into their own instance that nothing served.
- **Journey counters live in the Pg store or handler where Scala's `*JourneyMetrics`
  wraps**, with Scala's label values (dashboards filter on values, e.g.
  `outcome="authorized"`), though only names are checked.
- **Each store method holds one metered connection for its whole operation** (pool wait
  measured once, operation timed around the body) — the Scala `timed` shape.
- **Gauges Scala reads per scrape** (payment uncaptured, fulfilment backlog) are sampled
  every 5 s by a task instead (same query; Prometheus scrapes every 5 s). The sampler is
  duplicated in payment and fulfilment; lift to gluon-rs if a third port needs it.
- **notification: pool metrics only**, no operation timings — Scala times none there; email
  outcomes counted by a `Counted` decorator on the outermost client, as Scala decorates.
- **order: `checkout.outcome` recorded only for a decoded body** (Scala's tapir rejects an
  undecodable one before the counter).
- Contract runs (all groups, vs Rust): cart 22/22 (20/20 vs Scala), catalog 47/47,
  inventory 45/45, payment 48/48, fulfilment 40/40, order 59/59, notification 88/88.
  `ci.sh` green in each; `cargo update` for RUSTSEC advisories.
- `bin/verify-port` `KINDS` gains `observability`.
- `ALL_RUST=1 bin/k8s-local-up`, reset + seed, `bin/run-acceptance --no-open`: **61/61**
  (1.5 m); every Rust pod answers `/metrics` on 9090 in the cluster.
- Not done: Dockerfiles still `EXPOSE 8080` only (documentation; scrape unaffected).
