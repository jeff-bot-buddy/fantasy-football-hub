'use strict';
// Sleeper read adapter: URL builders + parsers from Sleeper's public read-only API
// (api.sleeper.app/v1, no auth) to the hub schema (docs/SCHEMA.md). Pure: no network calls.

const { IngestError, need } = require('./common');

const FEED = 'sleeper';
const BASE = 'https://api.sleeper.app/v1';

function idArg(v, what) {
  const s = String(v);
  if (!/^\d+$/.test(s)) throw new IngestError('arg', FEED + ' ' + what + ' must be digits, got ' + s);
  return s;
}

function weekArg(w) {
  if (!Number.isInteger(w) || w < 1 || w > 18) throw new IngestError('arg', FEED + ' week must be 1-18, got ' + w);
  return w;
}

// R-ING-SLP-1: every Sleeper endpoint the hub reads.
const urls = {
  state: () => BASE + '/state/nfl',
  players: () => BASE + '/players/nfl',
  user: (name) => BASE + '/user/' + encodeURIComponent(String(name)),
  userLeagues: (userId, season) => BASE + '/user/' + idArg(userId, 'user id') + '/leagues/nfl/' + idArg(season, 'season'),
  league: (id) => BASE + '/league/' + idArg(id, 'league id'),
  rosters: (id) => urls.league(id) + '/rosters',
  users: (id) => urls.league(id) + '/users',
  matchups: (id, week) => urls.league(id) + '/matchups/' + weekArg(week),
  transactions: (id, week) => urls.league(id) + '/transactions/' + weekArg(week),
};

function parseState(raw) {
  const f = FEED + ' state';
  return {
    season: String(need(raw, 'season', f)),
    week: need(raw, 'week', f),
    season_type: need(raw, 'season_type', f),
  };
}

function lookup(map, key, what) {
  if (!(key in map)) throw new IngestError('unknown', FEED + ' ' + what + ' ' + key + ' is not mapped in settings');
  return map[key];
}

// R-ING-SLP-2/3: league rules. Scoring stays in Sleeper's own stat keys; S4a maps them.
function parseLeague(raw, S) {
  const f = FEED + ' league';
  const s = need(raw, 'settings', f);
  const positions = need(raw, 'roster_positions', f);
  const kind = lookup(S.sleeper_league_types, need(raw, 'settings.type', f), 'league type');
  return {
    platform: 'sleeper',
    id: need(raw, 'league_id', f),
    season: String(need(raw, 'season', f)),
    name: need(raw, 'name', f),
    status: need(raw, 'status', f),
    kind,
    teams: need(raw, 'total_rosters', f),
    scoring: Object.assign({}, need(raw, 'scoring_settings', f)),
    roster_slots: positions.filter((p) => p !== 'BN'),
    bench: positions.filter((p) => p === 'BN').length,
    ir_slots: s.reserve_slots || 0,
    // R-ING-SLP-8: injury tags allowed in IR (settings.reserve_allow_out: 1 → 'out').
    ir_allows: Object.keys(s).filter((k) => k.startsWith('reserve_allow_') && s[k] === 1).map((k) => k.slice(14)).sort(),
    taxi_slots: s.taxi_slots || 0,
    // cost_rule/deadline aren't in the API; S4b gets them from Jeff (RuleBlocked until then).
    keeper: kind === 'redraft' ? null : { count: need(raw, 'settings.max_keepers', f), cost_rule: null, deadline: null },
    waiver: {
      type: lookup(S.sleeper_waiver_types, need(raw, 'settings.waiver_type', f), 'waiver type'),
      budget: s.waiver_budget === undefined ? null : s.waiver_budget,
      clear_days: s.waiver_clear_days === undefined ? null : s.waiver_clear_days,
      day_of_week: s.waiver_day_of_week === undefined ? null : s.waiver_day_of_week,
    },
    trade_deadline_week: need(raw, 'settings.trade_deadline', f),
    playoff_week_start: need(raw, 'settings.playoff_week_start', f),
    playoff_teams: s.playoff_teams === undefined ? null : s.playoff_teams,
  };
}

