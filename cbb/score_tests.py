"""EXPLORATORY (post-hoc, proposed by the adversary audit after the registered test returned nothing): penalty-free score tests.
For each hypothesis feature block X: residual e = y - P_B0 (walk-forward, no refit), u_i = e_i * (x_i - mean x); week-clustered Wald chi2 of sum u.
Pooled across A-S2 and B by summing chi2 (df doubles). Reported with Holm over 11 and Bonferroni over 22 (registered + score family)."""
import json,gzip,math,os,sys,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import engine as E
rows=json.load(gzip.open(os.path.join(E.HERE,'data','dataset.json.gz'),'rt'))
def chi2_sf(x,df):
    a=df/2.0;x=x/2.0
    if x<=0: return 1.0
    # lower regularized gamma via series
    s=1.0/a;t=s;n=0
    while abs(t)>1e-14*abs(s) and n<10000: n+=1;t*=x/(a+n);s+=t
    P=s*math.exp(-x+a*math.log(x)-math.lgamma(a));return max(0.0,1-P)
def block(res,h,mask):
    R=[r for r,m in zip(res['R'],mask) if m];e=(res['y']-res['pb'])[mask]
    if h=='H8': e=(res['t']-res['tb'])[mask]
    if h=='H12': X=np.ones((len(R),1))
    elif h=='H11': pb=np.clip(res['pb'][mask],1e-3,1-1e-3);X=np.array([[math.log(r['q_h']/(1-r['q_h']))] for r in R])-np.log(pb/(1-pb))[:,None]
    else: X=np.array([E.feat(r,h) for r in R],float)
    if h!='H12': X=X-X.mean(0)
    U=X*e[:,None];wk=np.array([E.wk(r['date']) for r in R]);uw,inv=np.unique(wk,return_inverse=True)
    S=np.array([U[inv==i].sum(0) for i in range(len(uw))]);tot=S.sum(0);V=S.T@S
    stat=float(tot@np.linalg.pinv(V)@tot);return stat,X.shape[1],[float(t/math.sqrt(V[i,i])) for i,t in enumerate(tot)]
out={}
for h in E.HYP:
    if h=='H2b': continue
    st=0;df=0;zs={}
    for nm,smp,sel in(('A',True,lambda r,s:s=='S2'),('B',False,lambda r,s:True),('S3',True,lambda r,s:s=='S3')):
        rr=[r for r in rows if (r['book']=='DK')==smp];res=E.walk(rr,h);mk=np.array([sel(r,s) for r,s in zip(res['R'],res['season'])])
        a,p,z=block(res,h,mk);zs[nm]=(a,z)
        if nm!='S3': st+=a;df+=p
    pp=chi2_sf(st,df);out[h]=dict(chi2=st,df=df,p=pp,A_z=zs['A'][1],B_z=zs['B'][1],S3_z=zs['S3'][1]);print(h,'pooled chi2 %.1f df %d p %.4f | A z %s | B z %s | S3 z %s'%(st,df,pp,np.round(zs['A'][1],2),np.round(zs['B'][1],2),np.round(zs['S3'][1],2)),flush=True)
ps=[(h,v['p']) for h,v in out.items()];m=len(ps);o=sorted(range(m),key=lambda i:ps[i][1]);run=0
for rk,i in enumerate(o): run=max(run,(m-rk)*ps[i][1]);out[ps[i][0]]['holm11']=min(1,run);out[ps[i][0]]['bonf22']=min(1,ps[i][1]*22)
json.dump(out,open(os.path.join(E.HERE,'data','score_tests.json'),'w'),indent=1)
for h,v in sorted(out.items(),key=lambda kv:kv[1]['p']): print('%-4s p %.4f holm11 %.3f bonf22 %.3f'%(h,v['p'],v['holm11'],v['bonf22']))
