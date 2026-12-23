import { useEffect, useState } from 'react';
import { AppState, Linking, Pressable, StyleSheet, View } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Spacing } from '@/constants/theme';
import {
  checkDigest,
  DIGEST_TIMES,
  type DigestTime,
  formatTime,
  sameTime,
  setDigest,
  turnOffDigest,
  useDigestTime,
} from '@/lib/digest';

/** The daily digest setting on the About screen. Off unless the reader picks a time. */
export function DigestSettings() {
  const time = useDigestTime();
  const [denied, setDenied] = useState(false);
  const [error, setError] = useState(false);
  /** A time is set, but notifications are off for NoNews: it won't arrive. */
  const [blocked, setBlocked] = useState(false);

  // Show what's really scheduled: now, and on coming back to the app (from Settings, say).
  useEffect(() => {
    const check = () =>
      checkDigest()
        .then((status) => setBlocked(status === 'blocked'))
        .catch(() => {});
    void check();
    const sub = AppState.addEventListener('change', (state) => {
      if (state === 'active') void check();
    });
    return () => sub.remove();
  }, []);

  const choose = (next: DigestTime | null) => {
    setDenied(false);
    setError(false);
    setBlocked(false);
    const done = next ? setDigest(next).then((ok) => setDenied(!ok)) : turnOffDigest();
    done.catch((e: unknown) => {
      // The message says only that it failed: while developing, show why in the Expo terminal.
      // Expo Go on Android fails here for a reason of its own (#138).
      if (__DEV__) console.warn('Daily digest:', e);
      setError(true);
    });
  };

  return (
    <ThemedView type="backgroundElement" style={styles.box}>
      <ThemedText type="smallBold">Daily digest</ThemedText>
      <ThemedText type="small">
        {time
          ? `One reminder a day at about ${formatTime(time)}. No badges, no counts, nothing else.`
          : 'Off. Pick a time for one reminder a day to read NoNews. No badges, no counts, nothing else.'}
      </ThemedText>
      <View style={styles.times} accessibilityRole="radiogroup" accessibilityLabel="Daily digest">
        {DIGEST_TIMES.map((t) => (
          <Chip
            key={formatTime(t)}
            label={formatTime(t)}
            selected={sameTime(time, t)}
            onPress={() => choose(t)}
          />
        ))}
        <Chip label="Off" selected={time === null} onPress={() => choose(null)} />
      </View>
      {time && blocked && !denied && (
        <Pressable onPress={() => void Linking.openSettings()} accessibilityRole="link">
          <ThemedText type="small" themeColor="textSecondary">
            Notifications are turned off for NoNews, so this reminder won’t arrive.{' '}
            <ThemedText type="linkPrimary">Open settings</ThemedText>
          </ThemedText>
        </Pressable>
      )}
      {denied && (
        <Pressable onPress={() => void Linking.openSettings()} accessibilityRole="link">
          <ThemedText type="small" themeColor="textSecondary">
            Notifications are turned off for NoNews.{' '}
            <ThemedText type="linkPrimary">Open settings</ThemedText>
          </ThemedText>
        </Pressable>
      )}
      {error && (
        <ThemedText type="small" themeColor="textSecondary">
          Couldn’t change the reminder. Please try again.
        </ThemedText>
      )}
    </ThemedView>
  );
}

function Chip({
  label,
  selected,
  onPress,
}: {
  label: string;
  selected: boolean;
  onPress: () => void;
}) {
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="radio"
      accessibilityState={{ checked: selected }}>
      <ThemedView type={selected ? 'backgroundSelected' : 'background'} style={styles.chip}>
        <ThemedText type={selected ? 'smallBold' : 'small'}>{label}</ThemedText>
      </ThemedView>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  box: { borderRadius: Spacing.three, padding: Spacing.three, gap: Spacing.two },
  times: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.two },
  chip: {
    borderRadius: Spacing.three,
    paddingHorizontal: Spacing.two,
    paddingVertical: Spacing.one,
  },
});
