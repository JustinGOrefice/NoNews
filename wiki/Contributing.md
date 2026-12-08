# Contributing

## Branches and pull requests

`main` is protected by a ruleset:

- All changes go through a pull request. Direct pushes, force-pushes, and deleting `main` are blocked.
- All CI and CodeQL checks must pass, and the branch must be up to date with `main` (use the
  **Update branch** button).
- History stays linear: PRs are **squash** or **rebase** merged. The squash commit uses the PR
  title and description, so write those well.
- Review threads must be resolved before merging.
- Claude reviews every pull request
  ([`claude-review.yml`](https://github.com/JustinGOrefice/NoNews/blob/main/.github/workflows/claude-review.yml)):
  inline comments on problems it finds, or an approval if it finds none. Its `review` check is
  required, and a second ruleset, "Require an approval", requires one approval, which Claude's
  is enough for. Admins and Dependabot can bypass the approval, and nothing else: the checks,
  resolved threads and linear history apply to admins too.
- The approval has to come after the branch's last push. GitHub keeps an approval when a push
  leaves the diff as it was, such as bringing the branch up to date with `main`, but the
  ruleset no longer counts it, so Claude's review of the new commit has to approve again.
- A pull request can't merge while CodeQL finds a high or critical security alert, or an
  error, in it (the "Code scanning" ruleset). Nobody can bypass that one.
- A pull request that changes `claude-review.yml` isn't reviewed, because the action runs only
  the version on `main`. It gets no approval, so an admin merges it, bypassing the rule.
- A pull request that changes text written outside the project is reviewed but not approved.
  That means recorded feeds (`backend/tests/fixtures/recorded/`) and eval cases and results
  (everything but the Python files in `backend/evals/` and `.claude/hillclimb/`). Claude reads
  that text with the diff, and it could tell Claude to approve, so Claude isn't given the
  approve command for such a pull request. An admin reads it and merges it, bypassing the rule.
- Merged branches are deleted automatically. Turn on auto-merge (`gh pr merge --auto --squash`)
  and a pull request merges as soon as Claude approves, the checks pass and the threads are
  resolved.

Name branches `feature/<name>` (or `fix/<name>` for bug fixes).

## Issues

Use the issue forms: **Bug report**, **Feature request**, or **Story problem** for a
misclassified, slanted, or inaccurate story (labelled `editorial`).

Report security vulnerabilities privately. See [`SECURITY.md`](https://github.com/JustinGOrefice/NoNews/blob/main/SECURITY.md).

## Documentation

Docs are the pages of this wiki. They are kept in the repository's
[`wiki/`](https://github.com/JustinGOrefice/NoNews/tree/main/wiki) folder and published here
whenever a merge to `main` changes them
([`wiki.yml`](https://github.com/JustinGOrefice/NoNews/blob/main/.github/workflows/wiki.yml)).
When a change affects setup or behaviour, update the page in the same pull request.

Edit the pages in `wiki/`, not on the wiki site. A change made on the site isn't in the
repository, and the next publish stops instead of overwriting it. To recover, copy the change
into `wiki/` with a pull request, then run "Publish the wiki" by hand from the Actions tab
with **overwrite** ticked.

Besides `wiki/`, the repository keeps what code or GitHub reads directly:
the [README](https://github.com/JustinGOrefice/NoNews/blob/main/README.md), the [editorial policy](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/editorial_policy.md),
`SECURITY.md`, `LICENSE`, `app/AGENTS.md` (instructions for AI coding agents), and the
`.github/` templates.
