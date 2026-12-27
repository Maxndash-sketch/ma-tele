"""Base de ressemblances entre films et séries (publique, sans aucune donnée personnelle), refaite chaque semaine.
Le serveur privé « nuvio-perso » y cherche ce qui ressemble à ce qu'un profil a regardé ; lui seul connaît l'historique.
Ressemblance : genres et thèmes précis, saga ou univers commun, sens du résumé (modèle multilingue libre), recommandations de JustWatch, réalisateur et acteurs, pays, époque, note.
Sources : JustWatch (titres, fiches, disponibilité en France, titres similaires), données publiques d'IMDb (genres officiels, usage personnel), Wikidata (thèmes et sagas, CC0)."""
import array,collections,datetime as D,hashlib,json,math,os,re,sys,time,urllib.error,urllib.parse,urllib.request
import numpy as np
from commun import *
import genres
OUT='base'; PAQ=genres.PAQ; OFFRE=genres.OFFRE; IMG='https://images.justwatch.com'; V=24
C='''objectId objectType content(country:FR,language:"fr"){title originalReleaseYear runtime shortDescription genres{shortName translation(language:"fr")} productionCountries externalIds{tmdbId imdbId} scoring{imdbScore imdbVotes} posterUrl(profile:S332,format:WEBP) backdrops(profile:S1440,format:WEBP){backdropUrl} credits{role name}}'''
OF=' offers(country:FR,platform:WEB,filter:{bestOnly:true,monetizationTypes:[FLATRATE,FREE,ADS]}){package{shortName}}'; SERVICE={'nfx':'Netflix','prv':'Prime Video','dnp':'Disney+','cpd':'Canal+','mxx':'HBO Max','atp':'Apple TV+','pmp':'Paramount+','cru':'Crunchyroll','tf1':'TF1+','sxp':'M6+','fra':'france.tv','art':'Arte'}
Q='query B($f:TitleFilter,$a:String,$s:PopularTitlesSorting!){popularTitles(country:FR,first:100,after:$a,filter:$f,sortBy:$s){pageInfo{endCursor hasNextPage} edges{node{... on MovieOrShow{'+C+'}}}}}'
JG={'act':'Action','ani':'Animation','cmy':'Comedy','crm':'Crime','doc':'Documentary','drm':'Drama','fml':'Family','fnt':'Fantasy','hrr':'Horror','hst':'History','rma':'Romance','scf':'Sci-Fi','trl':'Thriller','war':'War','wsn':'Western','msc':'Music'}
FRG={'Action':'action','Adventure':'aventure','Animation':'animation','Biography':'biographie','Comedy':'comédie','Crime':'policier','Documentary':'documentaire','Drama':'drame','Family':'famille','Fantasy':'fantastique','History':'histoire','Horror':'horreur','Music':'musique','Musical':'musique','Mystery':'mystère','Romance':'romance','Sci-Fi':'science-fiction','Sport':'sport','Thriller':'thriller','War':'guerre','Western':'western'}
PLUS=[{'Comedy'},{'Action','Adventure'},{'Crime','Mystery','Thriller'},{'Drama'},{'Sci-Fi'},{'Fantasy'},{'Horror'},{'Romance'},{'Documentary'},{'Animation'},{'War','History'},{'Western'},{'Family'}]      # même ordre que GENRES dans nuvio-perso.js
def tire(f,pages,offres=False):
    a=None; R=[]
    for _ in range(pages):
        for k in range(4):      # JustWatch rend parfois une page vide : on redemande avant d'abandonner
            d=json.loads(http('https://apis.justwatch.com/graphql',{'query':Q.replace('objectId objectType','objectId objectType'+OF) if offres else Q,'variables':{'f':f,'a':a,'s':'POPULAR'}})); p=(d.get('data') or {}).get('popularTitles') or {}
            if p.get('edges') is not None and p.get('pageInfo'): break
            print('JustWatch, page vide, nouvel essai',str(d)[:120],flush=True); time.sleep(6*(k+1))
        else: break
        R+=[e['node'] for e in p['edges']]; a=p['pageInfo']['endCursor']
        if not p['pageInfo']['hasNextPage']: break
    return R
def sources(x):
    D=list(dict.fromkeys(SERVICE[o['package']['shortName']] for o in x.get('offers') or [] if o['package']['shortName'] in SERVICE)); return ' · '.join(sorted(D,key=list(SERVICE.values()).index)[:3])
