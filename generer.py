#!/usr/bin/env python3
"""Génère l'addon statique « Ma télé » (Nuvio/Stremio) : tendances France toutes plateformes + films à la télé.
Sources : JustWatch (popularité et disponibilité en France), tops de Catalogue FR, programme TV XMLTV Fr.
Aucune clé. Sortie : dossier public/ (manifest.json, catalog/…, semaine.json)."""
import json,os,re,sys,time,unicodedata,datetime as D,urllib.request,xml.etree.ElementTree as ET
from collections import defaultdict
from zoneinfo import ZoneInfo
PARIS=ZoneInfo('Europe/Paris'); NOW=D.datetime.now(PARIS); OUT=sys.argv[1] if len(sys.argv)>1 else 'public'
CACHE='cache.json'; cache=json.load(open(CACHE)) if os.path.exists(CACHE) else {}
UA={'User-Agent':'ma-tele-addon (usage personnel)'}
def http(u,data=None,t=60):
    h=dict(UA)
    if data is not None: data=json.dumps(data).encode(); h['content-type']='application/json'
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,data,h),timeout=t).read()
        except Exception as e:
            err=e; time.sleep(2*(i+1))
    raise err
FR='''objectId objectType content(country:"FR",language:"fr"){title originalTitle originalReleaseYear originalReleaseDate runtime shortDescription genres{translation(language:"fr")} externalIds{tmdbId imdbId} scoring{imdbScore imdbVotes tmdbScore} posterUrl(profile:S332,format:JPG) backdrops(profile:S1440,format:JPG){backdropUrl} credits(role:DIRECTOR){name}} offers(country:"FR",platform:WEB){monetizationType package{clearName}}'''
Q='query P($n:Int!,$f:TitleFilter,$s:PopularTitlesSorting!){popularTitles(country:"FR",first:$n,filter:$f,sortBy:$s){edges{node{__typename ... on MovieOrShow{%s}}}}}'%FR
def jw(f,s='POPULAR',n=50):
    d=json.loads(http('https://apis.justwatch.com/graphql',{"operationName":"P","query":Q,"variables":{"n":n,"s":s,"f":f}}))
    if d.get('errors') and not d.get('data'): raise RuntimeError(d['errors'][0]['message'])
    return [e['node'] for e in d['data']['popularTitles']['edges']]
def norm(s):
    s=unicodedata.normalize('NFD',(s or '').lower()); s=''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+',' ',s).strip()
IMG='https://images.justwatch.com'
MAJ={'netflix':1.2,'amazon prime video':1.1,'disney plus':1.1,'canal+':1.0,'hbo max':1.0,'apple tv':.95,'paramount plus':.95,'crunchyroll':.7,'arte':.6}
def plats(x):
    out=[]
    for o in x['offers']:
        n=o['package']['clearName'].strip().lower()
        if o['monetizationType']!='FLATRATE' or 'channel' in n: continue
        for k in MAJ:
            if n==k or n.startswith(k+' standard') or n.startswith(k+' premium') or n.startswith(k+' with ads') or (k=='canal+' and n.startswith('canal+ s')):
                if k not in out: out.append(k)
    return out
NOM={'netflix':'Netflix','amazon prime video':'Prime Video','disney plus':'Disney+','canal+':'Canal+','hbo max':'HBO Max','apple tv':'Apple TV+','paramount plus':'Paramount+','crunchyroll':'Crunchyroll','arte':'Arte'}
def meta(x,typ,pre=''):
    c=x['content']; i=c['externalIds']; mid=i.get('imdbId') or (f"tmdb:{i['tmdbId']}" if i.get('tmdbId') else None)
    if not mid or not c.get('posterUrl'): return None
    bd=(c.get('backdrops') or [{}])[0].get('backdropUrl')
    m={'id':mid,'type':typ,'name':c['title'].strip()[:1].upper()+c['title'].strip()[1:],'poster':IMG+c['posterUrl'] if c['posterUrl'].startswith('/') else c['posterUrl'],
       'description':(pre+'\n' if pre else '')+(c.get('shortDescription') or ''),'releaseInfo':str(c.get('originalReleaseYear') or ''),
       'genres':[g['translation'] for g in c.get('genres') or []][:3]}
    if bd: m['background']=IMG+bd if bd.startswith('/') else bd
    r=(c.get('scoring') or {}).get('imdbScore')
    if r: m['imdbRating']=str(r)
    return m
