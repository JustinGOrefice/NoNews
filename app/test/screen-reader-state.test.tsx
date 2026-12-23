/**
 * A story page's controls tell screen readers what they are and their state (#383).
 */
import { fireEvent, render, screen } from '@testing-library/react-native';

import { ReportProblem } from '@/components/report-problem';
import { WhyHere } from '@/components/why-here';

import { article } from './article';

jest.mock('expo-router', () => ({
  Link: ({ children }: { children: React.ReactNode }) => children,
}));
jest.mock('expo-web-browser', () => ({
  openBrowserAsync: jest.fn(),
  WebBrowserPresentationStyle: { AUTOMATIC: 'automatic' },
}));

it('“Why is this here?” says whether it’s open', async () => {
  await render(<WhyHere article={article('a1')} />);
  const name = /Why is this here/;
  await fireEvent.press(screen.getByRole('button', { name, expanded: false }));
  expect(screen.getByRole('button', { name, expanded: true })).toBeTruthy();
});

it('a report’s reasons are a group of radio buttons, and its note has a label', async () => {
  await render(<ReportProblem articleId="a1" />);
  await fireEvent.press(screen.getByText('Report a problem with this story'));

  expect(screen.getByLabelText('What’s wrong?').props.accessibilityRole).toBe('radiogroup');
  const slanted = 'It takes a side';
  await fireEvent.press(screen.getByRole('radio', { name: slanted, checked: false }));
  expect(screen.getByRole('radio', { name: slanted, checked: true })).toBeTruthy();
  expect(screen.getAllByRole('radio', { checked: false })).toHaveLength(4);

  expect(screen.getByLabelText('Details about the problem')).toBeTruthy();
});
