import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Spacing } from '@/constants/theme';
import { setCheckins, useCheckins } from '@/lib/checkin';

/**
 * The weekly check-in's switch on the About screen (#421). Until the reader chooses, it is off
 * in the UK and the EU and with no region picked (#493), and on elsewhere.
 */
export function CheckinSettings() {
  const { on, chosen, hasRegion } = useCheckins();
  const [error, setError] = useState(false);

  const choose = (next: boolean) => {
    setError(false);
    setCheckins(next).catch(() => setError(true));
  };

  return (
    <ThemedView type="backgroundElement" style={styles.box}>
      <ThemedText type="smallBold">Weekly check-in</ThemedText>
      <ThemedText type="small">
        {on
          ? 'On. Once a week the app sends only whether it was also opened the week before, so NoNews can count returning readers. Nothing about you is sent.'
          : 'Off. The app sends no check-in. Turn it on to help NoNews count returning readers: once a week it would send only whether the app was also opened the week before.'}
      </ThemedText>
      {!chosen && !on && (
        <ThemedText type="small" themeColor="textSecondary">
          {hasRegion
            ? 'It starts off for readers in the UK and the EU.'
            : 'It stays off until you pick a region. It then turns on, unless the region is in the UK or the EU.'}
        </ThemedText>
      )}
      <View
        style={styles.choices}
        accessibilityRole="radiogroup"
        accessibilityLabel="Weekly check-in">
        <Chip label="On" selected={on} onPress={() => choose(true)} />
        <Chip label="Off" selected={!on} onPress={() => choose(false)} />
      </View>
      {error && (
        <ThemedText type="small" themeColor="textSecondary">
          Couldn’t change the check-in. Please try again.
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
  choices: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.two },
  chip: {
    borderRadius: Spacing.three,
    paddingHorizontal: Spacing.two,
    paddingVertical: Spacing.one,
  },
});
