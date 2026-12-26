import { Link, useLocalSearchParams } from 'expo-router';
import { openBrowserAsync, WebBrowserPresentationStyle } from 'expo-web-browser';
import { useEffect, useState } from 'react';
import { ActivityIndicator, Linking, Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { aiNote, SourceKindPill } from '@/components/article-card';
import { CorrectionNote } from '@/components/correction-note';
import { ExternalLink } from '@/components/external-link';
import { ReportProblem } from '@/components/report-problem';
import { ShareButton } from '@/components/share-button';
import { StoryFeedback } from '@/components/story-feedback';
import { StoryTags } from '@/components/story-tags';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { WhyHere } from '@/components/why-here';
import { feedCopy } from '@/lib/kept-feeds';
import { useMarkOpened } from '@/lib/opened';
import { notePaused, pausedBanner, usePausedSources } from '@/lib/paused';
import { isSaved, removeSaved, type SavedStory, toggleSaved, useSaved } from '@/lib/saved';
import { MaxContentWidth, Spacing } from '@/constants/theme';
import { usePageTitle } from '@/hooks/use-page-title';
import { useTheme } from '@/hooks/use-theme';
import {
  type Article,
  categoryInfo,
  CHAMPIONS_LEAGUE,
  COLLEGE_BASKETBALL,
  documentLabel,
  fetchArticle,
  formatDate,
  storyDate,
  isPaused,
  isResult,
  MAYOR_NOTE,
  NotFoundError,
  type OtherVersion,
  otherVersions,
  outletName,
  type PausedStory,
  scoreCredit,
  type StoryState,
  waitingForMayor,
} from '@/lib/api';

const STATE_BANNER: Partial<Record<StoryState, string>> = {
  retracted: 'Retracted. This story was withdrawn from NoNews; the note below says why.',
  updating:
    'Being updated. The source revised this story, and NoNews is rewriting it. This is the earlier version.',
  removed:
    'No longer in NoNews. After the source revised this story, it no longer met the editorial policy. This is the version readers saw.',
};

function open(url: string) {
  if (process.env.EXPO_OS === 'web') {
    Linking.openURL(url);
  } else {
    openBrowserAsync(url, { presentationStyle: WebBrowserPresentationStyle.AUTOMATIC });
  }
}

export default function ArticleScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const theme = useTheme();
  // The feed's copy, drawn at once, until the story itself arrives with its state and any
  // corrections: a story retracted since still gets its banner (#108).
  const [article, setArticle] = useState<Article | PausedStory | null>(() => feedCopy(id) ?? null);
  const [error, setError] = useState<string | null>(null);
  /** The server has no public story by this id any more: pulled since it was in the feed. */
  const [gone, setGone] = useState(false);
  const saved = useSaved();
  const copy = saved.find((s) => s.id === id);
  /** The last tap on Save couldn't be written to the device (#428): Saved shows what it has. */
  const [saveError, setSaveError] = useState<string | null>(null);
  useMarkOpened(id);
  useStoryTitle(article, copy);

  useEffect(() => {
    const controller = new AbortController();
    fetchArticle(id, controller.signal)
      .then((found) => {
        // Its saved copy, on Saved too, is trimmed at once (#422).
        if (isPaused(found)) notePaused(found.source.id);
        setArticle(found);
      })
      .catch((e) => {
        if (controller.signal.aborted) return;
        if (e instanceof NotFoundError) {
          // The feed's copy goes: the story isn't in NoNews any more.
          setArticle(null);
          setGone(true);
        }
        setError(e instanceof Error ? e.message : 'Error');
      });
    return () => controller.abort();
  }, [id]);

  if (!article || isPaused(article)) {
    return <NoArticle story={article} copy={copy} error={error} gone={gone} />;
  }

  const doc = article.document;
  const { elsewhere, same } = otherVersions(article);

  return (
    <ThemedView style={styles.flex}>
      <ScrollView contentContainerStyle={styles.content}>
        {error && (
          <ThemedText type="small" themeColor="textSecondary">
            Showing the copy from your feed; the latest version couldn’t be loaded.
          </ThemedText>
        )}
        <SectionAndState article={article} />
        <ThemedText style={styles.headline}>{article.headline}</ThemedText>
        <View style={styles.meta}>
          <SourceKindPill kind={article.source.kind} />
          <ThemedText type="small" themeColor="textSecondary">
            {article.source.name} · {storyDate(article)}
            {aiNote(article)}
          </ThemedText>
          <Pressable
            // Refused if the saved list can't be read (#188) or written: the star goes back to
            // what the device has, and a line says so, so the tap doesn't look ignored (#428).
            onPress={() => {
              const removing = isSaved(saved, article.id);
              setSaveError(null);
              toggleSaved(article).catch(() =>
                setSaveError(removing ? SAVE_ERROR.remove : SAVE_ERROR.save)
              );
            }}
            accessibilityRole="button"
            style={styles.save}>
            <ThemedText type="smallBold">
              {isSaved(saved, article.id) ? '★ Saved' : '☆ Save'}
            </ThemedText>
          </Pressable>
          <ShareButton article={article} />
        </View>
        {saveError && (
          <ThemedText type="small" themeColor="textSecondary" accessibilityLiveRegion="polite">
            {saveError}
          </ThemedText>
        )}

        {waitingForMayor(article) && (
          <ThemedView type="backgroundSelected" style={styles.callout}>
            <ThemedText type="smallBold">{MAYOR_NOTE.title}</ThemedText>
            <ThemedText type="small">{MAYOR_NOTE.text}</ThemedText>
          </ThemedView>
        )}

        <ThemedText style={styles.body}>{article.summary}</ThemedText>

        <ThemedView type="backgroundElement" style={styles.callout}>
          <ThemedText type="smallBold">Why it matters</ThemedText>
          <ThemedText type="small">{article.why_it_matters}</ThemedText>
        </ThemedView>

        {article.corrections?.map((c) => (
          <CorrectionNote key={`${c.kind}-${c.at}`} correction={c} />
        ))}

        <WhyHere article={article} />

        <StoryTags article={article} />

        <OtherVersions title="Also reported by" versions={elsewhere} />
        <OtherVersions title={`More from ${outletName(article.source)}`} versions={same} />

        {doc && (
          <Pressable
            onPress={() => open(doc.url)}
            style={({ pressed }) => [
              styles.button,
              styles.docButton,
              { borderColor: theme.text },
              pressed && styles.pressed,
            ]}>
            <ThemedText type="smallBold">
              {documentLabel(doc.kind)} in {doc.database}
            </ThemedText>
            <ThemedText type="small" themeColor="textSecondary" numberOfLines={2}>
              {doc.title}
            </ThemedText>
          </Pressable>
        )}

        <ReadTheOriginal article={article} />

        {(article.state ?? 'published') === 'published' && <StoryFeedback article={article} />}

        <ReportProblem articleId={article.id} />
      </ScrollView>
    </ThemedView>
  );
}

