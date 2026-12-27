import json,os,time,urllib.request,urllib.parse,concurrent.futures as cf
from commun import http,SITE,lire
F='https://cataloguefr.pages.dev/eyJuIjoiRmljaGVzIEZSIiwiciI6W10sImQiOjAsImMiOltdLCJzdiI6MSwic2ciOjEsInR2IjoyfQ/'
os.makedirs('essai-base',exist_ok=True)
def brut(u,t=60):
    q=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}); return urllib.request.urlopen(q,timeout=t).read()
for f in('base/base.bin','base/plus.bin','base/base.json','base/animes.json','vogue.json','accueil.json'):
    b=brut(SITE+f); open('essai-base/'+f.split('/')[-1],'wb').write(b); print('BASE',f,len(b))
def fiche(t,i):
    try: m=json.loads(brut(F+f'meta/{t}/{i}.json',25)).get('meta') or {}
    except Exception as e: return repr(e)[:80]
    return {k:(str(m.get(k))[:110] if m.get(k) else '') for k in('id','imdb_id','name','background','poster','logo','releaseInfo')}|{'videos':len(m.get('videos') or [])}
for t,i in(('series','tt9723346'),('series','tt31461947')): print('FICHE',i,fiche(t,i))
for q in('Petit Ours Brun','Wallace et Gromit','Wallace & Gromit','Oggy et les Cafards','Doug','Les Dalton','Pingu'):
    for t,c in(('series','recherche-series'),('movie','recherche-films')):
        try: L=json.loads(brut(F+f'catalog/{t}/{c}/search={urllib.parse.quote(q)}.json',25)).get('metas') or []
        except Exception as e: print('RECH',q,t,repr(e)[:80]); continue
        for m in L[:6]: print('RECH',q,'|',t,m.get('id'),m.get('imdb_id'),m.get('name'),m.get('releaseInfo'),'fond' if m.get('background') else 'SANS FOND')
C=lire('cache.json',{}); L={k[5:]:v for k,v in C.items() if k.startswith('logo|')}; print('CACHE',len(C),len(L))
A={}
for d in('','kids/','sans-animes/'):
    try: man=json.loads(http(SITE+d+'manifest.json'))
    except Exception as e: print(d,e); continue
    for c in man['catalogs']:
        try: M=json.loads(http(f"{SITE}{d}catalog/{c['type']}/{c['id']}.json",essais=1))['metas']
        except Exception: continue
        for r,m in enumerate(M): A.setdefault((m['type'],m['id']),[m['name'],set()])[1].add(d+c['id'])
print('AFFICHES',len(A)); vide=[(k,v) for k,v in A.items() if (c:=L.get('|'.join(k))) and len(c)>2 and not c[2]]
print('SANSFOND',len(vide)); 
def poids(k):
    try: b=brut(f'https://postersplus.cc/poster?stremio_id={k[1]}&type={k[0]}&label_language=fr&logo_language=fr&shape=landscape',40); return len(b),b[:4]
    except Exception as e: return repr(e)[:70],b''
print('TEMOIN',poids(('series','tt9723346')),poids(('series','tt31461947')),poids(('series','tt1942683')),poids(('series','tt2580046')))
T=list(A); print('A PESER',len(T)); deb=time.time(); R={}
with cf.ThreadPoolExecutor(8) as ex:
    for k,p in zip(T[:0] or [x[0] for x in vide],ex.map(poids,[x[0] for x in vide])): R[k]=p
for k,v in sorted(vide,key=lambda x:str(R.get(x[0]))): print('VIDE',k[0],k[1],v[0],R.get(k,('',))[0],sorted(v[1])[:5],L.get('|'.join(k))[3][:30] if len(L.get('|'.join(k)))>3 else '')
