# 01: Manage products

**What to build:** An employee creates, views, changes and deletes products through the API. A product has a name, an SKU and a unit of measure.

Read the spec (`.scratch/stock-tracking/spec.md`) first.

**Blocked by:** `.scratch/employee-auth/issues/02-closed-by-default.md` (Require authentication by default and log out)

**Status:** ready-for-agent

- [ ] `POST /products` creates a product and returns `201` with `id`, `name`, `sku` and `unit`.
- [ ] A missing or empty name, or one longer than 200 characters, gives `400`. Two products can have the same name.
- [ ] An SKU is stored in upper case, without spaces around it. A missing SKU, one longer than 50 characters, or one with characters other than Latin letters, digits, `.`, `_`, `-` and `/` gives `400`.
- [ ] An SKU that is already taken gives `400`, also in a different letter case, both when creating and when changing a product.
- [ ] A unit of measure other than `pcs`, `kg`, `l` or `m` gives `400`.
- [ ] `GET /products` returns all products sorted by name, and `GET /products/{id}` returns one.
- [ ] `PATCH /products/{id}` changes the name, SKU or unit of measure.
- [ ] `DELETE /products/{id}` deletes the product and returns `204`.
- [ ] A product that does not exist gives `404`.
- [ ] Every endpoint gives `401` without a valid token. The existing check of all routes passes unchanged.
- [ ] The README describes the product endpoints.
