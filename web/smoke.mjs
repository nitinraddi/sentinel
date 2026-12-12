import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer } from 'node:net';
import { resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from 'playwright-core';

const root = process.env.SENTINEL_PROJECT_ROOT || fileURLToPath(new URL('../', import.meta.url));
const port = await new Promise((resolve, reject) => {
  const socket = createServer().on('error', reject);
  socket.listen(0, '127.0.0.1', () => {
    const number = socket.address().port;
    socket.close((error) => error ? reject(error) : resolve(number));
  });
});
const base = `http://127.0.0.1:${port}`;
const server = spawn(process.env.SENTINEL_PYTHON || 'python', ['-m', 'sentinel.cli', 'demo', '--port', String(port)], {
  cwd: root, stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true,
});
let log = '';
server.stdout.on('data', (data) => { log += data; });
server.stderr.on('data', (data) => { log += data; });
server.on('error', (error) => { log += String(error); });

async function waitForServer() {
  for (let attempt = 0; attempt < 150; attempt++) {
    try {
      if ((await fetch(`${base}/api/circuits`)).ok) return;
    } catch {
      if (server.exitCode !== null) break;
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error(`The local demo did not start.\n${log}`);
}

let browser;
try {
  await waitForServer();
  browser = await chromium.launch({ channel: process.env.SENTINEL_BROWSER || 'msedge', headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 980 } });
  const external = [];
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.route('**/*', (route) => {
    const url = route.request().url();
    if (url.startsWith(`${base}/`) || url.startsWith('file:')) return route.continue();
    external.push(url);
    return route.abort();
  });

  await page.goto(base);
  await page.getByRole('heading', { name: 'Shortlisted subgraph' }).waitFor();
  await page.getByText('all-zero-inputs', { exact: true }).waitFor();
  await page.getByRole('link', { name: 'Vector evidence', exact: true }).click();
  assert.equal(new URL(page.url()).hash, '#evidence-title');
  await page.getByRole('button', { name: '11', exact: true }).click();
  await page.getByRole('heading', {name: /Region .*net 11/}).waitFor();
  assert.match(await page.getByText('Net 11', { exact: true }).textContent(), /11/);
  if (process.env.SENTINEL_TEST_SCREENSHOT) {
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({ path: process.env.SENTINEL_TEST_SCREENSHOT });
  }
  await page.getByLabel('Circuit', { exact: true }).selectOption('c7552');
  await page.getByRole('status').filter({ hasText: 'Showing c7552' }).waitFor();
  await page.getByText('No saved verification suite for this circuit.').waitFor();
  await page.route(`${base}/api/analyse`, (route) => route.abort());
  await page.getByLabel('Mode', { exact: true }).selectOption('cached');
  await page.getByText(/Recorded /).waitFor();
  await page.getByLabel('Circuit', { exact: true }).selectOption('c17');
  await page.getByText('all-zero-inputs', { exact: true }).waitFor();
  await page.getByRole('button', { name: 'Results', exact: true }).click();
  await page.getByRole('heading', { name: 'Held-out clean alarms' }).waitFor();
  await page.getByRole('heading', { name: 'Scalability', exact: true }).waitFor();
  await page.getByRole('heading', { name: 'Power and timing comparison' }).waitFor();
  if (process.env.SENTINEL_EXPECT_EXTERNAL) {
    await page.getByRole('heading', { name: 'Independent gate-level detection' }).waitFor();
    await page.getByRole('columnheader', { name: 'Average precision', exact: true }).waitFor();
  }
  await page.waitForFunction(() => {
    const figures = Array.from(document.querySelectorAll('figure img'));
    return figures.length === 2 && figures.every((image) => image.complete && image.naturalWidth > 0);
  });
  await page.getByRole('button', { name: 'Work', exact: true }).click();
  await page.getByRole('button', { name: /Scope & limitations/ }).click();
  await page.getByRole('heading', { name: 'Limitations', exact: true }).waitFor();

  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole('button', { name: 'Work', exact: true }).click();
  await page.getByRole('heading', { name: 'Shortlisted subgraph' }).waitFor();
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
  const dock = await page.getByRole('navigation', { name: 'Review views' }).boundingBox();
  assert(dock && dock.y >= 0 && dock.y + dock.height <= 844);
  if (process.env.SENTINEL_MOBILE_SCREENSHOT) {
    await page.screenshot({ path: process.env.SENTINEL_MOBILE_SCREENSHOT });
  }

  await page.setViewportSize({ width: 320, height: 720 });
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
  await page.goto(base);
  await page.getByText(/Live analysis unavailable. Showing a saved review/).waitFor();
  await page.getByRole('heading', { name: 'Power by region' }).waitFor();
  await page.context().setOffline(true);
  await page.goto(pathToFileURL(resolve(root, 'results', 'report-c17.html')).href);
  await page.getByRole('heading', { name: 'c17 circuit review' }).waitFor();
  assert.deepEqual(external, []);
  assert.deepEqual(errors, []);
  console.log('Live analysis, graph selection, cached replay, saved results, and offline HTML passed.');
} finally {
  await browser?.close();
  server.kill();
}
