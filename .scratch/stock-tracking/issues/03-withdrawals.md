# 03: Record withdrawals

**What to build:** An employee records a withdrawal of a product, and its stock level goes down. A withdrawal larger than the stock level is rejected, also when two employees withdraw at the same moment.

Read the spec (`.scratch/stock-tracking/spec.md`) and ADR-0004 first.

**Blocked by:** 02 (Record receipts and see stock levels)

**Status:** ready-for-agent

- [ ] `POST /products/{id}/withdrawals` accepts the same fields as a receipt, follows the same rules, and returns `201` with the movement.
- [ ] `GET /stock-levels` shows receipts minus withdrawals.
- [ ] A withdrawal of exactly the stock level succeeds and leaves `"0.000"`.
- [ ] A withdrawal larger than the stock level gives `409`. `detail` contains the available quantity, and no movement is recorded.
- [ ] After a receipt of 0.3 and withdrawals of 0.1 and 0.2, the stock level is `"0.000"`.
- [ ] The stock level check and the new withdrawal run in one transaction that takes the write lock at the start.
- [ ] A test sends two withdrawals at the same moment, of which only one fits. One gives `201`, the other gives `409`, and the stock level is not negative.
- [ ] The README describes withdrawals and explains how to correct a mistake with an opposite movement and a note.
