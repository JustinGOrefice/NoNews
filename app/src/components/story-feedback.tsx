import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Spacing } from '@/constants/theme';
import { type Article, type StoryFeedback as Feedback, sendStoryFeedback } from '@/lib/api';
import { feedbackReady, rememberStory, useFeedback } from '@/lib/feedback';
import {
  type Interest,
  interestLabel,
  storyInterests,
  toggleLess,
  useInterests,
} from '@/lib/interests';

/** Reasons that are only counted, for the editor. */
const OTHER_REASONS = [
  ['too_minor', 'Too minor to matter'],
  ['not_interesting', 'Not interesting to me'],
] as const;

/**
 * "Was this useful?" at the end of a story. Useful taps and "not for me" reasons are counted
 * anonymously for the editor and never change the ranking. Only "see less of …" changes this
 * reader's own order, on the device, as the story's chips do.
 */
export function StoryFeedback({ article }: { article: Article }) {
  const feedback = useFeedback();
  const interests = useInterests();
  const [step, setStep] = useState<'ask' | 'why'>('ask');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lessOf, setLessOf] = useState<Interest | null>(null);
  const answer = feedback.stories[article.id]?.answer;

  if (!feedbackReady()) return null;
  if (answer) return <Thanks answer={answer} lessOf={lessOf} />;

  const send = (body: Feedback, then?: () => Promise<void>) => {
    setSending(true);
    setError(null);
    sendStoryFeedback(article.id, body)
      .then(async () => {
        await then?.();
        await rememberStory(article.id, body.kind);
      })
      .catch((e) => {
        setError(e instanceof Error ? e.message : 'Couldn’t send that.');
        setSending(false);
      });
  };

  const seeLess = (tag: Interest) => {
    setLessOf(tag);
    send({ kind: 'not_for_me', reason: 'see_less', tag }, () =>
      interests.less.includes(tag) ? Promise.resolve() : toggleLess(tag)
    );
  };

  if (step === 'ask') {
    return (
      <ThemedView type="backgroundElement" style={styles.box}>
        <ThemedText type="smallBold">Was this story useful?</ThemedText>
        <View style={styles.row}>
          <Choice
            label="This was useful"
            disabled={sending}
            onPress={() => send({ kind: 'useful' })}
          />
          <Choice label="Not for me" disabled={sending} onPress={() => setStep('why')} />
        </View>
        {error && <ThemedText type="small">{error}</ThemedText>}
      </ThemedView>
    );
  }

  return (
    <ThemedView type="backgroundElement" style={styles.box}>
      <ThemedText type="smallBold">What made it not for you?</ThemedText>
      <View style={styles.row}>
        {storyInterests(article)
          .slice(0, 3)
          .map((tag) => (
            <Choice
              key={tag}
              label={`See less of ${interestLabel(tag)}`}
              disabled={sending}
              onPress={() => seeLess(tag)}
            />
          ))}
        {OTHER_REASONS.map(([reason, label]) => (
          <Choice
            key={reason}
            label={label}
            disabled={sending}
            onPress={() => send({ kind: 'not_for_me', reason })}
          />
        ))}
      </View>
      <ThemedText type="small" themeColor="textSecondary">
        If it’s wrong or takes a side, report a problem below instead.
      </ThemedText>
      {error && <ThemedText type="small">{error}</ThemedText>}
      <Pressable
        onPress={() => setStep('ask')}
        disabled={sending}
        accessibilityRole="button"
        style={styles.cancel}>
        <ThemedText type="small" themeColor="textSecondary">
          {sending ? 'Sending…' : 'Cancel'}
        </ThemedText>
      </Pressable>
    </ThemedView>
  );
}

function Thanks({ answer, lessOf }: { answer: string; lessOf: Interest | null }) {
  let text = 'Thanks. Useful taps tell the editor what’s working. They never change what you see.';
  if (answer === 'not_for_me') {
    text = lessOf
      ? `Thanks. ${interestLabel(lessOf)} stories now come last for you. Nothing is hidden.`
      : 'Thanks. The editor reads these to tune what NoNews includes.';
  }
  return (
    <ThemedText type="small" themeColor="textSecondary">
      {text}
    </ThemedText>
  );
}

function Choice({
  label,
  onPress,
  disabled,
}: {
  label: string;
  onPress: () => void;
  disabled?: boolean;
}) {
  return (
    <Pressable onPress={onPress} disabled={disabled} accessibilityRole="button">
      <ThemedView type="background" style={[styles.chip, disabled && styles.disabled]}>
        <ThemedText type="small">{label}</ThemedText>
      </ThemedView>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  box: { borderRadius: Spacing.three, padding: Spacing.three, gap: Spacing.two },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.two },
  chip: {
    borderRadius: Spacing.three,
    paddingHorizontal: Spacing.three,
    paddingVertical: Spacing.two,
  },
  disabled: { opacity: 0.4 },
  cancel: { alignSelf: 'flex-end' },
});
