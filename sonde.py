# récolte complète + thèmes Wikidata + titres similaires JustWatch, gardés pour régler les ressemblances hors ligne
import base,json,gzip,time,os,urllib.request,urllib.parse,datetime as D,shutil,collections
from zoneinfo import ZoneInfo
from commun import *
now=D.datetime.now(ZoneInfo('Europe/Paris')); t0=time.time(); X,dispo=base.recolte(now); print('récolte',len(X),round(time.time()-t0),'s',flush=True)
cache=lire('base-cache/imdb.json',{}); GI=base.genres.imdb([base.juste(x) for x in X.values() if base.juste(x)],cache,now)
enf=[t[0] for t in json.loads(http(SITE+'kids/index.json'))['titres']]; ani=[t[0] for t in json.loads(http(SITE+'nika/index.json'))['titres']]
os.makedirs('essai-base',exist_ok=True)
for x in X.values():
    c=x['content']; c['credits']=[q for q in c.get('credits') or [] if q['role'] in('DIRECTOR','CREATOR')][:6]+[q for q in c.get('credits') or [] if q['role']=='ACTOR'][:6]
json.dump([X,sorted(dispo),{k:v for k,v in GI.items()},enf,ani],gzip.open('essai-base/recolte.json.gz','wt',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
S={}; K=list(X); t0=time.time()
for a in range(0,len(K),100):
    L=K[a:a+100]; idn=lambda k:('tm' if k.startswith('MOVIE') else 'ts')+''.join(z for z in k if z.isdigit())
    try: d=json.loads(http('https://apis.justwatch.com/graphql',{'query':'{'+' '.join(f'a{i}:node(id:"{idn(k)}"){{... on MovieOrShow{{similarTitlesV2(country:FR){{edges{{node{{... on MovieOrShow{{objectId objectType}}}}}}}}}}}}' for i,k in enumerate(L))+'}','variables':{}})).get('data') or {}
    except Exception as e: print('lot',a,repr(e)[:150],flush=True); continue
    for i,k in enumerate(L): S[k]=[e['node']['objectType']+str(e['node']['objectId']) for e in ((d.get(f'a{i}') or {}).get('similarTitlesV2') or {}).get('edges') or [] if e.get('node')]
print('similaires',sum(map(bool,S.values())),round(time.time()-t0),'s',flush=True); json.dump(S,gzip.open('essai-base/similaires.json.gz','wt'),separators=(',',':'))
I=sorted({base.juste(x) for x in X.values() if base.juste(x) and str(base.juste(x)).startswith('tt')}); W=collections.defaultdict(list); t0=time.time()
def wiki(q):
    for i in range(6):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request('https://query.wikidata.org/sparql',urllib.parse.urlencode({'query':q,'format':'json'}).encode(),{'User-Agent':'ma-tele/1.0 (https://github.com/Maxndash-sketch/ma-tele)','Accept':'application/sparql-results+json'}),timeout=120).read())['results']['bindings']
        except Exception as e: p=int((getattr(e,'headers',None) or {}).get('Retry-After') or 30); print('wikidata',repr(e)[:100],p,flush=True); time.sleep(min(120,p))
    return []
for a in range(0,len(I),1500):
    B=wiki('SELECT ?i ?p ?g WHERE { VALUES ?i {'+' '.join(f'"{i}"' for i in I[a:a+1500])+'} ?f wdt:P345 ?i. VALUES ?p {wdt:P136 wdt:P921 wdt:P8345 wdt:P179 wdt:P144 wdt:P1434} ?f ?p ?g. FILTER(isIRI(?g)) }')
    for z in B: W[z['i']['value']].append(z['p']['value'].rsplit('/',1)[1]+':'+z['g']['value'].rsplit('/',1)[1])
    print('wikidata',a,len(B),round(time.time()-t0),'s',flush=True); time.sleep(3)
n=collections.Counter(g.split(':')[1] for L in W.values() for g in set(L)); top=[g for g,k in n.most_common(1500) if k>=2]; N={}
for a in range(0,len(top),500):
    for z in wiki('SELECT ?g ?l WHERE { VALUES ?g {'+' '.join('wd:'+g for g in top[a:a+500])+'} ?g rdfs:label ?l. FILTER(lang(?l)="en") }'): N[z['g']['value'].rsplit('/',1)[1]]=z['l']['value']
    time.sleep(3)
json.dump([W,N],gzip.open('essai-base/wiki.json.gz','wt',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
shutil.copy('base-cache/sens.npz','essai-base/sens.npz'); os.system('ls -la essai-base')
