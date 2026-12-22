# Inventory API

Inventory management API for a small shop, built with Django, Django REST Framework and SQLite.

Employees can log in, but there are no inventory features yet. The endpoints are `GET /health` and `POST /login`.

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

## Create an employee

There is no public registration. An administrator creates each employee on the server:

```powershell
.venv\Scripts\python manage.py createemployee anna
```

The command asks for the password twice and does not show it.

- A username contains only Latin letters, digits, `.`, `_` and `-`. Letter case does not matter.
- A password has at least 12 characters, is not a common password, and is not similar to the username and does not contain it.

## Log in

Send the username and password to `POST /login`. This example asks for them, so that the password does not stay in the shell history:

```powershell
$employee = (Get-Credential).GetNetworkCredential()
$body = @{ username = $employee.UserName; password = $employee.Password } | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8000/login -Method Post -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

| Case | Response |
| --- | --- |
| Correct credentials | `200` with `token` and `expires_at` (UTC) |
| Unknown username or wrong password | `401` |
| Missing field | `400` |

The token is shown only once: the database keeps only its hash. A session ends 12 hours after login; `SESSION_LIFETIME_HOURS` changes this. An employee can have several sessions at once. No endpoint accepts the token yet.

Passwords and tokens travel in requests as they are, so **outside a local machine the API must run behind HTTPS**.

## Test and lint

The tests need no `.env` file and do not touch your database file.

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
```
