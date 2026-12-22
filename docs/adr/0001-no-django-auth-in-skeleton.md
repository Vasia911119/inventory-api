---
status: superseded by ADR-0002
---

# Leave Django's built-in auth apps out of the skeleton

A default Django project installs `auth`, `admin`, `sessions` and `contenttypes`, and its first migration creates an `auth_user` table. Replacing the user model after that is costly, and how this project represents employees is not designed yet. We therefore leave these four apps out of the skeleton, so that the choice of user model stays open until employees are designed.

## Consequences

- There is no Django admin site until these apps are added.
- Django REST Framework expects `auth` by default, so its settings must turn authentication off explicitly, including `UNAUTHENTICATED_USER = None`.
- Choose the user model before adding `auth` and running its first migration.
