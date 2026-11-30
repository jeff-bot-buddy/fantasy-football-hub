"""EXPLORATORY (post-registration; cannot promote any hypothesis): early-season windows, H1 descriptives, calibration, Nov-29 flip analysis.
usage: python3 -I explore.py"""
import json,gzip,os,sys,math,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import engine as E
HERE=E.HERE
rows=json.load(gzip.open(os.path.join(HERE,'data','dataset.json.gz'),'rt'))
def hyg(r):
    q=r['q_h']
    if q is None: return False
    return (abs(r['L'])>=3 and (q-.5)*r['L']<0) or (abs(r['L'])<3 and (q>.97 or q<.03))
A=[r for r in rows if r['book']=='DK' and not hyg(r)];B=[r for r in rows if r['book']!='DK' and not hyg(r)]
def early(d,lo,hi): return lo<=d[5:]<=hi   # month-day window
out={};res_store={}
print('== EARLY-SEASON WINDOW (slate Nov 1 - Dec 7): one-sided z of mean D (base-alt logloss; H8 total MAE) ==')
print('%-5s %-22s %-22s %-22s'%('hyp','A-S3 (discovery)','A-S2 early','B early (S1+S2gap)'))
for h in E.HYP:
    ra=E.walk(A,h);rb=E.walk(B,h);res_store[h]=ra
    cells=[]
    for res,sel in((ra,lambda d,s:s=='S3'),(ra,lambda d,s:s=='S2' and early(d,'11-01','12-07')),(rb,lambda d,s:early(d,'11-01','12-07'))):
        mk=np.array([sel(d,s) for d,s in zip(res['date'],res['season'])])
        if mk.sum()<100: cells.append('n<100');continue
        p=E.summarize(res,h,mk,'x')['primary'];cells.append('n=%d mean %+.4f z %+.2f'%(p['n'],p['mean'],p['z']))
    print('%-5s %-22s %-22s %-22s'%(h,*cells),flush=True)
print('\n== H1 DESCRIPTIVE: DK/ESPNBET favorite win rate by |L| bucket (non-neutral) ==')
def fw(R,lo,hi):
    s=[r for r in R if lo<=abs(r['L'])<hi and not r['neutral']];w=[(r['m']>0)==(r['L']>0) for r in s]
    return (len(s),np.mean(w),math.sqrt(.25/len(s))) if s else (0,float('nan'),float('nan'))
for nm,R in(('A-S2',[r for r in A if r['season']=='S2']),('A-S3',[r for r in A if r['season']=='S3']),('B',B)):
    print(nm,' '.join('[%g-%g) n=%d %.3f(se %.3f)'%(lo,hi,*fw(R,lo,hi)[:1],*fw(R,lo,hi)[1:]) for lo,hi in((0,2),(2,4),(4,7),(7,12))))
print('\n== B0 mid-range calibration (full-sample logistic k*L; pooled by sample): predicted vs actual favorite win rate by |L| bucket ==')
for nm,R in(('A-S2',[r for r in A if r['season']=='S2']),('A-S3',[r for r in A if r['season']=='S3']),('B',B)):
    L=np.array([r['L'] for r in R]);y=np.array([r['m']>0 for r in R],float);k=E.fit_logit(L[:,None],y,np.zeros(1),False)[0]
    s=[]
    for lo,hi in((0,3),(3,6),(6,10),(10,15),(15,60)):
        mk=(abs(L)>=lo)&(abs(L)<hi);fav=np.where(L>0,y,1-y)[mk];pr=E.sig(k*abs(L[mk]))
        s.append('|L|[%g,%g) n=%d pred %.3f act %.3f'%(lo,hi,mk.sum(),pr.mean(),fav.mean()))
    print(nm,'k=%.3f'%k,'; '.join(s))
# Nov-29 flip analysis
miss=[('Dayton','Memphis'),('Maine','Niagara'),('UMass Lowell','Radford'),('Green Bay','North Dakota'),('New Mexico','Utah St.'),('Southern Miss','Grambling St.'),('SIUE','UTSA'),('Saint Louis','South Florida'),('LSU New Orleans','Florida Gulf Coast')]
print('\n== NOV-29 9 MISSES: P(actual winner) under B0 and each hypothesis (walk-forward, trained on games < 11/29) ==')
base=res_store['H12'];ids=[]
for h,a in miss:
    c=[i for i,r in enumerate(base['R']) if r['date']=='2026-11-29' and r['home']==h and r['away']==a]
    ids.append(c[0] if c else None)
print('matched',sum(i is not None for i in ids),'of 9')
def row(res,i):
    r=res['R'][i];y=res['y'][i];return res['pb'][i] if y else 1-res['pb'][i],res['pa'][i] if y else 1-res['pa'][i],r
hdr='%-30s %6s'%('game (home<-away) L','B0')+''.join('%7s'%h for h in E.HYP);print(hdr)
flips={h:0 for h in E.HYP};b0wins=0
for (h_,a_),i in zip(miss,ids):
    if i is None: print('%s v %s: not in A dataset'%(a_,h_));continue
    cells=[];r=base['R'][i]
    pb=row(base,i)[0];b0wins+=pb>0.5
    for h in E.HYP:
        res=res_store[h];j=[k for k,x in enumerate(res['R']) if x['id']==r['id']]
        if not j: cells.append('   n/a');continue
        pw=row(res,j[0])[1];cells.append('%7.2f'%pw);flips[h]+=(pw>0.5)
    print('%-30s %6.2f'%('%s<-%s %+.1f'%(h_[:10],a_[:10],r['L']),pb)+''.join(cells))
print('B0 picks the actual winner in',b0wins,'of 9 (these 9 were v2-model misses); alt picks winner:',flips)
