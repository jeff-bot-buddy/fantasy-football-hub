# Common data model

Filled in as each adapter lands. ✅ = populated by an adapter today. Platform-native values (e.g. scoring stat keys) are kept raw until S4a maps them.

## League ✅ Sleeper (`ingest/sleeper.js` → `parseLeague`)
| Field | Type | Sleeper source |
|---|---|---|
| platform | `'sleeper' \| 'espn' \| 'yahoo'` | constant |
| id, season, name, status | string | `league_id`, `season`, `name`, `status` |
| kind | `redraft \| keeper \| dynasty` | `settings.type` via `S.sleeper_league_types` |
| teams | int | `total_rosters` |
| scoring | `{stat_key: pts}` (platform keys) | `scoring_settings` |
| roster_slots | string[] (starters, in order) | `roster_positions` minus `BN` |
| bench, ir_slots, taxi_slots | int | count of `BN`, `settings.reserve_slots`, `settings.taxi_slots` |
| ir_allows | string[] injury tags allowed on IR | `settings.reserve_allow_*` = 1 |
| keeper | `{count, cost_rule, deadline}` or null | `settings.max_keepers`; cost_rule/deadline from Jeff (S4b) |
| waiver | `{type: faab\|reverse\|rolling, budget, clear_days, day_of_week}` | `settings.waiver_*` via `S.sleeper_waiver_types` |
| trade_deadline_week, playoff_week_start, playoff_teams | int | `settings.*` |

## Team ✅ Sleeper (`parseRosters`)
`{league_id, team_id, owner_id, owner_name, team_name, is_jeff, players[], starters[], reserve[], taxi[], keepers[], record{wins,losses,ties}, points_for, points_against, waiver_position, faab_used}`. Exactly one team per league is Jeff's (`config/leagues.json` → `my_user_id`), or ingest stops.

## Matchup ✅ Sleeper (`parseMatchups`)
`{week, matchup_id|null, sides:[{team_id, points, starters[], starters_points[]}]}`.

## Player ✅ Sleeper (`parsePlayers`)
`{hub_id, sleeper_id, espn_id|null, yahoo_id|null, name, pos, fantasy_positions[], nfl_team, status}`. `hub_id` = `slp:<sleeper_id>` for now.
**Finding (Nov 6):** only 57 of 209 rostered players have `espn_id`/`yahoo_id` in Sleeper's dump, defenses never do, and names repeat. The S4b crosswalk must match on name + team + position and treat the ids as a bonus.

## Planned
- `Transaction{league_id, ts_utc, kind, players}`, `Move{id, kind: lineup|add_drop|claim|trade_offer, league_id, payload, status, created_utc}`.
- S4a checklist per league: superflex/2QB, IDP, TE premium, fractional PPR, bonuses, IR slots, position maxes, per-game lock, waiver timing, playoff end week (17 vs 18).
