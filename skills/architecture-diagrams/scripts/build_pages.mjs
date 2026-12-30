#!/usr/bin/env node
/**
 * Keeps an offline .html page next to every architecture .svg:
 *   - a new page is made from the template below, with the picture inside it
 *   - in a page that exists only the parts between the "generated" comments are replaced
 *     (the picture, the title and the links); everything else in it is yours
 *
 * Usage:
 *   node build_pages.mjs <file1.svg> [file2.svg ...] [--index=<folder>] [--check]
 *
 *   --index=<folder>  also make or refresh index.html there, with a card for every diagram given
 *   --check           change nothing; exit with 1 when a page is missing or behind its .svg
 *
 * Run it after render_diagrams.mjs: a page links only the .png and .gif that exist.
 */

import fs from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
const files = args.filter(a => !a.startsWith('--')).map(a => path.resolve(a));
if (files.length === 0 || args.includes('--help')) {
  console.log('Usage: node build_pages.mjs <file1.svg> [file2.svg ...] [--index=<folder>] [--check]');
  process.exit(0);
}
const CHECK = args.includes('--check');
const indexArg = args.find(a => a.startsWith('--index='));
const INDEX = indexArg ? path.resolve(indexArg.slice('--index='.length), 'index.html') : null;

// Add a language here to have its pages speak it; others get the English words.
const WORDS = {
  en: { pause: 'Pause the flow effect', play: 'Play the flow effect', all: 'All diagrams', index: 'Architecture diagrams' },
  vi: { pause: 'Tạm dừng hiệu ứng luồng', play: 'Chạy hiệu ứng luồng', all: 'Tất cả sơ đồ', index: 'Sơ đồ kiến trúc' },
};
const words = lang => WORDS[lang.split('-')[0]] ?? WORDS.en;

const CSS = `* { box-sizing: border-box; }
body { margin: 0; font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Arial, sans-serif; line-height: 1.55; color: #0F172A; background: #F8FAFC; }
.toolbar { position: sticky; top: 0; z-index: 2; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; padding: 10px 20px; background: #FFFFFF; border-bottom: 1px solid #CBD5E1; }
.toolbar strong { margin-right: auto; font-size: 15px; }
.toolbar a, .toolbar button, .card a { display: inline-block; padding: 9px 12px; border: 1px solid #CBD5E1; border-radius: 9px; font-family: inherit; font-size: 13px; font-weight: 600; line-height: 1; color: #0F172A; background: #FFFFFF; text-decoration: none; cursor: pointer; }
.toolbar a:hover, .toolbar button:hover, .card a:hover { background: #F1F5F9; }
:focus-visible { outline: 3px solid #38BDF8; outline-offset: 1px; }
main { max-width: 1640px; margin: 0 auto; padding: 20px; }
.svg-viewport { overflow-x: auto; background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 16px; }
.svg-viewport svg { display: block; width: 100%; height: auto; margin: 0 auto; }
h2 { margin: 32px 0 12px; font-size: 20px; }
.flows, .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; }
.flows section, .card { padding: 16px 18px; background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 14px; }
.flows h3, .card h2 { margin: 0 0 8px; font-size: 16px; }
.flows ol { margin: 0; padding-left: 20px; font-size: 14px; color: #334155; }
.flows li + li { margin-top: 6px; }
.cards { max-width: 1100px; margin: 0 auto; gap: 18px; }
.card img { display: block; width: 100%; height: 320px; margin-bottom: 12px; object-fit: cover; object-position: top; border: 1px solid #E2E8F0; border-radius: 10px; }
.card p { margin: 0 0 12px; font-size: 14px; color: #475569; }`;

const mark = (name, content) => `<!-- generated:${name} -->\n${content}\n<!-- /generated:${name} -->`;

/** Replaces the marked parts of a page; null when the page does not have them all. */
function refresh(page, parts) {
  for (const [name, content] of Object.entries(parts)) {
    const [start, end] = [`<!-- generated:${name} -->`, `<!-- /generated:${name} -->`];
    const from = page.indexOf(start);
    const to = page.indexOf(end, from);
    if (from < 0 || to < 0) return null;
    page = page.slice(0, from) + mark(name, content) + page.slice(to + end.length);
  }
  return page;
}

