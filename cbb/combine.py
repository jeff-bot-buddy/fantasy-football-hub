"""Pooled (Stouffer) primary table from data/results_A.json (A-S2) and results_B.json (B-ALL). Writes data/pooled.json and prints markdown."""
import json,math,os
HERE=os.path.dirname(os.path.abspath(__file__))
A=json.load(open(HERE+'/data/results_A.json'));B=json.load(open(HERE+'/data/results_B.json'))
NAME={'H1':"near-pick'em favorite bias",'H2a':'mid-range calibration (cubic)','H2b':'mid-range calibration (isotonic)','H3':'neutral/semi-home labels','H4':'line movement (open->close)','H5':'style mismatch (box-score four factors)','H6':'early-season rating uncertainty','H7':'context (conf/weekend/tip/rest/MTE)','H8':'totals: early bias + KenPom pace [total MAE]','H10':'KenPom adds to DK','H11':'ML price adds to spread','H12':'home-label intercept'}
def p1(z): return 0.5*math.erfc(z/math.sqrt(2))
HY=list(A['hyp']);rows=[]
for h in HY:
    a=A['hyp'][h]['S2']['primary'];b=B['hyp'][h]['ALL']['primary'];s3=A['hyp'][h].get('S3',{}).get('primary')
    z=(a['z']+b['z'])/math.sqrt(2);w=[1/a['se']**2,1/b['se']**2];mu=(a['mean']*w[0]+b['mean']*w[1])/sum(w);se=1/math.sqrt(sum(w))
    rows.append(dict(h=h,a=a,b=b,s3=s3,z=z,p=p1(z),mu=mu,se=se,lo=mu-1.96*se,hi=mu+1.96*se,mde=3.48*se))
ps=[r['p'] for r in rows];m=len(ps);o=sorted(range(m),key=lambda i:ps[i]);run=0
for rk,i in enumerate(o): run=max(run,(m-rk)*ps[i]);rows[i]['holm']=min(1,run)
prev=1
for rk in range(m-1,-1,-1): i=o[rk];prev=min(prev,ps[i]*m/(rk+1));rows[i]['bh']=prev
json.dump(rows,open(HERE+'/data/pooled.json','w'),default=float)
print('| id | hypothesis | A-S2 (DK) dLL [95% CI] | B (ESPN BET) dLL [95% CI] | pooled dLL [95% CI] | pooled z | one-sided p | Holm p | best-case gain (upper CI) | min. detectable gain (80%, Holm) | S3 discovery z |')
print('|---|---|---|---|---|---|---|---|---|---|---|')
for r in rows:
    f=lambda x:'%+.4f [%+.4f,%+.4f]'%(x['mean'],x['lo'],x['hi']) if r['h']!='H8' else '%+.3f [%+.3f,%+.3f]'%(x['mean'],x['lo'],x['hi'])
    pool='%+.4f [%+.4f,%+.4f]'%(r['mu'],r['lo'],r['hi']) if r['h']!='H8' else '%+.3f [%+.3f,%+.3f]'%(r['mu'],r['lo'],r['hi'])
    ub='%.4f'%r['hi'] if r['h']!='H8' else '%.3f'%r['hi']; md='%.4f'%r['mde'] if r['h']!='H8' else '%.3f'%r['mde']
    print('| %s | %s | %s | %s | %s | %+.2f | %.3f | %.2f | %s | %s | %s |'%(r['h'],NAME[r['h']],f(r['a']),f(r['b']),pool,r['z'],r['p'],r['holm'],ub,md,('%+.1f'%r['s3']['z']) if r['s3'] else 'n/a'))
print('\nsmallest Holm p:',min(r['holm'] for r in rows),' smallest raw pooled p:',min(r['p'] for r in rows))
print('sample B0 log loss: A-S2',A['hyp']['H12']['S2']['ll_base'],'A-S3',A['hyp']['H12']['S3']['ll_base'],'B',B['hyp']['H12']['ALL']['ll_base'])
print('B0 margin MAE: A-S2',A['hyp']['H1']['S2']['margin_mae_base'],'A-S3',A['hyp']['H1']['S3']['margin_mae_base'],'B',B['hyp']['H1']['ALL']['margin_mae_base'])
print('n A-S2',A['hyp']['H1']['S2']['primary']['n'],'n A-S3',A['hyp']['H1']['S3']['primary']['n'],'n B',B['hyp']['H1']['ALL']['primary']['n'])
print('\nMargin MAE gain (alt vs B0), margin-changing hyps: A-S2 / B (mean, [lo bound])')
for h in ('H1','H3','H4','H5','H6','H7','H10'):
    a=A['hyp'][h]['S2']['margin'];b=B['hyp'][h]['ALL']['margin'];print(h,'%+.3f [%+.3f] / %+.3f [%+.3f]'%(a['mean'],a['lo'],b['mean'],b['lo']))
