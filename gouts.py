"""Base de ressemblances entre animés (publique, sans aucune donnée personnelle).
Elle sert au petit serveur « nika-perso » : lui seul connaît l'historique, et il compare avec cette base.
Sources : AniList (genres, thèmes, recommandations des spectateurs), Fribb/anime-lists (identifiants), Catalogue FR (fiches)."""
import array,collections,datetime as D,json,math,re,struct,sys,time
from commun import *
AL='https://graphql.anilist.co'
CH='id title{romaji english} format status episodes nextAiringEpisode{episode} startDate{year month} popularity averageScore isAdult genres tags{name rank} recommendations(sort:RATING_DESC,perPage:8){nodes{rating mediaRecommendation{id}}}'
FORMATS=('TV','ONA','TV_SHORT')
def al(q,v):
    d=json.loads(http(AL,{'query':q,'variables':v},essais=5)); time.sleep(2.1)
    if not d.get('data'): raise RuntimeError(str(d)[:200])
    return d['data']['Page']['media']
def construire(M,pages=60):
    """Les 3 000 séries et films d'animation japonais les plus suivis, regroupés par identifiant Nuvio (toutes les saisons ensemble)."""
    L=[]
    for p in range(1,pages+1):
        L+=al('query($p:Int){Page(page:$p,perPage:50){media(type:ANIME,isAdult:false,format_in:[TV,ONA,TV_SHORT],sort:POPULARITY_DESC){'+CH+'}}}',{'p':p})
    return regrouper(L,M)
def regrouper(L,M):
    G=collections.defaultdict(list); vus=set()
    for m in L:
        if m['id'] in M and m['id'] not in vus: vus.add(m['id']); G[M[m['id']]].append(m)
    E={}
    for i,S in G.items():
        f=collections.Counter(); r=collections.Counter()
        for m in S:
            for g in m['genres']: f[g]=max(f[g],100)
            for t in m['tags']:
                if (t['rank'] or 0)>=40: f['#'+t['name']]=max(f['#'+t['name']],t['rank'])
            for x in (m.get('recommendations') or {}).get('nodes') or []:
                j=M.get((x.get('mediaRecommendation') or {}).get('id'))
                if j and j!=i and (x['rating'] or 0)>=3: r[j]=max(r[j],x['rating'])
        d=[(m['startDate']['year'] or 0)*100+(m['startDate']['month'] or 1) for m in S if m['status']!='NOT_YET_RELEASED']; ref=max(S,key=lambda m:m['popularity'])
        sortis=sum((m['nextAiringEpisode']['episode']-1) if m.get('nextAiringEpisode') else (m['episodes'] or 0) for m in S if m['status']!='NOT_YET_RELEASED')
        E[i]={'t':ref['title']['english'] or ref['title']['romaji'],'y':min((x for x in d if x>1000),default=0),'z':max(d,default=0),'p':ref['popularity'],'s':ref['averageScore'] or 0,'n':sortis,'fini':all(m['status'] in('FINISHED','CANCELLED','NOT_YET_RELEASED') for m in S),'f':dict(f),'r':dict(r.most_common(8))}
    return E
def paquet(D):
    """{nom:[(identifiant,objet)]} -> un seul fichier que nika-perso.js recopie sans le décoder : entête {nom:[début,id,taille,id,taille…]}, puis les objets."""
    E={}; C=[]; n=0
    for k,L in D.items():
        E[k]=[n]
        for i,o in L: C.append(json.dumps(o,ensure_ascii=False,separators=(',',':')).encode()); E[k]+=[i,len(C[-1])]; n+=len(C[-1])
    e=json.dumps(E,separators=(',',':')).encode(); e+=b' '*((len(e)+n)%2); return struct.pack('<I',len(e))+e+b''.join(C)      # taille totale paire
