import json,sys,datetime as dt,zoneinfo;sys.path.insert(0,'.')
from cbb import *
kp=json.load(open('data/kp.json'));conf={t['TeamName']:t['ConfShort'] for t in kp['teams']};mp=Mapper(list(conf))
ET=zoneinfo.ZoneInfo('America/New_York')
CN={'ACC':'ACC','B10':'Big Ten','B12':'Big 12','SEC':'SEC','BE':'Big East','P12':'Pac-12','MWC':'Mountain West','A10':'Atlantic 10','WCC':'WCC','Amer':'American','MVC':'Missouri Valley','MAC':'MAC','CUSA':'C-USA','SB':'Sun Belt','BW':'Big West','CAA':'CAA','Slnd':'Southland','Sum':'Summit','BSky':'Big Sky','BSth':'Big South','SC':'SoCon','ASun':'ASUN','MAAC':'MAAC','NEC':'NEC','OVC':'OVC','Horz':'Horizon','Ivy':'Ivy','AE':'America East','Pat':'Patriot','SWAC':'SWAC','MEAC':'MEAC','WAC':'WAC','MC':'MAAC','PL':'Patriot','UAC':'UAC','OVC':'OVC','ASUN':'ASUN','MEAC':'MEAC'}
conf_name=lambda c:CN.get(c,c or 'Other')
def short(s):  # drop mascot
    w=s.split();return ' '.join(w[:-1]) if len(w)>1 else s
def tip(d): t=dt.datetime.fromisoformat(d.replace('Z','+00:00')).astimezone(ET);return t.strftime('%-I:%M%p').lower().replace('m','')
def mk_row(r,hs,as_,pm,pt,p,dk_s,dk_t,v3=False):
    out={}
    if dk_s is not None:
        line=-dk_s;e=pm-line
        if abs(e)<0.05: out['sp']=f"No edge ({hs} {dk_s:+g})";out['spe']=0
        else:
            side=hs if e>0 else as_;ln=(dk_s if e>0 else -dk_s)
            out['sp']=f"{'★ ' if abs(e)>=3 else ''}{side} {ln:+g} (edge {abs(e):.1f})"+(' ≈line' if v3 and abs(e)<1 else '');out['spe']=e
    else: out['sp']=f"{hs if pm>0 else as_} by ~{abs(pm):.0f} (no DK line)";out['spe']=0
    if dk_t:
        e=pt-dk_t
        if abs(e)<0.05: out['tot']=f"No edge ({dk_t:g})";out['tote']=0
        else: out['tot']=f"{'★ ' if abs(e)>=4 else ''}{'Over' if e>0 else 'Under'} {dk_t:g} (edge {abs(e):.1f})"+(' ≈line' if v3 and abs(e)<1 else '');out['tote']=e
    else: out['tot']=f"~{pt:.0f} pts (no DK line)";out['tote']=0
    w=hs if p>=.5 else as_;pw=max(p,1-p);out['ml']=f"{w} {pw:.0%}" if pw<.995 else f"{w} >99%"
    return out
def hit_marks(r,pm,pt,p,dk_s,dk_t,hs,as_):
    m=hs-as_;t=hs+as_;h=['','','']
    if dk_s is not None and abs(pm+dk_s)>=0.05:
        line=-dk_s;h[0]='push' if m==line else ('✅' if (pm>line)==(m>line) else '❌')
    if dk_t and abs(pt-dk_t)>=0.05: h[1]='push' if t==dk_t else ('✅' if ((pt-dk_t)>0)==(t>dk_t) else '❌')
    h[2]='✅' if (p>.5)==(m>0) else '❌';return h
def table(rows,cols,title):
    byc={}
    for r in rows: byc.setdefault(r['conf'],[]).append(r)
    L=[f"### {title}","",'| '+' | '.join(cols)+' |','|'+'---|'*len(cols)]
    for c in sorted(byc,key=lambda c:(c=='Non-D1 / no model',c)):
        L.append(f"| **{c}** |"+' |'*(len(cols)-1))
        for r in sorted(byc[c],key=lambda r:r['t']): L.append('| '+' | '.join(r['cells'])+' |')
    return '\n'.join(L)
