# Donate button

The About tab shows a "Support NoNews" card that links to the
[NoNews Ko-fi page](https://ko-fi.com/justino93266).

- `EXPO_PUBLIC_DONATE_URL`: use a different page, or set it to an empty string to hide the card.
- On **web** the card always appears.
- On **iOS and Android** it appears only if you also set `EXPO_PUBLIC_DONATE_ON_NATIVE=true`.

App Store and Google Play rules on donation links to individuals vary by country and are
enforced unevenly, so check both before turning it on for a store build.
