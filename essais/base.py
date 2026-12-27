# la base des conseils avec des titres inventés : drapeau « animé » (python3 essais/generer.py d'abord : il prépare /tmp/gen)
import os,sys,json,datetime,shutil
os.chdir('/tmp/gen'); sys.path.insert(0,'/tmp/gen')
import numpy as np, base
rng=np.random.default_rng(1); base.sens=lambda T:rng.normal(size=(len(T),32)).astype(np.float32)
def t(i,an,p): return {'objectId':i,'objectType':'MOVIE' if i%2 else 'SHOW','content':{'title':f'T{i}','originalReleaseYear':2000+i%20,'runtime':90,'shortDescription':'Résumé','genres':[{'shortName':'ani' if an else 'drm','translation':'x'}],'productionCountries':p,'externalIds':{'imdbId':f'tt{5000000+i}','tmdbId':str(i)},'scoring':{'imdbScore':7.5,'imdbVotes':90000},'posterUrl':'/p','backdrops':[{'backdropUrl':'/b'}],'credits':[{'role':'DIRECTOR','name':f'D{i%9}'}]}}
X={}
for i in range(1,161): x=t(i,i%4==0,['JP'] if i%8==0 else ['US']); X[base.cle(x)]=x
now=datetime.datetime.now(datetime.timezone.utc); base.construire(now,X,set(X),{},{5000004,5000012},{'tt5000013'})
b=open('base/base.bin','rb').read(); h=np.frombuffer(b[:32],'<u4'); n,V,nt,nd=int(h[2]),int(h[3]),int(h[4]),int(h[5]); o=32+4*n; off=np.frombuffer(b[o:o+4*(n+1)],'<u4'); o+=4*(n+1)+4*nt+2*n*V*2+2*nt+2*nd*2; dr=np.frombuffer(b[o:o+n],'u1'); ids=np.frombuffer(b[32:32+4*n],'<u4')
A=set(json.load(open('base/animes.json'))); att={f'tt{5000000+i}' for i in range(8,161,8)}|{'tt5000013'}
print('ok  ' if A==att else 'RATÉ','liste des animés',len(A)); print('ok  ' if {f'tt{int(i):07d}' for i,d in zip(ids,dr) if d&8}==att else 'RATÉ','drapeau dans la base'); print('ok  ' if all((d&4>0)==(int(i)%2==1) for i,d in zip(ids,dr)) and all(d&1 for d in dr) else 'RATÉ','autres drapeaux intacts')
# thèmes, sagas et recommandations : ils rapprochent, sans changer le format du fichier
def voisins(i):
    b=open('base/base.bin','rb').read(); n,V,nt=(int(x) for x in np.frombuffer(b[8:20],'<u4')); ids=np.frombuffer(b[32:32+4*n],'<u4'); o=32+4*n+4*(n+1)+4*nt; vo=np.frombuffer(b[o:o+n*V*4],'<u2').reshape(n,V,2); k=int(np.where(ids==i)[0][0]); return [int(ids[a-1]) for a,_ in vo[k] if a],vo[k][:,1]
