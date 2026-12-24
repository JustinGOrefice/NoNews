import { useEffect, useRef, useState } from 'react';
import { AccessibilityInfo, Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { router } from 'expo-router';

import { RegionSuggestion } from '@/components/region-suggestion';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { MaxContentWidth, Spacing } from '@/constants/theme';
import { usePageTitle } from '@/hooks/use-page-title';
import { useTheme } from '@/hooks/use-theme';
import { fetchSources } from '@/lib/api';
import {
  cityChoices,
  cityOnHoldNote,
  COUNTRIES,
  FORMAT_LABELS,
  type Interest,
  interestLabel,
  interestsSummary,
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
import { offeredCities } from '@/lib/sources';

/**
 * Every tap saves at once. The bar at the bottom says so, and lists what is picked, so each tap
 * shows what it changed (#137).
 */
type SaveStatus = 'idle' | 'saved' | 'failed';

const STATUS_TEXT: Record<SaveStatus, string> = {
  idle: 'Changes save as you tap.',
  saved: '✓ Saved on this device',
  failed: 'Couldn’t save your last change. Please try again.',
};

const CITY_NOTE =
  'Adds what your city council passes to Decisions. State and national decisions still count.';
/** True of the cities offered. A reader whose city isn't offered any more is told why instead. */
const CITY_FIRST_STORIES =
  'If no one has picked your city lately, its decisions can take a few hours to appear.';

/**
 * The cities NoNews offers now, from the server's list of sources: null until it's in, or if it
 * can't be had. A city that gets no decisions for now isn't on it (#283, #81).
 */
function useOfferedCities(): Set<string> | null {
  const [offered, setOffered] = useState<Set<string> | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    fetchSources(controller.signal)
      .then((list) => setOffered(offeredCities(list)))
      .catch(() => {}); // unknown: only the reader's own city shows, and it's asked again next time
    return () => controller.abort();
  }, []);
  return offered;
}

