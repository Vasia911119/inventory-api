## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature-slug>/`. See `docs/agents/issue-tracker.md`.

Do not read the `spec.md` of a finished feature unless the user asks for it. A feature is finished when every ticket in its `issues/` directory has `**Status:** done`; check with a search for the `Status:` lines, and ignore the status in `spec.md` itself, which is not updated.

### Triage labels

Default vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Ticket workflow

After `implement`, leave the work uncommitted, even though the skill says to commit: the ticket waits for the user's review. Mark it done only when the user says the review has passed. Then, in this order:

1. Commit all of the ticket's uncommitted changes.
2. Set `**Status:** done` in the ticket's Markdown file and commit that change separately.
3. Push the commits.

Write commit messages in English, in Conventional Commits format. Every commit for a ticket names the ticket's number and slug, e.g. `feat: add user registration (01-register)`.
