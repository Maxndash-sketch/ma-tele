#!/usr/bin/env python3
"""Génère l'addon statique « Ma télé » (Nuvio/Stremio) : tendances France toutes plateformes + films à la télé.
Sources : JustWatch (popularité et disponibilité en France), tops de Catalogue FR, programme TV XMLTV Fr.
Aucune clé. Sortie : dossier public/ (manifest.json, catalog/…, semaine.json)."""
import base64,json,os,re,sys,time,datetime as D,xml.etree.ElementTree as ET
from collections import defaultdict
from zoneinfo import ZoneInfo
from commun import SITE,IDENTIFIANTS,VRAIS,http,norm,ecrivain,lire,garder,secours,masquer,sombre,vrai,est_anime
import kids,nika,classements,chaines,nouveautes,genres,famille,cinema,univers
PARIS=ZoneInfo('Europe/Paris'); NOW=D.datetime.now(PARIS); OUT=sys.argv[1] if len(sys.argv)>1 else 'public'
CACHE='cache.json'; cache=lire(CACHE,{}); HIST='donnees/historique.json'; histo=lire(HIST,{})
FR='''objectId objectType content(country:"FR",language:"fr"){title originalTitle originalReleaseYear originalReleaseDate runtime shortDescription genres{shortName translation(language:"fr")} productionCountries externalIds{tmdbId imdbId} scoring{imdbScore imdbVotes tmdbScore} posterUrl(profile:S332,format:WEBP) backdrops(profile:S1440,format:WEBP){backdropUrl} credits(role:DIRECTOR){name}} offers(country:"FR",platform:WEB){monetizationType availableTo package{clearName}}'''
Q='query P($n:Int!,$f:TitleFilter,$s:PopularTitlesSorting!){popularTitles(country:"FR",first:$n,filter:$f,sortBy:$s){edges{node{__typename ... on MovieOrShow{%s}}}}}'%FR
def jw(f,s='POPULAR',n=50):
    d=json.loads(http('https://apis.justwatch.com/graphql',{"operationName":"P","query":Q,"variables":{"n":n,"s":s,"f":f}}))
    if d.get('errors') and not d.get('data'): raise RuntimeError(d['errors'][0]['message'])
    return [e['node'] for e in d['data']['popularTitles']['edges']]
QP=Q.replace('$n:Int!','$n:Int!,$a:String').replace('first:$n,','first:$n,after:$a,').replace('{edges{','{pageInfo{endCursor hasNextPage} edges{',1)
def jwp(f,pages):
    """Plusieurs pages de 100 titres, du plus au moins populaire."""
    a=None; L=[]
    for _ in range(pages):
        d=json.loads(http('https://apis.justwatch.com/graphql',{"operationName":"P","query":QP,"variables":{"n":100,"s":'POPULAR',"f":f,"a":a}}))
        if not d.get('data'): raise RuntimeError(str(d.get('errors'))[:200])
        p=d['data']['popularTitles']; L+=[e['node'] for e in p['edges']]; a=p['pageInfo']['endCursor']
        if not p['pageInfo']['hasNextPage']: break
    return L
IMG='https://images.justwatch.com'
MAJ={'netflix':1.2,'amazon prime video':1.1,'disney plus':1.1,'canal+':1.0,'hbo max':1.0,'apple tv':.95,'paramount plus':.95,'crunchyroll':.7,'tf1+':.8,'m6+':.7,'france.tv':.7,'arte':.6}
GRATUIT={'tf1+':'tf1+','m6+':'m6+','arte':'arte','france tv amazon channel':'france.tv'}   # lus gratuitement en France ; france.tv n'est connu de JustWatch que par sa chaîne Prime Video
def plats(x):
    out=[]
    for k,_ in offres(x):
        if k not in out: out.append(k)
    return sorted(out,key=lambda k:-MAJ[k])
def offres(x):
    """(plateforme, date de fin ou None) pour chaque offre comprise dans un abonnement ou gratuite."""
    for o in x['offers']:
        n=o['package']['clearName'].strip().lower(); f=o.get('availableTo')
        if n in GRATUIT:
            if o['monetizationType'] in('ADS','FREE','FLATRATE'): yield GRATUIT[n],f
            continue
        if o['monetizationType']!='FLATRATE' or 'channel' in n: continue
        for k in MAJ:
            if n==k or n.startswith(k+' standard') or n.startswith(k+' premium') or n.startswith(k+' with ads') or (k=='canal+' and n.startswith('canal+ s')):
                yield k,f
