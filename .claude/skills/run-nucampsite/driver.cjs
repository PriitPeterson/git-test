#!/usr/bin/env node
// Headless Playwright driver for the Nucamp static site (Parcel dev server or built dist/).
// Usage:
//   node .claude/skills/run-nucampsite/driver.cjs smoke            # full user flow, all pages
//   node .claude/skills/run-nucampsite/driver.cjs shot /aboutus.html [--mobile]
// Env: BASE_URL (default http://localhost:1234), SHOTS (default /tmp/nucamp-shots)
// CommonJS on purpose: the container's global playwright resolves via NODE_PATH,
// which ESM (.mjs) imports ignore.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = (process.env.BASE_URL || 'http://localhost:1234').replace(/\/$/, '');
const SHOTS = process.env.SHOTS || '/tmp/nucamp-shots';
fs.mkdirSync(SHOTS, { recursive: true });

// reducedMotion: 'reduce' makes Bootstrap skip its .fade/.collapsing transitions, so a
// screenshot right after '.show' appears is not caught mid fade-in (half-transparent modal).
const problems = [];
function watch(page) {
  page.on('console', m => { if (m.type() === 'error') problems.push(`console: ${m.text()}`); });
  page.on('pageerror', e => problems.push(`pageerror: ${e.message}`));
  page.on('requestfailed', r => problems.push(`requestfailed: ${r.url()} ${r.failure()?.errorText}`));
  page.on('response', r => { if (r.status() >= 400) problems.push(`HTTP ${r.status()}: ${r.url()}`); });
}
async function shot(page, name) {
  const p = path.join(SHOTS, `${name}.png`);
  await page.screenshot({ path: p, fullPage: name.endsWith('-full') });
  console.log(`shot ${p}`);
}
const ok = (cond, msg) => { console.log(`${cond ? 'PASS' : 'FAIL'} ${msg}`); if (!cond) process.exitCode = 1; };

async function smoke(browser) {
  const page = await (await browser.newContext({ viewport: { width: 1280, height: 900 }, reducedMotion: 'reduce' })).newPage();
  watch(page);
  // Never let the reserve form reach the real Nucamp cloud function.
  // (A '**/cloudfunctions.net/**' glob does NOT match the us-central1-... subdomain; use a URL predicate.)
  await page.route(u => u.hostname.endsWith('cloudfunctions.net'), r => r.fulfill({ status: 200, body: 'intercepted by driver' }));

  await page.goto(`${BASE}/`, { waitUntil: 'networkidle' });
  ok((await page.title()).includes('Nucamp'), `home title: ${await page.title()}`);
  await shot(page, '01-home-full');

  // Reserve modal: open, fill, verify values, cancel.
  await page.click('header button:has-text("Reserve Campsite")');
  await page.locator('#reserveModal.show').waitFor();
  await page.selectOption('#numCampers', '3');
  await page.fill('#date', '2027-06-15');
  ok(await page.inputValue('#numCampers') === '3' && await page.inputValue('#date') === '2027-06-15', 'reserve form filled');
  await shot(page, '02-reserve-modal');
  // NOT the "Cancel" button: it has no type=, so it is a submit button and POSTs the form
  // (navigating away to the cloud function). Close with the header X instead.
  await page.click('#reserveModal .btn-close');
  await page.locator('#reserveModal').waitFor({ state: 'hidden' });

  // Login modal.
  await page.click('a[data-bs-target="#loginModal"]');
  await page.locator('#loginModal.show').waitFor();
  await page.fill('#loginEmail', 'agent@example.com');
  await shot(page, '03-login-modal');
  await page.click('#loginModal .btn-close');
  await page.locator('#loginModal').waitFor({ state: 'hidden' });

  // Carousel: click "next", the active slide must change.
  const activeSrc = () => page.locator('#homeCarousel .carousel-item.active img').getAttribute('src');
  await page.evaluate(() => bootstrap.Carousel.getOrCreateInstance('#homeCarousel').pause());
  const before = await activeSrc();
  await page.click('#homeCarousel .carousel-control-next');
  await page.waitForFunction(b => document.querySelector('#homeCarousel .carousel-item.active img')?.getAttribute('src') !== b, before);
  ok(true, `carousel advanced from ${before} to ${await activeSrc()}`);

  // About page via navbar. Parcel rewrites href="aboutus.html" to "/aboutus.html", so match with $=.
  await page.click('nav a.nav-link[href$="aboutus.html"]');
  await page.waitForURL(/aboutus/);
  await page.click('button[data-bs-target="#git"]');
  await page.locator('#git.show').waitFor();
  ok(true, 'about: accordion "#git" expanded');
  await shot(page, '04-about-full');

  // Contact page: fill feedback form (no submit: the form has no action).
  await page.click('nav a.nav-link[href$="contactus.html"]');
  await page.waitForURL(/contactus/);
  await page.fill('#firstName', 'Agent');
  await page.fill('#email', 'agent@example.com');
  await page.check('#contactYes');
  await page.fill('#feedback', 'Smoke test from driver.cjs');
  await shot(page, '05-contact-full');

  // Mobile: navbar collapses behind the toggler.
  const m = await (await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, reducedMotion: 'reduce' })).newPage();
  watch(m);
  await m.goto(`${BASE}/`, { waitUntil: 'networkidle' });
  ok(!(await m.locator('#nucampNavbar').isVisible()), 'mobile: navbar collapsed');
  await m.click('.navbar-toggler');
  await m.locator('#nucampNavbar.show').waitFor();
  ok(true, 'mobile: toggler opens navbar');
  await shot(m, '06-mobile-nav');
}

(async () => {
  const [cmd = 'smoke', target = '/', flag] = process.argv.slice(2);
  const browser = await chromium.launch();
  try {
    if (cmd === 'smoke') await smoke(browser);
    else if (cmd === 'shot') {
      const vp = flag === '--mobile' ? { width: 390, height: 844 } : { width: 1280, height: 900 };
      const page = await (await browser.newContext({ viewport: vp, reducedMotion: 'reduce' })).newPage();
      watch(page);
      await page.goto(BASE + target, { waitUntil: 'networkidle' });
      await shot(page, `shot-${target.replace(/\W+/g, '_') || 'home'}-full`);
    } else throw new Error(`unknown command ${cmd} (use smoke | shot <path> [--mobile])`);
  } catch (e) { console.log(`FAIL ${e.message.split('\n')[0]}`); process.exitCode = 1; }
  finally { await browser.close(); }
  if (problems.length) { console.log('PROBLEMS:'); [...new Set(problems)].forEach(p => console.log('  ' + p)); }
  else console.log('no console errors / failed requests');
})();
