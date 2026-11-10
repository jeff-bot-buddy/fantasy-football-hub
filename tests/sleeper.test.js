'use strict';
const test = require('node:test');
const assert = require('node:assert');
const sl = require('../ingest/sleeper');
const { validate } = require('../rules/settings');
const { IngestError } = require('../ingest/common');
const { fx, JEFF, LEAGUE } = require('./helpers');

const S = validate();
const isIngest = (code) => (e) => e instanceof IngestError && e.code === code;

// covers R-ING-SLP-1
test('urls: builders and argument checks', () => {
  assert.equal(sl.urls.state(), 'https://api.sleeper.app/v1/state/nfl');
  assert.equal(sl.urls.players(), 'https://api.sleeper.app/v1/players/nfl');
  assert.equal(sl.urls.user('a b'), 'https://api.sleeper.app/v1/user/a%20b');
  assert.equal(sl.urls.userLeagues(JEFF, 2026), 'https://api.sleeper.app/v1/user/' + JEFF + '/leagues/nfl/2026');
  assert.equal(sl.urls.rosters(LEAGUE), 'https://api.sleeper.app/v1/league/' + LEAGUE + '/rosters');
  assert.equal(sl.urls.users(LEAGUE), 'https://api.sleeper.app/v1/league/' + LEAGUE + '/users');
  assert.equal(sl.urls.matchups(LEAGUE, 9), 'https://api.sleeper.app/v1/league/' + LEAGUE + '/matchups/9');
  assert.equal(sl.urls.transactions(LEAGUE, 1), 'https://api.sleeper.app/v1/league/' + LEAGUE + '/transactions/1');
  assert.throws(() => sl.urls.league('../x'), isIngest('arg'));
  assert.throws(() => sl.urls.matchups(LEAGUE, 0), isIngest('arg'));
  assert.throws(() => sl.urls.matchups(LEAGUE, 19), isIngest('arg'));
  assert.throws(() => sl.urls.matchups(LEAGUE, '9'), isIngest('arg'));
});

test('parseState', () => {
  assert.deepEqual(sl.parseState(fx('sleeper/state.json')), { season: '2026', week: 9, season_type: 'regular' });
  assert.throws(() => sl.parseState({ season: '2026' }), isIngest('schema'));
});

