from pathlib import Path
import math,json
for row in map(json.loads,open(Path(__file__).parent/'input.jsonl')):
    if row['gap']!=0:continue
    d=1-row['penetration']
    for n in (48,128):
        for gap in [-2e-5,-1e-5,-7e-6,7e-6,1e-5,2e-5]:
            angle=math.acos(d-gap)
            t=[1.,6.,math.degrees(angle),10-d-3*math.cos(angle)]
            print(json.dumps(dict(row,n=n,gap=gap,edit=t)))
