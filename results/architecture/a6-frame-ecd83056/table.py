from pathlib import Path
import json,sys
d=Path(__file__).parent
def rows(name):return list(map(json.loads,open(d/(name+'.jsonl'))))
a=rows('before')
for tag in sys.argv[1:]:
 b=rows(tag)
 for x in [a,b]:
    ok=[(i,y['direct']) for i,y in enumerate(x) if 'direct' in y]
    print(tag,len(x),len(ok),'valid',sum(y.get('valid',False) for i,y in ok), 'miss',sum(y.get('properties',999)>1e-8 for i,y in ok),'worst',max((y.get('properties',999),i) for i,y in ok))
 for i,(x,y) in enumerate(zip(a,b)):
    if x==y:continue
    p=x['direct'];q=y['direct']
    if (p['properties']>1e-8)!=(q.get('properties',999)>1e-8) or not q.get('valid'):print(i,p['properties'],q.get('properties'),q.get('valid'))
