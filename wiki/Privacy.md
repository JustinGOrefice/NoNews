# Privacy

**Effective 1 January 2027.** This is the privacy policy of the NoNews app for iPhone and
Android, and of its web version at `nonews.dev`.

**Who runs NoNews.** NoNews is run by the NoNews editor, who decides what NoNews keeps and why.
Questions, requests and complaints about your data go to the editor at
[editor@nonews.dev](mailto:editor@nonews.dev).

**In short:** NoNews has no accounts, no ads and no tracking. What you choose in the app stays
on your phone. The few things the app sends carry nothing that says who you are, the server
doesn't keep your internet address, and what it keeps is deleted after 12 months.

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
| The weekly check-in: only whether the app was also opened the week before | At most once a week, on its own, while it is on (below) | The week and that yes or no |

Feedback, reports and check-ins are counted for the editor, to see whether NoNews is useful.
They never change which stories you see. Because none of it is tied to you, the server can't
tell which answers are yours.

**The weekly check-in** is NoNews's own count of returning readers, kept on NoNews's server. No
analytics service is involved. You can turn it on or off on the About screen, under "Weekly
check-in". Until you choose, it is off if you haven't set a region, or if your region is in the
United Kingdom or the European Union, and on for any other region. While it is off, the app sends
no check-in at all.

**Your internet address.** Every connection to a server shows it your internet address. The
NoNews server uses it only to limit how many reports, feedback answers and check-ins one network
can send in an hour. For that, the address (for IPv6, its network) is held in memory for about
an hour and then forgotten. It is never written to disk. The server keeps no access log: no
record of who asked for what. Error messages are logged without your address.

**Backups.** The server's database, with the feedback, reports and check-ins above, is backed
up every night. The copies on the server are deleted after 7 days, and the copies in private
off-server storage after 30 days.

## How long it's kept

- **Feedback and problem reports** are deleted 12 months after they were sent, note and all.
- **Check-ins** keep only their week, so each is deleted once its whole week is 12 months old:
  at most a week later.
- **What stays after that** is a weekly count for the editor: how many answers of each kind each
  week, by story or section, answer and reason, and how many check-ins came back. No note and
  nothing about who sent them, so the editor can still compare one year with the last.
- **Region notes** are deleted after 30 days, and **your internet address** is forgotten after
  about an hour (above).
- **Backups** hold what was deleted for up to 30 more days, until they are deleted too.
- **Email to the editor** stays in the editor's mailbox. Ask, and it will be deleted.

## Other services

- **Story links** open the source's own site (a news outlet, a government site, a court). That
  site's privacy policy applies there.
- **Support NoNews**, where the app shows it, opens Ko-fi, which handles any donation. Ko-fi's
  privacy policy applies there; NoNews learns nothing from the app about who donated.
- **Emailing the editor** opens your own email app. Mail to `editor@nonews.dev` is forwarded by
  Cloudflare Email Routing to the editor's inbox. The editor uses your email address and message
  only to answer you.
- **Hosting.** The server runs at DigitalOcean, in the United States, and its backups are stored
  with Cloudflare R2. They store the data above for NoNews and don't use it for anything else.
  If you read NoNews from outside the United States, what the app sends is handled there. The
  editor's email about new problem reports is sent through a mail service, and holds no note and
  nothing about who sent the report.

NoNews doesn't sell or share data with anyone, and uses no third-party analytics, advertising
or crash-reporting services. The weekly check-in is NoNews's own count (above).

**Do Not Track.** NoNews doesn't track you, in the app or across other sites and apps. So it
works the same way whether or not your browser sends a Do Not Track or Global Privacy Control
signal.

## Why NoNews keeps what it keeps

Where data protection law such as the EU's or the UK's GDPR applies, these are the reasons, its
"legal bases", for what NoNews keeps:

- **Feedback, problem reports and the editor's weekly counts:** NoNews's legitimate interest in
  knowing whether it is useful and in fixing what readers report.
- **The weekly check-in:** your consent in the United Kingdom and the European Union, which is
  why it starts off there, and NoNews's legitimate interest elsewhere. Turning it off withdraws
  your consent from then on.
- **Your region in story requests, and the day's region note:** showing you the local stories
  you asked for.
- **Your internet address, held in memory for about an hour:** NoNews's legitimate interest in
  keeping the server from being flooded.
- **Email to the editor:** answering you.

## Children

NoNews is a general news app and isn't directed at children. It asks no one, of any age,
for anything that identifies them.

## Your choices and your rights

- Everything on your phone is yours to change or delete in the app, or by deleting the app.
- The weekly check-in can be turned off, or on, on the About screen.
- If you wrote something in a problem report that you want removed, email the editor with the
  story and what you wrote, and the whole report will be deleted (the backups that still hold
  it are gone within 30 days).
- Other answers can't be found or deleted one by one, because nothing ties them to you.

Where data protection law applies to you, you can ask the editor to see, correct or delete data
about you, to stop using it or to limit how it is used, and you can object to its use. Because
NoNews keeps nothing that says who you are, the editor can usually find only what you can point
to, such as a problem report you describe or an email you sent. Write to
[editor@nonews.dev](mailto:editor@nonews.dev).

You can also complain to a data protection authority: in the United Kingdom, the Information
Commissioner's Office
([ico.org.uk](https://ico.org.uk/make-a-complaint/data-protection-complaints/)); in the
European Union, the authority of the country you live in.

## Changes

If this policy changes, the new version will be posted here with a new effective date. The
history of this page is in the NoNews repository
([`wiki/Privacy.md`](https://github.com/JustinGOrefice/NoNews/commits/main/wiki/Privacy.md)).
