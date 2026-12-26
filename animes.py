"""Recherche Nika : la liste fermée des animés les plus suivis, séries et films, que lit la partie /nika de recherche-kids.js.
Chaque titre est une fiche AniList non adulte reliée à son numéro IMDb ou TMDB ; une série n'y est qu'une fois, toutes saisons ensemble.
Sources : Fribb/anime-lists (identifiants), AniList (noms, suivi, adulte ou non), JustWatch (noms français, affiches), Catalogue FR (noms français déjà lus par nika.py).
AniList et JustWatch sont relus par petits morceaux, un peu chaque jour ; tout est gardé dans donnees/nika-index.json."""
import collections,itertools,json,re,struct,time,urllib.error,urllib.parse,urllib.request
from commun import *
import gouts,kids
INDEX='donnees/nika-index.json'; NB=5000; AL='https://graphql.anilist.co'; COUV='https://s4.anilist.co/file/anilistcdn/media/anime/cover/medium/'; TMDB='https://image.tmdb.org/t/p/'; FICHES='https://cataloguefr.pages.dev/eyJuIjoiRmljaGVzIEZSIiwiciI6W10sImQiOjAsImMiOltdLCJzdiI6MSwic2ciOjEsInR2IjoyfQ/meta/'
CH='id title{romaji english native} synonyms format status popularity isAdult startDate{year} coverImage{large} genres'
QJ='''query P($n:Int!,$a:String,$f:TitleFilter){popularTitles(country:"FR",first:$n,after:$a,filter:$f,sortBy:POPULAR){pageInfo{endCursor hasNextPage} edges{node{... on MovieOrShow{objectType content(country:"FR",language:"fr"){title originalTitle originalReleaseYear externalIds{tmdbId imdbId} scoring{imdbVotes} posterUrl(profile:S332,format:WEBP)}}}}}}'''
# abréviations et noms courants que les sources ne donnent pas
AUTRES={'tt2560140':['snk','aot'],'tt9335498':['kny'],'tt12343534':['jjk'],'tt5626028':['mha','bnha'],'tt13616990':['csm'],'tt9054364':['tensura'],'tt2250192':['sao']}
NOMS={'tt0087544':'Nausicaä de la vallée du vent'}      # JustWatch se trompe de nom français
LETTRES=set('éèêëàâäçîïôöùûüœæÉÈÊËÀÂÇÎÏÔÖÙÛÜŒōūāēīŌŪĀĒĪ')
def latin(s): return bool(s) and not any(ord(c)>0x24f and c.isalpha() for c in s) and any(c.isalpha() or c.isdigit() for c in s)
ETRANGER=re.compile(r"[¿¡]|\b(el|los|las|del|y|una|il|gli|dei|della|di|che|per|con|sin|por|para|dos|das|da|os|um|uma|em|der|die|und|ein|eine|mit|von|den|im|w|z|ve|dan|yang|els|amb)\b",re.I)
FRANCAIS=re.compile(r"[éèêàçù]|\b(le|la|les|des|du|et|une|un|est|je|mon|ma|dans|sur|au|aux)\b|\b[ld]['’]",re.I)
SAISON=re.compile(r"\s*[-:(,]?\s*\b((the )?final season|(season|saison|part|partie|cour)\s*\d+|\d+(st|nd|rd|th) (season|cour|part)|\d+ ?ki|(1st|first|second|third) season)\b.*$|\s+(II|III|IV|V|VI|\d)$",re.I)
def al(q,v):
    t=time.time(); d=json.loads(http(AL,{'query':q,'variables':v},essais=3)); time.sleep(max(0,2.1-(time.time()-t)))      # AniList : trente requêtes par minute
    if not d.get('data'): raise RuntimeError(str(d)[:200])
    return d['data']
