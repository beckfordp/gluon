# Rust catalog catch-up one-shot — decisions for review

Started 2026-12-09 when asked, with no prompts, to: update the catalog contract in
tests/contract (re-capture + functional/docs checks for ADM-12..18), port
catalog-service-rs to it, then redeploy gluon-local all-Rust and run acceptance.
Scope agreed: catalog only; "docs" = Swagger/OpenAPI + AsyncAPI. Conductor review
on every track, substantive findings fixed. Each entry says what I chose where I
would normally have asked, and why. Compare with the Scala one-shot's choices in
[oneshot-decisions.md](./oneshot-decisions.md).

## Setup
- Prompting turned off in `services/catalog-service-rs` (tests/contract was
  already off since 2026-11-22).

## Contract catch-up — tests/contract `catalog-catchup_20261209` (archived)
- Stopped the in-flight all-Scala redeploy of gluon-local (click test was done;
  the run ends all-Rust anyway). gluon-local was left mixed: catalog, cart,
  order on Scala; the rest Rust.
- New capture `20261209` replaces `20261122` (deleted, per the backlog item);
  the harness reads the latest capture. 107 exchanges incl. every 401 ordering
  case, copy/media rules, retire, search, generation cache keys.
- Checks send the token `dev-operator-token` (the default) rather than setting
  `OPERATOR_TOKEN` in the harness profile, so isolated and cluster mode
  (gluon-local keeps the default) agree. Consequence: the env var itself isn't
  proven read by a port; acceptable for a dev-only token.
- No wire rows (agreed in chat: functional rows cover the cross-impl points —
  Redis keys/format stays a functional row, F8).
- New rows F11 token, F12 image pair, F13 retire/status, F14 search; F1 (409),
  F4 (full replace), F6 (summaries), F8 (generation cache), F10 (CORS
  Authorization) rewritten. D1 gained a check of each operation's statuses and
  query/header params.
- Review Medium fixed: dropped an F12 case (name rule before image rule) whose
  order I'd taken from Scala `CatalogRules`, which the harness guidelines
  forbid as a source.
- Result: Scala 39/41 (F9, D2 red by design, A10/A6 as before); Rust 12 green,
  26 functional + 1 docs red, all on new/changed rows.

## Rust port — catalog-service-rs `admin-catchup_20261209` (archived)
- One track for all of ADM-12..18 (not one per Scala track): the deltas share
  every file (DTOs, store SQL, cache, docs), and the contract groups judge them
  together. Phase-level plan, one feature commit `76a0b96`.
- Scala V2–V4 migrations copied verbatim as sqlx `2_`–`4_` (V1 already was).
- `OperatorAuth` copied from inventory-service-rs (same semantics as Scala),
  not extracted to gluon-rs: three copies now; flagged as a Low for later.
- gluon-rs gained `Operation::header_parameter` (`b6cac81`) so the docs list the
  `Authorization` header like tapir; committed directly (one method + test),
  no gluon-rs track.
- "Characters" (url ≤ 2048, alt ≤ 300, q ≤ 100) counted as UTF-16 units, as
  Java's `String.length`, so limits and the `got <n>` text agree with Scala.
- `imageUrl` "absolute https with host" hand-rolled to `java.net.URI`'s
  observable cases (scheme any case, non-empty host, no whitespace/illegal
  chars) — no `url` crate dependency. Edge cases Java treats as registry
  authorities (e.g. `_host`) may differ; nothing relies on them.
- An unparsable `catalog-list:gen` is treated as Redis unavailable (serve from
  Postgres, cache nothing) rather than as 0.
- Logs follow the Scala context keys where cheap (`cache=read_error|write_error|
  invalidate_error|bypass`, `q_length`, "Operator token rejected" with method/
  path/catalog_id); no wire rows judge them.
- `cargo audit` failed on new serde_json advisories (RUSTSEC-2026-0649/0650/
  0659) and yanked serde/pin-project-lite — pre-existing, not from this change;
  lockfile bumped (`8b76b88`). The other seven Rust ports likely have the same
  red audit; not touched (catalog-only scope).
- Review: no High/Medium; three Lows kept (see the track's plan).
- Result: crate CI green (lines 96.6%); contract catalog functional 37/37, docs
  3/3 against the Rust build.

## All-Rust redeploy + acceptance
- `ALL_RUST=1 bin/k8s-local-up`: all 8 services on Rust images; Debezium
  connectors and tasks RUNNING (TD-30: no recurrence).
- `bin/run-acceptance --no-open`: **61/61 passed** (1.4 m) incl. US-28.2–28.10
  against Rust catalog; stock ledger invariant OK. Demo seed present: 3
  customers, 6 orders (the seed prints no per-row lines — quiet, not skipped).
- gluon-local is now all-Rust; no Scala catch-up pending for catalog.
