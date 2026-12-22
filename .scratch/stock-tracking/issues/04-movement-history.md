# 04: See the movement history of a product

**What to build:** An employee sees all stock movements of one product, newest first, with the employee who recorded each one.

Read the spec (`.scratch/stock-tracking/spec.md`) and ADR-0004 first.

**Blocked by:** 03 (Record withdrawals), `.scratch/employee-auth/issues/04-manage-employees.md` (Change a password, deactivate and activate an employee)

**Status:** ready-for-agent

- [ ] `GET /products/{id}/movements` returns the receipts and withdrawals of that product only, newest first. Movements recorded at the same time have a stable order.
- [ ] Each movement has `id`, `type`, `quantity`, `note`, `recorded_at` (UTC) and `recorded_by`.
- [ ] The history comes in pages of 50, with Django REST Framework's page number pagination.
- [ ] Movements recorded by an employee who was later deactivated still show their username.
- [ ] A product without movements gives an empty history. A product that does not exist gives `404`.
- [ ] No endpoint changes or deletes a movement.
- [ ] The README describes the history endpoint.
