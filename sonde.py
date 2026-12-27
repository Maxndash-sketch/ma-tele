# affiches vides : quelle source les repère le plus vite ?
import base,json,gzip,time,random,os,urllib.request,concurrent.futures as F
from commun import *
X,dispo,*_=json.load(gzip.open('essai-base/recolte.json.gz','rt')); dispo=set(dispo)
A='https://postersplus.cc/poster?stremio_id={}&type={}&label_language=fr&logo_language=fr&shape=landscape'; M='https://images.metahub.space/background/small/{}/img'
def lit(u,t=40):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 ma-tele'}),timeout=t); return len(r.read())
    except urllib.error.HTTPError as e: return -e.code
    except Exception as e: return -1
L=[]
for k,x in X.items():
    c=x['content']; s=c.get('scoring') or {}; i=base.juste(x)
    if k in dispo and str(i).startswith('tt') and c.get('posterUrl') and c.get('backdrops') and ((s.get('imdbScore') or 6)>=5.6 or (s.get('imdbVotes') or 0)<300): L.append((s.get('imdbVotes') or 0,i,'movie' if x['objectType']=='MOVIE' else 'series',c['title']))
L.sort(); print(len(L),'titres')
ech=L[:350]+[z for z in L if z[1]=='tt21811594']+random.Random(1).sample(L[350:2500],250)+random.Random(2).sample(L[2500:],100)
def un(z): return (z,lit(A.format(z[1],z[2])),lit(M.format(z[1])))
t=time.time(); R=list(F.ThreadPoolExecutor(6).map(un,ech)); print(len(R),'en',round(time.time()-t),'s')
for nom,S in(('350 moins votés',R[:351]),('milieu',R[351:601]),('connus',R[601:])):
    v=[r for r in S if 0<r[1]<20000]; err=[r for r in S if r[1]<=0]; mv=[r for r in S if r[2]<=0]; print(nom,'| vides',len(v),'erreurs',len(err),'| absents de metahub',len(mv),'| vides vus par metahub',sum(r[2]<=0 for r in v)); print('   ',[(r[0][3][:30],r[0][0],r[1],r[2]) for r in v][:25]); print('   erreurs',[(r[0][3][:20],r[1]) for r in err][:5])
print([r for r in R if r[0][1]=='tt21811594']); json.dump(R,open('essai-sortie/affiches.json','w'))
p=sorted(r[1] for r in R if r[1]>0); print('poids',p[::40])
