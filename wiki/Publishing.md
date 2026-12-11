# Publishing to the App Store and Google Play

Publishing uses EAS (`npx eas-cli@latest build`), which builds in the cloud, so no Mac is needed
for the iOS build.

You'll need:

- An Apple Developer account ($99/yr).
- A Google Play developer account ($25 once).

The app's ID in both stores is `com.justingorefice.nonews`, set as `ios.bundleIdentifier` and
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

## Privacy policy and the stores' privacy forms

Both stores need a privacy policy URL and a privacy form before the first release
([#254](https://github.com/JustinGOrefice/NoNews/issues/254)). The policy is the [[Privacy]]
page. Its public URL, for both stores, is `https://github.com/JustinGOrefice/NoNews/wiki/Privacy`,
and the About tab links to it. That works for now; a page on `nonews.dev` would need a site
there first. The answers below come from the same facts as the policy. Fill them in by hand in
App Store Connect and the Play Console, and update them, the policy and this section together
whenever the app starts sending or keeping something new.

What decides the answers:

- **Stored on the server, with nothing tying it to a reader:** story and section feedback
  (answer, reason, the see-less interest, time), problem reports (reason, optional note, time),
  and the weekly check-in (week, yes or no).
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
  report's note is deleted on request to the editor ([[Privacy]], "Your choices"). The rest
  can't be found per reader, because nothing ties it to one.

| Data type | Collected | Shared | Processed ephemerally | Required or optional | Purposes |
| --- | --- | --- | --- | --- | --- |
| App activity: **App interactions** | Yes | No | No | Required (the weekly check-in can't be turned off) | Analytics |
| App activity: **Other user-generated content** | Yes | No | No | Optional | App functionality |
| Location: **Approximate location** | Yes | No | No | Optional (only with a region set) | App functionality |

Not declared: personal info, financial info, messages, contacts, device or other IDs, and app
info and performance (crash logs, diagnostics). The rate limits' address is held in memory only
and isn't one of the form's data types. **Approximate location** is the cautious answer, as on
the App Store; "processed ephemerally" is No because the day's note is written to the database.
