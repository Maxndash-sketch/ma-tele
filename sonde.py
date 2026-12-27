import nika,base,json,time,urllib.request,datetime as D,os,gzip
from zoneinfo import ZoneInfo
from commun import *
now=D.datetime.now(ZoneInfo('Europe/Paris')); O={}; w=lambda p,o:O.__setitem__(p,o); t=time.time(); n=nika.fankai(w,now,{}); print('fankai',n,round(time.time()-t),'s'); L=O['nika/catalog/anime/fankai.json']['metas']; print(json.dumps(L[:2],ensure_ascii=False)[:1500])
def pese(u):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (Linux; Android 9) Nuvio/1.1.1'}),timeout=60); b=r.read(); return r.status,r.headers.get('content-type'),len(b)//1024
    except Exception as e: return repr(e)[:80]
rate=[]
for x in L:
    a,b=pese(x['poster']),pese(x['background'])
    if len(a)!=3 or len(b)!=3 or 'image' not in str(a) or 'image' not in str(b): rate.append((x['id'],x['name'],a,b))
    elif x in L[:6]: print(x['name'],a,b)
print('images en échec',len(rate),'sur',len(L),rate[:12],flush=True)
X,*_=json.load(gzip.open('essai-base/recolte.json.gz','rt')); t=time.time(); T=base.themes([base.juste(x) for x in X.values() if str(base.juste(x)).startswith('tt')],now); print('themes',len(T),round(time.time()-t),'s',T.get('tt11198330'),T.get('tt0944947')); t=time.time(); S=base.similaires(list(X)[:1500]); print('similaires',len(S),round(time.time()-t),'s')
json.dump(L,open('essai-sortie/fankai.json','w'),ensure_ascii=False)
