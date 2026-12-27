"""Accueil Kids : trois lignes, quatre collections de cases (mondes, univers, chaînes, grands) et une recherche, uniquement dans une liste de titres jeunesse.
Dans une collection, un titre n'est que dans une seule case.
Aucune requête vers l'extérieur au moment de la recherche : un titre absent de la liste ne peut pas apparaître."""
import collections,itertools,re,struct,time,json,unicodedata,urllib.parse
from commun import *
FIXE=False   # la recherche passe par recherche-kids.js (Cloudflare). True remet l'ancienne recherche en fichiers fixes si ce serveur ferme.
INDEX='donnees/kids-index.json'; STUDIOS='donnees/kids-studios.json'; NUMEROS='donnees/kids-numeros.json'; IMG='https://images.justwatch.com'
RETIRER={l.split()[0] if re.match(r'tt\d+\b',l) else norm(l) for l in open('donnees/kids-retirer.txt',encoding='utf-8') if l.strip() and l[0]!='#'}
AJOUTER=dict(l.split('#')[0].strip().split(' ',1) for l in open('donnees/kids-ajouter.txt',encoding='utf-8') if l.startswith('tt'))   # titres pour enfants que le filtre automatique écarte à tort
# anciennes cases (jusqu'à la version 1.5) : elles ne servent plus qu'à composer les lignes de l'accueil, dont elles retirent leurs titres, et restent publiées pour les télés qui affichent encore l'ancienne collection
SAGAS=[('toy-story','Toy Story',r'toy story'),('dragons','Dragons',r'dragons( \d| (cavaliers|par dela|le cadeau|premiere|les (gardiens|neuf)|nouvelle|rescue)|$)'),('minions','Moi, moche et méchant',r'moi moche et|(les |des )?minions'),('madagascar','Madagascar',r'(joyeux noel )?madagascar|les pingouins de madagascar'),('age-de-glace',"L'Âge de glace",r'l age de glace'),('shrek','Shrek',r'(joyeux noel )?shrek|le chat potte'),('harry-potter','Harry Potter',r'harry potter|les animaux fantastiques')]
ATELIERS=[('pixar','Pixar','Q127552',40),('ghibli','Studio Ghibli','Q182950',30),('dreamworks','DreamWorks','Q500088',40),('disney','Disney','Q1047410 wd:Q2081339 wd:Q191224',60)]   # numéros Wikidata des studios
SUITE=[('illumination','Illumination','Q1189512',0),('aardman','Aardman','Q301092',0),('classiques','Disney','Q7414',0)]   # lus en plus, pour « Mes univers » (les classiques complètent Disney)
# --- les quatre collections : (identifiant, intitulé, expression qui attrape les suites d'une saga). Contenu écrit dans donnees/kids-mondes.txt.
MONDES=[('dragons','Dragons et dinosaures',SAGAS[1][2]),
  ('jouets','Jouets et robots',r'toy story|buzz l eclair'),
  ('animaux',"Drôles d'animaux",r'(joyeux noel )?madagascar|les pingouins de madagascar|roi julian|l age de glace|zootopie|(le |la garde du )?roi lion|kung fu panda'),
  ('minions','Minions et petits monstres',r'moi moche et|(les |des )?minions|monstres (cie|academy)|hotel transylvanie|(lilo (et )?|leroy et )?stitch'),
  ('princesses','Princesses et magie',r'la reine des neiges( \d| i+|$| une fete)|raiponce'),
  ('heros','Super-héros',r'les indestructibles|les nouveaux heros|baymax|miraculous|(les )?tortues ninja|ninja turtles'),
  ('compagnons','Chiens, chats et compagnie',r'la pat patrouille .*(film|super patrouille)|les 101 dalmatiens|comme des betes|bluey'),
  ('ocean',"Sous l'océan",r'le monde de (nemo|dory)|vaiana|bob l eponge'),
  ('engins','Voitures, trains et engins',r'cars( \d| quatre| sur la route)|planes( \d|$)'),
  ('contes','Contes et sorciers',r'shrek|le chat potte|harry potter|charlie et la chocolaterie'),
  ('pirates','Pirates et aventuriers',r'peter pan|tad (l explorateur|et)|les aventures de tintin|la bande a picsou'),
  ('chansons','On chante !',r'tous en scene|(les )?trolls( \d|$)|descendants'),
  ('noel','Noël',r'super noel|le grinch|la legende de klaus')]
# un studio montre toute sa filmographie ; le premier qui prend un titre le garde
UNIVERS=[('disney','Disney',''),('pixar','Pixar',''),('dreamworks','DreamWorks',''),('illumination','Illumination',r'moi moche et|(les |des )?minions|comme des betes|tous en scene|super mario (bros le film|galaxy)'),('ghibli','Studio Ghibli',''),
  ('lego','LEGO',r'(.* )?(lego|ninjago)\b'),('pokemon','Pokémon',r'(.* )?pokemon\b'),('bd','Héros de BD',r'asterix|les schtroumpfs|lucky luke|boule (et )?bill|les? marsupilamis?|titeuf|yakari'),
  ('aardman','Aardman',r'wallace (et )?gromit|shaun le mouton|chicken run'),('scooby','Scooby-Doo',r'(.* )?(scooby doo|scoubidou)'),('barbie','Barbie',r'barbie')]
