# 04: Change a password, deactivate and activate an employee

**What to build:** An administrator can set a new password for an employee, take away an employee's access at once, and give it back later. Each action is a command on the server.

Read the spec (`.scratch/employee-auth/spec.md`) and ADR-0002 first.

**Blocked by:** 02 (Require authentication by default and log out)

**Status:** ready-for-agent

- [ ] A command changes an employee's password and ends all of their sessions. The old password no longer works, and the new one does.
- [ ] This command replaces Django's own `changepassword` under the same name, because Django's version leaves sessions alive.
- [ ] A command deactivates an employee and ends all of their sessions. Their tokens give `401` from the next request.
- [ ] Login as a deactivated employee gives the same `401` response as a wrong password.
- [ ] A deactivated employee stays in the database, and creating an employee with the same username is rejected.
- [ ] A command activates a deactivated employee and sets a new password. The employee can log in with it, and tokens from before the deactivation still do not work.
- [ ] New passwords come from a hidden prompt and follow the same rules as in ticket 01. A rejected password changes nothing.
- [ ] Every command accepts the username in any letter case, and shows a clear message if the employee does not exist.
- [ ] These actions do not affect the sessions of other employees.
- [ ] The README describes all the commands for managing employees.
