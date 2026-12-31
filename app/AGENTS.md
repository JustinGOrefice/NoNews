This is an Expo/React Native mobile application. Prioritize mobile-first patterns, performance, and cross-platform compatibility.

## Expo has changed — do not trust your training data

Expo ships breaking changes every SDK release. APIs you remember are likely renamed, moved, or removed. Before writing any code that touches an Expo, EAS, or React Native API:

1. Read the major version of the `expo` package in `package.json`.
2. Fetch the matching versioned docs: `https://docs.expo.dev/versions/v<major>.0.0/`
3. For anything else, fetch https://docs.expo.dev/llms.txt — an index of all Expo docs with corrections to common LLM misconceptions. Follow its links to the specific page you need; never answer from memory.

## Commands

Use `bunx` instead of `npx` if the project uses bun (`bun.lock` present).

```bash
npx expo install <package>  # ALWAYS use instead of npm/yarn/pnpm/bun add — resolves SDK-compatible versions
npx expo start              # start the dev server
npx expo lint               # lint
npx tsc --noEmit            # typecheck
npx expo-doctor             # diagnose dependency and config issues
npx expo install --fix      # fix incompatible package versions
```

Run lint and typecheck before declaring any task done.

## Navigation & Routing

- Use **Expo Router** for all navigation. Routes live in `src/app/` — every file there is a screen, `_layout.tsx` files define navigators. Keep non-route code (components, hooks, utils) outside `src/app/`.
- Import `Link`, `router`, and `useLocalSearchParams` from `expo-router`.
- Every screen calls `usePageTitle` (`src/hooks/use-page-title.web.ts`), which names it in the browser. Without it, the browser keeps the title of the screen before.
- Docs: https://docs.expo.dev/router/introduction.md

## Building with EAS

Use EAS to build, sign, and submit the app in the cloud (`eas build`, `eas submit`) and to ship over-the-air updates (`eas update`) — no local Xcode or Android Studio required. Run EAS CLI as `bunx eas-cli <command>` in Bun projects, or `npx eas-cli@latest <command>` otherwise; substitute that for bare `eas` in docs examples.
Docs: https://docs.expo.dev/eas/index.md

## Rules

- If `ios/` and `android/` directories do not exist, they are generated (Continuous Native Generation). Never create or edit them by hand — configure native behavior in `app.json` and config plugins.
- Expo Go only includes its bundled native modules. After adding a library with native code, the app needs a development build: `npx expo run:ios|android` locally, or `eas build --profile development`.
- Prefer recommended Expo modules over third-party libraries, and check your available skills before adding dependencies. Docs: https://docs.expo.dev/versions/latest/index.md

## Packages nothing imports

These are in `package.json` though no file in `src/` imports them. They are not unused:

- `expo-symbols`: draws the native tabs' `md` icons on Android (`src/app/(tabs)/_layout.tsx`). Expo Router loads it if it's installed, and the tabs throw without it. `expo-font` is its required peer. Docs: https://docs.expo.dev/router/installation.md
- `expo-system-ui`: applies `userInterfaceStyle` from `app.json` on Android. Without it, `npx expo prebuild` warns "Install expo-system-ui in your project to enable this feature." Docs: https://docs.expo.dev/develop/user-interface/color-themes.md
- `expo-constants`, `expo-linking`, `react-native-screens`: required peers of `expo-router`.
- `react-native-gesture-handler`, `react-native-reanimated`, `react-native-worklets`: `expo-router` depends on `react-native-drawer-layout`, which requires the first two, and `react-native-reanimated` requires the third. npm installs them whether or not they are listed, and the native builds link them either way. Listing them keeps them on the versions the Expo SDK expects.

`@expo/ui` is not installed. Expo Router needs it for `Stack.Toolbar` on Android: install it before using one.

Without network access, `npx expo-doctor` passes its check for required peer dependencies without looking. Trust that check only when it could reach Expo's API.
