# 03: Limit login attempts

**What to build:** Somebody who tries many passwords in a short time gets `429` instead of further attempts. An employee who mistyped their password can try again after a minute, and nobody is ever locked out permanently.

Read the login rate limit section of the spec (`.scratch/employee-auth/spec.md`) first.

**Blocked by:** 01 (Create an employee and log in)

**Status:** ready-for-agent

- [ ] The sixth login attempt within a minute for the same username and IP address gives `429`, even with the correct password. Successful attempts count too.
- [ ] A different letter case of the username counts as the same username.
- [ ] The 31st login attempt within a minute from one IP address gives `429`, whatever usernames it uses.
- [ ] Reaching the limit for one username does not stop another employee at the same IP address from logging in, while the limit for the IP address is not reached.
- [ ] Login works again when the minute has passed.
- [ ] A forged `X-Forwarded-For` header does not avoid either limit.
- [ ] The `429` response has the form `{"detail": "..."}`.
- [ ] Rate limit counters are cleared between tests, so that tests do not affect each other.
- [ ] The README describes the limits. It says that the counters reset on restart and are not shared between processes, and that the number of trusted proxies must change if the API runs behind a proxy.
