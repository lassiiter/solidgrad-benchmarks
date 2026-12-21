from design import *
def rows(k):return list(map(json.loads,open(d/(k+'.jsonl'))))
programs=rows('programs')
local=rows('local')
def cases():
    for x,a,b in zip(programs,rows('old-native'),rows('after-native'),strict=True):
        if 'body' in a or 'body' not in b:continue
        i=int(x['id'])
        for name,y in zip(['before','local','after'],[x,local[i],programs[i+1]]):
            yield dict(y,id=f'{i}-{name}')
if __name__=='__main__':
    for y in cases():print(json.dumps(y))
