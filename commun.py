"""Outils partagés : réseau, texte, écriture, secours."""
import json,os,re,sys,time,unicodedata,urllib.error,urllib.request,zlib
SITE='https://maxndash-sketch.github.io/ma-tele/'
UA={'User-Agent':'ma-tele-addon (usage personnel)','Accept':'application/json'}
DERNIER={}
def http(u,data=None,t=60,essais=5):
    """Requête polie : au plus une par seconde vers JustWatch, et on attend quand un site répond « trop de requêtes »."""
    h=dict(UA); hote=u.split('/')[2]
    if data is not None: data=json.dumps(data).encode(); h['content-type']='application/json'
    for i in range(essais):
        if 'justwatch' in hote: time.sleep(max(0,DERNIER.get(hote,0)+1.1-time.time())); DERNIER[hote]=time.time()
        try: return urllib.request.urlopen(urllib.request.Request(u,data,h),timeout=t).read()
        except urllib.error.HTTPError as e:
            err=e
            if e.code==429:
                p=e.headers.get('Retry-After') or ''; p=min(120,int(p) if p.isdigit() else 25*(i+1)); print('429',hote,'pause',p,'s',flush=True); time.sleep(p)
            elif e.code in(400,404,422): raise
            else: time.sleep(3*(i+1))
        except Exception as e: err=e; time.sleep(3*(i+1))
    raise err
def sans_accent(s): return ''.join(c for c in unicodedata.normalize('NFD',(s or '').replace('œ','oe').replace('Œ','Oe').replace('æ','ae')) if not unicodedata.combining(c))
def norm(s): return re.sub(r'[^a-z0-9]+',' ',sans_accent(s).lower()).strip()
def ecrivain(out):
    def w(p,o):
        p=os.path.join(out,p); os.makedirs(os.path.dirname(p) or '.',exist_ok=True)
        if isinstance(o,dict) and isinstance(o.get('metas'),list):      # titres sans aucune image large : la télé n'en montre qu'un rectangle noir (generer.sans_image)
            R=[m for m in o['metas'] if not m.get('_vide')]
            if len(R)<len(o['metas']) and len(R)>=3: o={**o,'metas':R}
        if isinstance(o,bytes): open(p,'wb').write(o); return
        with open(p,'w',encoding='utf-8') as f: json.dump(o,f,ensure_ascii=False,separators=(',',':'))
    return w
def lire(p,defaut):
    try: return json.load(open(p,encoding='utf-8'))
    except Exception: return defaut
