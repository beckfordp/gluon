# 0032. Product creation creates its stock record (ADM-17)

## Status
Accepted (2026-12-09)

## Context
US-28 says a new product gets its stock record. catalog-service owns the
product (`POST /catalogs`, operator token since ADM-16); inventory-service
owns stock (`POST /inventorys`, SKU-unique, `409` on a duplicate). Nothing
links the two: catalog-service has no Kafka, outbox or Debezium connector, and
inventory-service publishes no events since TD-22. The seed script already
creates products as catalog POST then inventory POST.

Options:
1. **gshop orchestrates** — the Admin console POSTs the product, then the
   stock record.
2. **Catalog outbox event** — catalog-service writes a `CatalogCreated`
   outbox row; Debezium publishes it; inventory-service consumes it and
   creates a zero-stock record idempotently.
3. **catalog-service calls inventory-service** synchronously inside create.

## Decision
Option 1. gshop's Admin console creates a product in two steps:
`POST /catalogs` (operator token), then `POST /inventorys` with the
form's initial stock.

- A `409` from inventory means the record already exists; the step counts
  as done.
- If the stock step fails after the product was created, the console shows
  the product with "No stock record" and a **Create stock record** retry. The
  product is never rolled back.
- The seed script keeps the same two-step path.

## Consequences
- No new infrastructure, contracts or Rust-port work; the change is gshop
  client code, landing with the Catalogue real-wiring (ADM-19).
- It is a dual write. A product can exist without stock until an operator
  retries; it shows as out of stock in the meantime, which is safe.
- Products created by other clients (curl, scripts) get no stock record
  unless that client makes it. Accepted for a dev/demo platform
  (ADR 0015 budget).
- If a second writer of products appears, revisit option 2. The outbox
  pattern is already demonstrated by order, payment, fulfilment and user
  services.
