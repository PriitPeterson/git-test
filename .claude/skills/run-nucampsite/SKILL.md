---
name: run-nucampsite
description: Build, run, and drive the Nucamp static site (Parcel + Bootstrap 5). Use when asked to start the site, run the dev server, build dist/, take a screenshot of a page, check the modals/carousel/forms work, or smoke-test a change in a real browser.
---

Nucamp is a three-page static site (`index.html`, `aboutus.html`, `contactus.html`) bundled by Parcel 2 with Bootstrap 5, Font Awesome and SCSS. An agent drives it by starting the Parcel dev server (or serving `dist/`) and running the headless Playwright driver `.claude/skills/run-nucampsite/driver.cjs`, which clicks through the real UI and saves screenshots.

All paths are relative to the repo root.

## Prerequisites

Node 22 / npm 10 and the container's preinstalled Playwright + Chromium (`require('playwright')` resolves globally via `NODE_PATH`). Nothing to `apt-get`. Network needed only for `npm ci` and Google Fonts.

## Setup

```bash
npm ci
```

## Run (agent path)

Start the dev server in the background on its **own dist dir**, and poll the port:

```bash
(npx parcel index.html --port 1234 --dist-dir /tmp/nucamp-dev --no-autoinstall > /tmp/parcel.log 2>&1 &)
timeout 60 bash -c 'until curl -sf http://localhost:1234/ >/dev/null; do sleep 1; done'
```

Drive it:

```bash
node .claude/skills/run-nucampsite/driver.cjs smoke                      # full flow, exits 1 on any FAIL
node .claude/skills/run-nucampsite/driver.cjs shot /contactus.html --mobile   # one screenshot
```

| command | what it does |
|---|---|
| `smoke` | Home → open *Reserve Campsite* modal, pick 3 campers + date, close → *Login* modal, type email, close → carousel *next* (asserts slide changed) → navbar to About, expand *Git Out Expeditions* accordion → navbar to Contact, fill feedback form → 390px mobile: navbar collapsed, toggler opens it. Prints `PASS`/`FAIL` per step, then console errors, page errors, failed requests and HTTP ≥400. |
| `shot <path> [--mobile]` | Full-page screenshot of one page at 1280×900 (or 390×844). |

Env: `BASE_URL` (default `http://localhost:1234`), `SHOTS` (default `/tmp/nucamp-shots`). Screenshots: `/tmp/nucamp-shots/01-home-full.png` … `06-mobile-nav.png`. Read them; don't just trust `PASS`.

Stop the dev server (port kill, not `$!`):

```bash
lsof -ti:1234 -sTCP:LISTEN | xargs -r kill
```

## Build + drive the production output

```bash
npm run build                                   # -> dist/, ~2 s
(python3 -m http.server 8080 --directory dist > /tmp/dist-http.log 2>&1 &)
timeout 20 bash -c 'until curl -sf localhost:8080/ >/dev/null; do sleep 0.5; done'
BASE_URL=http://localhost:8080 SHOTS=/tmp/nucamp-shots-dist node .claude/skills/run-nucampsite/driver.cjs smoke
lsof -ti:8080 -sTCP:LISTEN | xargs -r kill
```

## Run (human path)

`npm start` = `parcel --open`. Headless it **crashes** (see Troubleshooting); on a desktop it opens a browser at :1234. Ctrl-C to stop.

## Test

There is no test suite (no `test` script). `driver.cjs smoke` is the test.

## Gotchas

- **Dev server and `npm run build` share `dist/` by default.** A running `parcel` dev server overwrites `dist/index.html` with its HMR build, so `dist/` then tries `ws://` and logs `WebSocket connection ... failed`. Always give the dev server `--dist-dir /tmp/nucamp-dev`.
- **Reserve modal's "Cancel" is a submit button** (`<button>` with no `type` inside `#reserveForm`). Clicking it POSTs to `us-central1-nucamp-production.cloudfunctions.net`, which the container proxy blocks, and navigates away. The driver closes the modal with the header ✕ and routes any `*.cloudfunctions.net` request to a stub. (This is a real site bug: add `type="button"`.)
- **Playwright glob `**/cloudfunctions.net/**` does not match the subdomain host.** Use a URL predicate: `page.route(u => u.hostname.endsWith('cloudfunctions.net'), …)`.
- **Parcel rewrites relative links:** `href="aboutus.html"` is served as `href="/aboutus.html"` in both dev and dist. Select with `[href$="aboutus.html"]`, never exact match.
- **Bootstrap fades catch screenshots mid-transition** (half-transparent modal over the header). The driver uses `reducedMotion: 'reduce'`, which Bootstrap honours by disabling `.fade`/`.collapsing` transitions.
- **The carousel auto-rotates** (`data-bs-ride`). The driver pauses it via `bootstrap.Carousel.getOrCreateInstance('#homeCarousel').pause()` before testing *next*, else the slide can change on its own.
- **`sticky-top` navbar appears mid-page in full-page screenshots** (e.g. `04-about-full.png`). That's how Chromium stitches full-page shots, not a layout bug.
- **Driver is `.cjs`, not `.mjs`:** global Playwright resolves through `NODE_PATH`, which ESM imports ignore.
- `Browserslist: caniuse-lite is outdated` warnings on every build are harmless.

## Troubleshooting

- **`Error: spawn xdg-open ENOENT` / `Unhandled 'error' event` from `npm start`**: `--open` tries to launch a desktop browser. Use the `npx parcel index.html --port 1234 …` line above.
- **`FAIL page.click: Timeout 30000ms exceeded.` right after the reserve modal**: page navigated away because "Cancel" submitted the form (see Gotchas).
- **`FAIL page.click: Timeout` on the About/Contact nav link**: exact `href="aboutus.html"` selector; Parcel made it `/aboutus.html`.
- **`console: WebSocket connection to 'ws://localhost:8080/' failed` when smoke-testing `dist/`**: `dist/` was overwritten by a dev server. Kill port 1234, `rm -rf dist && npm run build`, re-serve.
