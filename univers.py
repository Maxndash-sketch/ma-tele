"""Collection « univers » : dragons et royaumes, fantastique tout neuf, trash et gore, comédies horrifiques, comédies récentes et pépites. Les nouveautés passent devant.
Trois sources mêlées : titres choisis à la main (donnees/univers.txt), recommandations (titres proches selon JustWatch, sous-genres de Wikidata) et sorties récentes par genre.
Un titre n'est que dans une case. Il doit être visible en France : abonnement, gratuit, location ou achat. Le serveur classe ensuite chaque case selon les goûts du profil."""
import datetime as D,math,urllib.parse,urllib.request
from commun import *
import cinema,genres,nouveautes
from nouveautes import gql,jour
CASES={'royaumes':'Dragons et royaumes','fantastique':'Fantastique tout neuf','gore':'Trash et gore','rires':'Rire et trembler','comedies':'Comédies du moment','pepites':'Pépites'}; VEUT=80; OTE={'tt9253284','tt12042730'}      # Andor, Projet Dernière Chance : mal rangés par leurs genres
WIKI={'gore':('Q909586','Q853630','Q3641550'),'rires':('Q224700','Q108466999'),'royaumes':('Q130130466','Q1999690','Q326439','Q3332709','Q1727587','Q2625243')}      # splatter, slasher, body horror ; comédie horrifique ; épée et sorcellerie, fantasy épique
GRAINES={'royaumes':('ts222558','ts2','ts386460','ts57327','ts325752','ts36577','tm363803','tm852712'),'gore':('tm1189077','tm1350344','tm1484207','tm1465504','tm1633773','tm1150807','ts36885','tm1599882'),'rires':('tm88828','tm145203','tm96385','ts85167','tm473057','tm1536227','tm435901','ts53545')}
F='... on MovieOrShow{id objectId objectType '+nouveautes.C.replace('"FR"','FR').replace('originalReleaseYear','originalReleaseYear originalReleaseDate',1)+' offers(country:FR,platform:WEB){monetizationType dateCreated availableFromTime availableTo retailPrice(language:"fr") package{shortName clearName}}}'
Q='query U($f:TitleFilter,$a:String){popularTitles(country:FR,first:100,after:$a,filter:$f,sortBy:POPULAR){pageInfo{endCursor hasNextPage} edges{node{'+F+'}}}}'
PRES=OUEST|{'IS','PL','CZ','AR','MX','BR','CL','UY','ZA'}      # ailleurs : seulement l'horreur bien notée, pour ne pas remplir les cases de comédies romantiques asiatiques
PAYE=('FLATRATE','FREE','ADS','RENT','BUY')
def main_choix():
    """{case: [(IMDb, numéro JustWatch, phrase)]}"""
    S={}; k=''
    for z in open('donnees/univers.txt',encoding='utf-8'):
        z=z.strip()
        if z[:1]=='[': k=z[1:-1]
        elif z and z[0]!='#': a,_,ph=z.partition(' | '); i,j=a.split(' ',2)[:2]; S.setdefault(k,[]).append((i,j,ph))
    return S
def populaires(f,pages):
    a=None; L=[]
    for _ in range(pages):
        p=gql(Q,{'a':a,'f':{**f,'monetizationTypes':list(PAYE)}})['popularTitles']; L+=[e['node'] for e in p['edges'] if e['node'].get('id')]; a=p['pageInfo']['endCursor']
        if not p['pageInfo']['hasNextPage']: break
    return L
def fiches(ids):
    out={}
    for a in range(0,len(ids),40):
        d=gql('{'+' '.join(f'a{k}:node(id:"{i}"){{{F}}}' for k,i in enumerate(ids[a:a+40]))+'}',{}); out|={x['id']:x for x in d.values() if x and x.get('id')}
    return out
def proches(ids):
    """Recommandations de JustWatch autour de quelques titres : {numéro: [fiche, nombre de fois recommandé, meilleur rang]}"""
    out={}
    for a in range(0,len(ids),4):
        d=gql('{'+' '.join(f'a{k}:node(id:"{i}"){{... on MovieOrShow{{similarTitlesV2(country:FR){{edges{{node{{{F}}}}}}}}}}}' for k,i in enumerate(ids[a:a+4]))+'}',{})
        for v in d.values():
            for r,e in enumerate(((v or {}).get('similarTitlesV2') or {}).get('edges') or []):
                x=e['node']
                if x.get('id'): z=out.setdefault(x['id'],[x,0,99]); z[1]+=1; z[2]=min(z[2],r)
    return out
