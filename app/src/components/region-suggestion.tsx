import { Pressable, StyleSheet, View } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { Spacing } from '@/constants/theme';
import { deviceCountry } from '@/lib/device-region';
import { interestsReady, placeName } from '@/lib/interests';

const DEVICE = process.env.EXPO_OS === 'web' ? 'browser' : 'phone';

/**
 * "Your phone’s region is the United Kingdom. Use it": offered while the reader has no region,
 * when the phone's Region setting names a country NoNews covers (#218). Only a tap sets it. On
 * the web it comes from the browser's language, so it says "browser".
 * Until the stored interests are read, `region` is null for every reader, so it waits (#139):
 * a tap then would replace a region the reader already picked.
 */
export function RegionSuggestion({
  region,
  onUse,
}: {
  region: string | null;
  onUse: (code: string) => void;
}) {
  const code = interestsReady() && region === null ? deviceCountry() : null;
  if (!code) return null;
  return (
    <View style={styles.row}>
      <ThemedText type="small">
        Your {DEVICE}’s region is {placeName(code)}.
      </ThemedText>
      <Pressable
        onPress={() => onUse(code)}
        accessibilityRole="button"
        accessibilityLabel={`Use ${placeName(code)} as your region`}>
        <ThemedText type="linkPrimary">Use it</ThemedText>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    columnGap: Spacing.two,
  },
});
