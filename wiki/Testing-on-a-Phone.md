# Testing on a phone

Install **Expo Go** from the App Store or Play Store. The phone must reach both the Expo dev
server and the backend:

- Start the API with `uv run nonews serve --host 0.0.0.0`. By default it only accepts
  connections from this computer.
- Set `EXPO_PUBLIC_API_URL` to your computer's LAN IP (e.g. `http://192.168.1.20:8000`). To use
  the live server's stories instead, without running the API, set it to `https://api.nonews.dev`.
  As in a preview build, your taps then count as a reader's in the live server's metrics, and a
  reported problem goes to the editor. Restart Expo after changing `.env`.
- WSL2 hides its ports from your network by default. Either enable mirrored networking
  (add `networkingMode=mirrored` under `[wsl2]` in `%UserProfile%\.wslconfig`, then run
  `wsl --shutdown`), or start Expo with `npx expo start --tunnel`. The tunnel only covers the
  Expo dev server, so the backend still needs to be reachable.
- With mirrored networking, Windows' firewall for WSL still blocks incoming connections. Allow
  Expo's port (8081) and the API's (8000) in PowerShell, as administrator:

  ```powershell
  New-NetFirewallHyperVRule -Name ExpoMetro -DisplayName "Expo Metro" -Direction Inbound -VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -Protocol TCP -LocalPorts 8081
  New-NetFirewallHyperVRule -Name NoNewsAPI -DisplayName "NoNews API" -Direction Inbound -VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -Protocol TCP -LocalPorts 8000
  ```

  Without the first, Expo Go can't reach the project. `Get-NetFirewallHyperVRule -Name
  ExpoMetro,NoNewsAPI` shows whether they're there.
- If the app opens but says "Couldn't reach the NoNews server", open
  `http://<your IP>:8000/v1/sources` in the phone's browser. If that doesn't load either, the
  API isn't reachable: check it was started with `--host 0.0.0.0` and the firewall rule above.
- "Project is incompatible with this version of Expo Go" means the phone's Expo Go is for an
  older Expo SDK than the app's (`expo` in `app/package.json`). Update Expo Go. Its store
  version only runs the latest SDK, so if the store hasn't caught up yet, use a preview build
  (below).

Expo Go only includes its bundled native modules. After adding a library with native code, you
need a development build: `npx expo run:ios|android` locally, or `eas build --profile development`.

## Stories to test with

The feed shows the last three days (Good News, the last 14). If your database has nothing that recent, fill a separate
one with the end-to-end tests' stories instead of running `ingest`, which calls Claude. From
`backend/`:

```bash
uv run python -m tests.e2e.seed /tmp/nonews-phone.db
uv run nonews --db /tmp/nonews-phone.db serve --host 0.0.0.0
```

The script replaces any database at that path, so keep it away from your real one. Its stories
are placeholders: their summaries and "Why it matters" are written for the tests.

## Testing the daily digest

The daily digest (About tab) is a local notification. On an iPhone, Expo Go should be enough.
On Android it isn't: Expo Go leaves out a module that notification channels need, so picking a
time shows "Couldn't change the reminder" ([#138](https://github.com/JustinGOrefice/NoNews/issues/138)).
The real app works, so test it there with a preview build (below). The new icon, splash screen
and status-bar icon also appear only in a real build.
To check the reminder without waiting for a full day, temporarily add a time a minute or two ahead to
`DIGEST_TIMES` in `app/src/lib/digest.ts`, pick it, and leave the app (in a preview build, that
means building again). On Android the time is approximate and can be a few minutes late. There's
no digest on web.

## Testing a real build

A preview build is the real Android app, built in Expo's cloud with EAS and installed straight
from a link. Use it for what Expo Go can't run, like the digest on Android. It needs a free Expo
account; `app/eas.json` defines the `preview` profile. From `app/`:

```bash
npx eas-cli@latest login
npx eas-cli@latest build -p android --profile preview
```

The build carries on in the cloud if you close the terminal. When it's done, open its link on
the phone and install the APK; Android asks you to allow installs from the browser.

A preview build asks the live server, `https://api.nonews.dev`, not your computer:
`EXPO_PUBLIC_API_URL` comes from `app/eas.json`, and your `.env` isn't uploaded
([#154](https://github.com/JustinGOrefice/NoNews/pull/154)). It shows the live server's
stories. To test against the backend on your computer, use Expo Go (above).
Your taps in a preview build count as a reader's in the live server's metrics.

### An iPhone build without a Mac

Apple's iOS Simulator runs only on macOS, but EAS can build the app for it without a Mac or an
Apple Developer account, and [Appetize](https://appetize.io) runs it in your browser. From `app/`:

```bash
npx eas-cli@latest build -p ios --profile simulator
```

When it's done, download the build from its page (a `.tar.gz` holding the `.app`) and upload it
to Appetize. Its free plan is small, a limited number of minutes a month in short sessions, so
decide what to check before you start. As with the Android build, the feed comes from the live
server, not your computer. With a real iPhone, Expo Go is simpler and can reach the backend on
your computer (above).
