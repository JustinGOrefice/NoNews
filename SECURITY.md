# Security policy

## Reporting a vulnerability

Please **do not open a public issue** for security problems.

Report them privately through GitHub instead:
[**Report a vulnerability**](https://github.com/JustinGOrefice/NoNews/security/advisories/new)
(Security tab → Advisories → Report a vulnerability).

Include what you found, how to reproduce it, and what an attacker could do with it.
You should get a reply within 7 days. Once a fix is released, you'll be credited in the
advisory unless you'd rather not be.

## Supported versions

NoNews is an MVP. Only the latest commit on `main` gets security fixes.

## Scope

In scope:

- The backend (`backend/`): ingest pipeline, classifier, and API.
- The app (`app/`).
- Leaked secrets anywhere in this repository or its history.

Out of scope:

- Content from the news sources themselves. Report a misclassified or misleading story with
  the "Story problem" issue template instead.
- Vulnerabilities in third-party dependencies that are already public. Dependabot tracks
  those. Do report them if NoNews uses the dependency in an exploitable way.
