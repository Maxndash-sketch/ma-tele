import json,os,re,urllib.request,urllib.parse
from commun import http,norm
U='https://apis.justwatch.com/graphql'; os.makedirs('essai-sortie',exist_ok=True); O=open('essai-sortie/noms.txt','w',encoding='utf8')
F='''id objectId objectType content(country:FR,language:"fr"){title originalTitle originalReleaseYear genres{shortName} externalIds{tmdbId imdbId} scoring{imdbScore imdbVotes}} offers(country:FR,platform:WEB){monetizationType package{shortName}}'''
def g(q):
    try: return json.loads(http(U,{'query':q},essais=2))
    except Exception as e:
        try: return {'err':e.read().decode()[:600]}
        except Exception: return {'err':repr(e)[:200]}
def offre(x):
    M={}
    for o in x.get('offers') or []: M.setdefault(o['monetizationType'],set()).add(o['package']['shortName'])
    return ' '.join(k+':'+','.join(sorted(v)[:6]) for k,v in M.items() if k!='CINEMA')
sec=''; N=[]
for l in open('noms.txt',encoding='utf8'):
    l=l.strip()
    if l.startswith('['): sec=l; continue
    N+=[(sec,z.rsplit(' ',1)[0],int(z.rsplit(' ',1)[1])) for z in l.split('|') if z.strip() and not z.endswith(' 0')]
for a in range(0,len(N),8):
    L=N[a:a+8]; q='{'+' '.join(f'a{i}:popularTitles(country:FR,first:6,filter:{{searchQuery:{json.dumps(t,ensure_ascii=False)}}}){{edges{{node{{... on MovieOrShow{{{F}}}}}}}}}' for i,(s,t,y) in enumerate(L))+'}'; d=g(q)
    if not d.get('data'): print('ERR',str(d)[:300]); continue
    for i,(s,t,y) in enumerate(L):
        E=[e['node'] for e in d['data'][f'a{i}']['edges']]; c=[x for x in E if abs((x['content'].get('originalReleaseYear') or 0)-y)<=1]
        x=next((x for x in c if norm(x['content']['title'])==norm(t) or norm(x['content'].get('originalTitle') or '')==norm(t)),c[0] if c else None)
        O.write(f"{s}\t{t}\t{y}\t"+('RIEN '+' / '.join(f"{z['content']['title']} {z['content']['originalReleaseYear']}" for z in E[:3]) if not x else f"{x['content']['externalIds'].get('imdbId')}\t{x['id']}\t{x['content']['title']}\t{x['content']['originalReleaseYear']}\t{(x['content'].get('scoring') or {}).get('imdbScore')}\t{(x['content'].get('scoring') or {}).get('imdbVotes')}\t{offre(x)}")+'\n')
S=open('essai-sortie/proches.txt','w',encoding='utf8')
for args in('country:FR,filters:{},allowSponsoredRecommendations:{country:FR,platform:WEB,appId:"3.8.2",pageType:VIEW_TITLE_DETAIL,placement:SIMILAR_TITLES,language:"fr",testingMode:false,testingModeCampaignName:null}','country:FR,filters:{}','country:FR'):
    d=g('{node(id:"ts20945"){... on MovieOrShow{content(country:FR,language:"fr"){title} similarTitlesV2('+args+'){edges{node{... on MovieOrShow{'+F+'}}}}}}}'); S.write('ESSAI '+args[:40]+' '+json.dumps(d,ensure_ascii=False)[:1500]+'\n')
    if (d.get('data') or {}).get('node'): break
W='https://query.wikidata.org/sparql?format=json&query='
q='''SELECT ?g ?gLabel ?i WHERE { VALUES ?n {"splatter film"@en "slasher film"@en "comedy horror"@en "body horror"@en "zombie film"@en "sword and sorcery film"@en "high fantasy film"@en "dark fantasy"@en "heroic fantasy"@en "medieval fantasy"@en "gore"@en "fantasy television series"@en "comedy horror film"@en "splatstick film"@en "exploitation film"@en "epic fantasy"@en "high fantasy"@en "sword and sorcery"@en} ?g rdfs:label ?n. ?f wdt:P136 ?g; wdt:P345 ?i; wdt:P577 ?d. FILTER(YEAR(?d)>=1975) SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } }'''
try:
    r=json.loads(urllib.request.urlopen(urllib.request.Request(W+urllib.parse.quote(q),headers={'User-Agent':'ma-tele/1.0 (https://github.com/Maxndash-sketch/ma-tele)'}),timeout=90).read())['results']['bindings']; D={}
    for b in r: D.setdefault((b['g']['value'].split('/')[-1],b['gLabel']['value']),set()).add(b['i']['value'])
    for k,v in sorted(D.items(),key=lambda z:-len(z[1])): S.write(f'WIKI {k} {len(v)} {sorted(v)[-12:]}\n')
except Exception as e: S.write('WIKI '+repr(e)[:300]+'\n')