/** What the article page says when a tap on Save couldn't be written to the device (#428). */
const SAVE_ERROR = {
  save: 'Couldn’t save this story. Try again.',
  remove: 'Couldn’t remove this story from Saved. Try again.',
};

/** The browser's title is the headline, or the saved copy's when there's no other. */
function useStoryTitle(article: Article | PausedStory | null, copy: SavedStory | undefined) {
  usePageTitle((article && !isPaused(article) ? article : copy)?.headline);
}

/**
 * What the page shows in place of the story: a paused source's note (#422), the wait for the
 * story, or the reader's saved copy or why there's nothing.
 */
function NoArticle({
  story,
  copy,
  error,
  gone,
}: {
  story: PausedStory | null;
  copy: SavedStory | undefined;
  error: string | null;
  gone: boolean;
}) {
  const theme = useTheme();
  const paused = usePausedSources();
  if (story) return <Paused story={story} retracted={story.retracted} copy={copy} />;
  if (!error) {
    return (
      <ThemedView style={styles.center}>
        <ActivityIndicator color={theme.textSecondary} />
      </ThemedView>
    );
  }
  // Offline, say: a saved copy from a paused source still shows only its headline.
  if (copy && paused.includes(copy.source.id)) return <Paused story={copy} copy={copy} />;
  return <Unavailable copy={copy} error={error} gone={gone} />;
}

/**
 * A story from a source paused while NoNews asks for its permission (#389, #404): hidden, not
 * retracted (#422). Its page says so and links to the original, with none of NoNews's rewrite: a
 * saved copy keeps only its headline here, and can still leave Saved.
 */
