"""Keep prior checks and measure expected rounding changes against original limits."""
from pathlib import Path
d=Path(__file__).parent
c=d.parent/'a6-tilted-spin-reg/checks/confirm.sh'
s=c.read_text()
assert '    assert r==s' in s
s=s.replace("    assert r==s", """    assert r.keys()==s.keys()
    assert all(r[k]==s[k] for k in ('id','n','reuse'))
    assert r['minimum']>0 and max(r['errors'].values())<1e-8
    assert r['errors'].keys()==s['errors'].keys()
    def compare(x,y):
        if isinstance(x,list):
            for a1,b1 in zip(x,y,strict=True):compare(a1,b1)
        else:assert abs(x-y)<1e-8*max(1,abs(y))
    for key in ['values','jac','grad','minimum']:compare(r[key],s[key])""").replace('Development accuracy unchanged','Development accuracy checked')
c.write_text(s)
p=d/'regression.py'
s=p.read_text().replace("            assert ('.step'", """            if k=='confirmation' and '.step' not in field:
                assert field.startswith(('[].outcome.pairs[].result.', '[].outcome.differences[].edits[].y'))
                assert stats[3]<1e-8
                continue
            assert ('.step'""")
p.write_text(s)
