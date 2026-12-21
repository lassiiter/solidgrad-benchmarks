from arcs import *
exec((d/'sample.py').read_text().split('\nfor x in inputs():')[0])
for x in inputs():
    raw=export(x)
    w,log=replace_chords(raw)
    if not log:continue
    print(json.dumps(dict(id=x['id'],dx=x['x'],base=test(x,raw),candidate=test(x,w),log=log)),flush=True)
