import os

# Set every variable that config.settings reads, so that neither .env nor the
# system environment affects the tests.
os.environ["SECRET_KEY"] = "not-a-secret-used-only-in-tests"
os.environ["DEBUG"] = "false"
os.environ["ALLOWED_HOSTS"] = "localhost"
# Never opened: Django runs SQLite tests in a separate in-memory database.
os.environ["DATABASE_PATH"] = "db.sqlite3"
os.environ["SESSION_LIFETIME_HOURS"] = "12"

from config.settings import *

# The default hasher is slow on purpose, which would slow down every test.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
