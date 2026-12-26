/**
 * The licences list (the web build's file, and the iOS and Android apps' screen) has every
 * package the app may ship, once each, with its licence (#429). It's written from node_modules
 * after `npm ci`, and the deploy check in CI looks for the file in the web image; these test the
 * parts that decide what's in it.
 */
const {
  isNoticeFile,
  licenceList,
  section,
  shippedPackages,
} = require('../scripts/write-licences');

const LOCK = {
  packages: {
    '': { name: 'nonews', version: '1.0.0', license: 'AGPL-3.0-only' },
    'node_modules/react': { version: '19.3.1', license: 'MIT' },
    'node_modules/jest': { version: '30.5.2', dev: true, license: 'MIT' },
    'node_modules/@babel/core': { version: '7.29.0', license: 'MIT' },
    // The same version again, inside another package: listed once.
    'node_modules/expo/node_modules/@babel/core': { version: '7.29.0', license: 'MIT' },
    // Another version of it is a package of its own.
    'node_modules/metro/node_modules/@babel/core': { version: '7.28.1', license: 'MIT' },
    // An alias: the lockfile names the real package.
    'node_modules/string-width-cjs': { name: 'string-width', version: '4.2.3', license: 'MIT' },
    'node_modules/lightningcss-darwin-arm64': {
      version: '1.30.1',
      optional: true,
      license: 'MPL-2.0',
    },
    'node_modules/no-licence': { version: '0.1.0' },
    'node_modules/local': { resolved: '../local', link: true },
  },
};

const NOTICES = ['LICENSE', 'LICENSE.md', 'licence.txt', 'LICENSE-MIT', 'NOTICE', 'COPYING'];
const OTHER_FILES = ['README.md', 'license.js', 'licenses.json', 'LICENSE.d.ts', 'package.json'];

describe('shippedPackages', () => {
  it('lists the packages that aren’t only for development, each version once, sorted', () => {
    expect(shippedPackages(LOCK)).toEqual([
      expect.objectContaining({ name: '@babel/core', version: '7.28.1', license: 'MIT' }),
      expect.objectContaining({
        name: '@babel/core',
        version: '7.29.0',
        dir: 'node_modules/@babel/core',
      }),
      expect.objectContaining({ name: 'lightningcss-darwin-arm64', license: 'MPL-2.0' }),
      expect.objectContaining({ name: 'no-licence', license: 'not given' }),
      expect.objectContaining({ name: 'react', version: '19.3.1' }),
      expect.objectContaining({ name: 'string-width', dir: 'node_modules/string-width-cjs' }),
    ]);
  });

  it('leaves out a package that isn’t installed', () => {
    const installed = (dir: string) => dir !== 'node_modules/lightningcss-darwin-arm64';
    const names = shippedPackages(LOCK, installed).map((p: { name: string }) => p.name);
    expect(names).not.toContain('lightningcss-darwin-arm64');
    expect(names).toContain('react');
  });
});

describe('isNoticeFile', () => {
  it.each(NOTICES)('takes %s', (name) => expect(isNoticeFile(name)).toBe(true));
  it.each(OTHER_FILES)('skips %s', (name) => expect(isNoticeFile(name)).toBe(false));
});

describe('section', () => {
  const pkg = { name: 'react', version: '19.3.1', license: 'MIT' };

  it('names the package, then gives its licence texts', () => {
    const text = section(pkg, ['MIT License\n\nCopyright (c) Meta\n', 'NOTICE text']);
    expect(text).toContain('\nreact 19.3.1 (MIT)\n');
    expect(text).toContain('Copyright (c) Meta');
    expect(text.indexOf('Copyright (c) Meta')).toBeLessThan(text.indexOf('NOTICE text'));
  });

  it('says so when a package has no licence file', () => {
    expect(section(pkg, [])).toContain('package.json gives its licence as MIT');
  });
});

describe('licenceList', () => {
  const babel = 'MIT License\n\nCopyright (c) 2014-present Sebastian McKenzie';
  const list = licenceList('# Third-party notices\n', [
    { name: '@babel/core', version: '7.29.0', license: 'MIT', dir: 'x', texts: [`${babel}\n`] },
    { name: '@babel/runtime', version: '7.28.4', license: 'MIT', dir: 'y', texts: [babel] },
    { name: 'react', version: '19.3.1', license: 'MIT', dir: 'z', texts: ['React', 'NOTICE'] },
    { name: 'no-licence', version: '0.1.0', license: 'ISC', dir: 'w', texts: [] },
  ]);

  it('keeps the app’s own notices, then each package in order', () => {
    expect(list.notices).toBe('# Third-party notices');
    expect(list.packages.map((p: { name: string }) => p.name)).toEqual([
      '@babel/core',
      '@babel/runtime',
      'react',
      'no-licence',
    ]);
    expect(list.packages[0]).toEqual({
      name: '@babel/core',
      version: '7.29.0',
      license: 'MIT',
      texts: [0],
    });
  });

  it('keeps a text that several packages share once', () => {
    expect(list.texts).toEqual([babel, 'React', 'NOTICE']);
    expect(list.packages.map((p: { texts: number[] }) => p.texts)).toEqual([[0], [0], [1, 2], []]);
  });
});
