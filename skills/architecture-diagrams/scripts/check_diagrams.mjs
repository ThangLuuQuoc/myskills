#!/usr/bin/env node
/**
 * Looks for the drawing mistakes a machine can see in architecture .svg files:
 *   - text wider than its box, too close to the bottom of it, or outside the picture
 *   - texts on top of each other, or so close that they read as one
 *   - an arrow through a text, or two arrows that cross
 *   - languages of one diagram (name.vi.svg, name.en.svg) with different numbers of boxes or arrows
 *
 * It does not replace looking at the .png: it knows nothing about meaning or balance.
 *
 * Usage:
 *   node check_diagrams.mjs <file1.svg> [file2.svg ...]
 * Exits with 1 when it finds something.
 */

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { spawnSync } from 'node:child_process';
import { findBrowser, removeTemp } from './browser.mjs';

const args = process.argv.slice(2);
if (args.length === 0 || args.includes('--help') || args.includes('-h')) {
  console.log('Usage: node check_diagrams.mjs <file1.svg> [file2.svg ...]');
  process.exit(0);
}
const files = args.map(a => path.resolve(a));

// Runs in the page, once for each <svg>. Everything is measured in the units of the viewBox.
function inspect(svg) {
  const view = svg.viewBox.baseVal;
  const toView = svg.getScreenCTM().inverse();
  const found = [];
  const short = t => (t.length > 60 ? `${t.slice(0, 57)}...` : t);
  const box = el => {
    const b = el.getBoundingClientRect();
    const a = new DOMPoint(b.left, b.top).matrixTransform(toView);
    const z = new DOMPoint(b.right, b.bottom).matrixTransform(toView);
    return { left: a.x, top: a.y, right: z.x, bottom: z.y, width: z.x - a.x, height: z.y - a.y };
  };
  const drawn = [...svg.querySelectorAll('*')].filter(el => !el.closest('defs, marker, pattern, symbol, clipPath, mask'));
  const order = new Map(drawn.map((el, i) => [el, i]));
  const holds = (b, x, y) => x >= b.left && x <= b.right && y >= b.top && y <= b.bottom;

  // The page background is not a box of the drawing.
  const boxes = drawn
    .filter(el => el.localName === 'rect')
    .map(el => ({ el, ...box(el) }))
    .filter(b => b.width > 0 && b.height > 0 && b.width * b.height < view.width * view.height * 0.9);
  const texts = drawn
    .filter(el => el.localName === 'text' && el.textContent.trim())
    .map(el => {
      const b = box(el);
      const x = (b.left + b.right) / 2;
      const y = (b.top + b.bottom) / 2;
      const around = boxes
        .filter(r => order.get(r.el) < order.get(el) && holds(r, x, y))
        .sort((p, q) => p.width * p.height - q.width * q.height)[0];
      return { el, ...b, words: short(el.textContent.trim().replace(/\s+/g, ' ')), around, isWord: /[\p{L}\p{N}]/u.test(el.textContent) };
    });

  for (const t of texts) {
    if (t.left < view.x || t.right > view.x + view.width || t.top < view.y || t.bottom > view.y + view.height) {
      found.push(`Outside the picture: "${t.words}"`);
    }
    const r = t.around;
    if (!r) continue;
    const over = Math.max(r.left - t.left, t.right - r.right);
    // An icon with a few letters in it is allowed to be tight.
    if (over > (r.width < 60 ? 0 : -4)) {
      found.push(
        over > 0
          ? `Wider than its box by ${Math.ceil(over)}px: "${t.words}"`
          : `Only ${Math.floor(-over)}px from the side of its box: "${t.words}"`
      );
    }
  }

  // Bottom margin, for boxes that hold several lines of text.
  for (const r of boxes) {
    const lines = texts.filter(t => t.around === r);
    if (lines.length < 2) continue;
    const last = lines.reduce((p, q) => (q.bottom > p.bottom ? q : p));
    const gap = r.bottom - last.bottom;
    // The measured height includes room below the letters, about a quarter of their size.
    if (r.height > 60 && gap < 8) found.push(`Too close to the bottom of its box (${Math.round(gap)}px): "${last.words}"`);
  }

  texts.forEach((a, i) => {
    for (const b of texts.slice(i + 1)) {
      const across = Math.min(a.right, b.right) - Math.max(a.left, b.left);
      const down = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      const lower = Math.min(a.height, b.height);
      if (across > 1 && down > lower * 0.35) found.push(`On top of each other: "${a.words}" and "${b.words}"`);
      // Side by side in one line, less than about half a letter's height apart. Symbols belong to icons.
      else if (a.isWord && b.isWord && across <= 1 && across > -0.34 * Math.max(a.height, b.height) && down > lower * 0.6) {
        found.push(`Read as one, ${Math.max(0, Math.round(-across))}px apart: "${a.words}" and "${b.words}"`);
      }
    }
  });

  const arrows = drawn
    .filter(el => el.matches('.flow-line') && typeof el.getTotalLength === 'function')
    .map(el => {
      const m = toView.multiply(el.getScreenCTM());
      const length = el.getTotalLength();
      const steps = Math.max(2, Math.ceil(length / 2));
      const points = Array.from({ length: steps + 1 }, (_, i) => {
        const p = el.getPointAtLength((length * i) / steps);
        return new DOMPoint(p.x, p.y).matrixTransform(m);
      });
      return { el, points };
    });

  for (const { el, points } of arrows) {
    for (const t of texts) {
      const hit = points.some(p => holds({ left: t.left, right: t.right, top: t.top + 3, bottom: t.bottom - 3 }, p.x, p.y));
      // A label may sit on an arrow when its own box covers the line.
      const covered = t.around && order.get(t.around.el) > order.get(el);
      if (hit && !covered) found.push(`An arrow runs through: "${t.words}"`);
    }
  }

  // Where two pieces of line meet, if they do; lines that run along each other do not count.
  const meet = (a, b, c, d) => {
    const [abx, aby, cdx, cdy] = [b.x - a.x, b.y - a.y, d.x - c.x, d.y - c.y];
    const turn = abx * cdy - aby * cdx;
    if (Math.abs(turn) < 1e-6) return null;
    const t = ((c.x - a.x) * cdy - (c.y - a.y) * cdx) / turn;
    const u = ((c.x - a.x) * aby - (c.y - a.y) * abx) / turn;
    return t >= 0 && t <= 1 && u >= 0 && u <= 1 ? { x: a.x + t * abx, y: a.y + t * aby } : null;
  };
  // Arrows may start or end on one another, so meeting next to an end is not a crossing.
  const nearEnd = (p, { points }) => [points[0], points.at(-1)].some(end => Math.hypot(p.x - end.x, p.y - end.y) < 5);
  const crossing = (a, b) => {
    for (let m = 1; m < a.points.length; m++) {
      for (let n = 1; n < b.points.length; n++) {
        const p = meet(a.points[m - 1], a.points[m], b.points[n - 1], b.points[n]);
        if (p && !nearEnd(p, a) && !nearEnd(p, b)) return p;
      }
    }
    return null;
  };
  arrows.forEach((a, i) => {
    for (const b of arrows.slice(i + 1)) {
      const p = crossing(a, b);
      if (p) found.push(`Two arrows cross near x=${Math.round(p.x)}, y=${Math.round(p.y)}`);
    }
  });

  return { found: [...new Set(found)], counts: { boxes: boxes.length, texts: texts.length, arrows: arrows.length } };
}

