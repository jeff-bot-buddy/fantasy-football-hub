"""Recompute H5 rolling stats from raw files for random games (strictly earlier slate dates) and compare with dataset."""
import json,glob,random,gzip,os,collections
R=json.load(gzip.open('data/dataset.json.gz','rt'));sb={}
for f in glob.glob('data/raw/sb/*.json'):
    for g in json.load(open(f)): sb[g['id']]=g
def parse(b):
    fg=[int(x) for x in b['fieldGoalsMade-fieldGoalsAttempted'].split('-')];t3=[int(x) for x in b['threePointFieldGoalsMade-threePointFieldGoalsAttempted'].split('-')];ft=[int(x) for x in b['freeThrowsMade-freeThrowsAttempted'].split('-')]
    return dict(fgm=fg[0],fga=fg[1],tpm=t3[0],ft=ft[1],orb=int(b['offensiveRebounds']),drb=int(b['defensiveRebounds']),to=int(b['totalTurnovers']))
def ffs(o,opp): return dict(efg=(o['fgm']+.5*o['tpm'])/max(o['fga'],1),tov=o['to']/max(o['fga']-o['orb']+o['to']+.475*o['ft'],1),orb=o['orb']/max(o['orb']+opp['drb'],1),ftr=o['ft']/max(o['fga'],1))
def season(d): return 'S1' if d<'2025-08-01' else ('S2' if d<'2026-08-01' else 'S3')
allg=sorted([g for g in sb.values() if g['status']=='STATUS_FINAL'],key=lambda g:(g['slate'],g['start'],g['id']))
BX={}
for g in allg:
    p=f'data/raw/sum/{g["id"]}.json'
    if os.path.exists(p):
        b=json.load(open(p)).get('box')
        try: BX[g['id']]=(parse(b['away']),parse(b['home']))
        except Exception: pass
random.seed(3);samp=random.sample([r for r in R if r['season']=='S2' and r['date']>'2026-01-10' and r['stat_h']],25);md=0
for r in samp:
    g=sb[r['id']];s=season(r['date']);tid=g['home_id'];tot=collections.defaultdict(float);n=0;L=collections.defaultdict(float);ln=0
    for h in allg:
        if h['slate']>=r['date'] or season(h['slate'])!=s or h['id'] not in BX: continue
        ba,bh=BX[h['id']]
        for o,op,t in((ba,bh,h['away_id']),(bh,ba,h['home_id'])):
            fo,fd=ffs(o,op),ffs(op,o)
            for f in fo: L['off_'+f]+=fo[f];L['def_'+f]+=fd[f]
            ln+=1
            if t==tid:
                for f in fo: tot['off_'+f]+=fo[f];tot['def_'+f]+=fd[f]
                n+=1
    for k in('off_efg','def_tov','off_orb'): md=max(md,abs((tot[k]+8*(L[k]/ln))/(n+8)-r['stat_h'][k]))
print('max abs diff recomputed vs dataset:',md)