# ---------- YESTERDAY (v2, results)
slate={g['id']:g for g in json.load(open('data/slate.json'))};idmap=json.load(open('data/idmap.json'));R=json.load(open('data/results_SEALED.json'))
P2=json.load(open('data/predictions_FROZEN_v2.json'))['predictions'];rows=[]
fix={'West Florida':'West Florida','New Haven':'New Haven'}
tot=[0,0,0,0,0,0]
for r in P2:
    g=slate[r['id']];hk=idmap[g['home_id']] or fix.get(g['home']);ak=idmap[g['away_id']] or fix.get(g['away'])
    # conference = home team's if D1 else away's
    cf=conf.get(hk) or conf.get(ak);cname=conf_name(cf) if cf else 'Non-D1 / no model'
    x=R[r['id']];hs,as_=int(x['home']),int(x['away']);gm=f"{g['away']} @ {g['home']}"+(' (N)' if r['neutral'] else '')+(f" *[{conf_name(conf.get(ak))}]*" if ak and conf.get(ak) and conf.get(ak)!=cf else '')
    fin=f"{as_}–{hs}"
    if not r['model']:
        rows.append(dict(conf=cname,t=r['tip_utc'],cells=[gm,'–','–','No model (non-D1 opponent)',fin]));continue
    dk_s=r['mkt'].get('spread_home');dk_t=r['mkt'].get('total');o=mk_row(r,g['home'],g['away'],r['pm'],r['pt'],r['p_home'],dk_s,dk_t)
    h=hit_marks(r,r['pm'],r['pt'],r['p_home'],dk_s,dk_t,hs,as_)
    for i,v in enumerate(h):
        if v=='✅':tot[2*i]+=1
        if v=='❌':tot[2*i+1]+=1
    rows.append(dict(conf=cname,t=r['tip_utc'],cells=[gm,f"{o['sp']} {h[0]}",f"{o['tot']} {h[1]}",f"{o['ml']} {h[2]}",fin]))
Y=table(rows,['Game (away @ home)','Spread pick @ DK line','Total pick @ DK line','Moneyline pick','Final (away–home)'],'Sunday Nov 29 — results in (model v2, frozen before scoring)')
Y+=f"\n\n**Record vs DK line:** spread {tot[0]}-{tot[1]} · total {tot[2]}-{tot[3]} · ML {tot[4]}-{tot[5]}"
# ---------- TODAY (v3 frozen)
P3=json.load(open('data/predictions_v3_2026-11-30_FROZEN.json'))['predictions'];sb=json.load(open('espn_20261130.json'));loc={}
for e in sb['events']:
    c=e['competitions'][0];loc[e['id']]={x['homeAway']:x['team']['location'] for x in c['competitors']}
rows=[]
for r in P3:
    L=loc[r['id']];hk,ak=mp(L['home']),mp(L['away']);cf=conf.get(hk) or conf.get(ak);cname=conf_name(cf) if cf else 'Non-D1 / no model'
    gm=f"{L['away']} @ {L['home']}"+(f" *[{conf_name(conf.get(ak))}]*" if ak and conf.get(ak) and conf.get(ak)!=cf else '')+f" · {tip(r['tip_utc'])} ET"
    if not r['model']: rows.append(dict(conf=cname,t=r['tip_utc'],cells=[gm,'–','–','No model (non-D1 team)','–']));continue
    dk=r['dk'];o=mk_row(r,L['home'],L['away'],r['pred_margin_home'],r['pred_total'],r['p_home'],dk['spread_home'],dk['total'],v3=True)
    e_s=r['pm_model']-(-dk['spread_home']);e_t=r['pt_model']-dk['total']
    lineh=-dk['spread_home'];kside=L['home'] if e_s>0 else L['away'];kln=dk['spread_home'] if e_s>0 else -dk['spread_home']
    kpl=f"{kside} {kln:+g} ({abs(e_s):.1f}) · {'Over' if e_t>0 else 'Under'} {dk['total']:g} ({abs(e_t):.1f})"
    rows.append(dict(conf=cname,t=r['tip_utc'],cells=[gm,o['sp'],o['tot'],o['ml'],kpl]))
T=table(rows,['Game · tip','Spread pick @ DK line','Total pick @ DK line','Moneyline pick','KenPom-only lean (edge) — not validated'],'Monday Nov 30 — pre-game (model v3, frozen 13:35Z)')
open('data/picks_tables.md','w').write(T+'\n\n'+Y);print(T);print();print(Y)
