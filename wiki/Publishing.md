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
