"""Cases « Par genre » : films et séries regardables en France avec un abonnement courant ou gratuitement.
Sources : JustWatch (popularité, disponibilité) et données publiques d'IMDb (genres officiels, usage personnel), car les genres de JustWatch sont approximatifs.
Un titre n'est que dans un seul genre, le plus précis, et jamais dans une case déjà affichée ailleurs."""
import datetime as D,gzip,io,math,urllib.request
from commun import *
# clé : (nom, genres IMDb, genres JustWatch) ; du plus précis au plus large, le premier qui convient l'emporte
GENRES={'documentaire':('Documentaire',{'Documentary'},('doc',)),'western':('Western',{'Western'},('wsn',)),'animation':('Animation',{'Animation'},('ani',)),'horreur':('Horreur',{'Horror'},('hrr',)),
 'science-fiction':('Science-fiction',{'Sci-Fi'},('scf',)),'guerre-histoire':('Guerre et histoire',{'War','History'},('war','hst')),'fantastique':('Fantastique',{'Fantasy'},('fnt',)),'romance':('Romance',{'Romance'},('rma',)),
 'famille':('Famille',{'Family'},('fml',)),'action':('Action',{'Action'},('act',)),'policier':('Policier et thriller',{'Crime','Mystery','Thriller'},('crm','trl')),'comedie':('Comédie',{'Comedy'},('cmy',)),'aventure':(None,{'Adventure'},()),'drame':('Drame',{'Drama'},('drm',))}
PAQ=['nfx','prv','dnp','cpd','mxx','atp','pmp','cru','tf1','sxp','fra','art']; OFFRE=['FLATRATE','FREE','ADS']; BASICS='https://datasets.imdbws.com/title.basics.tsv.gz'
SORTES={'movie','tvMovie','tvSpecial','video','tvSeries','tvMiniSeries'}
def imdb(ids,cache,now):
    """{identifiant: [sorte, genres]}. Le fichier d'IMDb (230 Mo) n'est relu qu'une fois par semaine, ou si beaucoup de titres sont inconnus."""
    M=cache.setdefault('_imdb',{'maj':'2000-01-01','g':{}}); neufs=[i for i in ids if i not in M['g']]; age=(now.date()-D.date.fromisoformat(M['maj'])).days
    if age>=7 or len(neufs)>150:
        veut=set(ids)|set(M['g']); G={}
        with urllib.request.urlopen(urllib.request.Request(BASICS,headers=UA),timeout=120) as r, gzip.open(io.BufferedReader(r,1<<20),'rt',encoding='utf-8') as f:
            for l in f:
                i=l[:l.index('\t')]
                if i in veut: c=l.rstrip('\n').split('\t'); G[i]=[c[1],c[8].replace('\\N','')]
        for i in veut: G.setdefault(i,['',''])
        cache['_imdb']=M={'maj':now.date().isoformat(),'g':G}; print('genres IMDb :',len(G),'titres')
    return M['g']
RANGER={**dict.fromkeys(('tt0109440','tt0357111','tt0108778','tt0898266','tt0460649','tt1442437','tt1826940','tt0369179','tt14533970','tt5351818'),'comedie'),**dict.fromkeys(('tt0076759','tt0121766','tt0499549','tt1630029','tt1536537','tt12299608','tt9253284','tt8111088','tt13622776','tt3581920','tt12637874','tt0118480','tt10466872'),'science-fiction'),**dict.fromkeys(('tt11198330','tt0118276','tt5180504'),'fantastique'),'tt0104431':'famille','tt32080855':'drame'}      # corrections à la main : IMDb ne donne que trois genres par titre
def classer(x,G):
    """Le genre de rangement d'un titre, ou None."""
    c=x['content']; s,g=(G.get(c['externalIds'].get('imdbId')) or ['',''])
    if s and s not in SORTES: return None
    g=set(g.split(','))-{''}; J={z['shortName'] for z in c.get('genres') or []}
    if 'rly' in J or g&{'Reality-TV','Talk-Show','Game-Show','News','Adult'}: return None
    if c['externalIds'].get('imdbId') in RANGER: return RANGER[c['externalIds']['imdbId']]
    if g:
        if 'Drama' in g and 'Crime' not in g: g-={'Mystery','Thriller'}                       # « drame, thriller » : un drame
        k=next((k for k,v in GENRES.items() if v[1]&g),None)
        if k=='animation' and J and 'ani' not in J: k=None
        if k=='aventure': k='action'
        if k=='action' and x['objectType']=='MOVIE' and 'scf' in J and 'fml' not in J: k='science-fiction'
        return k
    for k,v in GENRES.items():      # inconnu d'IMDb : on ne croit JustWatch que pour un seul genre annoncé
        if len(J)==1 and J&set(v[2]): return k
    return None
def run(now,cache,jw,plats,quitte,meta,NOM,deja,nf=100,ns=60):
    X={}; 
    for k,(_,_,codes) in GENRES.items():
        for g in codes:
            for t,ot,n in(('movie','MOVIE',{'cmy':5,'drm':8,'fml':4}.get(g,3)),('series','SHOW',{'cmy':3,'drm':5,'scf':4,'fnt':4,'fml':5}.get(g,2))):
                for r,x in enumerate(jw({'genres':[g],'objectTypes':[ot],'packages':PAQ,'monetizationTypes':OFFRE},n)):
                    z=X.setdefault((t,x['objectId']),[x,{}]); z[1].setdefault(k,r)
    if len(X)<1500: raise RuntimeError(f'genres trop maigres : {len(X)} titres')
    G=imdb([i for i in(x['content']['externalIds'].get('imdbId') for x,_ in X.values()) if i],cache,now); L={}
    for (t,_),(x,R) in X.items():
        c=x['content']; k=classer(x,G); pl=plats(x)
        if not k or not GENRES[k][0] or not pl or not c.get('shortDescription') or not (c.get('backdrops') or [{}])[0].get('backdropUrl'): continue
        s=c.get('scoring') or {}; v=s.get('imdbVotes') or 0; note=s.get('imdbScore') or 0; r=min(R.get(k,320),min(R.values())+60)
        b=(note*v+6.2*3000)/(v+3000)                                           # note prudente : peu de votes comptent peu
        if (v>=300 and note<5.4) or 0<note<5 or (v<300 and r>(150 if k=='documentaire' else 60)): continue
        a=now.year-(c.get('originalReleaseYear') or 1980); frais=1 if a<=1 else .8 if a<=4 else .55 if a<=10 else .35 if a<=20 else .2
        fr=.06 if 'FR' in (c.get('productionCountries') or []) else 0
        p=.5*(1-r/330)+.35*max(0,min(1,(b-5.6)/2.6))+.15*frais+fr
        m=meta(x,t,'📺 '+' · '.join(NOM[q] for q in pl[:3])+quitte(x,pl[:3]))
        if m and m['id'] not in deja: L.setdefault((k,t),{}).setdefault(m['id'],(p,m))
    out={}; noms={}
    for k,(nom,_,_) in GENRES.items():
        if not nom: continue
        for t,suf,n in(('movie','films',nf),('series','series',ns)):
            cle=f'{t}/{k}-{suf}'; out[cle]=[m for _,m in sorted(L.get((k,t),{}).values(),key=lambda z:(-z[0],z[1]['id']))[:n]]; noms[cle]=f"{nom} · {'Films' if t=='movie' else 'Séries'}"
    print('genres :',len(X),'titres lus ;',{k.split('/')[1]:len(v) for k,v in out.items()})
    maigres=[k for k,v in out.items() if len(v)<12]
    if maigres: print('genres courts :',maigres)
    return out,noms
