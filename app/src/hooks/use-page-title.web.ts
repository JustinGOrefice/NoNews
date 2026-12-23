import { useFocusEffect } from 'expo-router';
import { useCallback } from 'react';

/**
 * Name the page in the browser's tab, history and bookmarks: "Sports · NoNews", or plain "NoNews"
 * without a title (#384). Tabs and the screens under a story stay mounted, so only the screen
 * being shown sets it, and sets it again when the reader comes back.
 *
 * Expo Router doesn't use a screen's `title` option here. Its `Head` component would, but it waits
 * for an animation frame, which a browser doesn't give a tab opened in the background.
 */
export function usePageTitle(title?: string): void {
  useFocusEffect(
    useCallback(() => {
      document.title = title ? `${title} · NoNews` : 'NoNews';
    }, [title])
  );
}