/** `overview.vi.svg` is the Vietnamese version of `overview`. */
function family(file) {
  const m = path.basename(file).match(/^(.+)\.([a-z]{2,3}(?:-[A-Za-z0-9]+)*)\.svg$/);
  return m && path.join(path.dirname(file), m[1]);
}

async function main() {
  const svgs = files.map(file => {
    const text = fs.readFileSync(file, 'utf8');
    const svg = text.slice(text.search(/<svg\b/), text.lastIndexOf('</svg>') + '</svg>'.length);
    if (!/^<svg\b[^>]*\bviewBox=/.test(svg)) throw new Error(`No <svg> with a viewBox in ${file}`);
    return svg;
  });
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'arch-diag-'));
  let results;
  try {
    const page = path.join(tmp, 'check.html');
    // Each picture sits in its own shadow root, so ids and styles cannot mix.
    fs.writeFileSync(
      page,
      `<!DOCTYPE html><html><head><meta charset="utf-8"><style>body{margin:0}</style></head><body>
${svgs.map(svg => `<div class="host"><template shadowrootmode="open">${svg}</template></div>`).join('\n')}
<script>
document.fonts.ready.then(() => {
  const inspect = ${inspect};
  const results = [...document.querySelectorAll('.host')].map(host => {
    const svg = host.shadowRoot.querySelector('svg');
    svg.style.cssText = 'display:block;max-width:none;width:' + svg.viewBox.baseVal.width + 'px;height:' + svg.viewBox.baseVal.height + 'px';
    return inspect(svg);
  });
  document.body.innerHTML = '';
  document.body.dataset.results = encodeURIComponent(JSON.stringify(results));
});
</script></body></html>`,
      'utf8'
    );
    const { stdout, error } = spawnSync(
      findBrowser(),
      ['--headless=new', '--disable-gpu', '--no-first-run', `--user-data-dir=${path.join(tmp, 'profile')}`, '--virtual-time-budget=5000', '--dump-dom', pathToFileURL(page).href],
      { encoding: 'utf8', timeout: 60000, maxBuffer: 64 * 1024 * 1024 }
    );
    const data = stdout?.match(/data-results="([^"]*)"/);
    if (!data) throw error ?? new Error('The browser did not return any measurement.');
    results = JSON.parse(decodeURIComponent(data[1]));
  } finally {
    await removeTemp(tmp);
  }

  let problems = 0;
  results.forEach(({ found, counts }, i) => {
    problems += found.length;
    console.log(`${found.length ? 'CHECK' : 'OK   '} ${files[i]} (${counts.boxes} boxes, ${counts.arrows} arrows, ${counts.texts} texts)`);
    for (const line of found) console.log(`      - ${line}`);
  });

  const families = new Map();
  files.forEach((file, i) => {
    const name = family(file);
    if (name) families.set(name, [...(families.get(name) ?? []), i]);
  });
  for (const [first, ...others] of families.values()) {
    for (const other of others) {
      for (const what of ['boxes', 'arrows', 'texts']) {
        const [a, b] = [results[first].counts[what], results[other].counts[what]];
        if (a === b) continue;
        problems++;
        console.log(`CHECK ${path.basename(files[first])} has ${a} ${what}, ${path.basename(files[other])} has ${b}`);
      }
    }
  }
  console.log(problems ? `${problems} to look at.` : 'Nothing found. Still look at every .png.');
  process.exitCode = problems ? 1 : 0;
}

main().catch(err => {
  console.error(`Error: ${err.message}`);
  process.exit(1);
});