def sous_genres(cache,now):
    """{case: numéros IMDb} d'après Wikidata, relu une fois par semaine."""
    M=cache.setdefault('_wikidata',{'maj':'2000-01-01','g':{}})
    if (now.date()-D.date.fromisoformat(M['maj'])).days>=7:
        try:
            G={}
            for k,L in WIKI.items():
                q='SELECT DISTINCT ?i WHERE { VALUES ?g {'+' '.join('wd:'+x for x in L)+'} ?f wdt:P136 ?g; wdt:P345 ?i. }'
                b=urllib.request.urlopen(urllib.request.Request('https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(q),headers={'User-Agent':'ma-tele/1.0 (https://github.com/Maxndash-sketch/ma-tele)'}),timeout=90).read()
                G[k]=sorted({z['i']['value'] for z in json.loads(b)['results']['bindings'] if z['i']['value'].startswith('tt')}); time.sleep(1)
            if min(map(len,G.values()))>=20: cache['_wikidata']=M={'maj':now.date().isoformat(),'g':G}
        except Exception as e: print('Wikidata indisponible',repr(e)[:120])
    return {k:set(v) for k,v in M['g'].items()}
def prix(x):
    P=[float(m[1].replace(',','.')) for o in x['offers'] if o['monetizationType']=='RENT' and (m:=re.search(r'(\d+(?:[.,]\d+)?)',(o.get('retailPrice') or '').replace('\xa0',' ')))]; return f' dès {min(P):.2f} €'.replace('.',',') if P else ''
def ou(x,pl,NOM):
    if pl: return '📺 '+' · '.join(NOM[q] for q in pl[:3])
    T={o['monetizationType'] for o in x['offers']}; A=[o['package']['clearName'] for o in x['offers'] if o['monetizationType'] in('FLATRATE','FREE','ADS') and 'channel' not in o['package']['clearName'].lower()]
    return '📺 '+(' · '.join(dict.fromkeys(A[:2])) if A else 'En location'+prix(x) if 'RENT' in T else 'À l’achat')
def run(now,cache,plats,NOM,meta,note=lambda *a:None):
    an=now.year; auj=now.date(); M=main_choix(); X={}; pop={}
    def ajoute(L):
        for r,x in enumerate(L): X.setdefault(x['id'],x); pop[x['id']]=min(pop.get(x['id'],999),r)
    for g,ot,de,n in(('hrr','MOVIE',an-3,3),('hrr','MOVIE',1975,4),('hrr','SHOW',an-8,2),('fnt','MOVIE',an-2,2),('fnt','SHOW',an-3,2),('fnt','MOVIE',1980,3),('fnt','SHOW',2000,3),('cmy','MOVIE',an-1,3),('cmy','SHOW',an-1,2)):
        ajoute(populaires({'genres':[g],'objectTypes':[ot],'releaseYear':{'min':de}},n))
    FX=fiches([j for L in M.values() for _,j,_ in L]); [X.setdefault(k,x) for k,x in FX.items()]; R={k:proches(v) for k,v in GRAINES.items()}
    for v in R.values(): [X.setdefault(k,z[0]) for k,z in v.items()]
    W=sous_genres(cache,now); imdb=lambda x:x['content']['externalIds'].get('imdbId'); IG=genres.imdb([i for i in map(imdb,X.values()) if i],cache,now); JG={'hrr':'Horror','fnt':'Fantasy','cmy':'Comedy','ani':'Animation','fml':'Family','doc':'Documentary','rly':'Reality-TV','hst':'History','act':'Action','scf':'Sci-Fi','war':'War'}
    def genre(x): s=(IG.get(imdb(x)) or ['',''])[1]; return set(s.split(',')) if s else {JG[z['shortName']] for z in x['content'].get('genres') or [] if z['shortName'] in JG}
    T={k:[] for k in CASES}; choix={j:(k,ph,r) for k,L in M.items() for r,(_,j,ph) in enumerate(L)}; anime=lambda x:est_anime(imdb(x),x['content'])
    for j,x in X.items():
        c=x['content']; o=[z for z in x.get('offers') or [] if z['monetizationType'] in PAYE]; a=c.get('originalReleaseYear') or 0; s=c.get('scoring') or {}; n=s.get('imdbScore') or 0; v=s.get('imdbVotes') or 0; g=genre(x); i=imdb(x); film=x['objectType']=='MOVIE'; lieux=set(c.get('productionCountries') or []); d=c.get('originalReleaseDate')
        if not o or not c.get('posterUrl') or not c.get('shortDescription') or not (c.get('backdrops') or [{}])[0].get('backdropUrl') or a>an or i in OTE or g&{'Documentary','Reality-TV','Talk-Show','Game-Show','Adult'}: continue
        if film and d and (jour(d)>auj or ((auj-jour(d)).days<450 and not any(z['monetizationType'] in('FLATRATE','FREE','ADS') for z in o) and not cinema.arrivee(x,jour(d),now))): continue      # précommande : pas encore visible
        k,ph,rg=choix.get(j,(None,'',99)); rec={q:R[q][j][1] for q in R if j in R[q]}; enfant='Family' in g or (film and 'Animation' in g)
        if ph: k='pepites'
        elif not k:
            if anime(x) or enfant or (n and n<4.8) or (v<150 and a<an): continue
            peur='Horror' in g
            if lieux and not lieux&PRES and not (peur and 'Romance' not in g and 'IN' not in lieux and n>=6.4): continue
            rire='Comedy' in g; magie='Fantasy' in g; ro=rec.get('royaumes',0)
            if peur and rire and (n>=5.2 or not n): k='rires'
            elif (magie and 'Sci-Fi' not in g and (ro>=2 or i in W.get('royaumes',()))) or (ro>=3 and g&{'History','War'} and 'Adventure' in g): k='royaumes'
            elif peur and (i in W.get('gore',()) or rec.get('gore',0)>=2) and (a>=an-12 or n>=6.6): k='gore'
            elif (peur or magie) and 'Romance' not in g and n>=(6.7 if peur else 7.2) and 2000<=v<=60000 and a>=an-12 and pop.get(j,999)>60: k='pepites'
            elif (magie or (peur and not g&{'Crime','Biography'})) and a>=(an-1 if film else an-2) and (n>=5.6 or not n) and 'Animation' not in g: k='fantastique'
            elif rire and a>=an-1 and v>=300 and n>=(5.4 if 'FR' in (c.get('productionCountries') or []) else 6) and not peur and 'Animation' not in g: k='comedies'
            else: continue
        age=max(0,(auj-jour(d)).days if d else (an-a)*365+150); frais=math.exp(-age/600); b=(n*v+6*3000)/(v+3000)
        p=.5*frais+.28*max(0,min(1,(b-5)/3))+.14*(1-min(pop.get(j,300),300)/300)+.08*min(1,sum(rec.values())/4)+(.25*math.exp(-rg/12) if k=='royaumes' else .1 if j in choix and k!='pepites' else 0)+(.25 if ph else 0)
        T[k].append((p,x,ph,age))
    out={}; noms={}; vus=set()
    for k,L in T.items():
        O=[]
        for p,x,ph,age in sorted(L,key=lambda z:(-z[0],z[1]['id'])):
            typ='movie' if x['objectType']=='MOVIE' else 'series'; pl=plats(x); m=meta(x,typ,('💎 '+ph+'\n' if ph else '')+('🆕 Tout juste sorti · ' if age<=75 and typ=='movie' else '')+ou(x,pl,NOM))
            if not m or m['id'] in vus: continue
            i=x['content']['externalIds']; q=note(typ,[i.get('imdbId'),i.get('tmdbId')])
            if q: m['description']=q[1]+'\n'+m['description']
            vus.add(m['id']); O.append(m)
            if len(O)>=VEUT: break
        if len(O)<12: raise RuntimeError(f'{k} : {len(O)} titres')
        out['movie/u-'+k]=O; noms['movie/u-'+k]=CASES[k]
    print('univers :',len(X),'titres lus ;',{k:len(v) for k,v in out.items()},'; proches :',{k:len(v) for k,v in R.items()},'; Wikidata :',{k:len(v) for k,v in W.items()})
    return out,noms
