# NoNews wiki

**News that matters, without the noise.** The [README](https://github.com/JustinGOrefice/NoNews/blob/main/README.md) has the overview and a
quick start. Everything else lives here.

These pages are published from the repository's
[`wiki/`](https://github.com/JustinGOrefice/NoNews/tree/main/wiki) folder: edit them there, not
on this site ([[Contributing]]).

## Using and running NoNews

- [[How It Works]]: the pipeline from RSS feeds to the app, and how the policy is versioned.
- [[Backend Setup]]: run ingest and the API, options, scheduling, and cost.
- [[Hosting]]: the production server: Docker Compose, HTTPS, scheduled ingest, backups.
- [[App Setup]]: run the Expo app.
- [[Testing on a Phone]]: Expo Go, LAN access, and WSL2 networking.
- [[Donate Button]]: the Support NoNews card and store rules.
- [[Publishing]]: App Store and Google Play builds with EAS, and the stores' privacy forms.
- [[Privacy]]: the privacy policy: what stays on the phone, what the app sends, and what the
  server keeps.

## Working on NoNews

- [[Development]]: pre-commit, checks, and CI.
- [[Classifier Eval]]: the labelled eval set that every policy or model change must pass, how to run it, and results.
- [[Contributing]]: branches, pull requests, issues, and where docs go.

## Planning

- [[Philosophy]]: what a NoNews story is for, and the editorial decisions behind the policy.
- [[Monetization]]: running costs, which revenue models fit, and the funding plan.
- [[Roadmap]]
- [[Editorial Policy Review]]: open questions for the review of the editorial policy before launch.
- [[Personalization]]: design notes for personalizing the feed without filter bubbles.

The editorial policy itself stays in the repository at
[`backend/src/nonews/editorial_policy.md`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/editorial_policy.md),
because the classifier reads it directly and changes to it must go through a reviewed pull request.
