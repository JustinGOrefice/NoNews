import { expect, type Page, test } from '@playwright/test';

import { CORRECTION_NOTE, STORIES } from './stories';

/** Whether `first` appears above `second` on the page. */
async function above(page: Page, first: string, second: string): Promise<boolean> {
  const a = await page.getByText(first, { exact: true }).boundingBox();
  const b = await page.getByText(second, { exact: true }).boundingBox();
  return a !== null && b !== null && a.y < b.y;
}

test('a section shows the last three days, then ends', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByText(STORIES.farmBill.headline)).toBeVisible();
  await expect(page.getByText(STORIES.courtRuling.headline)).toBeVisible();
  await expect(page.getByText('You’re caught up.')).toBeVisible();
  await expect(page.getByText(STORIES.waterBill.headline)).toBeHidden(); // five days old

  await page.getByText('Show earlier stories').click();
  await expect(page.getByText(STORIES.waterBill.headline)).toBeVisible();
  await expect(page.getByText('That’s everything in this section.')).toBeVisible();
});

test('following a topic puts its stories first, and says why', async ({ page }) => {
  await page.goto('/deep-dives');
  await expect(page.getByText(STORIES.marsRock.headline)).toBeVisible();
  expect(await above(page, STORIES.sleepStudy.headline, STORIES.marsRock.headline)).toBe(true);

  await page.getByText(STORIES.marsRock.headline).click();
  await page.getByRole('button', { name: 'Space' }).click();
  await page.getByRole('button', { name: 'Follow', exact: true }).click();
  await expect(page.getByText('You follow Space: these stories come first.')).toBeVisible();

  await page.goto('/deep-dives');
  await expect(page.getByText('Because you follow Space')).toBeVisible();
  expect(await above(page, STORIES.marsRock.headline, STORIES.sleepStudy.headline)).toBe(true);
});

test('a reader in a state sees the laws it enacts, and only they do', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByText(STORIES.farmBill.headline)).toBeVisible();
  await expect(page.getByText(STORIES.ohioLaw.headline)).toBeHidden();

  await page.goto('/interests');
  await page.getByText('United States', { exact: true }).click();
  await page.getByText('Ohio', { exact: true }).click();

  await page.goto('/');
  await expect(page.getByText(STORIES.ohioLaw.headline)).toBeVisible();
  await expect(page.getByText('Because you’re in Ohio')).toBeVisible();
});

test('a reader can report a problem with a story', async ({ page }) => {
  await page.goto(`/article/${STORIES.farmBill.id}`);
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

test('corrections are shown on the story and listed publicly', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByText(/· Corrected/)).toBeVisible();

  await page.goto('/corrections');
  await page.getByText(STORIES.courtRuling.headline).click();
  await expect(page).toHaveURL(new RegExp(`/article/${STORIES.courtRuling.id}$`));
  await expect(page.getByText(CORRECTION_NOTE)).toBeVisible();
  await expect(
    page.getByText('The Supreme Court upheld the federal wetlands rule, 6-3.')
  ).toBeVisible();
});
