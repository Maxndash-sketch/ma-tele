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
    if 'postersplus' in u: return b'x'*(7000 if 'tt5000007' in u else 60000)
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
ENF=[{'id':f'tt{6000000+i}','type':'movie','name':f'Enfant {i}'} for i in range(12)]+[{'id':'tt9000001','type':'series','name':'Animé pour enfants'},{'id':'tt0133295','type':'series','name':"Maya l'abeille"}]
def kids_faux(w,*a):
    for k in {s for _,_,S in M.famille.DESSINS for s in S}: w(f'kids/catalog/{k}.json',{'metas':ENF})
    return {'titres':1}
def nika_faux(w,*a): w('nika/index.json',{'titres':[[f'tt{9000000+i}','s','x',2000,'',0,[]] for i in range(2100)]+[['tt0133295','s','Maya',1975,'',0,[]]]}); return {'x':1}
# titres choisis à la main : un visible, un sans offre en France, un animé, et des titres absents de la liste enfants
CHOIX=[l.split()[0] for l in open('donnees/enfant-plus.txt',encoding='utf-8') if l.startswith('tt')][:3]
def lots_faux(L): return {f['id']:{'objectType':'MOVIE','content':{'title':f['name'],'originalReleaseYear':2016,'shortDescription':'Résumé.','genres':[{'shortName':'ani'}],'productionCountries':['JP'] if f['id']==CHOIX[2] else ['US'],'externalIds':{'imdbId':f['id']},'posterUrl':'/p','backdrops':[]},'offers':[] if f['id']==CHOIX[1] else [{'monetizationType':'FLATRATE','availableTo':None,'package':{'clearName':'Disney Plus'}}]} for f in L}
M.kids.lots=lots_faux; kf=kids_faux
def kids_faux(w,*a): w('kids/index.json',{'titres':[[m['id'],m['type'][0],m['name'],2016,'/p',1] for m in ENF]+[[i,'m',f'Choisi {n}',2016,'/p',1] for n,i in enumerate(CHOIX)]}); return kf(w,*a)
M.kids.run=kids_faux; M.nika.run=nika_faux; X0=X
def X(i,mv=True):
    x=X0(i,mv)
    if i in(7,507): x['content'].update(genres=[{'shortName':'ani','translation':'Animation'}],productionCountries=['JP'],title=f'Animé {i}')
    return x