export default function InterestsScreen() {
  usePageTitle('Your interests');
  const interests = useInterests();
  const offered = useOfferedCities();
  const [status, setStatus] = useState<SaveStatus>('idle');
  // Only the latest tap sets the status: it saves everything, earlier taps included, so an
  // earlier write that settles later says nothing about what is stored now.
  const latest = useRef(0);
  const settle = (tap: number, next: SaveStatus) => {
    if (tap !== latest.current) return;
    setStatus(next);
    // Spoken after every tap, on iOS too: a live region is Android-only and speaks only when
    // its text changes, so a second "Saved" would say nothing.
    AccessibilityInfo.announceForAccessibility(STATUS_TEXT[next]);
  };
  const save = (change: Promise<void>) => {
    const tap = ++latest.current;
    change.then(
      () => settle(tap, 'saved'),
      (e: unknown) => {
        if (__DEV__) console.warn('Interests:', e);
        settle(tap, 'failed');
      }
    );
  };
  const follows = (x: Interest) => interests.follow.includes(x);
  const teams = interests.follow.filter((x) => x.startsWith('team:'));
  const country = interests.region?.split('-')[0] ?? null;
  const state = stateOf(interests.region);
  const cities = state ? cityChoices(state, offered, interests.region) : [];
  const onHold = cityOnHoldNote(interests.region, offered);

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
              onPress={() => save(toggleFollow(`topic:${slug}`))}
            />
          ))}
        </Section>

        <Section title="Sports">
          {Object.entries(LEAGUE_LABELS).map(([slug, label]) => (
            <Chip
              key={slug}
              label={label}
              selected={follows(`league:${slug}`)}
              onPress={() => save(toggleFollow(`league:${slug}`))}
            />
          ))}
        </Section>

        <Section
          title="Teams"
          note={
            (teams.length === 0
              ? 'Follow a team from any sports story.'
              : 'Tap a team to stop following it.') +
            ' Following an NBA, NFL, MLB or WNBA team also adds its regular-season final scores to Sports, and following a Premier League club adds its league results. The app downloads every game and keeps only your teams’ games, so NoNews never learns which teams you follow.'
          }>
          {teams.map((x) => (
            <Chip
              key={x}
              label={interestLabel(x)}
              selected
              kind="remove"
              accessibilityLabel={`Stop following ${interestLabel(x)}`}
              onPress={() => save(toggleFollow(x))}
            />
          ))}
        </Section>

        <Section
          title="Format"
          note="Your preferred kind of story comes first within each part of a section. An AI model judges each story’s format from its headline and summary.">
          <Chip
            label="No preference"
            selected={interests.prefer === null}
            kind="radio"
            onPress={() => save(setPrefer(null))}
          />
          {(Object.keys(FORMAT_LABELS) as (keyof typeof FORMAT_LABELS)[]).map((f) => (
            <Chip
              key={f}
              label={FORMAT_LABELS[f]}
              selected={interests.prefer === f}
              kind="radio"
              onPress={() => save(setPrefer(f))}
            />
          ))}
        </Section>

        <Section
          title="Your region"
          note="Decisions for where you live come first."
          above={
            <RegionSuggestion region={interests.region} onUse={(code) => save(setRegion(code))} />
          }>
          <Chip
            label="None"
            selected={country === null}
            kind="radio"
            onPress={() => save(setRegion(null))}
          />
          {Object.entries(COUNTRIES).map(([code, name]) => (
            <Chip
              key={code}
              label={name}
              selected={country === code}
              kind="radio"
              onPress={() => save(setRegion(code))}
            />
          ))}
        </Section>

        {country === 'us' && (
          <Section
            title="Your state"
            note="Adds laws your state enacts to Decisions. National decisions still count. If no one has picked your state lately, its laws can take a few hours to appear.">
            <Chip
              label="Any state"
              selected={interests.region === 'us'}
              kind="radio"
              onPress={() => save(setRegion('us'))}
            />
            {Object.entries(US_STATES).map(([code, name]) => (
              <Chip
                key={code}
                label={name}
                selected={state === `us-${code}`}
                kind="radio"
                onPress={() => save(setRegion(`us-${code}`))}
              />
            ))}
          </Section>
        )}

        {state && cities.length > 0 && (
          <Section
            title="Your city"
            note={`${CITY_NOTE} ${onHold ?? CITY_FIRST_STORIES}`}>
            <Chip
              label="None"
              selected={interests.region === state}
              kind="radio"
              onPress={() => save(setRegion(state))}
            />
            {cities.map(([code, name]) => (
              <Chip
                key={code}
                label={name}
                selected={interests.region === code}
                kind="radio"
                onPress={() => save(setRegion(code))}
              />
            ))}
          </Section>
        )}

        {interests.less.length > 0 && (
          <Section title="Seeing less of" note="These come last. Tap one to undo.">
            {interests.less.map((x) => (
              <Chip
                key={x}
                label={interestLabel(x)}
                selected
                kind="remove"
                accessibilityLabel={`Stop seeing less of ${interestLabel(x)}`}
                onPress={() => save(toggleLess(x))}
              />
            ))}
          </Section>
        )}
      </ScrollView>
      <SaveBar status={status} summary={interestsSummary(interests)} />
    </ThemedView>
  );
}

function SaveBar({ status, summary }: { status: SaveStatus; summary: string }) {
  const theme = useTheme();
  const done = () => (router.canGoBack() ? router.back() : router.replace('/'));
  return (
    <ThemedView type="backgroundElement" style={[styles.bar, { borderTopColor: theme.border }]}>
      <SafeAreaView edges={['bottom']} style={styles.barRow}>
        <View style={styles.flex}>
          <ThemedText type="smallBold">{STATUS_TEXT[status]}</ThemedText>
          <ThemedText type="small" themeColor="textSecondary" numberOfLines={2}>
            {summary}
          </ThemedText>
        </View>
        <Pressable
          onPress={done}
          accessibilityRole="button"
          hitSlop={Spacing.one}
          style={[styles.done, { backgroundColor: theme.accent }]}>
          <ThemedText type="smallBold" style={{ color: theme.onAccent }}>
            Done
          </ThemedText>
        </Pressable>
      </SafeAreaView>
    </ThemedView>
  );
}

