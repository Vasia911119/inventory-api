# Calculate stock levels from immutable stock movements

The shop needs both the current stock level of every product and a history that shows who recorded each stock movement. We store only the movements, never change or delete them, and calculate a stock level as the sum of receipts minus withdrawals. The level therefore cannot disagree with the history.

A mistake is corrected with an ordinary movement in the opposite direction and an optional note.

Quantities are stored as whole thousandths of the unit of measure, so 1.250 kg is `1250`. SQLite has no exact decimal type: Django's `DecimalField` values are stored there as floating-point numbers, and 0.3 - 0.1 - 0.2 gives a small negative number instead of zero. The API still uses ordinary decimal quantities.

## Considered Options

- **A stored stock level on the product**: rejected because it is a second source of truth. It would make reads faster and let a database constraint forbid negative levels.
- **Editing or deleting movements**: rejected because the history would no longer show what was recorded and by whom.
- **A separate reversal movement linked to the mistake**: rejected because it adds a third kind of movement that the shop has not asked for.
- **`DecimalField` for quantities**: rejected because it is not exact in SQLite.

## Consequences

- No database constraint protects the rule that a stock level is never negative. The check and the new withdrawal must run in one transaction that takes the write lock at the start (`transaction_mode` set to `IMMEDIATE`), because SQLite ignores `select_for_update()`.
- Only the note tells a correction apart from a real receipt or withdrawal.
- Reading stock levels gets slower as movements accumulate. This is expected to be acceptable for a small shop, but it has not been measured.
- A product with movements cannot be deleted, and its unit of measure cannot change.