def quitte(x,pl):
    """« Quitte Prime Video le 31 décembre », si toutes les offres de cette plateforme s'arrêtent dans les 45 jours."""
    if x.get('objectType')=='SHOW': return ''      # pour une série, cette date peut ne concerner qu'une saison
    F=defaultdict(list)
    for k,f in offres(x): F[k].append(f)
    for k in pl:
        if F[k] and None not in F[k]:
            f=D.date.fromisoformat(max(F[k])[:10])
            if 0<=(f-NOW.date()).days<=45: return f'\n⏳ Quitte {NOM[k]} le {nouveautes.long(f,NOW)}'
    return ''
NOM={'netflix':'Netflix','amazon prime video':'Prime Video','disney plus':'Disney+','canal+':'Canal+','hbo max':'HBO Max','apple tv':'Apple TV+','paramount plus':'Paramount+','crunchyroll':'Crunchyroll','tf1+':'TF1+','m6+':'M6+','france.tv':'france.tv','arte':'Arte'}
def meta(x,typ,pre=''):
    c=x['content']; i=c['externalIds']; mid=i.get('imdbId') or (f"tmdb:{i['tmdbId']}" if i.get('tmdbId') else None); mid=vrai(typ,mid)
    if not mid or not c.get('posterUrl'): return None
    bd=(c.get('backdrops') or [{}])[0].get('backdropUrl')
    m={'id':mid,'type':typ,'name':c['title'].strip()[:1].upper()+c['title'].strip()[1:],'poster':IMG+c['posterUrl'] if c['posterUrl'].startswith('/') else c['posterUrl'],
       'description':(pre+'\n' if pre else '')+(c.get('shortDescription') or ''),'releaseInfo':str(c.get('originalReleaseYear') or ''),
       'genres':[g['translation'] for g in c.get('genres') or []][:3]}
    if bd: m['background']=IMG+bd if bd.startswith('/') else bd
    if i.get('tmdbId'): m['_t']=str(i['tmdbId'])
    if est_anime(mid,c): m['_a']=1
    r=(c.get('scoring') or {}).get('imdbScore')
    if r: m['imdbRating']=str(r)
    if typ=='movie' and c.get('runtime'): m['runtime']=f"{c['runtime']} min"
    return m
def tops():
    try: t=json.loads(http('https://cataloguefr.pages.dev/tops.json'))['tops']
    except Exception as e: print('tops indisponibles',e); return {}
    P={'netflix':'netflix','prime':'amazon prime video','disney':'disney plus','apple':'apple tv','hbo':'hbo max','paramount':'paramount plus'}
    out=defaultdict(dict)
    for k,v in t.items():
        _,s,g=k.split('-'); out['movie' if g=='films' else 'series'][P[s]]={str(i):r for r,i in enumerate(v['ids'])}
    return out
def completer(T,titres,connus):
    """Les tops de Catalogue FR ne donnent que des numéros : on lit le titre de ceux que JustWatch ne met pas en avant, pour retrouver leur fiche."""
    for t,S in T.items():
        for s,R in S.items():
            for k in R:
                if (t,k) in connus or (t,k) in titres: continue
                c='nom|'+t+'|'+k
                if c not in cache:
                    try: cache[c]=(json.loads(http(FICHES+f'{t}/tmdb:{k}.json',t=20,essais=1)).get('meta') or {}).get('name') or ''; time.sleep(.1)
                    except Exception as e: print('titre',k,repr(e)[:60]); continue
                if cache[c]: titres[(t,k)]=(cache[c],s)