// covers R-ING-SLP-2, R-ING-SLP-3
test('parseLeague: Remember the TIGHTens rules', () => {
  const L = sl.parseLeague(fx('sleeper/league.json'), S);
  assert.equal(L.platform, 'sleeper');
  assert.equal(L.id, LEAGUE);
  assert.equal(L.season, '2026');
  assert.equal(L.kind, 'keeper');
  assert.deepEqual(L.keeper, { count: 1, cost_rule: null, deadline: null });
  assert.equal(L.teams, 12);
  assert.equal(L.scoring.rec, 0.5);
  assert.deepEqual(L.roster_slots, ['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'FLEX', 'K', 'DEF']);
  assert.equal(L.bench, 6);
  assert.equal(L.ir_slots, 2);
  // covers R-ING-SLP-8: doubtful is not IR-eligible in this league
  assert.deepEqual(L.ir_allows, ['cov', 'dnr', 'na', 'out', 'sus']);
  assert.equal(L.taxi_slots, 0);
  assert.equal(L.waiver.type, 'reverse');
  assert.equal(L.trade_deadline_week, 12);
  assert.equal(L.playoff_week_start, 15);
});

test('parseLeague: redraft, missing optional settings, unmapped codes', () => {
  const base = { league_id: '1', season: 2026, name: 'x', status: 'in_season', total_rosters: 10, scoring_settings: {}, roster_positions: ['QB', 'BN'] };
  const L = sl.parseLeague({ ...base, settings: { type: 0, waiver_type: 2, trade_deadline: 11, playoff_week_start: 15 } }, S);
  assert.equal(L.keeper, null);
  assert.deepEqual(L.ir_allows, []);
  assert.equal(L.waiver.type, 'faab');
  assert.deepEqual([L.waiver.budget, L.waiver.clear_days, L.waiver.day_of_week, L.playoff_teams, L.ir_slots, L.taxi_slots], [null, null, null, null, 0, 0]);
  assert.equal(L.season, '2026');
  assert.throws(() => sl.parseLeague({ ...base, settings: { type: 7, waiver_type: 2 } }, S), isIngest('unknown'));
  assert.throws(() => sl.parseLeague({ ...base, settings: { type: 0, waiver_type: 5 } }, S), isIngest('unknown'));
  assert.throws(() => sl.parseLeague({ ...base, settings: { type: 0, waiver_type: 2 } }, S), isIngest('schema'));
  assert.throws(() => sl.parseLeague({ ...base, settings: { type: 1, waiver_type: 2, trade_deadline: 1, playoff_week_start: 2 } }, S), /max_keepers/);
});

// covers R-ING-SLP-4
test('parseUsers', () => {
  const U = sl.parseUsers(fx('sleeper/users.json'));
  assert.equal(Object.keys(U).length, 12);
  assert.equal(U[JEFF].team_name, 'Team 2');
  assert.equal(sl.parseUsers([{ user_id: '1', display_name: 'a' }])['1'].team_name, null);
  assert.throws(() => sl.parseUsers({}), isIngest('schema'));
});

// covers R-ING-SLP-5
test('parseRosters: 12 teams, exactly one is Jeff', () => {
  const T = sl.parseRosters(fx('sleeper/rosters.json'), sl.parseUsers(fx('sleeper/users.json')), JEFF);
  assert.equal(T.length, 12);
  const me = T.find((t) => t.is_jeff);
  assert.equal(me.owner_name, 'user_2');
  assert.deepEqual(me.record, { wins: 5, losses: 3, ties: 0 });
  assert.equal(me.points_for, 1034.42);
  assert.equal(me.reserve.length, 2);
  assert.equal(me.starters.length, 10);
  assert.equal(me.players.length, 18);
  assert.throws(() => sl.parseRosters(fx('sleeper/rosters.json'), {}, 'nobody'), isIngest('owner'));
  assert.throws(() => sl.parseRosters({}, {}, JEFF), isIngest('schema'));
});

test('parseRosters: orphan team, co-owner, empty roster defaults', () => {
  const users = { 7: { user_id: '7', display_name: 'u7', team_name: null }, 9: { user_id: '9', display_name: 'u9', team_name: null } };
  const T = sl.parseRosters([
    { league_id: '1', roster_id: 1, owner_id: null, settings: { wins: 0, losses: 0 } },
    { league_id: '1', roster_id: 2, owner_id: '8', co_owners: ['7'], settings: { wins: 1, losses: 0, ties: 1, fpts: 10, waiver_position: 3, waiver_budget_used: 12 }, players: ['a'], starters: ['a'], reserve: [], taxi: ['b'], keepers: ['a'] },
    { league_id: '1', roster_id: 3, owner_id: '9', co_owners: null, settings: { wins: 0, losses: 1 } },
  ], users, '7');
  assert.equal(T[0].team_name, 'Team 1');
  assert.equal(T[0].owner_name, null);
  assert.deepEqual([T[0].players, T[0].starters, T[0].reserve, T[0].taxi, T[0].keepers], [[], [], [], [], []]);
  assert.deepEqual([T[0].points_for, T[0].waiver_position, T[0].faab_used], [0, null, 0]);
  assert.equal(T[1].is_jeff, true);
  assert.equal(T[1].team_name, 'Team 2');
  assert.deepEqual([T[1].points_for, T[1].faab_used, T[1].record.ties], [10, 12, 1]);
  assert.equal(T[2].is_jeff, false);
  assert.equal(T[2].team_name, 'u9');
  assert.equal(sl.parseRosters([{ league_id: '1', roster_id: 1, owner_id: '7', settings: { wins: 0, losses: 0 } }], users, '7')[0].is_jeff, true);
  assert.throws(() => sl.parseRosters([
    { league_id: '1', roster_id: 1, owner_id: '7', settings: { wins: 0, losses: 0 } },
    { league_id: '1', roster_id: 2, owner_id: '7', settings: { wins: 0, losses: 0 } },
  ], users, '7'), /found 2/);
});

// covers R-ING-SLP-6
test('parseMatchups: pairs by matchup_id; byes stay solo', () => {
  const M = sl.parseMatchups(fx('sleeper/matchups_w9.json'), 9);
  assert.equal(M.length, 6);
  assert.ok(M.every((m) => m.sides.length === 2 && m.week === 9 && typeof m.matchup_id === 'number'));
  const solo = sl.parseMatchups([{ roster_id: 2, points: 1 }, { roster_id: 3, points: 2, matchup_id: null, starters: ['x'], starters_points: [2] }], 1);
  assert.deepEqual(solo.map((m) => m.matchup_id), [null, null]);
  assert.deepEqual(solo[0].sides[0].starters, []);
  assert.deepEqual(solo[1].sides[0].starters_points, [2]);
  assert.throws(() => sl.parseMatchups({}, 1), isIngest('schema'));
  assert.throws(() => sl.parseMatchups([{ roster_id: 1 }], 1), isIngest('schema'));
});

// covers R-ING-SLP-7
test('parsePlayers: cross-platform ids, defenses, injuries', () => {
  const P = sl.parsePlayers(fx('sleeper/players_subset.json'));
  assert.ok(Object.keys(P).length > 150);
  const jax = P.JAX;
  assert.equal(jax.name, 'Jacksonville Jaguars');
  assert.equal(jax.pos, 'DEF');
  assert.equal(jax.espn_id, null);
  // Measured Nov 6: only 57 of 209 rostered players carry espn_id/yahoo_id in Sleeper's dump
  // (Puka Nacua, Brock Bowers have none), and names repeat (two Justin Jeffersons). So the
  // S4b crosswalk can't rely on these ids alone: it needs a name + team + position match.
  const withEspn = Object.values(P).filter((p) => p.espn_id);
  assert.equal(withEspn.length, 57);
  assert.ok(Object.values(P).filter((p) => p.yahoo_id).length > 0);
  const bare = sl.parsePlayers({ 1: { first_name: 'A' }, 2: { full_name: 'B C', espn_id: 5, yahoo_id: 6, position: 'WR', team: 'NE', injury_status: 'Out', fantasy_positions: ['WR'] } });
  assert.deepEqual(bare['1'], { hub_id: 'slp:1', sleeper_id: '1', espn_id: null, yahoo_id: null, name: 'A', pos: null, fantasy_positions: [], nfl_team: null, status: null });
  assert.equal(bare['2'].espn_id, '5');
  assert.equal(bare['2'].yahoo_id, '6');
  assert.equal(bare['2'].status, 'Out');
  for (const bad of [null, [], 'x']) assert.throws(() => sl.parsePlayers(bad), isIngest('schema'));
});
