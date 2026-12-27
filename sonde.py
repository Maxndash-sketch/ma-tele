import base,json,time,concurrent.futures as F
R=json.load(open('essai-sortie/affiches.json')); ids=[r[0][1] for r in R]
for m,n in((True,8),(False,8),(True,4)):
    t=time.time(); L=list(F.ThreadPoolExecutor(n).map(lambda i:base.poids(f'https://images.metahub.space/background/small/{i}/img',m),ids[:400])); print('HEAD' if m else 'GET',n,'fils',round(time.time()-t,1),'s | 404',sum(x==0 for x in L),'| inconnus',sum(x is None for x in L),flush=True)