# cinéma : 30 films vraiment disponibles, une précommande (deux boutiques), une sortie annoncée pour plus tard, une sortie directe en vidéo, un vieux film
def J(n): return (now.date()-datetime.timedelta(days=n)).isoformat()
def boutiques(n,ouvert,sortie,types=('RENT','BUY')): return [{'monetizationType':t,'dateCreated':J(sortie) if k==0 else J(ouvert),'availableFromTime':J(sortie)+'T07:00:00Z' if k==0 else J(ouvert)+'T10:00:00Z','availableTo':None,'retailPrice':'4,99\xa0€' if t=='RENT' else '13,99\xa0€','package':{'shortName':f'b{k}','clearName':f'Boutique {k}'}} for k in range(n) for t in types]
def V(i,titre,sortie,offres,votes=90000,pays='US'): x=X0(i); x['offers']=offres; x['content'].update(title=titre,originalReleaseDate=J(sortie),productionCountries=[pays],scoring={'imdbScore':7.1,'imdbVotes':votes}); return x
FILMS=[V(900+i,f'Film de salle {i}',150,boutiques(6,20+i,150)) for i in range(30)]+[V(950,'Précommande',20,boutiques(2,18,20,('BUY',))),V(956,'Compris Prime',200,boutiques(1,60,200,('BUY',))+[{'monetizationType':'FLATRATE','dateCreated':J(60),'availableFromTime':None,'availableTo':None,'retailPrice':None,'package':{'shortName':'prv','clearName':'Amazon Prime Video'}}]),V(951,'Pas encore ouvert',100,boutiques(6,-12,100)),V(952,'Direct vidéo',150,boutiques(6,30,150),900),V(953,'Vieux film',900,boutiques(6,700,900)),V(954,'Petit film vu en salle',150,boutiques(6,30,150),900),V(955,'Film au cinéma seulement',10,[{'monetizationType':'CINEMA','dateCreated':J(10),'availableFromTime':None,'availableTo':None,'retailPrice':None,'package':{'shortName':'mk2','clearName':'mk2'}}])]
M.cinema.gql=lambda q,v:{'popularTitles':{'pageInfo':{'endCursor':None,'hasNextPage':False},'edges':[{'node':x} for x in (FILMS if 'RENT' in v['f']['monetizationTypes'] else FILMS[-2:])]}}
json.dump({'2026-12-01':{'movie':[],'series':[]}},open('donnees/historique.json','w')); M.histo.clear(); M.histo.update({'2026-12-01':{'movie':[],'series':[]}})
import io,contextlib; b=io.StringIO()
with contextlib.redirect_stdout(b): M.main()
E=json.load(open('public/etat.json')); print('ok   programme entier terminé, pannes :',E['pannes'],'| requêtes',n[0]); I=json.load(open('donnees/identifiants.json')); print('numéros',I)
F=[f for d,_,g in os.walk('public/catalog') for f in g]; t=json.load(open('public/catalog/movie/top-france-films.json'))['metas']; print('ok  ' if 'tt5000003' not in json.dumps([json.load(open(os.path.join(d,f))) for d,_,g in os.walk('public/catalog') for f in g]) and 'tt773' in json.dumps(t) else 'RATÉ','mauvais numéro absent partout'); print('ok  ' if not any(k[0]=='_' for m in t for k in m) else 'RATÉ','champs internes retirés',len(F),'listes')

