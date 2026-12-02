import { ActivityIndicator, FlatList, Pressable, RefreshControl, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { ArticleCard } from '@/components/article-card';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { BottomTabInset, MaxContentWidth, Spacing } from '@/constants/theme';
import { useFeed } from '@/hooks/use-feed';
import { useTheme } from '@/hooks/use-theme';
import { API_URL, type Category, CATEGORY_INFO } from '@/lib/api';

export function FeedScreen({ category }: { category: Category }) {
  const feed = useFeed(category);
  const theme = useTheme();
  const info = CATEGORY_INFO[category];

  const header = (
    <View style={styles.header}>
      <ThemedText type="subtitle">{info.title}</ThemedText>
      <ThemedText type="small" themeColor="textSecondary">
        {info.blurb}
      </ThemedText>
    </View>
  );

  let empty: React.ReactNode = null;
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
  } else {
    empty = (
      <View style={styles.status}>
        <ThemedText type="smallBold">Nothing here yet.</ThemedText>
        <ThemedText type="small" themeColor="textSecondary">
          NoNews only shows stories that pass its filter. Quiet days are a feature.
        </ThemedText>
      </View>
    );
  }

  return (
    <ThemedView style={styles.flex}>
      <SafeAreaView edges={['top']} style={styles.flex}>
        <FlatList
          data={feed.items}
          keyExtractor={(a) => a.id}
          renderItem={({ item }) => <ArticleCard article={item} />}
          ListHeaderComponent={header}
          ListEmptyComponent={empty}
          ListFooterComponent={
            feed.loadingMore ? <ActivityIndicator color={theme.textSecondary} /> : undefined
          }
          ItemSeparatorComponent={() => <View style={{ height: Spacing.three }} />}
          contentContainerStyle={styles.list}
          onEndReached={feed.loadMore}
          onEndReachedThreshold={0.5}
          refreshControl={
            <RefreshControl refreshing={feed.refreshing} onRefresh={feed.refresh} />
          }
        />
      </SafeAreaView>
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
});