def tops():
    try: t=json.loads(http('https://cataloguefr.pages.dev/tops.json'))['tops']
    except Exception as e: print('tops indisponibles',e); return {}
    P={'netflix':'netflix','prime':'amazon prime video','disney':'disney plus','apple':'apple tv','hbo':'hbo max','paramount':'paramount plus'}
    out=defaultdict(dict)
    for k,v in t.items():
        _,s,g=k.split('-'); out['movie' if g=='films' else 'series'][P[s]]={str(i):r for r,i in enumerate(v['ids'])}
    return out
def tendances(typ,T):
    ot='MOVIE' if typ=='movie' else 'SHOW'; f={"objectTypes":[ot],"monetizationTypes":["FLATRATE"]}
    pts,node=defaultdict(float),{}
    for s,w in(('TRENDING',1.0),('POPULAR',.8)):
        for r,x in enumerate(jw(f,s,60)):
            k=str(x['content']['externalIds'].get('tmdbId') or x['objectId']); node[k]=x; pts[k]+=w*(60-r)/60
    for p,l in T.get(typ,{}).items():
        for i,r in l.items(): pts[i]+=.55*MAJ[p]*(10-r)/10
    y=NOW.year; L=[]
    for k,x in node.items():
        pl=plats(x)
        if not pl: continue
        a=y-(x['content'].get('originalReleaseYear') or 1990); sc=(x['content'].get('scoring') or {}).get('imdbScore')
        frais=(1.35 if a<=0 else 1.2 if a==1 else 1 if a<=3 else .75 if a<=6 else .4 if a<=12 else .22) if typ=='movie' else (1.35 if a<=0 else 1.2 if a==1 else 1.1 if a<=5 else .8 if a<=9 else .35)
        q=1 if not sc else 1.1 if sc>=7.5 else 1 if sc>=6.5 else .8 if sc>=5.8 else .45
        L.append((pts[k]*frais*q,x,pl))
    L.sort(key=lambda z:-z[0]); n=defaultdict(int); out=[]
    for s,x,pl in L:
        if len(pl)==1:
            if n[pl[0]]>=6: continue
            n[pl[0]]+=1
        m=meta(x,typ,'📺 '+' · '.join(NOM[p] for p in pl[:3]))
        if m: m['_p']=pl; m['_s']=round(s,2); out.append(m)
        if len(out)==20: break
    return out
SKIP=re.compile(r'document|magazine|info|journal|m[ée]t[ée]o|sport|jeu$|t[ée]l[ée]r|divert|clips|musique|concert|cirque|spectacle|humour|nature|d[ée]couv|soci[ée]t|cultur|histoire$|doc |mag |ind[ée]termin|fin$|th[ée][âa]tre|op[ée]ra|danse|ballet|loisir|fun|sciences|art de vivre|rugby|golf|football|tennis|s[ée]rie|dessin|t[ée]l[ée]film m|gastronomie|animalier|autre|services|religi',re.I)
CH=['TF1','France 2','France 3','Canal+','France 5','M6','Arte','LCP','W9','TMC','TFX','Gulli','France 4','T18','NOVO19','TF1 Séries-Films','6ter','RMC STORY','RMC Life','La chaine l’Équipe','Paris Première','CStar','Canal+ Cinema']
def cherche(t,an,dirs,h):
    k=f"{norm(t)}|{an or ''}|{norm(dirs[0]) if dirs else ''}"
    if k in cache: return cache[k]
    best=None
    try: L=jw({"searchQuery":t,"objectTypes":["MOVIE"]},'POPULAR',6)
    except Exception as e: print('recherche',t,e); return None
    for x in L:
        c=x['content']; s=0; a,b=norm(c['title']),norm(t); o=norm(c.get('originalTitle'))
        if a==b or o==b: s+=3
        elif a.startswith(b) or b.startswith(a) or b in a: s+=1.5
        y=c.get('originalReleaseYear')
        if an and y: s+=2 if abs(int(an)-y)<=1 else -3
        D1={norm(d) for d in dirs}; D2={norm(z['name']) for z in c.get('credits') or []}
        if D1 and D2: s+=3 if D1&D2 else -2
        if c.get('runtime') and h: s+=.5 if abs(h-c['runtime']*1.12)<45 else -.5
        if s>=(3.4 if (an or dirs) else 3) and (best is None or s>best[0]): best=(s,x)
    cache[k]=best[1] if best else None; time.sleep(.25)
    return cache[k]