def semaines(typ): return [set(v.get(typ,[])) for _,v in sorted(histo.items())][-8:]
def tendances(typ,T,note,NOEUDS,SERVICE):
    H=semaines(typ)
    ot='MOVIE' if typ=='movie' else 'SHOW'; f={"objectTypes":[ot],"monetizationTypes":["FLATRATE"]}
    pts,node=defaultdict(float),{}
    for s,w in(('TRENDING',1.0),('POPULAR',.8)):
        for r,x in enumerate(jw(f,s,60)):
            k=str(x['content']['externalIds'].get('tmdbId') or x['objectId']); node[k]=x; pts[k]+=w*(60-r)/60
    for (t,s),L0 in SERVICE.items():         # services gratuits : comptés, mais moins que les abonnements
        if t==typ and s in('tf1+','m6+','france.tv'):
            for r,x in enumerate(L0[:30]):
                k=str(x['content']['externalIds'].get('tmdbId') or x['objectId']); node.setdefault(k,x); pts[k]+=.4*(30-r)/30
    for (t,k),x in NOEUDS.items():
        if t==typ: node.setdefault(k,x)
    for p,l in T.get(typ,{}).items():
        for i,r in l.items(): pts[i]+=.55*MAJ[p]*(10-r)/10
    y=NOW.year; L=[]
    for k,x in node.items():
        pl=plats(x)
        if not pl: continue
        a=y-(x['content'].get('originalReleaseYear') or 1990); sc=(x['content'].get('scoring') or {}).get('imdbScore')
        frais=(1.35 if a<=0 else 1.2 if a==1 else 1 if a<=3 else .75 if a<=6 else .4 if a<=12 else .22) if typ=='movie' else (1.35 if a<=0 else 1.2 if a==1 else 1.1 if a<=5 else .8 if a<=9 else .35)
        q=1 if not sc else 1.1 if sc>=7.5 else 1 if sc>=6.5 else .8 if sc>=5.8 else .45
        i=x['content']['externalIds']; i=i.get('imdbId') or f"tmdb:{i.get('tmdbId')}"; i=vrai(typ,i); vu=sum(i in h for h in H); com=note(typ,[x['content']['externalIds'].get('imdbId'),x['content']['externalIds'].get('tmdbId')])
        usure=1 if not H else 1.1 if not vu else max(.7,1-.05*max(0,vu-2))
        haut=1.3 if com and com[2]==1 else 1.12 if com and com[2]<=3 else 1
        L.append((pts[k]*frais*q*usure*haut,x,pl,bool(H) and i not in H[-1],com))
    L.sort(key=lambda z:-z[0]); n=defaultdict(int); out=[]
    for s,x,pl,neuf,com in L:
        if len(pl)==1:
            if n[pl[0]]>=(3 if pl[0] in GRATUIT.values() else 6): continue
            n[pl[0]]+=1
        m=meta(x,typ,(com[1]+'\n' if com else '')+('🆕 Nouveau cette semaine · ' if neuf else '')+'📺 '+' · '.join(NOM[p] for p in pl[:3])+quitte(x,pl[:3]))
        if m:
            m['_p']=pl; m['_s']=round(s,2); m['_c']=com[1] if com else ''; an=m['releaseInfo']
            m['releaseInfo']=' · '.join(z for z in(com[0] if com else 'Nouveau' if neuf else '',an) if z); out.append(m)
        if len(out)==20: break
    return out
SKIP=re.compile(r'document|magazine|info|journal|m[ée]t[ée]o|sport|jeu$|t[ée]l[ée]r|divert|clips|musique|concert|cirque|spectacle|humour|nature|d[ée]couv|soci[ée]t|cultur|histoire$|doc |mag |ind[ée]termin|fin$|th[ée][âa]tre|op[ée]ra|danse|ballet|loisir|fun|sciences|art de vivre|rugby|golf|football|tennis|s[ée]rie|dessin|t[ée]l[ée]film m|gastronomie|animalier|autre|services|religi',re.I)
CH=['TF1','France 2','France 3','Canal+','France 5','M6','Arte','LCP','W9','TMC','TFX','Gulli','France 4','T18','NOVO19','TF1 Séries-Films','6ter','RMC STORY','RMC Life','La chaine l’Équipe','Paris Première','CStar','Canal+ Cinema']
def cherche(t,an,dirs,h,anime=False):
    k=f"{norm(t)}|{an or ''}|{norm(dirs[0]) if dirs else ''}|{'a' if anime else ''}"; j=NOW.date().toordinal(); v=cache.get(k)
    if isinstance(v,list) and j-v[0]<=(20 if v[1] else 3): return v[1]
    best=None
    try: L=jw({"searchQuery":t,"objectTypes":["MOVIE"]},'POPULAR',6)
    except Exception as e: print('recherche',t,e); return None
    for x in L:
        c=x['content']; s=0; a,b=norm(c['title']),norm(t); o=norm(c.get('originalTitle'))
        if a==b or o==b: s+=3
        elif a.startswith(b) or b.startswith(a) or b in a: s+=1.5
        y=c.get('originalReleaseYear')
        if an and y: s+=2 if abs(int(an)-y)<=1 else -3
        D1={norm(d) for d in dirs}; D2={norm(z['name']) for z in c.get('credits') or []}
        if D1 and D2: s+=3 if D1&D2 else -2
        if anime: s+=1 if any(g['shortName']=='ani' for g in c.get('genres') or []) else -4
        if c.get('runtime') and h: s+=.5 if abs(h-c['runtime']*1.12)<45 else -.5
        if s>=(3.4 if (an or dirs) else 3) and (best is None or s>best[0]): best=(s,x)
    cache[k]=[j,best[1] if best else None]; time.sleep(.25)
    return cache[k][1]
