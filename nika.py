"""Accueil Nika : animés dont un épisode vient de sortir, isekai d'abord. Un gros titre sans nouvel épisode n'apparaît pas.
Sources : AniList (calendrier, genres), Fribb/anime-lists (identifiants), Catalogue FR (titres et affiches en français)."""
import collections,datetime as D,re,time,json,urllib.parse
from commun import *
import animes,gouts
AL='https://graphql.anilist.co'; FR='https://cataloguefr.pages.dev/eyJuIjoiRmljaGVzIEZSIiwiciI6W10sImQiOjAsImMiOltdLCJzdiI6MSwic2ciOjEsInR2IjoyfQ/meta/'
CH='id title{romaji english} format status episodes nextAiringEpisode{episode} startDate{year month day} popularity averageScore isAdult countryOfOrigin genres tags{name rank}'
GROS=60000
SAGAS=re.compile(r'dragon ball|one piece|naruto|boruto|bleach|demon slayer|kimetsu|titans|shingeki|tokyo revengers|hero academia|jujutsu|hunter x|ranma|gintama|fairy tail|one.punch|chainsaw|frieren|spy.x.family|solo leveling|sword art|re:zero|slime|mushoku|overlord|konosuba|shield hero|blue lock|haikyu|dr\.? ?stone|vinland|black clover|dandadan|kaiju|oshi no ko|apothecary|kusuriya',re.I)
SANS=re.compile(r'shin.?chan|doraemon|sazae|maruko|precure|beyblade',re.I)     # séries fleuves pour enfants
MOIS=['janv.','févr.','mars','avr.','mai','juin','juil.','août','sept.','oct.','nov.','déc.']
def titres(m): return ' '.join(v for v in m['title'].values() if v)
def gros_titre(m): return m['popularity']>=GROS or bool(SAGAS.search(titres(m)))
JOUR=['lun.','mar.','mer.','jeu.','ven.','sam.','dim.']
def al(q,v):
    d=json.loads(http(AL,{'query':q,'variables':v},essais=4)); time.sleep(1.1)
    if not d.get('data'): raise RuntimeError(str(d)[:200])
    return d['data']['Page']
def tag(m,n,r): return any(t['name']==n and (t['rank'] or 0)>=r for t in m['tags'])
def isekai(m): return tag(m,'Isekai',80) or ('Fantasy' in m['genres'] and (tag(m,'Isekai',50) or tag(m,'Reincarnation',80)))
def sorties(now,jours):
    b=int(now.timestamp()); L=[]
    for p in range(1,12):
        d=al('query($p:Int,$a:Int,$b:Int){Page(page:$p,perPage:50){pageInfo{hasNextPage} airingSchedules(airingAt_greater:$a,airingAt_lesser:$b,sort:TIME_DESC){airingAt episode media{'+CH+'}}}}',{'p':p,'a':b-jours*86400,'b':b}); L+=d['airingSchedules']
        if not d['pageInfo']['hasNextPage']: break
    S={}
    for e in L:
        m=e['media']
        if m['isAdult'] or m['id'] in S: continue          # trié du plus récent au plus ancien : on garde le dernier épisode
        S[m['id']]=dict(m,quand=e['airingAt'],ep=e['episode'])
    return list(S.values())
def recents(now,jours=300,pages=6):
    a=now-D.timedelta(days=jours); L=[]
    for p in range(1,pages+1):
        d=al('query($p:Int,$a:FuzzyDateInt,$b:FuzzyDateInt){Page(page:$p,perPage:50){pageInfo{hasNextPage} media(type:ANIME,isAdult:false,startDate_greater:$a,startDate_lesser:$b,format_in:[TV,ONA],sort:POPULARITY_DESC){'+CH+'}}}',{'p':p,'a':int(a.strftime('%Y%m%d')),'b':int(now.strftime('%Y%m%d'))+1}); L+=d['media']
        if not d['pageInfo']['hasNextPage']: break
    return L
def correspondances():
    M={}
    for x in gouts.brut():
        if not x.get('anilist_id'): continue
        i=x.get('imdb_id'); i=i[0] if isinstance(i,list) and i else i if isinstance(i,str) else None
        t=x.get('themoviedb_id'); t=t.get('tv') if isinstance(t,dict) else None; t=t[0] if isinstance(t,list) and t else t
        if i or t: M[x['anilist_id']]=i or f'tmdb:{t}'
    return M
def quand(t,now):
    a=D.datetime.fromtimestamp(t,now.tzinfo); j=(now.date()-a.date()).days
    return "aujourd'hui" if j<=0 else 'hier' if j==1 else f'{JOUR[a.weekday()]} {a.day}'
