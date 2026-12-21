from collections import Counter
from pathlib import Path
import json,sys
d=Path(__file__).parent
def read(f):return list(map(json.loads,open(d/(f+'.jsonl'))))
for f in sys.argv[1:]:
 rows=read(f); ctr=Counter()
 for x,y,r in zip(read('programs'),read(f+'-native'),rows):
    if 'body' not in y:continue
    a=y['body']['paired']
    for k in ('48','128'):
        m=r.get(k,{}).get('mesh',{})
        ok=m.get('paired') and m.get('caps') and m.get('euler')==2 and m.get('min_area',0)>0 and m.get('local_volume',0)>0
        step=r.get(k,{}).get('step',{})
        good=step.get('valid') and step.get('solids')==step.get('shells')==1 and step.get('volume',1.)<1e-6 and step.get('bounds',1.)<1e-5
        ctr[a,ok,good]+=1
        if a and (not ok or not good) and k=='48':print(x['id'],x['scale'],x['x'],x['k'],x['delta'],m.get('paired'),m.get('caps'),m.get('local_volume'),str(step)[:118])
 print(f,len(rows),ctr)