function Section({
  title,
  note,
  above,
  children,
}: {
  title: string;
  note?: string;
  /** Shown between the note and the choices. */
  above?: React.ReactNode;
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
      {above}
      <View style={styles.chips}>{children}</View>
    </View>
  );
}

const ROLES = { check: 'checkbox', radio: 'radio', remove: 'button' } as const;

/**
 * A choice. Picked ones are filled with the accent colour and marked ✓ (or × for "remove"),
 * so they stand out without relying on colour alone (#137).
 * - check: pick any number (Topics, Sports)
 * - radio: pick one (Format, region)
 * - remove: an active pick that a tap removes (Teams, Seeing less of)
 *
 * A chip is the same size picked or not, so picking one moves no other chip in the wrapped rows
 * (#357): the label keeps its weight, and the ✓ is drawn in every check and radio chip, unseen
 * until it's picked.
 */
function Chip({
  label,
  selected,
  onPress,
  kind = 'check',
  accessibilityLabel,
}: {
  label: string;
  selected: boolean;
  onPress: () => void;
  kind?: 'check' | 'radio' | 'remove';
  accessibilityLabel?: string;
}) {
  const theme = useTheme();
  const color = selected ? theme.onAccent : theme.text;
  return (
    <Pressable
      onPress={onPress}
      hitSlop={Spacing.one}
      accessibilityLabel={accessibilityLabel ?? label}
      accessibilityRole={ROLES[kind]}
      accessibilityState={kind === 'remove' ? undefined : { checked: selected }}>
      <View
        style={[
          styles.chip,
          kind !== 'remove' && styles.chipMarked,
          selected
            ? { backgroundColor: theme.accent, borderColor: theme.accent }
            : { backgroundColor: theme.backgroundElement, borderColor: theme.border },
        ]}>
        {kind !== 'remove' && (
          <Mark color={color} unseen={!selected}>
            ✓
          </Mark>
        )}
        <ThemedText type="small" style={{ color }}>
          {label}
        </ThemedText>
        {kind === 'remove' && <Mark color={color}>×</Mark>}
      </View>
    </Pressable>
  );
}

/**
 * ✓ or ×: the chip's label, role and state already tell screen readers, so they skip it.
 * An unseen mark still takes its space.
 */
function Mark({
  color,
  unseen = false,
  children,
}: {
  color: string;
  unseen?: boolean;
  children: string;
}) {
  return (
    <ThemedText
      type="smallBold"
      style={[{ color }, unseen && styles.unseen]}
      accessible={false}
      importantForAccessibility="no"
      aria-hidden>
      {children}
    </ThemedText>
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
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.one,
    borderWidth: 1,
    borderRadius: Spacing.three,
    paddingHorizontal: Spacing.three,
    paddingVertical: Spacing.two,
  },
  // The ✓'s slot is always there: a narrower edge before it keeps an unpicked chip's label
  // nearer the middle.
  chipMarked: { paddingLeft: Spacing.two },
  unseen: { opacity: 0 },
  bar: { borderTopWidth: StyleSheet.hairlineWidth },
  barRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.three,
    paddingHorizontal: Spacing.three,
    paddingTop: Spacing.two,
    paddingBottom: Spacing.two,
    width: '100%',
    maxWidth: MaxContentWidth,
    alignSelf: 'center',
  },
  done: {
    borderRadius: Spacing.three,
    paddingHorizontal: Spacing.three,
    paddingVertical: Spacing.two,
  },
});