def resume(m):
    """Une fiche AniList -> [suivi arrondi, année, format, état, adulte, affiche, noms : anglais, romaji, puis les autres noms utiles]. L'arrondi évite de réécrire tout le fichier chaque jour."""
    p=m['popularity'] or 0; p=int(float(f'{p:.1e}')); S=[s.strip() for s in m.get('synonyms') or [] if latin(s) and len(s)<=90 and not ETRANGER.search(s) and all(c<'\x80' or not c.isalpha() or c in LETTRES for c in s)]
    S.sort(key=lambda s:0 if len(s)<=6 and ' ' not in s else 1 if FRANCAIS.search(s) else 2)
    S=S[:6 if p>=10000 else 2]
    return [p,m['startDate']['year'] or 0,m['format'] or '',(m['status'] or ' ')[0],int(bool(m['isAdult'] or 'Hentai' in (m['genres'] or []))),(m['coverImage']['large'] or '').replace(COUV,'@'),[(m['title'][k] or '').strip() if latin(m['title'][k]) else '' for k in('english','romaji')]+S]
def lire_al(A,I):
    for k in range(0,len(I),50):
        vus=set()
        for m in al('query($i:[Int]){Page(page:1,perPage:50){media(type:ANIME,id_in:$i){'+CH+'}}}',{'i':I[k:k+50]})['Page']['media']: A['al'][str(m['id'])]=resume(m); vus.add(m['id'])
        for i in I[k:k+50] if len(vus)*2>len(I[k:k+50]) else ():
            if i not in vus: A['al'].pop(str(i),None)      # fiche retirée d'AniList
def tranches(an): return [('SHOW','JP',a,b) for a,b in((1900,1989),(1990,1999),(2000,2004),(2005,2009),(2010,2013),(2014,2016),(2017,2018),(2019,2020))+tuple((y,y) for y in range(2021,an+2))]+[('MOVIE','JP',a,b) for a,b in((1900,1999),(2000,2014),(2015,an-2),(an-1,an+1))]+[(o,p,1900,an+1) for o in('SHOW','MOVIE') for p in('CN','KR')]
def lire_jw(A,T):
    o,p,a,b=T; cur=None
    for _ in range(18):
        d=json.loads(http('https://apis.justwatch.com/graphql',{'query':QJ,'variables':{'n':100,'a':cur,'f':{'objectTypes':[o],'genres':['ani'],'productionCountries':[p],'releaseYear':{'min':a,'max':b}}}}))
        if not d.get('data'): raise RuntimeError(str(d)[:200])
        d=d['data']['popularTitles']
        for e in d['edges']:
            c=e['node']['content']; i=c['externalIds']; t='m' if o=='MOVIE' else 's'; k=i.get('imdbId') or (f"tmdb:{i['tmdbId']}" if i.get('tmdbId') else None)
            if k and c.get('posterUrl'): A['jw'][t+k]=[int(i.get('tmdbId') or 0),(c['title'] or '').replace('\xa0',' ').strip(),(c.get('originalTitle') or '').strip(),c['originalReleaseYear'] or 0,c['posterUrl']]
        if not d['pageInfo']['hasNextPage']: break
        cur=d['pageInfo']['endCursor']
def lire_wd(A,I):
    """Noms français de Wikidata, d'après les numéros IMDb : une seule requête par jour (la limite est d'une par minute), un quart de la liste à chaque fois."""
    q='SELECT ?i ?l ?a WHERE {VALUES ?i {'+' '.join(f'"{i}"' for i in I)+'} ?f wdt:P345 ?i. OPTIONAL{?f rdfs:label ?l. FILTER(LANG(?l)="fr")} OPTIONAL{?f skos:altLabel ?a. FILTER(LANG(?a)="fr")}}'
    r=urllib.request.Request('https://query.wikidata.org/sparql?format=json',urllib.parse.urlencode({'query':q}).encode(),UA); N={}
    for b in json.loads(urllib.request.urlopen(r,timeout=90).read())['results']['bindings']:
        x=N.setdefault(b['i']['value'],[b.get('l',{}).get('value') or '']); a=b.get('a',{}).get('value')
        if a and latin(a) and len(a)<=80 and len(x)<5 and serre(a) not in map(serre,x): x.append(a)
    for i in I:
        if N.get(i) and any(map(latin,N[i])): A['fr'][i]=[n if latin(n) else '' for n in N[i]]
