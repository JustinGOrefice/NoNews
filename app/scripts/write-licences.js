#!/usr/bin/env node
// Writes the licences of the packages the app is built from into the web build, which serves
// them at /licences.txt for About to link to (#429). MIT, BSD and ISC ask for their notice in
// every copy, Apache-2.0 for its NOTICE file too, and the web build is a copy.
//
// Run it after `npm ci`: the texts come from node_modules, and no package is added to read them.
// package-lock.json says which packages only the development tools need ("dev": true) and each
// one's licence id. Every other installed package is listed. That includes the build tools the
// expo package depends on (Metro, Babel), so the list is longer than what the build holds,
// never shorter.
//
//   node scripts/write-licences.js [file]    (default: public/licences.txt, not committed)
//
// Expo copies public/ into the web build (app/Dockerfile and the e2e tests run this first).
// The app's own third-party notices, THIRD_PARTY_NOTICES.md, come first in the file.
const fs = require('node:fs');
const path = require('node:path');

const app = path.resolve(__dirname, '..');
const SOURCE = 'https://github.com/JustinGOrefice/NoNews';
const RULE = '='.repeat(80);
const NODE_MODULES = 'node_modules/';
// LICENSE, LICENCE.md, license.txt, LICENSE-MIT, NOTICE, COPYING: not license.js or a folder.
const NOTICE = /^(licen[cs]es?|copying|notice)([-_.][\w.-]*)?$/i;
const CODE = /\.(c?js|mjs|ts|json|map)$/i;

/**
 * The packages in a lockfile that aren't only for development, each name and version once,
 * sorted. `installed(dir)` says whether a package's folder is there: an optional package for
 * another system (lightningcss-darwin-arm64 on Linux) is in the lockfile but not installed.
 */
function shippedPackages(lock, installed = () => true) {
  const found = new Map();
  for (const [dir, entry] of Object.entries(lock.packages ?? {})) {
    if (!dir.includes(NODE_MODULES) || entry.dev || entry.link || !installed(dir)) continue;
    // An alias ("string-width-cjs") names the real package in `name`.
    const name = entry.name ?? dir.slice(dir.lastIndexOf(NODE_MODULES) + NODE_MODULES.length);
    const key = `${name}@${entry.version}`;
    if (!found.has(key)) {
      found.set(key, { name, version: entry.version, license: entry.license ?? 'not given', dir });
    }
  }
  const order = (a, b) => (a < b ? -1 : Number(a > b));
  return [...found.values()].sort((a, b) => order(a.name, b.name) || order(a.version, b.version));
}

/** Whether a file in a package holds its licence or a notice. */
function isNoticeFile(fileName) {
  return NOTICE.test(fileName) && !CODE.test(fileName);
}

/** One package's part of the file: its name, version and licence id, then its licence texts. */
function section(pkg, texts) {
  const body =
    texts.length > 0
      ? texts.map((text) => text.trim()).join(`\n\n${'-'.repeat(40)}\n\n`)
      : `The package has no licence file. Its package.json gives its licence as ${pkg.license}.`;
  return `${RULE}\n${pkg.name} ${pkg.version} (${pkg.license})\n${RULE}\n\n${body}\n`;
}

/** The start of the file. */
function header(count) {
  return [
    'Open-source licences in NoNews',
    '',
    'NoNews is free software, licensed under the GNU Affero General Public License, version 3',
    `only (AGPL-3.0-only). Its source code: ${SOURCE}`,
    '',
    `The app is built on ${count} open-source packages, listed below after the notices of the`,
    'code kept in its own files. Each package gives its name, version and licence, then the',
    'licence and notice files it comes with. The list counts every package the app installs',
    'that is not only a development tool, so it includes build tools that are not in the app.',
    '',
  ].join('\n');
}

/** The texts of a package's licence and notice files, in name order. */
function readNotices(dir) {
  const folder = path.join(app, dir);
  return fs
    .readdirSync(folder)
    .filter(isNoticeFile)
    .sort()
    .map((fileName) => path.join(folder, fileName))
    .filter((file) => fs.statSync(file).isFile())
    .map((file) => fs.readFileSync(file, 'utf8'));
}

function main(output) {
  const lock = JSON.parse(fs.readFileSync(path.join(app, 'package-lock.json'), 'utf8'));
  const packages = shippedPackages(lock, (dir) =>
    fs.existsSync(path.join(app, dir, 'package.json'))
  );
  if (packages.length === 0) {
    console.error('No packages are installed: run `npm ci` first.');
    process.exit(1);
  }
  const own = fs.readFileSync(path.join(app, 'THIRD_PARTY_NOTICES.md'), 'utf8');
  const parts = [
    header(packages.length),
    own,
    ...packages.map((pkg) => section(pkg, readNotices(pkg.dir))),
  ];
  fs.mkdirSync(path.dirname(output), { recursive: true });
  fs.writeFileSync(output, parts.join('\n'));
  process.stdout.write(
    `Wrote the licences of ${packages.length} packages to ${path.relative(app, output)}.\n`
  );
}

if (require.main === module) {
  main(path.resolve(app, process.argv[2] ?? 'public/licences.txt'));
}

module.exports = { isNoticeFile, section, shippedPackages };