// R-ING-SLP-4: user_id → names. Sleeper users have a display name and an optional team name.
function parseUsers(raw) {
  if (!Array.isArray(raw)) throw new IngestError('schema', FEED + ' users payload is not a list');
  const out = {};
  for (const u of raw) {
    const id = need(u, 'user_id', FEED + ' users');
    const meta = u.metadata || {};
    out[id] = { user_id: id, display_name: need(u, 'display_name', FEED + ' users'), team_name: meta.team_name || null };
  }
  return out;
}

// Sleeper splits points into whole + hundredths (fpts 1034, fpts_decimal 42 → 1034.42).
function pts(whole, hundredths) {
  return Math.round(((whole || 0) + (hundredths || 0) / 100) * 100) / 100;
}

// R-ING-SLP-5: rosters → Teams. Exactly one team must be Jeff's (owner or co-owner).
function parseRosters(raw, users, myUserId) {
  if (!Array.isArray(raw)) throw new IngestError('schema', FEED + ' rosters payload is not a list');
  const teams = raw.map((r) => {
    const f = FEED + ' rosters';
    const st = need(r, 'settings', f);
    const owner = r.owner_id || null;
    const user = (owner && users[owner]) || null;
    const coOwners = r.co_owners || [];
    return {
      league_id: need(r, 'league_id', f),
      team_id: need(r, 'roster_id', f),
      owner_id: owner,
      owner_name: user ? user.display_name : null,
      team_name: user && user.team_name ? user.team_name : (user ? user.display_name : 'Team ' + r.roster_id),
      is_jeff: owner === myUserId || coOwners.includes(myUserId),
      players: r.players || [],
      starters: r.starters || [],
      reserve: r.reserve || [],
      taxi: r.taxi || [],
      keepers: r.keepers || [],
      record: { wins: need(st, 'wins', f), losses: need(st, 'losses', f), ties: st.ties || 0 },
      points_for: pts(st.fpts, st.fpts_decimal),
      points_against: pts(st.fpts_against, st.fpts_against_decimal),
      waiver_position: st.waiver_position === undefined ? null : st.waiver_position,
      faab_used: st.waiver_budget_used || 0,
    };
  });
  const mine = teams.filter((t) => t.is_jeff);
  if (mine.length !== 1) throw new IngestError('owner', FEED + ' expected 1 team for Jeff, found ' + mine.length, myUserId);
  return teams;
}

// R-ING-SLP-6: one week's matchups, paired by matchup_id. Unpaired rosters (byes/median) keep
// matchup_id null and appear alone.
function parseMatchups(raw, week) {
  if (!Array.isArray(raw)) throw new IngestError('schema', FEED + ' matchups payload is not a list');
  const groups = new Map();
  for (const m of raw) {
    const f = FEED + ' matchups';
    const key = m.matchup_id === undefined || m.matchup_id === null ? 'solo:' + need(m, 'roster_id', f) : m.matchup_id;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push({
      team_id: need(m, 'roster_id', f),
      points: need(m, 'points', f),
      starters: m.starters || [],
      starters_points: m.starters_points || [],
    });
  }
  return [...groups.entries()].map(([key, sides]) => ({
    week,
    matchup_id: typeof key === 'number' ? key : null,
    sides: sides.sort((a, b) => a.team_id - b.team_id),
  }));
}

// R-ING-SLP-7: player dump → Players, keeping the cross-platform IDs S4b links on.
function parsePlayers(raw) {
  if (raw === null || typeof raw !== 'object' || Array.isArray(raw)) {
    throw new IngestError('schema', FEED + ' players payload is not a map');
  }
  const out = {};
  for (const [id, p] of Object.entries(raw)) {
    const name = p.full_name || [p.first_name, p.last_name].filter(Boolean).join(' ');
    out[id] = {
      hub_id: 'slp:' + id,
      sleeper_id: id,
      espn_id: p.espn_id === undefined || p.espn_id === null ? null : String(p.espn_id),
      yahoo_id: p.yahoo_id === undefined || p.yahoo_id === null ? null : String(p.yahoo_id),
      name,
      pos: p.position || null,
      fantasy_positions: p.fantasy_positions || [],
      nfl_team: p.team || null,
      status: p.injury_status || null,
    };
  }
  return out;
}

module.exports = { urls, parseState, parseLeague, parseUsers, parseRosters, parseMatchups, parsePlayers };
