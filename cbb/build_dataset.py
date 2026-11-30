"""Join scoreboards + KenPom pre-game archive + fanmatch + ESPN summaries -> data/dataset.json.gz (one row per game).
Pre-game features only. Box-score rolling stats and rest days use games strictly before the game's slate date."""
import json,glob,os,sys,gzip,collections,re,datetime as dt,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from cbb import Mapper,OVR,snapshot,league_avgs,features
OVR.update({'West Florida':'West Florida','New Haven':'New Haven'})
ALIAS={'LSU New Orleans':['LSU New Orleans','New Orleans']}
def season_of(d): return 'S1' if d<'2025-08-01' else ('S2' if d<'2026-08-01' else 'S3')
SB={os.path.basename(f)[:-5]:json.load(open(f)) for f in sorted(glob.glob('data/raw/sb/*.json'))}
KP={os.path.basename(f)[:-5]:snapshot(json.load(open(f))) for f in glob.glob('data/raw/kp/*.json')}
FM={os.path.basename(f)[:-5]:json.load(open(f)) for f in glob.glob('data/raw/fm/*.json')}
def mapname(d,name):
    S=KP[d]
    for c in ALIAS.get(name,[]):
        if c in S: return c
    mp=Mapper(S.keys());return mp(name)
def num(x):
    try: return float(str(x).replace('+',''))
    except: return None
def amer2p(o):
    o=num(o)
    if o is None or o==0: return None
    return 100/(o+100) if o>0 else -o/(-o+100)
def _g(d,*ks):
    for k in ks:
        if not isinstance(d,dict): return None
        d=d.get(k)
    return d
def core_pc(it):
    h,a=it.get('homeTeamOdds') or {},it.get('awayTeamOdds') or {}
    return dict(spread=it.get('spread'),ou=it.get('overUnder'),details=it.get('details'),ml_h=h.get('moneyLine'),ml_a=a.get('moneyLine'),
        sp_open=_g(h,'open','pointSpread','american'),sp_close=_g(h,'close','pointSpread','american'),
        sp_close_odds=_g(h,'close','spread','american'),spa_close_odds=_g(a,'close','spread','american'),
        tot_open=_g(it,'open','total','american'),tot_close=_g(it,'close','total','american'),
        ml_h_close=_g(h,'close','moneyLine','american'),ml_a_close=_g(a,'close','moneyLine','american'),
        fav_h=h.get('favorite'),over_close_odds=_g(it,'close','over','american'),under_close_odds=_g(it,'close','under','american'))
def parse_box(b):
    try:
        fg=[int(x) for x in b['fieldGoalsMade-fieldGoalsAttempted'].split('-')];t3=[int(x) for x in b['threePointFieldGoalsMade-threePointFieldGoalsAttempted'].split('-')]
        ft=[int(x) for x in b['freeThrowsMade-freeThrowsAttempted'].split('-')]
        return dict(fgm=fg[0],fga=fg[1],tpm=t3[0],ft=ft[1],orb=int(b['offensiveRebounds']),drb=int(b['defensiveRebounds']),to=int(b['totalTurnovers']))
    except Exception: return None
# pass 1: games
games=[]
for d,gl in SB.items():
    for g in gl:
        if g['status']!='STATUS_FINAL' or g['as_'] is None: continue
        games.append(g)
games.sort(key=lambda g:(g['slate'],g['start'],g['id']))
sumf=lambda i:(json.load(open(f'data/raw/sum/{i}.json')) if os.path.exists(f'data/raw/sum/{i}.json') else None)
# team history for rest/gp/box rolling (all games incl. non-D1 opp, keyed by ESPN team id, per season)
last=collections.defaultdict(lambda:None);gp=collections.defaultdict(int)
acc=collections.defaultdict(lambda:collections.defaultdict(float)) # (season,tid)-> sums
rows=[];drop=collections.Counter()
LG=collections.defaultdict(lambda:collections.defaultdict(float)) # league sums per season
def rate(a,k):  # offense/defense four-factors from sums with shrinkage toward league mean
    return None
def ff(sums):
    p=sums
    return dict(efg=(p['fgm']+0.5*p['tpm'])/max(p['fga'],1),tov=p['to']/max(p['fga']-p['orb']+p['to']+0.475*p['ft'],1),orb=p['orb']/max(p['orb']+p['opp_drb'],1),ftr=p['ft']/max(p['fga'],1))
PRIOR=8
pending=[];curd=None
def flush():
    for (g,s,d,bx) in pending: apply(g,s,d,bx)
    pending.clear()
def apply(g,s,d,bx):
    a_id,h_id=g['away_id'],g['home_id'];ka=(s,a_id);kh=(s,h_id)
    for k,tid in((ka,a_id),(kh,h_id)): last[k]=dt.date.fromisoformat(d) if True else None
    for k in(ka,kh): acc[k]['n']+=1
    if bx:
        ba,bh=bx
        for k,own,opp in((ka,ba,bh),(kh,bh,ba)):
            t=acc[k];L=LG[s]
            o=dict(own);o['opp_drb']=opp['drb'];fo=ff(o)
            od=dict(opp);od['opp_drb']=own['drb'];fd=ff(od)
            for f in fo: t['off_'+f]+=fo[f];L['off_'+f]+=fo[f]
            for f in fd: t['def_'+f]+=fd[f];L['def_'+f]+=fd[f]
            L['n']+=1
        # NOTE acc[k]['n'] counts all games; box sums only games with box -> use separate counter
        for k in(ka,kh): acc[k]['nb']+=1
