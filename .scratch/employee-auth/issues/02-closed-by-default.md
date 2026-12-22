# 02: Require authentication by default and log out

**What to build:** The API accepts the token from login in the `Authorization: Bearer <token>` header. Every endpoint except `GET /health` and `POST /login` requires it, including endpoints added later. An employee can end their current session through `POST /logout`.

Read the spec (`.scratch/employee-auth/spec.md`) and ADR-0003 first.

**Blocked by:** 01 (Create an employee and log in)

**Status:** ready-for-agent

- [ ] Token authentication and "authenticated only" are the framework-wide defaults. Health and login opt out explicitly.
- [ ] Every authenticated request checks that the session exists, has not expired, and belongs to an active employee.
- [ ] A missing, invalid or expired token gives `401` with `WWW-Authenticate: Bearer` and a body of the form `{"detail": "..."}`.
- [ ] `POST /logout` returns `204`, and the same token gives `401` from then on.
- [ ] Logout leaves the employee's other sessions working.
- [ ] `GET /health` works without a token and with an invalid one.
- [ ] A test walks all routes. It fails if a route other than health and login is open, or is not a Django REST Framework view.
- [ ] Existing tests pass unchanged.
- [ ] The README explains how to send the token and how to log out.
