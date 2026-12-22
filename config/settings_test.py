import os

# Set every variable that config.settings reads, so that neither .env nor the
# system environment affects the tests.
os.environ["SECRET_KEY"] = "not-a-secret-used-only-in-tests"
os.environ["DEBUG"] = "false"
os.environ["ALLOWED_HOSTS"] = "localhost"
# Never opened: Django runs SQLite tests in a separate in-memory database.
os.environ["DATABASE_PATH"] = "db.sqlite3"

from config.settings import *
