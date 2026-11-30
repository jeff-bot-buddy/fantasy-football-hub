import json,re,math
import numpy as np
def norm(s):
    s=s.lower().replace('&','and').replace("'",'').replace('.','').replace('-',' ')
    s=re.sub(r'\bsaint\b','st',s);s=re.sub(r'\bstate\b','st',s);return re.sub(r'\s+',' ',s).strip()
OVR={'Pennsylvania':'Penn','UAlbany':'Albany','California Baptist':'Cal Baptist','Southeast Missouri State':'Southeast Missouri','SE Louisiana':'Southeastern Louisiana','Florida International':'FIU','Cal State Fullerton':'Cal St. Fullerton','Cal State Northridge':'CSUN','UConn':'Connecticut','Queens University':'Queens','IU Indianapolis':'IU Indy','UL Monroe':'Louisiana Monroe','App State':'Appalachian St.',
 'Charleston':'Charleston','South Carolina Upstate':'USC Upstate','Nicholls':'Nicholls','American University':'American','UIC':'Illinois Chicago','LSU New Orleans':'LSU New Orleans',
 'SIU Edwardsville':'SIUE','Grambling':'Grambling St.','Southern Miss':'Southern Miss','Ole Miss':'Mississippi','Pittsburgh':'Pittsburgh','Miami':'Miami FL','Miami (OH)':'Miami OH','UMass':'Massachusetts',
 'Saint Joseph\'s':"Saint Joseph's",'NC State':'N.C. State','Cal Baptist':'California Baptist','Loyola Maryland':'Loyola MD','Detroit Mercy':'Detroit Mercy','Texas A&M-Corpus Christi':'Texas A&M Corpus Chris',
 'UT Martin':'Tennessee Martin','Albany':'Albany','Omaha':'Nebraska Omaha','Sam Houston':'Sam Houston St.','Prairie View A&M':'Prairie View A&M','Mount St. Mary\'s':"Mount St. Mary's",'Fairleigh Dickinson':'Fairleigh Dickinson',
 'Kansas City':'Kansas City','Little Rock':'Little Rock','Long Island University':'LIU','LIU':'LIU','St. Francis (PA)':'Saint Francis','UNC Wilmington':'UNC Wilmington','Southeast Missouri State':'Southeast Missouri St.',
 'Houston Christian':'Houston Christian','Cal State Fullerton':'Cal St. Fullerton','Cal State Northridge':'Cal St. Northridge','Cal State Bakersfield':'Cal St. Bakersfield','UT Arlington':'UT Arlington','Louisiana':'Louisiana','Seattle U':'Seattle',"Hawai'i":'Hawaii','San José State':'San Jose St.','Fort Wayne':'Purdue Fort Wayne'}
class Mapper:
    def __init__(s,names):
        s.names=set(names);s.nm={norm(n):n for n in names}
    def __call__(s,loc):
        if loc in OVR and OVR[loc] in s.names: return OVR[loc]
        n=norm(loc)
        return s.nm.get(n)
def snapshot(rows): return {r['TeamName']:r for r in rows}
def league_avgs(S):
    oe=np.mean([r['AdjOE'] for r in S.values()]);t=np.mean([r['AdjTempo'] for r in S.values()])
    return oe,t
def raw_pred(S,away,home,avg=None):
    """returns (poss, ptsA, ptsH) before home adj"""
    oe,t=avg or league_avgs(S)
    a,h=S[away],S[home]
    poss=a['AdjTempo']*h['AdjTempo']/t
    ea=a['AdjOE']*h['AdjDE']/oe; eh=h['AdjOE']*a['AdjDE']/oe
    return poss,ea*poss/100,eh*poss/100
def features(S,away,home,avg=None):
    p,pa,ph=raw_pred(S,away,home,avg);return dict(poss=p,m0=ph-pa,t0=ph+pa)
OVR.update({'Southeast Missouri State':'Southeast Missouri','Cal State Northridge':'CSUN','Cal State Fullerton':'Cal St. Fullerton','Cal State Bakersfield':'Cal St. Bakersfield'})
