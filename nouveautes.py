"""Nouveautés et départs, avec la plateforme et les dates.
Source : JustWatch France (liste quotidienne des arrivées ; date de fin quand la plateforme la communique).
Netflix, Canal+, Apple TV+, Paramount+, TF1+, M6+ et Crunchyroll ne donnent pas de date de fin : on l'écrit, on n'invente rien."""
import datetime as D,math
from collections import defaultdict
from commun import *
PAQ={'nfx':'netflix','prv':'amazon prime video','dnp':'disney plus','cpd':'canal+','mxx':'hbo max','atp':'apple tv','pmp':'paramount plus','tf1':'tf1+','sxp':'m6+','fra':'france.tv','art':'arte','cru':'crunchyroll'}
CODE={'netflix':'netflix','amazon prime video':'prime','disney plus':'disney','canal+':'canal','hbo max':'hbo','apple tv':'apple','paramount plus':'paramount','tf1+':'tf1','m6+':'m6','france.tv':'francetv','arte':'arte','crunchyroll':'crunchyroll'}
FINS=('prv','dnp','mxx','fra','art'); JOURS=35; OFFRE=('FLATRATE','ADS','FREE'); GRATUITS=('tf1','sxp','fra','art')
bon=lambda p,o:o in OFFRE if p in GRATUITS else o=='FLATRATE'      # Prime Video et Apple TV+ offrent parfois un premier épisode : ce n'est pas une arrivée
SANS_DATE=('pmp','cru')      # leur « date de début » est celle de la première diffusion, pas celle de l'arrivée
HORS=re.compile(r'podcast|making.of|bande.annonce|en coulisses|derrière la caméra',re.I)
PLAFOND={'tf1+':3,'m6+':3,'france.tv':4,'arte':3,'crunchyroll':2,'paramount plus':4}
MOIS='janv. févr. mars avril mai juin juil. août sept. oct. nov. déc.'.split(); LONG='janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split()
C='content(country:"FR",language:"fr"){title originalReleaseYear runtime shortDescription genres{shortName translation(language:"fr")} productionCountries externalIds{tmdbId imdbId} scoring{imdbScore imdbVotes tmdbScore} posterUrl(profile:S332,format:WEBP) backdrops(profile:S1440,format:WEBP){backdropUrl}}'
Q='query N($d:Date!,$f:TitleFilter,$a:String){newTitles(country:FR,date:$d,first:100,after:$a,filter:$f){pageInfo{endCursor hasNextPage} edges{newOffer(platform:WEB){monetizationType dateCreated availableTo availableFromTime newElementCount elementCount package{shortName}} node{__typename ... on Movie{objectId '+C+'} ... on Season{objectId content(country:"FR",language:"fr"){seasonNumber originalReleaseDate} show{objectId '+C+'}}}}}}'
QF='query F($f:TitleFilter,$a:String){popularTitles(country:FR,first:100,after:$a,filter:$f){pageInfo{endCursor hasNextPage} edges{node{... on MovieOrShow{objectId '+C+' offers(country:FR,platform:WEB){monetizationType availableTo package{shortName}}}}}}}'
Q=Q.replace('"FR"','FR'); QF=QF.replace('"FR"','FR')
def gql(q,v):
    d=json.loads(http('https://apis.justwatch.com/graphql',{'query':q,'variables':v}))
    if not d.get('data'): raise RuntimeError(str(d)[:200])
    return d['data']
jour=lambda s:D.date.fromisoformat(s[:10])
def local(s):
    """Une heure UTC proche de minuit appartient au jour français."""
    from zoneinfo import ZoneInfo
    return D.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(ZoneInfo('Europe/Paris')).date()