PRIORITE=['lego','pokemon','scooby','barbie','aardman','pixar','ghibli','illumination','bd','dreamworks','disney']
CHAINES=[('sur-disney','Disney+','disney plus','dnp'),('sur-netflix','Netflix','netflix','nfx'),('sur-prime','Prime Video','amazon prime video','prv'),('sur-canal','Canal+','canal+','cpd'),('sur-francetv','france.tv','france.tv','fra'),('sur-tf1','TF1+','tf1+','tf1'),('sur-m6','M6+ et Gulli','m6+','sxp'),('sur-hbo','HBO Max','hbo max','mxx'),('sur-paramount','Paramount+','paramount plus','pmp'),('sur-apple','Apple TV+','apple tv','atp')]      # nom de la plateforme dans generer.py, code JustWatch
PLAFOND=60; MINI=12      # titres par thème au plus, par case au moins
ANCIENNES=[z for z in SAGAS if z[0] not in {m[0] for m in MONDES}]      # à retirer du manifeste quand toutes les télés auront les nouvelles collections
def ecrits(fichier='donnees/kids-mondes.txt'):
    """donnees/kids-mondes.txt : {case: ([(identifiant, titre, année)…], {titres à ne jamais y mettre})}."""
    G,k=collections.defaultdict(lambda:([],[])),None
    for l in open(fichier,encoding='utf-8'):
        m=re.match(r'\[([a-z]+)\]',l); t=re.match(r'(- *)?((?:tt|tmdb:)\d+)\s+(.*?)\s*(?:\((\d{4})\))?\s*$',l)
        if m: k=m[1]
        elif t and k: G[k][bool(t[1])].append((t[2],norm(t[3]),int(t[4] or 0)))
    return G
PLUS_GRANDS=[('frissons','Petits frissons'),('aventures','Grandes aventures'),('humour','Humour et séries')]      # collection « Pour les grands », titres dans donnees/kids-grands.txt
def pour_les_grands():
    G,k=collections.OrderedDict((z[0],[]) for z in PLUS_GRANDS),None
    for l in open('donnees/kids-grands.txt',encoding='utf-8'):
        l=l.strip()
        if l.startswith('['): k=l.strip('[]')
        elif re.match(r'tt\d+\b',l) and k in G: G[k].append((l.split()[0],norm(l.split(' ',1)[-1]),0))
    return G      # {case: [(identifiant, titre, 0)…]}
PETITS=['Bluey',"La Pat' Patrouille",'Peppa Pig','Gabby et la maison magique','Masha et Michka','Petit Ours Brun',"T'choupi à l'école",'Trotro','Simon','Sam le pompier','Pyjamasques','Barbapapa','Les Octonauts','Spidey et ses amis extraordinaires',"Dora l'exploratrice",'Pocoyo','Oui-Oui',"Maya l'abeille",'Shaun le mouton','Mouk','La maison de Mickey','Bing','Hey Duggee','Ernest et Célestine','Mini-Loup','Molang','Pingu','Didou','Ricky Zoom','Super Wings','Blaze et les Monster Machines','Numberblocks','Paddington','Caillou','Franklin','Babar','Puppy Dog Pals']
GRANDS=['Pokémon','Le Monde incroyable de Gumball','Les Aventures de Tintin','Bienvenue chez les Loud','Phinéas et Ferb','Alvinnn','Mortelle Adèle','La Bande à Picsou','Raiponce','Oggy et les cafards','Grizzy et les Lemmings','Zig et Sharko','Dragons : Cavaliers de Beurk','Boule et Bill','Titeuf','Scooby-Doo','Kung Fu Panda','Les Schtroumpfs','Inspecteur Gadget','Les Lapins crétins','Marsupilami','Il était une fois','Les Sisters','Chi','Yakari','Le Petit Prince','Le Petit Nicolas','Garfield','Angelo la débrouille','Martine','Lolirock','Wakfu']
Q='''query P($n:Int!,$a:String,$f:TitleFilter,$s:PopularTitlesSorting!){popularTitles(country:"FR",first:$n,after:$a,filter:$f,sortBy:$s){pageInfo{endCursor hasNextPage} edges{node{... on MovieOrShow{id objectType us:content(country:"US",language:"en"){ageCertification} content(country:"FR",language:"fr"){title originalReleaseYear runtime shortDescription originalReleaseDate ageCertification productionCountries genres{shortName} externalIds{tmdbId imdbId} scoring{imdbScore imdbVotes} posterUrl(profile:S332,format:WEBP) backdrops(profile:S1440,format:WEBP){backdropUrl}}}}}}}'''
def jw(f,a=None,s='POPULAR',n=100):
    d=json.loads(http('https://apis.justwatch.com/graphql',{'query':Q,'variables':{'n':n,'a':a,'f':f,'s':s}}))
    if not d.get('data'): raise RuntimeError(str(d)[:200])
    noter(e['node'] for e in d['data']['popularTitles']['edges']); return d['data']['popularTitles']
