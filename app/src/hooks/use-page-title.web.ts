import { useFocusEffect, usePathname } from 'expo-router';
import { useCallback } from 'react';

const CHECK_EVERY_MS = 25;
/** Half a second. By then an address that still differs is one written another way ("/sports/"). */
const MAX_CHECKS = 20;

/**
 * Name the page in the browser's tab, history and bookmarks: "Sports · NoNews", or plain "NoNews"
 * without a title (#384). Tabs and the screens under a story stay mounted, so only the screen
 * being shown sets it, and sets it again when the reader comes back.
 *
 * Expo Router doesn't use a screen's `title` option here. Its `Head` component would, but it waits
 * for an animation frame, which a browser doesn't give a tab opened in the background.
 *
 * The browser writes a title on the history entry it's at, and it gets to this page's entry only
 * after this effect: a move back takes some browsers 50 ms. Set before then, the title would rename
 * the page being left, so it waits until the browser is at this page's address. It's cleared first
 * because after a move back the document can have the right title already while the tab shows the
 * other page's: only a change makes the browser look again.
 */
export function usePageTitle(title?: string): void {
  const path = usePathname();
  useFocusEffect(
    useCallback(() => {
      let timer: ReturnType<typeof setTimeout>;
      const name = (checks: number) => {
        if (window.location.pathname !== path && checks < MAX_CHECKS) {
          timer = setTimeout(name, CHECK_EVERY_MS, checks + 1);
          return;
        }
        document.title = '';
        document.title = title ? `${title} · NoNews` : 'NoNews';
      };
      timer = setTimeout(name, 0, 0);
      return () => clearTimeout(timer);
    }, [path, title])
  );
}
