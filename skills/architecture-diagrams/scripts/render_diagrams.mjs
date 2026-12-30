#!/usr/bin/env node
/**
 * Render one or more architecture .svg files into:
 *   1) High-resolution 2x Retina .png (exact viewBox dimensions, zero scrollbars)
 *   2) Seamless 8-frame animated marching-ants .gif (via Python Pillow)
 *
 * Usage:
 *   node render_diagrams.mjs <file1.svg> [file2.svg ...] [--scale=2] [--no-gif]
 */

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { spawn, execFileSync } from 'node:child_process';
import { findBrowser, removeTemp, sleep } from './browser.mjs';

const args = process.argv.slice(2);
if (args.length === 0 || args.includes('--help') || args.includes('-h')) {
  console.log('Usage: node render_diagrams.mjs <file1.svg> [file2.svg ...] [--scale=2] [--no-gif]');
  process.exit(0);
}

const scaleArg = args.find(a => a.startsWith('--scale='));
const SCALE = scaleArg ? Number(scaleArg.split('=')[1]) || 2 : 2;
const NO_GIF = args.includes('--no-gif');
const svgPaths = args.filter(a => !a.startsWith('--')).map(p => path.resolve(p));

function parseSvgMetrics(svgText) {
  const vb = svgText.match(/viewBox=["']\s*([-\d.]+)\s+([-\d.]+)\s+([\d.]+)\s+([\d.]+)\s*["']/i);
  let width = 1600;
  let height = 1444;
  if (vb) {
    width = Math.round(Number(vb[3]));
    height = Math.round(Number(vb[4]));
  } else {
    const wm = svgText.match(/\bwidth=["']([\d.]+)/i);
    const hm = svgText.match(/\bheight=["']([\d.]+)/i);
    if (wm) width = Math.round(Number(wm[1]));
    if (hm) height = Math.round(Number(hm[1]));
  }
  return { width, height };
}

// Runs in the page. Moves every flow line by a fraction of its own dash period, so
// the last frame joins the first one even when lines use different dash patterns.
function shiftFlowLines(fraction) {
  for (const el of document.querySelectorAll('.flow-line')) {
    const dashes = (getComputedStyle(el).strokeDasharray.match(/[\d.]+/g) || []).map(Number);
    // An odd list is repeated once by SVG, which doubles its period.
    const period = dashes.reduce((a, b) => a + b, 0) * (dashes.length % 2 ? 2 : 1);
    el.style.setProperty('stroke-dashoffset', `${-fraction * period}px`, 'important');
  }
}

class CDPClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 0;
    this.pending = new Map();
  }
  async connect() {
    await new Promise((res, rej) => {
      this.ws.addEventListener('open', res, { once: true });
      this.ws.addEventListener('error', rej, { once: true });
    });
    this.ws.addEventListener('message', ev => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message));
        else resolve(msg.result);
      }
    });
    // Without this a browser that dies would leave the script waiting for ever.
    this.ws.addEventListener('close', () => {
      for (const { reject } of this.pending.values()) reject(new Error('The browser closed the connection.'));
      this.pending.clear();
    });
  }
  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  /** Runs an expression in the page, waits for its promise, and returns the value. */
  async evaluate(expression) {
    const { result, exceptionDetails } = await this.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
    if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
    return result.value;
  }
  close() {
    this.ws.close();
  }
}

// Resolves once what was changed in the page has been painted.
const PAINTED = 'new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done(true))))';

/** Waits until page `id` itself is loaded: a fixed delay gives a blank picture on a busy computer. */
async function pageReady(cdp, id) {
  const ready = `document.documentElement?.dataset.diagram === '${id}' && document.readyState === 'complete'
    && document.fonts.ready.then(() => document.querySelector('body > svg')?.getBoundingClientRect().width > 0)`;
  const deadline = Date.now() + 30000;
  while (Date.now() < deadline) {
    // While the page changes there may be nothing to ask yet.
    if (await cdp.evaluate(ready).catch(() => false)) return;
    await sleep(50);
  }
  throw new Error('The page did not show the diagram within 30 seconds.');
}

/** The address of the browser's page. The browser picks a free port and writes it into its profile. */
async function findPage(profile) {
  const deadline = Date.now() + 20000;
  while (Date.now() < deadline) {
    try {
      const [port] = fs.readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split('\n');
      const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      const page = targets.find(t => t.type === 'page');
      if (page) return page.webSocketDebuggerUrl;
    } catch {}
    await sleep(100);
  }
  throw new Error('Failed to attach to headless browser.');
}

