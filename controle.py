"""Contrôle avant publication. Un problème de sécurité sur Kids bloque tout : la version en ligne reste en place et GitHub envoie un courriel."""
import json,os,re,sys
from commun import *
D=sys.argv[1]; apres='--apres' in sys.argv; E=lire(D+'/etat.json',{})
if apres:                                    # après publication : une source en panne deux calculs de suite mérite un courriel
    avant=set(lire('etat-avant.json',{}).get('pannes') or []); dur=sorted(avant&set(E.get('pannes') or []))
    if dur: sys.exit('En panne deux fois de suite : '+', '.join(dur))
    print('Aucune panne durable.'); sys.exit()
try: garder('./etat-avant.json',json.loads(http(SITE+'etat.json',essais=2)))
except Exception as e: print('état précédent illisible',repr(e)[:80])
def cherche(q): return (lire(f'{D}/kids/catalog/movie/recherche/search={q}.json',{}) or {}).get('metas') or []
P=[]
for q in('saw','deadpool','south park','john wick','game of thrones','squid game','terrifier','american pie','fifty shades','the walking dead','breaking bad','conjuring','chucky','scream'):
    r=[m for m in cherche(q) if norm(m['name'])==q]   # titre exact : « Tom Sawyer » a le droit de sortir pour « saw »
    if r: P.append(f'« {q} » donne {r[0]["name"]}')
for q in('pat patrouille','pat patrouille mission dino','mission dino','reine des neiges','peppa pig','bluey','mario','petit ours brun','miraculous'):
    if not cherche(q): P.append(f'« {q} » ne donne rien')
I=lire(D+'/kids/index.json',{}).get('titres') or []; louche=re.compile(r'\b(sexe?|porn\w*|erotique|hentai|serial killer|massacre|cannibal\w*)\b')
P+=[f'titre à vérifier : {x[2]}' for x in I if louche.search(norm(x[2]))]
ADULTES={'tt0387564','tt1431045','tt0121955','tt0158983','tt2911666','tt0944947','tt10919420','tt4281724','tt0163651','tt1396484','tt3322940','tt1520211','tt0903747','tt1457767'}
P+=[f'titre adulte dans la liste : {x[2]}' for x in I if x[0] in ADULTES]
if len(I)<2000: P.append(f'liste Kids trop courte : {len(I)}')
for f,n in(('catalog/movie/top-france-films',15),('catalog/series/top-france-series',15),('catalog/movie/tele-semaine',8),('nika/catalog/series/isekai-episodes',1),('kids/catalog/movie/films',20)):
    k=len((lire(f'{D}/{f}.json',{}) or {}).get('metas') or [])
    if k<n: P.append(f'{f} : {k} titres')
print('Contrôle :',P or 'tout est bon'); sys.exit(1 if P else 0)
