# Employee authentication

**Status:** ready-for-agent

## Problem Statement

The API has no notion of who is calling it. Anyone who can reach it can use every endpoint. The shop wants only its employees to work with the inventory, and wants a person who leaves the shop to lose access at once. Endpoints added later must not become public by accident.

## Solution

An administrator gives each employee a personal username and password. The employee logs in and receives a token, which the client sends with every request. The token works for 12 hours, or until the employee logs out, their password changes, or they are deactivated.

Only `GET /health` and `POST /login` work without authentication. Everything else requires it by default.

## User Stories

### Logging in

1. As an employee, I want to log in with my username and password, so that I can use the API.
2. As an employee, I want to type my username in any letter case, so that a capital letter does not stop me from logging in.
3. As an employee, I want to know when my session expires, so that I am not surprised when I must log in again.
4. As an employee, I want one login to last a whole shift, so that I do not re-enter my password during work.
5. As an employee, I want to log in on several devices at once, so that I can move between a tablet and a computer.
6. As an employee with an old token on my device, I want to log in again normally, so that the old token does not block me.
7. As an employee who mistypes a password a few times, I want to be able to try again after a minute, so that I am never locked out permanently.
8. As an employee, I want nobody else to be able to lock me out permanently by guessing my password, so that I can always start my shift.

### Logging out and expiry

9. As an employee on a shared device, I want to log out, so that the next person cannot act as me.
10. As an employee, I want logout to end only the current session, so that my other devices keep working.
11. As an employee, I want a token to stop working as soon as I log out, so that a copy of it is useless.
12. As an employee who forgot to log out, I want the session to end by itself, so that it does not stay open for days.

### Managing employees

13. As an administrator, I want to create an employee with a username and a first password, so that they can start work.
14. As an administrator, I want to enter passwords through a hidden prompt, so that they do not appear on the screen or in the shell history.
15. As an administrator, I want weak passwords to be rejected, so that they are hard to guess.
16. As an administrator, I want an invalid or taken username to be rejected with a clear message, so that I can correct it.
17. As an administrator, I want usernames that differ only in letter case to count as the same, so that two employees are not confused.
18. As an administrator, I want to set a new password for an employee who forgot theirs, so that they can work again.
19. As an administrator, I want a password change to end all of the employee's sessions, so that a person who knew the old password loses access.
20. As an administrator, I want to deactivate an employee, so that they lose access from their next request on every device.
21. As an administrator, I want a deactivated employee to stay on record, so that their past work keeps its author.
22. As an administrator, I want a deactivated employee's username to stay taken, so that past work is never attributed to another person.
23. As an administrator, I want to activate a deactivated employee with a new password, so that I can bring back a returning employee or correct a mistake.
24. As an administrator, I want a clear message when I name an employee who does not exist, so that I notice a typing error.

### Protecting the API

25. As the shop owner, I want every endpoint except health and login to require authentication, so that outsiders cannot see or change the inventory.
26. As the shop owner, I want no public registration, so that nobody can make themselves an employee.
27. As the shop owner, I want login attempts to be limited, so that passwords cannot be guessed quickly.
28. As the shop owner, I want a failed login to look the same for an unknown username, a wrong password and a deactivated employee, so that outsiders cannot learn who works here.
29. As the shop owner, I want a leaked database to contain no usable tokens or passwords, so that a leak does not give access.
30. As a developer, I want new endpoints to require authentication without extra work, so that I cannot expose one by forgetting a setting.
31. As a developer, I want a test to fail when a route is public by accident, so that the mistake is found before release.

### Using the API from a client

32. As a client developer, I want to send the token in a standard header, so that any kind of client can use the API.
33. As a client developer, I want a missing, invalid or expired token to always give the same status, so that I know when to show the login screen.
34. As a client developer, I want errors in one consistent JSON form, so that I can handle them in one place.
35. As an operator, I want the health endpoint to work without a token, even if a bad token is sent, so that monitoring stays simple.
36. As an operator, I want to change the session lifetime through a setting, so that I do not need a code change.
37. As an operator, I want expired sessions to be cleaned up, so that they do not pile up in the database.

## Implementation Decisions

The two main decisions are recorded in ADR-0002 (`Employee` as the user model) and ADR-0003 (server-side session tokens). No new dependency is needed.

### Employee

