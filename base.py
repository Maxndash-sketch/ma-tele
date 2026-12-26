"""Base de ressemblances entre films et séries (publique, sans aucune donnée personnelle), refaite chaque semaine.
Le serveur privé « nuvio-perso » y cherche ce qui ressemble à ce qu'un profil a regardé ; lui seul connaît l'historique.
Ressemblance : sens du résumé (modèle multilingue libre), genres, réalisateur et acteurs, pays, époque, note.
Sources : JustWatch (titres, fiches, disponibilité en France), données publiques d'IMDb (genres officiels, usage personnel)."""
import array,collections,datetime as D,hashlib,json,math,os,re,sys,time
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
def bloc(p): return 'jp' if 'JP' in p else 'kr' if 'KR' in p else 'in' if 'IN' in p else 'fr' if 'FR' in p else 'es' if p&{'ES','MX','AR','CO'} else 'en' if p&{'US','GB','CA','AU'} else 'x'
def juste(x):
    """Numéro IMDb, corrigé si TMDB ne connaît pas celui de JustWatch (donnees/identifiants.json)."""
    i=x['content']['externalIds'].get('imdbId'); v=vrai('movie' if x['objectType']=='MOVIE' else 'series',i); return v if str(v).startswith('tt') else i
def construire(now,X,dispo,GI,enfants,animes=()):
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
    df=collections.Counter(g for x in GEN for g in x); W=sorted(df); GM=np.zeros((n,len(W)),np.float32)
    for k,x in enumerate(GEN):
        for g,v in x.items(): GM[k,W.index(g)]=v*math.log(n/df[g]+1)
    GM/=np.linalg.norm(GM,axis=1,keepdims=True)+1e-9
    E=sens([(z.get('shortDescription') or z['title'])[:700] for z in c]); E-=E.mean(0); E/=np.linalg.norm(E,axis=1,keepdims=True)+1e-9
    P=collections.defaultdict(set)
    for k,z in enumerate(c):
        a=0
        for q in z.get('credits') or []:
            if q['role'] in('DIRECTOR','CREATOR'): P[('d',q['name'])].add(k)
            elif q['role']=='ACTOR' and a<6: a+=1; P[('a',q['name'])].add(k)
    CR=collections.defaultdict(lambda:collections.defaultdict(float))
    for (r,_),S in P.items():
        if 2<=len(S)<=60:
            for k in S:
                for j in S:
                    if j!=k: CR[k][j]+=.16 if r=='d' else .07
    an=np.array([z.get('originalReleaseYear') or 2000 for z in c],np.float32); vo=np.array([(z.get('scoring') or {}).get('imdbVotes') or 0 for z in c],np.float32); no=np.array([(z.get('scoring') or {}).get('imdbScore') or 6 for z in c],np.float32)
    ANI=np.array([est_anime(f'tt{i:07d}',z,animes) for i,z in zip(I,c)]); ty=np.array([x['objectType']=='MOVIE' for x in X1]); B=np.array([bloc(set(z.get('productionCountries') or [])) for z in c]); A=np.array(['Animation' in g for g in GEN]); DOC=np.array(['Documentary' in g for g in GEN]); RT=np.array(['Reality-TV' in L[i][2] or any(g['shortName']=='rly' for g in L[i][1]['content'].get('genres') or []) for i in I])
    ok=np.array([L[i][0] in dispo and bool(z.get('posterUrl')) and bool((z.get('backdrops') or [{}])[0].get('backdropUrl')) and bool(z.get('shortDescription')) for i,z in zip(I,c)])&~RT&((no>=5.6)|(vo<300)); kid=np.array([i in enfants for i in I])
    q=np.clip((no-5.5)/3,-.3,1)*np.clip(np.log10(vo+1)/5,.2,1); R=np.where(ok)[0]; VO=np.zeros((n,V,2),np.uint16); EK=E[R]; GK=GM[R]; kr=kid[R]
    for a in range(0,n,512):
        S=.50*E[a:a+512]@EK.T+.34*GM[a:a+512]@GK.T+.14*q[R][None]
        for t in range(S.shape[0]):
            k=a+t; s=S[t]+.10*(B[R]==B[k])-.10*np.clip(abs(an[R]-an[k])/30,0,1)+.05*(ty[R]==ty[k])-.35*(A[R]!=A[k])-.25*(DOC[R]!=DOC[k])
            for j,v in CR[k].items():
                if ok[j]: s[np.searchsorted(R,j)]+=min(v,.28)
            if ok[k]: s[np.searchsorted(R,k)]=-9
            if kid[k]: o=np.argpartition(-s,60)[:60]; o=o[np.argsort(-s[o])]; e=np.where(kr)[0]; e=e[np.argsort(-s[e])][:V]; o=np.array(list(dict.fromkeys([*e[:14],*o])))[:V]; o=o[np.argsort(-s[o])]      # titre pour enfants : assez de voisins sûrs pour le profil Kids
            else: o=np.argpartition(-s,V)[:V]; o=o[np.argsort(-s[o])]
            VO[k,:,0]=R[o]+1; VO[k,:,1]=np.clip(s[o]*1000,1,2000)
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
    construire(now,X,dispo,GI,enfants,animes)
if __name__=='__main__': main()
