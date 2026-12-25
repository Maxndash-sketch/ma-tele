"""Commentaires de classement (« Film le plus vu sur Netflix cette semaine »).
Sources : top 10 hebdomadaire officiel de Netflix pour la France, tops du jour de Catalogue FR, classement hebdomadaire JustWatch France."""
import csv,datetime as D,urllib.request
from commun import *
FIC='donnees/netflix-france.json'; TSV='https://www.netflix.com/tudum/top10/data/all-weeks-countries.tsv'; JW='https://apis.justwatch.com/graphql'
SOUS={'netflix':'Netflix','amazon prime video':'Prime Video','disney plus':'Disney+','hbo max':'HBO Max','apple tv':'Apple TV+','paramount plus':'Paramount+','canal+':'Canal+','tf1+':'TF1+','m6+':'M6+','france.tv':'france.tv','crunchyroll':'Crunchyroll'}
PETIT={'tf1+':2,'m6+':3,'france.tv':3,'crunchyroll':2}   # un n° 1 sur Netflix ou Prime Video pèse plus qu'un n° 1 sur ces services
CHERCHE='''query R($f:TitleFilter){popularTitles(country:"FR",first:8,filter:$f){edges{node{... on MovieOrShow{fr:content(country:"FR",language:"fr"){title originalTitle externalIds{imdbId tmdbId}} en:content(country:"US",language:"en"){title}}}}}}'''
CHART='''query C($t:StreamingChartObjectType!){streamingCharts(country:FR,first:100,filter:{category:WEEKLY_POPULARITY_SAME_CONTENT_TYPE,objectType:$t}){edges{streamingChartInfo{rank trend trendDifference} node{... on MovieOrShow{content(country:"FR",language:"fr"){externalIds{imdbId tmdbId}}}}}}}'''
def ids(e): return [str(v) for v in (e.get('imdbId'),e.get('tmdbId')) if v]
def gql(q,v):
    d=json.loads(http(JW,{'query':q,'variables':v}))
    if not d.get('data'): raise RuntimeError(str(d)[:200])
    return d['data']
def trouve(titre,ot):
    """Le fichier de Netflix donne des titres anglais sans identifiant : on les cherche parmi les titres présents sur Netflix en France."""
    n=norm(titre); proche=None
    for pk in({'packages':['nfx']},{}):
        for e in gql(CHERCHE,{'f':{'searchQuery':titre,'objectTypes':[ot],**pk}})['popularTitles']['edges']:
            x=e['node']; noms={norm(x['fr']['title']),norm(x['fr'].get('originalTitle')),norm((x.get('en') or {}).get('title'))}
            if n in noms: return ids(x['fr']['externalIds'])
            if pk and not proche and any(a and (a.endswith(' '+n) or n.endswith(' '+a) or a.startswith(n+' ') or n.startswith(a+' ')) and len(a)>5 for a in noms): proche=ids(x['fr']['externalIds'])
        if proche: return proche
    return None
def semaine_france():
    """Le fichier (33 Mo) est rangé par pays puis de la semaine la plus récente à la plus ancienne : on s'arrête dès que la France est lue."""
    L=[]
    with urllib.request.urlopen(urllib.request.Request(TSV,None,{'User-Agent':UA['User-Agent']}),timeout=90) as r:
        lignes=(l.decode('utf-8') for l in r)
        for x in csv.DictReader(lignes,delimiter='\t'):
            if x['country_iso2']=='FR' and (not L or x['week']==L[0]['week']): L.append(x)
            elif L: break
    if len(L)!=20: raise RuntimeError(f'format inattendu : {len(L)} lignes')
    return L
def netflix(jour):
    """Netflix publie le mardi le classement de la semaine finie le dimanche."""
    N=lire(FIC,{}); dim=jour-D.timedelta(days=(jour.weekday()+1)%7 or 7); dispo=dim if jour>=dim+D.timedelta(days=2) else dim-D.timedelta(days=7)
    if N.get('semaine','')>=dispo.isoformat(): return N
    L=semaine_france(); s=L[0]['week']
    if s==N.get('semaine'): return N
    out={'semaine':s,'movie':{},'series':{}}; rate=[]
    for r in sorted((r for r in L if r['week']==s),key=lambda r:int(r['weekly_rank'])):
        t,ot=('movie','MOVIE') if r['category']=='Films' else ('series','SHOW'); I=trouve(r['show_title'],ot)
        if not I: rate.append(r['show_title']); continue
        for i in I: out[t].setdefault(i,[int(r['weekly_rank']),int(r['cumulative_weeks_in_top_10'] or 1)])
    print('Netflix France, semaine du',s,':',len(out['movie']),len(out['series']),'identifiants ; non reconnus :',rate)
    if len(out['movie'])<8: return N or out      # reconnaissance ratée : on garde la semaine d'avant
    garder(FIC,out); return out
def charger(now,T,mixte=()):
    """Rend une fonction (type, identifiants) -> (texte court, phrase) ou None. Une source en panne est seulement ignorée."""
    jour=now.date(); C={'movie':{},'series':{}}; N={}
    try: N=netflix(jour)
    except Exception as e: print('Netflix hebdo indisponible',repr(e)[:150])
    if N and (jour-D.date.fromisoformat(N['semaine'])).days>15: N={}
    for t,ot in(('movie','MOVIE'),('series','SHOW')):
        try:
            for e in gql(CHART,{'t':ot})['streamingCharts']['edges']:
                i=e['streamingChartInfo']
                for k in ids(e['node']['content']['externalIds']): C[t][k]=(i['rank'],i['trendDifference'] or 0)
        except Exception as e: print('classement JustWatch indisponible',t,repr(e)[:150])
    def note(t,I):
        I=[str(i).removeprefix('tmdb:') for i in I if i]; nom,des=('Film','des films') if t=='movie' else ('Série','des séries')
        n=next((N[t][i] for i in I if i in N.get(t,{})),None)
        if n:
            duree=f" · {n[1]} semaines dans le top 10" if n[1]>=3 else ''
            return (f"N° {n[0]} de la semaine · Netflix",(f"🏆 {nom} la plus vue sur Netflix cette semaine" if t!='movie' else "🏆 Film le plus vu sur Netflix cette semaine")+duree if n[0]==1 else f"🏆 N° {n[0]} {des} sur Netflix cette semaine"+duree,n[0])
        p=sorted((r+1+PETIT.get(p,0),r+1,SOUS[p],'' if (t,p) in mixte else des+' ') for p,l in T.get(t,{}).items() if p!='netflix' for i,r in l.items() if i in I and r<10)
        c=next((C[t][i] for i in I if i in C[t]),None)
        if c and c[0]<=3 and not(p and p[0][0]==1): return (f"N° {c[0]} en France",f"🔥 N° {c[0]} {des} en streaming en France cette semaine",c[0])
        if p: f,r,s,quoi=p[0]; return (f"N° {r} · {s}",f"🏆 N° {r} {quoi}sur {s} en ce moment",f)
        if c and c[0]<=10: return (f"N° {c[0]} en France",f"🔥 N° {c[0]} {des} en streaming en France cette semaine",c[0])
        if c and c[1]>=20: return ("En forte hausse","📈 En forte hausse en France cette semaine"+(f" : + {c[1]} places" if c[1]<100 else ''),50)
        return None
    note.netflix=N.get('semaine'); return note