# --- âge de départ, environ : classification américaine (la seule qui sépare les tout-petits des plus grands), puis corrections de donnees/kids-ages.txt ---
PALIERS=[('age-3','Dès 3 ans',(3,3)),('age-5','Dès 5 ans',(4,5)),('age-7','Dès 7 ans',(6,8))]      # collection « Selon l'âge »
BASE_AGE={'TV-Y':3,'TVY':3,'TV-G':4,'G':4,'U':4,'E':4,'0':4,'6':6,'PG':6,'TV-Y7':7,'TVY7':7,'TV-Y7-FV':7,'TV-PG':8,'PG-13':10,'A10':10,'E10+':10,'TV-14':12}; AGES={}; _A={}
def niveau(x):
    """Âge à partir duquel un titre convient, environ. 8 et plus : trop grand pour un enfant de maternelle."""
    if not _A: _A.update(main={l.split()[0]:int(l.split()[1]) for l in open('donnees/kids-ages.txt',encoding='utf-8') if l.startswith('tt')},grands={z[0] for L in pour_les_grands().values() for z in L},petits={z[0] for z in ecrits('donnees/enfant-plus.txt')['petits'][0]},noms={norm(t) for t in PETITS})
    k=x['content']; i=ident(k); g=genres(k); t=norm(k['title']); us=(x.get('us') or {}).get('ageCertification') or ''; film=x['objectType']=='MOVIE'; ani='ani' in g; n=BASE_AGE.get(us)
    if i in _A['main']: return _A['main'][i]
    if i in _A['grands']: return 8
    if (i in _A['petits'] or any(t==p or t.startswith(p+' ') for p in _A['noms'])) and n in(None,3,4,6): return 4 if us=='PG' else 3
    if n is None: n=(6 if g&{'act','scf'} else 5) if ani else 7
    if us=='PG': n=5 if ani else 7
    if g&{'hrr','trl','war'} and n<7: n=min(n+2,7)
    if not ani and n<7: n=5 if film and us in('G','U') else 7
    if not film and n<5 and g&{'act','scf'}: n=5
    return n+1 if film and (k.get('runtime') or 0)>108 else n
NUM={}      # identifiant IMDb -> numéro JustWatch : permet de relire soixante fiches en une seule requête
def noter(L):
    for x in L:
        if x.get('id') and ident(x['content']): NUM[ident(x['content'])]=x['id']; AGES[ident(x['content'])]=niveau(x)
# JustWatch change parfois l'identifiant IMDb d'un titre pour celui d'un bonus ou d'un livre audio (vérifié auprès de Cinemeta le 26 décembre 2026) : on remet le bon
VRAIS={**{k.split('|')[1]:v for k,v in VRAIS.items()},'tt14055868':'tt0910970','tt32397687':'tt0295297','tt32397749':'tt0417741','tt51703851':'tt2080835','tt1761662':'tt0487849','tt23640964':'tt0168366','tt38213355':'tt0421482','tt1873992':'tt1871731','tt33338853':'tt2356791'}
def ident(k): i=k['externalIds']; j=i.get('imdbId'); return VRAIS.get(j,j) or (f"tmdb:{i['tmdbId']}" if i.get('tmdbId') else None)
def genres(k): return {g['shortName'] for g in k['genres']}
def enfant(x):
    """Jeunesse ET tous publics. Un titre sans classification n'est accepté que si c'est un dessin animé familial."""
    k=x['content']; g=genres(k); c=k['ageCertification'] or ''; v=(k['scoring'] or {}).get('imdbVotes') or 0
    if (x.get('us') or {}).get('ageCertification') in('R','NC-17','TV-MA','18+') and ident(k) not in AJOUTER: return False      # la classification française laisse passer des films pour adultes
    if not ident(k) or not k.get('posterUrl') or (k.get('originalReleaseDate') or '')[:10]>time.strftime('%Y-%m-%d') or 'fml' not in g or g&{'war','rly'} or norm(k['title']) in RETIRER: return False
    if 'ani' in g:
        if c not in('TP','U','') or (c=='' and ('hrr' in g or ('crm' in g and g&{'trl','drm'}))): return False
        return not(x['objectType']=='MOVIE' and (k.get('runtime') or 99)<20 and v<4000)
    return c in('TP','U') and bool(g&{'cmy','fnt','act'}) and not g&{'crm','trl','rma','hrr'} and not('drm' in g and not g&{'fnt','act'})
def poids(x):
    k=x['content']; v=(k['scoring'] or {}).get('imdbVotes') or 0; y=k['originalReleaseYear'] or 0; g=genres(k)
    return v*(3 if y>=2022 else 1.5 if y>=2010 else 1)*(4 if 'eur' in g else 1)*(2.5 if x['objectType']=='SHOW' else 1)
def fiche(x,p=0): k=x['content']; return {'id':ident(k),'type':'movie' if x['objectType']=='MOVIE' else 'series','name':NOMS.get(ident(k)) or k['title'].replace('\xa0',' ').strip(),'an':k['originalReleaseYear'],'poster':k['posterUrl'],'p':int(p)}
def construire(an):
    V={}
    for ot in('MOVIE','SHOW'):
        for a,b in((1900,1969),(1970,1984),(1985,1994),(1995,1999),(2000,2003),(2004,2006),(2007,2009),(2010,2011))+tuple((y,y) for y in range(2012,an+2)):
            cur=None
            for _ in range(15):
                r=jw({'objectTypes':[ot],'genres':['fml'],'releaseYear':{'min':a,'max':b}},cur)
                for e in r['edges']:
                    x=e['node']
                    if not enfant(x): continue
                    s=poids(x); ani='ani' in genres(x['content'])
                    if ani or s>=9000: V.setdefault(ident(x['content']),fiche(x,s))
                if not r['pageInfo']['hasNextPage']: break
                cur=r['pageInfo']['endCursor']
    for l,bonus in((PETITS,400000),(GRANDS,300000)):
        for t in l:
            for e in jw({'searchQuery':t},n=8)['edges']:
                x=e['node']; a,b=norm(x['content']['title']),norm(t)
                if (a==b or a.startswith(b+' ')) and 'ani' in genres(x['content']) and enfant(x): V[ident(x['content'])]=fiche(x,bonus+poids(x))
            time.sleep(.2)
    return sorted(V.values(),key=lambda z:(-z['p'],z['id']))
