import { useEffect, useRef, useState } from 'react';
import { Pressable } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { type Article } from '@/lib/api';
import { canShare, shareStory } from '@/lib/share';

const NOTE = { copied: 'Link copied', failed: 'Couldn’t share this story' } as const;

/** "Share": the story's headline, a line saying AI wrote it, and the source's link, through the
 * system share sheet (#255). Shares aren't counted (Philosophy 2.4). */
export function ShareButton({ article }: { article: Article }) {
  const [note, setNote] = useState<keyof typeof NOTE | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => () => clearTimeout(timer.current), []);

  if (!canShare(article)) return null;

  const share = async () => {
    const outcome = await shareStory(article);
    clearTimeout(timer.current);
    if (outcome === 'copied' || outcome === 'failed') {
      setNote(outcome);
      timer.current = setTimeout(() => setNote(null), 3000);
    } else {
      setNote(null);
    }
  };

  return (
    <>
      <Pressable onPress={share} accessibilityRole="button" accessibilityLabel="Share this story">
        <ThemedText type="smallBold">Share</ThemedText>
      </Pressable>
      {note && (
        <ThemedText type="small" themeColor="textSecondary" accessibilityLiveRegion="polite">
          {NOTE[note]}
        </ThemedText>
      )}
    </>
  );
}
