'use strict';
// Pulls one Sleeper league live (shared by smoke + capture). Returns raw payloads.
const path = require('path');
const { validate } = require('../rules/settings');
const { urls } = require('../ingest/sleeper');
const { getJson, cachedJson } = require('./lib/fetch');

async function pullLeague(leagueId, week) {
  const S = validate();
  const o = { minIntervalMs: S.fetch_min_interval_ms };
  const state = await getJson(urls.state(), o);
  const wk = week || state.week;
  return {
    state,
    week: wk,
    league: await getJson(urls.league(leagueId), o),
    users: await getJson(urls.users(leagueId), o),
    rosters: await getJson(urls.rosters(leagueId), o),
    matchups: await getJson(urls.matchups(leagueId, wk), o),
    players: await cachedJson(urls.players(), path.join(__dirname, '..', '.cache', 'sleeper_players.json'), S.sleeper_players_max_age_h, o),
  };
}

module.exports = { pullLeague };
