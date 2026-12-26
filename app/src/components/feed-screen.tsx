import { useState } from 'react';
import {
  ActivityIndicator,
  FlatList,
  Pressable,
  RefreshControl,
  StyleSheet,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Link, useFocusEffect } from 'expo-router';

import { ArticleCard } from '@/components/article-card';
import { RegionSuggestion } from '@/components/region-suggestion';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { BottomTabInset, MaxContentWidth, Spacing } from '@/constants/theme';
import { RECENT_DAYS, useFeed } from '@/hooks/use-feed';
import { usePageTitle } from '@/hooks/use-page-title';
import { useTheme } from '@/hooks/use-theme';
import {
  API_URL,
  type Article,
  type Category,
  CATEGORY_INFO,
  SECTION_AMOUNTS,
  type SectionAmount,
  sendSectionFeedback,
} from '@/lib/api';
import { feedbackReady, rememberSection, shouldAskSection, useFeedback } from '@/lib/feedback';
import {
  finishIntro,
  hasInterests,
  interestsReady,
  setRegion,
  useInterests,
} from '@/lib/interests';
import { formatAge } from '@/lib/kept-feeds';
import { noNewStories } from '@/lib/no-new-stories';

type Row =
  | { kind: 'story'; article: Article; reason: string | null }
  | { kind: 'caught-up'; empty: boolean; stalled: boolean };

/** The section's name, except for Decisions: the front page is plain "NoNews" in a browser. */
const pageTitle = (category: Category) =>
  category === 'decisions' ? undefined : CATEGORY_INFO[category].title;

export function FeedScreen({ category }: { category: Category }) {
  const feed = useFeed(category);
  // Coming back to the section reloads stories that are some minutes old (#169).
  useFocusEffect(feed.revalidate);
  const info = CATEGORY_INFO[category];
  usePageTitle(pageTitle(category));
  const interests = useInterests();
  // Stories to show: the server's, or the feed kept on the device while it answers or when it
  // can't be reached (#108). Without any, the list shows the spinner or the error.
  const shown = feed.updatedAt !== null && !feed.loading;
  const noNew = noNewLine(feed, shown);

  const header = (
    <View style={styles.header}>
      <ThemedText type="subtitle">{info.title}</ThemedText>
      <ThemedText type="small" themeColor="textSecondary">
        {info.blurb}
      </ThemedText>
      {interestsReady() && !interests.introDone && !hasInterests(interests) && <IntroCard />}
      {shown && feed.error && feed.errorAt !== null && (
        // A new note for each failure: a reload in the background can fail again much later.
        <KeptNote
          key={feed.errorAt}
          updatedAt={feed.updatedAt!}
          failedAt={feed.errorAt}
          onRetry={feed.refresh}
        />
      )}
      {noNew && <NoNewStories line={noNew} />}
    </View>
  );

  const empty = shown ? undefined : <FeedStatus feed={feed} />;

  // Stories from the last few days, then the end of the feed, then any older stories the
  // reader asked for. With none to show yet, the list is empty and shows the status.
  const rows: Row[] = !shown
    ? []
    : [
        ...feed.ranked.map((r) => ({ kind: 'story' as const, ...r })),
        { kind: 'caught-up', empty: feed.ranked.length === 0, stalled: noNew !== null },
        ...feed.earlier.map((article) => ({ kind: 'story' as const, article, reason: null })),
      ];

  const footer = shown ? <EarlierFooter feed={feed} /> : undefined;

  return (
    <ThemedView style={styles.flex}>
      <SafeAreaView edges={['top']} style={styles.flex}>
        <FlatList
          // automatic: iOS keeps the end clear of the tab bar (see BottomTabInset).
          contentInsetAdjustmentBehavior="automatic"
          data={rows}
          keyExtractor={(row) => (row.kind === 'story' ? row.article.id : row.kind)}
          renderItem={({ item }) =>
            item.kind === 'story' ? (
              <ArticleCard article={item.article} reason={item.reason} />
            ) : (
              <CaughtUp empty={item.empty} stalled={item.stalled} category={category} />
            )
          }
          ListHeaderComponent={header}
          ListEmptyComponent={empty}
          ListFooterComponent={footer}
          ItemSeparatorComponent={() => <View style={{ height: Spacing.three }} />}
          contentContainerStyle={styles.list}
          refreshControl={<RefreshControl refreshing={feed.refreshing} onRefresh={feed.refresh} />}
        />
      </SafeAreaView>
    </ThemedView>
  );
}

