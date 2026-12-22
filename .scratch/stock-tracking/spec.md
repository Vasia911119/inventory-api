# Stock tracking

**Status:** ready-for-agent

## Problem Statement

The shop cannot use the API to see what it has in stock. There is no list of products, no record of what came in or went out, and no way to tell who recorded a change.

## Solution

Employees keep a list of products. They record a receipt when a quantity of a product comes into the stock, and a withdrawal when a quantity leaves it. The API shows the current stock level of every product and the history of stock movements of one product, with the employee who recorded each movement. A withdrawal that is larger than the stock level is rejected.

## User Stories

### Products

1. As an employee, I want to create a product with a name, an SKU and a unit of measure, so that I can track its stock.
2. As an employee, I want an SKU that is already taken to be rejected, also in a different letter case, so that two products are not confused.
3. As an employee, I want to choose the unit of measure from a fixed list, so that the same unit is not written in different ways.
4. As an employee, I want to see all products, so that I can find the one I need.
5. As an employee, I want to correct a product's name or SKU at any time, so that a typing error does not stay forever.
6. As an employee, I want to correct the unit of measure while the product has no stock movements, so that I can fix a mistake made at creation.
7. As an employee, I want the unit of measure to be fixed once there are movements, so that recorded quantities keep their meaning.
8. As an employee, I want to delete a product that has no movements, so that I can remove one created by mistake.
9. As an employee, I want a product with movements to stay, so that its history is not lost.

### Stock movements

10. As an employee, I want to record a receipt, so that the stock level goes up.
11. As an employee, I want to record a withdrawal for any reason, so that the stock level goes down.
12. As an employee, I want a withdrawal larger than the stock level to be rejected with the available quantity, so that I know what I can withdraw.
13. As an employee, I want to withdraw exactly what is left, so that the stock level becomes zero.
14. As an employee, I want to record fractional quantities of goods sold by weight, volume or length, so that the records match reality.
15. As an employee, I want fractional pieces to be rejected, so that I notice a typing error.
16. As an employee, I want to add a note to a movement, so that others understand why it happened.
17. As an employee, I want to correct a mistake with an opposite movement, so that the history shows both the mistake and the correction.
18. As the shop owner, I want two withdrawals at the same moment to never take the same goods, so that the stock level is never negative.

### Stock levels and history

19. As an employee, I want to see the current stock level of every product, including those at zero, so that I know what is missing.
20. As an employee, I want to see the movements of one product, newest first, so that I can find out how its stock level came about.
21. As the shop owner, I want every movement to show who recorded it, so that I can ask that person.
22. As the shop owner, I want movements of a deactivated employee to keep their author, so that the history stays complete.
23. As the shop owner, I want nobody to be able to record a movement in another person's name, change it or delete it, so that I can trust the history.

### Using the API from a client

24. As a client developer, I want quantities to be exact decimal strings, so that my client does not round them.
25. As a client developer, I want a request that conflicts with the stock to have a different status from invalid data, so that I can show the right message.
26. As a client developer, I want the movement history in pages, so that a long history loads quickly.
27. As a client developer, I want each entry in the stock levels to include the product's name, SKU and unit of measure, so that I can show the list with one request.
28. As the shop owner, I want every product and stock endpoint to require authentication, so that outsiders cannot see or change the inventory.

## Implementation Decisions

ADR-0004 records the main decision: stock levels are calculated from immutable movements, and quantities are stored as whole thousandths. No new dependency is needed.

### Modules

- One new Django app, `stock`, holds products, movements and stock levels. They stay together because the rules for changing a product depend on its movements.
- The app has two new tables, for products and for movements. A movement refers to its product and its employee, and the database prevents deleting either while the movement exists.
- The project settings install the app and set the transaction mode of the database. That mode applies to every transaction in the project, including those of authentication.
- Authentication is used as it is and does not change.

### Product

- A name is required, has at most 200 characters and does not have to be unique.
- An SKU is required and unique, and has at most 50 characters: Latin letters, digits, `.`, `_`, `-` and `/`. Spaces around it are removed. It is stored in upper case. Cyrillic is not allowed, because some of its letters look the same as Latin ones.
- The unit of measure is one of `pcs`, `kg`, `l` and `m`. The list is part of the code.
- The name and SKU can change at any time. The unit of measure can change, and the product can be deleted, only while the product has no movements.

