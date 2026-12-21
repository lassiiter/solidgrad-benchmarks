"""Reduce paired runs from scratch or from the archive without geometry libraries."""
from pathlib import Path
from statistics import median
import json,gzip,hashlib,math,re
d=Path(__file__).parent
def read(key):
    f=d/(key+'.jsonl')
    with f.open() if f.exists() else gzip.open(str(f)+'.gz','rt') as stream:return list(map(json.loads,stream))
def peak(x):return max(map(abs,x))
def passing(x):return x.get('valid') and x['solids']==1 and x['center']<=1e-5 and abs(x['signed']/(72*math.pi)-1)<=1e-6
old,new,native=map(read,['old','new','native'])
assert len(old)==len(new)==len(native)==436
for i,(a,b,t) in enumerate(zip(old,new,native)):
    assert a['i']==b['i']==int(t['i'])==i
    assert a['file']==b['file'] or a['rotated']==b['file']
    for key in ('angles','delta','move_first','uses','r','h','seam','extrusion'):assert a[key]==b[key]
    assert t['kinds']==['wall','plane','plane'] and t['twins']==[[1,0,2,0],[0],[0]]
    w,p,q=t['axes']
    assert math.dist(w,q)<1e-14 and math.dist(w,[-x for x in p])<1e-14
    for r in [a,b]:
        assert r['valid'] and r['solids']==r['shells']==1
        sign=r['seq'][0]['volume']>0
        for item in r['seq']:
            assert (item['volume']>0)==sign
            assert len(item['orientation'])==3
            assert all(f[1]==('TopAbs_FORWARD' if sign else 'TopAbs_REVERSED') for f in item['orientation'])
        assert r['relative']==abs(r['seq'][-1]['volume']/(math.pi*r['r']*r['r']*r['h'])-1)
    assert b['relative']<=1e-6 and b['center']<1e-5
for i in [26,32]:
    for tag,data in [('old',old),('new',new)]:
        raw=(d/f'{tag}-{i}.step').read_bytes()
        assert hashlib.sha256(raw).hexdigest()==data[i]['file']
    assert (d/f'new-{i}.step').read_text()==re.sub(r"CLOSED_SHELL\('', \((#\d+), (#\d+), (#\d+)\)\)",r"CLOSED_SHELL('', (\2, \3, \1))",(d/f'old-{i}.step').read_text())
def describe(a):
    def magnitude(r):return [abs(abs(s['volume'])/(math.pi*r['r']*r['r']*r['h'])-1) for s in r['seq']]
    return dict(n=len(a),paired=sum(r['seam'] for r in a),inverted=[r['i'] for r in a if r['seq'][0]['volume']<0],
        max_center=max(r['center'] for r in a),median_relative=median(r['relative'] for r in a),
        max_relative=max(r['relative'] for r in a),world_magnitude=[r['i'] for r in a if magnitude(r)[0]>1e-6],
        any_magnitude=[r['i'] for r in a if max(magnitude(r))>1e-6],worst_world=max(magnitude(r)[0] for r in a),
        worst_any=max(max(magnitude(r)) for r in a))
out=dict(unchanged=sum(a['file']==b['file'] for a,b in zip(old,new)),unique=len({(r['r'],r['h'],tuple(r['angles']),tuple(r['delta']),r['move_first']) for r in old}))
for tag,data in [('old',old),('new',new)]:
    out[tag]={key:describe(rows) for key,rows in [('original',data[:40]),('neighbors',data[40:96]),('x_rotations',data[96:196]),('three_angles',data[196:]),('all',data),('paired',[r for r in data if r['seam']]),('ordinary',[r for r in data if not r['seam']])]}
for k in ('world_magnitude','any_magnitude'):assert out['old']['all'][k]==out['new']['all'][k]
for r,x in zip(new[:40],read('signed-new'),strict=True):
    assert passing(x) and x['same'] and r['seq'][-1]['volume']==x['signed']
probes=read('explore')
assert len(probes)==196
out['variants']={}
for key in ['base','seam','cyl','cyl_seam','cap','cap_seam']:
    rows=[r for r in probes if type(r.get(key))==dict]
    out['variants'][key]=dict(n=len(rows),failed=[r['i'] for r in rows if not passing(r[key])])
for r in probes:assert r['base']['signed']==old[r['i']]['seq'][-1]['volume']
wide=read('wider-old')
for a,b,r in zip(old[196:],new[196:],wide,strict=True):
    assert r['actual']['signed']==a['seq'][-1]['volume']
    assert r['planes']['relative']<=1e-6 and r['planes']['center']<1e-5 and r['planes']['valid']
prev,after=map(read,['boundary-old','boundary-new'])
assert len(prev)==len(after)==108
for x,y in zip(prev,after):
    assert passing(x) and passing(y) and x['same'] and y['same']
    assert (x['hash']==y['hash'])==y['wall_first']==(x['ratio']<=1.)
out['boundary']=dict(n=len(after),changed=sum(not x['wall_first'] for x in after),worst=max(abs(x['signed']/(72*math.pi)-1) for x in after),center=max(x['center'] for x in after))
integ=read('integrate')
assert [r['i'] for r in integ]==out['new']['all']['any_magnitude']
out['diagnostic']={}
for name,states in [('world',[r['states'][0] for r in integ]),('local',[r['states'][-1] for r in integ])]:
    for place in ('actual','near'):
        for rule in ('default','1e-07','1e-12','1e-14'):
            values=[s[place][rule] for s in states]
            errors=values if rule=='default' else [v['error'] for v in values]
            out['diagnostic'][name+'_'+place+'_'+rule]=dict(n=len(errors),miss=sum(abs(x)>1e-6 for x in errors),worst=peak(errors))
out['cost']={}
for tag,src in [('old',old),('new',new)]:
    for j in [0,1]:
        name=tag+str(j)
        rows=read(name)
        assert len(rows)==40
        for r,x in zip(rows,src[:40],strict=True):
            assert r['file']==x['file'] and r['i']==x['i'] and len(r['ns'])==51
        out['cost'][name]=dict(median_us=median(median(r['ns']) for r in rows)/1000,median_bytes=median(r['size'] for r in rows),binary=rows[0]['binary'])
print(json.dumps(out,indent=2))