def run(w,now,cache,M,recents,fr):
    """`recents` : séries en cours ou récentes déjà lues par nika.py ; `fr(id)` rend la fiche française (gardée en mémoire)."""
    B=cache.get('_gouts') or {}; auj=now.date()
    if not B.get('e') or (auj-D.date.fromisoformat(B['maj'])).days>=6:
        try: B=cache['_gouts']={'maj':auj.isoformat(),'e':construire(M)}
        except Exception as e:
            print('gouts : base gardée telle quelle',repr(e)[:120])
            if not B.get('e'): raise
    E=dict(B['e'])
    for i,x in regrouper(recents,M).items():       # chaque jour : les nouveautés et le nombre d'épisodes sortis
        a=E.get(i)
        if a: a=E[i]=dict(a); a['z']=max(a['z'],x['z']); a['fini']=a['fini'] and x['fini']; a['f']=a['f']|x['f']; a['p']=max(a['p'],x['p'])
        else: E[i]=x
    I=sorted(E,key=lambda i:-E[i]['p'])
    df=collections.Counter(k for x in E.values() for k in x['f']); V=[k for k,n in df.items() if 12<=n<=len(E)*.75]; pos={k:n for n,k in enumerate(V)}; idf=[round(math.log(len(E)/df[k]),2) for k in V]
    # fiches montrables : récentes et assez suivies, ou très suivies ; au plus 260 nouvelles fiches lues par calcul
    an=auj.year*100+auj.month; P=[i for i in I if E[i]['z'] and E[i]['z']<=an and ((E[i]['z']>=an-500 and E[i]['p']>=9000) or E[i]['p']>=130000)][:900]
    lues=0; F={}; ratees=cache.setdefault('_ratees',{})
    for i in P:
        c=fr(i,False,lire=lues<260)
        if c is None: continue
        if c.pop('_neuf',None): lues+=1
        if not c.get('p') or not c.get('n'): continue
        n=c['n'] if not re.search(r'[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]',c['n']) else E[i]['t']; d=c.get('d') or ''; d=d if len(d)<=230 else d[:230].rsplit(' ',1)[0].rstrip(',;:. ')+'…'
        F[i]=[n,c['p'].replace('https://image.tmdb.org/t/p/','~'),(c.get('b') or '').replace('https://image.tmdb.org/t/p/','~'),d,c.get('note') or '']
        if c.get('v'): E[i]=dict(E[i],der=c['v'][-1][1:3],tot=c.get('tot'))
    for i in I:                                      # dernier épisode sorti, pour savoir si une série est à jour
        if E[i].get('der'): continue
        essai=lues<220 and (auj-D.date.fromisoformat(ratees.get(i,'2000-01-01'))).days>=20; c=fr(i,False,lire=essai)
        if essai and (c is None or c.pop('_neuf',None)):
            lues+=1
            if not c or not c.get('v'): ratees[i]=auj.isoformat()
        if c and c.get('v'): E[i]=dict(E[i],der=c['v'][-1][1:3],tot=c.get('tot'))
    # base compacte : 60 nombres de 16 bits par animé (le serveur gratuit a peu de temps de calcul, il lit ce tableau sans rien décoder)
    rang={i:n for n,i in enumerate(I)}; mois=lambda z:(z//100-1950)*12+z%100 if z else 0; T=array.array('H')
    for i in I:
        x=E[i]; f=[(pos[k],v*idf[pos[k]]) for k,v in sorted(x['f'].items(),key=lambda z:-z[1])[:18] if k in pos]; nf=math.sqrt(sum(v*v for _,v in f)) or 1; m=max(x['r'].values(),default=1)
        r=[(rang[j],max(1,round(9*math.sqrt(v/m)))) for j,v in x['r'].items() if j in rang]; der=x.get('der') or [0,0]
        t=[mois(x['y']),mois(x['z']),x['s'],min(x.get('tot') or x['n'],65535),*der,int(x['fini']),int(i in F)]
        for L,n in((f,18),(r,8)): t+=[y for k,v in L for y in(k+1,round(1000*v/nf) if n==18 else v)]+[0]*(2*(n-len(L)))
        T.extend(t)
    if sys.byteorder!='little': T.byteswap()
    w('nika/gouts.bin',T.tobytes()); w('nika/gouts.json',{'maj':now.isoformat(timespec='minutes'),'v':[k.lstrip('#') for k in V],'i':I}); w('nika/fiches.json',F); w('nika/fiches.bin',paquet({'fiches':F.items()}))
    w('nika/alias.json',alias(rang)); print('gouts :',len(I),'animés,',len(V),'traits,',len(F),'fiches montrables,',lues,'nouvelles fiches')
    return {'animes':len(I),'fiches':len(F),'dernier_connu':sum(bool(x.get('der')) for x in E.values())}
BRUT=[]
def brut():
    """Fribb/anime-lists : les numéros de chaque animé chez AniList, IMDb, TMDB… Téléchargé une seule fois par calcul."""
    if not BRUT: BRUT.extend(json.loads(http('https://raw.githubusercontent.com/Fribb/anime-lists/master/anime-list-full.json',t=120)))
    return BRUT
def alias(rang):
    """Autres identifiants possibles dans l'historique (Kitsu, MyAnimeList, TMDB, TVDB) -> identifiant Nuvio."""
    A={}
    for x in BRUT:
        i=x.get('imdb_id'); i=i[0] if isinstance(i,list) and i else i if isinstance(i,str) else None
        t=x.get('themoviedb_id'); t=t.get('tv') if isinstance(t,dict) else None; t=t[0] if isinstance(t,list) and t else t
        i=i or (f'tmdb:{t}' if t else None)
        if i not in rang: continue
        for k,c in(('kitsu','kitsu_id'),('mal','mal_id'),('anilist','anilist_id'),('tvdb','tvdb_id')):
            if x.get(c): A.setdefault(f'{k}:{x[c]}',i)
        if t: A.setdefault(f'tmdb:{t}',i)
    return A