def serre(s): return re.sub(r'[\W_]+','',(s or '').lower())
def relier(A,connus,jour,lots=10):
    """Titres JustWatch absents de Fribb : on cherche leur fiche AniList par le nom exact. Sans fiche, le titre n'entre pas dans la liste (JustWatch range aussi des films ordinaires parmi les animés)."""
    F=[k for k,x in A['jw'].items() if k not in connus and x[3] and (k not in A['liens'] or (not A['liens'][k][0] and jour-A['liens'][k][1]>45))][:lots*6]
    for n in range(0,len(F),6):
        L=F[n:n+6]; N=[s[:90] for k in L for s in(A['jw'][k][1],A['jw'][k][2] or A['jw'][k][1])]
        d=al('query('+','.join(f'$s{i}:String' for i in range(len(N)))+'){'+' '.join(f's{i}:Page(perPage:6){{media(type:ANIME,search:$s{i}){{'+CH+'}}' for i in range(len(N)))+'}',{f's{i}':s for i,s in enumerate(N)})
        for j,k in enumerate(L):
            x=A['jw'][k]; A['liens'][k]=[0,jour]; noms={serre(s) for s in x[1:3] if s}
            for m in d[f's{2*j}']['media']+d[f's{2*j+1}']['media']:
                e=abs((m['startDate']['year'] or 0)-x[3]); f=m['format']
                if f=='MUSIC' or (k[0]=='s')==(f=='MOVIE') or not any(serre(s) in noms and (e<=1 or (e<=4 and len(serre(s))>8)) for s in[*m['title'].values(),*m['synonyms']] if s): continue
                A['al'][str(m['id'])]=resume(m); A['liens'][k]=[m['id'],jour]; break
def cles(k,x): return [(k[0],int(k[6:]) if k[1:6]=='tmdb:' else k[1:])]+([(k[0],x[0])] if x and x[0] else [])
MAIN=[(('m' if l.split()[1]=='film' else 's')+l.split()[0],int(l.split()[2])) for l in open('donnees/nika-liens.txt',encoding='utf-8') if re.match(r'(tt|tmdb:)\d+ (film|série) \d+',l)]      # liens vérifiés à la main
def familles(A,B):
    """{titre: [(numéro AniList, [(type, numéro IMDb ou TMDB)…])]} : tout ce qui partage un numéro IMDb ou TMDB ne fait qu'un titre."""
    P={}; T={}
    def chef(x):
        while P.setdefault(x,x)!=x: P[x]=P[P[x]]; x=P[x]
        return x
    def met(a,L):
        T[a]=L
        for y in L: P[chef(y)]=chef(L[0])
    X=dict((a,k) for k,(a,_) in A['liens'].items() if a)|{a:k for k,a in MAIN}      # numéro AniList -> titre JustWatch
    surs={a for _,a in MAIN}; hors_saison=lambda x:(x.get('season') or {}).get('tmdb')==0; series={i for x in B if not hors_saison(x) and (x.get('themoviedb_id') or {}).get('tv') for i in x.get('imdb_id') or ()}
    for x in B:
        a=x.get('anilist_id')
        if not a or str(a) not in A['al']: continue
        i=x.get('imdb_id'); i=i[0] if isinstance(i,list) and i else i if isinstance(i,str) else None; t=x.get('themoviedb_id') or {}; t=t if isinstance(t,dict) else {}
        film=A['al'][str(a)][2]=='MOVIE'; q='m' if t.get('movie') else 's' if t.get('tv') else 'm' if film else 's'; n=t.get('movie') if q=='m' else t.get('tv'); n=n[0] if isinstance(n,list) and n else n
        if i and q=='s' and hors_saison(x) and i not in series:      # film ou épisode spécial que Fribb range sous la série : il garde son propre numéro IMDb
            if film or 'm'+i in A['jw']: q='m'; n=None
            elif 's'+i in A['jw']: n=None
        L=([(q,i)] if i else [])+([(q,int(n))] if n else [])
        if L and (a not in X or (X[a][0]==q and a not in surs)): X.pop(a,None); met(a,L)      # un film que Fribb range dans sa série garde sa propre fiche
    for a,k in X.items():
        if str(a) in A['al']: met(a,cles(k,A['jw'].get(k)))
    G=collections.defaultdict(list)
    for a,L in T.items(): G[chef(L[0])].append((a,L))
    return G
