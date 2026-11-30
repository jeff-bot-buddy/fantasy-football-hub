import json,subprocess,concurrent.futures as cf
H=json.load(open('data/hist.json'));dates=sorted({g['date'] for g in H['games']})
def get(d): return d,json.loads(subprocess.check_output(['curl','-s','--max-time','60','https://kenpom.com/api.php?endpoint=archive&d='+d]))
with cf.ThreadPoolExecutor(6) as ex: AD=dict(ex.map(get,dates))
json.dump(AD,open('data/arch_d.json','w'));print(len(AD))
