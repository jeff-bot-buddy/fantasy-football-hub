'use strict';
// Hub settings: every knob the engine and ingest use. Code reads S and never hard-codes a value.
// League identities (IDs, which team is Jeff's) live in config/leagues.json, not here.

const { RuleError } = require('./errors');

const DEFAULTS = {
  season: '2026',
  tz: 'America/New_York', // store UTC, compute here, show ET
  fetch_min_interval_ms: 1000, // human-paced: at least this long between live calls
  sleeper_players_max_age_h: 24, // Sleeper asks for /players/nfl at most once a day
  // Sleeper settings.type → league kind (R-ING-SLP-2).
  sleeper_league_types: { 0: 'redraft', 1: 'keeper', 2: 'dynasty' },
  // Sleeper settings.waiver_type → waiver kind (R-ING-SLP-3). Assumption from Sleeper's app:
  // 2 is FAAB. 1 is priority (reverse standings) — confirmed for league 1366445252767916032,
  // whose week-8 claims carry settings.priority and no waiver_bid. 0 (rolling) is unverified.
  sleeper_waiver_types: { 0: 'rolling', 1: 'reverse', 2: 'faab' },
};

function isPlainMap(v) {
  return v !== null && typeof v === 'object' && !Array.isArray(v);
}

// R-SET-1: overrides must name known keys and keep each value's type.
function validate(overrides) {
  const S = Object.assign({}, DEFAULTS);
  for (const [k, v] of Object.entries(overrides || {})) {
    if (!(k in DEFAULTS)) throw new RuleError('R-SET-1', 'unknown setting ' + k);
    const want = DEFAULTS[k];
    const ok = isPlainMap(want) ? isPlainMap(v) : typeof v === typeof want;
    if (!ok) throw new RuleError('R-SET-1', k + ' must be ' + (isPlainMap(want) ? 'a map' : typeof want));
    if (typeof want === 'number' && !(v >= 0)) throw new RuleError('R-SET-1', k + ' must be >= 0');
    S[k] = v;
  }
  return Object.freeze(S);
}

module.exports = { DEFAULTS, validate };
