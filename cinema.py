"""Case « Ciné à la maison » : films passés au cinéma que l'on peut déjà voir chez soi en France, en location, à l'achat ou dans un abonnement.
Source : offres légales de JustWatch France. Une simple précommande ne compte pas : il faut plusieurs boutiques, et un film déjà disponible."""
import datetime as D,math
from commun import *
import nouveautes
from nouveautes import gql,jour,local
MOISMAX=15; BOUTIQUES=4; VEUT=60      # sorti depuis quinze mois au plus, vendu ou loué par quatre services au moins
Q=('query C($f:TitleFilter,$a:String){popularTitles(country:FR,first:100,after:$a,filter:$f,sortBy:POPULAR){pageInfo{endCursor hasNextPage} edges{node{... on Movie{objectId objectType '+nouveautes.C.replace('"FR"','FR').replace('originalReleaseYear','originalReleaseYear originalReleaseDate',1)
   +' offers(country:FR,platform:WEB){monetizationType dateCreated availableFromTime availableTo retailPrice(language:"fr") package{shortName clearName}}}}}}}')
def lire_films(types,annee,pages):
    L=[]; a=None
    for _ in range(pages):
        p=gql(Q,{'a':a,'f':{'objectTypes':['MOVIE'],'monetizationTypes':types,'releaseYear':{'min':annee}}})['popularTitles']; L+=[e['node'] for e in p['edges'] if e['node'].get('objectId')]; a=p['pageInfo']['endCursor']
        if not p['pageInfo']['hasNextPage']: break
    return L
def arrivee(x,sortie,now,abonnement=()):
    """Jour où le film est devenu visible chez soi : la troisième boutique qui l'ouvre. Les deux premières ne sont souvent que des précommandes. None s'il n'est pas encore disponible."""
    B={}; S=[local(o['availableFromTime']) if o.get('availableFromTime') else jour(o['dateCreated']) for o in x['offers'] if abonnement and o['monetizationType'] in('FLATRATE','FREE','ADS') and (o.get('availableFromTime') or o.get('dateCreated'))]; S=[d for d in S if sortie<=d<=now.date()]
    for o in x['offers']:
        if o['monetizationType'] not in('RENT','BUY'): continue
        de=local(o['availableFromTime']) if o.get('availableFromTime') else None
        if de and de>now.date(): continue
        d=de if de and (de-sortie).days>=30 else jour(o['dateCreated']) if o.get('dateCreated') else now.date()      # certaines boutiques donnent la date de sortie en salle
        if (d-sortie).days<30: d=None                                                                          # fiche ouverte dès la sortie en salle : précommande
        p=o['package']['shortName']; B[p]=min(filter(None,(B.get(p),d)),default=None)
    if len(B)<BOUTIQUES: return (min(S) if S else sortie) if abonnement else None
    J=sorted(d for d in B.values() if d); return J[min(2,len(J)-1)] if J else None
def prix(x):
    P=[float(m[1].replace(',','.')) for o in x['offers'] if o['monetizationType']=='RENT' and (m:=re.search(r'(\d+(?:[.,]\d+)?)',(o.get('retailPrice') or '').replace('\xa0',' ')))]
    return f'{min(P):.2f}'.replace('.',',')+' €' if P else ''
def en_salle(x,vus,k):
    """Vraiment passé au cinéma : vu dans les séances françaises, ou assez connu pour ne pas être un film sorti directement en vidéo."""
    s=x['content'].get('scoring') or {}; v=s.get('imdbVotes') or 0; fr='FR' in (x['content'].get('productionCountries') or [])
    return k in vus or v>=(250 if fr else 15000)
def fiche(g,plats,NOM,meta,now,note):
    m=meta(g['x'],'movie')
    if not m: return None
    d=g['de']; an=m['releaseInfo']; pl=plats(g['x']); p=prix(g['x']); m0=nouveautes.MOIS[d.month-1]; m['releaseInfo']=f'{an} · chez toi depuis {m0}'
    m['description']=f"🏠 À voir chez soi depuis {nouveautes.LONG[d.month-1]} {d.year}"+(' · encore au cinéma' if g['salle'] else '')+'\n📺 '+('Compris dans '+' · '.join(NOM[q] for q in pl[:3]) if pl else 'En location'+(f' dès {p}' if p else '')+' ou à l’achat' if any(o['monetizationType']=='RENT' for o in g['x']['offers']) else 'À l’achat, pas encore en location')+'\n'+m['description'].lstrip('\n')
    i=g['x']['content']['externalIds']; c=note('movie',[i.get('imdbId'),i.get('tmdbId')])
    if c: m['description']=c[1]+'\n'+m['description']; m['releaseInfo']=f'{c[0]} · {an}'
    return m
def run(now,cache,plats,NOM,meta,note=lambda *a:None):
    """Rend ({liste: titres}, {liste: nom}) : les plus regardés, puis les derniers arrivés."""
    auj=now.date(); an=(auj-D.timedelta(days=30*MOISMAX)).year; vus=cache.setdefault('cinema_vus',{}); dates=cache.setdefault('cinema_dates',{}); cle=lambda x:str(x['objectId'])
    for x in lire_films(['CINEMA'],an,4): vus[cle(x)]=auj.isoformat()
    for k in [k for k,v in vus.items() if (auj-jour(v)).days>800]: del vus[k]
    G=[]; pre=[]
    for r,x in enumerate(lire_films(['RENT','BUY'],an,4)):
        c=x['content']; s=c.get('originalReleaseDate'); n=(c.get('scoring') or {}).get('imdbScore'); fr='FR' in (c.get('productionCountries') or []); g={z['shortName'] for z in c.get('genres') or []}
        if not s or not c.get('posterUrl') or not c.get('shortDescription') or g&{'doc','rly','spt'} or not en_salle(x,vus,cle(x)) or (n and n<(4.5 if fr else 5.2)): continue
        s=jour(s)
        if not 0<=(auj-s).days<=30.5*MOISMAX: continue
        d=arrivee(x,s,now,plats(x))
        if not d: pre.append(c['title']); continue
        k=cle(x); d=min(d,jour(dates[k])) if k in dates else d; dates[k]=d.isoformat()      # la source rafraîchit parfois ses dates : on garde la première
        G.append({'x':x,'r':r,'n':n,'de':d,'salle':any(o['monetizationType']=='CINEMA' for o in x['offers'])})
    for k in [k for k,v in dates.items() if (auj-jour(v)).days>800]: del dates[k]
    G.sort(key=lambda g:-math.exp(-(auj-g['de']).days/300)*(.8 if (g['n'] or 6)<5.5 else 1)/(g['r']+20)); G=G[:VEUT]; f=lambda L:[m for g in L if (m:=fiche(g,plats,NOM,meta,now,note))]
    if len(G)<15: raise RuntimeError(f'{len(G)} films seulement')
    print('ciné à la maison :',len(G),'films ; pas encore visibles :',pre[:30])
    N=sorted(G,key=lambda g:(-g['de'].toordinal(),g['r'])); M=[]      # une seule liste : un film très regardé, un film tout juste arrivé, et ainsi de suite (la télé nomme tous les onglets « Films »)
    for a,b in zip(G,N):
        for g in(a,b):
            if g not in M: M.append(g)
    return {'movie/cine-maison':f(M),'movie/cine-maison-recents':f(N[:40])},{'movie/cine-maison':'Les plus regardés','movie/cine-maison-recents':'Derniers arrivés'}
