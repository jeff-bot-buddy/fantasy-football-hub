"""Stage: list final games with both teams mappable to KenPom -> data/sum_ids.txt"""
import json,glob,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from cbb import Mapper,OVR
OVR.update({'West Florida':'West Florida','New Haven':'New Haven'})
kpn=set()
for f in glob.glob('data/raw/kp/*.json'):
    for r in json.load(open(f)): kpn.add(r['TeamName'])
mp=Mapper(kpn);ids=[]
for f in sorted(glob.glob('data/raw/sb/*.json')):
    for g in json.load(open(f)):
        if g['status']!='STATUS_FINAL': continue
        a,h=mp(g['away']),mp(g['home'])
        if g['away']=='LSU New Orleans' or g['home']=='LSU New Orleans' or (a and h): ids.append(g['id'])
open('data/sum_ids.txt','w').write('\n'.join(ids));print(len(ids))