for x in X.values(): x['content']['credits']=[]      # ni réalisateur commun, ni résumé parlant : seuls les thèmes départagent
base.sens=lambda T:np.eye(200,dtype=np.float32)[np.arange(len(T))%200]
th={f'tt{5000000+i}':[['g:drama'],[]] for i in range(1,161)}; th|={'tt5000021':[['g:drama','g:fantasy','g:high fantasy'],['Q1']],'tt5000023':[['g:drama','g:fantasy','g:high fantasy'],[]],'tt5000025':[['g:drama'],['Q1']]}
base.construire(now,X,set(X),{},{5000004,5000012},{'tt5000013'},th,{'MOVIE31':['MOVIE51','inconnu'],'MOVIE11':[]}); a,s=voisins(5000021); print('ok  ' if a[:2]==[5000023,5000025] else 'RATÉ','même thème, puis même saga, en tête',a[:4]); print('ok  ' if s.max()<=2000 and all(x>=y for x,y in zip(s,s[1:])) else 'RATÉ','forces en ordre'); print('ok  ' if voisins(5000031)[0][0]==5000051 and voisins(5000051)[0][0]==5000031 else 'RATÉ','recommandation prise en compte dans les deux sens',voisins(5000031)[0][:3],voisins(5000051)[0][:3])
for i in (41,61): X[f'MOVIE{i}']['content']['credits']=[{'role':'DIRECTOR','name':'Seul'}]
for i in (42,62): X[f'SHOW{i}']['content']['credits']=[{'role':'DIRECTOR','name':n} for n in ('Invité',f'A{i}',f'B{i}')]
base.construire(now,X,set(X),{},{5000004,5000012},{'tt5000013'},th); print('ok  ' if voisins(5000041)[0][0]==5000061 and voisins(5000042)[0][0]!=5000062 else 'RATÉ','même réalisateur : compte pour un film, pas pour une série à plusieurs réalisateurs',voisins(5000041)[0][:2],voisins(5000042)[0][:3])
# affiches vides et autres montages : jamais conseillés ; un film familial ne mène pas à un film pour adultes
import base as BA; appels=[]; BA.poids=lambda u,tete=False:(appels.append(u),(0 if any(i in u for i in('tt5000071','tt5000073')) else None if 'tt5000075' in u else 1) if tete else 6000 if 'tt5000071' in u else 60000)[1]
shutil.rmtree('base-cache',ignore_errors=True); T=[(f'tt{5000000+i}','movie') for i in range(1,161)]; v=BA.affiches_vides(T,1000); a1=len(appels); BA.affiches_vides(T,1003); a2=len(appels)-a1; BA.affiches_vides(T,1010); a3=len(appels)-a1-a2
print('ok  ' if v=={'tt5000071'} and a1==162 and a2==1 and a3==3 else 'RATÉ','affiche vide confirmée deux fois, gardée en mémoire, panne non comptée',v,a1,a2,a3)
BA.poids=lambda u,tete=False:0 if tete else 6000; shutil.rmtree('base-cache',ignore_errors=True); print('ok  ' if BA.affiches_vides(T,1000)==set() else 'RATÉ','source en panne : rien n’est retiré')
X['MOVIE73']['content']['title']='Un film (version longue)'; X['MOVIE81']['content']['genres'].append({'shortName':'fml','translation':'x'}); X['MOVIE83']['content']['genres'].append({'shortName':'fml','translation':'x'}); base.construire(now,X,set(X),{},{5000004,5000012},{'tt5000013'},th,{},v)
b=open('base/base.bin','rb').read(); o=32+4*n; o+=4*(n+1)+4*nt+2*n*V*2+2*nt+2*nd*2; dr=np.frombuffer(b[o:o+n],'u1'); caches={int(i) for i,d in zip(ids,dr) if not d&1}; print('ok  ' if caches=={5000071,5000073} else 'RATÉ','affiche vide et version longue écartées',caches); print('ok  ' if voisins(5000081)[0][0]==5000083 else 'RATÉ','famille avec famille',voisins(5000081)[0][:3])
# titres similaires : tout la première fois, puis un quart par semaine et les nouveaux ; les anciens restent
dem=[]; BA.http=lambda u,d=None,**z:(dem.append(d['query'].count('node(id')),json.dumps({'data':{f'a{i}':{'similarTitlesV2':{'edges':[{'node':{'objectId':1,'objectType':'MOVIE'}}]}} for i in range(100)}}).encode())[1]
shutil.rmtree('base-cache',ignore_errors=True); K=[f'MOVIE{i}' for i in range(400)]; a=BA.similaires(K,1); n1=sum(dem); L=[]
for w in (1,2,3,4): dem.clear(); b=BA.similaires(K[1:]+['MOVIE999'],w); L.append(sum(dem))
print('ok  ' if n1==400 and len(a)==400 and L[0]<=140 and 395<=sum(L)<=405 and len(b)==400 and 'MOVIE0' not in b else 'RATÉ','recommandations relues par quart',n1,L)
