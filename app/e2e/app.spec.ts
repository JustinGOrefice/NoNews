import { expect, type Locator, type Page, test } from '@playwright/test';

import { CORRECTION_NOTE, STORIES } from './stories';

// Readers get around by tapping, as the tests do: `expo serve` answers only "/" directly.

// The web stack keeps earlier screens in the page, hidden: look only at what's shown.
const shown = (page: Page, text: string | RegExp) =>
  page.getByText(text, { exact: true }).filter({ visible: true });
const headline = shown;

/** Open a tab from the tab bar. */
const tab = (page: Page, name: string) => page.getByRole('link', { name, exact: true }).click();

/** Open a story from its card in a feed. */
const open = (page: Page, text: string) => headline(page, text).click();

/** Whether `first` appears above `second` on the page. */
async function above(page: Page, first: string, second: string): Promise<boolean> {
  const a = await headline(page, first).boundingBox();
  const b = await headline(page, second).boundingBox();
  return a !== null && b !== null && a.y < b.y;
}

test('a section shows the last three days, then ends', async ({ page }) => {
  await page.goto('/');
  await expect(headline(page, STORIES.farmBill.headline)).toBeVisible();
  await expect(headline(page, STORIES.courtRuling.headline)).toBeVisible();
  await expect(page.getByText('You’re caught up.')).toBeVisible();
  await expect(headline(page, STORIES.waterBill.headline)).toBeHidden(); // five days old

  await page.getByRole('button', { name: 'Show earlier stories' }).click();
  await expect(headline(page, STORIES.waterBill.headline)).toBeVisible();
  await expect(page.getByText('That’s everything in this section.')).toBeVisible();
});

test('following a topic puts its stories first, and says why', async ({ page }) => {
  await page.goto('/');
  await tab(page, 'Deep Dives');
  await expect(headline(page, STORIES.marsRock.headline)).toBeVisible();
  expect(await above(page, STORIES.sleepStudy.headline, STORIES.marsRock.headline)).toBe(true);

  await open(page, STORIES.marsRock.headline);
  await page.getByRole('button', { name: 'Space', exact: true }).click();
  await page.getByRole('button', { name: 'Follow', exact: true }).click();
  await expect(page.getByText('You follow Space: these stories come first.')).toBeVisible();

  await page.goBack();
  await expect(page.getByText('Because you follow Space')).toBeVisible();
  expect(await above(page, STORIES.marsRock.headline, STORIES.sleepStudy.headline)).toBe(true);
});

test('a reader in a state sees the laws it enacts, and only they do', async ({ page }) => {
  await page.goto('/');
  await expect(headline(page, STORIES.farmBill.headline)).toBeVisible();
  await expect(headline(page, STORIES.illinoisLaw.headline)).toBeHidden();

  await page.getByRole('link', { name: 'Choose interests' }).click();
  await page.getByText('United States', { exact: true }).click();
  await page.getByText('Illinois', { exact: true }).click();

  await page.goBack();
  await expect(headline(page, STORIES.illinoisLaw.headline)).toBeVisible();
  await expect(page.getByText('Because you’re in Illinois')).toBeVisible();
  await expect(headline(page, STORIES.chicagoFees.headline)).toBeHidden(); // a city's, not the state's
});

test('a reader in a city also sees what its council passes', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('link', { name: 'Choose interests' }).click();
  await page.getByText('United States', { exact: true }).click();
  await page.getByText('Illinois', { exact: true }).click();
  await shown(page, 'Chicago').click();

  await page.goBack();
  await expect(headline(page, STORIES.chicagoFees.headline)).toBeVisible();
  await expect(page.getByText('Because you’re in Chicago')).toBeVisible();
  await expect(headline(page, STORIES.illinoisLaw.headline)).toBeVisible(); // the state's laws too
});

/**
 * Where each choice sits in the group that holds `chip`, measured from the group, with its size.
 * Measuring from the group leaves out anything above it that may change, like the region
 * suggestion, which goes once a region is picked.
 */
async function choices(chip: Locator) {
  const group = chip.locator('..');
  const origin = (await group.boundingBox())!;
  return Promise.all(
    (await group.locator('[role=checkbox], [role=radio]').all()).map(async (c) => {
      const b = (await c.boundingBox())!;
      return [
        await c.getAttribute('aria-label'),
        b.x - origin.x,
        b.y - origin.y,
        b.width,
        b.height,
      ];
    })
  );
}

