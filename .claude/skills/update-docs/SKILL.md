---
name: update-docs
description: Check the current branch's changes against this repo's docs (CLAUDE.md, docs/, .claude/rules/) and update anything that drifted. Use before finishing a branch, or when asked to sync/update docs.
---

# Update docs

1. See what changed: `git diff main...HEAD --stat` plus uncommitted `git diff` / `git status`.
2. For each changed area, check the matching doc and fix only what is now wrong or missing:

   | Changed                                              | Check                                   |
   | ---------------------------------------------------- | --------------------------------------- |
   | `app/features/**` routes, `schemas.py`               | `docs/api-contract.md`                  |
   | `sql/`, `app/language/`, `scripts/`, similarity/reveal logic | `docs/architecture.md`          |
   | `Makefile`, `requirements.txt`, setup steps          | `CLAUDE.md` Commands/Gotchas, `README.md` |
   | Conventions in an area                               | the matching `.claude/rules/*.md`       |
   | A listed gotcha got fixed                            | remove it from `CLAUDE.md`              |

3. If a response shape changed, add or update a "Known drift" section in
   `docs/api-contract.md` until the app catches up, and tell the user the frontend
   (`../song-guesser-app`) needs a matching change.
4. Keep edits minimal and concise: correct facts, don't pad. CLAUDE.md stays short — put detail
   in `docs/`. Never edit `docs/archive/` (gitignored history) or `docs/notes/` (user's notes).
5. Summarise what you updated, and anything you were unsure about, for the user.
