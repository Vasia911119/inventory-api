# 01: Create an employee and log in

**What to build:** An administrator creates an employee with a command on the server. The employee logs in through `POST /login` with their username and password, and receives a token and the time when the session expires. No endpoint accepts the token yet; ticket 02 adds that.

Read the spec (`.scratch/employee-auth/spec.md`), ADR-0002 and ADR-0003 first.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] `Employee` is Django's user model, as ADR-0002 describes. `auth` and `contenttypes` are installed; `admin` and `sessions` are not.
- [ ] A command creates an employee. It reads the password from a hidden prompt, never from an argument.
- [ ] The command rejects a username with characters other than Latin letters, digits, `.`, `_` and `-`, and a username that is already taken, including in a different letter case. The message says what is wrong.
- [ ] The command rejects a password that is shorter than 12 characters, common, or similar to the username.
- [ ] `POST /login` with correct credentials returns `200` with `token` and `expires_at` (UTC). The letter case of the username does not matter.
- [ ] An unknown username and a wrong password give the same `401` response. A missing field gives `400`.
- [ ] Login works when the request has an `Authorization` header with an invalid token.
- [ ] A session expires 12 hours after login by default, and a setting changes this lifetime.
- [ ] The token has at least 256 bits of secure randomness. The database contains only its SHA-256 hash, and a test checks that the plain token is not stored.
- [ ] An employee can have several sessions at once. A successful login deletes that employee's expired sessions and keeps the others.
- [ ] Tests use HTTP requests and the command, as the spec describes. Existing tests pass unchanged.
- [ ] The README explains how to apply migrations, create an employee and log in, and says that the API must run behind HTTPS outside a local machine. The example environment file and the test settings include any new variable.
