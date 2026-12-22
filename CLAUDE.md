# NoNews: instructions for AI agents

The project's docs are the wiki pages in `wiki/`: start with `wiki/Home.md`, and read
`wiki/Contributing.md` before opening a pull request. The app has its own Expo instructions in
`app/AGENTS.md`.

## Before you suggest or start work on an issue

An open issue isn't a to-do item. Its body says where it started. Where it stands now is in its
comments, its labels and the pull requests that mention it. On 2026-12-22 an agent suggested
building the Balance page (#90), which #155 had already built and switched off. It also
suggested researching Los Angeles (#100), which had been researched and parked two weeks
before. It had read only the titles and labels.

Before you suggest an issue as work, or start on one (N is its number):

1. Read the whole issue, comments included: `gh issue view N --comments`. Later comments record
   research, decisions and what shipped.
2. List the pull requests and issues that mention it, merged ones included:

   ```
   gh api --paginate repos/JustinGOrefice/NoNews/issues/N/timeline --jq '.[] | select(.event=="cross-referenced") | .source.issue | "#\(.number) \(if .pull_request.merged_at then "merged" else .state end): \(.title)"'
   ```

3. Search the code and wiki for the feature itself (`git grep -i <word>`). A feature can be
   built and switched off behind a setting, like the Balance page (`NONEWS_PUBLISH_BALANCE`).
4. Read the labels. An issue labelled `needs ...` waits on something: the owner, a decision,
   spend, readers or a city. That isn't free work, whatever its body asks for. The labels are
   listed in `wiki/Contributing.md`.

Then say what's already done and what the issue waits on, not only what its body asks for.

## When you change what an issue waits on

Keep its state readable without its comments:

- Fix its labels.
- Keep one dated **Status** line at the top of its body, and edit that line rather than adding
  another. For example: "**Status (2026-12-22):** built and switched off (#155); waits until
  about 2027-01-17 for a month of live counts."

The comments keep the history. The Status line says where things stand.
