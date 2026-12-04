const ENV = { ...process.env };

function load(env: Record<string, string | undefined>) {
  for (const [name, value] of Object.entries(env)) {
    if (value === undefined) delete process.env[name];
    else process.env[name] = value;
  }
  let mod!: typeof import('./support');
  jest.isolateModules(() => {
    mod = require('./support');
  });
  return mod;
}

afterEach(() => {
  process.env = { ...ENV };
});

// EXPO_OS is filled in when the app is built ("ios" under Jest), so the web case isn't tested here.
describe('the donate button', () => {
  it('links to the default page, and stays off on phones unless turned on', () => {
    const m = load({ EXPO_PUBLIC_DONATE_URL: undefined, EXPO_PUBLIC_DONATE_ON_NATIVE: undefined });
    expect(m.DONATE_URL).toBe('https://ko-fi.com/justino93266');
    expect(m.SHOW_DONATE).toBe(false);
    expect(load({ EXPO_PUBLIC_DONATE_ON_NATIVE: 'true' }).SHOW_DONATE).toBe(true);
  });

  it('hides when the URL is empty or not https', () => {
    for (const url of ['', 'http://example.org']) {
      const m = load({ EXPO_PUBLIC_DONATE_URL: url, EXPO_PUBLIC_DONATE_ON_NATIVE: 'true' });
      expect(m.DONATE_URL).toBeNull();
      expect(m.SHOW_DONATE).toBe(false);
    }
  });
});