ALIAS={'tt3121722':['paw patrol'],'tt15837338':['paw patrol'],'tt2294629':['frozen'],'tt4520988':['frozen'],'tt2580046':['ladybug']}
VIDE=set('le la les l de du des d et a au aux un une en the of s c qu n y m ma mon sa son ses dans sur pour par ou est ce ii iii'.split())
def cles(t,alias=()):
    """Tout ce qu'on peut taper (lettre par lettre) ou dicter pour trouver ce titre."""
    n=norm(t); w=n.split(); out=set(); ok=lambda p,m:{p[:j] for j in range(2,min(len(p),m)+1) if p[j-1]!=' '}
    if not w: return out
    for i in range(len(w)):
        if i and (w[i] in VIDE or len(w[i])<4 or i>4): continue
        out|=ok(' '.join(w[i:]),18 if i==0 else 12)
    if w[0] in VIDE and len(w)>1: out|=ok(' '.join(w[1:]),18)
    a=re.sub(r'\s+',' ',re.sub(r"[^a-z0-9' -]+",' ',sans_accent(t).lower().replace('’',"'"))).strip()
    if a!=n: out|=ok(a,18)
    for x in re.findall(r'\w+-\w+',sans_accent(t).lower()): out|=ok(x.replace('-',''),18)
    for x in alias: out|=ok(x,18)|{x.title(),x.capitalize()}
    if "'" in a: out|=ok(re.sub(r"'",'',a),18)
    if w[0] in VIDE and len(w)>1:
        for z in(re.sub(r"^\s*(l['’]|\w+\s+)",'',t,flags=re.I),):
            z=re.sub(r'\s+',' ',re.sub(r"[^\w' -]+",' ',re.split(r'\s*[:–(]\s*|\s-\s',z.replace('’',"'"))[0])).strip()
            for v in(z,sans_accent(z),z.replace("'",'')): out|={v[:60],v.lower()[:60],(v[:1].upper()+v[1:])[:60],' '.join(q[:1].upper()+q[1:] for q in v.split())[:60]}
    T=re.sub(r'\s+',' ',re.sub(r"[^\w' -]+",' ',t.replace('’',"'"))).strip(); court=re.split(r'\s*[:–(]\s*|\s-\s',t.replace('’',"'"))[0].strip()
    for z in {T,court,n,norm(court)}:
        for u in(z,z.lower(),z[:1].upper()+z[1:],' '.join(q[:1].upper()+q[1:] for q in z.split())): out.add(u[:60])
    for q in T.split()[:6]:
        if norm(q) not in VIDE and len(q)>=4: out|={q,q.lower(),q[:1].upper()+q[1:],sans_accent(q)[:1].upper()+sans_accent(q)[1:].lower()}
    return {o for o in(re.sub(r'[\\/:*?"<>|\x00-\x1f]','',o).strip(' .') for o in out) if len(o)>=2}
def sauts(t):
    """Mots oubliés : « pat patrouille mission dino » pour « La Pat' Patrouille : Le film mission Dino »."""
    w=[x for x in norm(t).split() if x not in VIDE and len(x)>=2][:7]; out=set()
    for n in(2,3,4):
        for c in itertools.combinations(w,n):
            d=' '.join(c[:-1])+' '; out.add(d+c[-1])
            if n<4: out|={d+c[-1][:j] for j in(3,4) if j<len(c[-1])}
            if n>2: out.add((d+c[-1]).capitalize())
    return out
def compact(f): return [f['id'],'m' if f['type']=='movie' else 's',f['name'],f['an'],f['poster'],f['p']]+([ALIAS[f['id']]] if f['id'] in ALIAS else [])
# --- liste préparée pour recherche-kids.js : mêmes règles, à la lettre, que norm(), mots() et son() dans ce fichier ---
VIDE_JS=set('le la les l de du des d et a au aux un une en the of s c qu n y dans sur pour par ou est'.split())
def norm_js(s): return re.sub('[^a-z0-9]+',' ',re.sub('[\u0300-\u036f]','',unicodedata.normalize('NFD',s.replace('œ','oe').replace('æ','ae'))).lower()).strip(' ')
def mots_js(s): w=norm_js(s).split(); return [x for x in w if x not in VIDE_JS] or w
def son_js(m):
    r=m
    for a,b in(('ph','f'),('qu|ck|q','k'),(r'c(?=[aou]|\Z)','k'),('eau|au','o'),(r'(ey|ei|ie|y)\Z','i'),('y','i'),(r'(.)\1+',r'\1')): r=re.sub(a,b,r)
    return (re.sub(r'(es|e|s|x|t)\Z','',r) if len(m)>3 else r) or m
def lettres_js(m):
    l=0
    for c in m: l|=1<<(ord(c)-97 if c>'9' else 26+ord(c)%6)
    return l
def preparer(L):
    """Tout ce que le petit serveur calculait à son réveil. L'ordre des tableaux est décrit devant ouvrir(), dans recherche-kids.js."""
    M={}; titre=[]; nb=[]; colles=[]
    for i,x in enumerate(L):
        for n in[x[2],*(x[6] if len(x)>6 else [])]:
            w=mots_js(n)
            for m in dict.fromkeys(w): M.setdefault(m,[]).append(len(titre))
            colles.append(norm_js(n).replace(' ','')); titre.append(i); nb.append(len(w))
    V=sorted(M); S=[son_js(m) for m in V]; ordre=sorted(range(len(V)),key=lambda k:(S[k],k)); rang=sorted(range(len(V)),key=lambda k:(len(V[k]),k)); liens=[n for m in V for n in M[m]]; F=[b'\n'+json.dumps(x[:5],ensure_ascii=False,separators=(',',':')).encode() for x in L]
    cumul=lambda T,plus=0:list(itertools.accumulate((len(t)+plus for t in T),initial=0)); T=[t.encode('ascii') for t in(' '.join(V),' '.join(S[k] for k in ordre),' '.join(colles))]
    r=struct.pack('<8I',1,len(V),len(titre),len(L),len(liens),*map(len,T))
    for t,a in(('I',[x[5] or 0 for x in L]),('I',cumul(F)),('I',[lettres_js(V[k]) for k in rang]),('I',cumul([M[m] for m in V])),('I',cumul(colles,1)[:-1]),('H',liens),('H',ordre),('H',rang),('H',titre),('B',nb),('B',[int(x[1]=='m') for x in L]),('B',[len(V[k]) for k in rang])): r+=struct.pack(f'<{len(a)}{t}',*a)
    return r+b''.join(T+F)
