from explore import *
for r in map(json.loads,open(d/'new.jsonl')):
    m=sg.Model()
    c=m.cylinder(m.param('r',r['r']),r['h'])
    if r['move_first']:c=c.translate(*r['delta'])
    c=c.rotate(*r['angles'])
    if not r['move_first']:c=c.translate(*r['delta'])
    p=m.compile(c)
    print(json.dumps(dict(id=str(r['i']),spec=json.loads(p.spec_json),theta=[r['r']])))