def nom_fr(x,m,w):
    """Nom affiché : le nom français s'il existe, sinon l'anglais, sinon le romaji."""
    t,o=x[1:3] if x else('',''); en,ro=m[6][:2]
    if FRANCAIS.search(w) and not FRANCAIS.search(t) and latin(w) and not ETRANGER.search(w) and not re.search('[ōū]|saison|cycle|^liste',w,re.I): return w      # nom français connu de Wikidata seulement : « Juliette, je t'aime »
    if not latin(t) or (en and serre(t) in(serre(ro),serre(o))) or (t==o and re.search('[âîûêô]',t)): t=''      # JustWatch n'a que le nom d'origine, ou une transcription
    return t or SAISON.sub('',en) or en or SAISON.sub('',ro) or ro
LOUCHE=re.compile(r'\b(porn\w*|erotique|uncensored|non censuree?s?)\b')
def dresser(A,B,C,an):
    """La liste publiée : [identifiant, m ou s, nom, année, affiche, suivi, autres noms]."""
    J={y:x for k,x in A['jw'].items() for y in cles(k,x)}; L=[]; adultes=set()
    for M in familles(A,B).values():
        M=sorted(((A['al'][str(a)],Y) for a,Y in M),key=lambda z:-z[0][0]); ids=[y for _,Y in M for y in Y]
        if any(m[4] for m,_ in M): adultes|={y[1] if isinstance(y[1],str) else f'tmdb:{y[1]}' for y in ids}; continue
        V=[m for m,_ in M if m[2]!='MUSIC' and m[3]!='N']
        if not V: continue
        t,i=next((y for y in ids if isinstance(y[1],str)),ids[0]); ans=[m[1] for m in V if m[1]]; x=J.get((t,i)) or next((J[y] for y in ids if y in J and any(abs(J[y][3]-a)<=1 for a in ans)),None)      # par numéro TMDB seul, JustWatch se trompe parfois de film : l'année doit aussi convenir
        if not x and isinstance(i,str) and ('m' if t=='s' else 's',i) in J: t='m' if t=='s' else 's'; x=J[(t,i)]
        i=i if isinstance(i,str) else f'tmdb:{i}'; p=V[0][0]; f=C.get(i) if t=='s' else None
        m=min((m for m in V if m[0]>=.2*p and m[1]),key=lambda m:(m[2] not in('TV','ONA','MOVIE'),m[1]),default=V[0])      # la première saison donne le nom et l'année
        an1=(x and x[3]) or m[1]
        if not an1 or an1>an: continue
        nom=(f or {}).get('n') or ''; W=A['fr'].get(i) or ['']; nom=NOMS.get(i) or (nom if latin(nom) else nom_fr(x,m,W[0])); aff=x[4] if x else (f or {}).get('p') or m[5] or V[0][5]
        if not nom or not aff or LOUCHE.search(norm(nom)): continue
        # autres noms : abréviations d'abord, et seulement ceux qui apportent un mot nouveau
        mots=set(kids.mots_js(nom)); N=[]; colles=[kids.norm_js(nom).replace(' ','')]
        def ajoute(s,max=99,neuf=True):
            s=re.sub(r'\s+',' ',s).strip(); w=kids.mots_js(s); c=kids.norm_js(s).replace(' ','')
            if len(N)<max and w and c and c not in colles and (not neuf or not set(w)<=mots): N.append(s[:80]); mots.update(w); colles.append(c)
        for s in AUTRES.get(i,()): ajoute(s)
        for s in(x[1] if x else '',*W[:1],m[6][0],m[6][1],x[2] if x and not re.search('[âîûêô]',x[2]) else '',*W[1:]):
            if latin(s): ajoute(s)
        for s in m[6][2:]: ajoute(re.sub(r'(?<=\b\w)[.;](?=\w\b)','',s),len(N)+1 if len(N)<(8 if p>=50000 else 6 if p>=10000 else 4) else 0)
        for z in V:                                       # noms propres à une saison : « Swordsmith Village »
            if z is not m and z[0]>=.12*p:
                for s in z[6][:2]: ajoute(SAISON.sub('',s),9)
        L.append([i,t,nom,an1,aff.replace(TMDB,'~'),p,N])
    L.sort(key=lambda x:(-x[5],x[0])); vus=set(); R=[]
    for x in L:                                           # deux fiches de même nom et de même année : la plus suivie seulement
        k=(x[1],norm(x[2]),x[3])
        if k not in vus and (x[0],x[1]) not in vus: vus|={k,(x[0],x[1])}; R.append(x if x[6] else x[:6])
    return R[:NB],sorted(adultes)
