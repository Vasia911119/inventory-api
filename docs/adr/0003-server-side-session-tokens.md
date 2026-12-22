# Authenticate with opaque tokens stored on the server

A deactivated employee must lose access from the next request, and the kind of client that will call the API is not decided yet. Login therefore returns a random token that the client sends as `Authorization: Bearer <token>`. The server stores one row per session, with only the SHA-256 hash of the token, and checks it on every request.

A session ends 12 hours after login (configurable), with no renewal. An employee can have several sessions at once. Logout ends only the current one; a password change or deactivation ends them all.

## Considered Options

- **JWT**: rejected because immediate loss of access needs a database check on every request anyway, which removes its main benefit, and it adds a dependency.
- **Session cookie**: rejected because it ties the API to browsers and needs CSRF protection.
- **Django REST Framework's built-in `Token`**: rejected because it is stored in plain text, never expires, and allows only one token per employee.

## Consequences

- A leaked database does not reveal usable tokens. A fast hash is enough here because tokens are long and random, unlike passwords.
- Every authenticated request reads the database.
- The client decides where to keep its token, and must log in again when the session expires.
- Passwords and tokens travel in requests as they are, so outside a local machine the API must run behind HTTPS.
