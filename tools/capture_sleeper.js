'use strict';
// Saves scrubbed Sleeper fixtures: node tools/capture_sleeper.js [--league <id>] [--week <n>]
// Scrub: display names → user_N, team names → Team N, avatars/metadata dropped. The players
// dump is cut to the players on the league's rosters (the full file is ~14 MB).
const fs = require('fs');
const path = require('path');
const { pullLeague } = require('./sleeper_live');
const cfg = require('../config/leagues.json');

function arg(name) { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : null; }

async function main() {
  const lg = cfg.sleeper.find((l) => !arg('league') || l.league_id === arg('league'));
  const raw = await pullLeague(lg.league_id, arg('week') ? Number(arg('week')) : null);
  const out = path.join(__dirname, '..', 'fixtures', 'sleeper');
  fs.mkdirSync(out, { recursive: true });
  const users = raw.users.map((u, i) => ({ user_id: u.user_id, display_name: 'user_' + (i + 1), is_owner: u.is_owner, metadata: { team_name: 'Team ' + (i + 1) } }));
  const rosters = raw.rosters.map((r) => { const c = Object.assign({}, r); delete c.metadata; delete c.player_map; return c; });
  // Whitelist: the league payload also carries chat fields (last message, author name).
  const league = {};
  for (const k of ['league_id', 'name', 'season', 'season_type', 'sport', 'status', 'total_rosters', 'roster_positions', 'scoring_settings', 'settings', 'previous_league_id', 'draft_id']) league[k] = raw.league[k];
  const keep = new Set();
  raw.rosters.forEach((r) => (r.players || []).concat(r.reserve || []).forEach((p) => keep.add(p)));
  const players = {};
  for (const id of keep) {
    const p = raw.players[id];
    if (p) players[id] = { player_id: id, full_name: p.full_name, first_name: p.first_name, last_name: p.last_name, position: p.position, fantasy_positions: p.fantasy_positions, team: p.team, injury_status: p.injury_status, espn_id: p.espn_id, yahoo_id: p.yahoo_id };
  }
  const w = (n, d) => fs.writeFileSync(path.join(out, n + '.json'), JSON.stringify(d, null, 1) + '\n');
  w('state', raw.state); w('league', league); w('users', users); w('rosters', rosters);
  w('matchups_w' + raw.week, raw.matchups); w('players_subset', players);
  console.log('fixtures written for week ' + raw.week + ': ' + Object.keys(players).length + ' players');
}

main().catch((e) => { console.error(e.message); process.exit(1); });
