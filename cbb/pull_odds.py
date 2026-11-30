import json,subprocess,sys,concurrent.futures as cf;sys.path.insert(0,'.')
from cbb import *
H=json.load(open('data/hist.json'));kp=json.load(open('data/kp.json'));mp=Mapper([t['TeamName'] for t in kp['teams']])
ids=[g['id'] for g in H['games'] if mp(g['away']) and mp(g['home'])]
def f(i):
    for _ in range(3):
        try:
            j=json.loads(subprocess.check_output(['curl','-s','--max-time','40','https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary?event='+i]))
            po=j.get('pickcenter') or []
            if not po: return i,None
            p=po[0];ho=p.get('homeTeamOdds') or {};ao=p.get('awayTeamOdds') or {}
            return i,dict(prov=(p.get('provider') or {}).get('name'),spread=p.get('spread'),ou=p.get('overUnder'),ml_h=ho.get('moneyLine'),ml_a=ao.get('moneyLine'))
        except Exception as e: pass
    return i,'ERR'
with cf.ThreadPoolExecutor(10) as ex: out=dict(ex.map(f,ids))
json.dump(out,open('data/hist_odds.json','w'))
print('done',len(out),'with odds',sum(1 for v in out.values() if isinstance(v,dict)),'err',sum(1 for v in out.values() if v=='ERR'))
