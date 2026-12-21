from frames import *
def inputs():
    for x,v,b in zip(programs,rows('local'),rows('before'),strict=True):
        if x['place']=='after' and 'direct' in b:
            raw=export(v)
            yield x,{'world':export(x),**{m:place(raw,x['x'],m) for m in ('local','axis','mapped','assembly')}}
if __name__=='__main__':
    for x,items in inputs():
        for mode,raw in items.items():print(json.dumps([x['id'],mode,raw]))
