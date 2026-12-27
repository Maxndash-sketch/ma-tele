"""Ma télé sans animés, pour les profils qui n'en veulent pas : les mêmes listes, animés retirés, et des dessins animés choisis dans le catalogue Kids.
L'addon garde le même identifiant : collections, bandeau et réglages marchent sans rien changer, seule l'adresse diffère (sans-animes/manifest.json)."""
import kids
from commun import *
DOSSIER='sans-animes'
def retiree(k): return k=='series/animes-moment' or 'crunchyroll' in k
# (liste, titre, listes de Kids réunies)
DESSINS=[('movie/da-films','Dessins animés · Films',['movie/films']),('series/da-series','Dessins animés · Séries',['series/dessins-animes']),('series/da-petits','Pour les petits',['series/petits'])]+[('movie/da-'+k,t,['movie/'+k]) for k,t in(('princesses','Princesses et magie'),('disney','Disney'),('pixar','Pixar'),('dreamworks','DreamWorks'),('illumination','Illumination'),('animaux',"Drôles d'animaux"),('compagnons','Chiens, chats et compagnie'),('chansons','On chante !'),('heros','Super-héros'))]
def connus(out):
    """Animés reconnus ailleurs : recherche Nika du jour et base des conseils (pays de production)."""
    return {x[0] for x in lire(out+'/nika/index.json',{}).get('titres') or []}|set(lire('base/animes.json',[]))
PLUS='donnees/enfant-plus.txt'      # titres choisis à la main pour ces cases, en plus de celles de Kids où un titre n'a droit qu'à une seule case
def plus(out,plats,NOM,N):
    """{case: [fiches]} : titres de donnees/enfant-plus.txt, et ceux que Kids écarte au-delà de soixante par thème. Toujours dans la liste enfants, visibles en France, sans animés."""
    I=[kids.ample(x) for x in lire(out+'/kids/index.json',{}).get('titres') or []]; grands={z[0] for L in kids.pour_les_grands().values() for z in L}; trouve=kids.retrouver([f for f in I if f['id'] not in grands]); an=time.localtime().tm_year
    E,K=kids.ecrits(PLUS),kids.ecrits(); C={}
    for k in E:
        V={}
        for z in E[k][0]+(K[k][0] if k in K else []):
            f=trouve(z)
            if f and (f['an'] or 0)<=an: V.setdefault(f['id'],f)
        C[k]=list(V.values())
    X=kids.lots(list({f['id']:f for L in C.values() for f in L}.values())); ok=lambda f:f['id'] in X and kids.visible(X[f['id']]) and not est_anime(f['id'],X[f['id']]['content'],N)
    print('cases enfants, titres en plus :',{k:f'{sum(map(ok,L))} sur {len(L)}' for k,L in C.items()}); return {k:[kids.fiche_case(f,X[f['id']],plats,NOM) for f in L if ok(f)] for k,L in C.items()}
def run(w,out,man,listes,plats=None,NOM=None,habiller=lambda L,s=None:0,note=lambda *a:None):
    N=connus(out); A=lambda m: AMAIN.get(m['id'],bool(m.get('_a')) or m['id'] in N); ote=set(); G={}
    if len(N)<2000: raise RuntimeError(f'{len(N)} animés connus seulement')
    for k,L in listes.items():
        if retiree(k): continue
        G[k]=[m for m in L if not A(m)]; ote|={m['id'] for m in L if A(m)}
    try: P=plus(out,plats,NOM,N) if plats else {}; habiller([m for r in range(max(map(len,P.values()),default=0)) for L in P.values() for m in L[r:r+1]],60)      # une minute de logos nouveaux au plus, le haut des cases d'abord
    except Exception as e: print('titres en plus indisponibles',repr(e)[:150]); P={}      # les cases gardent les titres de Kids
    for k,_,S in DESSINS:
        V={}
        for s in S:
            for m in (lire(f'{out}/kids/catalog/{s}.json',{}) or {}).get('metas') or []:
                if not A(m): V.setdefault(m['id'],m)
        for m in P.get(k.split('/da-')[1],[]):
            if not A(m): V.setdefault(m['id'],m)
        if len(V)<8: raise RuntimeError(f'{k} : {len(V)} titres')
        for i,m in V.items():      # « N° 2 des films sur Disney+ en ce moment », comme dans Top France
            c=note(m['type'],[i])
            if c and '🏆' not in (m.get('description') or '') and '🔥' not in (m.get('description') or ''): V[i]={**m,'description':c[1]+'\n'+(m.get('description') or ''),'releaseInfo':c[0]+(' · '+m['releaseInfo'][:4] if m.get('releaseInfo') else '')}
        G[k]=list(V.values())
    w(DOSSIER+'/manifest.json',{**man,'description':man['description']+' Sans animés, avec des dessins animés pour enfants.','catalogs':[dict(c) for c in man['catalogs'] if not retiree(f"{c['type']}/{c['id']}")]+[{'type':k.split('/')[0],'id':k.split('/')[1],'name':t,'showInHome':False} for k,t,_ in DESSINS]})
    for k,L in G.items(): w(f'{DOSSIER}/catalog/{k}.json',{'metas':[{a:b for a,b in m.items() if a[0]!='_'} for m in L if not m.get('_vide')]})
    print('sans animés :',len(G),'listes,',len(ote),'animés retirés'); return {'listes':len(G),'retires':len(ote)}
