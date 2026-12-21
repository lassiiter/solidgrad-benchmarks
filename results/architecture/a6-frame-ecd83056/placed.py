"""Isolate STEP placement conventions with the original analytic profile."""
import sys,re,json,math
from pathlib import Path
import cadquery as cq
from solidgrad import _solidgrad as sg
from design import make
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import measure,error
import numpy as np
d=Path(__file__).parent
def rows(name):return list(map(json.loads,open(d/(name+'.jsonl'))))
programs=rows('programs')
refs={tuple(x['theta']):x for x in rows('control')}
def place(raw,dx,mode):
    if mode=='local':return raw
    i=raw.index(' = ADVANCED_BREP_SHAPE_REPRESENTATION')
    part,body,ctx=re.findall(r'#(\d+) = ADVANCED_BREP_SHAPE_REPRESENTATION\(\x27\x27,\(#(\d+)\),#(\d+)\);',raw)[0]
    sdr,shape=re.findall(r'#(\d+) = SHAPE_DEFINITION_REPRESENTATION\(#(\d+),#\d+\);',raw)[0]
    parent=re.findall(r"#"+shape+" = PRODUCT_DEFINITION_SHAPE\\('','',#([0-9]+)\\);",raw)[0]
    pdctx=re.findall(r"#"+parent+" = PRODUCT_DEFINITION\\('design','',#\\d+,#(\\d+)\\);",raw)[0]
    pc=re.findall(r"PRODUCT_CONTEXT\\('',#\\d+,'mechanical'\\)",raw)
    pcid=re.findall('#([0-9]+) = PRODUCT_CONTEXT',raw)[0]
    raw=raw[:raw.rindex('#',0,i)]
    raw+=f"""#8000 = CARTESIAN_POINT('', (0.,0.,0.));
#8001 = DIRECTION('', (0.,0.,1.));
#8002 = DIRECTION('', (1.,0.,0.));
#8003 = AXIS2_PLACEMENT_3D('',#8000,#8001,#8002);
#8004 = CARTESIAN_POINT('', ({dx:.16E},0.,0.));
#8005 = AXIS2_PLACEMENT_3D('',#8004,#8001,#8002);
"""
    if mode=='axis':
        raw+=f"#{part} = ADVANCED_BREP_SHAPE_REPRESENTATION('',(#8005,#{body}),#{ctx});\n"
    else:
        raw+=f"#8010 = ADVANCED_BREP_SHAPE_REPRESENTATION('',(#8003,#{body}),#{ctx});\n"
        if mode=='mapped':
            raw+=f"""#8011 = REPRESENTATION_MAP(#8003,#8010);
#8012 = MAPPED_ITEM('',#8011,#8005);
#{part} = SHAPE_REPRESENTATION('',(#8003,#8012),#{ctx});
"""
        if mode=='assembly':
            raw+=f"""#{part} = SHAPE_REPRESENTATION('',(#8003,#8005),#{ctx});
#8015 = PRODUCT('Part','Part','', (#{pcid}));
#8016 = PRODUCT_DEFINITION_FORMATION('','',#8015);
#8017 = PRODUCT_DEFINITION('design','',#8016,#{pdctx});
#8018 = PRODUCT_DEFINITION_SHAPE('','',#8017);
#8019 = SHAPE_DEFINITION_REPRESENTATION(#8018,#8010);
#8020 = NEXT_ASSEMBLY_USAGE_OCCURRENCE('1','instance','',#{parent},#8017,$);
#8021 = PRODUCT_DEFINITION_SHAPE('','',#8020);
#8022 = ITEM_DEFINED_TRANSFORMATION('','',#8003,#8005);
#8023 = ( REPRESENTATION_RELATIONSHIP('','',#8010,#{part}) REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION(#8022) SHAPE_REPRESENTATION_RELATIONSHIP() );
#8024 = CONTEXT_DEPENDENT_SHAPE_REPRESENTATION(#8023,#8021);
"""
    return raw+f"#{sdr} = SHAPE_DEFINITION_REPRESENTATION(#{shape},#{part});\nENDSEC;\nEND-ISO-10303-21;\n"
def compare(x,raw,dx):
    path=d/'probe.step'
    path.write_text(raw)
    s=x['scale']
    a=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    b=a.translate((-dx,0.,0.))
    props=measure(b)
    values=[v/s**n for v,n in zip(props['values'],[3,4,4,4]+[5]*6)]
    return dict(valid=a.isValid(),solids=len(a.Solids()),shells=len(a.Shells()),faces=len(a.Faces()),bounds=error(np.array(props['bounds'])/s,[0,0,0,20,15,10]),placement=a.Solids()[0].location().toTuple()[0],properties=error(values,refs[tuple(x['theta'])]['values']),values=values)
def export(x):return sg.Program.from_json(json.dumps(x['spec'])).export_step_bytes(x['theta']).decode()
if __name__=='__main__':
    for i in [66,336,41]:
        x=programs[i]; dx=x['x']
        local=make(i,x['scale'],0.,x['k'],x['split'],x['order'],x['delta'],'before')
        local['theta']=x['theta']
        raw=export(local)
        (d/f'{i}.step').write_text(export(x))
        for mode in ('local','axis','mapped','assembly'):
            try:
                r=compare(x,place(raw,dx,mode),0. if mode=='local' else dx)
                print(i,mode,r['valid'],r['solids'],r['placement'],r['bounds'],r['properties'])
            except Exception as e: print(i,mode,repr(e))
