# 02: Record receipts and see stock levels

**What to build:** An employee records a receipt of a product, and the stock level of that product goes up. The API shows the current stock level of every product. A product that has movements can no longer be deleted or change its unit of measure.

Read the spec (`.scratch/stock-tracking/spec.md`) and ADR-0004 first.

**Blocked by:** 01 (Manage products)

**Status:** ready-for-agent

- [ ] `POST /products/{id}/receipts` with `quantity` and an optional `note` returns `201` with `id`, `type`, `quantity`, `note`, `recorded_at` (UTC) and `recorded_by`.
- [ ] `recorded_by` is the username of the employee who sent the request. An author or time sent by the client has no effect.
- [ ] Quantities are stored as whole thousandths, as ADR-0004 describes. Responses show them as strings with three decimal places. Requests accept a string or a number.
- [ ] A quantity that is missing, zero, negative, greater than 1,000,000 or has more than three decimal places gives `400`. A fractional quantity of a product measured in `pcs` also gives `400`.
- [ ] A note longer than 200 characters gives `400`.
- [ ] A receipt for a product that does not exist gives `404`.
- [ ] `GET /stock-levels` returns `id`, `name`, `sku`, `unit` and `stock_level` for all products, sorted by name. A product without movements has `"0.000"`.
- [ ] Deleting a product that has movements, or changing its unit of measure, gives `409` and changes nothing. Its name and SKU can still change.
- [ ] The checks for existing movements run in one transaction with the change, which takes the write lock at the start.
- [ ] The README describes receipts and stock levels.