function Paused({
  story,
  retracted,
  copy,
}: {
  story: Pick<PausedStory, 'source' | 'url' | 'category' | 'published_at' | 'day'>;
  /** What the server said; unknown for a saved copy opened offline. */
  retracted?: boolean;
  copy: SavedStory | undefined;
}) {
  const theme = useTheme();
  const section = categoryInfo(story.category);
  return (
    <ThemedView style={styles.flex}>
      <ScrollView contentContainerStyle={styles.content}>
        {section && (
          <ThemedText type="smallBold" themeColor="textSecondary">
            {section.title.toUpperCase()}
          </ThemedText>
        )}
        <ThemedView type="backgroundSelected" style={styles.callout}>
          <ThemedText type="smallBold">{pausedBanner(story.source, retracted)}</ThemedText>
        </ThemedView>
        {copy && <ThemedText style={styles.headline}>{copy.headline}</ThemedText>}
        <ThemedText type="small" themeColor="textSecondary">
          {story.source.name} · {storyDate(story)}
          {copy && aiNote(copy)}
        </ThemedText>
        <OriginalButton url={story.url} name={story.source.name} />
        {copy && (
          <Pressable
            onPress={() => removeSaved(copy.id).catch(() => {})}
            accessibilityRole="button"
            style={({ pressed }) => [
              styles.button,
              { borderColor: theme.text },
              styles.docButton,
              pressed && styles.pressed,
            ]}>
            <ThemedText type="smallBold">Remove from Saved</ThemedText>
          </Pressable>
        )}
      </ScrollView>
    </ThemedView>
  );
}

/**
 * The story couldn't be shown from the server or a feed: the reader's saved copy if they have
 * one, kept readable even after the story leaves NoNews, or else why there's nothing.
 */
function Unavailable({
  copy,
  error,
  gone,
}: {
  copy: SavedStory | undefined;
  error: string;
  gone: boolean;
}) {
  const theme = useTheme();
  if (!copy) {
    return (
      <ThemedView style={styles.center}>
        <ThemedText type="small">
          {gone ? 'This story is no longer in NoNews.' : `Couldn’t load this story (${error}).`}
        </ThemedText>
      </ThemedView>
    );
  }
  return (
    <ThemedView style={styles.flex}>
      <ScrollView contentContainerStyle={styles.content}>
        <ThemedText type="small" themeColor="textSecondary">
          Showing your saved copy from {formatDate(copy.saved_at)}; the latest version couldn’t be
          loaded.
        </ThemedText>
        <ThemedText style={styles.headline}>{copy.headline}</ThemedText>
        <ThemedText type="small" themeColor="textSecondary">
          {copy.source.name} · {storyDate(copy)}
          {aiNote(copy)}
        </ThemedText>
        <ThemedText style={styles.body}>{copy.summary}</ThemedText>
        <ThemedView type="backgroundElement" style={styles.callout}>
          <ThemedText type="smallBold">Why it matters</ThemedText>
          <ThemedText type="small">{copy.why_it_matters}</ThemedText>
        </ThemedView>
        {/* The copy keeps its address, and can always leave Saved (#187). */}
        <ReadTheOriginal article={copy} />
        <Pressable
          onPress={() => removeSaved(copy.id).catch(() => {})}
          accessibilityRole="button"
          style={({ pressed }) => [
            styles.button,
            { borderColor: theme.text },
            styles.docButton,
            pressed && styles.pressed,
          ]}>
          <ThemedText type="smallBold">Remove from Saved</ThemedText>
        </Pressable>
      </ScrollView>
    </ThemedView>
  );
}

/** The story's section, when the app has one for its category, and its state once it has left
 * the feed. */
function SectionAndState({ article }: { article: Article }) {
  const section = categoryInfo(article.category);
  const banner = article.state && STATE_BANNER[article.state];
  return (
    <>
      {section && (
        <ThemedText type="smallBold" themeColor="textSecondary">
          {section.title.toUpperCase()}
        </ThemedText>
      )}
      {banner && (
        <ThemedView type="backgroundSelected" style={styles.callout}>
          <ThemedText type="smallBold">{banner}</ThemedText>
        </ThemedView>
      )}
    </>
  );
}

