exec(open('dev3.py').read())
def sig(z): return 1/(1+np.exp(-z))
def fit_k(mg,y):   # logistic win prob = sig(k*margin), 1-D MLE by Newton
    k=0.15
    for _ in range(50):
        p=sig(k*mg);g=np.sum((y-p)*mg);h=-np.sum(p*(1-p)*mg*mg);k-=g/h if h else 0
    return k
def ols(X,y): b,*_=np.linalg.lstsq(X,y,rcond=None);return b
SEMI=0.5
def wf(model,rs_filter=None):
    ds=sorted({r['date'] for r in rows});out=[]
    for d in ds:
        tr=[r for r in rows if r['date']<d];te=[r for r in rows if r['date']==d]
        if len(tr)<250: continue
        pred=model(tr,te)
        for r,(pm,pt,p) in zip(te,pred): out.append((r,pm,pt,p))
    return out
def rep(nm,o,sub=None):
    if sub: o=[x for x in o if sub(x[0])]
    ma=np.array([x[0]['m'] for x in o]);ta=np.array([x[0]['t'] for x in o]);pm=np.array([x[1] for x in o]);pt=np.array([x[2] for x in o]);p=np.clip(np.array([x[3] for x in o]),.005,.995);y=ma>0
    print(f"{nm:<26} n={len(o)} marginMAE {np.mean(abs(ma-pm)):.3f} totMAE {np.mean(abs(ta-pt)):.3f} totBias {np.mean(ta-pt):+.2f} acc {np.mean((p>.5)==y):.3f} logloss {-np.mean(np.where(y,np.log(p),np.log(1-p))):.4f} brier {np.mean((p-y)**2):.4f}")
    return o
def hm(r,semi=SEMI): return hmult(r,semi)
def X_model(rs,semi=SEMI): return np.array([[r['m0'],hm(r,semi)] for r in rs])
# A: v2-like
def mA(tr,te):
    mu=np.array([hm(r) for r in tr]);m0=np.array([r['m0'] for r in tr]);m=np.array([r['m'] for r in tr]);hca=np.sum(mu*(m-m0))/np.sum(mu*mu)
    X=np.array([[1,r['t0']] for r in tr]);c=ols(X,[r['t'] for r in tr]);res=m-m0-hca*mu;k=fit_k(m0+hca*mu,(m>0).astype(float))
    return [(r['m0']+hca*hm(r),c[0]+c[1]*r['t0']-1.0,sig(k*(r['m0']+hca*hm(r)))) for r in te]
# B: free slope + hca, logistic calibrated
def mB(tr,te):
    b=ols(X_model(tr),[r['m'] for r in tr]);m=np.array([r['m'] for r in tr]);pm=X_model(tr)@b;k=fit_k(pm,(m>0).astype(float))
    c=ols(np.array([[1,r['t0']] for r in tr]),[r['t'] for r in tr])
    return [(X_model([r])[0]@b,c[0]+c[1]*r['t0'],sig(k*(X_model([r])[0]@b))) for r in te]
# C: market only (only rows with market); logistic cal on line
def mC(tr,te):
    T=[r for r in tr if r['mk_m'] is not None];m=np.array([r['m'] for r in T]);mk=np.array([r['mk_m'] for r in T]);k=fit_k(mk,(m>0).astype(float))
    return [((r['mk_m'] if r['mk_m'] is not None else np.nan),(r['mk_t'] if r['mk_t'] is not None else np.nan),sig(k*(r['mk_m'] if r['mk_m'] is not None else 0))) for r in te]
# D: blend model(B) + market via OLS on training games with market
def mD(tr,te):
    T=[r for r in tr if r['mk_m'] is not None]
    b=ols(X_model(T),[r['m'] for r in T]);pmT=X_model(T)@b
    Xb=np.column_stack([pmT,[r['mk_m'] for r in T]]);w=ols(Xb,[r['m'] for r in T])   # margin ~ w1*pm + w2*mk
    m=np.array([r['m'] for r in T]);k=fit_k(Xb@w,(m>0).astype(float))
    c=ols(np.column_stack([[1]*len(T),[r['t0'] for r in T],[r['mk_t'] for r in T]]),[r['t'] for r in T])
    out=[]
    for r in te:
        pmr=X_model([r])[0]@b
        if r['mk_m'] is None: out.append((pmr,c[0]+c[1]*r['t0']+c[2]*np.mean([x['mk_t'] for x in T]),sig(k*pmr)));continue
        mg=w[0]*pmr+w[1]*r['mk_m'];out.append((mg,c[0]+c[1]*r['t0']+c[2]*r['mk_t'],sig(k*mg)))
    return out
oA=rep('A v2-like (slope1,fix hca)',wf(mA));oB=rep('B free slope+logit cal',wf(mB))
oC=wf(mC);oC=[x for x in oC if not np.isnan(x[1])];rep('C DK market only',oC);oD=rep('D model+DK blend (OLS)',wf(mD))
print('\nWeights (final fit on all):')
T=rows;b=ols(X_model(T),[r['m'] for r in T]);print(' B slope %.3f hca %.3f'%tuple(b))
Tm=[r for r in rows if r['mk_m'] is not None];pmT=X_model(Tm)@b;w=ols(np.column_stack([pmT,[r['mk_m'] for r in Tm]]),[r['m'] for r in Tm]);print(' blend margin = %.3f*model + %.3f*DK  (sum %.3f)'%(w[0],w[1],w.sum()))
c=ols(np.column_stack([[1]*len(Tm),[r['t0'] for r in Tm],[r['mk_t'] for r in Tm]]),[r['t'] for r in Tm]);print(' blend total = %.2f + %.3f*model_t0 + %.3f*DK_total'%tuple(c))
print('\nCalibration (D blend win prob) OOS:')
for lo,hi in((0,.1),(.1,.25),(.25,.4),(.4,.6),(.6,.75),(.75,.9),(.9,.97),(.97,1.01)):
    s=[x for x in oD if lo<=x[3]<hi]
    if s: print(f"  p {lo:.2f}-{hi:.2f} n={len(s):4d} pred {np.mean([x[3] for x in s]):.3f} actual {np.mean([x[0]['m']>0 for x in s]):.3f}")
print('\nSemi-home multiplier check: mean OOS residual (act - B pred, margin) by loc type')
for L in ('Home','Neutral','Semi-Home','Semi_rev','Home_rev'):
    s=[x for x in oB if x[0]['loc']==L]
    if s: print(f"  {L:10s} n={len(s):4d} resid {np.mean([x[0]['m']-x[1] for x in s]):+.2f}")
