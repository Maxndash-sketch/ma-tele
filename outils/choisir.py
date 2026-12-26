"""Sélection du jour : transforme des idées (titre, année, phrase) en choix vérifiés pour chaque profil.
Usage : python3 outils/choisir.py carnets.json idees.json choix.json
  carnets.json : [{p,nom,s,vus,biblio,passe,ids}] lu dans l'espace privé ; rien n'en est écrit dans ce dépôt.
  idees.json   : {"1":[["Titre français ou original",2024,"film" ou "série","Phrase de présentation"],…],…}
Contrôles : titre et année reconnus par JustWatch, visible en France, ni vu, ni gardé, ni déjà proposé, ni déjà sur l'accueil ; profil enfant : catalogue enfants vérifié seulement."""
import array,json,os,re,sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from commun import http,norm,SITE
MAX=12; IMG='https://images.justwatch.com'
Q='''query R($f:TitleFilter){popularTitles(country:FR,first:8,filter:$f,sortBy:POPULAR){edges{node{objectType ... on MovieOrShow{offers(country:FR,platform:WEB){monetizationType package{clearName}} content(country:FR,language:"fr"){title originalTitle originalReleaseYear shortDescription genres{translation(language:"fr")} externalIds{imdbId tmdbId} scoring{imdbScore} posterUrl(profile:S332,format:WEBP) backdrops(profile:S1440,format:WEBP){backdropUrl}}}}}}}'''
def base():
    b=http(SITE+'base/base.bin',t=120); t=array.array('I',b[:32]); n,V,nt,nd=t[2:6]
    ids=array.array('I',b[32:32+4*n]); o=32+4*n+4*(n+1)+4*nt+4*n*V+2*nt+4*nd; return {i:b[o+k] for k,i in enumerate(ids)}      # numéro -> droits (1 : visible en France, 2 : enfants)
def cherche(titre,an,film):
    d=json.loads(http('https://apis.justwatch.com/graphql',{'query':Q,'variables':{'f':{'searchQuery':titre,'objectTypes':['MOVIE' if film else 'SHOW']}}})); best=None
    for e in (d.get('data') or {}).get('popularTitles',{}).get('edges',[]):
        x=e['node']; c=x['content']; a=norm(titre); N={norm(c['title']),norm(c.get('originalTitle'))}; y=c.get('originalReleaseYear') or 0
        s=3 if a in N else 1.5 if any(a and z and (a in z or z in a) for z in N) else 0
        if an and y: s+=2-min(4,abs(int(an)-y)) if abs(int(an)-y)>1 else 2
        if s>=3.4 and (best is None or s>best[0]): best=(s,x)
    return best and best[1]
def main():
    C={str(c['p']):c for c in json.load(open(sys.argv[1],encoding='utf-8'))}; I=json.load(open(sys.argv[2],encoding='utf-8')); B=base(); R={}; fois={}; E={t[0] for t in json.loads(http(SITE+'kids/index.json'))['titres']}-{l.split()[0] for l in http('https://raw.githubusercontent.com/Maxndash-sketch/ma-tele/main/donnees/kids-retirer.txt').decode().splitlines() if l.startswith('tt')}
    for p,L in I.items():
        c=C.get(p)
        if not c: print('profil inconnu :',p); continue
        vus={(norm(x[0])) for x in c.get('vus',[])+c.get('biblio',[])}; passe=set(c.get('passe') or []); O=[]
        try: acc=set(json.loads(http(SITE+('kids/' if c['s']=='e' else '')+'accueil.json'))) if c['s']!='n' else set()
        except Exception: acc=set()
        for titre,an,sorte,mot in L:
            if len(O)>=MAX: break
            non=lambda t: print(f'  profil {p} — {titre} ({an}) : {t}'); film=sorte.lower().startswith('f')
            try: x=cherche(titre,an,film)
            except Exception as e: non('recherche impossible '+str(e)[:60]); continue
            if not x: non('introuvable avec ce titre et cette année'); continue
            k=x['content']; i=k['externalIds'].get('imdbId') or ''; m=re.fullmatch(r'tt(\d{5,9})',i); mot=re.sub(r'\s+',' ',mot).strip()
            if not m: non('pas de numéro IMDb'); continue
            n=int(m[1]); sur=sorted({o['package']['clearName'] for o in x.get('offers') or [] if o['monetizationType'] in('FLATRATE','FREE','ADS','FLATRATE_AND_BUY')})
            if not x.get('offers'): non('pas encore visible en France'); continue
            if norm(k['title']) in vus or norm(k.get('originalTitle')) in vus: non('déjà vu ou déjà en bibliothèque'); continue
            if i in passe: non('déjà proposé récemment'); continue
            if i in acc: non("déjà sur l'accueil"); continue
            if any(o[0]==i for o in O): non('en double'); continue
            if fois.get(i,0)>=2: non('déjà choisi pour deux autres profils'); continue
            if c['s']=='e' and i not in E: non('hors du catalogue enfants vérifié'); continue
            if not 20<=len(mot)<=220: non(f'phrase de {len(mot)} caractères (20 à 220)'); continue
            o=[i,mot]; plein=B.get(n,0)&(3 if c['s']=='e' else 1)==(3 if c['s']=='e' else 1)
            if not plein:      # fiche absente ou réduite dans la base
                if not k.get('posterUrl'): non("pas d'affiche"); continue
                bd=(k.get('backdrops') or [{}])[0].get('backdropUrl') or ''; o.append({'t':'movie' if film else 'series','n':k['title'],'p':k['posterUrl'],'b':bd,'d':(k.get('shortDescription') or '')[:300],'a':str(k.get('originalReleaseYear') or ''),'g':[g['translation'] for g in k.get('genres') or []][:3],**({'e':1} if c['s']=='e' else {}),**({'i':str(k['scoring']['imdbScore'])} if (k.get('scoring') or {}).get('imdbScore') else {})})
            O.append(o); fois[i]=fois.get(i,0)+1; print(f"  profil {p} + {k['title']} ({k.get('originalReleaseYear')}) {i} {', '.join(sur[:3]) or 'location ou achat'}{' [fiche jointe]' if len(o)>2 else ''}")
        R[p]=O; print(f"profil {p} : {len(O)} titres retenus"+('' if len(O)>=8 else ' — compléter avec d\'autres idées'))
    json.dump(R,open(sys.argv[3],'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':')); print('écrit',sys.argv[3],os.path.getsize(sys.argv[3]),'octets')
if __name__=='__main__': main()