/** Links to other articles on this story, under a heading. Nothing when there are none. */
function OtherVersions({ title, versions }: { title: string; versions: OtherVersion[] }) {
  if (versions.length === 0) return null;
  return (
    <View style={styles.also}>
      <ThemedText type="smallBold">{title}</ThemedText>
      {versions.map((other) => (
        <Link key={other.id} href={{ pathname: '/article/[id]', params: { id: other.id } }} asChild>
          <Pressable style={({ pressed }) => pressed && styles.pressed}>
            <ThemedView type="backgroundElement" style={styles.version}>
              <ThemedText type="small" themeColor="textSecondary">
                {other.source.name} · {storyDate(other)}
              </ThemedText>
              <ThemedText type="small">{other.headline}</ThemedText>
            </ThemedView>
          </Pressable>
        </Link>
      ))}
    </View>
  );
}

/** What a score for every reader is from, when it isn't a league's playoffs. */
const ROUNDS: Record<string, string> = {
  [CHAMPIONS_LEAGUE]: 'knockout',
  [COLLEGE_BASKETBALL]: 'tournament',
};

/** The link to the source and the note on how the summary was written. A final score has
 * neither a page to link to nor an AI summary. */
function ReadTheOriginal({ article }: { article: Pick<Article, 'source' | 'url' | 'credit'> }) {
  const round = ROUNDS[article.source.league ?? ''] ?? 'playoff';
  const shown = article.source.postseason
    ? `A ${round} final score, shown to every reader.`
    : 'A final score, shown because you follow one of the teams.';
  return isResult(article) ? (
    <ThemedText type="small" themeColor="textSecondary">
      {shown} No AI chose it or wrote it. {scoreCredit(article)}.
    </ThemedText>
  ) : (
    <>
      <OriginalButton url={article.url} name={article.source.name} />

      <ThemedText type="small" themeColor="textSecondary">
        This summary was written by AI from the source’s own text and checked against NoNews’s
        neutrality rules. AI can get facts wrong, so check the original before relying on it.
      </ThemedText>
      <LicenceCredit article={article} />
    </>
  );
}

/** The button that opens the story at its source. */
function OriginalButton({ url, name }: { url: string; name: string }) {
  const theme = useTheme();
  return (
    <Pressable
      onPress={() => open(url)}
      style={({ pressed }) => [
        styles.button,
        { backgroundColor: theme.text },
        pressed && styles.pressed,
      ]}>
      <ThemedText type="smallBold" style={{ color: theme.background }}>
        Read the original at {name}
      </ThemedText>
    </Pressable>
  );
}

/** What the source's open licence asks for: a credit, that the text was changed, and a link to
 * the licence (#404). Nothing for a source whose licence asks for none. */
function LicenceCredit({ article }: { article: Pick<Article, 'source' | 'credit'> }) {
  const { licence } = article.source;
  if (!licence || !article.credit) return null;
  return (
    <View>
      <ThemedText type="small" themeColor="textSecondary">
        {article.credit} Changed by NoNews: the headline and summary are its own.
      </ThemedText>
      <ExternalLink href={licence.url as `${string}:${string}`}>
        <ThemedText type="linkPrimary">{licence.name}</ThemedText>
      </ExternalLink>
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: Spacing.four },
  content: {
    padding: Spacing.three,
    paddingBottom: Spacing.six,
    gap: Spacing.three,
    width: '100%',
    maxWidth: MaxContentWidth,
    alignSelf: 'center',
  },
  headline: { fontSize: 26, lineHeight: 32, fontWeight: 700 },
  meta: { flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap', gap: Spacing.two },
  body: { fontSize: 17, lineHeight: 26, fontWeight: 400 },
  callout: { borderRadius: Spacing.three, padding: Spacing.three, gap: Spacing.one },
  also: { gap: Spacing.two },
  version: { borderRadius: Spacing.two, padding: Spacing.two, gap: Spacing.half },
  button: {
    borderRadius: Spacing.three,
    paddingVertical: Spacing.three,
    paddingHorizontal: Spacing.three,
    alignItems: 'center',
  },
  docButton: { borderWidth: 1, gap: Spacing.half },
  pressed: { opacity: 0.8 },
  save: { marginLeft: 'auto' },
});
