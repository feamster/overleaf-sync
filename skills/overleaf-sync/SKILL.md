---
name: overleaf-sync
description: Edit an Overleaf-synced paper repo safely, and resolve Overleaf/GitHub sync conflicts without losing anyone's work. Use BEFORE making any edit to a paper repo under ~/Documents/research that has an `overleaf` remote or .github/workflows/overleaf-sync.yml (cite fixes, wording passes, comments, Makefile/bib changes). Also use when Nick says "fix the sync", "resolve the Overleaf conflict", "sync is broken", "GitHub is behind Overleaf", gets a failed "Sync with Overleaf" run email, or an `overleaf-sync-conflict*` branch exists. Not for setting up a new synced repo (that is the recipe in ~/src/overleaf-sync/README.md).
---

# Overleaf sync: edit Overleaf-first, resolve conflicts by keeping both sides

Co-authors write in Overleaf. Nick's edits arrive through GitHub (made by Claude). The
GitHub Action pulls Overleaf into GitHub twice a day and pushes GitHub commits to Overleaf
on push. A conflict happens only when a GitHub commit and an Overleaf edit touch the same
lines before the GitHub commit reaches Overleaf. Nothing resolves those automatically: no
API key, and no blanket "one side wins". Overleaf-wins silently drops Nick's edits.
GitHub-wins silently overwrites co-authors' text, and they will not notice.

## Setup facts

(Never write a dollar sign followed by a digit in this file: the skill loader substitutes them with the invocation arguments.)

- Overleaf URL: `git remote get-url overleaf`, i.e. `https://git.overleaf.com/<project-id>`.
- Token: `~/Library/CloudStorage/Box-Box/mcp-auth/overleaf/git-token` (user `git`). Global git
  config sets the wrong username for git.overleaf.com, so always pass the token inline with
  `-c credential.helper=`. Never print it: pipe output through `sed 's/git:[^@]*@/git:***@/'`.
- Overleaf branch is `main` or `master`; check with `git ls-remote <url>`.

```bash
TOK=$(cat ~/Library/CloudStorage/Box-Box/mcp-auth/overleaf/git-token)
OL="https://git:${TOK}@git.overleaf.com/$(git remote get-url overleaf | sed 's#.*/##')"
OLB=$(git -c credential.helper= ls-remote --symref "$OL" HEAD | sed -n 's#^ref: refs/heads/\([^[:space:]]*\).*#\1#p')
git -c credential.helper= fetch -q "$OL" "$OLB:refs/remotes/overleaf/$OLB"
```

## 1. Editing a paper (every time, before any edit)

1. Fetch Overleaf (above). If `origin/main` and `overleaf/$OLB` differ, bring local `main`
   up to Overleaf first: `git merge --ff-only overleaf/$OLB`, or resolve per section 2 if it
   won't fast-forward. Never start edits on a stale tree.
2. Make the edits. Keep each batch small and push it promptly. Don't leave edits
   uncommitted while doing long research.
3. Right before pushing, fetch Overleaf again. If it moved, merge it in (usually clean).
4. Push to **Overleaf first**, then GitHub:
   `git -c credential.helper= push "$OL" HEAD:$OLB && git push origin main`.
   The Action then has nothing to push, so there is no window for a conflict.
5. If `make` exists, run it before pushing. Don't push a build break into Overleaf.

## 2. Resolving a conflict (keep both sides)

Signals: a failed "Sync with Overleaf" run, an `overleaf-sync-conflict` branch (older repos
have dated `overleaf-sync-conflict-YYYYMMDD-HHMMSS` branches, one per run), or
`git merge-base --is-ancestor origin/main overleaf/$OLB` failing while Overleaf has newer
commits.

1. Find the cause before changing anything: `gh run list`, then
   `gh run view <id> --log | grep -E 'CONFLICT|warning|error'`. Identify the GitHub-side
   commit(s) that never reached Overleaf: `git log overleaf/$OLB..origin/main`.
2. Conflict branches are only the bot's failed attempts at that same merge, each superseded
   by the next. Don't merge them. Confirm by checking that their parents are the stuck
   GitHub commit plus an Overleaf snapshot (`git log -1 --format=%p <branch>`).
3. `git checkout main && git merge --no-commit overleaf/$OLB`.
4. For each conflicted hunk, **start from Overleaf's text and re-apply the intent of the
   GitHub change** to it. Don't take the old GitHub text. Examples:
   - an empty `\cite{}` → `\citeneeded{topic}` becomes the same substitution in the new sentence;
   - a `Table \ref{}` fix is applied to the rewritten paragraph;
   - an edit to a file Overleaf renamed or split is ported into the new file(s); then
     `git rm` the stale old file (modify/delete conflict).
   Also check that each GitHub change still applies. If a co-author already fixed it (e.g.
   filled the cite), drop it.
5. **When the intent can't be re-applied** (the co-author rewrote the passage, or both sides
   made substantive wording changes to the same sentences): keep Overleaf's text and put
   Nick's version right after it as a visible note, so co-authors see it in Overleaf:
   `\nf{Nick's version (sync conflict YYYY-MM-DD): <his text>}`.
   Use the paper's Nick macro (usually `\nf`; check main.tex). Escape `%`, `#` and `&`, and avoid
   nesting the note inside another macro's argument. Never silently drop either side.
6. Make sure no conflict markers remain (`git grep -n '^<<<<<<<\|^>>>>>>>'`), then run `make`.
7. Commit with a message that says what happened and lists every hunk handled in step 5.
   End with the session's attribution line.
8. Fetch Overleaf again and confirm a fast-forward (`git merge-base --is-ancestor overleaf/$OLB HEAD`).
   If Overleaf moved, merge again. Then push Overleaf first, then GitHub (section 1, step 4).
9. Delete the conflict branch(es): `git push origin --delete <branch>`. Watch the next
   Action run (`gh run list -L 1`) to confirm it succeeds.
10. Report to Nick: the cause, which edits were re-applied, which became `\nf{}` notes, and
    where. If the repo has a status issue, add a comment there.

## 3. Workflow hygiene

The Action must **fail** (`exit 1`) on a conflict and reuse a single `overleaf-sync-conflict`
branch. The old template exited 0 with only a warning, so a conflict could go unnoticed for a week
(suno-ai-music-disclosure, Dec 2026). If a repo's `.github/workflows/overleaf-sync.yml`
still contains `overleaf-sync-conflict-$(date` or the conflict path ends in `exit 0`, tell
Nick and offer to update it from `~/src/overleaf-sync/overleaf-sync.yml`. Pushing a workflow
change needs a gh token with `workflow` scope (`gh auth refresh -s workflow`).