/** With no stories to show: a spinner while the section loads, or why it couldn't. */
function FeedStatus({ feed }: { feed: ReturnType<typeof useFeed> }) {
  const theme = useTheme();
  // Loading, or trying again after an error: the error shows only while there is one.
  if (!feed.error) return <ActivityIndicator style={styles.status} color={theme.textSecondary} />;
  return (
    <View style={styles.status}>
      <ThemedText type="smallBold">Couldn’t reach the NoNews server.</ThemedText>
      <ThemedText type="small" themeColor="textSecondary">
        Check your connection and try again.
      </ThemedText>
      {/* For whoever is running the app while developing it, never for readers. */}
      {__DEV__ && (
        <ThemedText type="small" themeColor="textSecondary">
          Tried {API_URL}. Check that the backend is running and EXPO_PUBLIC_API_URL is set.
        </ThemedText>
      )}
      <Pressable onPress={feed.refresh} style={styles.retry}>
        <ThemedText type="linkPrimary">Try again</ThemedText>
      </Pressable>
    </View>
  );
}

/** Above stories the server couldn't refresh: when they're from, and a way to try again. */
function KeptNote({
  updatedAt,
  failedAt,
  onRetry,
}: {
  updatedAt: number;
  failedAt: number;
  onRetry: () => void;
}) {
  // Their age when loading failed: it stays put while the note is up, and is new each failure.
  const age = formatAge(updatedAt, failedAt);
  return (
    <ThemedView type="backgroundElement" style={styles.intro}>
      <ThemedText type="smallBold">Couldn’t reach the NoNews server.</ThemedText>
      <ThemedText type="small">These stories are from {age}.</ThemedText>
      <Pressable onPress={onRetry} accessibilityRole="button">
        <ThemedText type="linkPrimary">Try again</ThemedText>
      </Pressable>
    </ThemedView>
  );
}

/**
 * "No new stories since Tuesday." when no section has had a new story in days (#270), only while
 * stories are `shown`. Measured as of when the server last answered, never from a failed load: a
 * failure says nothing about what the server has published since, and the error banner already
 * covers being offline.
 */
function noNewLine(feed: ReturnType<typeof useFeed>, shown: boolean): string | null {
  return shown ? noNewStories(feed.newest, feed.updatedAt ?? 0, feed.newestDay) : null;
}

/**
 * Above a section when no section has had a new story in days (#270), so a reader can tell that
 * from a quiet section.
 */
function NoNewStories({ line }: { line: string }) {
  return (
    <View style={styles.noNew}>
      <ThemedText type="smallBold">{line}</ThemedText>
      <ThemedText type="small" themeColor="textSecondary">
        That’s in every section, not only this one.
      </ThemedText>
    </View>
  );
}

function earlierLabel(feed: ReturnType<typeof useFeed>): string {
  if (feed.earlierFailed) return 'Couldn’t load older stories. Try again';
  return feed.earlier.length > 0 ? 'Show more earlier stories' : 'Show earlier stories';
}

/** Below the end of the feed: older stories, one page per tap. */
function EarlierFooter({ feed }: { feed: ReturnType<typeof useFeed> }) {
  const theme = useTheme();
  // Older stories wait for the server's answer to replace the kept feed (#108).
  if (feed.checking) return null;
  if (feed.loadingEarlier) {
    return <ActivityIndicator style={styles.footer} color={theme.textSecondary} />;
  }
  if (!feed.hasEarlier) {
    return (
      <ThemedText type="small" themeColor="textSecondary" style={styles.footer}>
        That’s everything in this section.
      </ThemedText>
    );
  }
  return (
    <Pressable onPress={feed.showEarlier} accessibilityRole="button" style={styles.footer}>
      <ThemedText type="linkPrimary">{earlierLabel(feed)}</ThemedText>
    </Pressable>
  );
}

/**
 * Why an empty Sports section is empty: no sports outlet is a source while BBC Sport and NPR
 * Sports are paused (#389, #404), so it isn't a quiet day. Remove it once one is back.
 */
const NO_SPORTS_OUTLET =
  'No sports news outlet is among NoNews’s sources right now, so Sports has final scores only. ' +
  'Follow a team in Your interests to get its scores.';

function caughtUpNote(category: Category, empty: boolean, stalled: boolean): string {
  if (!empty) return `That’s everything from the last ${RECENT_DAYS[category]} days.`;
  if (stalled) return 'NoNews only shows stories that pass its filter.';
  if (category === 'sports') return NO_SPORTS_OUTLET;
  return 'NoNews only shows stories that pass its filter. Quiet days are a feature.';
}

/**
 * The end of the feed. Older stories load only when the reader asks. An empty section doesn't
 * call it a quiet day while the line above says no section has had a new story in days (#276).
 */
