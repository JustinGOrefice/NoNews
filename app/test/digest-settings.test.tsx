/**
 * The daily digest setting tells the reader when a change failed, and while developing, says why
 * (#138): the message alone hid an error from Expo Go that took a temporary log to find.
 */
import { fireEvent, render, screen } from '@testing-library/react-native';

import { DigestSettings } from '@/components/digest-settings';

const mockFailure = new Error(
  "Call to function 'ExpoNotificationChannelManager.setNotificationChannelAsync' has been rejected."
);

let mockTime: { hour: number; minute: number } | null = null;
let mockStatus = 'ok';

jest.mock('@/lib/digest', () => ({
  checkDigest: jest.fn(async () => mockStatus),
  DIGEST_TIMES: [{ hour: 8, minute: 0 }],
  formatTime: () => '8:00 AM',
  sameTime: () => false,
  setDigest: jest.fn(async () => {
    throw mockFailure;
  }),
  turnOffDigest: jest.fn(async () => {}),
  useDigestTime: () => mockTime,
}));

afterEach(() => jest.restoreAllMocks());

it('tells screen readers which time is picked, as one of a group (#383)', async () => {
  await render(<DigestSettings />);
  expect(screen.getByLabelText('Daily digest').props.accessibilityRole).toBe('radiogroup');
  expect(screen.getByRole('radio', { name: 'Off', checked: true })).toBeTruthy();
  expect(screen.getByRole('radio', { name: '8:00 AM', checked: false })).toBeTruthy();
});

it('says the change failed, and in development logs why', async () => {
  const warn = jest.spyOn(console, 'warn').mockImplementation(() => {});
  await render(<DigestSettings />);
  await fireEvent.press(screen.getByText('8:00 AM'));
  expect(await screen.findByText('Couldn’t change the reminder. Please try again.')).toBeTruthy();
  expect(warn).toHaveBeenCalledWith('Daily digest:', mockFailure);
});

it('says a set reminder won’t arrive while notifications are off for NoNews (#189)', async () => {
  mockTime = { hour: 8, minute: 0 };
  mockStatus = 'blocked';
  await render(<DigestSettings />);
  expect(
    await screen.findByText(
      /Notifications are turned off for NoNews, so this reminder won’t arrive/
    )
  ).toBeTruthy();
  mockTime = null;
  mockStatus = 'ok';
});
