/**
 * Sharing a story (#255): its neutral headline, a line saying AI wrote it, and the source's link,
 * through the system share sheet. Nothing about a share is counted or sent anywhere (Philosophy
 * 2.4): the text goes only to the app or person the reader picks.
 */
import { Share } from 'react-native';

import { type Article, isResult } from '@/lib/api';

type Shareable = Pick<Article, 'headline' | 'url' | 'source'>;

/** What became of a share: the reader may close the sheet, and the web build may only copy. */
export type ShareOutcome = 'shared' | 'dismissed' | 'copied' | 'failed';

/** Whether a story can be shared: a published one with a source page. Not one being rewritten,
 * retracted or gone from NoNews, and not a final score, which has no page to link to. */
export function canShare(article: Pick<Article, 'source' | 'url' | 'state'>): boolean {
  return (
    (article.state ?? 'published') === 'published' &&
    !isResult(article) &&
    /^https?:\/\//i.test(article.url)
  );
}

/** The headline is NoNews's own, so whoever gets it is told so, as the story page tells readers. */
const AI_SHARE_LINE = 'Headline written by AI.';

/** The text without the link: "<headline> (via NoNews)", then the AI line. */
function shareText(article: Shareable): string {
  return `${article.headline} (via NoNews)\n${AI_SHARE_LINE}`;
}

/** "<headline> (via NoNews)", then "Headline written by AI. Read the original: <source link>". */
export function shareMessage(article: Shareable): string {
  return `${shareText(article)} Read the original: ${article.url}`;
}

/** iOS and Android: the system share sheet. The link goes in the message, which Android and
 * iOS both share; a separate `url` would put it in twice on iOS. */
export async function shareOnPhone(article: Shareable): Promise<ShareOutcome> {
  try {
    const { action } = await Share.share(
      { message: shareMessage(article), title: article.headline },
      { dialogTitle: 'Share this story', subject: article.headline }
    );
    return action === Share.dismissedAction ? 'dismissed' : 'shared';
  } catch {
    return 'failed';
  }
}

/** The web build: the Web Share API where the browser has it, or else the clipboard. */
export async function shareOnWeb(
  article: Shareable,
  nav: Navigator | undefined = globalThis.navigator
): Promise<ShareOutcome> {
  if (typeof nav?.share === 'function') {
    try {
      await nav.share({
        title: article.headline,
        text: shareText(article),
        url: article.url,
      });
      return 'shared';
    } catch (e) {
      // The reader closed the sheet. Any other refusal falls back to copying.
      if ((e as { name?: unknown } | null)?.name === 'AbortError') return 'dismissed';
    }
  }
  if (typeof nav?.clipboard?.writeText === 'function') {
    try {
      await nav.clipboard.writeText(shareMessage(article));
      return 'copied';
    } catch {
      return 'failed';
    }
  }
  return 'failed';
}

export function shareStory(article: Shareable): Promise<ShareOutcome> {
  return process.env.EXPO_OS === 'web' ? shareOnWeb(article) : shareOnPhone(article);
}