def tele():
    r=ET.fromstring(http('https://xmltvfr.fr/xmltv/xmltv_tnt.xml',t=120)); ch={c.get('id'):c.findtext('display-name') for c in r.findall('channel')}
    dt=lambda s:D.datetime.strptime(s,'%Y%m%d%H%M%S %z').astimezone(PARIS); L=[]; fin=NOW+D.timedelta(days=7)
    for p in r.findall('programme'):
        c=ch.get(p.get('channel')); 
        if c not in CH: continue
        a,b=dt(p.get('start')),dt(p.get('stop')); mn=(b-a).seconds//60; cats=[re.sub('<[^>]+>','',x.text or '') for x in p.findall('category')]
        if b<NOW or a>fin or not 68<=mn<=260 or not cats or any(SKIP.search(x) for x in cats): continue
        t=(p.findtext('title') or '').strip().strip('"« »'); 
        L.append((a,b,mn,c,t,(p.findtext('date') or '')[:4],[e.text for e in p.iter('director') if e.text],any('nimation' in x for x in cats)))
    F={}; rate=[]
    for a,b,mn,c,t,an,dirs,anime in sorted(L,key=lambda z:z[0]):
        x=cherche(t,an,dirs,mn,anime)
        if not x: rate.append(t); continue
        k=x['objectId']; F.setdefault(k,{'x':x,'d':[],'t':t[:1].upper()+t[1:]})['d'].append((a,b,c))
    print('télé :',len(L),'créneaux,',len(F),'films reconnus, non reconnus :',sorted(set(rate))[:60])
    return F
J=['lun.','mar.','mer.','jeu.','ven.','sam.','dim.']
def quand(a):
    d=(a.date()-NOW.date()).days
    return ('Ce soir' if a.hour>=18 else "Aujourd'hui") if d<=0 else 'Demain' if d==1 else f'{J[a.weekday()]} {a.day}'
FICHES='https://cataloguefr.pages.dev/eyJuIjoiRmljaGVzIEZSIiwiciI6W10sImQiOjAsImMiOltdLCJzdiI6MSwic2ciOjEsInR2IjoyfQ/meta/'
def fiche_fr(typ,i):
    """Fiche de Catalogue FR (données TMDB), ou None si ce numéro lui est inconnu."""
    return json.loads(http(FICHES+typ+'/'+i+'.json',t=20,essais=1)).get('meta')
def resume(f,jour): f=f or {}; return [f.get('logo') or '',jour,(f.get('background') or '').replace('/original/','/w1280/').replace('/w1920/','/w1280/'),re.sub(r'^📺[^\n]*\n','',f.get('description') or '').strip()[:400]]
def reparer(m,jour):
    """JustWatch donne parfois un numéro IMDb que TMDB ne connaît pas : l'affiche annotée est alors vide (« Unknown Title ») et la fiche ne s'ouvre pas.
    On repart du numéro TMDB pour retrouver le bon, une fois pour toutes (donnees/identifiants.json)."""
    k=m['type']+'|'+m['id']; vu=cache.get('vrai|'+k)
    if not m.get('_t') or not m['id'].startswith('tt') or (vu and jour-vu<=7): return None
    f=fiche_fr(m['type'],'tmdb:'+m['_t']); cache['vrai|'+k]=jour; time.sleep(.1)
    if not f: print('sans fiche :',m['name'],k); return None
    bon=f.get('imdb_id') or (f['id'] if str(f.get('id')).startswith('tt') else 'tmdb:'+m['_t'])
    if bon!=m['id']: print('numéro corrigé :',m['name'],m['id'],'->',bon); VRAIS[k]=bon; m['id']=bon
    c=cache['logo|'+m['type']+'|'+bon]=resume(f,jour); return c
AFFICHE='https://postersplus.cc/poster?stremio_id={}&type={}&label_language=fr&logo_language=fr&shape=landscape'
def sans_image(m,jour):
    """TMDB n'a aucune image large de ce titre : l'affiche de la télé est alors un rectangle noir, qui pèse moins de 20 ko (40 à 100 pour une vraie). Revu chaque semaine."""
    k='image|'+m['type']+'|'+m['id']; c=cache.get(k)
    if not c or jour-c[1]>7:
        try: c=cache[k]=[int(len(http(AFFICHE.format(m['id'],m['type']),t=40,essais=1))<20000),jour]; time.sleep(.2)
        except Exception as e: print('affiche non vérifiée :',m['name'],repr(e)[:60]); return False
    return bool(c[0])
