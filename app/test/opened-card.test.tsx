/**
 * A story the reader has opened stays on its card, in the same place, more quietly: its headline
 * in the secondary color and "Read" after the date (#257).
 */
import { act, render, screen } from '@testing-library/react-native';

import { ArticleCard } from '@/components/article-card';
import { Colors } from '@/constants/theme';
import { markOpened } from '@/lib/opened';

import { article } from './article';

jest.mock('expo-router', () => ({
  Link: ({ children }: { children: React.ReactNode }) => children,
}));

it('shows a story as read once it has been opened', async () => {
  await render(<ArticleCard article={article('c1', { headline: 'Council adopts budget' })} />);
  await act(async () => {});
  expect(screen.queryByText(/· Read$/)).toBeNull();
  expect(screen.getByText('Council adopts budget')).toHaveStyle({ color: Colors.light.text });

  await act(() => markOpened('c1'));
  expect(screen.getByText(/· Read$/)).toBeTruthy();
  expect(screen.getByText('Council adopts budget')).toHaveStyle({
    color: Colors.light.textSecondary,
  });
});
