"""Outils partagés : réseau, texte, écriture, secours."""
import json,os,re,sys,time,unicodedata,urllib.error,urllib.request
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
        if isinstance(o,bytes): open(p,'wb').write(o); return
        with open(p,'w',encoding='utf-8') as f: json.dump(o,f,ensure_ascii=False,separators=(',',':'))
    return w
def lire(p,defaut):
    try: return json.load(open(p,encoding='utf-8'))
    except Exception: return defaut
def garder(p,o):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p,'w',encoding='utf-8') as f: json.dump(o,f,ensure_ascii=False,indent=0,separators=(',',':'))
def secours(w,dossier):
    """Une source est en panne : on republie la version en ligne au lieu de casser l'addon."""
    m=json.loads(http(SITE+dossier+'/manifest.json')); w(dossier+'/manifest.json',m)
    for c in m['catalogs']:
        if any(e.get('isRequired') for e in c.get('extra',[])): continue
        p=f"{dossier}/catalog/{c['type']}/{c['id']}.json"; w(p,json.loads(http(SITE+p)))