test('picking a choice moves no other choice (#357)', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('link', { name: 'Choose interests' }).click();

  // Each tap, then the chip that should be picked after it. The first chip of a group moves the
  // most chips if it grows.
  const taps: [role: 'checkbox' | 'radio', name: string][] = [
    ['checkbox', 'Economy & business'], // Topics: pick
    ['checkbox', 'Economy & business'], // and unpick
    ['checkbox', 'NFL'], // Sports
    ['checkbox', 'NFL'],
    ['radio', 'Quick updates'], // Format
    ['radio', 'No preference'],
    ['radio', 'United Kingdom'], // Your region
    ['radio', 'None'],
  ];
  for (const [role, name] of taps) {
    const chip = page.getByRole(role, { name, exact: true });
    const before = await choices(chip);
    const picked = await chip.isChecked();
    await chip.click();
    await expect(chip).toBeChecked({ checked: role === 'radio' || !picked });
    expect(await choices(chip), `after tapping ${name}`).toEqual(before);
  }
});

test('a section seen before still shows its stories offline, and says how old', async ({
  page,
}) => {
  await page.goto('/');
  await expect(headline(page, STORIES.farmBill.headline)).toBeVisible();

  // The server can't be reached. Routing also turns off the browser's HTTP cache.
  await page.route('**/v1/**', (route) => route.abort());
  await page.reload();
  await expect(headline(page, STORIES.farmBill.headline)).toBeVisible();
  await expect(page.getByText('These stories are from less than a minute ago.')).toBeVisible();

  await open(page, STORIES.farmBill.headline);
  await expect(
    shown(page, 'Showing the copy from your feed; the latest version couldn’t be loaded.')
  ).toBeVisible();
  await expect(shown(page, STORIES.farmBill.headline)).toBeVisible();
});

test('a reader can report a problem with a story', async ({ page }) => {
  await page.goto('/');
  await open(page, STORIES.farmBill.headline);
  await page.getByText('Report a problem with this story').click();
  await page.getByText('It takes a side').click();
  await page.getByPlaceholder(/Details \(optional\)/).fill('Only one senator is quoted.');

  const sent = page.waitForResponse((r) =>
    r.url().endsWith(`/v1/articles/${STORIES.farmBill.id}/reports`)
  );
  await page.getByText('Send report').click();
  expect((await sent).status()).toBe(201);
  await expect(
    page.getByText('Thanks. The NoNews editor reads every report, and corrections are published.')
  ).toBeVisible();
});

test('a story’s controls tell screen readers their state (#383)', async ({ page }) => {
  await page.goto('/');
  await open(page, STORIES.farmBill.headline);

  const why = page.getByRole('button', { name: /Why is this here/ });
  await expect(why).toHaveAttribute('aria-expanded', 'false');
  await why.click();
  await expect(why).toHaveAttribute('aria-expanded', 'true');

  await page.getByText('Report a problem with this story').click();
  const reasons = page.getByRole('radiogroup', { name: 'What’s wrong?' }).getByRole('radio');
  await expect(reasons).toHaveCount(5);
  await expect(reasons.first()).toBeChecked({ checked: false });
  await reasons.first().click();
  await expect(reasons.first()).toBeChecked();
  await expect(page.getByRole('textbox', { name: 'Details about the problem' })).toBeVisible();
});

test('the donate button shows as one, in light mode (#383)', async ({ page }) => {
  await page.goto('/');
  await tab(page, 'About');
  const label = shown(page, 'Donate on Ko-fi');
  await expect(label).toHaveCSS('color', 'rgb(255, 255, 255)');
  await expect(label.locator('..')).toHaveCSS('background-color', 'rgb(37, 99, 235)');
});

test('About links to the source code and the packages’ licences (#429)', async ({ page }) => {
  await page.goto('/');
  await tab(page, 'About');
  const link = (name: string) =>
    page.getByRole('link', { name, exact: true }).filter({ visible: true });
  await expect(link('Source code')).toHaveAttribute(
    'href',
    'https://github.com/JustinGOrefice/NoNews'
  );
  const address = await link('Open-source licences').getAttribute('href');
  expect(address).toMatch(/\/licences\.txt$/);
  const licences = await (await page.request.get(address!)).text();
  expect(licences).toMatch(/^react-native 0\.\d+\.\d+ \(MIT\)$/m);
  expect(licences).toContain('650 Industries'); // the Expo template's notice
});