// The job list goes through stdin and Python runs in UTF-8 mode, so that folder and
// file names with accents work whatever the system code page is.
function buildGifs(jobs) {
  execFileSync(
    'python',
    [
      '-c',
      `import json, sys
from pathlib import Path
from PIL import Image
for job in json.load(sys.stdin):
    frames = sorted(Path(job["framesDir"]).glob("frame_*.png"))
    imgs = [Image.open(p).convert("RGB") for p in frames]
    master = imgs[0].quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pals = [im.quantize(palette=master, dither=Image.Dither.NONE) for im in imgs]
    out = Path(job["outGif"])
    pals[0].save(out, save_all=True, append_images=pals[1:], duration=110, loop=0, optimize=True)
    print(f"GIF: {out} ({out.stat().st_size // 1024} KB)", flush=True)`,
    ],
    {
      input: JSON.stringify(jobs),
      stdio: ['pipe', 'inherit', 'inherit'],
      env: { ...process.env, PYTHONUTF8: '1' },
    }
  );
}

async function stopBrowser(proc) {
  if (proc.exitCode !== null || proc.signalCode !== null) return;
  const exited = new Promise(res => proc.once('exit', res));
  proc.kill();
  await Promise.race([exited, sleep(5000)]);
}

async function main() {
  const browser = findBrowser();
  const tmpRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'arch-diag-'));
  const profile = path.join(tmpRoot, 'profile');

  const proc = spawn(
    browser,
    [
      '--headless=new',
      '--disable-gpu',
      '--no-first-run',
      '--no-default-browser-check',
      '--hide-scrollbars',
      '--remote-debugging-port=0',
      `--user-data-dir=${profile}`,
      'about:blank',
    ],
    { stdio: 'ignore' }
  );

  const gifJobs = [];

  try {
    const cdp = new CDPClient(await findPage(profile));
    await cdp.connect();
    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');

    for (let idx = 0; idx < svgPaths.length; idx++) {
      const svgPath = svgPaths[idx];
      if (!fs.existsSync(svgPath)) throw new Error(`SVG not found: ${svgPath}`);
      const svgText = fs.readFileSync(svgPath, 'utf8');
      const { width, height } = parseSvgMetrics(svgText);
      const outBase = svgPath.replace(/\.svg$/i, '');

      const wrapHtml = path.join(tmpRoot, `wrap_${idx}.html`);
      fs.writeFileSync(
        wrapHtml,
        `<!DOCTYPE html><html data-diagram="${idx}"><head><meta charset="utf-8"><style>
          html, body { margin: 0; padding: 0; background: #fff; overflow: hidden; }
          body > svg {
            display: block;
            width: ${width}px !important; height: ${height}px !important;
            max-width: none !important; max-height: none !important;
          }
          .flow-line { animation: none !important; }
        </style></head><body>${svgText}</body></html>`,
        'utf8'
      );

      const { errorText } = await cdp.send('Page.navigate', { url: pathToFileURL(wrapHtml).href });
      if (errorText) throw new Error(`Could not open the page for ${svgPath}: ${errorText}`);
      await pageReady(cdp, idx);

      // 1) High-res PNG
      await cdp.send('Emulation.setDeviceMetricsOverride', {
        width,
        height,
        deviceScaleFactor: SCALE,
        mobile: false,
      });
      await cdp.evaluate(PAINTED);
      const pngShot = await cdp.send('Page.captureScreenshot', {
        format: 'png',
        clip: { x: 0, y: 0, width, height, scale: 1 },
      });
      fs.writeFileSync(`${outBase}.png`, Buffer.from(pngShot.data, 'base64'));
      console.log(`PNG: ${outBase}.png (${width * SCALE}x${height * SCALE})`);

      // 2) 8 frames for animated GIF
      if (!NO_GIF) {
        const framesDir = path.join(tmpRoot, `frames_${idx}`);
        fs.mkdirSync(framesDir, { recursive: true });
        await cdp.send('Emulation.setDeviceMetricsOverride', {
          width,
          height,
          deviceScaleFactor: 1,
          mobile: false,
        });
        const numFrames = 8;
        for (let f = 0; f < numFrames; f++) {
          await cdp.evaluate(`(${shiftFlowLines})(${f / numFrames})`);
          await cdp.evaluate(PAINTED);
          const frameShot = await cdp.send('Page.captureScreenshot', {
            format: 'png',
            clip: { x: 0, y: 0, width, height, scale: 1 },
          });
          fs.writeFileSync(
            path.join(framesDir, `frame_${String(f).padStart(2, '0')}.png`),
            Buffer.from(frameShot.data, 'base64')
          );
        }
        gifJobs.push({ framesDir, outGif: `${outBase}.gif` });
      }
    }

    cdp.close();
    await stopBrowser(proc);
    if (gifJobs.length > 0) buildGifs(gifJobs);
  } finally {
    await stopBrowser(proc);
    await removeTemp(tmpRoot);
  }
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