FK='https://streamio.fankai.fr/catalog/anime/fankai_catalog.json'; FKM='https://metadata.fankai.fr/series'
def leger(u,l): return f"https://wsrv.nl/?url={urllib.parse.quote(u,safe='')}&w={l}&output=webp&q=75" if u else ''
def fankai(w,now,cache):
    """Ligne « Fankai » : les mêmes identifiants (fk:N) que l'addon FKStream, qui garde la fiche et la lecture, mais des images cent fois plus légères, redimensionnées par wsrv.nl.
    La dernière série complétée d'abord. Si Fankai est en panne, la ligne en ligne est gardée."""
    P='nika/catalog/anime/fankai.json'      # les originaux pèsent 2 à 6 Mo : la télé n'arrive pas à les afficher
    try:
        L=json.loads(http(FK,t=40,essais=3))['metas']; F=cache.setdefault('_fankai',{}); auj=now.date().isoformat()
        try: S={f"fk:{x['id']}":x for x in json.loads(http(FKM,t=40,essais=2))}
        except Exception as e: print('fankai : dates gardées',repr(e)[:80]); S={}
        for i,x in S.items():                             # date du dernier épisode publié : relue seulement si la série a bougé
            if x['last_update']==(F.get(i) or [0])[0] or not any(m['id']==i for m in L): continue
            try: z=[y['statistics'] for y in json.loads(http(f'{FKM}/{i[3:]}/seasons',t=20,essais=1))['seasons']]; F[i]=[x['last_update'],max((y['last_aired'] for y in z if (y.get('last_aired') or '9')<=auj),default=''),sum(y.get('episode_count') or 0 for y in z)]
            except Exception as e: print('fankai',i,repr(e)[:80])
        out=[]
        for m in L:
            if not str(m.get('id')).startswith('fk:') or not m.get('poster') or not m.get('name'): continue
            _,der,n=F.get(m['id']) or (0,'',0); d=re.sub(r'\s+',' ',m.get('description') or '').strip(); d=d if len(d)<=300 else d[:300].rsplit(' ',1)[0].rstrip(',;:. ')+'…'; f=(S.get(m['id'],{}).get('images') or {}).get('fanart') or m['poster'].replace('/image/poster','/image/fanart')
            if der: d=f"🆕 Dernier ajout : {int(der[8:10])} {MOIS[int(der[5:7])-1]} {der[:4]}"+(f' · {n} épisodes' if n>1 else '')+'\n'+d
            x={'id':m['id'],'type':'anime','name':m['name'],'poster':leger(m['poster'],342),'posterShape':'poster','background':leger(f,1280),'releaseInfo':str(m.get('releaseInfo') or ''),'genres':(m.get('genres') or [])[:4],'description':d}
            if m.get('logo'): x['logo']=leger(m['logo'],400)
            if m.get('imdbRating'): x['imdbRating']=str(m['imdbRating'])
            out.append((der,x))
        if len(out)<10: raise RuntimeError(f'{len(out)} titres seulement')
        out.sort(key=lambda z:z[0],reverse=True); w(P,{'metas':[x for _,x in out]}); print('fankai :',len(out),'|',' ; '.join(f"{x['name']} [{d}]" for d,x in out[:8])); return len(out)
    except Exception as e:
        print('PANNE fankai : ligne en ligne gardée',repr(e)[:120])
        try: x=json.loads(http(SITE+P,essais=2)); w(P,x); return len(x['metas'])
        except Exception: w(P,{'metas':[]}); return 0
