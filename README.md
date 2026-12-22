# Inventory API

Inventory management API for a small shop, built with Django, Django REST Framework and SQLite.

Employees log in, keep a list of products, record receipts and withdrawals, and see stock levels and the history of stock movements.

Every endpoint except `GET /health` and `POST /login` requires a token. This is the default, so it also covers new endpoints.

## Setup

You need Python 3.13. Run the commands in PowerShell from the project root.

1. Create a virtual environment and install the dependencies:

   ```powershell
   py -3.13 -m venv .venv
   .venv\Scripts\python -m pip install -r requirements-dev.txt
   ```

2. Create your settings file:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Generate a secret key, then set it as `SECRET_KEY` in `.env`:

   ```powershell
   .venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(50))"
   ```

4. Create the database tables. Run this again after every update that adds migrations:

   ```powershell
   .venv\Scripts\python manage.py migrate
   ```

`.env.example` describes all the variables.

## Run

```powershell
.venv\Scripts\python manage.py runserver
```

`runserver` is for local development only. In another window, check that the server responds:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

`GET /health` returns status 200 and `{"status": "ok"}`. It shows that the server is running; it does not check the database.

## Manage employees

There is no public registration. An administrator manages employees with commands on the server. In every command, letter case of the username does not matter.

| Command | What it does |
| --- | --- |
| `createemployee` | Creates an employee |
| `changepassword` | Sets a new password and ends all of the employee's sessions |
| `deactivateemployee` | Takes away the employee's access and ends all of their sessions |
| `activateemployee` | Gives a deactivated employee access again, with a new password |

### Create an employee

```powershell
.venv\Scripts\python manage.py createemployee anna
```

The command asks for the password twice and does not show it.

- A username contains only Latin letters, digits, `.`, `_` and `-`.
- A password has at least 12 characters, is not a common password, and is not similar to the username and does not contain it.

The commands below that set a password ask for it in the same way and follow the same rules. If the password is rejected, nothing changes.

### Change a password

```powershell
.venv\Scripts\python manage.py changepassword anna
```

The old password and all of the employee's tokens stop working at once. This command replaces Django's own `changepassword`, which leaves sessions alive.

### Deactivate an employee

```powershell
.venv\Scripts\python manage.py deactivateemployee anna
```

The employee cannot log in, and their tokens stop working from the next request. The employee stays in the database, and their username stays taken.

### Activate an employee

```powershell
.venv\Scripts\python manage.py activateemployee anna
```

The employee can log in with the new password. Tokens from before the deactivation still do not work.

## Log in

Send the username and password to `POST /login`. This example asks for them, so that the password does not stay in the shell history:

```powershell
$employee = (Get-Credential).GetNetworkCredential()
$body = @{ username = $employee.UserName; password = $employee.Password } | ConvertTo-Json
$session = Invoke-RestMethod http://127.0.0.1:8000/login -Method Post -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

`$session` now holds the response, and the examples below use its token.

| Case | Response |
| --- | --- |
| Correct credentials | `200` with `token` and `expires_at` (UTC) |
| Unknown username, wrong password or deactivated employee | `401`, the same response in all cases |
| Missing field | `400` |
| Too many attempts | `429` |

The token is shown only once: the database keeps only its hash. A session ends 12 hours after login; `SESSION_LIFETIME_HOURS` changes this. An employee can have several sessions at once.

### Login rate limit

- 5 attempts per minute for each pair of username and IP address. Letter case of the username does not matter.
- 30 attempts per minute for each IP address, whatever the usernames.

Successful attempts count too. Above a limit, the response is `429` with a body of the form `{"detail": "..."}`, even if the password is correct. The employee can try again after a minute at most; nobody is locked out permanently.

The counters are in process memory. They reset when the server restarts and are not shared between processes, so each process counts separately.

The API trusts no proxy and ignores the `X-Forwarded-For` header, because a client can forge it. **If the API runs behind a proxy, set `NUM_PROXIES` in `config/settings.py` to the number of trusted proxies.** Otherwise all clients share one IP address, and one limit.

### HTTPS

Passwords and tokens travel in requests as they are, so **outside a local machine the API must run behind HTTPS**.

## Send the token

Send the token in the `Authorization` header of every request that requires it, as `Bearer <token>`:

```powershell
$headers = @{ Authorization = "Bearer $($session.token)" }
```

A missing, invalid or expired token gives `401` with the header `WWW-Authenticate: Bearer` and a body of the form `{"detail": "..."}`. The employee must then log in again.

## Manage products

A product has an `id`, a `name`, an `sku` and a `unit` (unit of measure). All requests need the token.

| Request | Success |
| --- | --- |
| `GET /products` | `200` with all products, sorted by name |
| `POST /products` | `201` with the new product |
| `GET /products/{id}` | `200` with the product |
| `PATCH /products/{id}` | `200` with the changed product; send only the fields to change |
| `DELETE /products/{id}` | `204` |

This example creates a product and then changes its name:

```powershell
$body = @{ name = "Flour"; sku = "FL-1"; unit = "kg" } | ConvertTo-Json
$product = Invoke-RestMethod http://127.0.0.1:8000/products -Method Post -Headers $headers -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))