def court(d,now=None): return f"{'1er' if d.day==1 else d.day} {MOIS[d.month-1]}"+(f' {d.year}' if now and (d-now.date()).days>150 else '')
def long(d,now): return f"{'1er' if d.day==1 else d.day} {LONG[d.month-1]}"+(f' {d.year}' if d.year!=now.year else '')
def garde(c,now):
    g={z['shortName'] for z in c.get('genres') or []}; s=c.get('scoring') or {}; n=s.get('imdbScore'); v=s.get('imdbVotes') or 0; a=c.get('originalReleaseYear') or 0; fr='FR' in (c.get('productionCountries') or [])
    if not c.get('posterUrl') or not c.get('backdrops') or not c.get('shortDescription') or g&{'rly','spt'} or not(c['externalIds'].get('imdbId') or c['externalIds'].get('tmdbId')): return False
    if HORS.search(c['title']) or (n and n<(5 if fr else 5.4)): return False
    if 'doc' in g and v<800: return False
    return v>=1500 or (a>=now.year-1 and v>=60) or fr or (not n and a>=now.year)
LENTS=['pmp','cru','atp','art','sxp']      # peu d'arrivées : on remonte trois mois en arrière pour remplir leur case
def arrivees(now,cache,JOURS=JOURS,paq=None,cle_cache='arrivees'):
    """Une liste par jour. Les jours passés sont gardés en mémoire ; les quatre derniers sont relus, car JustWatch complète après coup."""
    M=cache.setdefault(cle_cache,{}); auj=now.date(); paq=paq or list(PAQ)
    for k in list(M):
        if (auj-jour(k)).days>JOURS: del M[k]
    for i in range(JOURS+1):
        d=auj-D.timedelta(days=i); k=d.isoformat()
        if k in M and i>3: continue
        L=[]; cur=None
        for _ in range(3):
            r=gql(Q,{'d':k,'f':{'packages':paq},'a':cur})['newTitles']
            for e in r['edges']:
                o=e['newOffer'] or {}; n=e['node']; p=(o.get('package') or {}).get('shortName')
                sd=(n.get('content') or {}).get('originalReleaseDate') if n['__typename']=='Season' else None; lance=p=='atp' and o.get('monetizationType')=='FREE' and bool(sd) and 0<=(d-jour(sd)).days<=7      # Apple TV+ : le premier épisode offert annonce une saison qui commence
                if p not in PAQ or not(bon(p,o.get('monetizationType')) or lance): continue
                x=n.get('show') or n; c=x.get('content')
                if not c or not garde(c,now): continue
                L.append({'t':'series' if n['__typename']=='Season' else 'movie','p':p,'r':len(L),'de':o.get('availableFromTime'),'a':None if lance else o.get('availableTo'),'n':o.get('newElementCount') or 0,'nb':o.get('elementCount') or 0,'s':(n.get('content') or {}).get('seasonNumber') if n['__typename']=='Season' else None,'x':{'objectId':x['objectId'],'content':c|{'backdrops':c['backdrops'][:1]}}})
            if not r['pageInfo']['hasNextPage']: break
            cur=r['pageInfo']['endCursor']
        M[k]=L[:90]
    G={}
    for k,L in sorted(M.items()):
        d=jour(k)
        for z in L:
            sans=not z['de'] or z['p'] in SANS_DATE; de=d if sans else local(z['de'])
            if de>auj: continue
            if (d-de).days>12: continue                                  # déjà là depuis longtemps : JustWatch a seulement rafraîchi l'offre
            if z['t']=='series' and z['n']<z['nb'] and sans: continue   # épisode de plus dans une saison en cours, pas une arrivée
            i=z['x']['content']['externalIds']; cle=(z['t'],i.get('imdbId') or f"tmdb:{i.get('tmdbId')}",PAQ[z['p']]); a=G.get(cle)
            if a and a['de']>=de:
                if z['s'] and a['de']==de: a['s'].add(z['s'])
                continue
            G[cle]={'t':z['t'],'p':PAQ[z['p']],'de':de,'a':jour(z['a']) if z['a'] else None,'s':{z['s']} if z['s'] else set(),'r':z['r'],'x':z['x']}
    for g in G.values():
        if g['a'] and g['a']<auj: g['a']=None
    return [g for g in G.values()]