const inner = (svg, tag) => svg.match(new RegExp(`<${tag}\\b[^>]*>([\\s\\S]*?)</${tag}>`))?.[1].trim();
const languageName = lang => {
  const name = new Intl.DisplayNames([lang], { type: 'language' }).of(lang);
  return name[0].toLocaleUpperCase(lang) + name.slice(1);
};
const link = (from, to) => encodeURI(path.relative(path.dirname(from), to).split(path.sep).join('/'));

/** Everything a page needs to know about one .svg. */
function read(file) {
  // `overview.vi.svg` is the Vietnamese version of `overview`.
  const [, name, lang = 'en'] = path.basename(file).match(/^(.+?)(?:\.([a-z]{2,3}(?:-[A-Za-z0-9]+)*))?\.svg$/i) ?? [];
  if (!name) throw new Error(`Not an .svg file: ${file}`);
  const text = fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
  // Only the <svg> itself: an XML declaration or a DOCTYPE has no place inside a page.
  const svg = text.slice(text.search(/<svg\b/), text.lastIndexOf('</svg>') + '</svg>'.length);
  const width = Number(svg.match(/viewBox=["']\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)/)?.[1]);
  if (!width) throw new Error(`No <svg> with a viewBox in ${file}`);

  const outside = [...svg.matchAll(/(?:href|src)=["'](https?:[^"']+)|url\(["']?(https?:[^"')]+)|@import[^;]+/g)].map(m => m[1] ?? m[2] ?? m[0]);
  if (outside.length) console.warn(`Warning: ${path.basename(file)} needs the network: ${outside.join(', ')}`);
  return { file, name, lang, svg, width, title: inner(svg, 'title') ?? name, about: inner(svg, 'desc') ?? '', html: file.replace(/\.svg$/i, '.html') };
}

/** The versions of a diagram in other languages, found next to it. */
function siblings({ file, name, lang }) {
  const dir = path.dirname(file);
  return fs
    .readdirSync(dir)
    .filter(f => f.startsWith(`${name}.`) && /\.svg$/i.test(f) && path.join(dir, f) !== file)
    .map(f => f.slice(name.length + 1, -'.svg'.length))
    .filter(l => l !== lang && /^[a-z]{2,3}(-[A-Za-z0-9]+)*$/.test(l))
    .map(l => ({ lang: l, html: path.join(dir, `${name}.${l}.html`) }));
}

/** The index.html this script made for these diagrams earlier, here or one folder up. */
function findIndex(dir) {
  return [dir, path.dirname(dir)]
    .map(d => path.join(d, 'index.html'))
    .find(f => fs.existsSync(f) && fs.readFileSync(f, 'utf8').includes('<!-- generated:cards -->'));
}

function buildPage(diagram) {
  const { file, lang, svg, width, title, html } = diagram;
  const w = words(lang);
  const base = file.replace(/\.svg$/i, '');
  const downloads = [['SVG', '.svg'], ['PNG', '.png'], ['GIF', '.gif']]
    .filter(([, ext]) => fs.existsSync(base + ext))
    .map(([label, ext]) => `<a href="${link(html, base + ext)}" download>${label}</a>`);
  const others = siblings(diagram).map(s => `<a href="${link(html, s.html)}" lang="${s.lang}" hreflang="${s.lang}">${languageName(s.lang)}</a>`);
  // What is in share/ is sent out on its own, so nothing in it may point outside.
  const shared = file.split(path.sep).includes('share');
  const index = INDEX ?? findIndex(path.dirname(file));
  const home = index && !shared ? [`<a href="${link(html, index)}">${w.all}</a>`] : [];

  const parts = {
    title: `<title>${title}</title>`,
    heading: `<strong>${title}</strong>`,
    links: [...downloads, ...others, ...home].join('\n'),
    diagram: `<div class="svg-viewport">\n${svg}\n</div>`,
  };
  const fresh = `<!DOCTYPE html>
<html lang="${lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
${mark('title', parts.title)}
<style>
${CSS}
.svg-viewport svg { min-width: ${Math.min(900, width)}px; max-width: ${width}px; }
</style>
</head>
<body>
<div class="toolbar">
${mark('heading', parts.heading)}
<button type="button" id="flow" aria-pressed="false" data-pause="⏸ ${w.pause}" data-play="▶ ${w.play}">⏸ ${w.pause}</button>
${mark('links', parts.links)}
</div>
<main>
${mark('diagram', parts.diagram)}
<!-- Below here is yours, such as the main flows. The script never changes it. -->
</main>
<script>
document.getElementById('flow').addEventListener('click', function () {
  var paused = document.body.classList.toggle('paused');
  this.setAttribute('aria-pressed', paused);
  this.textContent = paused ? this.dataset.play : this.dataset.pause;
});
</script>
</body>
</html>
`;
  return { target: html, parts, fresh };
}

// The cards keep one order, whatever order the files were given in.
const ORDER = ['overview', 'detail', 'before', 'after'];
const rank = ({ name }) => (ORDER.includes(name) ? ORDER.indexOf(name) : ORDER.length);

function buildIndex(diagrams) {
  const shown = diagrams
    .filter(d => !d.file.split(path.sep).includes('share'))
    .sort((a, b) => rank(a) - rank(b) || a.file.localeCompare(b.file, 'en'));
  if (shown.length === 0) throw new Error('Nothing to list in index.html: every file is in share/');
  const names = [...new Set(shown.map(d => path.join(path.dirname(d.file), d.name)))];
  // An index that exists keeps its language; a new one speaks that of the first file.
  const lang = (fs.existsSync(INDEX) && fs.readFileSync(INDEX, 'utf8').match(/<html lang="([^"]+)"/)?.[1]) || diagrams[0].lang;
  const cards = names.map(name => {
    const versions = shown.filter(d => path.join(path.dirname(d.file), d.name) === name);
    const first = versions.find(v => v.lang === lang) ?? versions[0];
    const png = first.file.replace(/\.svg$/i, '.png');
    const picture = link(INDEX, fs.existsSync(png) ? png : first.file);
    const links = versions.map(v => `<a href="${link(INDEX, v.html)}" lang="${v.lang}" hreflang="${v.lang}">${languageName(v.lang)}</a>`);
    return `<div class="card">
<img src="${picture}" alt="">
<h2>${first.title}</h2>
<p>${first.about}</p>
${links.join('\n')}
</div>`;
  });
  const title = words(lang).index;
  const parts = { cards: `<div class="cards">\n${cards.join('\n')}\n</div>` };
  const fresh = `<!DOCTYPE html>
<html lang="${lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${title}</title>
<style>
${CSS}
</style>
</head>
<body>
<div class="toolbar"><strong>${title}</strong></div>
<main>
${mark('cards', parts.cards)}
</main>
</body>
</html>
`;
  return { target: INDEX, parts, fresh };
}

process.on('uncaughtException', err => {
  console.error(`Error: ${err.message}`);
  process.exit(1);
});

const diagrams = files.map(read);
const pages = diagrams.map(buildPage);
if (INDEX) pages.push(buildIndex(diagrams));

let behind = 0;
for (const { target, parts, fresh } of pages) {
  const old = fs.existsSync(target) ? fs.readFileSync(target, 'utf8') : null;
  const plain = old?.replace(/\r\n/g, '\n');
  const next = plain == null ? fresh : refresh(plain, parts);
  if (next === null) {
    // Made by hand, or by something else: not ours to change.
    behind++;
    console.log(`SKIP  ${target}: it has no "generated" comments, so update it by hand or move it away first`);
  } else if (next === plain) {
    console.log(`OK    ${target}`);
  } else if (CHECK) {
    behind++;
    console.log(`${old === null ? 'NONE ' : 'OLD  '} ${target}`);
  } else {
    // A page checked out with Windows line endings keeps them.
    fs.writeFileSync(target, old?.includes('\r\n') ? next.replace(/\n/g, '\r\n') : next, 'utf8');
    console.log(`${old === null ? 'NEW  ' : 'NEWER'} ${target}`);
  }
}
process.exitCode = behind ? 1 : 0;
