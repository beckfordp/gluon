# Admin plan one-shot — decisions for review

Started 2026-12-09 when asked to finish ADM-18..21 with no prompts. Each entry
says what I chose where I would normally have asked, and why. Everything
below is reversible; commit SHAs point at the change.

## ADM-18 — catalog-service admin search (`catalog-search_20261209`)
Spec, plan and REST wording were approved before the one-shot started.
- `CatalogStore.list` gained `search` as a trailing parameter with default
  `None` instead of the spec's `(filter, search, limit, offset)` order, so the
  ~25 existing callers stay untouched.
- No `ESCAPE` clause: backslash is Postgres's default LIKE escape, and writing
  `'\'` inside skunk's `sql"""…"""` is ambiguous. The term is escaped for `\`,
  `%` and `_`.
- `CatalogSearch` was written together with its tests, so it was never run red
  first (noted in the git note).
- Live verifier checks the cache bypass through Redis keys, not log lines:
  the local console log pattern drops structured fields.
- Review found nothing; archived. Also added to tests/contract's catalog
  catch-up scope (its backlog item already covers "ADM-12..16"; ADM-18's
  `contract-deltas.md` is in the same archive folder).
