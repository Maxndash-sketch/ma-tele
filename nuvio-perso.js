// Conseils personnels, par profil et par compte Nuvio. GitHub fournit la base publique de ressemblances (base.py), ce serveur garde l'historique privé et fait le tri.
// Rien de personnel n'est écrit dans le dépôt : connexions et listes restent dans l'espace KV (liaison « K ») du compte Cloudflare.
const SITE='https://maxndash-sketch.github.io', GH=SITE+'/ma-tele/', API='https://api.nuvio.tv', CLE='sb_publishable_1Clq8rlTVACkdcZuqr6_AD__xUUC_EN', IMG='https://images.justwatch.com', JOUR=864e5;   // clé publique, publiée dans la documentation de Nuvio
const rep=(o,s=200,h={})=>new Response(typeof o==='string'?o:JSON.stringify(o),{status:s,headers:{'content-type':'application/json; charset=utf-8','access-control-allow-origin':'*',...h}});
const nuvio=(p,corps,jeton)=>fetch(API+p,{method:'POST',headers:{apikey:CLE,'content-type':'application/json',...(jeton?{authorization:'Bearer '+jeton}:{})},body:JSON.stringify(corps)});

// ---------- base : un seul fichier binaire, lu sans décodage ----------
let B=null, BLE=0;
export function ouvrir(ab){ const t=new Uint32Array(ab,0,8); if(t[0]!==0x4e50||t[1]!==2) throw new Error('base illisible'); const [, ,n,V,nt,nd]=t; let o=32; const u4=k=>{const r=new Uint32Array(ab,o,k); o+=4*k; return r}, u2=k=>{const r=new Uint16Array(ab,o,k); o+=2*k; return r};
  const b={n,V,id:u4(n),off:u4(n+1),tm:u4(nt),vo:u2(n*V*2),ti:u2(nt),def:u2(nd*2),nd}; b.dr=new Uint8Array(ab,o,n); b.fi=new Uint8Array(ab,o+n); return b }
const cherche=(T,x)=>{ let a=0,b=T.length-1; while(a<=b){ const m=(a+b)>>1; if(T[m]===x) return m; T[m]<x?a=m+1:b=m-1 } return -1 };
const rang=(b,i,film)=>{ let m=/^tt(\d+)/.exec(i); if(m) return cherche(b.id,+m[1]); m=/^tmdb:(?:movie:|tv:|series:)?(\d+)/.exec(i); if(!m) return -1; const k=cherche(b.tm,+m[1]*2+(film?1:0)); return k<0?-1:b.ti[k] };
const DEC=new TextDecoder(), fiche=(b,k)=>JSON.parse(DEC.decode(b.fi.subarray(b.off[k],b.off[k+1])));
async function base(){ if(B&&Date.now()-BLE<36e5) return B; const r=await fetch(GH+'base/base.bin',{cf:{cacheTtl:3600,cacheEverything:true}}); if(!r.ok){ if(B) return B; throw new Error('base '+r.status) } B=ouvrir(await r.arrayBuffer()); BLE=Date.now(); return B }

// ---------- calculs (sans réseau, testables) ----------
export function condenser(vus,encours,b){                                 // une entrée par titre : rang dans la base, film ou série, part vue, nombre d'épisodes, dernière date
  const S=new Map(), pose=(r,quand,part)=>{ const film=r.content_type==='movie', i=String(r.content_id||''); if(!i||r.season===0) return; const k=rang(b,i,film), c=k<0?i:k; let s=S.get(c); if(!s) S.set(c,s={k,film,p:0,e:new Set(),d:0});
    if(quand>s.d) s.d=quand; if(film) s.p=Math.max(s.p,part); else if(part>=.75) s.e.add((r.season??1)*1e4+(r.episode??0)); else s.p=Math.max(s.p,part) };
  for(const r of vus) pose(r,+r.watched_at||0,1); for(const r of encours) if(r.duration>0) pose(r,+r.last_watched||0,r.position/r.duration); return [...S.values()] }
