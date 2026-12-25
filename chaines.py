"""Plateformes des chaînes françaises : TF1+, M6+, france.tv, Arte (et Canal+ pour les tops).
Sources : tops du jour par service pour la France (copie publique fp-crawler des tops FlixPatrol) et tendances JustWatch par service.
Si une source manque, le reste continue sans elle."""
import datetime as D
from collections import defaultdict
from commun import *
FP='https://raw.githubusercontent.com/0xConstant1/fp-crawler/main/catalogs/france.json'
SERV={'canal':'canal+','tf1':'tf1+','m6':'m6+','france-tv':'france.tv','crunchyroll':'crunchyroll'}
PAQ={'arte':'art','france.tv':'fra','m6+':'sxp','tf1+':'tf1'}     # codes JustWatch ; TF1+ en dernier, car il reprend des programmes d'Arte
AUTRES={'canal+':'cpd','crunchyroll':'cru','netflix':'nfx','amazon prime video':'prv','disney plus':'dnp','hbo max':'mxx','apple tv':'atp','paramount plus':'pmp'}      # seulement pour les cases « Plateformes »
CASES={'netflix':'netflix','amazon prime video':'prime','disney plus':'disney','hbo max':'hbo','apple tv':'apple','paramount plus':'paramount','canal+':'canal','tf1+':'tf1','m6+':'m6','france.tv':'francetv','crunchyroll':'crunchyroll'}
OFFRE=['ADS','FREE','FLATRATE']
def lire_tops(now,T):
    """Ajoute les tops français à T (type -> service -> {tmdb: rang}). Rend (titres à retrouver, services au classement mixte, émissions à écarter)."""
    titres,mixte,hors={},set(),set()
    try:
        d=json.loads(http(FP,essais=3)); j=D.datetime.strptime(d['date'],'%B %d, %Y').date()
        if (now.date()-j).days>4: raise RuntimeError(f'tops trop vieux : {j}')
    except Exception as e: print('tops des chaînes indisponibles',repr(e)[:150]); return titres,mixte,hors
    C={c['catalog_id']:c['entries'] for c in d['charts']}
    for k,L in C.items():
        if k.split('.')[-1] in('reality-shows','documentaries'): hors|={('movie' if e['tmdb']['media_type']=='movie' else 'series',str(e['tmdb']['id'])) for e in L if (e.get('tmdb') or {}).get('id')}
    for s,nom in SERV.items():
        for cat,typ in(('movies','movie'),('series','series'),('overall',None)):
            for e in C.get(f'{s}.{cat}',[]):
                i=e.get('tmdb') or {}
                if not i.get('id') or not i.get('media_type'): continue
                t='movie' if i['media_type']=='movie' else 'series'; k=str(i['id'])
                if typ and t!=typ: continue
                if typ is None and C.get(f"{s}.{'movies' if t=='movie' else 'series'}"): continue   # le top par type est plus précis
                T.setdefault(t,{}).setdefault(nom,{}).setdefault(k,e['rank']-1); titres[(t,k)]=(e['title'],nom)
                if typ is None: mixte.add((t,nom))
    print('tops des chaînes du',j,':',{f'{t} {s}':len(T[t][s]) for t in('movie','series') for s in SERV.values() if s in T.get(t,{})})
    return titres,mixte,hors
def retrouver(titres,connus,jw):
    """Le top donne un identifiant TMDB et un titre : on cherche la fiche française par le titre, et on ne garde que l'identifiant exact."""
    N={}; rate=[]
    for (t,k),(titre,_) in titres.items():
        if (t,k) in connus: continue
        try: L=jw({'searchQuery':titre,'objectTypes':['MOVIE' if t=='movie' else 'SHOW']},'POPULAR',8)
        except Exception as e: print('recherche',titre,repr(e)[:80]); continue
        x=next((x for x in L if str(x['content']['externalIds'].get('tmdbId'))==k),None)
        if x: N[(t,k)]=x
        else: rate.append(titre)
    print('tops des chaînes : fiches trouvées',len(N),'; absentes de JustWatch',rate); return N
def par_service(jw):
    """Ce qui monte sur chaque service gratuit français, films et séries à part."""
    R={}
    for s,p in (PAQ|AUTRES).items():
        for t,ot in(('movie','MOVIE'),('series','SHOW')):
            try: R[(t,s)]=jw({'objectTypes':[ot],'packages':[p],'monetizationTypes':OFFRE},'TRENDING',100)
            except Exception as e: print('tendances',s,t,repr(e)[:100]); R[(t,s)]=[]
    return R
