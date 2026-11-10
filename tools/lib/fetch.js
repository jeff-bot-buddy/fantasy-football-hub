'use strict';
// Thin live-fetch wrapper used by tools/ (never by tests). Human-paced, generic User-Agent,
// and a file cache for big, slow-changing payloads (Sleeper's /players/nfl: once a day).
// In the cloud container run with NODE_USE_ENV_PROXY=1 so Node's fetch uses the proxy.

const fs = require('fs');
const path = require('path');

const UA = 'fantasy-football-hub/0.1 (personal league tool)';
let lastCall = 0;

function sleep(ms) { return new Promise((r) => setTimeout(r, ms)); }

async function getJson(url, { minIntervalMs = 1000, headers = {} } = {}) {
  const wait = lastCall + minIntervalMs - Date.now();
  if (wait > 0) await sleep(wait);
  lastCall = Date.now();
  const res = await fetch(url, { headers: Object.assign({ 'User-Agent': UA, Accept: 'application/json' }, headers) });
  if (!res.ok) throw new Error('GET ' + url + ' → HTTP ' + res.status);
  return res.json();
}

async function cachedJson(url, file, maxAgeH, opts) {
  try {
    const st = fs.statSync(file);
    if (Date.now() - st.mtimeMs < maxAgeH * 3600e3) return JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch (e) { /* no cache yet */ }
  const data = await getJson(url, opts);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, JSON.stringify(data));
  return data;
}

module.exports = { getJson, cachedJson };
