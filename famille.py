"""Ma télé sans animés, pour les profils qui n'en veulent pas : les mêmes listes, animés retirés, et des dessins animés choisis dans le catalogue Kids.
L'addon garde le même identifiant : collections, bandeau et réglages marchent sans rien changer, seule l'adresse diffère (sans-animes/manifest.json)."""
from commun import *
DOSSIER='sans-animes'
def retiree(k): return k=='series/animes-moment' or 'crunchyroll' in k
# (liste, titre, listes de Kids réunies)
DESSINS=[('movie/da-films','Dessins animés · Films',['movie/films']),('series/da-series','Dessins animés · Séries',['series/dessins-animes']),('series/da-petits','Pour les petits',['series/petits'])]+[('movie/da-'+k,t,['movie/'+k]) for k,t in(('princesses','Princesses et magie'),('disney','Disney'),('pixar','Pixar'),('dreamworks','DreamWorks'),('illumination','Illumination'),('animaux',"Drôles d'animaux"),('compagnons','Chiens, chats et compagnie'),('chansons','On chante !'),('heros','Super-héros'))]
def connus(out):
    """Animés reconnus ailleurs : recherche Nika du jour et base des conseils (pays de production)."""
    return {x[0] for x in lire(out+'/nika/index.json',{}).get('titres') or []}|set(lire('base/animes.json',[]))
def run(w,out,man,listes):
    N=connus(out); A=lambda m: AMAIN.get(m['id'],bool(m.get('_a')) or m['id'] in N); ote=set(); G={}
    if len(N)<2000: raise RuntimeError(f'{len(N)} animés connus seulement')
    for k,L in listes.items():
        if retiree(k): continue
        G[k]=[m for m in L if not A(m)]; ote|={m['id'] for m in L if A(m)}
    for k,_,S in DESSINS:
        V={}
        for s in S:
            for m in (lire(f'{out}/kids/catalog/{s}.json',{}) or {}).get('metas') or []:
                if not A(m): V.setdefault(m['id'],m)
        if len(V)<8: raise RuntimeError(f'{k} : {len(V)} titres')
        G[k]=list(V.values())
    w(DOSSIER+'/manifest.json',{**man,'description':man['description']+' Sans animés, avec des dessins animés pour enfants.','catalogs':[dict(c) for c in man['catalogs'] if not retiree(f"{c['type']}/{c['id']}")]+[{'type':k.split('/')[0],'id':k.split('/')[1],'name':t,'showInHome':False} for k,t,_ in DESSINS]})
    for k,L in G.items(): w(f'{DOSSIER}/catalog/{k}.json',{'metas':[{a:b for a,b in m.items() if a[0]!='_'} for m in L]})
    print('sans animés :',len(G),'listes,',len(ote),'animés retirés'); return {'listes':len(G),'retires':len(ote)}