def habiller(L,secondes=None):
    """Ajoute le logo du titre en français (affiché dans le hero et sur les vignettes). Gardé en mémoire 30 jours. Passé « secondes », seuls les logos déjà en mémoire sont posés."""
    rate=flou=0; vides=set(); jour=NOW.date().toordinal(); fin=time.time()+(secondes or 1e9); seuls=set()
    for m in L:
        if m.get('_t'): m['id']=vrai(m['type'],m['id'])      # déjà corrigé dans une autre liste
        k='logo|'+m['type']+'|'+m['id']; c=cache.get(k); va=lambda: rate<4 and time.time()<fin
        try:
            if (not c or jour-c[1]>(30 if c[0] else 5) or (len(c)<4 and not m.get('description'))) and va(): c=cache[k]=resume(fiche_fr(m['type'],m['id']),jour); time.sleep(.1)
            if c and len(c)>3 and not(c[0] or c[2] or c[3]):
                if not m.get('_t'): seuls.add(f"{m['name']} ({m['id']})")
                elif va(): c=reparer(m,jour) or c
        except Exception as e: rate+=1; print('logo',m['name'],repr(e)[:80])
        if c and c[0] and len(c)==4 and flou<4 and time.time()<fin:                 # logo noir : invisible sur le fond noir de Nuvio, qui écrit alors le titre en toutes lettres
            n=sombre(c[0]); c+=[n]*(n is not None); flou=0 if n is not None else flou+1      # quatre échecs de suite : on réessaiera au prochain calcul
            if n: print('logo sombre écarté :',m['name'])
        if c and c[0] and not(len(c)>4 and c[4]): m['logo']=c[0]
        if c and c[2] and not m.get('background'): m['background']=c[2]
        if c and len(c)>3 and c[3] and not m.get('description'): m['description']=c[3]
        if c and len(c)>3 and not c[2] and m['id'].startswith('tt') and sans_image(m,jour): m['_vide']=1; vides.add(m['name'])
    if seuls: print('inconnus de TMDB, à vérifier à la main :',sorted(seuls)[:40])
    if vides: print('retirés, affiche vide sur la télé :',sorted(vides)[:60])
    return sum(bool(m.get('logo')) for m in L)
def uniques(listes):
    """Deux fiches JustWatch du même titre peuvent se rejoindre après correction : on garde la première."""
    for k,L in listes.items():
        U={}
        for m in L: U.setdefault(m['id'],m)
        listes[k]=list(U.values())
def tour(D): return [m for r in range(max(map(len,D),default=0)) for L in D for m in L[r:r+1]]      # le haut de chaque liste d'abord
def catalogue_fr(deja):
    """Animés du moment et Pépites du jour (Catalogue FR), sans les titres déjà montrés plus haut. Les années suivent le calendrier."""
    a=NOW.year; C={'n':'Ma télé','p':[0,1,2,5,4,6,3,8,9,10,7,11],'x':[{'n':'Animés du moment','t':1,'g':[2],'w':[0,1,2,7,11],'l':'ja','y':[a-1,a+1],'v':7,'s':0},{'n':'Pépites du jour','t':2,'w':[0,1,2,3,4,5,6],'y':[a-11,a+1],'v':7.5,'s':3}],'r':['p0','p1'],'sv':1,'sg':1,'tv':2}
    U='https://cataloguefr.pages.dev/'+base64.urlsafe_b64encode(json.dumps(C,ensure_ascii=False,separators=(',',':')).encode()).decode().rstrip('=')+'/catalog/'; out={}
    for cle,src,n in(('series/animes-moment','series/perso-0',20),('movie/pepites','movie/perso-1',30)):
        L=[]
        for page in('','/skip=20') if cle[0]=='s' else ('',):
            for x in json.loads(http(U+src+page+'.json',t=40,essais=3)).get('metas') or []:
                if x['id'] in deja or x.get('imdb_id') in deja or not x.get('poster') or len(L)>=n: continue
                deja|={x['id'],x.get('imdb_id') or x['id']}; m={k:x[k] for k in('id','type','name','description','releaseInfo','genres','imdbRating','logo','runtime') if x.get(k)}
                m['poster']=x['poster'].replace('/w500/','/w342/')
                if x.get('background'): m['background']=x['background'].replace('/w1920/','/w1280/').replace('/original/','/w1280/')
                L.append(m)
        out[cle]=L
    return out
def vogue(T):
    """Les plus suivis du moment sur chaque plateforme, en numéro IMDb puis force (1 à 255) : le serveur des conseils les remonte un peu."""
    V={}
    for k,L in T.items():
        if re.search(r'/(netflix|prime|disney|hbo|apple|paramount|canal|tf1|m6|francetv|crunchyroll|top-france)-(films|series)$',k):
            for r,m in enumerate(L[:40]):
                if re.fullmatch(r'tt\d{5,9}',m['id']): n=int(m['id'][2:]); V[n]=max(V.get(n,0),round(255*(1-r/45)))
    return [z for p in sorted(V.items()) for z in p]
