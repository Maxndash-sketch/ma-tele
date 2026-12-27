import json,collections
from commun import http
U='https://apis.justwatch.com/graphql'
def g(q,v=None):
    try: return json.loads(http(U,{'query':q,'variables':v or {}},essais=2))
    except Exception as e:
        b=''
        try: b=e.read().decode()[:500]
        except Exception: pass
        return {'err':repr(e)[:200]+b}
for t in('MovieContent','Offer','TitleFilter','MonetizationType','TitleReleaseInfo','PopularTitlesSorting','UpcomingRelease'):
    r=g('query{__type(name:"%s"){fields{name args{name} type{name kind ofType{name}}} inputFields{name type{name kind ofType{name}}} enumValues{name}}}'%t); print('TYPE',t,json.dumps(r)[:3500])
C='objectId content(country:FR,language:"fr"){title originalReleaseYear originalReleaseDate runtime genres{shortName} productionCountries externalIds{imdbId tmdbId} scoring{imdbScore imdbVotes}} offers(country:FR,platform:WEB){monetizationType presentationType dateCreated availableFromTime availableTo retailPrice(language:"fr") package{shortName clearName}}'
S='query($t:TitleFilter){popularTitles(country:FR,first:4,filter:$t){edges{node{... on Movie{%s}}}}}'%C
for q in("L'Odyssée","The Odyssey"):
    r=g(S,{'t':{'searchQuery':q,'objectTypes':['MOVIE']}})
    for e in ((r.get('data') or {}).get('popularTitles') or {}).get('edges') or []:
        n=e['node']; print('RECHERCHE',n['content']['title'],n['content'].get('originalReleaseDate'),n['content']['externalIds'],json.dumps([(o['monetizationType'],o['presentationType'],o['package']['clearName'],o.get('dateCreated'),o.get('availableFromTime'),o.get('retailPrice')) for o in n['offers']],ensure_ascii=False)[:1800])
    if 'err' in r or r.get('errors'): print('ERR',json.dumps(r)[:900])
P='query($n:Int!,$a:String,$f:TitleFilter,$s:PopularTitlesSorting!){popularTitles(country:FR,first:$n,after:$a,filter:$f,sortBy:$s){totalCount pageInfo{endCursor hasNextPage} edges{node{... on Movie{%s}}}}}'%C
for s in('POPULAR','TRENDING'):
    a=None; k=0
    for _ in range(3):
        r=g(P,{'n':100,'a':a,'s':s,'f':{'objectTypes':['MOVIE'],'monetizationTypes':['RENT','BUY'],'releaseYear':{'min':2025}}})
        if not r.get('data'): print('ERR',json.dumps(r)[:900]); break
        p=r['data']['popularTitles']; a=p['pageInfo']['endCursor']
        if k==0: print('TOTAL',s,p['totalCount'])
        for e in p['edges']:
            n=e['node']; c=n['content']; k+=1; O=n['offers']; m=collections.Counter(o['monetizationType'] for o in O); d=[o['dateCreated'] for o in O if o['monetizationType'] in('RENT','BUY') and o.get('dateCreated')]
            print(s[0],k,c['title'],'|',c.get('originalReleaseDate'),'|',c['scoring']['imdbScore'],c['scoring']['imdbVotes'],'|',''.join(c.get('productionCountries') or []),'|',dict(m),'|',min(d)[:10] if d else '',max(d)[:10] if d else '','|',','.join(sorted({o['package']['shortName'] for o in O if o['monetizationType']=='FLATRATE'})))