def cle(x): return x['objectType']+str(x['objectId'])      # JustWatch numérote films et séries séparément
def recolte(now):
    """Tout ce qui est assez connu, visible ou non en France (pour reconnaître l'historique), et ce qui est visible aujourd'hui (pour conseiller)."""
    X={}; dispo=set(); y=now.year
    for ot in('MOVIE','SHOW'):
        for g in JG:
            for x in tire({'genres':[g],'objectTypes':[ot],'packages':PAQ,'monetizationTypes':OFFRE},4 if g not in('wsn','msc','war') else 2,True): X.setdefault(cle(x),x); dispo.add(cle(x))
        for a,b,n in((1920,1969,4),(1970,1979,4),(1980,1986,5),(1987,1991,5),(1992,1995,6),(1996,1999,7),(2000,2002,7),(2003,2005,7),(2006,2008,8),(2009,2010,7),(2011,2012,7),(2013,2014,8),(2015,2016,8),(2017,2018,9),(2019,2020,9),(2021,2022,9),(2023,2023,7),(2024,2024,8),(2025,2025,8),(y,y,8)):
            for x in tire({'releaseYear':{'min':a,'max':b},'objectTypes':[ot]},n): X.setdefault(cle(x),x)
        print(ot,len(X),'titres',flush=True)
    return X,dispo
def numero(i):
    """tt0111161 -> 111161 ; tmdb:123 (sans numéro IMDb) -> 3 000 000 000 + 123."""
    if re.fullmatch(r'tt\d{5,9}',i or ''): return int(i[2:])
    return None
def sens(T):
    """Vecteur de sens de chaque résumé ; seuls les nouveaux résumés sont calculés."""
    f='base-cache/sens.npz'; M={}
    if os.path.exists(f): z=np.load(f); M=dict(zip(z['k'].tolist(),z['v']))
    K=[hashlib.md5(t.encode()).hexdigest()[:16] for t in T]; neuf=sorted({k:t for k,t in zip(K,T) if k not in M}.items(),key=lambda z:len(z[1]))
    if neuf:
        import onnxruntime as ort; from tokenizers import Tokenizer
        os.makedirs('base-cache',exist_ok=True); U='https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/main/'
        for n,u in(('m.onnx','onnx/model_quint8_avx2.onnx'),('tok.json','tokenizer.json')):
            if not os.path.exists('base-cache/'+n): open('base-cache/'+n,'wb').write(http(U+u,t=300))
        tk=Tokenizer.from_file('base-cache/tok.json'); tk.enable_truncation(96); tk.enable_padding(pad_id=1,pad_token='<pad>'); s=ort.InferenceSession('base-cache/m.onnx'); noms={i.name for i in s.get_inputs()}; t0=time.time()
        for a in range(0,len(neuf),64):
            b=neuf[a:a+64]; e=tk.encode_batch([t for _,t in b]); I=np.array([x.ids for x in e],np.int64); A=np.array([x.attention_mask for x in e],np.int64); d={'input_ids':I,'attention_mask':A}
            if 'token_type_ids' in noms: d['token_type_ids']=np.zeros_like(I)
            h=s.run(None,d)[0]; v=(h*A[:,:,None]).sum(1)/A.sum(1,keepdims=True); v/=np.linalg.norm(v,axis=1,keepdims=True)
            for (k,_),x in zip(b,v): M[k]=np.round(x*127).astype(np.int8)
        print('résumés lus :',len(neuf),round(time.time()-t0),'s',flush=True); u=sorted(set(K)); np.savez_compressed(f,k=np.array(u),v=np.stack([M[k] for k in u]))
    return np.stack([M[k] for k in K]).astype(np.float32)
WG={'fantasy':'Fantasy','high fantasy':'Fantasy','dark fantasy':'Fantasy','sword and sorcery':'Fantasy','science fiction':'Sci-Fi','horror':'Horror','comedy horror':'Horror','slasher':'Horror'}      # genres qu'IMDb oublie souvent (trois au plus par titre)
def wikidata(q):
    for i in range(5):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request('https://query.wikidata.org/sparql',urllib.parse.urlencode({'query':q,'format':'json'}).encode(),{'User-Agent':'ma-tele/1.0 (https://github.com/Maxndash-sketch/ma-tele)','Accept':'application/sparql-results+json'}),timeout=120).read())['results']['bindings']
        except Exception as e: err=e; p=str((getattr(e,'headers',None) or {}).get('Retry-After') or ''); time.sleep(min(120,int(p) if p.isdigit() else 25))
    raise err