def tele():
    r=ET.fromstring(http('https://xmltvfr.fr/xmltv/xmltv_tnt.xml',t=120)); ch={c.get('id'):c.findtext('display-name') for c in r.findall('channel')}
    dt=lambda s:D.datetime.strptime(s,'%Y%m%d%H%M%S %z').astimezone(PARIS); L=[]; fin=NOW+D.timedelta(days=7)
    for p in r.findall('programme'):
        c=ch.get(p.get('channel')); 
        if c not in CH: continue
        a,b=dt(p.get('start')),dt(p.get('stop')); mn=(b-a).seconds//60; cats=[re.sub('<[^>]+>','',x.text or '') for x in p.findall('category')]
        if b<NOW or a>fin or not 68<=mn<=260 or not cats or any(SKIP.search(x) for x in cats): continue
        t=(p.findtext('title') or '').strip().strip('"« »'); 
        L.append((a,b,mn,c,t,(p.findtext('date') or '')[:4],[e.text for e in p.iter('director') if e.text]))
    F={}; rate=[]
    for a,b,mn,c,t,an,dirs in sorted(L,key=lambda z:z[0]):
        x=cherche(t,an,dirs,mn)
        if not x: rate.append(t); continue
        k=x['objectId']; F.setdefault(k,{'x':x,'d':[],'t':t[:1].upper()+t[1:]})['d'].append((a,b,c))
    print('télé :',len(L),'créneaux,',len(F),'films reconnus, non reconnus :',sorted(set(rate))[:60])
    return F
J=['lun.','mar.','mer.','jeu.','ven.','sam.','dim.']
def quand(a):
    d=(a.date()-NOW.date()).days
    return ('Ce soir' if a.hour>=18 else "Aujourd'hui") if d<=0 else 'Demain' if d==1 else f'{J[a.weekday()]} {a.day}'
# ---------- Accueil Kids : uniquement des titres jeunesse classés tous publics en France ----------
PETITS=['Bluey',"La Pat' Patrouille",'Peppa Pig','Gabby et la maison magique','Masha et Michka','Petit Ours Brun','T\'choupi à l\'école','Trotro','Simon','Sam le pompier','Pyjamasques','Barbapapa','Les Octonauts','Spidey et ses amis extraordinaires','Dora l\'exploratrice','Pocoyo','Oui-Oui','Maya l\'abeille','Shaun le mouton','Mouk','Puppy Dog Pals','La Maison de Mickey','Bing','Hey Duggee','Ernest et Célestine','Mini-Loup','Molang','Pingu','Didou','Ricky Zoom','Super Wings','Blaze et les Monster Machines','Numberblocks','Paddington','Tchoupi et Doudou','Caillou','Franklin','Babar']
GRANDS=['Pokémon','Le Monde incroyable de Gumball','Les Aventures de Tintin','Bienvenue chez les Loud','Phinéas et Ferb','Alvinnn','Mortelle Adèle','La Bande à Picsou','Raiponce','Oggy et les cafards','Grizzy et les Lemmings','Zig et Sharko','Dragons : Cavaliers de Beurk','Boule et Bill','Titeuf','Scooby-Doo','Kung Fu Panda','Les Schtroumpfs','Inspecteur Gadget','Les Lapins crétins']
BLOC={'jack et la mecanique du coeur','jack et la mecanique du c ur'}
KQ=Q.replace('content(country:"FR",language:"fr"){','content(country:"FR",language:"fr"){ageCertification genres_c:genres{shortName} ')
def jwk(f,s='POPULAR',n=100):
    d=json.loads(http('https://apis.justwatch.com/graphql',{"operationName":"P","query":KQ,"variables":{"n":n,"s":s,"f":f}}))
    if d.get('errors') and not d.get('data'): raise RuntimeError(d['errors'][0]['message'])
    return [e['node'] for e in d['data']['popularTitles']['edges']]
