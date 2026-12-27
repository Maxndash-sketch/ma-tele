import json,time,os
from commun import *
U='https://apis.justwatch.com/graphql'; out={}
def g(q,v=None):
    t=time.time(); d=json.loads(http(U,{'query':q,'variables':v or {}})); return d,round(time.time()-t,1)
T=[('House of the Dragon','SHOW'),('Game of Thrones','SHOW'),('Le Seigneur des anneaux : La Communauté de l\'anneau','MOVIE'),('Descendants','MOVIE'),('Get Out','MOVIE'),('Les Anneaux de pouvoir','SHOW'),('The Guilty','MOVIE'),('Rambo','MOVIE'),('Breaking Bad','SHOW'),('Zootopie','MOVIE'),('Secrets d\'histoire','SHOW'),('Heartstopper','SHOW')]
ids=[]
for t,o in T:
    d,_=g('query A($f:TitleFilter){popularTitles(country:FR,first:3,filter:$f){edges{node{... on MovieOrShow{id objectId objectType content(country:FR,language:"fr"){title originalReleaseYear}}}}}}',{'f':{'searchQuery':t,'objectTypes':[o]}})
    e=d['data']['popularTitles']['edges']; 
    if e: ids.append(e[0]['node']); print(t,'->',e[0]['node'])
F='id content(country:FR,language:"fr"){title originalReleaseYear externalIds{imdbId}}'
for x in ids:
    d,s=g('{node(id:"%s"){... on MovieOrShow{similarTitlesV2(country:FR){edges{node{... on MovieOrShow{%s}}}}}}}'%(x['id'],F)); L=[(e['node']['content']['title'],e['node']['content']['originalReleaseYear']) for e in (((d.get('data') or {}).get('node') or {}).get('similarTitlesV2') or {}).get('edges') or []]
    out[x['content']['title']]=L; print(x['content']['title'],len(L),s,L[:14],flush=True)
    if not L: print(str(d)[:300])
p,_=g('query A{popularTitles(country:FR,first:100){edges{node{... on MovieOrShow{id}}}}}'); I=[e['node']['id'] for e in p['data']['popularTitles']['edges']]
for n in (10,25,50,100):
    try:
        d,s=g('{'+' '.join(f'a{k}:node(id:"{i}"){{... on MovieOrShow{{similarTitlesV2(country:FR){{edges{{node{{... on MovieOrShow{{id}}}}}}}}}}}}' for k,i in enumerate(I[:n]))+'}'); r=d.get('data') or {}; print('lot',n,s,'s',sum(bool(((v or {}).get('similarTitlesV2') or {}).get('edges')) for v in r.values()),'pleins',str(d.get('errors'))[:200],flush=True)
    except Exception as e: print('lot',n,repr(e)[:200],flush=True)
os.makedirs('essai-sortie',exist_ok=True); json.dump(out,open('essai-sortie/similaires.json','w'),ensure_ascii=False)