def court(l): return re.sub(r' (film series|film|television series|television program|series|anime and manga|anime|fiction)$','',l.lower().replace("children's television series","children's film").replace('science fiction','sciencefiction')).replace('sciencefiction','science fiction').strip()
def themes(ids,now):
    """{tt…: [genres et sujets, sagas et univers]} d'après Wikidata, relu chaque semaine ; en cas de panne, la dernière lecture sert encore."""
    f='base-cache/themes.json'; old=lire(f,{}); T={}; ids=sorted(set(ids))
    try:
        for a in range(0,len(ids),1200):
            for z in wikidata('SELECT ?i ?p ?g ?l WHERE { VALUES ?i {'+' '.join(f'"{i}"' for i in ids[a:a+1200])+'} ?f wdt:P345 ?i. VALUES ?p {wdt:P136 wdt:P921 wdt:P8345 wdt:P179 wdt:P144 wdt:P1434} ?f ?p ?g. OPTIONAL{ ?g rdfs:label ?l. FILTER(lang(?l)="en") } FILTER(isIRI(?g)) }'):
                q=z['p']['value'].rsplit('/',1)[1]; g=z['g']['value'].rsplit('/',1)[1]; t=T.setdefault(z['i']['value'],[[],[]])
                if q in('P136','P921'): t[0].append(('g:' if q=='P136' else 's:')+court((z.get('l') or {}).get('value') or g))
                else: t[1].append(g)
            time.sleep(3)
        if len(T)<.8*len(old): raise RuntimeError(f'{len(T)} titres au lieu de {len(old)}')
        T={i:[sorted(set(a)),sorted(set(b))] for i,(a,b) in T.items()}; garder(f,T); print('thèmes :',len(T),'titres',flush=True); return T
    except Exception as e: print('Wikidata indisponible, thèmes gardés :',len(old),repr(e)[:120],flush=True); return old
def similaires(K,semaine=None):
    """Titres que JustWatch recommande à côté de chacun : {clé: [clés]}. Douze au plus, cent titres par demande. Les titres nouveaux, et un quart des autres chaque semaine : JustWatch freine au-delà."""
    f='base-cache/similaires.json'; old=lire(f,{}); tous=set(K); S={}; K=[k for k in K if semaine is None or k not in old or int(hashlib.md5(k.encode()).hexdigest(),16)%4==semaine%4]; idn=lambda k:('tm' if k.startswith('MOVIE') else 'ts')+re.sub(r'\D','',k); rate=0
    for a in range(0,len(K),100):
        L=K[a:a+100]
        try: d=json.loads(http('https://apis.justwatch.com/graphql',{'query':'{'+' '.join(f'a{i}:node(id:"{idn(k)}"){{... on MovieOrShow{{similarTitlesV2(country:FR){{edges{{node{{... on MovieOrShow{{objectId objectType}}}}}}}}}}}}' for i,k in enumerate(L))+'}','variables':{}},essais=3)).get('data') or {}
        except Exception as e:
            rate+=1; print('similaires',a,repr(e)[:80],flush=True)
            if rate>5: break
            continue
        for i,k in enumerate(L):
            V=[cle(e['node']) for e in ((d.get(f'a{i}') or {}).get('similarTitlesV2') or {}).get('edges') or [] if e.get('node')]
            if V: S[k]=V
    S={**{k:v for k,v in old.items() if k in tous},**S}; garder(f,S); print('similaires :',len(S),'titres, demandés',len(K),flush=True); return S
def poids(u,tete=False):
    """Taille d'une image, 0 si elle n'existe pas, None si on ne sait pas."""
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 ma-tele'},method='HEAD' if tete else 'GET'),timeout=30); return 1 if tete else len(r.read())
    except urllib.error.HTTPError as e: return 0 if e.code==404 else None
    except Exception: return None