for g in games:
    if g['slate']!=curd: flush();curd=g['slate']
    d=g['slate'];s=season_of(d);a_id,h_id=g['away_id'],g['home_id']
    ka=(s,a_id);kh=(s,h_id)
    sm=sumf(g['id']);bx=None
    if sm and sm.get('box') and 'home' in sm['box'] and 'away' in sm['box']:
        ba,bh=parse_box(sm['box']['away']),parse_box(sm['box']['home'])
        if ba and bh: bx=(ba,bh)
    def snapfeat(k):
        t=acc[k];n=t['n']
        if n==0: return None
        return t
    # pre-game features
    def prior_stats(k):
        t=acc[k];L=LG[s];n=t['nb']
        if L['n']==0: return None
        out={}
        for side in('off','def'):
            for f in('efg','tov','orb','ftr'):
                lm=L[side+'_'+f]/L['n'];tm=t[side+'_'+f]
                out[side+'_'+f]=(tm+PRIOR*lm)/(n+PRIOR)
        return out
    r=None
    pc,book=None,None
    if sm and sm.get('pc'): pc,book=sm['pc'],'DK'
    else:
        cf=f'data/raw/core/{g["id"]}.json'
        if os.path.exists(cf):
            cj=json.load(open(cf))
            for pid,bk in(('100','DK'),('58','ESPNBET')):
                if pid in cj: pc,book=core_pc(cj[pid]),bk;break
    if d in KP and pc:
        a,h=mapname(d,g['away']),mapname(d,g['home'])
        if not a or not h or a not in KP[d] or h not in KP[d]: drop['no_kp']+=1
        else:
            S=KP[d]
            sp=num(pc.get('sp_close'));
            if sp is None: sp=num(pc.get('spread'))
            sp_o=num(pc.get('sp_open'));tc=num(pc.get('tot_close')) or num(pc.get('ou'));to=num(pc.get('tot_open'))
            if sp is None or tc is None: drop['no_line']+=1
            else:
                f=features(S,a,h)
                loc=None;rev=False
                for x in FM.get(d,[]):
                    if (x['Home'],x['Visitor'])==(h,a): loc=x['Location'];break
                    if (x['Home'],x['Visitor'])==(a,h): loc=x['Location'];rev=True;break
                dd=dt.date.fromisoformat(d)
                def rest(k): 
                    l=last[k];return None if l is None else (dd-l).days
                pa,ph=prior_stats(ka),prior_stats(kh)
                mh,ma_=amer2p(pc.get('ml_h_close') if pc.get('ml_h_close') else pc.get('ml_h')),amer2p(pc.get('ml_a_close') if pc.get('ml_a_close') else pc.get('ml_a'))
                r=dict(id=g['id'],date=d,season=s,book=book,details=pc.get('details'),start=g['start'],away=a,home=h,m=int(g['hs'])-int(g['as_']),t=int(g['hs'])+int(g['as_']),ot=(g['period'] or 2)>2,
                    neutral=g['neutral'],conf=g['conf'],notes=g['notes'],loc=loc,rev=rev,
                    L=-sp,T=tc,L_open=(-sp_o if sp_o is not None else None),T_open=to,
                    spread_odds_h=num(pc.get('sp_close_odds')),spread_odds_a=num(pc.get('spa_close_odds')),
                    ml_h=num(pc.get('ml_h_close') or pc.get('ml_h')),ml_a=num(pc.get('ml_a_close') or pc.get('ml_a')),
                    q_h=(mh/(mh+ma_) if mh and ma_ else None),
                    m0=f['m0'],t0=f['t0'],rank_h=S[h]['RankAdjEM'],rank_a=S[a]['RankAdjEM'],preseason=S[h].get('Preseason'),
                    gp_h=acc[kh]['n'],fav_h=pc.get('fav_open_h') if book=='DK' and 'fav_h' not in pc else pc.get('fav_h'),gp_a=acc[ka]['n'],rest_h=rest(kh),rest_a=rest(ka),stat_h=ph,stat_a=pa)
                rows.append(r)
    pending.append((g,s,d,bx))
flush()
print(collections.Counter((r['season'],r['book']) for r in rows))
print(len(games),'final games;',len(rows),'rows with KP+DK line; drops',dict(drop))
json.dump(rows,gzip.open('data/dataset.json.gz','wt'))
c=collections.Counter(r['season'] for r in rows);print(dict(c))
print('with open line',sum(1 for r in rows if r['L_open'] is not None),'with ml q',sum(1 for r in rows if r['q_h']),'with loc',sum(1 for r in rows if r['loc']),'with stat',sum(1 for r in rows if r['stat_h'] and r['stat_a']))