function CaughtUp({
  empty,
  stalled,
  category,
}: {
  empty: boolean;
  stalled: boolean;
  category: Category;
}) {
  return (
    <View style={styles.caughtUp}>
      <ThemedText type="smallBold">
        {empty ? `Nothing new in the last ${RECENT_DAYS[category]} days.` : 'You’re caught up.'}
      </ThemedText>
      <ThemedText type="small" themeColor="textSecondary">
        {caughtUpNote(category, empty, stalled)}
      </ThemedText>
      <AmountQuestion category={category} />
    </View>
  );
}

/**
 * "Was this the right amount?" at the end of a section, at most once a week. Answers are counted
 * anonymously for the editor, who sets how much each section includes. They never rank stories.
 */
function AmountQuestion({ category }: { category: Category }) {
  const feedback = useFeedback();
  const [sent, setSent] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (sent) {
    return (
      <ThemedText type="small" themeColor="textSecondary" style={styles.amount}>
        Thanks. The editor reads these when deciding how much each section includes.
      </ThemedText>
    );
  }
  if (!feedbackReady() || !shouldAskSection(feedback, category)) return null;

  const answer = (amount: SectionAmount) => {
    setSending(true);
    setError(null);
    sendSectionFeedback(category, amount)
      .then(() => {
        setSent(true);
        return rememberSection(category);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'Couldn’t send that.'))
      .finally(() => setSending(false));
  };

  return (
    <ThemedView type="backgroundElement" style={[styles.intro, styles.amount]}>
      <ThemedText type="small">
        Was this the right amount of {CATEGORY_INFO[category].title}?
      </ThemedText>
      <View style={styles.introActions}>
        {(Object.keys(SECTION_AMOUNTS) as SectionAmount[]).map((a) => (
          <Pressable
            key={a}
            onPress={() => answer(a)}
            disabled={sending}
            accessibilityRole="button">
            <ThemedText type="linkPrimary">{SECTION_AMOUNTS[a]}</ThemedText>
          </Pressable>
        ))}
      </View>
      {error && <ThemedText type="small">{error}</ThemedText>}
    </ThemedView>
  );
}

/**
 * A one-time invitation to choose interests. Closing it is remembered. It's shown only to a reader
 * with nothing picked, so it can offer the phone's region (#218).
 */
function IntroCard() {
  return (
    <ThemedView type="backgroundElement" style={styles.intro}>
      <ThemedText type="smallBold">Make NoNews yours</ThemedText>
      <ThemedText type="small">
        Follow topics, sports and your region to see them first in each section. Nothing is hidden,
        and the biggest decisions stay at the top.
      </ThemedText>
      <RegionSuggestion
        region={null}
        onUse={(code) => {
          // A change that couldn't be saved is undone, so the card and its link come back.
          setRegion(code).catch(() => {});
        }}
      />
      <View style={styles.introActions}>
        <Link href="/interests" asChild>
          <Pressable accessibilityRole="link">
            <ThemedText type="linkPrimary">Choose interests</ThemedText>
          </Pressable>
        </Link>
        <Pressable onPress={() => void finishIntro()} accessibilityRole="button">
          <ThemedText type="small" themeColor="textSecondary">
            Not now
          </ThemedText>
        </Pressable>
      </View>
    </ThemedView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  list: {
    paddingHorizontal: Spacing.three,
    paddingBottom: BottomTabInset + Spacing.four,
    width: '100%',
    maxWidth: MaxContentWidth,
    alignSelf: 'center',
  },
  header: {
    paddingTop: Spacing.three,
    paddingBottom: Spacing.four,
    gap: Spacing.one,
  },
  status: {
    paddingVertical: Spacing.five,
    gap: Spacing.two,
    alignItems: 'flex-start',
  },
  retry: {
    marginTop: Spacing.one,
  },
  noNew: {
    marginTop: Spacing.two,
    gap: Spacing.one,
  },
  caughtUp: {
    paddingVertical: Spacing.three,
    gap: Spacing.one,
    alignItems: 'center',
  },
  amount: {
    alignSelf: 'stretch',
    alignItems: 'center',
    marginTop: Spacing.two,
  },
  footer: {
    alignSelf: 'center',
    paddingTop: Spacing.two,
  },
  intro: {
    marginTop: Spacing.two,
    borderRadius: Spacing.three,
    padding: Spacing.three,
    gap: Spacing.one,
  },
  introActions: {
    flexDirection: 'row',
    // Centered: a link's line is taller than plain text's, so "Not now" sat higher.
    alignItems: 'center',
    gap: Spacing.four,
    marginTop: Spacing.one,
  },
});
