/**
 * The daily digest setting tells the reader when a change failed, and while developing, says why
 * (#138): the message alone hid an error from Expo Go that took a temporary log to find.
 */
import { fireEvent, render, screen } from '@testing-library/react-native';

import { DigestSettings } from '@/components/digest-settings';

const mockFailure = new Error(
  "Call to function 'ExpoNotificationChannelManager.setNotificationChannelAsync' has been rejected."
);

jest.mock('@/lib/digest', () => ({
  DIGEST_TIMES: [{ hour: 8, minute: 0 }],
  formatTime: () => '8:00 AM',
  sameTime: () => false,
  setDigest: jest.fn(async () => {
    throw mockFailure;
  }),
  turnOffDigest: jest.fn(async () => {}),
  useDigestTime: () => null,
}));

afterEach(() => jest.restoreAllMocks());

it('says the change failed, and in development logs why', async () => {
  const warn = jest.spyOn(console, 'warn').mockImplementation(() => {});
  await render(<DigestSettings />);
  await fireEvent.press(screen.getByText('8:00 AM'));
  expect(await screen.findByText('Couldn’t change the reminder. Please try again.')).toBeTruthy();
  expect(warn).toHaveBeenCalledWith('Daily digest:', mockFailure);
});
