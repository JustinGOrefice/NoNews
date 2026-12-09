/** Links out of the app (#170): the in-app browser takes only web pages. */
import { openBrowserAsync } from 'expo-web-browser';
import { Alert, Linking } from 'react-native';

import { openExternal } from '@/components/external-link';

jest.mock('expo-web-browser', () => ({
  openBrowserAsync: jest.fn(async () => ({ type: 'opened' })),
  WebBrowserPresentationStyle: { AUTOMATIC: 'automatic' },
}));

const browser = openBrowserAsync as jest.Mock;
let openURL: jest.SpyInstance;
let alert: jest.SpyInstance;

beforeEach(() => {
  browser.mockClear();
  openURL = jest.spyOn(Linking, 'openURL').mockResolvedValue(undefined);
  alert = jest.spyOn(Alert, 'alert').mockImplementation(() => {});
});
afterEach(() => jest.restoreAllMocks());

it('opens web pages in the in-app browser', async () => {
  await openExternal('https://www.npr.org');
  expect(browser).toHaveBeenCalledWith('https://www.npr.org', expect.anything());
  expect(openURL).not.toHaveBeenCalled();
});

it('hands an email address to the mail app, not the browser, which would refuse it', async () => {
  await openExternal('mailto:editor@example.org');
  expect(openURL).toHaveBeenCalledWith('mailto:editor@example.org');
  expect(browser).not.toHaveBeenCalled();
  expect(alert).not.toHaveBeenCalled();
});

it('shows the address when nothing can open it', async () => {
  openURL.mockRejectedValue(new Error('no mail app'));
  await openExternal('mailto:editor@example.org');
  expect(alert).toHaveBeenCalledWith('Couldn’t open the link', 'editor@example.org');
  browser.mockRejectedValueOnce(new Error('WebBrowserInvalidURLException'));
  await openExternal('https://www.npr.org');
  expect(alert).toHaveBeenLastCalledWith('Couldn’t open the link', 'https://www.npr.org');
});
