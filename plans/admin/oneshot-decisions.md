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

## ADM-19 — gshop real-wiring (`catalogue-real-wiring_20261209`)
Spec and plan written without an approval round.
- **Images for SKU-only screens.** Cart, checkout, order confirmation and
  history only know a SKU, so with `watchImages.ts` gone they look the image
  up in a session-memoised SKU → image map. The map is built from
  `GET /catalogs?status=all` in pages of 100. It includes retired products,
  which still appear in old orders. A failed load isn't memoised.
  Alternative not taken: carry `imageUrl` in cart and order payloads (a
  cross-service contract change).
- **Placeholder** when there's no image: a `role="img"` element labelled
  with the product name. No stock photo.
- **New `CatalogItem` fields are optional** (`imageUrl`, `imageAlt`,
  `status`). gluon-local's Rust port omits them, so the storefront there
  shows placeholders until catalog-service-rs catches up.
- **Admin search** uses ADM-18's server `q`, submitted with Enter or a
  Search button rather than on each keystroke. That means fewer requests
  and no debounce timers in the tests. The list is 100 rows max: no paging
  in admin.
- **Retire/restore** GETs the entry, then PATCHes the full details with
  `status`, because PATCH replaces the whole entry. The GET is the only way
  to keep `longDescription`, which the list doesn't return. Edit also GETs
  first, for the same reason.
- **Field names.** "Tagline" is the form label for catalog `description`
  (product.md calls it the card tagline). Client-side validation mirrors
  CatalogRules; the server's message wins on any mismatch.
- The productForm and CatalogueAdmin tasks landed in one commit (the old
  screen couldn't compile against the new form types). The rewritten
  CatalogueAdmin tests were written after the code, so they were never run
  red first (noted in the git note).
- Review fix: admin create/save reset the session image map, so cart and
  order thumbnails show new images without a reload.

## ADM-20 — storefront product overlay (`product-overlay_20261209`)
- **Modal.** A custom dialog in the same pattern as Checkout's auth dialog
  (Esc, Tab cycling, focus returns, backdrop click), not native `<dialog>`.
  This keeps one modal approach in the app, and jsdom's `showModal` support
  is unreliable.
- **Contents.** The overlay has no add-to-cart button; the card keeps its
  own. It opens only from the Catalog screen, not from cart or order screens.
- **Long description.** Shown as paragraphs split on blank lines, with "No
  further description." when absent.
- **Live check.** Overlay behaviour is covered by component tests. The live
  `get` round trip (with long description) is already exercised by ADM-19's
  live script, so ADM-20 adds no new live script.
- Found while wiring: an inline `onClose` re-ran the overlay's focus
  effect on every parent render and pulled focus back to Close. The
  overlay now reads `onClose` through a ref, and a regression test covers
  it.

## ADM-21 — `bin/verify-catalogue-admin` (b0e1310)
- **No conductor track.** gluon has no conductor setup, and the ADM-9
  precedent (`bin/verify-admin-demo`) was committed directly.
- **Catalog target.** By default the script starts the Scala
  catalog-service (sbt run on throwaway compose Postgres/Redis), because
  gluon-local's Rust catalog lacks ADM-12..18. `CATALOG_URL` points it at a
  running one instead; that service's test product is DELETEd afterwards.
  Inventory comes from a gluon-local port-forward (or `INVENTORY_URL`), and
  its test stock record is always deleted. Confirmed no `adm*` leftovers.
- **Checks.** curl checks against the backend APIs (verify-admin-demo
  style), not a browser:
  - 401 with no token or a bad token, on POST, PATCH and DELETE
  - create with stock
  - 409 on a duplicate SKU, for both catalogue and inventory
  - edit replaces the copy and image
  - retire hides it from the default/active list and search, but it stays
    under `retired`/`all` and by id, with its copy intact
  - restore brings it back

  The UI is covered by gshop's component tests and its two live scripts.
- **Left open.** The plan's "Acceptance — extend `us-28-catalogue-admin`"
  line is annotated as blocked on the catalog-service-rs catch-up, not
  done: acceptance runs on gluon-local, which can't serve ADM-12..18 yet.
  Exit criteria are met against the Scala service only.
