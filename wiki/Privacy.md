# Privacy

**Effective 17 December 2026.** This is the privacy policy of the NoNews app for iPhone and
Android, and of its web version at `nonews.dev`. Questions go to the NoNews editor at
[editor@nonews.dev](mailto:editor@nonews.dev).

**In short:** NoNews has no accounts, no ads and no tracking. What you choose in the app stays
on your phone. The few things the app sends carry nothing that says who you are, and the server
doesn't keep your internet address.

## What stays on your phone

These are kept on your phone only and never sent:

- Your interests: the topics, sports and teams you follow, what you chose to see less of, your
  region, and whether you prefer quick updates or long reads.
- Saved stories.
- Which stories you opened in the last 18 days, so the feed can show them as read.
- Which stories and sections you already gave feedback on, so you aren't asked twice.
- The daily digest time. The digest is a reminder your phone schedules itself; no server sends
  it, and it is off unless you turn it on.
- Each section's latest stories, so they show at once and offline.

On the web these are kept in your browser's storage instead, and there is no daily digest. The
web version sets no cookies. Deleting the app (or clearing the
site's data in your browser) deletes all of it.

**Teams you follow** never leave your phone: the app downloads every league's final scores and
picks out your teams' games itself, so the server never learns which teams you follow.

**Your phone's Region setting** is read on the phone only, to suggest a region (for example
"Your phone's region is the United Kingdom"). It is never sent. Your region changes only if you
tap to accept. On the web the suggestion comes from your browser's language, in the same way.

## What the app sends, and what the server keeps

The app talks only to the NoNews server (`api.nonews.dev`), over HTTPS. Nothing it sends includes
a name, an email address, an account, a device or advertising ID, or your GPS location.

The web version's pages come from the same server, at `nonews.dev`. As with any website, opening
a page there tells the server which page you asked for. It keeps no record of that.

| What the app sends | When | What the server keeps |
| --- | --- | --- |
| Requests for stories, with your region if you set one (for example `us-oh`) | When you read | Nothing about you. If your region has its own local sources (a state, city or country), the server notes that someone asked for that region that day, so it keeps preparing its stories: only the region and the date, no time, count or anything else. Those notes are deleted after 30 days. |
| "This was useful" or "not for me" (with the reason, and the topic, sport or team when you choose to see less of it), and whether a section had the right amount of stories | When you tap them | The story or section, your answer and the time |
| A problem report: the reason and an optional note | When you send one | The story, the reason, the note and the time. The editor reads every report, and gets an email when new ones come in. The email names the story, the reason and the time, and says whether there is a note, but the note itself stays on the server. Please don't put personal information in the note. |
| The weekly check-in: only whether the app was also opened the week before | At most once a week, on its own | The week and that yes or no |

Feedback, reports and check-ins are counted for the editor, to see whether NoNews is useful.
They never change which stories you see. Because none of it is tied to you, the server can't
tell which answers are yours.

**Your internet address.** Every connection to a server shows it your internet address. The
NoNews server uses it only to limit how many reports, feedback answers and check-ins one network
can send in an hour. For that, the address (for IPv6, its network) is held in memory for about
an hour and then forgotten. It is never written to disk. The server keeps no access log: no
record of who asked for what. Error messages are logged without your address.

**Backups.** The server's database, with the feedback, reports and check-ins above, is backed
up every night. The copies on the server are deleted after 7 days, and the copies in private
off-server storage after 30 days.

## Other services

- **Story links** open the source's own site (a news outlet, a government site, a court). That
  site's privacy policy applies there.
- **Support NoNews**, where the app shows it, opens Ko-fi, which handles any donation. Ko-fi's
  privacy policy applies there; NoNews learns nothing from the app about who donated.
- **Emailing the editor** opens your own email app. Mail to `editor@nonews.dev` is forwarded by
  Cloudflare Email Routing to the editor's inbox. The editor uses your email address and message
  only to answer you.
- **Hosting.** The server runs at DigitalOcean, and its backups are stored with Cloudflare R2.
  They store the data above for NoNews and don't use it for anything else. The editor's email
  about new problem reports is sent through a mail service, and holds no note and nothing about
  who sent the report.

NoNews doesn't sell or share data with anyone, and uses no analytics, advertising or
crash-reporting services.

## Children

NoNews is a general news app and isn't directed at children. It asks no one, of any age,
for anything that identifies them.

## Your choices

- Everything on your phone is yours to change or delete in the app, or by deleting the app.
- If you wrote something in a problem report that you want removed, email the editor with the
  story and what you wrote, and the whole report will be deleted (the backups that still hold
  it are gone within 30 days).
- Other answers can't be found or deleted one by one, because nothing ties them to you.

## Changes

If this policy changes, the new version will be posted here with a new effective date. The
history of this page is in the NoNews repository
([`wiki/Privacy.md`](https://github.com/JustinGOrefice/NoNews/commits/main/wiki/Privacy.md)).