def ample(x): return {'id':x[0],'type':'movie' if x[1]=='m' else 'series','name':x[2],'an':x[3],'poster':x[4],'p':x[5]}
def mini(f): return {'id':f['id'],'type':f['type'],'name':f['name'],'poster':IMG+f['poster'],'releaseInfo':str(f['an'] or '')}
def recherche(I,w):
    S=collections.defaultdict(dict)
    for f in I[:2100]:
        for k in cles(f['name'],ALIAS.get(f['id'],()))|sauts(f['name']):
            if len(S[k])<60: S[k][f['id']]=f
    for k,d in S.items():
        n=norm(k); l=sorted(d.values(),key=lambda f:(not norm(f['name']).startswith(n) and not re.sub(r'^(le|la|les|l|un|une|the) ','',norm(f['name'])).startswith(n),-f['p']))
        w(f'kids/catalog/movie/recherche/search={k}.json',{'metas':[mini(f) for f in l[:24]]})
    return len(S)
def completer(I):
    """Titres de donnees/kids-ajouter.txt, puis suppression des fiches en double (même type, même nom, même année)."""
    la={f['id'] for f in I}
    for i,t in AJOUTER.items():
        if i in la: continue
        try: x=next((e['node'] for e in jw({'searchQuery':t},n=10)['edges'] if ident(e['node']['content'])==i),None)
        except Exception as e: print('ajout',t,repr(e)[:80]); continue
        if x and x['content'].get('posterUrl'): I.append(fiche(x,poids(x)))
        else: print('ajout introuvable',i,t)
    vus=set(); out=[]
    for f in sorted(I,key=lambda z:(-z['p'],z['id'])):
        k=(f['type'],norm(f['name']),f['an'])
        if k not in vus and f['id'] not in vus: vus|={k,f['id']}; out.append(f)
    return out
