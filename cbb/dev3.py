import json,sys,math;sys.path.insert(0,'.')
import numpy as np
from cbb import *
OVR.update({'West Florida':'West Florida','New Haven':'New Haven'})
H=json.load(open('data/hist.json'));kp=json.load(open('data/kp.json'));AD=json.load(open('data/arch_d.json'));ODDS=json.load(open('data/hist_odds.json'))
mp=Mapper([t['TeamName'] for t in kp['teams']])
def loc_lookup(fm,h,a):
    for x in fm or []:
        if (x['Home'],x['Visitor'])==(h,a): return x['Location'],False
        if (x['Home'],x['Visitor'])==(a,h): return x['Location'],True
    return None,False
rows=[]
for g in H['games']:
    a,h=mp(g['away']),mp(g['home'])
    if not a or not h: continue
    S=snapshot(AD[g['date']])
    if a not in S or h not in S: continue
    f=features(S,a,h);loc,rev=loc_lookup(H['fm'].get(g['date']),h,a)
    # KenPom location is from KenPom's listed home team's view; if reversed, 'Home'/'Semi-Home' belongs to the OTHER team
    if loc=='Home' and rev: loc='Home_rev'
    if loc=='Semi-Home' and rev: loc='Semi_rev'
    o=ODDS.get(g['id']);o=o if isinstance(o,dict) and o.get('spread') is not None and o.get('ou') else None
    rows.append(dict(id=g['id'],date=g['date'],neutral=g['neutral'],loc=loc,m=g['hs']-g['as_'],t=g['hs']+g['as_'],**f,
        mk_m=(-o['spread'] if o else None),mk_t=(o['ou'] if o else None)))
print(len(rows),'rows; with DK lines',sum(1 for r in rows if r['mk_m'] is not None))
import collections;print(collections.Counter(r['loc'] for r in rows))
def hmult(r,semi=0.5):
    l=r['loc']
    if l=='Home':return 1.0
    if l=='Neutral':return 0.0
    if l=='Semi-Home':return semi
    if l in('Home_rev','Semi_rev'):  # orientation reversed -> listing team is 'home' in KenPom's view: our 'home' is KenPom visitor
        return 0.0 if l=='Semi_rev' else 0.0
    return 0.0 if r['neutral'] else 1.0
