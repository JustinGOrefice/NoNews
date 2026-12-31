# Third-party notices

The NoNews app is licensed under the GNU Affero General Public License, version 3 only
(AGPL-3.0-only): see the repository's root `LICENSE`. This file keeps the notices of code from
elsewhere that is kept in the app's own files. The packages the app installs from npm, with
their licences, are listed by `scripts/write-licences.js` when the app is built: the web
version serves the list at `/licences.txt`, and the iOS and Android apps show it on their
Open-source licences screen (#429).

## Expo's app template

The app was started from the template that `npx create-expo-app` writes (commit ff1e26a). These
files came from it and are still here, most of them changed since:

- `src/app/_layout.tsx`
- `src/components/external-link.tsx`, `src/components/themed-text.tsx`,
  `src/components/themed-view.tsx`
- `src/constants/theme.ts`, `src/global.css`
- `src/hooks/use-color-scheme.ts`, `src/hooks/use-theme.ts`
- `app.json`, `tsconfig.json`, `.gitignore`, `.vscode/extensions.json`, `.vscode/settings.json`,
  `.claude/settings.json`
- the first part of `AGENTS.md`, up to "Packages nothing imports"

The template's licence:

```
The MIT License (MIT)

Copyright (c) 2015-present 650 Industries, Inc. (aka Expo)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