### Stock movement

- A movement belongs to one product and has a type (`receipt` or `withdrawal`), a quantity, an optional note of at most 200 characters, the time it was recorded and the employee who recorded it.
- The server sets the time and takes the employee from the session. A client cannot set either.
- A quantity is greater than zero, at most 1,000,000, and has at most three decimal places. For `pcs` it must be whole.
- No endpoint changes or deletes a movement. There is no backdating.

### Stock level

- The stock level is the sum of receipts minus the sum of withdrawals. A product without movements has a stock level of zero.
- The check of the stock level and the new withdrawal run in one transaction that takes the write lock at the start. Set `transaction_mode` to `IMMEDIATE` for the database.
- The checks for "has no movements" run in the same transaction as the change of unit or the deletion, for the same reason.

### API contract

All endpoints require authentication. Paths have no trailing slash. Messages are in English.

| Request | Success |
| --- | --- |
| `GET /products` | `200`, all products sorted by name |
| `POST /products` | `201` with the product |
| `GET /products/{id}` | `200` with the product |
| `PATCH /products/{id}` | `200` with the product |
| `DELETE /products/{id}` | `204` |
| `POST /products/{id}/receipts` | `201` with the movement |
| `POST /products/{id}/withdrawals` | `201` with the movement |
| `GET /products/{id}/movements` | `200`, newest first, in pages of 50 |
| `GET /stock-levels` | `200`, all products sorted by name |

- A product has `id`, `name`, `sku` and `unit`. It does not include the stock level.
- A movement has `id`, `type`, `quantity`, `note`, `recorded_at` (UTC) and `recorded_by` (the employee's username).
- An entry in `/stock-levels` has the product's `id`, `name`, `sku` and `unit`, and its `stock_level`.
- To record a movement, the client sends `quantity` and, optionally, `note`.
- Quantities and stock levels in responses are strings with three decimal places, such as `"1.250"`, for every unit. Requests can use a string or a number.
- The movement history uses Django REST Framework's page number pagination.

| Case | Response |
| --- | --- |
| Invalid data, including a taken SKU, an unknown unit and an invalid quantity | `400` |
| Product does not exist | `404` |
| Withdrawal larger than the stock level | `409`; `detail` contains the available quantity |
| Changing the unit of measure or deleting a product that has movements | `409` |

Field validation errors use the framework's standard form. Other errors have the form `{"detail": "..."}`. A rejected request changes nothing.

## Testing Decisions

A good test checks what a caller can observe and does not depend on internal structure. The tests use HTTP requests through Django's test client, confirmed with the project owner. Models and the stock level calculation get no separate tests.

No new seam is needed. The health endpoint tests already use this one. The authentication spec adds the second seam that these tests need for setup: management commands that create and deactivate employees.

Cover at least:

- the rules for each product field, and an SKU that differs only in letter case;
- changing and deleting a product with and without movements;
- the quantity rules, including fractional pieces, zero, a negative quantity and four decimal places;
- withdrawing exactly the stock level, and slightly more than it;
- fractional quantities that are not exact in floating point: receive 0.3, withdraw 0.1 and 0.2, and get zero;
- a rejected withdrawal records no movement;
- a product without movements appears in the stock levels with zero;
- the order, pages and author of the history, including an author who was deactivated;
- a client that sends an author or a time cannot set them;
- two withdrawals at the same moment, of which only one fits: one gives `201`, the other `409`, and the stock level is not negative.

The last test needs a database that several connections share, so it probably needs a test database in a file. This has not been tried in this project yet.

The existing check of all routes must cover the new endpoints without changes.

## Out of Scope

- Prices, suppliers and customers.
- Several warehouses and transfers between them.
- Documents that group several movements, such as a delivery note.
- A list of withdrawal reasons, and reports.
- Search and filters.
- Archiving products that the shop no longer sells.
- Protection against a request that is sent twice.

## Further Notes

- This feature needs an authenticated employee, so it starts after tickets 01 and 02 of `.scratch/employee-auth/`.
- Accepted limitation: if a client repeats a request after a lost connection, two movements are recorded. An employee corrects the extra one with an opposite movement.
- Accepted limitation: only the note tells a correction apart from a real receipt or withdrawal.
- Update the README with the new endpoints.