def enfant(x):
    """Vrai seulement si le titre est jeunesse ET classé tous publics ; dans le doute, non."""
    c=x['content']; g={z['shortName'] for z in c.get('genres_c') or []}
    if norm(c['title']) in BLOC or (c.get('ageCertification') or '') not in ('TP','U') or 'fml' not in g or g&{'hrr','war','doc','rly'}: return False
    if 'ani' in g: return not (x['objectType']=='SHOW' and 'rma' in g and 'trl' in g) and 'war' not in g
    return x['objectType']=='MOVIE' and bool(g&{'cmy','fnt'}) and not g&{'crm','trl','rma','drm'}
def kids():
    out={}
    for typ,ot in(('movie','MOVIE'),('series','SHOW')):
        pts,node=defaultdict(float),{}
        for s,w in(('TRENDING',1.0),('POPULAR',.8)):
            for g in(['fml'],['ani']):
                for r,x in enumerate(jwk({"objectTypes":[ot],"monetizationTypes":["FLATRATE"],"genres":g},s)):
                    if enfant(x) and plats(x): node[x['objectId']]=x; pts[x['objectId']]+=w*(100-r)/100
        L=[]
        for k,x in node.items():
            a=NOW.year-(x['content'].get('originalReleaseYear') or 1990); n=(x['content'].get('scoring') or {}).get('imdbScore')
            L.append((pts[k]*(1.4 if a<=1 else 1.15 if a<=4 else 1 if a<=12 else .75)*(1 if not n or n>=6 else .6),k,x))
        L.sort(key=lambda z:(-z[0],z[1])); out[typ]=[m for _,_,x in L[:40] if (m:=meta(x,typ,'📺 '+' · '.join(NOM[p] for p in plats(x)[:3])))][:30]
    vu=set()
    def liste(T,deja):
        P=[]
        for t in T:
            try: R=jwk({"searchQuery":t,"objectTypes":["SHOW"]},'POPULAR',5)
            except Exception as e: print('kids',t,e); continue
            for x in R:
                c=x['content']; g={z['shortName'] for z in c.get('genres_c') or []}; a,b=norm(c['title']),norm(t)
                if (a==b or a.startswith(b) or b.startswith(a)) and 'ani' in g and (c.get('ageCertification') or 'TP') in('TP','U') and not g&{'hrr','rma'} and x['objectId'] not in vu:
                    m=meta(x,'series')
                    if m and m['id'] not in deja: vu.add(x['objectId']); P.append(m)
                    break
            time.sleep(.25)
        return P
    out['petits']=liste(PETITS,())
    out['series']=(out['series']+liste(GRANDS,{m['id'] for m in out['series']}|{m['id'] for m in out['petits']}))[:36]; return out
def ecrire_kids(w):
    K=kids(); print('kids :',{k:len(v) for k,v in K.items()})
    for k,v in K.items(): print('\n## kids',k,'|',' ; '.join(f"{m['name']} {m['releaseInfo']}" for m in v))
    if min(len(v) for v in K.values())<8: print('Kids trop maigre'); sys.exit(1)
    w('kids/manifest.json',{'id':'fr.maxndash.kids','version':'1.0.0','name':'Accueil Kids','description':'Films et dessins animés pour enfants, classés tous publics en France. Pas de recherche.','resources':['catalog'],'types':['movie','series'],'idPrefixes':['tt','tmdb:'],
      'catalogs':[{'type':'movie','id':'films','name':'Films pour enfants','showInHome':True},{'type':'series','id':'dessins-animes','name':'Dessins animés','showInHome':True},{'type':'series','id':'petits','name':'Pour les petits','showInHome':True}]})
    w('kids/catalog/movie/films.json',{'metas':K['movie']}); w('kids/catalog/series/dessins-animes.json',{'metas':K['series']}); w('kids/catalog/series/petits.json',{'metas':K['petits']})
