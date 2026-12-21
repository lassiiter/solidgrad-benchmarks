from pathlib import Path
d=Path(__file__).parent
s=(d/'adjacent.py').read_text()
s=s[:s.index('    h=p.capture')]+'''    print(json.dumps(dict(spec=json.loads(p.spec_json),id='neighbor-'+str(i),theta=t.tolist(),edit=u.tolist(),gap=s['gap'],n=n)))
'''+s[s.index('def cases()'):s.index('with tempfile.TemporaryDirectory()')]+'''
for i,s in enumerate(cases()):check(s,None)
'''
exec(s)
