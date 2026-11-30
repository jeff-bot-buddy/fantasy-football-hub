"""Score frozen v3 predictions for the 2026-11-30 NCAAM slate. Usage: python3 -I score3.py <frozen.json>"""
import json,sys,math,subprocess,hashlib,numpy as np
raw=open(sys.argv[1]).read();D=json.loads(raw);P=D['predictions'];print('frozen sha256',hashlib.sha256(raw.encode()).hexdigest()[:16],'| captured',D['captured_utc'])
get=lambda u:json.loads(subprocess.check_output(['curl','-s','--max-time','60',u]))
sb=get('https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard?dates=20261130&groups=50&limit=400')
R={}
for e in sb['events']:
    c=e['competitions'][0];h=[x for x in c['competitors'] if x['homeAway']=='home'][0];a=[x for x in c['competitors'] if x['homeAway']=='away'][0]
    R[e['id']]=dict(status=e['status']['type']['name'],h=int(h['score'] or 0),a=int(a['score'] or 0))
sig=lambda z:1/(1+math.exp(-z))
am=lambda o:None if o is None else (-o/(-o+100) if o<0 else 100/(o+100))
rows=[]
for r in P:
    x=R.get(r['id'])
    if not r.get('model') or not x or x['status']!='STATUS_FINAL': continue
    j=get('https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary?event='+r['id']);po=(j.get('pickcenter') or [{}])[0]
    ho=po.get('homeTeamOdds') or {};ao=po.get('awayTeamOdds') or {}
    rows.append(dict(r,m=x['h']-x['a'],t=x['h']+x['a'],cl_s=po.get('spread'),cl_t=po.get('overUnder'),cl_mh=ho.get('moneyLine'),cl_ma=ao.get('moneyLine'),fin=f"{x['a']}-{x['h']}"))
pend=[(r['away'],r['home'],R.get(r['id'],{}).get('status')) for r in P if r.get('model') and R.get(r['id'],{}).get('status')!='STATUS_FINAL']
print('scored',len(rows),'of',sum(1 for r in P if r.get('model')),'modeled | not final:',pend)
m=np.array([r['m'] for r in rows]);t=np.array([r['t'] for r in rows]);pm=np.array([r['pred_margin_home'] for r in rows]);pt=np.array([r['pred_total'] for r in rows]);p=np.clip([r['p_home'] for r in rows],.005,.995);y=m>0
print(f"v3 margin MAE {np.mean(abs(m-pm)):.2f} bias {np.mean(m-pm):+.2f} | total MAE {np.mean(abs(t-pt)):.2f} bias {np.mean(t-pt):+.2f}")
C=[r for r in rows if r['cl_s'] is not None and r['cl_t']]
if C:
    cs=np.array([-r['cl_s'] for r in C]);ct=np.array([r['cl_t'] for r in C]);mm=np.array([r['m'] for r in C]);tt=np.array([r['t'] for r in C])
    print(f"vs DK CLOSE (n={len(C)}): margin MAE v3 {np.mean(abs(mm-np.array([r['pred_margin_home'] for r in C]))):.2f} | DK close {np.mean(abs(mm-cs)):.2f} | total MAE v3 {np.mean(abs(tt-np.array([r['pred_total'] for r in C]))):.2f} | DK close {np.mean(abs(tt-ct)):.2f}")
    w=l=0
    for r in C:
        line=-r['cl_s'];d=r['pred_margin_home']-line
        if abs(d)<0.5 or r['m']==line: continue
        (w:=w+1) if ((d>0)==(r['m']>line)) else (l:=l+1)
    print(f"ATS vs close where v3 differs >=0.5 from close: {w}-{l}  (v3 = morning line*{D['params']['lam']:.3f}; this is mostly 'did the line move toward the result')")
print(f"win prob: SU {np.mean((np.array(p)>.5)==y):.0%} ({int(np.sum((np.array(p)>.5)==y))}/{len(y)}) logloss {-np.mean(np.where(y,np.log(p),np.log(1-np.array(p)))):.4f} brier {np.mean((np.array(p)-y)**2):.4f}")
N=[r for r in rows if r['cl_mh'] and r['cl_ma']]
if N:
    nv=[am(r['cl_mh'])/(am(r['cl_mh'])+am(r['cl_ma'])) for r in N];yy=np.array([r['m']>0 for r in N]);q=np.clip(nv,.005,.995);pp=np.clip([r['p_home'] for r in N],.005,.995)
    print(f"  on {len(N)} games w/ close ML: v3 logloss {-np.mean(np.where(yy,np.log(pp),np.log(1-pp))):.4f} vs DK no-vig {-np.mean(np.where(yy,np.log(q),np.log(1-q))):.4f}")
print(f"\n{'game':46s}{'final A-H':>10}{'v3 sprd':>8}{'DK am':>7}{'DK cl':>7}{'v3 tot':>7}{'DK cl':>7}{'P(H)':>6}  SU")
for r in rows:
    print(f"{r['away'][:21]+' @ '+r['home'][:21]:46s}{r['fin']:>10}{r['pred_spread_home']:>+8.1f}{str(r['dk']['spread_home']):>7}{str(r['cl_s']):>7}{r['pred_total']:>7.1f}{str(r['cl_t']):>7}{r['p_home']:>6.2f}  {'✓' if (r['p_home']>.5)==(r['m']>0) else '✗'}")