def affiches_vides(T,jour):
    """Titres dont l'affiche de la télé serait un rectangle noir (TMDB n'a pas d'image large). Metahub dit vite ce qui manque, PostersPlus confirme : moins de 20 ko. Gardé 60 jours, 7 jours pour les vides."""
    from concurrent.futures import ThreadPoolExecutor as TP
    f='base-cache/affiches.json'; C=lire(f,{}); A='https://postersplus.cc/poster?stremio_id={}&type={}&label_language=fr&logo_language=fr&shape=landscape'; Q=[z for z in sorted(set(T)) if z[0] not in C or jour-C[z[0]][1]>(7 if C[z[0]][0] else 60)]
    with TP(8) as p: M=list(p.map(lambda z:poids(f'https://images.metahub.space/background/small/{z[0]}/img',True),Q))
    D=[z for z,m in zip(Q,M) if m==0]
    if len(D)>max(60,.2*len(Q)): print('Metahub : trop d’images absentes, contrôle remis à la semaine prochaine',len(D),'sur',len(Q)); return {i for i,c in C.items() if c[0]}
    with TP(4) as p: P=dict(zip(D,p.map(lambda z:poids(A.format(*z)),D)))
    for z,m in zip(Q,M):
        if m==1 or P.get(z) is not None: C[z[0]]=[int(m==0 and P[z]<20000),jour]
    garder(f,C); V={i for i,c in C.items() if c[0]}; print('affiches vides :',len(V),'sur',len(C),'| vérifiées',len(Q),flush=True); return V
DOUBLE=re.compile(r"\bversion (longue|int[ée]grale|non censur|courte)|\bextended (edition|cut|version)|director.?s cut|\bfinal cut\)|[ée]dition (spéciale|longue|collector)$|\bredux$",re.I)      # autre montage d'un film déjà là : souvent sans affiche, et un doublon de toute façon
FAMILLE=re.compile(r"^g:(family|children's|children|preschool.*|fairy tale)$")
def bloc(p): return 'jp' if 'JP' in p else 'kr' if 'KR' in p else 'in' if 'IN' in p else 'fr' if 'FR' in p else 'es' if p&{'ES','MX','AR','CO'} else 'en' if p&{'US','GB','CA','AU'} else 'x'
def juste(x):
    """Numéro IMDb, corrigé si TMDB ne connaît pas celui de JustWatch (donnees/identifiants.json)."""
    i=x['content']['externalIds'].get('imdbId'); v=vrai('movie' if x['objectType']=='MOVIE' else 'series',i); return v if str(v).startswith('tt') else i