$body = @{ name = "Rye flour" } | ConvertTo-Json
Invoke-RestMethod "http://127.0.0.1:8000/products/$($product.id)" -Method Patch -Headers $headers -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

- `name` has at most 200 characters. Two products can have the same name.
- `sku` has at most 50 characters: Latin letters, digits, `.`, `_`, `-` and `/`. It is stored in upper case, without spaces around it. Each product has its own SKU, and letter case does not matter.
- `unit` is `pcs`, `kg`, `l` or `m`. It cannot change once the product has stock movements.

Invalid data, including an SKU that is already taken, gives `400` with the errors of each field, and nothing changes. A product that does not exist gives `404`.

A product that has stock movements cannot be deleted. Deleting it or changing its unit gives `409` with a body of the form `{"detail": "..."}`, and nothing changes. Its name and SKU can still change.

## Record a receipt

A receipt adds a quantity of a product to the stock. Send it to `POST /products/{id}/receipts`:

```powershell
$body = @{ quantity = "1.25"; note = "From the mill" } | ConvertTo-Json
Invoke-RestMethod "http://127.0.0.1:8000/products/$($product.id)/receipts" -Method Post -Headers $headers -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

- `quantity` is a string or a number, greater than zero and at most 1,000,000, with at most three decimal places. For a product measured in `pcs` it must be whole.
- `note` is optional and has at most 200 characters.

The response is `201` with the stock movement:

```json
{
  "id": 1,
  "type": "receipt",
  "quantity": "1.250",
  "note": "From the mill",
  "recorded_at": "2026-01-15T09:30:00.123456Z",
  "recorded_by": "anna"
}
```

The server sets the time (UTC) and takes the employee from the token; values sent by the client are ignored. Invalid data gives `400` with the errors of each field, and a product that does not exist gives `404`. A receipt cannot be changed or deleted: see [Correct a mistake](#correct-a-mistake).

## Record a withdrawal

A withdrawal takes a quantity of a product out of the stock for any reason, such as a sale, damage or loss. Send it to `POST /products/{id}/withdrawals`:

```powershell
$body = @{ quantity = "0.5"; note = "Damaged" } | ConvertTo-Json
Invoke-RestMethod "http://127.0.0.1:8000/products/$($product.id)/withdrawals" -Method Post -Headers $headers -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

The fields, their rules and the responses are the same as for a receipt, but `type` is `withdrawal`.

A withdrawal can take at most the stock level. A larger one gives `409` with the available quantity, and nothing is recorded:

```json
{"detail": "Only 1.250 kg is available."}
```

This also holds when two employees withdraw at the same moment: if there is enough for only one of them, the other gets `409`.

## Correct a mistake

Stock movements cannot be changed or deleted. To correct one, record a movement in the opposite direction, with a note that explains why:

- If a receipt was too large, record a withdrawal of the difference. It cannot be larger than the stock level either.
- If a withdrawal was too large, record a receipt of the difference.

For example, if you recorded a receipt of 12.5 kg instead of 1.25 kg, withdraw 11.25 kg with the note `Correction: received 1.25 kg, not 12.5 kg`. The history keeps both the mistake and the correction. Only the note tells a correction apart from other movements.

## See stock levels

```powershell
Invoke-RestMethod http://127.0.0.1:8000/stock-levels -Headers $headers
```

`GET /stock-levels` returns `200` with all products, sorted by name. Each entry has the product's `id`, `name`, `sku` and `unit`, and its `stock_level`: all its receipts minus all its withdrawals. A product without stock movements has the stock level `"0.000"`.

Quantities and stock levels in responses are always strings with three decimal places, so that a client does not round them.

## See the movement history

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/products/$($product.id)/movements" -Headers $headers
```

`GET /products/{id}/movements` returns `200` with the receipts and withdrawals of one product, newest first. The history comes in pages of 50. Add `?page=2` to the address to get the second page:

```json
{
  "count": 51,
  "next": null,
  "previous": "http://127.0.0.1:8000/products/1/movements",
  "results": [
    {
      "id": 1,
      "type": "receipt",
      "quantity": "1.250",
      "note": "From the mill",
      "recorded_at": "2026-01-15T09:30:00.123456Z",
      "recorded_by": "anna"
    }
  ]
}
```

- `count` is the number of all movements of the product.
- `next` and `previous` are the addresses of the neighboring pages, or `null` if there is none.
- `recorded_by` is the employee's username. It stays in the history after the employee is deactivated.

If a movement is recorded while you go through the pages, the older ones shift by one, so the next page can repeat a movement that you have already seen.

A product without movements gives an empty `results`. A product or a page that does not exist gives `404`.

## Log out

```powershell
Invoke-RestMethod http://127.0.0.1:8000/logout -Method Post -Headers $headers
```

`POST /logout` returns `204`, and the token stops working at once. The employee's other sessions keep working.

## Test and lint

The tests need no `.env` file and do not touch your database file.

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
```