test('a story is shared with the Web Share API, or else copied', async ({ page }) => {
  // Record what the page hands the browser instead of opening a real share sheet.
  await page.addInitScript(() => {
    const w = window as unknown as { shared: unknown[]; copied: string[] };
    w.shared = [];
    w.copied = [];
    Object.defineProperty(navigator, 'share', {
      configurable: true,
      value: async (data: unknown) => void w.shared.push(data),
    });
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText: async (text: string) => void w.copied.push(text) },
    });
  });
  await page.goto('/');
  await open(page, STORIES.farmBill.headline);
  const share = page.getByRole('button', { name: 'Share this story' }).filter({ visible: true });
  const recorded = () =>
    page.evaluate(() => {
      const w = window as unknown as { shared: unknown[]; copied: string[] };
      return { shared: w.shared, copied: w.copied };
    });

  await share.click();
  const { shared, copied } = await recorded();
  expect(shared).toEqual([
    {
      title: STORIES.farmBill.headline,
      text: `${STORIES.farmBill.headline} (via NoNews)\nHeadline written by AI.`,
      url: expect.stringMatching(/^https?:\/\//),
    },
  ]);
  expect(copied).toEqual([]);

  // A browser without the Web Share API copies the message instead.
  await page.evaluate(() => Object.defineProperty(navigator, 'share', { value: undefined }));
  await share.click();
  await expect(page.getByText('Link copied')).toBeVisible();
  const after = await recorded();
  const link = (shared[0] as { url: string }).url;
  expect(after.copied).toEqual([
    `${STORIES.farmBill.headline} (via NoNews)\nHeadline written by AI. Read the original: ${link}`,
  ]);
});

test('corrections are shown on the story and listed publicly', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByText(/· Corrected/)).toBeVisible();

  await tab(page, 'About');
  await page.getByText('See all corrections').click();
  const entry = page.getByRole('link', { name: new RegExp(STORIES.courtRuling.headline) });
  await expect(entry).toContainText(CORRECTION_NOTE);
  await entry.click();
  await expect(page).toHaveURL(new RegExp(`/article/${STORIES.courtRuling.id}$`));
  await expect(shown(page, CORRECTION_NOTE)).toBeVisible();
  await expect(
    shown(page, 'The Supreme Court upheld the federal wetlands rule, 6-3.')
  ).toBeVisible();
});

test('every tab can be reached on a small phone', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto('/');
  for (const name of ['Good News', 'Deep Dives', 'Sports', 'About', 'Decisions']) {
    await tab(page, name);
    await expect(page).toHaveURL(
      name === 'Decisions' ? /\/$/ : new RegExp(`/${name.toLowerCase().replace(' ', '-')}$`)
    );
  }
});

test('the region suggestion names the browser, not a phone', async ({ page }) => {
  await page.goto('/');
  await expect(shown(page, 'Your browser’s region is the United States.')).toBeVisible();
});

/**
 * Open a screen by its own address. The live site answers every screen's address with the app's
 * page (app/Caddyfile); `expo serve` doesn't, so do it here. End the test with `endVisits`.
 */
async function visit(page: Page, address: string) {
  const html = await (await page.request.get('/')).text();
  await page.route(address, (route) => route.fulfill({ contentType: 'text/html', body: html }));
  // Chromium doesn't let a page made here call a local server, so pass its API calls on.
  await page.route('**/v1/**', async (route) => route.fulfill({ response: await route.fetch() }));
  await page.goto('about:blank');
  await page.goto(address);
}

/** The feed may still be refreshing through route.fetch; ending the test under it is an error
 * outside any test, and fails the run. */
const endVisits = (page: Page) => page.unrouteAll({ behavior: 'ignoreErrors' });