EN=re.compile(r'\b(the|and|with|his|her|their|who|from|when|after|into)\b',re.I); FRA=re.compile(r'\b(le|la|les|des|une|dans|et|son|sa|qui|pour|avec)\b',re.I)
def traduit(t): return len(FRA.findall(t))>=len(EN.findall(t))
def note(g,now,MAJ):
    c=g['x']['content']; s=c.get('scoring') or {}; n=s.get('imdbScore'); v=s.get('imdbVotes') or 0; a=now.year-(c.get('originalReleaseYear') or 1990)
    return (.35+(90-min(g['r'],85))/90)*(1+math.log10(max(v,10))/6)*(1 if not n else 1.2 if n>=7.5 else 1.05 if n>=6.5 else .75 if n>=5.8 else .5)*(1.5 if a<=0 else 1.3 if a==1 else 1 if a<=6 else .75 if a<=20 else .55)*(1.25 if 'FR' in (c.get('productionCountries') or []) else 1)*(.55 if v<2500 and 'FR' not in (c.get('productionCountries') or []) else 1)*(.5 if any(z['shortName']=='msc' for z in c.get('genres') or []) else 1)*(1 if traduit(c.get('shortDescription') or '') else .45)*MAJ.get(g['p'],.6)*math.exp(-(now.date()-g['de']).days/30)
def saison(g):
    s=sorted(g['s']); return '' if not s else f'Saison {s[0]}' if len(s)==1 else f'Saisons {s[0]} à {s[-1]}' if s==list(range(s[0],s[-1]+1)) else f'{len(s)} saisons'
def fiche(g,now,NOM,meta,seul=False):
    m=meta(g['x'],g['t']); 
    if not m: return None
    nom=NOM[g['p']]; s=saison(g); an=m['releaseInfo']; f=g['a']
    quand=f"{court(g['de'])} → {court(f,now)}" if f else f"depuis le {court(g['de'])}"
    tete='' if seul else nom+' · '; plus=f"S{min(g['s'])} · " if len(g['s'])==1 and min(g['s'])>1 else ''
    m['releaseInfo']=(plus+tete+quand) if len(plus+tete+quand)<=36 else tete+quand
    m['description']=f"🆕 {s+' : a' if s else 'A'}rrivée sur {nom} le {long(g['de'],now)}\n"+(f"⏳ Jusqu'au {long(f,now)}" if f else f"⏳ Date de fin non communiquée par {nom}")+(f" · {'Film' if g['t']=='movie' else 'Série'} de {an}" if an else '')+'\n'+m['description'].lstrip('\n')
    m['_d']=g['de'].isoformat(); return m
def verifier(R,auj):
    """Pour une série, JustWatch donne la date de la première saison qui part. On relit chaque saison : la série n'est gardée que si toutes partent."""
    S=[g for g in R if g['t']=='series']; bonnes=[g for g in R if g['t']=='movie']
    for i in range(0,len(S),12):
        q='query{'+' '.join(f'a{j}:node(id:"ts{g["x"]["objectId"]}"){{... on Show{{seasons{{offers(country:FR,platform:WEB){{monetizationType availableTo package{{shortName}}}}}}}}}}' for j,g in enumerate(S[i:i+12]))+'}'
        r=gql(q,{})
        for j,g in enumerate(S[i:i+12]):
            p=next(k for k,v in PAQ.items() if v==g['p']); F=[o.get('availableTo') for z in (r.get(f'a{j}') or {}).get('seasons') or [] for o in z.get('offers') or [] if o['package']['shortName']==p and bon(p,o['monetizationType'])]
            if F and None not in F and 0<=(max(map(jour,F))-auj).days<=30: g['a']=max(map(jour,F)); bonnes.append(g)
    print('séries qui partent :',len(S),'candidates,',sum(g['t']=='series' for g in bonnes),'confirmées'); return bonnes
