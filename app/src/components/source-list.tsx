import { type ReactNode } from 'react';
import { StyleSheet, View } from 'react-native';

import { SourceKindPill } from '@/components/article-card';
import { ExternalLink } from '@/components/external-link';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Spacing } from '@/constants/theme';
import type { Source } from '@/lib/api';
import { citiesCovered, groupSources, scoreServices, statesCovered } from '@/lib/sources';

/** Every source on About, under who sees it. States, cities and scores are one entry each (#381). */
export function SourceList({ sources }: { sources: Source[] }) {
  const { everyone, countries, legislatures, councils, scores, other } = groupSources(sources);
  const playoffs = scores.some((s) => s.postseason); // everyone sees these (#404)
  // A list from before #381 doesn't say who sees what, so nothing is said about it.
  const grouped = everyone.length < sources.length;
  return (
    <>
      {grouped && (
        <ThemedText type="small" themeColor="textSecondary">
          Some are only for readers who pick a place or follow a team in Your interests.
        </ThemedText>
      )}
      {everyone.length > 0 && (
        <Group title={grouped ? 'For every reader' : null}>
          <Rows sources={everyone} />
        </Group>
      )}
      {countries.map((country) => (
        <Group key={country.place} title={`For readers in ${country.place}`}>
          <Rows sources={country.sources} />
        </Group>
      ))}
      {legislatures.length > 0 && (
        <Group title="For readers who pick a U.S. state">
          <Entry name="State legislatures" kind={legislatures[0].kind}>
            <ThemedText type="small">
              {statesCovered(legislatures)} Each state’s laws are shown only to its own readers.
            </ThemedText>
            <SourceLink name="Records from Open States" href="https://openstates.org/" />
          </Entry>
        </Group>
      )}
      {councils.length > 0 && (
        <Group title="For readers who pick a U.S. city">
          <Entry name="City councils" kind={councils[0].kind}>
            <ThemedText type="small">{citiesCovered(councils)}</ThemedText>
            <ThemedText type="small">
              Each council’s decisions come from the city’s own records and are shown only to that
              city’s readers.
            </ThemedText>
            <Licences sources={councils} />
          </Entry>
        </Group>
      )}
      {scores.length > 0 && (
        <Group
          title={
            playoffs
              ? 'For every reader, and readers who follow a team'
              : 'For readers who follow a team'
          }>
          <Entry name="Final scores" kind={scores[0].kind}>
            <ThemedText type="small">
              {playoffs
                ? 'Playoff, knockout and NCAA tournament scores are shown to every reader. Other scores are shown ' +
                  'only to readers who follow one of the teams.'
                : 'Each score is shown only to readers who follow one of the teams.'}
            </ThemedText>
            {scoreServices(scores).map(({ credit, homepage, leagues }) => (
              <View key={credit}>
                <ThemedText type="small">{leagues}</ThemedText>
                <SourceLink name={credit} href={homepage} />
              </View>
            ))}
          </Entry>
        </Group>
      )}
      {other.length > 0 && (
        <Group title="For some readers only">
          <Rows sources={other} />
        </Group>
      )}
    </>
  );
}

function Group({ title, children }: { title: string | null; children: ReactNode }) {
  return (
    <View style={styles.group}>
      {title && (
        <ThemedText type="smallBold" themeColor="textSecondary">
          {title}
        </ThemedText>
      )}
      {children}
    </View>
  );
}

function Rows({ sources }: { sources: Source[] }) {
  return sources.map((s) => (
    <ThemedView key={s.id} type="backgroundElement" style={[styles.card, styles.row]}>
      <View style={styles.flex}>
        <SourceLink name={s.name} href={s.homepage} />
        {s.licence && (
          <>
            <ThemedText type="small">Reused, with changes, under:</ThemedText>
            <SourceLink name={s.licence.name} href={s.licence.url} />
          </>
        )}
      </View>
      <SourceKindPill kind={s.kind} />
    </ThemedView>
  ));
}

/** In a card of many sources, the licences of those that have one, each with its source (#439). */
function Licences({ sources }: { sources: Source[] }) {
  return sources.map(
    ({ id, name, licence }) =>
      licence && (
        <View key={id}>
          <ThemedText type="small">{name}: reused, with changes, under:</ThemedText>
          <SourceLink name={licence.name} href={licence.url} />
        </View>
      )
  );
}

/** Many sources in one card. */
function Entry(props: { name: string; kind: Source['kind']; children: ReactNode }) {
  return (
    <ThemedView type="backgroundElement" style={[styles.card, styles.entry]}>
      <View style={styles.row}>
        <ThemedText type="smallBold" style={styles.flex}>
          {props.name}
        </ThemedText>
        <SourceKindPill kind={props.kind} />
      </View>
      {props.children}
    </ThemedView>
  );
}

function SourceLink({ name, href }: { name: string; href?: string }) {
  return href ? (
    <ExternalLink href={href as `${string}:${string}`}>
      <ThemedText type="linkPrimary">{name}</ThemedText>
    </ExternalLink>
  ) : (
    <ThemedText type="small">{name}</ThemedText>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  group: { gap: Spacing.three },
  card: {
    borderRadius: Spacing.three,
    paddingHorizontal: Spacing.three,
    paddingVertical: Spacing.two,
  },
  row: { flexDirection: 'row', alignItems: 'center', gap: Spacing.two },
  entry: { gap: Spacing.one },
});
