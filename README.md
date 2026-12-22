# Inventory API

Inventory management API for a small shop, built with Django, Django REST Framework and SQLite.

The project is a skeleton: it has one endpoint, `GET /health`, and no business logic yet.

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

## Test and lint

The tests need no `.env` file and do not touch your database file.

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
```