- `Employee` is Django's user model, built on `AbstractBaseUser`. It holds a username, a password, an active flag and Django's service dates.
- Django's `auth` and `contenttypes` apps are installed. `admin` and `sessions` are not.
- All employees have the same access. There are no roles.
- A username contains only Latin letters, digits, `.`, `_` and `-`. It is stored in lowercase and is unique. Cyrillic is not allowed, because some of its letters look the same as Latin ones.
- A password has at least 12 characters, is not a common password and is not similar to the username.
- An employee is never deleted.

### Session

- A session belongs to one employee and stores the SHA-256 hash of its token and its expiry time. The plain token appears only in the login response.
- Tokens are generated with a cryptographically secure random source, with at least 256 bits of randomness.
- A session ends 12 hours after login. The lifetime is a setting. There is no renewal, inactivity timeout or refresh token.
- Every authenticated request checks that the session exists, has not expired, and belongs to an active employee.
- Each successful login deletes that employee's expired sessions. There is no separate cleanup command.

### Management commands

There are four commands, for creating an employee, changing a password, deactivating and activating. An administrator runs them on the server. Passwords come from a hidden prompt, never from a command argument.

- Changing a password and deactivating both end all of the employee's sessions.
- Activating sets a new password.
- Django's `auth` app has its own `changepassword` command, which leaves sessions alive. Our password command replaces it under the same name. For this, our app must come before `auth` in the list of installed apps.

### API contract

Paths have no trailing slash. Messages are in English. Errors other than field validation have the form `{"detail": "..."}`.

`POST /login` is public and takes `username` and `password`:

| Case | Response |
| --- | --- |
| Correct credentials | `200` with `token` and `expires_at` (UTC) |
| Unknown username, wrong password, or deactivated employee | `401`, the same response in all three cases |
| Missing field | `400` |
| Too many attempts | `429` |

`POST /logout` requires authentication, ends only the current session and returns `204`.

The client sends `Authorization: Bearer <token>`. A missing, invalid or expired token gives `401` with `WWW-Authenticate: Bearer`.

`/health` and `/login` ignore the `Authorization` header, so they use no authentication classes. In that case Django REST Framework turns an authentication error into `403`, so the login endpoint must make sure that it returns `401`.

### Login rate limit

- 5 attempts per minute for each pair of username and IP address, and 30 per minute for each IP address. Successful attempts count too. The username is compared in lowercase.
- There is no permanent lockout.
- The number of trusted proxies is set to 0. By default, Django REST Framework trusts the `X-Forwarded-For` header, which a client can forge to avoid the limit.

### Closed by default

The framework-wide defaults are token authentication and "authenticated only". Health and login opt out explicitly.

## Testing Decisions

A good test checks what a caller can observe and does not depend on internal structure. The tests use two seams, confirmed with the project owner:

1. **HTTP requests through Django's test client.** This is the existing seam, used by the health endpoint tests.
2. **Running the management commands.** This is a new seam, needed because employees can be created and changed only this way. A typical test runs a command and observes the effect over HTTP.

Models, session handling and rate limiting get no separate tests. Two checks look behind the seams on purpose: the route check and the check that the database holds no plain token.

Cover at least:

- every row of the login table, and a login with an old token in the header;
- login with a different letter case in the username;
- a missing, invalid and expired token, including the `WWW-Authenticate` header;
- logout ends the current session and leaves the employee's other sessions working;
- a password change and a deactivation end all sessions;
- an activated employee can log in with the new password;
- the username and password rules, and naming an employee who does not exist;
- both rate limits, including a forged `X-Forwarded-For` header;
- health works without a token and with an invalid one;
- the database does not contain the plain token;
- a walk over all routes, which fails if a route other than health and login is open or is not a Django REST Framework view. Plain Django views do not follow the framework's defaults.

Rate limit counters live in a cache shared by all tests in a process, so clear it between tests. Existing health and database tests must keep passing unchanged.

## Out of Scope

- A registration endpoint and invitations.
- Roles and permissions.
- Changing or resetting a password through the API.
- An endpoint that returns the current employee.
- Refresh tokens and session renewal.
- The Django admin site.
- HTTPS setup and deployment.

## Further Notes

- Update the README with the management commands, how to log in and send the token, and the rule that the API must run behind HTTPS outside a local machine. Describe any new environment variable in the example environment file, and set it in the test settings.
- Accepted limitation: rate limit counters are in process memory. They reset on restart and are not shared between processes.
- If the API later runs behind a proxy, the number of trusted proxies must change. Otherwise all clients share one IP address for the rate limit.
- An administrator knows the first password of each employee, because employees cannot change it themselves yet.