def main():
    T=tops(); cats={}
    cats['movie/top-france-films']=tendances('movie',T); cats['series/top-france-series']=tendances('series',T)
    F=tele(); L=[]
    for k,f in F.items():
        x=f['x']; d=sorted(f['d']); soir=[z for z in d if 20<=z[0].hour<=22 or (z[0].hour==20)]; a,b,c=(soir or d)[0]
        s=(x['content'].get('scoring') or {}); note=s.get('imdbScore') or 0; votes=s.get('imdbVotes') or 0
        L.append({'t':f['t'],'x':x,'a':a,'b':b,'c':c,'prime':bool(soir),'note':note,'votes':votes,'toutes':d})
    # rangée : les prime time bien notés d'abord dans l'ordre des jours, puis le reste des bons films
    ok=[z for z in L if z['note']>=6 and z['votes']>=3000 and z['b']>NOW]
    jours=defaultdict(list)
    for z in ok:
        if z['prime'] or z['note']>=7.3: jours[z['a'].date()].append(z)
    P=[z for d in sorted(jours) for z in sorted(jours[d],key=lambda z:(not z['prime'],-z['note']))[:6 if d==NOW.date() else 4]]; R=[]
    row=[]
    for z in P+R:
        m=meta(z['x'],'movie',f"📡 {quand(z['a'])} à {z['a']:%Hh%M} sur {z['c']}")
        if m: m['name']=z['t']; m['releaseInfo']=f"{quand(z['a'])} {z['a']:%Hh%M} · {z['c']}"; row.append(m)
    cats['movie/tele-semaine']=row[:30]
    if min(len(cats['movie/top-france-films']),len(cats['series/top-france-series']),len(row))<8: sys.exit('Résultat trop maigre : rien n’est publié, la version précédente reste en place.')
    man={'id':'fr.maxndash.matele','version':'1.0.0','name':'Ma télé','description':'Tendances France toutes plateformes et films à la télé, mis à jour chaque jour.','resources':['catalog'],'types':['movie','series'],'idPrefixes':['tt','tmdb:'],
      'catalogs':[{'type':'movie','id':'top-france-films','name':'Top France · Films','showInHome':True},{'type':'series','id':'top-france-series','name':'Top France · Séries','showInHome':True},{'type':'movie','id':'tele-semaine','name':'À la télé cette semaine','showInHome':True}]}
    def w(p,o):
        p=os.path.join(OUT,p); os.makedirs(os.path.dirname(p) or '.',exist_ok=True); json.dump(o,open(p,'w'),ensure_ascii=False,separators=(',',':'))
    w('manifest.json',man); ecrire_kids(w)
    for k,v in cats.items(): w(f'catalog/{k}.json',{'metas':[{a:b for a,b in m.items() if a[0]!='_'} for m in v]})
    w('semaine.json',{'maj':NOW.isoformat(timespec='minutes'),'films':[{'titre':z['t'],'affiche':(IMG+z['x']['content']['posterUrl']) if z['x']['content'].get('posterUrl') else None,'annee':z['x']['content'].get('originalReleaseYear'),'note':z['note'] or None,'votes':z['votes'],'genres':[g['translation'] for g in z['x']['content'].get('genres') or []][:3],'realisateur':', '.join(q['name'] for q in (z['x']['content'].get('credits') or [])[:2]),'resume':z['x']['content'].get('shortDescription') or '','imdb':z['x']['content']['externalIds'].get('imdbId'),'plateformes':[NOM[p] for p in plats(z['x'])],'diffusions':[{'debut':a.isoformat(timespec='minutes'),'fin':b.isoformat(timespec='minutes'),'chaine':c} for a,b,c in z['toutes']]} for z in sorted(L,key=lambda z:z['a'])]})
    # données de la page « Films à la télé cette semaine »
    pg=[]
    for f in json.load(open(os.path.join(OUT,'semaine.json')))['films']:
        if not f['note'] or f['note']<5.5 or f['votes']<500: continue
        r=re.sub(r'\s+',' ',f['resume']); r=r if len(r)<=150 else r[:150].rsplit(' ',1)[0].rstrip(',;:. ')+'…'
        pg.append({k:f[k] for k in('titre','annee','note','genres','realisateur','imdb','plateformes','diffusions')}|{'resume':r})
    open('page-semaine.json','w').write('[\n'+',\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in pg)+'\n]')
    print('page :',len(pg),'films')
    json.dump(cache,open(CACHE,'w'),ensure_ascii=False)
    for k,v in cats.items(): print('\n##',k,len(v),'|',' ; '.join(f"{m['name']} [{m['releaseInfo'] if 'tele' in k else '/'.join(m.get('_p',[]))} {m.get('imdbRating','')}]" for m in v))
main()
