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
P=[]
I=lire(D+'/kids/index.json',{}).get('titres') or []; louche=re.compile(r'\b(sexe?|porn\w*|erotique|hentai|serial killer|massacre|cannibal\w*)\b')
P+=[f'titre à vérifier : {x[2]}' for x in I if louche.search(norm(x[2]))]
INTERDITS={'bible black','la blue girl','urotsukidoji','boku no pico','kuroinu','night shift nurses','cool devices','stringendo','resort boin','itadaki seieki','cream lemon'}
ADULTES={'tt0387564','tt1431045','tt0121955','tt0158983','tt2911666','tt0944947','tt10919420','tt4281724','tt0163651','tt1396484','tt3322940','tt1520211','tt0903747','tt1457767'}
P+=[f'titre adulte dans la liste : {x[2]}' for x in I if x[0] in ADULTES]
noms=[norm(x[2]) for x in I]
for q in('saw','deadpool','south park','john wick','game of thrones','squid game','terrifier','american pie','fifty shades','the walking dead','breaking bad','conjuring','chucky','scream'):
    if q in noms: P.append(f'titre adulte dans la liste : {q}')
for q in('pat patrouille mission dino','reine des neiges','peppa pig','bluey','super mario','petit ours brun','miraculous'):
    if not any(all(m in n.split() for m in q.split()) for n in noms): P.append(f'introuvable : {q}')
if len(I)<2000: P.append(f'liste Kids trop courte : {len(I)}')
try: b=open(D+'/kids/recherche.bin','rb').read()      # la liste préparée pour le serveur doit contenir exactement les mêmes titres
except OSError: b=b''; print('recherche.bin absent : le serveur lira index.json')
if b and [json.loads(l) for l in b.rsplit(b'\n',len(I))[1:]]!=[x[:5] for x in I]: P.append('recherche.bin ne correspond pas à la liste Kids')
# Nika : la liste de la recherche. Assez longue, aucun titre qu'AniList classe pour adultes, et jamais confondue avec celle de Kids (le premier nombre du fichier dit laquelle c'est).
N=lire(D+'/nika/index.json',{}); T=N.get('titres') or []; X=set(N.get('adultes') or [])
if len(T)<2000: P.append(f'liste Nika trop courte : {len(T)}')
P+=[f'titre adulte dans la recherche Nika : {x[2]}' for x in T if x[0] in X or re.search(r'\b(porn\w*|erotique|uncensored|non censuree?s?)\b',norm(x[2])) or norm(x[2]) in INTERDITS]
try: n=open(D+'/nika/recherche.bin','rb').read()
except OSError: n=b''
try: F=[json.loads(l) for l in n.rsplit(b'\n',len(T))[1:]]
except ValueError: F=None
if n[:4]!=b'\2\0\0\0' or F!=[x[:5] for x in T]: P.append('nika/recherche.bin absent ou différent de la liste Nika')
if b and b[:4]!=b'\1\0\0\0': P.append('kids/recherche.bin : ce n’est pas une liste Kids')
for f,n in(('catalog/movie/top-france-films',15),('catalog/series/top-france-series',15),('catalog/movie/tele-semaine',8),('nika/catalog/series/isekai-episodes',1),('kids/catalog/movie/films',20)):
    k=len((lire(f'{D}/{f}.json',{}) or {}).get('metas') or [])
    if k<n: P.append(f'{f} : {k} titres')
# Kids : tout ce qui est affiché doit venir de la liste fermée. Doublons : signalés dans le journal, sans bloquer.
connus={x[0] for x in I}
for d in('','kids/','nika/'):
    vus,n={},0
    for c in (lire(f'{D}/{d}manifest.json',{}).get('catalogs') or []):
        L=(lire(f"{D}/{d}catalog/{c['type']}/{c['id']}.json",{}) or {}).get('metas') or []
        if d=='kids/': P+=[f"hors liste Kids : {m['name']}" for m in L if m['id'] not in connus]
        if not c.get('showInHome') and (c['id'] not in('nouveau-films','nouveau-series','derniere-chance','tele-semaine','chaines','animes-moment','pepites') if not d else c['id'] in('pour-toi','deja-vus')): continue      # Ma télé : lignes et cases « À découvrir » ; une case de plateforme montre tout ce qu'elle a
        for m in L: n+=m['id'] in vus; vus[m['id']]=c['id']
    print('doublons',d or 'ma télé',':',n)
print('Contrôle :',P or 'tout est bon'); sys.exit(1 if P else 0)