test('a story opened by its address leads back to the sections', async ({ page }) => {
  await page.goto('/');
  await open(page, STORIES.farmBill.headline);
  await expect(page).toHaveURL(/\/article\//);

  await visit(page, page.url());
  await expect(page.getByText('Why it matters').filter({ visible: true })).toBeVisible();
  await expect(page).toHaveTitle(`${STORIES.farmBill.headline} · NoNews`);
  await page.getByRole('link', { name: /back/ }).click();
  await expect(headline(page, STORIES.courtRuling.headline)).toBeVisible();
  await expect(page).toHaveTitle('NoNews');
  await endVisits(page);
});

test('each page names itself in the browser, and again on the way back (#384)', async ({
  page,
}) => {
  await page.goto('/');
  await expect(page).toHaveTitle('NoNews');
  await tab(page, 'Sports');
  await expect(page).toHaveTitle('Sports · NoNews');

  await tab(page, 'About');
  await expect(page).toHaveTitle('About · NoNews');
  const screens = [
    ['Your interests', 'Your interests · NoNews'],
    [/^Saved stories/, 'Saved stories · NoNews'],
    ['See all corrections', 'Corrections · NoNews'],
  ] as const;
  for (const [link, title] of screens) {
    await shown(page, link).click();
    await expect(page).toHaveTitle(title);
    await page.goBack();
    await expect(page).toHaveTitle('About · NoNews');
  }

  await tab(page, 'Deep Dives');
  await expect(page).toHaveTitle('Deep Dives · NoNews');
  await open(page, STORIES.marsRock.headline);
  await expect(page).toHaveTitle(`${STORIES.marsRock.headline} · NoNews`);
  await page.goBack();
  await expect(page).toHaveTitle('Deep Dives · NoNews');

  // A section opened by its address, as from a bookmark.
  await visit(page, '/sports');
  await expect(page).toHaveTitle('Sports · NoNews');
  await tab(page, 'Decisions');
  await expect(page).toHaveTitle('NoNews');
  await endVisits(page);
});

/** The titles in the browser's own history, by path, and the one it's at. Playwright's page title
 * is document.title, which can be right while the browser shows another page's. */
async function browserTitles(page: Page) {
  const cdp = await page.context().newCDPSession(page);
  const { currentIndex, entries } = await cdp.send('Page.getNavigationHistory');
  await cdp.detach();
  const visited = entries.filter((e) => e.url.startsWith('http'));
  return {
    now: entries[currentIndex].title,
    pages: visited.map((e) => [new URL(e.url).pathname.replace(/^(.article).*/, '$1'), e.title]),
  };
}

test('the browser’s tab and history name each page by its own title (#384)', async ({ page }) => {
  const story = `${STORIES.marsRock.headline} · NoNews`;
  const visited = [
    ['/', 'NoNews'], // and then one tab at a time: a tab takes the place of the one before
    ['/deep-dives', 'Deep Dives · NoNews'],
    ['/article', story],
  ];
  // Moving back takes some browsers a while. Always, here: a title set before the browser gets
  // there renames the page being left, and that failed only now and then.
  await page.addInitScript(() => {
    const go = history.go.bind(history);
    history.go = (delta) => void setTimeout(go, 50, delta);
  });
  await page.goto('/');
  await expect(page).toHaveTitle('NoNews');
  await tab(page, 'Sports');
  await expect.poll(async () => (await browserTitles(page)).now).toBe('Sports · NoNews');
  await tab(page, 'Deep Dives');
  await open(page, STORIES.marsRock.headline);
  await expect.poll(() => browserTitles(page)).toEqual({ now: story, pages: visited });

  // The app's own back arrow, then the browser's Back and Forward.
  await page.getByRole('link', { name: /back/ }).click();
  const deepDives = { now: 'Deep Dives · NoNews', pages: visited };
  await expect.poll(() => browserTitles(page)).toEqual(deepDives);
  await page.goBack();
  await expect.poll(() => browserTitles(page)).toEqual({ now: 'NoNews', pages: visited });
  await page.goForward();
  await expect.poll(() => browserTitles(page)).toEqual(deepDives);
});

// Expo's generated list of the app's routes is one of them: it's switched off (app.json).
for (const address of ['/nope', '/article/one/two', '/_sitemap']) {
  test(`${address} is no page, and leads to Decisions (#384)`, async ({ page }) => {
    await visit(page, address);
    await expect(shown(page, 'Page not found')).toBeVisible();
    await expect(page).toHaveTitle('Page not found · NoNews');

    await page.getByRole('link', { name: 'Go to Decisions' }).click();
    await expect(headline(page, STORIES.farmBill.headline)).toBeVisible();
    await expect(page).toHaveURL(/:\d+\/$/);
    await expect(page).toHaveTitle('NoNews');
    await endVisits(page);
  });
}
