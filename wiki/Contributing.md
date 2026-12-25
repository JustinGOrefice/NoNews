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
- The reviewer may run only the commands the workflow lists: it reads the pull request, comments
  on that pull request alone with the text given inline, and approves only that one. Any other
  command is denied, not left to a safety review.
- The approval has to come after the branch's last push. GitHub keeps an approval when a push
  leaves the diff as it was, such as bringing the branch up to date with `main`, but the
  ruleset no longer counts it, so Claude's review of the new commit has to approve again.
- A pull request can't merge while CodeQL finds a security alert of medium severity or higher,
  or another alert at error or warning level, in it (the "Code scanning" ruleset). Nobody can
  bypass that one.
- A pull request that changes `claude-review.yml` isn't reviewed, because the action runs only
  the version on `main`. It gets no approval, so an admin merges it, bypassing the rule.
- A pull request that changes text written outside the project is reviewed but not approved.
  That means test fixtures (everything under `backend/tests/fixtures/`: recorded feeds, saved
  pages and sample data) and eval cases and results (everything but the Python files in
  `backend/evals/` and `.claude/hillclimb/`). Claude reads that text with the diff, and it could
  tell Claude to approve, so Claude isn't given the approve command for such a pull request. An
  admin reads it and merges it, bypassing the rule.
- Merged branches are deleted automatically. Turn on auto-merge (`gh pr merge --auto --squash`)
  and a pull request merges as soon as Claude approves, the checks pass and the threads are
  resolved.

Name branches `feature/<name>` (or `fix/<name>` for bug fixes).

## Licence of contributions

NoNews is licensed under the AGPL (`AGPL-3.0-only`) with an additional permission, under the
AGPL's section 7, to distribute it through app stores such as Apple's App Store and Google Play,
whose terms add restrictions the AGPL alone doesn't allow. The permission's text is in the
[README](https://github.com/JustinGOrefice/NoNews#additional-permission-for-app-stores-agpl-section-7).
Contributions are accepted under the same terms: by opening a pull request, you license your
contribution under `AGPL-3.0-only` with that permission. Code from elsewhere that a pull request
adds keeps its own licence: say which in the pull request, and add its notice to
`app/THIRD_PARTY_NOTICES.md` if it goes into the app.

Text that other publishers wrote, saved for tests under `backend/tests/fixtures/` or quoted in
eval cases, isn't covered by the AGPL and belongs to its publishers (see the
[README](https://github.com/JustinGOrefice/NoNews#text-from-other-publishers)). Where a test
only needs a news story, make one up, as the integration tests' news outlet does.

## Issues

Use the issue forms: **Bug report**, **Feature request**, or **Story problem** for a
misclassified, slanted, or inaccurate story (labelled `editorial`).

### Before picking one up

An issue's body says where it started, not where it stands. Before you suggest an issue as work,
or start on one:

1. Read its comments (`gh issue view N --comments`). Later comments record research, decisions
   and what shipped.
2. Look at the pull requests that mention it, in the issue's timeline on GitHub or with the
   command in [`CLAUDE.md`](https://github.com/JustinGOrefice/NoNews/blob/main/CLAUDE.md). A
   merged one may have done the work already.
3. Search the code for the feature. It may be built and switched off behind a setting: the
   Balance page (#90) was built in #155 and waits for `NONEWS_PUBLISH_BALANCE`.
4. Check its labels for what it waits on (below).

### What an issue waits on

These labels mean an issue can't move until something outside the code happens:

| Label | Waits on |
|---|---|
| `needs owner action` | the owner: an email, a sign-up or a form only they can send |
| `needs decision` | the owner's choice on a product, editorial or privacy call the issue sets out |
| `needs spend approval` | approval to spend: a paid live check, an eval run or a paid plan |
| `needs readers` | real readers: traffic, or which regions people read |
| `needs city source` | a city: a usable record of council actions, an API or an access token |

`needs hosting` waited on the live server. It is no longer used: the server has been live since
2026-12-17.

When work changes what an issue waits on, fix its labels. Then keep one dated **Status** line at
the top of its body, for example "**Status (2026-12-22):** parked until the City Clerk replies".
Edit that line rather than adding another. The comments keep the history, and the Status line
says where things stand.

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
`SECURITY.md`, `LICENSE`, `app/THIRD_PARTY_NOTICES.md` (the notices of code from elsewhere,
such as Expo's app template), `CLAUDE.md` (instructions for AI agents working on the project),
`app/AGENTS.md` (the app's instructions for AI coding agents), and the `.github/` templates.
