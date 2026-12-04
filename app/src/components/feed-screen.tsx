import {
  ActivityIndicator,
  FlatList,
  Pressable,
  RefreshControl,
  StyleSheet,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Link } from 'expo-router';

import { ArticleCard } from '@/components/article-card';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { BottomTabInset, MaxContentWidth, Spacing } from '@/constants/theme';
import { RECENT_DAYS, useFeed } from '@/hooks/use-feed';
import { useTheme } from '@/hooks/use-theme';
import { API_URL, type Article, type Category, CATEGORY_INFO } from '@/lib/api';
import { finishIntro, hasInterests, useInterests } from '@/lib/interests';

type Row =
  | { kind: 'story'; article: Article; reason: string | null }
  | { kind: 'caught-up'; empty: boolean };

export function FeedScreen({ category }: { category: Category }) {
  const feed = useFeed(category);
  const theme = useTheme();
  const info = CATEGORY_INFO[category];
  const interests = useInterests();

  const header = (
    <View style={styles.header}>
      <ThemedText type="subtitle">{info.title}</ThemedText>
      <ThemedText type="small" themeColor="textSecondary">
        {info.blurb}
      </ThemedText>
      {!interests.introDone && !hasInterests(interests) && <IntroCard />}
    </View>
  );

  let empty: React.ReactElement | undefined;
  if (feed.loading) {
    empty = <ActivityIndicator style={styles.status} color={theme.textSecondary} />;
  } else if (feed.error) {
    empty = (
      <View style={styles.status}>
        <ThemedText type="smallBold">Couldn’t reach the NoNews server.</ThemedText>
        <ThemedText type="small" themeColor="textSecondary">
          Tried {API_URL}. Check that the backend is running and EXPO_PUBLIC_API_URL is set.
        </ThemedText>
        <Pressable onPress={feed.refresh} style={styles.retry}>
          <ThemedText type="linkPrimary">Try again</ThemedText>
        </Pressable>
      </View>
    );
  }

  // Stories from the last few days, then the end of the feed, then any older stories the
  // reader asked for. While loading or on an error, the list is empty and shows the status.
  const rows: Row[] =
    feed.loading || feed.error
      ? []
      : [
          ...feed.ranked.map((r) => ({ kind: 'story' as const, ...r })),
          { kind: 'caught-up', empty: feed.recent.length === 0 },
          ...feed.earlier.map((article) => ({ kind: 'story' as const, article, reason: null })),
        ];

  const footer = feed.loading || feed.error ? undefined : <EarlierFooter feed={feed} />;

  return (
    <ThemedView style={styles.flex}>
      <SafeAreaView edges={['top']} style={styles.flex}>
        <FlatList
          data={rows}
          keyExtractor={(row) => (row.kind === 'story' ? row.article.id : row.kind)}
          renderItem={({ item }) =>
            item.kind === 'story' ? (
              <ArticleCard article={item.article} reason={item.reason} />
            ) : (
              <CaughtUp empty={item.empty} />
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

function earlierLabel(feed: ReturnType<typeof useFeed>): string {
  if (feed.earlierFailed) return 'Couldn’t load older stories. Try again';
  return feed.earlier.length > 0 ? 'Show more earlier stories' : 'Show earlier stories';
}

/** Below the end of the feed: older stories, one page per tap. */
function EarlierFooter({ feed }: { feed: ReturnType<typeof useFeed> }) {
  const theme = useTheme();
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

/** The end of the feed. Older stories load only when the reader asks. */
function CaughtUp({ empty }: { empty: boolean }) {
  return (
    <View style={styles.caughtUp}>
      <ThemedText type="smallBold">
        {empty ? `Nothing new in the last ${RECENT_DAYS} days.` : 'You’re caught up.'}
      </ThemedText>
      <ThemedText type="small" themeColor="textSecondary">
        {empty
          ? 'NoNews only shows stories that pass its filter. Quiet days are a feature.'
          : `That’s everything from the last ${RECENT_DAYS} days.`}
      </ThemedText>
    </View>
  );
}

/** A one-time invitation to choose interests. Closing it is remembered. */
function IntroCard() {
  return (
    <ThemedView type="backgroundElement" style={styles.intro}>
      <ThemedText type="smallBold">Make NoNews yours</ThemedText>
      <ThemedText type="small">
        Follow topics, sports and your region to see them first in each section. Nothing is hidden,
        and the biggest decisions stay at the top.
      </ThemedText>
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
  caughtUp: {
    paddingVertical: Spacing.three,
    gap: Spacing.one,
    alignItems: 'center',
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
    gap: Spacing.four,
    marginTop: Spacing.one,
  },
});
