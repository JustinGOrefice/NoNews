/**
 * #421: the weekly check-in's switch on the About screen, and why it starts off for a reader in
 * the UK or the EU.
 */
import { fireEvent, render, screen } from '@testing-library/react-native';

import { CheckinSettings } from '@/components/checkin-settings';

let mockState = { on: false, chosen: false };
const mockSet = jest.fn<Promise<void>, [boolean]>(async () => {});

jest.mock('@/lib/checkin', () => ({
  setCheckins: (on: boolean) => mockSet(on),
  useCheckins: () => mockState,
}));

afterEach(() => {
  mockSet.mockClear();
  mockState = { on: false, chosen: false };
});

it('says why it starts off, and turns it on', async () => {
  await render(<CheckinSettings />);
  expect(screen.getByLabelText('Weekly check-in').props.accessibilityRole).toBe('radiogroup');
  expect(screen.getByRole('radio', { name: 'Off', checked: true })).toBeTruthy();
  expect(screen.getByText('It starts off for readers in the UK and the EU.')).toBeTruthy();
  await fireEvent.press(screen.getByText('On'));
  expect(mockSet).toHaveBeenCalledWith(true);
});

it('says nothing about the default once the reader has chosen', async () => {
  mockState = { on: false, chosen: true };
  await render(<CheckinSettings />);
  expect(screen.queryByText(/starts off/)).toBeNull();
});

it('says what is sent while it is on', async () => {
  mockState = { on: true, chosen: false };
  await render(<CheckinSettings />);
  expect(screen.getByRole('radio', { name: 'On', checked: true })).toBeTruthy();
  expect(screen.getByText(/Nothing about you is sent/)).toBeTruthy();
});

it('says when the change failed', async () => {
  mockSet.mockRejectedValueOnce(new Error('storage unavailable'));
  await render(<CheckinSettings />);
  await fireEvent.press(screen.getByText('On'));
  expect(await screen.findByText('Couldn’t change the check-in. Please try again.')).toBeTruthy();
});