def main():
    for k,v in list(VRAIS.items()):      # TMDB apprend parfois le bon numéro IMDb plus tard : les corrections provisoires sont revues chaque semaine
        if v.startswith('tmdb:') and NOW.date().toordinal()-cache.get('vrai|'+k,0)>7: del VRAIS[k]
    T=tops(); titres,mixte,hors=chaines.lire_tops(NOW,T); SERVICE=chaines.par_service(jw)
    connus={(t,str(x['content']['externalIds'].get('tmdbId'))) for (t,s),L in SERVICE.items() for x in L}; completer(T,titres,connus); NOEUDS=chaines.retrouver(titres,connus,jw)
    rang=classements.charger(NOW,T,mixte); cats={}
    cats['movie/top-france-films']=tendances('movie',T,rang,NOEUDS,SERVICE); cats['series/top-france-series']=tendances('series',T,rang,NOEUDS,SERVICE)
    F=tele(); L=[]
    for k,f in F.items():
        x=f['x']; d=sorted(f['d']); soir=[z for z in d if 20<=z[0].hour<=22 or (z[0].hour==20)]; a,b,c=(soir or d)[0]
        s=(x['content'].get('scoring') or {}); note=s.get('imdbScore') or 0; votes=s.get('imdbVotes') or 0
        L.append({'t':f['t'],'x':x,'a':a,'b':b,'c':c,'prime':bool(soir),'note':note,'votes':votes,'toutes':d})
    # rangée : les prime time bien notés d'abord dans l'ordre des jours, puis le reste des bons films
    ok=[z for z in L if z['note']>=6 and z['votes']>=3000 and z['b']>NOW]
    jours=defaultdict(list)
    for z in ok:
        if z['prime'] or z['note']>=7.3: jours[z['a'].date()].append(z)
    P=[z for d in sorted(jours) for z in sorted(jours[d],key=lambda z:(not z['prime'],-z['note']))[:6 if d==NOW.date() else 4]]; R=[]
    row=[]; haut={m['id']:m for c in cats.values() for m in c}
    for z in P+R:
        tv=f"📡 {quand(z['a'])} à {z['a']:%Hh%M} sur {z['c']}"; m=meta(z['x'],'movie',tv)
        if m and m['id'] in haut: haut[m['id']]['description']=tv+'\n'+haut[m['id']]['description']; continue      # déjà dans Top France : on y ajoute l'heure de diffusion
        if m: m['name']=z['t']; m['releaseInfo']=f"{quand(z['a'])} {z['a']:%Hh%M} · {z['c']}"; row.append(m)
    cats['movie/tele-semaine']=row[:30]
    C=chaines.cases(T,NOEUDS,SERVICE,mixte,hors,meta,NOM); 
    pannes=[]
    try:
        NV,NN=nouveautes.run(NOW,cache,NOM,MAJ,meta,{m['id'] for c in cats.values() for m in c})
        if len(NV['movie/nouveau'])<12: raise RuntimeError(f"nouveautés trop maigres : {len(NV['movie/nouveau'])}")
    except Exception as e:      # on garde les listes en ligne
        print('PANNE nouveautes',repr(e)[:200]); pannes.append('nouveautes'); L0=[c for c in json.loads(http(SITE+'manifest.json'))['catalogs'] if re.match(r'(nouveau|derniere|fin)',c['id'])]
        NN={f"{c['type']}/{c['id']}":c['name'] for c in L0}; NV={k:json.loads(http(f'{SITE}catalog/{k}.json'))['metas'] for k in NN}
    vus={m['id'] for c in cats.values() for m in c}; cats['movie/nouveau']=NV.get('movie/nouveau') or []; deja=set(vus)
    for k in('movie/nouveau-films','series/nouveau-series','movie/derniere-chance'):      # cases « À découvrir » : rien de ce qui est déjà dans Top France, à la télé ou dans la case d'avant
        NV[k]=[m for m in NV.get(k) or [] if m['id'] not in deja]; deja|={m['id'] for m in NV[k]}
    cats['movie/chaines']=chaines.ligne(NOW,T,NOEUDS,SERVICE,mixte,hors,deja,plats,NOM,meta,rang,quitte); deja|={m['id'] for m in cats['movie/chaines']}
    try: cats|=catalogue_fr(deja)
    except Exception as e:
        print('PANNE catalogue_fr',repr(e)[:200]); pannes.append('catalogue_fr')
        for k in('series/animes-moment','movie/pepites'):
            try: cats[k]=[m for m in json.loads(http(f'{SITE}catalog/{k}.json',essais=2))['metas'] if m['id'] not in deja]
            except Exception: cats[k]=[]
    C|={k:v for k,v in NV.items() if k!='movie/nouveau'}
    try: CI,CN=cinema.run(NOW,cache,plats,NOM,meta,rang)
    except Exception as e:      # on garde les listes en ligne ; la toute première fois, il n'y en a pas
        print('PANNE cinema',repr(e)[:200]); pannes.append('cinema'); CI,CN={},{}
        try:
            L0=[c for c in json.loads(http(SITE+'manifest.json'))['catalogs'] if c['id'].startswith('cine-maison')]; CN={f"{c['type']}/{c['id']}":c['name'] for c in L0}; CI={k:json.loads(http(f'{SITE}catalog/{k}.json'))['metas'] for k in CN}
        except Exception as e2: print('PANNE cinema, reprise impossible',repr(e2)[:120]); CI,CN={},{}
    C|=CI; NN|=CN
    try: CI,CN=univers.run(NOW,cache,plats,NOM,meta,rang)
    except Exception as e:      # même principe
        print('PANNE univers',repr(e)[:200]); pannes.append('univers'); CI,CN={},{}
        try:
            L0=[c for c in json.loads(http(SITE+'manifest.json'))['catalogs'] if c['id'].startswith('u-')]; CN={f"{c['type']}/{c['id']}":c['name'] for c in L0}; CI={k:json.loads(http(f'{SITE}catalog/{k}.json'))['metas'] for k in CN}
        except Exception as e2: print('PANNE univers, reprise impossible',repr(e2)[:120]); CI,CN={},{}
    C|=CI; NN|=CN
    try: GE,GN=genres.run(NOW,cache,jwp,plats,quitte,meta,NOM,deja|{m['id'] for c in cats.values() for m in c})
    except Exception as e:
        print('PANNE genres',repr(e)[:200]); pannes.append('genres'); L0=[c for c in json.loads(http(SITE+'manifest.json'))['catalogs'] if re.sub(r'-(films|series)$','',c['id']) in genres.GENRES]
        GN={f"{c['type']}/{c['id']}":c['name'] for c in L0}; GE={k:json.loads(http(f'{SITE}catalog/{k}.json'))['metas'] for k in GN}
    logos=habiller([m for c in cats.values() for m in c]+[m for k,c in C.items() if k not in NV or k=='movie/derniere-chance' for m in c[:15]]+[m for c in GE.values() for m in c[:6]]); C|=GE; NN|=GN
    habiller(tour(list(C.values())),150)      # le reste des cases, petit à petit : numéros vérifiés et logos, gardés d'un calcul à l'autre
    uniques(cats); uniques(C)
    garder(IDENTIFIANTS,dict(sorted(VRAIS.items()))); print('numéros corrigés :',len(VRAIS))
    if min(len(cats['movie/top-france-films']),len(cats['series/top-france-series']),len(row))<8: sys.exit('Résultat trop maigre : rien n’est publié, la version précédente reste en place.')
    man={'id':'fr.maxndash.matele','version':'1.7.0','name':'Ma télé','description':'Tendances France toutes plateformes et films à la télé, mis à jour chaque jour.','resources':['catalog'],'types':['movie','series'],'idPrefixes':['tt','tmdb:'],
      'catalogs':[{'type':'movie','id':'top-france-films','name':'Top France · Films','showInHome':True},{'type':'series','id':'top-france-series','name':'Top France · Séries','showInHome':True},]+[{'type':'movie','id':'nouveau','name':'Nouveau sur tes plateformes','showInHome':False}]*bool(cats['movie/nouveau'])+[{'type':'movie','id':'tele-semaine','name':'À la télé cette semaine','showInHome':False}]+[{'type':'movie','id':'chaines','name':'Sur TF1+, M6+, france.tv et Arte','showInHome':False}]*(len(cats['movie/chaines'])>=8)+[{'type':'series','id':'animes-moment','name':'Animés du moment','showInHome':False}]*bool(cats['series/animes-moment'])+[{'type':'movie','id':'pepites','name':'Pépites du jour','showInHome':False}]*bool(cats['movie/pepites'])+[{'type':k.split('/')[0],'id':k.split('/')[1],'name':NN.get(k) or NOM[next(s for s,c in chaines.CASES.items() if k.split('/')[1].startswith(c+'-'))]+(' · Films' if k[0]=='m' else ' · Séries'),'showInHome':False} for k in C]}
    w=ecrivain(OUT)
    w('manifest.json',man)
    etat={'maj':NOW.isoformat(timespec='minutes'),'top_films':len(cats['movie/top-france-films']),'top_series':len(cats['series/top-france-series']),'tele':len(row),'chaines':len(cats['movie/chaines']),'nouveautes':len(cats['movie/nouveau']),'animes':len(cats['series/animes-moment']),'pepites':len(cats['movie/pepites']),'departs':len(C.get('movie/derniere-chance') or []),'cinema':len(C.get('movie/cine-maison') or []),'logos':logos,'commentaires':sum(bool(m['_c']) for c in('movie/top-france-films','series/top-france-series') for m in cats[c]),'netflix_semaine':rang.netflix,'pannes':pannes}
    for nom,f in(('kids',lambda:kids.run(w,NOW,plats,NOM,rang,habiller)),('nika',lambda:nika.run(w,NOW,cache))):
        try: etat[nom]=f()
        except Exception as e: print('PANNE',nom,repr(e)); secours(w,nom); etat['pannes'].append(nom)
    try: etat['sans_animes']=famille.run(w,OUT,man,cats|C,plats,NOM,habiller,rang)
    except Exception as e: print('PANNE sans-animes',repr(e)); etat['pannes'].append('sans-animes')
    if 'sans_animes' not in etat:      # la version en ligne est reprise ; si elle manque aussi, controle.py bloque la publication
        try: secours(w,famille.DOSSIER)
        except Exception as e: print('PANNE sans-animes, reprise impossible',repr(e)[:120])
    w('etat.json',etat)
    if not histo or (NOW.date()-D.date.fromisoformat(max(histo))).days>=7:
        histo[NOW.date().isoformat()]={t:[m['id'] for m in cats[c]] for t,c in(('movie','movie/top-france-films'),('series','series/top-france-series'))}
        garder(HIST,dict(sorted(histo.items())[-26:]))
    for k,v in(cats|C).items(): w(f'catalog/{k}.json',{'metas':[{a:b for a,b in m.items() if a[0]!='_'} for m in v if not m.get('_vide')]})
    # titres déjà montrés : le serveur des conseils personnels ne les répète pas
    w('vogue.json',{'v':vogue(cats|C)})
    w('accueil.json',sorted(deja|{m['id'] for c in cats.values() for m in c}))
    w('kids/accueil.json',sorted({m['id'] for k in('movie/films','series/dessins-animes','series/petits','movie/frissons','movie/aventures','movie/humour') for m in (lire(f'{OUT}/kids/catalog/{k}.json',{}) or {}).get('metas') or []}))
    w('semaine.json',{'maj':NOW.isoformat(timespec='minutes'),'films':[{'titre':z['t'],'affiche':(IMG+z['x']['content']['posterUrl']) if z['x']['content'].get('posterUrl') else None,'annee':z['x']['content'].get('originalReleaseYear'),'note':z['note'] or None,'votes':z['votes'],'genres':[g['translation'] for g in z['x']['content'].get('genres') or []][:3],'realisateur':', '.join(q['name'] for q in (z['x']['content'].get('credits') or [])[:2]),'resume':z['x']['content'].get('shortDescription') or '','imdb':z['x']['content']['externalIds'].get('imdbId'),'plateformes':[NOM[p] for p in plats(z['x'])],'diffusions':[{'debut':a.isoformat(timespec='minutes'),'fin':b.isoformat(timespec='minutes'),'chaine':c} for a,b,c in z['toutes']]} for z in sorted(L,key=lambda z:z['a'])]})
    # données de la page « Films à la télé cette semaine »
    pg=[]
    for f in json.load(open(os.path.join(OUT,'semaine.json')))['films']:
        if not f['note'] or f['note']<5.5 or f['votes']<500: continue
        r=re.sub(r'\s+',' ',f['resume']); r=r if len(r)<=150 else r[:150].rsplit(' ',1)[0].rstrip(',;:. ')+'…'
        pg.append({k:f[k] for k in('titre','annee','note','genres','realisateur','imdb','plateformes','diffusions')}|{'resume':r})
    open('page-semaine.json','w').write('[\n'+',\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in pg)+'\n]')
    print('page :',len(pg),'films')
    json.dump(cache,open(CACHE,'w'),ensure_ascii=False); masquer(OUT)
    for k,v in cats.items(): print('\n##',k,len(v),'|',' ; '.join(f"{m['name']} [{m['releaseInfo']}]" for m in v))
main()