def construire(now,X,dispo,GI,enfants,animes=(),TH={},SIM={},VIDES=()):
    """Fichier unique, lisible sans décodage par le serveur gratuit : en-tête, numéros triés, repères, voisins (24 par titre : rang, force), puis fiches."""
    L={}
    for o,x in X.items():
        c=x['content']; bon=juste(x); i=numero(bon); s=c.get('scoring') or {}; so,g=GI.get(bon) or ['','']; g=set(g.split(','))-{''}
        if not i or (so and so not in genres.SORTES) or g&{'Adult','Talk-Show','News','Game-Show'}: continue
        if o not in dispo and (s.get('imdbVotes') or 0)<(4000 if x['objectType']=='MOVIE' else 1500): continue      # assez connu pour figurer dans un historique
        if i not in L or o in dispo: L[i]=(o,x,g)
    I=sorted(L); n=len(I); X1=[L[i][1] for i in I]; c=[x['content'] for x in X1]; pos={i:k for k,i in enumerate(I)}
    GEN=[]
    for i in I:
        a={JG[g['shortName']] for g in L[i][1]['content'].get('genres') or [] if g['shortName'] in JG}; b=L[i][2]; GEN.append({g:.8 for g in a} if not b else {**{g:.35 for g in a-b if g not in('Documentary','Family','Horror')},**{g:1. for g in b}})
    TT=[TH.get(f'tt{i:07d}') or [[],[]] for i in I]
    for x,(t,_) in zip(GEN,TT):      # Wikidata sépare fantastique et science-fiction, que JustWatch confond pour les séries, et complète IMDb
        sur={WG[g[2:]] for g in t if g[:2]=='g:' and g[2:] in WG}
        if sur&{'Fantasy','Sci-Fi'}:
            for g in('Fantasy','Sci-Fi'):
                if x.get(g)==.35 and g not in sur: del x[g]
        for g in sur: x[g]=max(x.get(g,0),1.)
    df=collections.Counter(g for x in GEN for g in x); W=sorted(df); GM=np.zeros((n,len(W)),np.float32)
    for k,x in enumerate(GEN):
        for g,v in x.items(): GM[k,W.index(g)]=v*math.log(n/df[g]+1)
    GM/=np.linalg.norm(GM,axis=1,keepdims=True)+1e-9
    E=sens([(z.get('shortDescription') or z['title'])[:700] for z in c]); E-=E.mean(0); E/=np.linalg.norm(E,axis=1,keepdims=True)+1e-9
    dt=collections.Counter(g for t,_ in TT for g in t); tags=[g for g,m in dt.items() if 2<=m]; pt={g:j for j,g in enumerate(tags)}; ds=collections.Counter(g for _,u in TT for g in u); SAG=collections.defaultdict(set)      # thèmes : plus un thème est rare, plus il rapproche
    for k,(_,u) in enumerate(TT):
        for g in u:
            if 2<=ds[g]<=120: SAG[g].add(k)
    TS=[{pt[g]:(1. if g[:2]=='g:' else .55)*min(5.,math.log(n/dt[g])) for g in t if g in pt} for t,_ in TT]; NT=np.array([math.sqrt(sum(v*v for v in x.values())) for x in TS],np.float32); aT=NT>0
    P=collections.defaultdict(set)
    for k,z in enumerate(c):
        a=0; nd=len({q['name'] for q in z.get('credits') or [] if q['role']=='DIRECTOR'}); seul=X1[k]['objectType']=='MOVIE' or nd<=2      # une série change de réalisateur à chaque épisode : ce n'est pas un point commun (Lost et House of the Dragon)
        for q in z.get('credits') or []:
            if q['role']=='CREATOR' or (q['role']=='DIRECTOR' and seul): P[('d',q['name'])].add(k)
            elif q['role']=='ACTOR' and a<6: a+=1; P[('a',q['name'])].add(k)
    CR=collections.defaultdict(lambda:collections.defaultdict(float))
    for (r,_),S in P.items():
        if 2<=len(S)<=60:
            for k in S:
                for j in S:
                    if j!=k: CR[k][j]+=.16 if r=='d' else .07
    an=np.array([z.get('originalReleaseYear') or 2000 for z in c],np.float32); vo=np.array([(z.get('scoring') or {}).get('imdbVotes') or 0 for z in c],np.float32); no=np.array([(z.get('scoring') or {}).get('imdbScore') or 6 for z in c],np.float32)
    ANI=np.array([est_anime(f'tt{i:07d}',z,animes) for i,z in zip(I,c)]); ty=np.array([x['objectType']=='MOVIE' for x in X1]); B=np.array([bloc(set(z.get('productionCountries') or [])) for z in c]); A=np.array(['Animation' in g for g in GEN]); DOC=np.array(['Documentary' in g for g in GEN]); RT=np.array(['Reality-TV' in L[i][2] or any(g['shortName']=='rly' for g in L[i][1]['content'].get('genres') or []) for i in I])
    ok=np.array([L[i][0] in dispo and not DOUBLE.search(z['title']) and f'tt{i:07d}' not in VIDES and bool(z.get('posterUrl')) and bool((z.get('backdrops') or [{}])[0].get('backdropUrl')) and bool(z.get('shortDescription')) for i,z in zip(I,c)])&~RT&((no>=5.6)|(vo<300)); kid=np.array([i in enfants for i in I]); FA=kid|np.array([any(g['shortName']=='fml' for g in x['content'].get('genres') or []) or any(FAMILLE.match(g) for g in t) for x,(t,_) in zip(X1,TT)])      # pour toute la famille
    q=np.clip((no-5.5)/3,-.3,1)*np.clip(np.log10(vo+1)/5,.2,1); R=np.where(ok)[0]; VO=np.zeros((n,V,2),np.uint16); EK=E[R]; GK=GM[R]; kr=kid[R]
    INV=collections.defaultdict(list)      # thème -> [(rang dans R, poids)]
    for r,k in enumerate(R):
        for g,v in TS[k].items():
            if NT[k]: INV[g].append((r,v/NT[k]))
    INV={g:(np.array([r for r,_ in L1],np.int32),np.array([v for _,v in L1],np.float32)) for g,L1 in INV.items()}; aR=aT[R]; oR={L[i][0]:r for r,i in enumerate(I[k] for k in R)}; rec=collections.defaultdict(dict)
    for k,i in enumerate(I):      # recommandations de JustWatch, dans les deux sens
        for j,o in enumerate(SIM.get(L[i][0]) or []):
            if o in oR: rec[k][oR[o]]=max(rec[k].get(oR[o],0),1-j/24)
            if o in X and L[i][0] in oR and (t:=numero(juste(X[o]))) in pos: rec[pos[t]][oR[L[i][0]]]=max(rec[pos[t]].get(oR[L[i][0]],0),.7*(1-j/24))
    for a in range(0,n,512):
        Gc=GM[a:a+512]@GK.T; S=.40*E[a:a+512]@EK.T+.30*Gc+.14*q[R][None]
        for t in range(S.shape[0]):
            k=a+t; s=S[t]+.10*(B[R]==B[k])-.10*np.clip(abs(an[R]-an[k])/30,0,1)+.05*(ty[R]==ty[k])-.35*(A[R]!=A[k])-.25*(DOC[R]!=DOC[k])-(.20*~FA[R] if FA[k] else .06*FA[R])      # Le Seigneur des anneaux ne se conseille pas après un film familial
            g0=Gc[t]; th=.75*g0
            if aT[k]:
                z=np.zeros(len(R),np.float32)
                for g,v in TS[k].items():
                    if g in INV: z[INV[g][0]]+=INV[g][1]*v/NT[k]
                th=np.where(aR,z,th)
            s+=.30*th; proche=.35+.65*np.clip((.5*g0+.5*th-.25)/.45,0,1)      # une recommandation hors sujet (la série la plus regardée du moment) ne compte presque pas
            for r,v in rec[k].items(): s[r]+=.22*v*(proche[r] if proche[r]>.36 else .1)
            for g in TT[k][1]:
                for j in SAG.get(g,()):
                    if ok[j] and j!=k: s[np.searchsorted(R,j)]+=.20 if ds[g]<=40 else .08
            for j,v in CR[k].items():
                if ok[j]: s[np.searchsorted(R,j)]+=min(v,.28)
            if ok[k]: s[np.searchsorted(R,k)]=-9
            if kid[k]: o=np.argpartition(-s,60)[:60]; o=o[np.argsort(-s[o])]; e=np.where(kr)[0]; e=e[np.argsort(-s[e])][:V]; o=np.array(list(dict.fromkeys([*e[:14],*o])))[:V]; o=o[np.argsort(-s[o])]      # titre pour enfants : assez de voisins sûrs pour le profil Kids
            else: o=np.argpartition(-s,V)[:V]; o=o[np.argsort(-s[o])]
            VO[k,:,0]=R[o]+1; v=s[o]+.05; VO[k,:,1]=np.clip(np.where(v>1,1+.25*(v-1),v)*1000,1,2000)      # une saga reste devant, sans écraser le reste
    fiches=[]; drap=np.zeros(n,np.uint8)
    for k,(i,z) in enumerate(zip(I,c)):
        drap[k]=(1 if ok[k] else 0)|(2 if kid[k] else 0)|(4 if ty[k] else 0)|(8 if ANI[k] else 0); t0=f'tt{i:07d}'; nom=NOMS.get(t0) or PROPRES.get(t0) or z['title'].strip().replace('\xa0',' '); f=[nom]
        if ok[k]:
            d=re.sub(r'\s+',' ',z['shortDescription']).strip(); d=d if len(d)<=230 else d[:230].rsplit(' ',1)[0].rstrip(',;:. ')+'…'; g=[FRG[x] for x in sorted(L[i][2] or GEN[k],key=lambda x:df[x]) if x in FRG][:3]
            u=lambda p:p[len(IMG):] if p.startswith(IMG) else p
            f+=[u(z['posterUrl']),u(z['backdrops'][0]['backdropUrl']),d,z.get('originalReleaseYear') or '',(z.get('scoring') or {}).get('imdbScore') or '',g,z.get('runtime') if ty[k] else 0,sources(X[L[i][0]])]
        fiches.append(json.dumps(f,ensure_ascii=False,separators=(',',':')).encode())
    off=np.concatenate([[0],np.cumsum([len(f) for f in fiches])]).astype('<u4'); ND=60
    tm=sorted({int(z['externalIds']['tmdbId'])*2+int(ty[k]):k for k,z in enumerate(c) if str(z['externalIds'].get('tmdbId') or '').isdigit()}.items())      # numéro TMDB*2 (+1 pour un film) -> rang
    pop=q*(1-np.clip((now.year-an)/40,0,.8)); defaut=[]                       # valeurs sûres, pour un profil qui n'a encore rien regardé
    for M in(ok&~A&~DOC&(vo>=50000),ok&kid): o=np.where(M)[0]; o=o[np.argsort(-pop[o])][:ND]; defaut+=[int(x)+1 for x in o]+[0]*(ND-len(o))
    sig=int(now.timestamp())//60; tete=np.array([0x4e50,2,n,V,len(tm),ND,sig,0],'<u4')
    b=tete.tobytes()+np.array(I,'<u4').tobytes()+off.tobytes()+np.array([x for x,_ in tm],'<u4').tobytes()+VO.astype('<u2').tobytes()+np.array([k for _,k in tm],'<u2').tobytes()+np.array(defaut,'<u2').tobytes()+drap.tobytes()+b''.join(fiches)
    ge=np.array([sum(1<<k for k,G in enumerate(PLUS) if G&(L[i][2] or set(GEN[r]))) for r,i in enumerate(I)],'<u2'); po=np.clip(pop*1000,0,1000).astype('<u2')      # genres et valeur sûre, pour les lignes de genre propres à chaque profil
    os.makedirs(OUT,exist_ok=True); open(OUT+'/plus.bin','wb').write(np.array([0x4e51,n,sig,0],'<u4').tobytes()+ge.tobytes()+po.tobytes()+np.array([int(((ge>>g)&1)[ok].sum()) for g in range(len(PLUS))],'<u2').tobytes()+np.array([z for g in range(len(PLUS)) for M in [[int(k)+1 for k in np.argsort(-pop,kind='stable') if ok[k] and (ge[k]>>g)&1][:120]] for z in M+[0]*(120-len(M))],'<u2').tobytes());      # puis, par genre, l'effectif et les 120 valeurs sûres
    open(OUT+'/base.bin','wb').write(b); json.dump([f'tt{i:07d}' for i,a in zip(I,ANI) if a],open(OUT+'/animes.json','w')); etat={'maj':now.isoformat(timespec='minutes'),'titres':n,'conseillables':int(ok.sum()),'enfants':int((ok&kid).sum()),'animes':int((ok&ANI).sum()),'octets':len(b)}; json.dump(etat,open(OUT+'/base.json','w')); print(etat); return I,VO,fiches,ok,kid