def departs(now):
    """Titres dont toutes les offres d'une plateforme s'arrêtent dans les 30 jours."""
    auj=now.date(); R=[]
    for p in FINS:
        for t,ot in(('movie','MOVIE'),('series','SHOW')):
            cur=None; n=0
            for _ in range(3):
                r=gql(QF,{'f':{'packages':[p],'objectTypes':[ot],'monetizationTypes':list(OFFRE) if p in GRATUITS else ['FLATRATE']},'a':cur})['popularTitles']
                for e in r['edges']:
                    x=e['node']; n+=1; F=[o.get('availableTo') for o in x.get('offers') or [] if o['package']['shortName']==p and bon(p,o['monetizationType'])]
                    if not F or None in F or not garde(x['content'],now): continue
                    f=max(jour(z) for z in F)
                    if 0<=(f-auj).days<=30: R.append({'t':t,'p':PAQ[p],'a':f,'r':n//4,'x':x})
                if not r['pageInfo']['hasNextPage']: break
                cur=r['pageInfo']['endCursor']
    return verifier(R,auj)
def fiche_depart(g,now,NOM,meta,seul=False):
    m=meta(g['x'],g['t'])
    if not m: return None
    an=m['releaseInfo']; nom=NOM[g['p']]; m['releaseInfo']=('' if seul else nom+' · ')+f"jusqu'au {court(g['a'])}"
    m['description']=f"⏳ Quitte {nom} le {long(g['a'],now)}"+(f" · {'Film' if g['t']=='movie' else 'Série'} de {an}" if an else '')+'\n'+m['description'].lstrip('\n'); return m
def run(now,cache,NOM,MAJ,meta,deja=()):
    """Rend ({catalogue: titres}, {catalogue: nom}). Le catalogue movie/nouveau est la ligne d'accueil."""
    A=arrivees(now,cache); out,noms={},{}
    for g in A: g['pt']=note(g,now,MAJ)
    A.sort(key=lambda g:-g['pt']); vus=set(); n=defaultdict(int); L=[]
    for g in A:
        i=g['x']['objectId']
        e=g['x']['content']['externalIds']
        if vrai(g['t'],e.get('imdbId') or f"tmdb:{e.get('tmdbId')}") in deja: continue      # déjà dans Top France
        if (g['t'],i) in vus or n[g['p']]>=PLAFOND.get(g['p'],7): continue
        vus.add((g['t'],i)); n[g['p']]+=1; L.append(g)
        if len(L)==36: break
    ordre=lambda g:(-g['de'].toordinal(),-g['pt'])
    def pose(k,nom,L): out[k]=[m for m in L if m]; noms[k]=nom
    pose('movie/nouveau','Nouveau sur tes plateformes',[fiche(g,now,NOM,meta) for g in sorted(L,key=ordre)])
    for t,nom in(('movie','Films arrivés récemment'),('series','Séries arrivées récemment')):
        vus=set(); S=[]
        for g in A:
            if g['t']==t and g['x']['objectId'] not in vus and len(S)<60: vus.add(g['x']['objectId']); S.append(g)
        pose(f"{t}/nouveau-{'films' if t=='movie' else 'series'}",nom,[fiche(g,now,NOM,meta) for g in sorted(S,key=ordre)])
    try:
        A2=arrivees(now,cache,95,LENTS,'arrivees_lentes2')
        for g in A2: g['pt']=note(g,now,MAJ)
        A2.sort(key=lambda g:-g['pt'])
    except Exception as e: print('arrivées anciennes indisponibles',repr(e)[:120]); A2=A
    lents={PAQ[p] for p in LENTS}
    for p,code in CODE.items(): pose(f'movie/nouveau-{code}',f'Nouveau sur {NOM[p]}',[fiche(g,now,NOM,meta,True) for g in sorted([g for g in(A2 if p in lents else A) if g['p']==p][:40],key=ordre)])
    P=departs(now); poids=lambda g:note(g|{'de':now.date()},now,MAJ); P.sort(key=lambda g:-poids(g)); n=defaultdict(int); vus=set(); S=[]
    for g in P:
        if n[g['p']]>=14 or (g['t'],g['x']['objectId']) in vus: continue
        n[g['p']]+=1; vus.add((g['t'],g['x']['objectId'])); S.append(g)
    pose('movie/derniere-chance','Bientôt retirés',[fiche_depart(g,now,NOM,meta) for g in sorted(S[:50],key=lambda g:(g['a'],-poids(g)))])
    for p in FINS: pose(f'movie/fin-{CODE[PAQ[p]]}','Bientôt retirés '+("d'Arte" if p=='art' else 'de '+NOM[PAQ[p]]),[fiche_depart(g,now,NOM,meta,True) for g in sorted([g for g in P if g['p']==PAQ[p]][:40],key=lambda g:(g['a'],-poids(g)))])
    print('nouveautés :',{k:len(v) for k,v in out.items()}); return out,noms