def garder(p,o):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p,'w',encoding='utf-8') as f: json.dump(o,f,ensure_ascii=False,indent=0,separators=(',',':'))
def masquer(out):
    """Listes réservées aux cases des collections. L'application mobile stable (1.0.1) ignore « showInHome » : un genre obligatoire les cache partout.
    Les collections les appellent avec genre=Tout ; l'ancienne adresse reste valable."""
    n=0
    for d in('','kids/','nika/','sans-animes/'):
        p=os.path.join(out,d+'manifest.json'); m=lire(p,None)
        for c in (m or {}).get('catalogs') or []:
            if c.get('showInHome') is not False or any(e.get('isRequired') and e['name']!='genre' for e in c.get('extra',[])): continue
            c['extra']=[{'name':'genre','isRequired':True,'options':['Tout']}]; b=os.path.join(out,f"{d}catalog/{c['type']}/{c['id']}")
            x=lire(b+'.json',{'metas':[]}); os.makedirs(b,exist_ok=True); json.dump(x,open(b+'/genre=Tout.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':')); n+=1
        if m: json.dump(m,open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
    print('listes masquées :',n)
IDENTIFIANTS='donnees/identifiants.json'; VRAIS=lire(IDENTIFIANTS,{})      # {'series|tt36673540':'tt22181250'} : numéros IMDb de JustWatch inconnus de TMDB, remplacés par le bon
def vrai(typ,i): return VRAIS.get(f'{typ}|{i}',i)
# animés : dessins animés produits en Asie sans pays occidental, titres de la recherche Nika, et corrections à la main (donnees/animes.txt)
ASIE={'JP','KR','CN','TW'}; OUEST={'US','GB','CA','AU','NZ','IE','FR','BE','LU','CH','ES','IT','DE','AT','NL','DK','SE','NO','FI'}
AMAIN={l.split()[1]:l[0]=='+' for l in (open('donnees/animes.txt',encoding='utf-8') if os.path.exists('donnees/animes.txt') else []) if l[:2] in('+ ','- ')}
def est_anime(i,c,connus=()):
    if i in AMAIN: return AMAIN[i]
    p=set(c.get('productionCountries') or []); return i in connus or (any(g.get('shortName')=='ani' for g in c.get('genres') or []) and bool(p&ASIE) and not p&OUEST)
# titres français écrits à la main, pour les listes Kids et pour la base des conseils
NOMS={'tt14413964':'Sœurs de sort','tt1307224':'Kid vs. Kat','tt0487849':'Pocoyo','tt0096657':'Mr Bean','tt8009622':'Twelve Forever','tt1556079':'Futari wa Pretty Cure Max Heart','tt15837338':"La Pat' Patrouille : La Super Patrouille, le film"}
PROPRES={'tt20917668':'Mermaid Magic','tt14734616':'Mush-Mush et les Champotes','tt12844622':'Santiago des mers','tt36122656':'Wylde Pak','tt11112140':'Dragons : Retrouvailles','tt12015692':"Sirocco et le Royaume des courants d'air"}      # titres que JustWatch laisse en langue étrangère
def pixels(b):
    """Points (rouge, vert, bleu, opacité) d'une petite image PNG à 8 bits, sans rien installer."""
    if b[:8]!=b'\x89PNG\r\n\x1a\n': raise ValueError('pas un PNG')
    p=8; d=b''; pal=tr=b''
    while p<len(b):
        n=int.from_bytes(b[p:p+4],'big'); t=b[p+4:p+8]; v=b[p+8:p+8+n]; p+=12+n
        if t==b'IHDR': l,h=int.from_bytes(v[:4],'big'),int.from_bytes(v[4:8],'big'); bits,ct,entrelace=v[8],v[9],v[12]
        elif t==b'PLTE': pal=v
        elif t==b'tRNS': tr=v
        elif t==b'IDAT': d+=v
    if entrelace or (bits!=8 and not(ct==3 and bits in(1,2,4))): raise ValueError('PNG particulier')
    c={0:1,2:3,3:1,4:2,6:4}[ct]; w=(l*c*bits+7)//8; d=zlib.decompress(d); av=bytearray(w); R=[]
    for y in range(h):
        f=d[y*(w+1)]; x=bytearray(d[y*(w+1)+1:(y+1)*(w+1)])
        for i in range(w):
            a=x[i-c] if i>=c else 0; u=av[i]; e=av[i-c] if i>=c else 0
            if f==1: q=a
            elif f==2: q=u
            elif f==3: q=(a+u)//2
            elif f==4: z=a+u-e; A,U,E=abs(z-a),abs(z-u),abs(z-e); q=a if A<=U and A<=E else u if U<=E else e
            else: q=0
            x[i]=(x[i]+q)&255
        av=x
        for i in range(l):
            if ct==3:
                k=x[i] if bits==8 else x[i*bits//8]>>(8-bits-i*bits%8)&((1<<bits)-1); R.append((*pal[3*k:3*k+3],tr[k] if k<len(tr) else 255))
            else:
                z=x[i*c:i*c+c]; R.append((z[0],)*3+((z[1] if ct==4 else 255),) if ct in(0,4) else (*z[:3],z[3] if ct==6 else 255))
    return R
def sombre(u):
    """1 si un logo TMDB est presque entièrement noir (illisible sur fond noir), 0 sinon, None si on ne sait pas."""
    if 'image.tmdb.org' not in u or not u.endswith('.png'): return 0
    try: P=[p for p in pixels(http(re.sub(r'/t/p/[^/]+/','/t/p/w92/',u),t=15,essais=1)) if p[3]>150]
    except urllib.error.HTTPError as e: return 0 if e.code==404 else None
    except ValueError: return 0
    except Exception: return None
    return int(len(P)>20 and sum(max(p[:3])<85 for p in P)>.88*len(P))
def secours(w,dossier):
    """Une source est en panne : on republie la version en ligne au lieu de casser l'addon."""
    m=json.loads(http(SITE+dossier+'/manifest.json')); w(dossier+'/manifest.json',m)
    for c in m['catalogs']:
        if any(e.get('isRequired') and e['name']=='search' for e in c.get('extra',[])): continue
        p=f"{dossier}/catalog/{c['type']}/{c['id']}.json"; w(p,json.loads(http(SITE+p)))
