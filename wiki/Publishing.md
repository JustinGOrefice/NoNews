# Publishing to the App Store and Google Play

Publishing uses EAS (`npx eas-cli@latest build`), which builds in the cloud, so no Mac is needed
for the iOS build.

You'll need:

- An Apple Developer account ($99/yr).
- A Google Play developer account ($25 once).

The app's ID in both stores is `com.justingorefice.nonews`, set as `ios.bundleIdentifier` and
`android.package` in `app/app.json`. It can't change once the app is published.
Check the [[Donate Button]] rules before enabling donations in a store build.