const hasard=(k,j)=>{ let x=(k*2654435761^j*40503)>>>0; x^=x>>>13; x=Math.imul(x,1274126177)>>>0; return ((x^x>>>16)>>>0)/4294967296 };
export function conseiller(H,b,enfants,now,deja=new Set()){
  const {n,V,vo,dr}=b, S=new Float32Array(n), M=new Float32Array(n), C=new Int32Array(n).fill(-1), pris=new Uint8Array(n), j=Math.floor(now/JOUR), veut=enfants?3:1; for(const h of H) if(h.k>=0) pris[h.k]=1;
  for(const i of deja){ const k=rang(b,i,true); if(k>=0) pris[k]=1; const q=/^tmdb/.test(i)?rang(b,i,false):-1; if(q>=0) pris[q]=1 }
  let films=0, series=0; const forts=[];
  for(const h of H){ if(h.k<0||!h.d) continue; const age=(now-h.d)/JOUR, ne=h.e.size; let w=h.film?(h.p>=.75?1:h.p>=.25?.35:age>7?-.15:.1):(ne>=3?Math.min(1.3,.6+Math.log2(ne)/6):ne===2?.4:ne===1?(age>30?-.15:.3):age>30?-.15:.1);
    if(w>0) w*=.3+.7*Math.exp(-age/90); if(w>=.12&&(h.film?h.p>=.75:ne>=1)) forts.push([h.d,h.k,h.film]); if(w>0) h.film?films+=w:series+=w;
    for(let q=h.k*V*2,f=q+V*2;q<f&&vo[q];q+=2){ const k=vo[q]-1; if((dr[k]&veut)!==veut||pris[k]) continue; const z=Math.max(0,(vo[q+1]-300)/600), s=w*z*z; S[k]+=s; if(s>M[k]){M[k]=s;C[k]=h.k} } }
  forts.sort((x,y)=>y[0]-x[0]); const L={}, noms={}, autour=(k0,nb)=>{ const T=new Map(), va=(k1,f)=>{ for(let q=k1*V*2,e=q+V*2;q<e&&vo[q];q+=2){ const k=vo[q]-1; if((dr[k]&veut)===veut&&!pris[k]&&k!==k0){ const s=vo[q+1]*f; if(s>(T.get(k)||0)) T.set(k,s) } } }; va(k0,1); if(T.size<nb) for(const k of [...T.keys()].slice(0,8)) va(k,.72); return [...T].sort((x,y)=>y[1]-x[1]).slice(0,nb).map(x=>x[0]) };
  for(const [cle,film] of [['parce-film',true],['parce-serie',false]]) for(const [,k] of forts.filter(x=>x[2]===film).slice(0,6)){ const R=autour(k,20); if(R.length<8) continue; for(const x of R) pris[x]=1; L[cle]=R; noms[cle]=k; break }
  const X=[]; for(let k=0;k<n;k++) if(S[k]>0&&!pris[k]) X.push([k,S[k]*(.94+.12*hasard(k,j))]); X.sort((x,y)=>y[1]-x[1]);
  const part=films+series?series/(films+series):.4, maxS=Math.round(30*Math.min(.8,Math.max(.2,part))), nc=new Map(); let nf=0, ns=0; const P=[];
  for(const [k] of X){ const film=!!(dr[k]&4), c=C[k]; if(P.length>=30) break; if((nc.get(c)||0)>=4||(film?nf>=30-maxS:ns>=maxS)) continue; nc.set(c,(nc.get(c)||0)+1); film?nf++:ns++; P.push(k); pris[k]=1 }
  if(P.length<20){ const D=[...b.def.subarray(enfants?b.nd:0,enfants?2*b.nd:b.nd)].filter(k=>k&&!pris[k-1]).map(k=>[k-1,hasard(k,j)]).sort((x,y)=>x[1]-y[1]); for(const [k] of D){ if(P.length>=24) break; P.push(k); C[k]=-1 } }
  L['pour-toi']=P; return {L,noms,C} }
