from trace import *
for x,v in inputs():
    for m in modes:print(json.dumps([x['id'],m,traces(v['world'],m)]))
