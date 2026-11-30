import json,subprocess,hashlib,datetime as dt,sys
exec(open('wf3.py').read().split("oA=rep")[0])
def get(u): return json.loads(subprocess.check_output(['curl','-s','--max-time','60',u]))
now=dt.datetime.now(dt.timezone.utc)
cur=get('https://kenpom.com/api.php?endpoint=ratings&y=2027');S=snapshot(cur);through=cur[0]['DataThrough']
fmL=get('https://kenpom.com/api.php?endpoint=fanmatch&d=2026-11-30')
sb=get('https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard?dates=20261130&groups=50&limit=400')
# ---- fit on all history (archive(d) snapshots; DK lines)
b=ols(X_model(rows),[r['m'] for r in rows]);slope,hca=b
Tm=[r for r in rows if r['mk_m'] is not None]
lam=float(np.sum([r['mk_m']*r['m'] for r in Tm])/np.sum([r['mk_m']**2 for r in Tm]))          # margin ~ lam*DK (model weight fitted ~0 -> dropped)
k_mk=fit_k(np.array([lam*r['mk_m'] for r in Tm]),np.array([r['m']>0 for r in Tm],float))
k_md=fit_k(X_model(rows)@b,np.array([r['m']>0 for r in rows],float))
ct=ols(np.column_stack([[1]*len(Tm),[r['t0'] for r in Tm],[r['mk_t'] for r in Tm]]),[r['t'] for r in Tm])
ct0=ols(np.array([[1,r['t0']] for r in rows]),[r['t'] for r in rows])
params=dict(slope=float(slope),hca=float(hca),lam=lam,k_market=float(k_mk),k_model=float(k_md),blend_total=[float(x) for x in ct],model_total=[float(x) for x in ct0])
print('params',{k:(round(v,4) if not isinstance(v,list) else [round(x,3) for x in v]) for k,v in params.items()})
def ml(p): p=min(max(p,.005),.995);return round(-100*p/(1-p)) if p>=.5 else round(100*(1-p)/p)
avg=league_avgs(S);out=[];unm=[]
for e in sb['events']:
    c=e['competitions'][0];h=[x for x in c['competitors'] if x['homeAway']=='home'][0];a=[x for x in c['competitors'] if x['homeAway']=='away'][0]
    hn,an=mp(h['team']['location']),mp(a['team']['location'])
    o=(c.get('odds') or [{}])[0];dk_s=o.get('spread');dk_t=o.get('overUnder')
    mlh=((o.get('moneyline') or {}).get('home') or {}).get('close',{}).get('odds');mla=((o.get('moneyline') or {}).get('away') or {}).get('close',{}).get('odds')
    r=dict(id=e['id'],tip_utc=e['date'],away=a['team']['displayName'],home=h['team']['displayName'],neutral=c['neutralSite'],status=e['status']['type']['name'],
           dk=dict(spread_home=dk_s,total=dk_t,ml_home=mlh,ml_away=mla,provider=(o.get('provider') or {}).get('name')))
    if not(hn and an and hn in S and an in S): r.update(model=False,reason='non-D1 / no KenPom rating');unm.append((h['team']['location'],a['team']['location']));out.append(r);continue
    f=features(S,an,hn,avg);loc,rev=loc_lookup(fmL,hn,an);rr=dict(loc=('Home_rev' if (loc=='Home' and rev) else 'Semi_rev' if (loc=='Semi-Home' and rev) else loc),neutral=c['neutralSite'])
    mult=hmult(rr);pm_model=slope*f['m0']+hca*mult;pt_model=ct0[0]+ct0[1]*f['t0']
    if dk_s is not None and dk_t:
        mg=lam*(-dk_s);tot=ct[0]+ct[1]*f['t0']+ct[2]*dk_t;p=float(sig(k_mk*mg));src='market-anchored (DK line; KenPom model weight fitted ~0)'
    else:
        mg=pm_model;tot=pt_model;p=float(sig(k_md*mg));src='model-only (no DK line)'
    r.update(model=True,source=src,loc=loc,orient_reversed=rev,hca_mult=mult,pm_model=round(float(pm_model),1),pt_model=round(float(pt_model),1),
             pred_margin_home=round(float(mg),1),pred_spread_home=round(float(-mg),1),pred_total=round(float(tot),1),p_home=round(p,4),fair_ml_home=ml(p),fair_ml_away=ml(1-p),
             kenpom_fm=next(({'home':x['HomePred'],'away':x['VisitorPred'],'hwp':x['HomeWP']} for x in fmL if (x['Home'],x['Visitor'])==(hn,an)),None))
    out.append(r)
doc=dict(version='v3',captured_utc=now.isoformat(),kenpom_data_through=through,slate='NCAAM 2026-11-30 (ET)',params=params,predictions=out,
         note='Predictions frozen before first tip (17:00Z). DK lines are the morning ESPN/DraftKings lines at capture time, not closing.')
s=json.dumps(doc,indent=1,sort_keys=True);open('data/predictions_v3_2026-11-30_FROZEN.json','w').write(s)
print('KenPom',through,'| captured',now.isoformat(),'| sha256',hashlib.sha256(s.encode()).hexdigest()[:16],'| unmodeled',unm)
print(f"{'game':50s}{'pred sprd H':>12}{'DK':>7}{'pred tot':>9}{'DK':>7}{'P(H)':>6}{'fairML H/A':>12}  src")
for r in out:
    lab=f"{r['away'][:23]} @ {r['home'][:22]}"+(' N' if r['neutral'] else '')
    if not r['model']: print(f"{lab:50s} NO MODEL ({r['reason']}) DK {r['dk']['spread_home']} {r['dk']['total']}");continue
    print(f"{lab:50s}{r['pred_spread_home']:>+12.1f}{str(r['dk']['spread_home']):>7}{r['pred_total']:>9.1f}{str(r['dk']['total']):>7}{r['p_home']:>6.2f}{r['fair_ml_home']:>+7d}/{r['fair_ml_away']:>+5d}  {'MKT' if r['source'].startswith('market') else 'MODEL-ONLY'} (kp {r['pm_model']:+.1f}/{r['pt_model']:.0f}, loc {r['loc']})")
