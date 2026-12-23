/**
 * Links and buttons can be read in both modes (#383): WCAG AA asks for 4.5:1 for small text.
 */
import { render, screen } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import { SupportCard } from '@/components/support-card';
import { ThemedText } from '@/components/themed-text';
import { Colors, type ThemeColor } from '@/constants/theme';

let mockScheme: 'light' | 'dark' = 'light';
jest.mock('@/hooks/use-color-scheme', () => ({ useColorScheme: () => mockScheme }));
jest.mock('expo-router', () => ({
  Link: ({ children }: { children: React.ReactNode }) => children,
}));
jest.mock('@/lib/support', () => ({ SHOW_DONATE: true, DONATE_URL: 'https://example.org' }));

const SCHEMES = ['light', 'dark'] as const;
const AA = 4.5;

/** WCAG 2's relative luminance of "#rrggbb". */
function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: string, b: string): number {
  const [dark, light] = [luminance(a), luminance(b)].sort((x, y) => x - y);
  return (light + 0.05) / (dark + 0.05);
}

it('measures contrast as WCAG does', () => {
  expect(contrast('#000000', '#ffffff')).toBeCloseTo(21);
  expect(contrast('#3c87f7', '#ffffff')).toBeCloseTo(3.5, 1); // the old link blue, in light mode
});

describe.each(SCHEMES)('in %s mode', (scheme) => {
  beforeEach(() => (mockScheme = scheme));
  const theme = Colors[scheme];
  const color = (text: string) => StyleSheet.flatten(screen.getByText(text).props.style).color;

  it.each<[ThemeColor, ThemeColor]>([
    ['link', 'background'],
    ['link', 'backgroundElement'],
    ['onAccent', 'accent'],
  ])('%s can be read on %s', (text, background) => {
    expect(contrast(theme[text], theme[background])).toBeGreaterThanOrEqual(AA);
  });

  it('a link has the theme’s link color, unless it’s given another', async () => {
    await render(
      <>
        <ThemedText type="linkPrimary">Link</ThemedText>
        <ThemedText type="linkPrimary" themeColor="textSecondary">
          Quiet
        </ThemedText>
        <ThemedText type="linkPrimary" style={{ color: '#123456' }}>
          Styled
        </ThemedText>
      </>
    );
    expect(color('Link')).toBe(theme.link);
    expect(color('Quiet')).toBe(theme.textSecondary);
    expect(color('Styled')).toBe('#123456');
  });

  // Its background is checked in the browser (e2e/app.spec.ts): the Link mocked here isn't the one
  // that dropped it.
  it('the support button’s text has the color that goes on the accent', async () => {
    await render(<SupportCard />);
    expect(color('Donate on Ko-fi')).toBe(theme.onAccent);
  });
});