lis=lambda p:json.load(open('public/'+p)); m1,m2=lis('manifest.json'),lis('sans-animes/manifest.json'); tt=lambda d:{m['name'] for q,_,g in os.walk('public/'+d+'catalog') for f in g for m in json.load(open(os.path.join(q,f)))['metas']}
A,B=tt(''),tt('sans-animes/'); print('ok  ' if any('Animé' in x for x in A) and not any('Animé' in x for x in B) else 'RATÉ','animés présents dans Ma télé, absents de la version sans animés')
print('ok  ' if "Maya l'abeille" in B and 'Enfant 3' in B else 'RATÉ','dessins animés pour enfants présents, exception gardée')
i1,i2=[c['id'] for c in m1['catalogs']],[c['id'] for c in m2['catalogs']]; print('ok  ' if m2['id']==m1['id'] and [c for c in i1 if not M.famille.retiree('x/'+c) and c!='animes-moment']==[c for c in i2 if c[:3]!='da-'] and len([c for c in i2 if c[:3]=='da-'])==len(M.famille.DESSINS) else 'RATÉ','même addon, mêmes listes dans le même ordre, plus',len([c for c in i2 if c[:3]=='da-']),'listes de dessins animés')
print('ok  ' if all((c.get('showInHome') or os.path.exists(f"public/sans-animes/catalog/{c['type']}/{c['id']}/genre=Tout.json")) for c in m2['catalogs']) and not any(k[0]=='_' for q,_,g in os.walk('public/sans-animes/catalog') for f in g for m in json.load(open(os.path.join(q,f)))['metas'] for k in m) else 'RATÉ','listes cachées de l’accueil partout, champs internes retirés')
c1,c2=[lis(f'catalog/movie/{k}.json')['metas'] for k in('cine-maison','cine-maison-recents')]; nom={m['name'] for m in c1}
print('ok  ' if len(c1)==32 and 'Compris Prime' in nom and 'Petit film vu en salle' in nom and not nom&{'Précommande','Pas encore ouvert','Direct vidéo','Vieux film','Film au cinéma seulement'} else 'RATÉ','ciné à la maison : seulement des films déjà visibles',len(c1),nom&{'Précommande','Pas encore ouvert','Direct vidéo','Vieux film','Film au cinéma seulement'})
print('ok  ' if c2[0]['name']=='Film de salle 0' and 'En location dès 4,99 €' in c2[0]['description'] and 'chez toi depuis' in c2[0]['releaseInfo'] and 'cinema' not in E['pannes'] else 'RATÉ','ciné à la maison : derniers arrivés d’abord, prix et date',c2[0]['releaseInfo'],'|',c2[0]['description'].split('\n')[:2])
g={(s['type'],s['catalogId']) for k in 'gf' for c in json.load(open('collections.json'))['jeux'][k] if c['id']=='a-decouvrir' for f in c['folders'] for s in f['catalogSources'] if s['addonId']=='fr.maxndash.matele'}; pub={(c['type'],c['id']) for c in m1['catalogs']}&{(c['type'],c['id']) for c in m2['catalogs']}
print('ok  ' if {x for x in g if 'cine' in x[1]}<=pub else 'RATÉ','les deux listes de la case sont publiées, avec et sans animés'); print('ok  ' if all(os.path.exists('images/'+f['coverImageUrl'].split('/images/')[1]) for k in 'gf' for c in json.load(open('collections.json'))['jeux'][k] for f in c['folders'] if '/ma-tele/images/' in (f.get('coverImageUrl') or '')) else 'RATÉ','toutes les images des cases existent')
pr=[m['id'] for m in lis('sans-animes/catalog/movie/da-princesses.json')['metas']]; print('ok  ' if CHOIX[0] in pr and not {CHOIX[1],CHOIX[2]}&set(pr) and 'tt6000003' in pr and len(pr)==len(set(pr)) else 'RATÉ','titres ajoutés à la main : visible gardé, sans offre et animé écartés, aucun doublon',len(pr))
# âge de départ : règle automatique, corrections à la main, paliers sans titre commun
KD=M.famille.kids; nd=lambda i,t,us,g,d=90,film=True:{'objectType':'MOVIE' if film else 'SHOW','us':{'ageCertification':us},'content':{'title':t,'originalReleaseYear':2010,'runtime':d,'ageCertification':'TP','genres':[{'shortName':x} for x in g],'externalIds':{'imdbId':i}}}
N=[KD.niveau(x) for x in(nd('tt1','Un film doux','G',['ani','fml']),nd('tt2','Aventure animée','PG',['ani','fml','act']),nd('tt3','Aventure animée longue','PG',['ani','fml'],115),nd('tt4','Peppa Pig','TV-Y',['ani','fml'],5,False),nd('tt5','Série bagarre','TV-Y7',['ani','act'],22,False),nd('tt6','Film en vrais décors','PG',['fml','fnt']),nd('tt7','Dessin animé qui fait peur','PG',['ani','hrr']),nd('tt0245429','Le Voyage de Chihiro','PG',['ani'],125))]
print('ok  ' if N==[4,5,6,3,7,7,7,8] else 'RATÉ','âges de départ',N); KD.AGES.clear(); KD.AGES.update({f'tt{i}':3+i%7 for i in range(1,71)}); PA=KD.par_age([{'id':f'tt{i}','type':'movie' if i%2 else 'series','name':f'T{i}'} for i in range(1,71)]); tous=[f['id'] for L in PA.values() for f in L]; print('ok  ' if len(tous)==len(set(tous))==60 and all(9!=KD.AGES[i] for i in tous) else 'RATÉ','paliers sans titre commun, trop grands écartés',{k:len(L) for k,L in PA.items()})
# affiche vide sur la télé : le titre quitte les listes, les autres restent
z=[{'id':f'tt500000{i}','type':'movie','name':f'V{i}'} for i in range(5,10)]; M.cache.clear(); M.habiller(z); M.ecrivain('public')('essai/vide.json',{'metas':z}); v=[m['id'] for m in json.load(open('public/essai/vide.json',encoding='utf8'))['metas']]
print('ok  ' if len(v)==4 and 'tt5000007' not in v else 'RATÉ','affiche vide retirée',v)
