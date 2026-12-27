import types,sys
src=open('generer.py',encoding='utf8').read().rsplit('main()',1)[0]; M=types.ModuleType('g'); exec(compile(src,'generer.py','exec'),M.__dict__)
import cinema
c={}; L,N=cinema.run(M.NOW,c,M.plats,M.NOM,M.meta)
print('vus en salle',len(c['cinema_vus']))
for k in L:
    print('##',k,N[k],len(L[k]))
    for m in L[k]: print(m['name'],'|',m['releaseInfo'],'|',m.get('imdbRating'),'|',m['id'],'|',' / '.join(m['description'].split('\n')[:2]))