def studios(auj):
    """Filmographies des studios (Wikidata), relues chaque semaine ; la liste précédente reste en place si la source tombe ou maigrit."""
    A=lire(STUDIOS,{}); vieux=A.get('maj') or '2000-01-01'
    if (auj-auj.fromisoformat(vieux)).days<7 and set(A.get('s') or {})=={a[0] for a in ATELIERS+SUITE}: return A['s']
    S=dict(A.get('s') or {})
    try:      # une seule requête : Wikidata n'en accepte qu'une par minute
        qui={q:k for k,_,Q3,_ in ATELIERS+SUITE for q in Q3.replace('wd:','').split()}
        r=json.loads(http('https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote('SELECT DISTINCT ?s ?i WHERE {VALUES ?s {'+' '.join('wd:'+q for q in qui)+'} ?f wdt:P272 ?s; wdt:P345 ?i}'),essais=2)); N=collections.defaultdict(set)
        for x in r['results']['bindings']:
            if x['i']['value'].startswith('tt'): N[qui[x['s']['value'].split('/')[-1]]].add(x['i']['value'])
        for k,L in N.items():
            if len(L)>=.7*len(S.get(k) or []): S[k]=sorted(L)
    except Exception as e: print('studios gardés tels quels',repr(e)[:120]); return S
    garder(STUDIOS,{'maj':auj.isoformat(),'s':S}); return S
def cases(I,auj,vogue=()):
    pris=set(); out={}; W=studios(auj); an=auj.year; I=[f for f in I if (f['an'] or 0)<=an]
    for k,nom,r in SAGAS:
        L=[f for f in I if f['id'] not in pris and re.match('('+r+')',norm(f['name']))]; L.sort(key=lambda f:(f['type']!='movie',f['an'] or 0)); pris|={f['id'] for f in L}; out[k]=L[:40]
    for k,nom,_,n in ATELIERS:
        ok=set(W.get(k) or []); L=[f for f in I if f['id'] in ok and f['id'] not in pris]; L.sort(key=lambda f:vogue.index(f['id']) if f['id'] in vogue else 999); L=L[:n]; pris|={f['id'] for f in L}; out[k]=L
    return {k:[mini(f) for f in L] for k,L in out.items()}
def lignes(I,an,plats,NOM,note,auj):
    I=[f for f in I if (f['an'] or 0)<=an]; autorises={f['id'] for f in I}; out={}; NODE={}; petits={norm(t) for t in PETITS}; petit=lambda i:any(NOMSI[i]==t or NOMSI[i].startswith(t+' ') for t in petits); NOMSI={f['id']:norm(f['name']) for f in I}
    C={}
    for typ,ot in(('movie','MOVIE'),('series','SHOW')):
        pts,node=collections.defaultdict(float),{}
        for s,p in(('TRENDING',1.0),('POPULAR',.8)):
            for g in(['fml'],['ani']):
                for r,e in enumerate(jwo({'objectTypes':[ot],'monetizationTypes':['FLATRATE'],'genres':g},s)):
                    i=ident(e['content'])
                    if i in autorises and plats(e): node[i]=e; pts[i]+=p*(100-r)/100
        NODE|=node
        L=[]; C[typ]=[i for i in sorted(node,key=lambda i:(-pts[i],i))][:40] if typ=='movie' else []
        if typ=='movie': U=cases(I,auj,C['movie']); ranges={m['id'] for l in U.values() for m in l}      # les plus suivis du moment ouvrent leur case
        for i,x in node.items():
            if i in ranges: continue
            if typ=='series' and petit(i): continue      # montré dans « Pour les petits »
            k=x['content']; a=an-(k['originalReleaseYear'] or 1990); n=(k['scoring'] or {}).get('imdbScore')
            L.append((pts[i]*(1.4 if a<=1 else 1.15 if a<=4 else 1 if a<=12 else .75)*(1 if not n or n>=6 else .6),i))
        L.sort(key=lambda z:(-z[0],z[1])); out[typ]=[plein(node[i],'📺 '+' · '.join(NOM[p] for p in plats(node[i])[:3]),note) for _,i in L[:30]]
    def liste(T,deja):
        P=[]
        for t in T:
            b=norm(t); c=[f for f in I if f['type']=='series' and (norm(f['name'])==b or norm(f['name']).startswith(b+' '))]
            if not c: continue
            f=min(c,key=lambda f:(norm(f['name'])!=b,-f['p']))
            if f['id'] in deja: continue      # déjà affiché : ne pas prendre un homonyme à la place
            deja.add(f['id']); P.append(plein(NODE[f['id']],'📺 '+' · '.join(NOM[p] for p in plats(NODE[f['id']])[:3]),note) if f['id'] in NODE else mini(f))
        return P
    vus={m['id'] for m in out['series']}|ranges; out['petits']=liste(PETITS,vus)[:36]
    out['series']=(out['series']+liste(GRANDS,vus))[:36]; return out,U,C['movie'],NODE
QO=Q.replace('}'*7,'}} offers(country:"FR",platform:WEB){monetizationType package{clearName}}'+'}'*5)
def jwo(f,s):
    d=json.loads(http('https://apis.justwatch.com/graphql',{'query':QO,'variables':{'n':100,'a':None,'f':f,'s':s}}))
    if not d.get('data'): raise RuntimeError(str(d)[:200])
    L=[e['node'] for e in d['data']['popularTitles']['edges']]; noter(L); return L
def plein(x,pre,note):
    k=x['content']; m=mini(fiche(x)); i=k['externalIds']; c=note(m['type'],[i.get('imdbId'),i.get('tmdbId')])
    if c: pre=c[1]+'\n'+pre; m['releaseInfo']=c[0]+(' · '+m['releaseInfo'] if m['releaseInfo'] else '')
    m['description']=pre+'\n'+(k.get('shortDescription') or ''); bd=(k.get('backdrops') or [{}])[0].get('backdropUrl')
    if bd: m['background']=IMG+bd
    return m
# --- cases des collections ---
def retrouver(I):
    """(identifiant, titre, année) -> fiche de la liste. JustWatch peut changer un identifiant d'un jour à l'autre : on se rabat alors sur le titre et l'année."""
    P={f['id']:f for f in I}; N=collections.defaultdict(list)
    for f in I: N[norm(f['name'])].append(f)
    return lambda z: P.get(z[0]) or next((f for f in N[z[1]] if not z[2] or abs((f['an'] or 0)-z[2])<=1),None)
def mondes(I,auj,vogue=()):
    """Thèmes et studios : {case: [titres]}. L'écrit passe avant les sagas, les sagas avant les filmographies."""
    E=ecrits(); W=studios(auj); trouve=retrouver(I); V={i:r for r,i in enumerate(vogue)}; out={}
    for groupe,ordre in((MONDES,None),(UNIVERS,PRIORITE)):
        pris=set(); S={}; non={k:{f['id'] for z in E[k][1] if (f:=trouve(z))} for k,_,_ in groupe}; R={k:r for k,_,r in groupe}
        for k in ordre or R:
            S[k]=[f for z in E[k][0] if (f:=trouve(z)) and not(f['id'] in pris or pris.add(f['id']))]
        for k in ordre or R:
            L=[f for f in I if R[k] and f['id'] not in pris and f['id'] not in non[k] and re.match('('+R[k]+')',norm(f['name']))]; pris|={f['id'] for f in L}
            if ordre is None: neuf=[f for f in L if (f['an'] or 0)>=auj.year-1]; S[k]=neuf+S[k]+[f for f in L if f not in neuf]; continue      # la suite qui vient de sortir ouvre la case
            S[k]+=L
        for k in ordre or():
            ok={i for a in((k,'classiques') if k=='disney' else (k,)) for i in W.get(a) or[]}-non[k]-pris; pris|=ok; S[k]+=[f for f in I if f['id'] in ok]; S[k].sort(key=lambda f:(V.get(f['id'],999),-f['p'],f['id']))
        out|=S
    return out
def par_age(I):
    """{palier: titres} : les plus connus d'abord, un film puis une série. Un titre sans âge connu n'y est pas."""
    out={}
    for k,_,(a,b) in PALIERS:
        L=[f for f in I if a<=AGES.get(f['id'],0)<=b]; out[k]=[f for z in itertools.zip_longest(*([f for f in L if f['type']==t][:70] for t in('movie','series'))) for f in z if f]
    return out
QN='fragment F on MovieOrShow{id '+QO[QO.index('objectType'):-5]+'}'
def lots(L):
    """Fiches complètes de ces titres, soixante par requête. Un lot en panne est seulement sauté."""
    manque=[f for f in L if f['id'] not in NUM][:25]; out={}
    for f in manque:
        try: jw({'searchQuery':f['name'],'objectTypes':['MOVIE' if f['type']=='movie' else 'SHOW']},n=10)
        except Exception as e: print('numéro introuvable',f['name'],repr(e)[:60])
    L=[f['id'] for f in L if f['id'] in NUM]
    for a in range(0,len(L),60):
        try:
            d=json.loads(http('https://apis.justwatch.com/graphql',{'query':'{'+' '.join(f'a{k}:node(id:"{NUM[i]}"){{...F}}' for k,i in enumerate(L[a:a+60]))+'}'+QN},essais=3)).get('data') or {}
            for k,i in enumerate(L[a:a+60]):
                if (d.get(f'a{k}') or {}).get('content'): out[i]=d[f'a{k}']
        except Exception as e: print('lot de fiches en panne',a,repr(e)[:100])
    return out
def visible(x): return any(o['monetizationType'] in('FLATRATE','FREE','ADS','RENT','BUY','FLATRATE_AND_BUY') for o in x.get('offers') or [])
def fiche_case(f,x,plats,NOM,ici=None):
    """Une affiche de case : plateformes sur la première ligne, résumé court, grande image. La grille de la télé ne montre que le titre et « releaseInfo » : la première plateforme y est donc écrite aussi."""
    m=mini(f); m['name']=PROPRES.get(f['id'],m['name']); k=x['content']; S=[NOM[p] for p in sorted(plats(x),key=lambda p:p!=ici)[:3]]; r=re.sub(r'\s+',' ',k.get('shortDescription') or '').strip(); bd=(k.get('backdrops') or [{}])[0].get('backdropUrl')
    if len(r)>300: r=r[:299].rsplit(' ',1)[0].rstrip(' ,;:.–-')+'…'
    if S: m['releaseInfo']=' · '.join(z for z in(m['releaseInfo'],S[0]) if z)
    m['description']='\n'.join(z for z in('📺 '+' · '.join(S) if S else '',r) if z)
    if not m['description']: del m['description']
    if bd: m['background']=IMG+bd
    n=(k.get('scoring') or {}).get('imdbScore')
    if n: m['imdbRating']=str(n)
    return m
def publiee(k):
    """La case telle qu'elle est en ligne, pour remplacer ce qu'une panne empêche de refaire."""
    try: return json.loads(http(SITE+f'kids/catalog/movie/{k}.json',essais=2)).get('metas') or []
    except Exception: return []
def chaines(I,plats,NODE):
    """Les plus suivis de chaque service, un film puis une série. Un titre n'est que sur une chaîne : la moins fournie choisit la première."""
    trouve=retrouver(I); non={f['id'] for z in ecrits()['chaines'][1] if (f:=trouve(z))}; ok={f['id']:f for f in I if f['id'] not in non}; C={}
    for k,_,p,code in CHAINES:
        D=[]
        for ot in('MOVIE','SHOW'):
            pts=collections.defaultdict(float)
            for s,v in(('TRENDING',1.0),('POPULAR',.8)):
                try: L=jwo({'objectTypes':[ot],'packages':[code],'monetizationTypes':['ADS','FREE','FLATRATE'],'genres':['fml']},s)
                except Exception as e: print('chaîne en panne',k,ot,s,repr(e)[:80]); continue
                for r,x in enumerate(L):
                    i=ident(x['content'])
                    if i not in ok or p not in plats(x) or (x.get('us') or {}).get('ageCertification') in('PG-13','TV-14'): continue
                    n=(x['content']['scoring'] or {}).get('imdbScore'); NODE[i]=x; pts[i]+=v*(100-r)/100*(1 if 'ani' in genres(x['content']) else .5)*(1 if not n or n>=6 else .6 if n>=5 else .3)      # dessins animés et titres bien notés d'abord
            D.append(sorted(pts,key=lambda i:(-pts[i],i)))
        C[k]=[i for z in itertools.zip_longest(*D) for i in z if i]
        if len(C[k])<MINI: C[k]=[m['id'] for m in publiee(k) if m['id'] in ok]; print('chaîne reprise de la version en ligne :',k,len(C[k]))
    pris=set(); out={}
    for k in sorted(C,key=lambda k:(len(C[k]),k)): out[k]=[ok[i] for i in C[k] if i not in pris][:40]; pris|={f['id'] for f in out[k]}
    print('chaînes, titres trouvés :',{k:len(L) for k,L in C.items()}); return out
def collections_kids(I,G,vogue,NODE,plats,NOM,auj):
    """Toutes les cases, avec leurs fiches complètes. I : sans les titres « Pour les grands », G : {case des grands: titres}."""
    t=time.time(); C=chaines(I,plats,NODE); M=mondes(I,auj,vogue); T=M|G|C|par_age(I)
    besoin={f['id']:f for L in T.values() for f in L if f['id'] not in NODE}; X=NODE|lots(list(besoin.values())); vieux={}; out={}
    if any(i not in X for i in besoin): vieux={m['id']:m for k in T for m in publiee(k)}      # fiches manquantes : celles de la version en ligne
    theme={z[0] for z in MONDES}; age={z[0] for z in PALIERS}; ici={z[0]:z[2] for z in CHAINES}      # dans la case d'une chaîne, cette chaîne est citée la première
    for k,L in T.items():
        R=[(fiche_case(f,X[f['id']],plats,NOM,ici.get(k)) if f['id'] in X else vieux.get(f['id']) or mini(f),f['id'] not in X or visible(X[f['id']])) for f in L]
        if k in theme or k in age: R=[z for z in R if z[1]][:PLAFOND if k in theme else 80]      # un thème ne montre que ce qui se trouve en France ; un studio le met à la fin
        out[k]=[m for m,v in(R if k in G else sorted(R,key=lambda z:not z[1]))]
    print('collections Kids :',round(time.time()-t),'s,',len(besoin),'fiches demandées,',sum(i not in X for i in besoin),'manquantes'); return out
def run(w,now,plats,NOM,note,habiller=lambda L,s=None:0):
    A=lire(INDEX,{}); garde=A.get('maj') or '2000-01-01'
    try:                                     # la liste publiée le matin même évite de tout refaire le soir
        B=json.loads(http(SITE+'kids/index.json',essais=2))
        if B['maj']>garde: A={'maj':B['maj'],'titres':[ample(x) for x in B['titres']]}
    except Exception as e: print('liste publiée absente',repr(e)[:80])
    NUM.update(lire(NUMEROS,{}))
    try: AGES.update(json.loads(http(SITE+'kids/ages.json',essais=2)))
    except Exception as e: print('âges publiés absents',repr(e)[:80])
    try: NUM.update(json.loads(http(SITE+'kids/numeros.json',essais=2)))
    except Exception as e: print('numéros publiés absents',repr(e)[:80])
    age=(now.date()-now.date().fromisoformat(A.get('maj') or garde)).days
    if age>=1 or len(A.get('titres') or [])<2400 or len(AGES)<1500:
        try:
            I=construire(now.year)
            if len(I)<2000: raise RuntimeError(f'index trop court : {len(I)}')
            A={'maj':now.date().isoformat(),'titres':I}
            if (now.date()-now.date().fromisoformat(garde)).days>=7 or garde==A['maj']: garder(INDEX,A); garder(NUMEROS,{f['id']:NUM[f['id']] for f in I if f['id'] in NUM})
        except Exception as e:
            if not A.get('titres'): raise
            print('index enfants gardé tel quel :',e)
    for f in A['titres']: f['id']=VRAIS.get(f['id'],f['id'])
    I=[f for f in completer(A['titres']) if norm(f['name']) not in RETIRER and f['id'] not in RETIRER and (f['an'] or 0)<=now.year]; trouve=retrouver(I); G={k:[f for z in L if (f:=trouve(z))] for k,L in pour_les_grands().items()}; grands={f['id'] for L in G.values() for f in L}; J=[f for f in I if f['id'] not in grands]; K,U,vogue,NODE=lignes(J,now.year,plats,NOM,note,now.date()); n=recherche(I,w) if FIXE else 0
    U={k:U[k] for k,_,_ in ANCIENNES}|collections_kids(J,G,vogue,NODE,plats,NOM,now.date())
    print('kids :',len(I),'titres,',n,'recherches,',{k:len(v) for k,v in K.items()})
    if min(len(v) for v in K.values())<8: raise RuntimeError('Kids trop maigre')
    print('cases :',{k:len(v) for k,v in U.items()})
    if min(len(v) for v in U.values())<3: raise RuntimeError('case Kids vide')
    n_logos=habiller([m for L in K.values() for m in L]); n_logos+=habiller([m for r in range(max(map(len,U.values()))) for L in U.values() for m in L[r:r+1]],45)      # quarante-cinq secondes de logos nouveaux au plus par calcul, le haut des cases d'abord : le reste vient aux calculs suivants
    for k,L in U.items(): w(f'kids/catalog/movie/{k}.json',{'metas':L})
    w('kids/manifest.json',{'id':'fr.maxndash.kids','version':'1.6.0','name':'Accueil Kids','description':'Films et dessins animés pour enfants.','resources':['catalog'],'types':['movie','series'],'idPrefixes':['tt','tmdb:'],
      'catalogs':[{'type':'movie','id':'films','name':'Films pour enfants','showInHome':True},{'type':'series','id':'dessins-animes','name':'Dessins animés','showInHome':True},{'type':'series','id':'petits','name':'Pour les petits','showInHome':True}]+[{'type':'movie','id':z[0],'name':z[1],'showInHome':False} for z in MONDES+UNIVERS+CHAINES+PALIERS+PLUS_GRANDS+ANCIENNES]+[{'type':'movie','id':'recherche','name':'Films et dessins animés','showInHome':False,'extra':[{'name':'search','isRequired':True}]}]*FIXE})
    print('âges connus :',sum(f['id'] in AGES for f in I),'sur',len(I),dict(sorted(collections.Counter(AGES.get(f['id'],0) for f in I).items()))); w('kids/ages.json',{f['id']:AGES[f['id']] for f in I if f['id'] in AGES})
    T=[compact(f) for f in I]; w('kids/index.json',{'maj':A['maj'],'titres':T}); w('kids/numeros.json',{f['id']:NUM[f['id']] for f in I if f['id'] in NUM})
    try: w('kids/recherche.bin',preparer(T))
    except Exception as e: print('PANNE recherche préparée : le serveur lira index.json',repr(e)[:120])
    w('kids/catalog/movie/films.json',{'metas':K['movie']}); w('kids/catalog/series/dessins-animes.json',{'metas':K['series']}); w('kids/catalog/series/petits.json',{'metas':K['petits']})
    return {'titres':len(I),'recherches':n,'index':A['maj'],'cases':{k:len(v) for k,v in U.items()},'logos':n_logos}