# --- liste préparée pour la partie Nika de recherche-kids.js : mêmes règles, à la lettre, que motsNika() et son() dans ce fichier ---
VIDE_NIKA=set('no to wa ni wo ga na o i in and'.split())
def mots_nika(s): w=kids.mots_js(s); return [x for x in w if x not in VIDE_NIKA] or w
def preparer(L):
    """Le fichier nika/recherche.bin. L'ordre des tableaux est décrit devant ouvrirNika(), dans recherche-kids.js."""
    M={}; titre=[]; nb=[]; colles=[]
    for i,x in enumerate(L):
        for n in[x[2],*(x[6] if len(x)>6 else [])]:
            w=mots_nika(n)
            for m in dict.fromkeys(w): M.setdefault(m,[]).append(len(titre))
            colles.append(kids.norm_js(n).replace(' ','')); titre.append(i); nb.append(min(len(w),255))
    V=sorted(M); S=[kids.son_js(m) for m in V]; ordre=sorted(range(len(V)),key=lambda k:(S[k],k)); liens=[n for m in V for n in M[m]]
    F=[b'\n'+json.dumps(x[:5],ensure_ascii=False,separators=(',',':')).encode() for x in L]; cumul=lambda T,d=0,plus=0:list(itertools.accumulate((len(t)+plus for t in T),initial=d)); U=[S[k] for k in ordre]
    T=[(' '+' '.join(V)+' ').encode('ascii'),(' '+' '.join(U)+' ').encode('ascii'),' '.join(colles).encode('ascii')]; r=struct.pack('<8I',2,len(V),len(titre),len(L),len(liens),*map(len,T))
    for t,a in(('I',[x[5] or 0 for x in L]),('I',cumul(F)),('I',[kids.lettres_js(m) for m in V]),('I',cumul([M[m] for m in V])),('I',cumul(colles,0,1)[:-1]),('I',cumul(V,1,1)),('I',cumul(U,1,1)),('H',liens),('H',ordre),('H',titre),('B',nb),('B',[int(x[1]=='m') for x in L])): r+=struct.pack(f'<{len(a)}{t}',*a)
    return r+b''.join(T+F)
