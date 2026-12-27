import types,sys,json,os,time
src=open('generer.py',encoding='utf8').read().rsplit('main()',1)[0]; M=types.ModuleType('g'); sys.argv=['generer.py','public']; exec(compile(src,'generer.py','exec'),M.__dict__)
import univers; t=time.time(); O,N=univers.run(M.NOW,M.cache,M.plats,M.NOM,M.meta); os.makedirs('essai-sortie',exist_ok=True); json.dump(O,open('essai-sortie/univers.json','w',encoding='utf8'),ensure_ascii=False); print('secondes',round(time.time()-t))
