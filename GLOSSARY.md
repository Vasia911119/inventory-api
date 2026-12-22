# Inventory

Keeps track of the goods of a small shop.

## Language

**Employee**:
A person who works for the shop and keeps its inventory records. Each employee has their own identity in the system, never shared with another person.
_Avoid_: User, account, staff, warehouse worker

**Deactivated employee**:
An employee who no longer has access, for example after leaving the shop, but stays on record as the author of their past work.
_Avoid_: Deleted employee, removed employee

**Product**:
A kind of goods that the shop keeps in stock, such as one brand of flour. It is not an individual physical item.
_Avoid_: Item, article, good

**SKU**:
The code that the shop gives a product to tell it apart from every other product.
_Avoid_: Article number, product code, barcode

**Unit of measure**:
The unit in which the quantity of a product is counted.
_Avoid_: Dimension, measure

**Stock movement**:
A permanent record that a quantity of one product came into or left the stock, with the employee who recorded it. It is either a receipt or a withdrawal.
_Avoid_: Transaction, operation, stock change

**Receipt**:
A stock movement that adds a quantity of a product to the stock.
_Avoid_: Delivery, income, arrival

**Withdrawal**:
A stock movement that takes a quantity of a product out of the stock for any reason, such as a sale, damage, loss or the shop's own use.
_Avoid_: Write-off, issue, sale

**Stock level**:
The quantity of a product in stock now: all its receipts minus all its withdrawals. It is never negative.
_Avoid_: Balance, remainder, inventory
