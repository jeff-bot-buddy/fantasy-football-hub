"""Backfill historical CBB data (resumable). Raw caches -> cbb/data/raw (gitignored).
Stages: sb (ESPN scoreboards), kp (KenPom archive+fanmatch per date), sum (ESPN summary: DK open/close lines + box score).
Leakage rules: KenPom archive d = ratings through d-1 (verified: teams playing on d change between d and d+1 snapshots).
All *Final / end-of-season fields are DROPPED at ingest. Nothing on/after 2026-11-30 is fetched (v3 slate frozen).
usage: python3 -I backfill.py sb|kp|sum
"""
import json, os, subprocess, sys, time, datetime as dt, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, 'data', 'raw')
for s in ('sb', 'kp', 'fm', 'sum', 'core'): os.makedirs(os.path.join(RAW, s), exist_ok=True)
SEASONS = {'S1': ('2024-11-01', '2025-04-08'), 'S2': ('2025-11-01', '2026-04-08'), 'S3': ('2026-11-01', '2026-11-29')}
ESPN = 'https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/'
def dates():
    for a, b in SEASONS.values():
        d, e = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
        while d <= e: yield d.isoformat(); d += dt.timedelta(days=1)
def curl(url, tries=4):
    for i in range(tries):
        try:
            out = subprocess.check_output(['curl', '-s', '--max-time', '60', url]); return json.loads(out)
        except Exception: time.sleep(1.5 * (i + 1))
    return None
def run(fn, items, n=12):
    done = 0
    with cf.ThreadPoolExecutor(n) as ex:
        for _ in ex.map(fn, items):
            done += 1
            if done % 200 == 0: print(done, '/', len(items), flush=True)
def sb(d):
    p = os.path.join(RAW, 'sb', d + '.json')
    if os.path.exists(p): return
    j = curl(ESPN + 'scoreboard?dates=' + d.replace('-', '') + '&limit=500&groups=50')
    if j is None: return
    out = []
    for e in j.get('events', []):
        c = e['competitions'][0]; st = c['status']['type']
        cs = {x['homeAway']: x for x in c['competitors']}
        if 'home' not in cs or 'away' not in cs: continue
        out.append(dict(id=e['id'], slate=d, start=e['date'], status=st['name'], period=c['status'].get('period'),
            neutral=bool(c.get('neutralSite')), conf=bool(c.get('conferenceCompetition')),
            notes=[n.get('headline') for n in c.get('notes', [])], ctype=(c.get('type') or {}).get('abbreviation'),
            away=cs['away']['team']['location'], home=cs['home']['team']['location'],
            away_id=cs['away']['team']['id'], home_id=cs['home']['team']['id'],
            as_=cs['away'].get('score'), hs=cs['home'].get('score')))
    json.dump(out, open(p, 'w'))
def kp(d):
    p = os.path.join(RAW, 'kp', d + '.json')
    if not os.path.exists(p):
        j = curl('https://kenpom.com/api.php?endpoint=archive&d=' + d)
        if isinstance(j, list):
            keep = ('TeamName', 'ConfShort', 'AdjEM', 'RankAdjEM', 'AdjOE', 'AdjDE', 'AdjTempo', 'Preseason', 'Season', 'Seed', 'Event')
            json.dump([{k: r.get(k) for k in keep} for r in j], open(p, 'w'))
    p = os.path.join(RAW, 'fm', d + '.json')
    if not os.path.exists(p):
        j = curl('https://kenpom.com/api.php?endpoint=fanmatch&d=' + d)
        if isinstance(j, list): json.dump(j, open(p, 'w'))
def summ(i):
    p = os.path.join(RAW, 'sum', i + '.json')
    if os.path.exists(p): return
    j = curl(ESPN + 'summary?event=' + i)
    if j is None: return
    out = dict(id=i, pc=None, box=None)
    pcs = j.get('pickcenter') or []
    for pc in pcs:
        if (pc.get('provider') or {}).get('name') == 'DraftKings':
            g = lambda *ks: _dig(pc, ks)
            out['pc'] = dict(spread=pc.get('spread'), ou=pc.get('overUnder'), details=pc.get('details'),
                ml_h=(pc.get('homeTeamOdds') or {}).get('moneyLine'), ml_a=(pc.get('awayTeamOdds') or {}).get('moneyLine'),
                fav_open_h=(pc.get('homeTeamOdds') or {}).get('favoriteAtOpen'),
                sp_open=g('pointSpread', 'home', 'open', 'line'), sp_close=g('pointSpread', 'home', 'close', 'line'),
                sp_open_odds=g('pointSpread', 'home', 'open', 'odds'), sp_close_odds=g('pointSpread', 'home', 'close', 'odds'),
                spa_close_odds=g('pointSpread', 'away', 'close', 'odds'),
                tot_open=g('total', 'over', 'open', 'line'), tot_close=g('total', 'over', 'close', 'line'),
                ml_h_open=g('moneyline', 'home', 'open', 'odds'), ml_h_close=g('moneyline', 'home', 'close', 'odds'),
                ml_a_open=g('moneyline', 'away', 'open', 'odds'), ml_a_close=g('moneyline', 'away', 'close', 'odds'))
            break
    try:
        bx = {}
        for t in j['boxscore']['teams']:
            bx[t['homeAway']] = {s['name']: s['displayValue'] for s in t['statistics']}
        out['box'] = bx
    except Exception: pass
    try: out['att'] = j['gameInfo'].get('attendance')
    except Exception: pass
    json.dump(out, open(p, 'w'))
def core(i):
    p = os.path.join(RAW, 'core', i + '.json')
    if os.path.exists(p): return
    j = curl('https://sports.core.api.espn.com/v2/sports/basketball/leagues/mens-college-basketball/events/%s/competitions/%s/odds' % (i, i))
    if j is None: return
    out = {}
    for it in j.get('items', []):
        pid = (it.get('provider') or {}).get('id')
        if pid not in ('58', '100'): continue   # 59 = ESPN Bet LIVE odds (in-game) -> never use
        for k in ('links', '$ref'): it.pop(k, None)
        for k in ('awayTeamOdds', 'homeTeamOdds'): (it.get(k) or {}).pop('team', None)
        out[pid] = it
    json.dump(out, open(p, 'w'))
def _dig(d, ks):
    for k in ks:
        if not isinstance(d, dict): return None
        d = d.get(k)
    return d
if __name__ == '__main__':
    st = sys.argv[1]
    if st == 'sb': run(sb, list(dates()))
    elif st == 'kp': run(kp, list(dates()), 8)
    elif st == 'sum':
        ids = [x.strip() for x in open(os.path.join(HERE, 'data', 'sum_ids.txt'))]; run(summ, ids, 14)
    elif st == 'core':
        ids = [x.strip() for x in open(os.path.join(HERE, 'data', 'core_ids.txt'))]; run(core, ids, 14)
    print('stage', st, 'done')
