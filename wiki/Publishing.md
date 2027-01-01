# Publishing to the App Store and Google Play

Publishing uses EAS (`npx eas-cli@latest build`), which builds in the cloud, so no Mac is needed
for the iOS build.

You'll need:

- An Apple Developer account ($99/yr).
- A Google Play developer account ($25 once). **Parked** ([#328](https://github.com/JustinGOrefice/NoNews/issues/328), owner
  decision 2026-12-17): a new personal account must first run a closed test with at least 12
  testers opted in for 14 days in a row
  ([Play Console Help](https://support.google.com/googleplay/android-developer/answer/14151465?hl=en)),
  and NoNews has no testers yet. The Google Play parts of this page wait for that.

The app's ID in both stores is `dev.nonews.app`, set as `ios.bundleIdentifier` and
`android.package` in `app/app.json`. It can't change once the app is published.

The iOS app is iPhone-only for now: `ios.supportsTablet` is not set, so on an iPad it runs as
the scaled-up iPhone app, and App Store review needs no iPad screenshots. The app is portrait
only on every device. Tablet support is to be revisited after launch
([#258](https://github.com/JustinGOrefice/NoNews/issues/258)).

Check the [[Donate Button]] rules before enabling donations in a store build.

Each production build gets a higher build number (`ios.buildNumber`, `android.versionCode`), as
both stores require for every upload: EAS keeps the number (`"appVersionSource": "remote"` in
`app/eas.json`) and the `production` profile raises it (`"autoIncrement": true`)
([#190](https://github.com/JustinGOrefice/NoNews/issues/190)). The version readers see,
`version` in `app/app.json`, is still raised by hand for each release.

Each EAS build runs `app/scripts/eas-build-post-install.sh` after it installs the packages
(package.json's `eas-build-post-install`, one of EAS's build lifecycle hooks). It writes the
packages' licences list that About's **Open-source licences** screen shows, and builds in the
commit the build is made from (EAS's `EAS_BUILD_GIT_COMMIT_HASH`) for About's **Source code**
link, which then goes to that commit's code
([#429](https://github.com/JustinGOrefice/NoNews/issues/429)). It hands the commit to Expo in
`.env.production.local` on EAS's build machine, which Expo reads when it bundles the app's
JavaScript for a release build. A build that has no commit, or bundles without that file, links
to the repository's main page instead. Build from a clean, pushed commit, so that the link
shows the code that's in the app.

Apple asks of every iOS build whether it uses encryption that needs export papers. The answer is
in `app/app.json`, so no build or upload stops to ask:
`ios.infoPlist.ITSAppUsesNonExemptEncryption` is `false`
([Apple's page on the key](https://developer.apple.com/documentation/bundleresources/information-property-list/itsappusesnonexemptencryption)).
The app's only encryption is the HTTPS that iOS provides, which is exempt. Change the answer
before adding any encryption of the app's own.

## Store listing

A draft of what both stores show on the app's page, for the owner to edit before the first
submission. It says only what the app does today; change it when the app changes, as with the
privacy forms below. The character limits are the stores' own, and each field is within them.

### Text

**App name** (both stores, 30 characters): `NoNews`

**Subtitle** (App Store, 30 characters): `News that matters, no noise`

**Short description** (Google Play, 80 characters):

> Decisions, good news, deep dives and sports. No outrage, no ads, no tracking.

**Promotional text** (App Store, 170 characters; it can change without a new build):

> Fewer stories, chosen with care: laws and rulings that were actually decided, good news
> with real results, ideas worth understanding, and sports told straight.

**Description** (both stores, 4,000 characters):

> NoNews keeps only the news that changes something, and leaves out the rest.
>
> Every story is one of four kinds:
>
> • Decisions: laws, court rulings, regulations and treaties that were actually decided, not
> proposals or predictions.
> • Good News: people and communities doing constructive things with real results.
> • Deep Dives: science, technology and ideas worth understanding.
> • Sports: final scores, of the playoffs, the Champions League's knockout rounds and the men's
> NCAA basketball tournament from the Sweet 16 on for everyone, and of the regular season for the
> teams you follow.
>
> What stays out: celebrities, feuds, outrage, horse-race politics, opinion pieces, rumors,
> betting and clickbait.
>
> NO SIDES
> Headlines and summaries are rewritten by AI in plain, neutral language, using only facts from
> the source, and each one is labelled "Summary by AI". NoNews describes what was decided, not
> whether it was good. AI can get facts wrong, so every story links to the original, and "Why is
> this here?" shows why it was chosen.
>
> TRUSTED SOURCES ONLY
> Stories come from a short, published list of sources: primary documents such as the Federal
> Register, court rulings and the laws legislatures pass, and a few news and science outlets.
> The About tab lists every one.
>
> NEWS THAT ENDS
> Each section ends with "You're caught up". There is no endless feed: quiet days are a
> feature. NoNews never optimizes for engagement.
>
> MADE FOR YOU, WITHOUT A BUBBLE
> • Follow topics such as health, housing, courts or the environment, and teams in the NBA,
> NFL, MLB, WNBA and Premier League for their final scores.
> • Pick your state for the laws it signs, and your city for its council's decisions, where
> NoNews covers it.
> • Prefer quick updates or long reads.
> • A few stories from outside your interests always stay near the top, so following topics
> can't narrow what you see.
>
> ALSO
> • Save stories to read later, and share them.
> • An optional daily reminder at a time you choose.
> • Published corrections, and a "Report a problem" button on every story.
>
> PRIVATE BY DESIGN
> No account, no ads, no tracking. Your interests, saved stories and settings stay on your
> phone. Nothing NoNews keeps is tied to you.

**Keywords** (App Store, 100 characters, commas without spaces; words already in the name and
subtitle are counted anyway, so they're left out):

`calm,neutral,unbiased,laws,court,rulings,good,science,sports,scores,local,digest,headlines,politics`

### Other fields

| Field | Answer |
| --- | --- |
| Category | App Store: **News** (no secondary). Google Play: **News & Magazines**. |
| Support URL (App Store, required) | `https://github.com/JustinGOrefice/NoNews/wiki`. It must name a way to reach the editor, and that page ([[Home]]) gives `editor@nonews.dev`: keep it there. |
| Marketing URL (optional) | `https://nonews.dev`, the web version of the app. |
| Contact email (Google Play, required, shown publicly) | `editor@nonews.dev` |
| Privacy policy URL | See [the section below](#privacy-policy-and-the-stores-privacy-forms). |
| Price | Free, no in-app purchases. |
| Copyright (App Store) | The year and the owner's name or "NoNews". |

### Age rating and content declarations

**Owner decisions.** These are suggestions, so check them against the current questionnaires:
both stores have changed theirs recently.

- **App Store age rating.** The app has no user-generated content that others see (a problem
  report goes only to the editor), no chat, no ads, no purchases and no gambling. But real news
  appears: wars, court rulings about crimes, public-safety decisions. The stories are text only,
  in plain language, with no images. Answer the violence and mature-theme questions for that
  ("infrequent" and "mild" is the honest level), rather than "none".
- **Unrestricted web access (App Store).** A story's link opens the source's article in
  Safari's in-app view, where the reader can browse on. The app itself opens only links to
  articles from its published sources. The suggested answer is **No**, since the app doesn't
  offer open browsing, but a reviewer may see Safari's view as web access. Answering Yes raises
  the rating.
- **Google Play content rating (IARC).** The same answers: no user interaction or sharing of
  personal data, no location sharing (the region is chosen and stays general), news content
  with mild real-world violence.
- **Google Play News apps declaration** (App content). Google asks whether the app is a news
  app. Answer **Yes**: News & Magazines apps must say who publishes them and how to reach the
  publisher, which the About tab and the contact email above do.
- **Google Play target audience:** adults (18 and over), so the Families policy doesn't apply.
  The privacy policy already says NoNews isn't directed at children ([[Privacy]]).

### Screenshots

Not made yet. They should show real stories, from the live server (started 2026-12-17):

- **App Store:** iPhone screenshots at one of the sizes App Store Connect asks for (6.9" or
  6.5"); it scales them for the other iPhones. The app is iPhone-only, so no iPad screenshots
  (see above).
- **Google Play:** at least two phone screenshots, plus a 1024 × 500 feature graphic.
- A sensible set: the Decisions feed, a story with "Why is this here?" open, "You're caught
  up" at the end of a section, the Interests screen, and the About tab's sources and
  commitment.

## Privacy policy and the stores' privacy forms

Both stores need a privacy policy URL and a privacy form before the first release
([#254](https://github.com/JustinGOrefice/NoNews/issues/254)). The policy is the [[Privacy]]
page. Its public URL, for both stores, is `https://github.com/JustinGOrefice/NoNews/wiki/Privacy`,
and the About tab links to it. That works for now: `nonews.dev` is the web version of the app and
has no privacy page of its own. The answers below come from the same facts as the policy. Fill
them in by hand in App Store Connect and the Play Console, and update them, the policy and this
section together whenever the app starts sending or keeping something new.

What decides the answers:

- **Stored on the server, with nothing tying it to a reader:** story and section feedback
  (answer, reason, the see-less interest, time), problem reports (reason, optional note, time),
  and the weekly check-in (week, yes or no). Each row is deleted after 12 months, leaving only
  weekly counts (#421). The check-in can be turned off on the About screen, and starts off for a
  reader who has picked no region, or one in the UK or the EU.
- **Sent and used, never tied to a reader:** the region in feed requests. For a region with
  local sources, the server stores that the region was asked for that day (scope and date only,
  for 30 days).
- **Kept on the device only:** interests, followed teams, saved stories, opened stories, what
  was answered, the digest time, kept feeds, and the phone's Region setting. Both stores say data
  processed only on the device isn't collected.
- **Not kept:** the client's address. The rate limits hold it (or its IPv6 /64) in memory for
  about an hour and never write it. uvicorn's access log is off, Caddy keeps none, and Caddy's
  error log drops the address, headers and region.
- **None:** accounts, advertising, analytics or crash-reporting SDKs, tracking, data sharing.
  Story links, the source list and Ko-fi open the open web at the reader's tap.

### App Store: App Privacy

Apple counts data as **collected** when it is sent off the device and kept "in a readable form
for longer than the time it takes you and/or your third-party partners to service the request"
([App privacy details](https://developer.apple.com/app-store/app-privacy-details/)). Feedback,
reports and check-ins are kept, so they are collected. None of them is optional to disclose:
that needs all four of Apple's criteria, and one is that the user's name or account name is
shown in the submission form, which NoNews has none of. Data is **not linked** to the user when
direct identifiers are stripped before collection and it is never tied back to them: no reader
ID, device ID or address is sent or kept.

- **Do you or your third-party partners collect data from this app?** Yes.
- **Is it used to track?** No, for every data type.

| Data type | Linked to the user | Used for tracking | Purposes | What it is |
| --- | --- | --- | --- | --- |
| Usage Data: **Product Interaction** | No | No | Analytics | "Useful" and "not for me" taps, section-amount answers, and the weekly check-in (from app launches) |
| User Content: **Other User Content** | No | No | App Functionality | Problem reports: the reason and the optional note |
| Location: **Coarse Location** | No | No | App Functionality | The region the reader picked, in feed requests (see below) |

Not declared: Contact Info, Identifiers, Diagnostics and the rest. The client's address is
neither kept nor used as a location, device ID or diagnostic, which is how Apple says to decide
for IP addresses. Email to the editor is sent by the reader's own mail app, not by NoNews. The
label then reads: no Data Used to Track You; **Data Not Linked to You**: Location, User Content,
Usage Data.

**Coarse Location** is the cautious answer. The region is a state, city or country the reader
chose for local news, not the device's location, and only "someone asked for it today" is kept.
It is declared because the region usually says where the reader lives: saying more than needed
costs little, while saying less risks a rejection.

**Privacy Policy URL:** the URL above. **Privacy Choices URL:** leave it empty.

### Google Play: Data safety

Google counts data as **collected** when it is sent off the device; only data processed on the
device, end-to-end encrypted, or seen while the reader browses the open web is left out.
Anonymized data is exempt from **sharing**, not from collection. **Ephemeral** processing (held
in memory only, no longer than the request needs) is still declared, but isn't shown on the
listing ([Data safety form](https://support.google.com/googleplay/android-developer/answer/10787469)).
So the stored feedback, reports and check-ins are declared as collected, and nothing as shared:
DigitalOcean and Cloudflare R2 are service providers that process data for NoNews, and the
source sites and Ko-fi are opened by the reader.

- **Does your app collect or share any of the required user data types?** Yes.
- **Is all of the user data collected by your app encrypted in transit?** Yes (HTTPS only).
- **Account creation:** the app has no accounts.
- **Do you provide a way for users to request that their data is deleted?** Yes: a problem
  report is deleted whole on request to the editor ([[Privacy]], "Your choices and your
  rights"). The rest can't be found per reader, because nothing ties it to one, and all of it is
  deleted after 12 months anyway.

| Data type | Collected | Shared | Processed ephemerally | Required or optional | Purposes |
| --- | --- | --- | --- | --- | --- |
| App activity: **App interactions** | Yes | No | No | Optional (feedback is sent only when the reader taps it, and the weekly check-in can be turned off on the About screen) | Analytics |
| App activity: **Other user-generated content** | Yes | No | No | Optional | App functionality |
| Location: **Approximate location** | Yes | No | No | Optional (only with a region set) | App functionality |

Not declared: personal info, financial info, messages, contacts, device or other IDs, and app
info and performance (crash logs, diagnostics). The rate limits' address is held in memory only
and isn't one of the form's data types. **Approximate location** is the cautious answer, as on
the App Store; "processed ephemerally" is No because the day's note is written to the database.