def ligne(now,T,NOEUDS,SERVICE,mixte,hors,deja,plats,NOM,meta,note,quitte):
    """Une seule ligne, films et séries mélangés, surtout de la création française, sans répéter les lignes Top France."""
    pts,node,ou=defaultdict(float),{},defaultdict(dict)
    for (t,s),L in SERVICE.items():
        for r,x in enumerate(L[:30] if s in PAQ else []):
            k=(t,str(x['content']['externalIds'].get('tmdbId') or x['objectId'])); node[k]=x; pts[k]+=.55*(30-r)/30; ou[k].setdefault(s,None)
    for k,x in NOEUDS.items(): node.setdefault(k,x)
    for t in('movie','series'):
        for s in PAQ:
            for i,r in T.get(t,{}).get(s,{}).items():
                if (t,i) in node: pts[(t,i)]+=(.9 if (t,s) in mixte else 1)*(13-r)/13; ou[(t,i)][s]=r+1
    L=[]
    for k,x in node.items():
        if k not in pts or k in hors: continue
        c=x['content']; g={z.get('shortName') for z in c.get('genres') or []}; m=meta(x,k[0])
        if not m or m['id'] in deja or g&{'rly','doc','spt'} or not c.get('shortDescription'): continue
        a=now.year-(c.get('originalReleaseYear') or 1980); sc=(c.get('scoring') or {}).get('imdbScore')
        fr=1.7 if 'FR' in (c.get('productionCountries') or []) else 1
        frais=1.35 if a<=0 else 1.25 if a<=2 else 1.1 if a<=6 else 1 if a<=12 else .75 if a<=25 else .6
        q=.8 if not sc else 1.15 if sc>=7.5 else 1 if sc>=6.4 else .75 if sc>=5.6 else .35
        if fr>1 and any(r and r<=6 for r in ou[k].values()): q=max(q,.9 if k[0]=='series' else .6)      # une série française très regardée reste, même mal notée
        jeune=.4 if 'ani' in g and 'fml' in g else 1
        L.append((pts[k]*fr*frais*q*jeune,k,x,m))
    L.sort(key=lambda z:(-z[0],z[1])); ns,nt=defaultdict(int),defaultdict(int); out=[]
    for s,k,x,m in L:
        o=sorted(ou[k].items(),key=lambda z:(z[1] or 99)); p=o[0][0]; r=o[0][1]
        if ns[p]>=9 or nt[k[0]]>=14: continue
        ns[p]+=1; nt[k[0]]+=1; an=m['releaseInfo']; tous=[NOM[q] for q,_ in o]+[NOM[q] for q in plats(x) if q not in ou[k]]
        genre='' if (k[0],p) in mixte else ' des films' if k[0]=='movie' else ' des séries'
        phrase=f"🏆 N° {r}{genre} sur {NOM[p]} en ce moment" if r else ''
        m['description']=(phrase+'\n' if phrase else '')+'📺 '+' · '.join(tous[:3])+quitte(x,[q for q,_ in o]+[q for q in plats(x) if q not in ou[k]])+'\n'+m['description'].lstrip('\n')
        m['releaseInfo']=' · '.join(z for z in((f'N° {r} · ' if r else '')+NOM[p],an) if z); m['_c']=phrase; m['_s']=round(s,2); out.append(m)
        if len(out)==24: break
    print('ligne des chaînes :',len(out),dict(ns),dict(nt),len(L)); return out
def cases(T,NOEUDS,SERVICE,mixte,hors,meta,NOM):
    """Listes des cases « Plateformes » : le vrai top du jour d'abord, puis ce qui monte sur le service. Jamais affichées sur l'accueil."""
    N=dict(NOEUDS); out={}
    for (t,s),L in SERVICE.items():
        for x in L: N.setdefault((t,str(x['content']['externalIds'].get('tmdbId') or x['objectId'])),x)
    sur={(t,norm(x['content']['title']),x['content'].get('originalReleaseYear')):x for (t,_),x in N.items() if x['content']['externalIds'].get('imdbId')}
    for s,code in CASES.items():
        for t in('movie','series'):
            R=[]; vus=set(); ids=set(); top=sorted(T.get(t,{}).get(s,{}).items(),key=lambda z:z[1])
            for k,rang in top+[(str(x['content']['externalIds'].get('tmdbId') or x['objectId']),None) for x in SERVICE.get((t,s),[])]:
                x=N.get((t,k))
                if x and not x['content']['externalIds'].get('imdbId'): x=sur.get((t,norm(x['content']['title']),x['content'].get('originalReleaseYear')),x)      # JustWatch a parfois deux fiches : on garde la complète
                if not x or k in vus or (t,k) in hors or any(g.get('shortName')=='rly' for g in x['content'].get('genres') or []): continue
                m=meta(x,t,(f"🏆 N° {rang+1}{'' if (t,s) in mixte else ' des films' if t=='movie' else ' des séries'} sur {NOM[s]} en ce moment\n" if rang is not None else '')+'📺 '+NOM[s])
                if not m or m['id'] in ids or (rang is None and not m.get('background')): continue
                vus.add(k); ids.add(m['id'])
                if rang is not None: m['releaseInfo']=f"N° {rang+1} · {m['releaseInfo']}"
                R.append(m)
            out[f"{t}/{code}-{'films' if t=='movie' else 'series'}"]=R[:80]
    print('cases :',{k:len(v) for k,v in out.items()}); return out
