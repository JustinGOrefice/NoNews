import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { MaxContentWidth, Spacing } from '@/constants/theme';
import {
  citiesIn,
  COUNTRIES,
  FORMAT_LABELS,
  type Interest,
  interestLabel,
  LEAGUE_LABELS,
  setPrefer,
  setRegion,
  stateOf,
  toggleFollow,
  toggleLess,
  TOPIC_LABELS,
  US_STATES,
  useInterests,
} from '@/lib/interests';

export default function InterestsScreen() {
  const interests = useInterests();
  const follows = (x: Interest) => interests.follow.includes(x);
  const teams = interests.follow.filter((x) => x.startsWith('team:'));
  const country = interests.region?.split('-')[0] ?? null;
  const state = stateOf(interests.region);
  const cities = state ? citiesIn(state) : [];

  return (
    <ThemedView style={styles.flex}>
      <ScrollView contentContainerStyle={styles.content}>
        <ThemedText type="small" themeColor="textSecondary">
          Stories you follow come first in each section, with one from outside your interests every
          few stories. Nothing is hidden, and the biggest decisions always stay at the top. Your
          choices stay on this device.
        </ThemedText>

        <Section title="Topics">
          {Object.entries(TOPIC_LABELS).map(([slug, label]) => (
            <Chip
              key={slug}
              label={label}
              selected={follows(`topic:${slug}`)}
              onPress={() => void toggleFollow(`topic:${slug}`)}
            />
          ))}
        </Section>

        <Section title="Sports">
          {Object.entries(LEAGUE_LABELS).map(([slug, label]) => (
            <Chip
              key={slug}
              label={label}
              selected={follows(`league:${slug}`)}
              onPress={() => void toggleFollow(`league:${slug}`)}
            />
          ))}
        </Section>

        <Section
          title="Teams"
          note={
            (teams.length === 0
              ? 'Follow a team from any sports story.'
              : 'Tap a team to stop following it.') +
            ' Following an NBA, NFL, MLB or WNBA team also adds its regular-season final scores to Sports. The app downloads every game and keeps only your teams’ games, so NoNews never learns which teams you follow.'
          }>
          {teams.map((x) => (
            <Chip
              key={x}
              label={`${interestLabel(x)} ×`}
              selected
              onPress={() => void toggleFollow(x)}
            />
          ))}
        </Section>

        <Section
          title="Format"
          note="Your preferred kind of story comes first within each part of a section. An AI model judges each story’s format from its headline and summary.">
          <Chip
            label="No preference"
            selected={interests.prefer === null}
            onPress={() => void setPrefer(null)}
          />
          {(Object.keys(FORMAT_LABELS) as (keyof typeof FORMAT_LABELS)[]).map((f) => (
            <Chip
              key={f}
              label={FORMAT_LABELS[f]}
              selected={interests.prefer === f}
              onPress={() => void setPrefer(f)}
            />
          ))}
        </Section>

        <Section title="Your region" note="Decisions for where you live come first.">
          <Chip label="None" selected={country === null} onPress={() => void setRegion(null)} />
          {Object.entries(COUNTRIES).map(([code, name]) => (
            <Chip
              key={code}
              label={name}
              selected={country === code}
              onPress={() => void setRegion(code)}
            />
          ))}
        </Section>

        {country === 'us' && (
          <Section
            title="Your state"
            note="Adds laws your state enacts to Decisions. National decisions still count.">
            <Chip
              label="Any state"
              selected={interests.region === 'us'}
              onPress={() => void setRegion('us')}
            />
            {Object.entries(US_STATES).map(([code, name]) => (
              <Chip
                key={code}
                label={name}
                selected={state === `us-${code}`}
                onPress={() => void setRegion(`us-${code}`)}
              />
            ))}
          </Section>
        )}

        {state && cities.length > 0 && (
          <Section
            title="Your city"
            note="Adds what your city council passes to Decisions. State and national decisions still count.">
            <Chip
              label="None"
              selected={interests.region === state}
              onPress={() => void setRegion(state)}
            />
            {cities.map(([code, name]) => (
              <Chip
                key={code}
                label={name}
                selected={interests.region === code}
                onPress={() => void setRegion(code)}
              />
            ))}
          </Section>
        )}

        {interests.less.length > 0 && (
          <Section title="Seeing less of" note="These come last. Tap one to undo.">
            {interests.less.map((x) => (
              <Chip
                key={x}
                label={`${interestLabel(x)} ×`}
                selected
                onPress={() => void toggleLess(x)}
              />
            ))}
          </Section>
        )}
      </ScrollView>
    </ThemedView>
  );
}

function Section({
  title,
  note,
  children,
}: {
  title: string;
  note?: string;
  children: React.ReactNode;
}) {
  return (
    <View style={styles.section}>
      <ThemedText type="smallBold">{title}</ThemedText>
      {note && (
        <ThemedText type="small" themeColor="textSecondary">
          {note}
        </ThemedText>
      )}
      <View style={styles.chips}>{children}</View>
    </View>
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
      accessibilityRole="checkbox"
      accessibilityState={{ checked: selected }}>
      <ThemedView type={selected ? 'backgroundSelected' : 'backgroundElement'} style={styles.chip}>
        <ThemedText type={selected ? 'smallBold' : 'small'}>{label}</ThemedText>
      </ThemedView>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  content: {
    padding: Spacing.three,
    paddingBottom: Spacing.six,
    gap: Spacing.four,
    width: '100%',
    maxWidth: MaxContentWidth,
    alignSelf: 'center',
  },
  section: { gap: Spacing.two },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.two },
  chip: {
    borderRadius: Spacing.three,
    paddingHorizontal: Spacing.two,
    paddingVertical: Spacing.one,
  },
});
