# Use a minimal Employee model as Django's user model

Employees need to log in, and ADR-0001 left the choice of user model open until now. We make `Employee`, built on `AbstractBaseUser`, the `AUTH_USER_MODEL`, and install Django's `auth` and `contenttypes` apps. This reuses Django's password hashing and login check without adding fields for permissions that the shop does not need yet: every authenticated employee has the same access.

## Considered Options

- **`AbstractUser`**: rejected because it adds groups, permissions, `is_staff` and `is_superuser`, which nothing uses.
- **`AbstractBaseUser` without the `auth` app**: rejected because Django's `ModelBackend` imports the `Permission` model from `auth`, so we would have to write the login check ourselves.

## Consequences

- The database contains empty group and permission tables that come with `auth`.
- The `admin` and `sessions` apps stay out, so there is still no Django admin site. An administrator manages employees with `manage.py` commands on the server, and there is no registration endpoint.
- Employees are deactivated, never deleted, so that their past work keeps its author. A deactivated employee's username is not given to another person.