def main():
    from zoneinfo import ZoneInfo
    now=D.datetime.now(ZoneInfo('Europe/Paris')); cache=lire('base-cache/imdb.json',{}); essai=os.environ.get('RECOLTE')      # essai local : relire la dernière récolte
    if essai and os.path.exists(essai): X,dispo=json.load(open(essai)); dispo=set(dispo)
    else:
        X,dispo=recolte(now)
        if essai: json.dump([X,sorted(dispo)],open(essai,'w'))
    if len(X)<8000: sys.exit(f'Récolte trop maigre : {len(X)}')
    GI=genres.imdb([juste(x) for x in X.values() if juste(x)],cache,now); garder('base-cache/imdb.json',cache)
    enfants={numero(t[0]) for t in json.loads(http(SITE+'kids/index.json'))['titres']}-{None}-{numero(l.split()[0]) for l in open('donnees/kids-retirer.txt',encoding='utf-8') if l.startswith('tt')}      # un titre retiré l'est aussi des conseils, sans attendre la liste du jour
    try: animes={t[0] for t in json.loads(http(SITE+'nika/index.json'))['titres']}
    except Exception as e: animes=set(); print('liste Nika illisible : pays de production seulement',repr(e)[:80])
    construire(now,X,dispo,GI,enfants,animes,themes([juste(x) for x in X.values() if str(juste(x)).startswith('tt')],now),similaires(list(X),now.isocalendar()[1]),affiches_vides([(str(juste(x)),'movie' if x['objectType']=='MOVIE' else 'series') for k,x in X.items() if k in dispo and str(juste(x)).startswith('tt')],now.date().toordinal()))
if __name__=='__main__': main()