def run(w,now,cache):
    C=cache.setdefault('_nika',{}); fk=fankai(w,now,cache); rech=animes.run(w,now,C); M=correspondances(); S=sorties(now,8)
    if sum(m['popularity']>=8000 for m in S)<20: S=sorties(now,15)   # pause de fin d'année : on remonte un peu plus loin
    R=recents(now); auj=now.date().isoformat()
    def fr(i,frais,lire=True):
        """Fiche française ; relue chaque nuit pour les séries en cours, tous les 20 jours sinon."""
        c=C.get(i)
        if c and 'v' in c and (c['le']==auj or (not frais and (now.date()-D.date.fromisoformat(c['le'])).days<20)): return c
        if not lire: return c if c and 'v' in c else None
        try:
            x=json.loads(http(FR+f'series/{i}.json',t=40,essais=2))['meta']
            v=[z for z in x.get('videos') or [] if (z.get('season') or 0)>0 and (z.get('released') or '9')[:10]<=auj]
            c={'le':auj,'n':x['name'],'p':(x.get('poster') or '').replace('/w500/','/w342/'),'b':(x.get('background') or '').replace('/w1920/','/w1280/').replace('/original/','/w1280/'),'d':re.sub(r'^📺[^\n]*\n','',x.get('description') or '').strip()[:400],'v':[[z['released'][:10],z['season'],z.get('episode')] for z in sorted(v,key=lambda z:(z['season'],z.get('episode') or 0))[-8:]],'tot':len(v),'id':x.get('imdb_id') or i,'note':x.get('imdbRating')}
            C[i]=c; time.sleep(.15); return dict(c,_neuf=1)
        except Exception as e: print('fiche',i,e); return c
        return c
    def carte(m,ep=None,g=False):
        i=M.get(m['id'])
        if not i: return None
        c=fr(i,bool(ep))
        if not c or not c['p']: return None
        nom=c['n'] if not re.search(r'[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]',c['n']) else m['title']['english'] or m['title']['romaji']
        x={'id':c['id'],'type':'series','name':nom,'poster':c['p'],'description':c['d'],'genres':(['Isekai'] if isekai(m) else [])+m['genres'][:2]}
        if c['b']: x['background']=c['b']
        if c.get('note'): x['imdbRating']=str(c['note'])
        if ep:
            lim=(D.datetime.fromtimestamp(m['quand'],now.tzinfo)+D.timedelta(days=1)).date().isoformat(); d=[z for z in c['v'] if z[0]<=lim]
            num=f"S{d[-1][1]} É{d[-1][2]}" if d and d[-1][1]>1 else f"Ép. {ep}"
            x['releaseInfo']=f"{num} · {quand(m['quand'],now)}"; fin=' · dernier épisode de la saison' if m['episodes'] and ep>=m['episodes'] else ''
            x['description']=f"🆕 {num} sorti {quand(m['quand'],now)}{fin}\n"+x['description']
        else:
            a=m['startDate']; x['releaseInfo']=f"{MOIS[(a['month'] or 1)-1]} {a['year']}"+(f" · {m['episodes']} ép." if m['episodes'] else '')
        return x
    vus=set()
    def ligne(L,n,ep=True):
        out=[]
        for m in L:
            x=carte(m,m['ep'] if ep else None)
            if x and x['id'] not in vus: vus.add(x['id']); out.append(x)
            if len(out)>=n: break
        return out
    court=lambda m:m['format']=='TV_SHORT' and m['popularity']<20000
    S=[m for m in S if not court(m) and m['format']!='MOVIE' and not SANS.search(titres(m))]; S.sort(key=lambda m:(-(m['quand']//86400),-m['popularity']))
    isk=ligne([m for m in S if isekai(m) and m['popularity']>=2500],30)
    gros=ligne([m for m in S if gros_titre(m)],25)
    reste=ligne([m for m in S if m['popularity']>=8000],40)
    enc={m['id'] for m in S}
    gros_ancien=lambda m:gros_titre(m) and ((C.get(M.get(m['id'])) or fr(M.get(m['id']),False) or {}).get('v') or [[0,1]])[-1][1]>1   # suite d'une série connue, terminée : on ne la montre plus
    isr=ligne([m for m in sorted(R,key=lambda m:-((m['startDate']['year'] or 0)*400+(m['startDate']['month'] or 0)*32+(m['startDate']['day'] or 0))) if isekai(m) and m['id'] not in enc and M.get(m['id']) and m['popularity']>=9000 and not gros_ancien(m)],24,False)
    cats={'isekai-episodes':('Isekai · nouveaux épisodes',isk),'gros-titres':('Les gros titres avec un nouvel épisode',gros),'episodes':('Autres nouveaux épisodes',reste),'isekai-recents':('Isekai récents à rattraper',isr)}
    # genres : ce qui a commencé il y a moins de deux ans et n'est pas déjà dans une ligne
    T={}; 
    try: R2=recents(now,720,10)      # les cases remontent à deux ans : ce qui est déjà dans une ligne n'y revient pas
    except Exception as e: print('genres : dix mois seulement',repr(e)[:100]); R2=[]
    try: R3=[m for m in recents(now,3900,40) if m['popularity']>=22000]      # et, pour remplir les cases, les plus suivis des dix dernières années
    except Exception as e: print('genres : deux ans seulement',repr(e)[:100]); R3=[]
    for m in S+R+R2+R3: T.setdefault(m['id'],m)
    P=sorted((m for m in T.values() if m['popularity']>=3500 and not court(m) and not SANS.search(titres(m)) and (m.get('ep') or not (gros_titre(m) and M.get(m['id']) and gros_ancien(m)))),key=lambda m:(-(m.get('quand') or 0)//86400,-(m['startDate']['year'] or 0)*12-(m['startDate']['month'] or 0),-m['popularity']))
    G={'action':lambda m:'Action' in m['genres'],'aventure':lambda m:'Adventure' in m['genres'],'comedie':lambda m:'Comedy' in m['genres'],'drame':lambda m:'Drama' in m['genres'],'fantastique':lambda m:'Fantasy' in m['genres'],'romance':lambda m:'Romance' in m['genres'],'horreur':lambda m:'Horror' in m['genres'] or 'Thriller' in m['genres'],'tranche-de-vie':lambda m:'Slice of Life' in m['genres'],'mecha':lambda m:'Mecha' in m['genres'] or 'Sci-Fi' in m['genres'],'shounen':lambda m:tag(m,'Shounen',50),'seinen':lambda m:tag(m,'Seinen',50),'shoujo':lambda m:tag(m,'Shoujo',50) or tag(m,'Josei',50)}
    G={'isekai':isekai,**G}
    # chaque animé dans une seule case : isekai d'abord, puis la moins remplie de ses cases (les animés qui ont le moins de choix passent en premier)
    X={}; dv=set(); t0=time.time()
    for m in P:
        if time.time()-t0>480 and M.get(m['id']) not in C: continue      # huit minutes de lecture au plus : les fiches restantes viendront aux calculs suivants
        x=carte(m,m.get('ep'))
        if x and x['id'] not in dv and x['id'] not in vus: dv.add(x['id']); X[m['id']]=(m,x)
    choix={i:[k for k,f in G.items() if f(m)] for i,(m,_) in X.items()}; N={k:0 for k in G}; ou={}
    for i in X:
        if 'isekai' in choix[i] and N['isekai']<60: ou[i]='isekai'; N['isekai']+=1
    for i in sorted(X,key=lambda i:len(choix[i])):
        o=[k for k in choix[i] if k!='isekai']
        if i not in ou and o: ou[i]=min(o,key=lambda k:N[k]); N[ou[i]]+=1
    toutes={k:l for k,(_,l) in cats.items()}
    for k in G:
        L=[x for i,(m,x) in X.items() if ou.get(i)==k][:60]
        w(f'nika/catalog/series/genre-{k}.json',{'metas':L}); cats['genre-'+k]=(k,None); toutes['genre-'+k]=L; print('genre',k,len(L))
    if len(isk)<4 or len(reste)<6: raise RuntimeError('Nika trop maigre')
    # cases « Pour toi » et « Déjà vus » de la collection : version neutre ici, la vraie vient du serveur privé (nika-perso)
    for k,n,l in(('pour-toi','Pour toi',isr),('deja-vus','Déjà vus',[])): w(f'nika/catalog/series/{k}.json',{'metas':l}); cats[k]=(n,None)
    for k,(n,l) in cats.items():
        if l is not None: w(f'nika/catalog/series/{k}.json',{'metas':l}); print('\n## nika',n,len(l),'|',' ; '.join(f"{x['name']} [{x['releaseInfo']}]" for x in l))
    w('nika/listes.bin',gouts.paquet({k:[(x['id'],x) for x in l] for k,l in toutes.items()}))      # les mêmes listes en un seul fichier, pour le serveur privé
    w('nika/manifest.json',{'id':'fr.maxndash.nika','version':'1.0.0','name':'Accueil Nika','description':"Animés dont un épisode vient de sortir, isekai d'abord.",'resources':['catalog'],'types':['series'],'idPrefixes':['tt','tmdb:'],
      'catalogs':[{'type':'series','id':k,'name':'Genre : '+n if k.startswith('genre-') else n,'showInHome':l is not None} for k,(n,l) in cats.items()]})
    try: base=gouts.run(w,now,cache,M,S+R,fr)
    except Exception as e:      # la base de ressemblances manque : on garde celle en ligne
        print('PANNE gouts',repr(e)[:200]); base=None
        for f in('gouts.bin','gouts.json','fiches.json','fiches.bin','alias.json'):
            try: x=http(SITE+'nika/'+f,essais=2); w('nika/'+f,x)
            except Exception: pass
    return {'recherche':rech,'fankai':fk,'gouts':base,'isekai':len(isk),'gros':len(gros),'autres':len(reste),'isekai_annee':len(isr)}
