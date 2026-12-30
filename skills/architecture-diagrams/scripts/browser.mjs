/** What the scripts of this skill share: finding Chrome or Edge, and cleaning up after it. */

import fs from 'node:fs';

export const sleep = ms => new Promise(r => setTimeout(r, ms));

export function findBrowser() {
  const candidates = [
    process.env.CHROME_PATH,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium-browser',
    '/usr/bin/chromium',
  ].filter(Boolean);
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  throw new Error('Could not find Chrome or Edge binary. Set CHROME_PATH env variable.');
}

// On Windows the browser's helper processes hold their files a moment longer, so try
// for about 5 seconds. (The maxRetries option of rmSync did not help on Node 24.)
export async function removeTemp(dir) {
  let lastError;
  for (let i = 0; i < 25; i++) {
    try {
      fs.rmSync(dir, { recursive: true, force: true });
      return;
    } catch (err) {
      lastError = err;
      await sleep(200);
    }
  }
  console.warn(`Warning: could not remove the temporary folder ${dir} (${lastError.code})`);
}