def lire_sources(A,B,now):
    """Un petit morceau de chaque source par jour : environ une minute. Le premier passage (fichier vide) prend six minutes."""
    jour=now.date().toordinal(); an=now.year; I=sorted({x['anilist_id'] for x in B if x.get('anilist_id') and (x.get('imdb_id') or x.get('themoviedb_id'))}|{a for a,_ in A['liens'].values() if a}|{a for _,a in MAIN}); K=A['al']; T=tranches(an)
    connu=lambda i:str(i) in K
    def anilist(): lire_al(A,[i for i in I if not connu(i)][:9000 if len(K)<4000 else 1000]+[i for i in I if connu(i) and (K[str(i)][3] in 'RN' or K[str(i)][1]>=an)][:600]+[i for i in I[jour%21::21] if connu(i)])
    def justwatch():
        for t in(T if len(A['jw'])<1500 else [t for n,t in enumerate(T) if t[3]>=an and t[1]=='JP' or n%7==jour%7]): lire_jw(A,t)
    def liens():
        vus={y for M in familles(A,B).values() for _,L in M for y in L}
        relier(A,{k for k,x in A['jw'].items() if any(y in vus for y in cles(k,x))},jour,3 if A['liens'] else 200)
    def wikidata(): J=sorted({i for x in B if str(x.get('anilist_id')) in K and K[str(x['anilist_id'])][0]>=700 for i in(x.get('imdb_id') or [])[:1]}); [lire_wd(A,J[n::4]) for n in((jour%4,) if A['fr'] else range(4))]
    for f in(anilist,justwatch,liens,wikidata):
        t=time.time()
        try: f(); print('animés :',f.__name__,round(time.time()-t),'s')
        except Exception as e: print('animés :',f.__name__,'gardé tel quel',repr(e)[:150])
def verifier(A,L,jour):
    """Les numéros TMDB sans numéro IMDb sont parfois périmés : on ouvre chaque fiche une fois ; une fiche introuvable sort de la liste, et on réessaie un mois plus tard."""
    V=A['tmdb']; F=[x for x in L if x[0][:2]!='tt' and (x[0] not in V or (not V[x[0]][0] and jour-V[x[0]][1]>30))][:40 if V else 400]
    for x in F:
        try: V[x[0]]=[int(bool((json.loads(http(FICHES+('movie/' if x[1]=='m' else 'series/')+x[0]+'.json',t=20,essais=1)).get('meta') or {}).get('name'))),jour]; time.sleep(.2)
        except urllib.error.HTTPError as e:
            if e.code==404: V[x[0]]=[0,jour]
        except Exception: break                           # Catalogue FR en panne : demain
FICHIERS=('index.json','recherche.bin')
def run(w,now,C):
    """`C` : fiches françaises déjà lues par nika.py. Les sources sont relues une fois par jour ; si tout manque, la liste en ligne est republiée."""
    try:
        A=lire(INDEX,{}); B=gouts.brut(); auj=now.date().isoformat()
        for k in('al','jw','liens','fr','tmdb'): A.setdefault(k,{})
        neuf=A.get('maj')!=auj
        if neuf: lire_sources(A,B,now)
        L,adultes=dresser(A,B,C,now.year)
        if neuf: verifier(A,L,now.date().toordinal()); A['maj']=auj; garder(INDEX,A)
        L=[x for x in L if A['tmdb'].get(x[0],[1])[0]]; print('recherche nika :',len(L),'titres,',sum(x[1]=='m' for x in L),'films,',len(adultes),'écartés (adultes)')
        if len(L)<2000: raise RuntimeError(f'{len(L)} titres seulement')
        b=preparer(L); w('nika/index.json',{'maj':auj,'titres':L,'adultes':adultes}); w('nika/recherche.bin',b); return len(L)
    except Exception as e:
        print('PANNE recherche Nika : liste en ligne republiée',repr(e)[:200])
        for f in FICHIERS:
            try: w('nika/'+f,http(SITE+'nika/'+f,essais=2))
            except Exception: pass
        return 0
