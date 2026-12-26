# main() de generer.py de bout en bout, sans réseau : sources remplacées par des titres inventés
import sys,os,json,types,shutil,datetime
RACINE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
shutil.rmtree('/tmp/gen',ignore_errors=True); shutil.copytree(RACINE,'/tmp/gen',ignore=shutil.ignore_patterns('.git','essais')); os.chdir('/tmp/gen'); sys.path.insert(0,'/tmp/gen'); sys.argv=['generer.py','public']
import commun; n=[0]
def fic(i,t): return {'id':i if i.startswith('tt') else 'tt77'+i[5:],'imdb_id':i if i.startswith('tt') else 'tt77'+i[5:],'logo':'','description':'d'}
def http(u,data=None,t=60,essais=5):
    n[0]+=1
    if '/meta/' in u:
        i=u.split('/')[-1][:-5]; return json.dumps({'meta':None if i in('tt5000003','tt5000004') else fic(i,0)}).encode()
    if 'manifest.json' in u: return json.dumps({'catalogs':[]}).encode()
    raise RuntimeError('réseau '+u[:60])
commun.http=http; commun.time.sleep=lambda s:0
src=open('generer.py',encoding='utf8').read().rsplit('main()',1)[0]; M=types.ModuleType('g'); exec(compile(src,'generer.py','exec'),M.__dict__); M.http=http; M.time.sleep=lambda s:0
def X(i,mv=True): return {'objectId':i,'objectType':'MOVIE' if mv else 'SHOW','content':{'title':f'Titre {i}','originalTitle':'','originalReleaseYear':2024,'runtime':100,'shortDescription':'Résumé.','genres':[{'shortName':'drm','translation':'Drame'}],'productionCountries':['FR'],'externalIds':{'imdbId':f'tt{5000000+i}','tmdbId':str(i)},'scoring':{'imdbScore':7.6,'imdbVotes':9000},'posterUrl':'/p','backdrops':[{'backdropUrl':'/b'}],'credits':[{'name':'R'}]},'offers':[{'monetizationType':'FLATRATE','availableTo':None,'package':{'clearName':'Netflix'}},{'monetizationType':'FLATRATE','availableTo':None,'package':{'clearName':'Canal+'}}]}
now=M.NOW; M.tops=lambda:{'movie':{'netflix':{str(i):i for i in range(1,11)}},'series':{'netflix':{str(i):i for i in range(1,11)}}}
M.jw=lambda f,s='POPULAR',n=50:[X(i+(0 if 'MOVIE' in f.get('objectTypes',['MOVIE']) else 500),'MOVIE' in f.get('objectTypes',['MOVIE'])) for i in range(1,41)]
M.jwp=lambda f,p:M.jw(f); M.tele=lambda:{i:{'x':X(i),'d':[(now+datetime.timedelta(days=(i%6)+1,hours=1),now+datetime.timedelta(days=(i%6)+1,hours=3),'TF1')],'t':f'Titre {i}'} for i in range(60,75)}
class R(dict):
    netflix='2026-12-20'
    def __call__(s,*a): return None
M.classements.charger=lambda *a:R(); M.chaines.lire_tops=lambda N,T:({},set(),set())
def nv(NOW,cache,NOM,MAJ,meta,deja): L=[meta(X(i),'movie') for i in range(100,130)]; return {'movie/nouveau':L,'movie/nouveau-films':L[:20],'series/nouveau-series':[meta(X(700+i,False),'series') for i in range(12)],'movie/derniere-chance':L[5:]},{'movie/nouveau-films':'N','series/nouveau-series':'N','movie/derniere-chance':'D'}
M.nouveautes.run=nv; M.genres.run=lambda NOW,cache,jwp,plats,q,meta,NOM,deja:({'movie/drame-films':[meta(X(i),'movie') for i in range(200,230)]},{'movie/drame-films':'Drame'}); M.catalogue_fr=lambda d:{'series/animes-moment':[],'movie/pepites':[]}
M.kids.run=lambda w,*a:{'titres':1}; M.nika.run=lambda w,*a:{'x':1}
json.dump({'2026-12-01':{'movie':[],'series':[]}},open('donnees/historique.json','w')); M.histo.clear(); M.histo.update({'2026-12-01':{'movie':[],'series':[]}})
import io,contextlib; b=io.StringIO()
with contextlib.redirect_stdout(b): M.main()
E=json.load(open('public/etat.json')); print('ok   programme entier terminé, pannes :',E['pannes'],'| requêtes',n[0]); I=json.load(open('donnees/identifiants.json')); print('numéros',I)
F=[f for d,_,g in os.walk('public/catalog') for f in g]; t=json.load(open('public/catalog/movie/top-france-films.json'))['metas']; print('ok  ' if 'tt5000003' not in json.dumps([json.load(open(os.path.join(d,f))) for d,_,g in os.walk('public/catalog') for f in g]) and 'tt773' in json.dumps(t) else 'RATÉ','mauvais numéro absent partout'); print('ok  ' if not any(k[0]=='_' for m in t for k in m) else 'RATÉ','champs internes retirés',len(F),'listes')
