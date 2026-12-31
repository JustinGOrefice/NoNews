# App setup

Expo SDK 59 (React Native + TypeScript, Expo Router) for iOS, Android, and web, on Node.js 26
LTS. The Node version is pinned in `.nvmrc` at the repository root, and CI uses the same file.
With [nvm](https://github.com/nvm-sh/nvm), `nvm install` and then `nvm use` in the repository
pick it up.

```bash
cd app
cp .env.example .env                        # set EXPO_PUBLIC_API_URL
npm install
npm start                                   # press w for web, or scan the QR code with Expo Go
```

`npm start` (and `npm run ios`, `npm run android`, `npm run check`) first runs `npm run licences`,
which writes the licences of the installed packages for About's **Open-source licences**
([#429](https://github.com/JustinGOrefice/NoNews/issues/429)): `src/generated/licences.json`,
which the iOS and Android apps build in and show on their own screen (`src/app/licences.tsx`),
and `public/licences.txt`, which the web version serves. Neither is committed. With plain
`npx expo start` or `npx tsc`, run `npm run licences` once first, or the phone apps' bundle and
the typecheck can't find the list. EAS builds run it themselves
(`scripts/eas-build-post-install.sh`, [[Publishing]]).

Screens live in `app/src/app/` (Expo Router), and the API client is `app/src/lib/api.ts`.
See also [[Testing on a Phone]], [[Donate Button]], and [[Publishing]].
