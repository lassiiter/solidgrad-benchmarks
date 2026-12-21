from pathlib import Path
d=Path(__file__).parent
for file in ['export_cost','paired_export']:
 p=d/(file+'.py')
 old=p.read_text().splitlines()
 with p.open('w') as f:
    for line in old:
        if line.startswith('ids='):continue
        if line.startswith('for x in map(json.loads'):
            print("ids=[a['id'] for a,b in zip(*[map(json.loads,open(d/(k+'-shape.jsonl'))) for k in ('old','new')],strict=True) if a['sha']!=b['sha']]",file=f)
        if line.startswith('    if int('):line="    if x['id'] not in ids:continue"
        print(line,file=f)
