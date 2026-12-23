import { useState } from 'react';
import { Pressable, StyleSheet, TextInput, View } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Spacing } from '@/constants/theme';
import { useTheme } from '@/hooks/use-theme';
import { REPORT_REASONS, type ReportReason, reportProblem } from '@/lib/api';

type Status = 'closed' | 'open' | 'sending' | 'sent';

/** "Report a problem": the NoNews editor reads every report (Philosophy 2.6). */
export function ReportProblem({ articleId }: { articleId: string }) {
  const theme = useTheme();
  const [status, setStatus] = useState<Status>('closed');
  const [reason, setReason] = useState<ReportReason | null>(null);
  const [note, setNote] = useState('');
  const [error, setError] = useState<string | null>(null);

  if (status === 'closed') {
    return (
      <Pressable onPress={() => setStatus('open')} accessibilityRole="button">
        <ThemedText type="small" themeColor="textSecondary">
          Report a problem with this story
        </ThemedText>
      </Pressable>
    );
  }
  if (status === 'sent') {
    return (
      <ThemedText type="small" themeColor="textSecondary">
        Thanks. The NoNews editor reads every report, and corrections are published.
      </ThemedText>
    );
  }

  const send = () => {
    if (!reason) return;
    setStatus('sending');
    setError(null);
    reportProblem(articleId, reason, note)
      .then(() => setStatus('sent'))
      .catch((e) => {
        setError(e instanceof Error ? e.message : 'Couldn’t send the report.');
        setStatus('open');
      });
  };

  return (
    <ThemedView type="backgroundElement" style={styles.box}>
      <ThemedText type="smallBold">What’s wrong?</ThemedText>
      <View
        style={styles.reasons}
        accessibilityRole="radiogroup"
        accessibilityLabel="What’s wrong?">
        {(Object.keys(REPORT_REASONS) as ReportReason[]).map((r) => (
          <Pressable
            key={r}
            onPress={() => setReason(r)}
            accessibilityRole="radio"
            accessibilityState={{ checked: reason === r }}>
            <ThemedView
              type={reason === r ? 'backgroundSelected' : 'background'}
              style={styles.chip}>
              <ThemedText type={reason === r ? 'smallBold' : 'small'}>
                {REPORT_REASONS[r]}
              </ThemedText>
            </ThemedView>
          </Pressable>
        ))}
      </View>
      <TextInput
        value={note}
        onChangeText={setNote}
        accessibilityLabel="Details about the problem"
        placeholder="Details (optional). Please don’t include personal information."
        placeholderTextColor={theme.textSecondary}
        maxLength={1000}
        multiline
        style={[styles.input, { color: theme.text, borderColor: theme.textSecondary }]}
      />
      {error && <ThemedText type="small">{error}</ThemedText>}
      <View style={styles.actions}>
        <Pressable onPress={() => setStatus('closed')} accessibilityRole="button">
          <ThemedText type="small" themeColor="textSecondary">
            Cancel
          </ThemedText>
        </Pressable>
        <Pressable
          onPress={send}
          disabled={!reason || status === 'sending'}
          accessibilityRole="button"
          style={[styles.send, { backgroundColor: theme.text }, !reason && styles.disabled]}>
          <ThemedText type="smallBold" style={{ color: theme.background }}>
            {status === 'sending' ? 'Sending…' : 'Send report'}
          </ThemedText>
        </Pressable>
      </View>
    </ThemedView>
  );
}

const styles = StyleSheet.create({
  box: { borderRadius: Spacing.three, padding: Spacing.three, gap: Spacing.two },
  reasons: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.two },
  chip: {
    borderRadius: Spacing.three,
    paddingHorizontal: Spacing.two,
    paddingVertical: Spacing.one,
  },
  input: { borderWidth: 1, borderRadius: Spacing.two, padding: Spacing.two, minHeight: 72 },
  actions: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    alignItems: 'center',
    gap: Spacing.three,
  },
  send: {
    borderRadius: Spacing.two,
    paddingHorizontal: Spacing.three,
    paddingVertical: Spacing.two,
  },
  disabled: { opacity: 0.4 },
});
