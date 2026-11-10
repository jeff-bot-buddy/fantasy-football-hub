'use strict';
// Live smoke run: node tools/smoke_sleeper.js [--league <id>] [--week <n>]
// Prints league rules, Jeff's roster and this week's matchup so Jeff can check them against
// the Sleeper app. Defaults to every Sleeper league in config/leagues.json.
const { validate } = require('../rules/settings');
const sl = require('../ingest/sleeper');
const { pullLeague } = require('./sleeper_live');
const cfg = require('../config/leagues.json');

function arg(name) { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : null; }

async function main() {
  const S = validate();
  const only = arg('league');
  const week = arg('week') ? Number(arg('week')) : null;
  for (const lg of cfg.sleeper.filter((l) => !only || l.league_id === only)) {
    const raw = await pullLeague(lg.league_id, week);
    const league = sl.parseLeague(raw.league, S);
    const users = sl.parseUsers(raw.users);
    const teams = sl.parseRosters(raw.rosters, users, lg.my_user_id);
    const players = sl.parsePlayers(raw.players);
    const matchups = sl.parseMatchups(raw.matchups, raw.week);
    const nm = (id) => (players[id] ? players[id].name + ' (' + players[id].pos + (players[id].status ? ', ' + players[id].status : '') + ')' : id);
    const me = teams.find((t) => t.is_jeff);
    const sc = league.scoring;
    console.log('== ' + league.name + ' (' + league.season + ', ' + league.kind + ', ' + league.teams + ' teams)');
    console.log('scoring: rec ' + sc.rec + ', pass_td ' + sc.pass_td + ', pass_yd ' + sc.pass_yd + ', rush_yd ' + sc.rush_yd + ', bonus_rec_te ' + (sc.bonus_rec_te || 0));
    console.log('slots: ' + league.roster_slots.join(' ') + ' + ' + league.bench + ' BN, ' + league.ir_slots + ' IR');
    console.log('waivers: ' + league.waiver.type + ' | trade deadline wk ' + league.trade_deadline_week + ' | playoffs from wk ' + league.playoff_week_start + ' | keepers ' + (league.keeper ? league.keeper.count : 0));
    console.log('Jeff: ' + me.team_name + ' (' + me.owner_name + ') ' + me.record.wins + '-' + me.record.losses + ', PF ' + me.points_for);
    console.log('  starters: ' + me.starters.map(nm).join(', '));
    console.log('  bench: ' + me.players.filter((p) => !me.starters.includes(p) && !me.reserve.includes(p)).map(nm).join(', '));
    console.log('  IR: ' + (me.reserve.map(nm).join(', ') || 'none'));
    const m = matchups.find((x) => x.sides.some((s) => s.team_id === me.team_id));
    const opp = m && m.sides.find((s) => s.team_id !== me.team_id);
    const oppTeam = opp && teams.find((t) => t.team_id === opp.team_id);
    console.log('week ' + raw.week + ' vs ' + (oppTeam ? oppTeam.team_name : 'none') + ': ' + m.sides.map((s) => s.points).join(' - '));
  }
}

main().catch((e) => { console.error(e.message); process.exit(1); });
