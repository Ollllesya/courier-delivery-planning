import { mkdirSync, rmSync } from 'node:fs';
import { chromium } from '@playwright/test';

const BASE_URL = process.env.LAYOUT_BASE_URL ?? 'http://localhost:5173';
const IS_MOCK = process.env.LAYOUT_MODE === 'mock';
const WIDTHS = [1024, 1280, 1440, 1920];
const HEIGHT = 800;
const OUT_DIR = new URL('../.layout-screens/', import.meta.url).pathname;

rmSync(OUT_DIR, { recursive: true, force: true });
mkdirSync(OUT_DIR, { recursive: true });

const problems = [];

function collectOverflow() {
  const result = [];
  const describe = (el) =>
    `${el.tagName.toLowerCase()}${el.className && typeof el.className === 'string' ? '.' + el.className.split(' ')[0] : ''} «${(el.textContent || '').trim().slice(0, 40)}»`;
  for (const el of document.querySelectorAll('body *')) {
    const style = getComputedStyle(el);
    if (style.display === 'none' || style.visibility === 'hidden') continue;
    if (el.closest('.visually-hidden')) continue;
    if (el.scrollWidth <= el.clientWidth + 1) continue;
    if (['auto', 'scroll'].includes(style.overflowX)) continue;
    if (style.textOverflow === 'ellipsis') continue;
    if (el.clientWidth === 0) continue;
    result.push(`${describe(el)}: scrollWidth ${el.scrollWidth} > clientWidth ${el.clientWidth}`);
  }
  for (const el of document.querySelectorAll(
    '[class*="toolbar"] input, [class*="toolbar"] select, [class*="actions"] > button',
  )) {
    const h = Math.round(el.getBoundingClientRect().height);
    if (h !== 46 && h !== 36) result.push(`висота ${h} px: ${describe(el)}`);
  }
  for (const el of document.querySelectorAll('body *')) {
    const rect = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    if (rect.width === 0 || style.position === 'fixed' || el.closest('[role="dialog"]')) continue;
    if (el.closest('[class*="scroll"]')) continue;
    if (rect.right > window.innerWidth + 1 && !el.closest('.visually-hidden'))
      result.push(`виходить за праву межу вікна (${Math.round(rect.right)}): ${describe(el)}`);
  }
  return result;
}

async function inspect(page, name, width) {
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${OUT_DIR}${name}-${width}.png`, fullPage: true });
  const pageOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth,
  );
  if (pageOverflow) problems.push(`[${name} @${width}] горизонтальний скрол сторінки`);
  for (const line of new Set(await page.evaluate(collectOverflow)))
    problems.push(`[${name} @${width}] ${line}`);
}

async function openDialog(page, buttonName) {
  await page.getByRole('button', { name: buttonName, exact: false }).first().click();
  await page.getByRole('dialog').waitFor();
}

async function closeDialog(page) {
  await page.keyboard.press('Escape');
  await page.getByRole('dialog').waitFor({ state: 'hidden' }).catch(() => {});
}

const browser = await chromium.launch({ channel: process.env.LAYOUT_BROWSER_CHANNEL });
try {
  for (const width of WIDTHS) {
    const context = await browser.newContext({ viewport: { width, height: HEIGHT } });
    const page = await context.newPage();
    page.on('pageerror', (error) => problems.push(`[@${width}] помилка сторінки: ${error.message}`));

    await page.goto(`${BASE_URL}/login`);
    await page.getByLabel('Логін').waitFor();
    await inspect(page, 'login', width);
    await page.getByLabel('Логін').focus();
    await inspect(page, 'login-focus-login', width);
    await page.getByLabel('Пароль', { exact: true }).focus();
    await inspect(page, 'login-focus-password', width);
    await page.getByLabel('Логін').fill('dispatcher');
    await page.getByLabel('Пароль', { exact: true }).fill('dispatcher123');
    await page.getByRole('button', { name: 'Увійти' }).click();
    await page.getByRole('navigation', { name: /./ }).first().waitFor();

    await page.goto(`${BASE_URL}/parcels`);
    await page.getByRole('table').waitFor();
    await inspect(page, 'parcels', width);
    await openDialog(page, 'Імпорт з Excel');
    await inspect(page, 'parcels-import', width);
    await closeDialog(page);
    await openDialog(page, 'Додати посилку');
    await inspect(page, 'parcels-add', width);
    await closeDialog(page);

    await page.goto(`${BASE_URL}/couriers`);
    await page.getByRole('table').first().waitFor();
    await inspect(page, 'couriers', width);
    await openDialog(page, 'Додати кур’єра');
    await inspect(page, 'couriers-add', width);
    await closeDialog(page);
    await openDialog(page, 'Редагувати');
    await inspect(page, 'couriers-types-edit', width);
    await closeDialog(page);
    if (IS_MOCK) {
      await openDialog(page, 'Додати кур’єра');
      await page.getByLabel(/ПІБ|Повне ім/).fill('Тест Тестович Дуже-Довге-Прізвище');
      await page.getByLabel('Телефон').fill('+380991112233');
      await page.getByRole('dialog').getByRole('button', { name: /Додати|Зберегти/ }).click();
      await page.getByRole('dialog').waitFor();
      await inspect(page, 'couriers-credentials', width);
      await closeDialog(page);
    }

    await page.goto(`${BASE_URL}/plan`);
    await page.waitForTimeout(800);
    await inspect(page, 'plan', width);
    if (await page.getByRole('button', { name: 'Експорт' }).count()) {
      await page.getByRole('button', { name: 'Експорт' }).click();
      await inspect(page, 'plan-export-menu', width);
      await page.keyboard.press('Escape');
    }

    await page.goto(`${BASE_URL}/plan/print`);
    await page.waitForTimeout(800);
    await inspect(page, 'plan-print', width);

    await context.close();
  }
} finally {
  await browser.close();
}

if (problems.length > 0) {
  console.log(`Знайдено проблем верстки: ${problems.length}`);
  for (const line of problems) console.log(` - ${line}`);
  process.exitCode = 1;
} else {
  console.log('Проблем верстки не знайдено.');
}
console.log(`Знімки: ${OUT_DIR}`);
