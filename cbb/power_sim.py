"""Power simulation for H1 (EXPLORATORY harness calibration): simulate outcomes from the DK sample with a known near-pick'em favorite bias; count detections in A-S2.
usage: python3 -I power_sim.py <nsim>"""
import json,gzip,os,sys,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import engine as E
rows=[r for r in json.load(gzip.open(os.path.join(E.HERE,'data','dataset.json.gz'),'rt')) if r['book']=='DK']
k=0.15;nsim=int(sys.argv[1]);out={}
for beta in(-0.32,-0.16):   # approx -8pt and -4pt shift of favorite win prob in |L|<2 non-neutral games
    zs=[]
    for s in range(nsim):
        rng=np.random.default_rng(500+s);sim=[]
        for r in rows:
            z=k*r['L']+beta*E.feat(r,'H1')[0];y=rng.random()<1/(1+np.exp(-z));q=dict(r);q['m']=1 if y else -1;sim.append(q)
        res=E.walk(sim,'H1');mk=np.array([x=='S2' for x in res['season']])
        zs.append(E.summarize(res,'H1',mk,'sim')['primary']['z'])
    zs=np.array(zs);out[str(beta)]=dict(mean_z=float(zs.mean()),power_nominal=float((zs>1.645).mean()),power_holm=float((zs>2.64).mean()),n=nsim)
    print(beta,out[str(beta)],flush=True)
json.dump(out,open(os.path.join(E.HERE,'data','power_H1.json'),'w'))