export function carte(b,k,cause){ const f=fiche(b,k), film=!!(b.dr[k]&4), u=x=>/^\//.test(x)?IMG+x:x; const m={id:'tt'+String(b.id[k]).padStart(7,'0'),type:film?'movie':'series',name:f[0],poster:u(f[1]),background:u(f[2]),description:(cause?`💜 Parce que tu as vu ${cause}\n`:'')+f[3],releaseInfo:String(f[4]),genres:f[6]}; if(f[5]) m.imdbRating=String(f[5]); if(f[7]) m.runtime=f[7]+' min'; return m }
export function lignes(H,b,enfants,now,deja){ const {L,noms,C}=conseiller(H,b,enfants,now,deja), nom=k=>fiche(b,k)[0], court=t=>t.length>38?t.slice(0,37).trimEnd()+'…':t, memo=new Map(), cause=k=>{ if(C[k]<0) return ''; if(!memo.has(C[k])) memo.set(C[k],nom(C[k])); return memo.get(C[k]) };
  const O=[['pour-toi','Pour toi',L['pour-toi'].map(k=>carte(b,k,cause(k)))]]; for(const c of ['parce-film','parce-serie']) if(L[c]) O.push([c,'Parce que tu as vu '+court(nom(noms[c])),L[c].map(k=>carte(b,k,''))]); return O }

// ---------- comptes et historique ----------
async function ouvrirSession(K,code,c){                                   // seul le passage automatique renouvelle la connexion : deux renouvellements en même temps la casseraient
  const r=await nuvio('/auth/v1/token?grant_type=refresh_token',{refresh_token:c.refresh}); if(!r.ok){ if(r.status===400||r.status===401) await K.put('compte:'+code,JSON.stringify({...c,panne:Date.now()})); throw new Error('connexion Nuvio '+r.status) }
  const a=await r.json(), n={user:c.user,refresh:a.refresh_token,jeton:a.access_token,fin:Date.now()+(a.expires_in||3600)*1000}; await K.put('compte:'+code,JSON.stringify(n)); return n }
async function historique(jeton,p){ const lis=async(f,ch,corps)=>{ let r=await nuvio(`/rest/v1/rpc/${f}?select=${ch}`,corps,jeton); if(r.status===400) r=await nuvio('/rest/v1/rpc/'+f,corps,jeton); if(!r.ok) throw new Error(f+' '+r.status); return r.json() };
  return Promise.all([lis('sync_pull_watched_items','content_id,content_type,season,episode,watched_at',{p_profile_id:p,p_page:1,p_page_size:4000}),lis('sync_pull_watch_progress','content_id,content_type,season,episode,position,duration,last_watched',{p_profile_id:p,p_limit:300})]) }
const empreinte=(v,e,j)=>{ let d=0,s=0; for(const r of v){ d=Math.max(d,+r.watched_at||0); s=(s*31+(r.episode||0)+String(r.content_id).length)>>>0 } let m=0,q=0; for(const r of e){ m=Math.max(m,+r.last_watched||0); q+=r.duration>0&&r.position/r.duration>=.75?1:0 } return [v.length,d,s,e.length,q,j].join('.') };
const VERIF=new Map();
async function calculer(K,code,p,enfants,c,anc){ const [v,e]=await historique(c.jeton,p), now=Date.now(), h=empreinte(v,e,Math.floor(now/JOUR)); VERIF.set(code+p+enfants,now); if(anc&&anc.h===h) return anc;
  const [b,dj]=await Promise.all([base(),fetch(GH+(enfants?'kids/':'')+'accueil.json',{cf:{cacheTtl:600}}).then(r=>r.ok?r.json():[]).catch(()=>[])]);
  const O=lignes(condenser(v,e,b),b,enfants,now,new Set(dj)), r={h,le:now,o:O.map(([i,n])=>[i,n]),m:Object.fromEntries(O.map(([i,,m])=>[i,m]))}; await K.put(`r:${code}:${p}${enfants?'e':'g'}`,JSON.stringify(r)).catch(()=>{}); return r }
async function lire(K,code,c,p,enfants){ const anc=await K.get(`r:${code}:${p}${enfants?'e':'g'}`,'json'); if(anc&&Date.now()-Math.max(anc.le,VERIF.get(code+p+enfants)||0)<6e5) return anc; if(!c.jeton||c.fin<Date.now()+3e4) return anc;
  const neuf=calculer(K,code,p,enfants,c,anc); if(!anc) return neuf; return Promise.race([neuf.catch(()=>anc),new Promise(r=>setTimeout(()=>r(anc),2500))]) }
const manifeste=(r,enfants)=>({id:'fr.maxndash.perso',version:'1.0.0',name:'Pour toi',description:"Conseils tirés de ce que ce profil a regardé.",resources:['catalog'],types:['movie','series'],idPrefixes:['tt'],catalogs:(r?.o||[['pour-toi','Pour toi']]).map(([id,name])=>({type:'movie',id,name,showInHome:true}))});
const aleatoire=()=>[...crypto.getRandomValues(new Uint8Array(18))].map(x=>x.toString(36).padStart(2,'0')).join('').slice(0,32);
const serveur={
  async fetch(q,env,ctx){ const K=env.K, u=new URL(q.url), [,code,pt,...r]=u.pathname.split('/'), moi={'access-control-allow-origin':u.origin};
    if(q.method==='OPTIONS') return new Response(null,{headers:moi});
    if(u.pathname==='/'){ const h=await fetch(GH+'installer.html',{cf:{cacheTtl:120}}); return new Response(h.body,{status:h.status,headers:{'content-type':'text/html; charset=utf-8','x-frame-options':'DENY','referrer-policy':'no-referrer','content-security-policy':"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self' https://api.nuvio.tv; form-action 'none'; base-uri 'none'; frame-ancestors 'none'"}}) }       // page d'installation, gardée dans le dépôt
    if(u.pathname==='/empreinte') return rep(await Promise.all([rep,nuvio,ouvrir,cherche,rang,fiche,base,condenser,hasard,conseiller,carte,lignes,ouvrirSession,historique,empreinte,calculer,lire,manifeste,aleatoire,serveur.fetch,serveur.scheduled,SITE+GH+API+CLE+IMG+JOUR].map(async x=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(String(x))))].slice(0,3).map(o=>o.toString(16).padStart(2,'0')).join(''))));
    if(u.pathname==='/connexion'&&q.method==='POST'){ if(q.headers.get('origin')!==u.origin) return rep({erreur:'origine refusée'},403,moi); const d=await q.json().catch(()=>({})); if(!d.refresh) return rep({erreur:'demande incomplète'},400,moi);
      const a=await nuvio('/auth/v1/token?grant_type=refresh_token',{refresh_token:String(d.refresh)}); if(!a.ok) return rep({erreur:'Nuvio a refusé la connexion'},401,moi); const j=await a.json(), id=j.user?.id, chef=await K.get('proprietaire'); let c=await K.get('code:'+id);
      if(!c){ if(chef&&d.parrain!==chef) return rep({erreur:'ce serveur est privé : connecter d’abord le compte modèle'},403,moi); c=aleatoire(); await K.put('code:'+id,c); if(!chef) await K.put('proprietaire',c) }
      await K.put('compte:'+c,JSON.stringify({user:id,refresh:j.refresh_token,jeton:j.access_token,fin:Date.now()+(j.expires_in||3600)*1000})); return rep({code:c},200,moi) }
    const g=/^([1-6])([ge])$/.exec(pt||''), c=code&&code.length===32&&g?await K.get('compte:'+code,'json'):null; if(!c) return rep({erreur:'introuvable'},404); const p=+g[1], enfants=g[2]==='e';
    try{ if(r[0]==='manifest.json') return rep(manifeste(await lire(K,code,c,p,enfants),enfants),200,{'cache-control':'max-age=300'});
      if(r[0]==='catalog'){ const id=decodeURIComponent(r[2]||'').replace(/\.json$/,''), x=await lire(K,code,c,p,enfants); return rep({metas:x?.m[id]||[]},200,{'cache-control':'max-age=300'}) }
      if(r[0]==='etat'){ const x=await K.get(`r:${code}:${p}${enfants?'e':'g'}`,'json'); return rep({le:x?.le,lignes:x?.o.map(([i])=>[i,x.m[i].length]),connexion:c.panne?'expirée':'bonne'}) } }catch(e){ return rep(r[0]==='manifest.json'?manifeste(null):{metas:[],erreur:String(e.message||e)}) }
    return rep({erreur:'introuvable'},404) },
  async scheduled(e,env){ const L=await env.K.list({prefix:'compte:'}); for(const {name} of L.keys){ const c=await env.K.get(name,'json'); if(c&&!c.panne) await ouvrirSession(env.K,name.slice(7),c).catch(x=>console.log(String(x))) } }      // toutes les 30 minutes : garder les connexions ouvertes
};
export default serveur;
