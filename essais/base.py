# la base des conseils avec des titres inventés : drapeau « animé » (python3 essais/generer.py d'abord : il prépare /tmp/gen)
import os,sys,json,datetime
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
