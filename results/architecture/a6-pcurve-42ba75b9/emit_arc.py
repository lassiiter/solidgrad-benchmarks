from arcs import *
for x,z in inputs():
    raw,log=replace_chords(z['world'])
    if log:
        if x['id']=='122':
            (d/'122-world.step').write_text(z['world'])
            (d/'122-circles.step').write_text(raw)
        print(json.dumps([x['id'],'circle',raw]))
