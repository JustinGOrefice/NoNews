import { useFocusEffect } from 'expo-router';
import { useCallback } from 'react';

/**
 * Name the page in the browser's tab, history and bookmarks: "Sports · NoNews", or plain "NoNews"
 * without a title (#384). Tabs and the screens under a story stay mounted, so only the screen
 * being shown sets it, and sets it again when the reader comes back.
 *
 * Expo Router doesn't use a screen's `title` option here. Its `Head` component would, but it waits
 * for an animation frame, which a browser doesn't give a tab opened in the background.
 *
 * The browser writes a title on the history entry it's at, and the router moves there only after
 * this effect. So the title waits for a timer, and is set again after `popstate`, when a move back
 * has landed. Set at once, it would rename the page being left. It's cleared first because after a
 * move back the document can have the right title already while the tab shows the other page's: only
 * a change makes the browser look again.
 */
export function usePageTitle(title?: string): void {
  useFocusEffect(
    useCallback(() => {
      let timer: ReturnType<typeof setTimeout>;
      const name = () => {
        clearTimeout(timer);
        timer = setTimeout(() => {
          document.title = '';
          document.title = title ? `${title} · NoNews` : 'NoNews';
        }, 0);
      };
      name();
      window.addEventListener('popstate', name);
      return () => {
        clearTimeout(timer);
        window.removeEventListener('popstate', name);
      };
    }, [title])
  );
}
