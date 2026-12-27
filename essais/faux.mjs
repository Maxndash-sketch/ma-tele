// Faux Nuvio (d'après la doc publique + SQL du dépôt self-host) + faux KV + Worker réel servi en local
import fs from 'fs'; import http from 'http'; import crypto from 'crypto';
const D=new URL('..',import.meta.url).pathname, PUB=process.env.PUB||D+'essais/donnees/';
export function creer({html=process.env.HTML||D+'installer.html',worker=process.env.W||'../nuvio-perso.js',supprimeOmis=true,baseFile=PUB+'base/base.bin'}={}){
 const E={comptes:{},jets:{},rafr:{},ecrits:[],lectures:0,panne:null,maintenant:()=>Date.now()+E.decal,decal:0,html,base:baseFile,rejets:[],duree:3600};
 const id=()=>crypto.randomUUID();
 E.compte=(mail,mdp,profils)=>{const c=E.comptes[mail]={id:id(),mail,mdp,profils:profils.map(p=>({id:id(),user_id:'u',avatar_color_hex:'#1E88E5',uses_primary_addons:false,uses_primary_plugins:false,avatar_id:null,avatar_url:null,pin_enabled:false,...p.p})),addons:{},plugins:{},coll:{},regl:{},home:{},cles:{},vus:{},cours:{}};for(const p of profils){const i=p.p.profile_index;c.addons[i]=(p.addons||[]).map((a,k)=>({url:a[0],name:a[1],enabled:a[2]!==false,sort_order:k}));c.plugins[i]=p.plugins||[];if(p.coll)c.coll[i]=p.coll;if(p.regl)c.regl[i]=structuredClone(p.regl);c.vus[i]=p.vus||[];c.home[i]=p.home||null;c.cles[i]=p.cles||null}return c};
 const session=c=>{const s={sid:id(),c,vivante:true};return jeton(s)};
 const jeton=s=>{const a='jwt.'+id(),r='rt.'+id();E.jets[a]={s,fin:E.maintenant()+E.duree*1000};E.rafr[r]={s,use:0,parent:s.r};s.r=r;return {access_token:a,refresh_token:r,expires_in:E.duree,token_type:'bearer',user:{id:s.c.id,email:s.c.mail}}};
 const R=(o,s=200)=>({s,b:o===undefined?'':JSON.stringify(o)});
 E.api=(methode,url,entetes,corps,qui)=>{const u=new URL(url),b=corps?JSON.parse(corps):{};E.lectures++;
  if(u.pathname==='/auth/v1/token'){const g=u.searchParams.get('grant_type');if(g==='password'){const c=E.comptes[b.email];if(!c||c.mdp!==b.password)return R({message:'Invalid login credentials'},400);return R(session(c))}
   const t=E.rafr[b.refresh_token];if(!t||!t.s.vivante)return R({message:'Invalid Refresh Token'},400);
   if(t.use){ // rotation : réutilisation permise si récente ou parent du jeton actif
     if(E.maintenant()-t.use<120e3||E.rafr[t.s.r].parent===b.refresh_token)return R(jeton(t.s)); t.s.vivante=false;return R({message:'Invalid Refresh Token: Already Used'},400)}
   t.use=E.maintenant();return R(jeton(t.s))}
  const a=(entetes.authorization||'').replace('Bearer ',''),j=E.jets[a];if(!j)return R({message:'JWT invalid'},401);if(j.fin<E.maintenant())return R({message:'JWT expired'},401);const c=j.s.c;
  const f=u.pathname.replace('/rest/v1/','').replace('rpc/','');const ecrit=/push|delete/.test(f)||(methode!=='GET'&&!u.pathname.includes('/rpc/'));
  if(E.panne){const p=E.panne(f,b,c,E.ecrits.length);if(p)return ecrit&&E.rejets.push({f,b}),R({message:p[1]||'panne simulée'},p[0])}
  if(ecrit)E.ecrits.push({f,b:structuredClone(b),mail:c.mail,t:Date.now(),qui});
  const p=b.p_profile_id;
  switch(f){
   case'sync_pull_profiles':return R(structuredClone(c.profils).sort((x,y)=>x.profile_index-y.profile_index));
   case'sync_push_profiles':{const L=b.p_profiles;for(const x of L){const o=c.profils.find(q=>q.profile_index===x.profile_index);const n={name:x.name??'',avatar_color_hex:x.avatar_color_hex??'#1E88E5',uses_primary_addons:x.profile_index===1?false:!!x.uses_primary_addons,uses_primary_plugins:x.profile_index===1?false:!!x.uses_primary_plugins};if(o){Object.assign(o,n);if('avatar_url' in x){o.avatar_url=x.avatar_url||null;o.avatar_id=x.avatar_url?null:x.avatar_id||null}else if(x.avatar_id)o.avatar_id=x.avatar_id}else{c.profils.push({id:id(),profile_index:x.profile_index,...n,avatar_id:x.avatar_id||null,avatar_url:x.avatar_url||null,pin_enabled:false});c.addons[x.profile_index]=n.uses_primary_addons?[]:[{url:'https://v3-cinemeta.strem.io/manifest.json',name:'Cinemeta',enabled:true,sort_order:0},{url:'https://opensubtitles-v3.strem.io',name:'OpenSubtitles v3',enabled:true,sort_order:1}]}}
     if(supprimeOmis)c.profils=c.profils.filter(q=>L.some(x=>x.profile_index===q.profile_index));return R(undefined,204)}
   case'addons':{if(!u.searchParams.get('profile_id'))return R(Object.entries(c.addons).flatMap(([q,L])=>L.slice().sort((x,y)=>x.sort_order-y.sort_order).map(x=>({profile_id:+q,...x}))));const q=+u.searchParams.get('profile_id').replace('eq.','');return R((c.addons[q]||[]).slice().sort((x,y)=>x.sort_order-y.sort_order))}
   case'plugins':{const q=+u.searchParams.get('profile_id').replace('eq.','');return R(c.plugins[q]||[])}
   case'sync_push_addons':{const U=b.p_addons.map(x=>x.url);if(new Set(U).size!==U.length)return R({message:'ON CONFLICT DO UPDATE command cannot affect row a second time'},500);c.addons[p]=b.p_addons.map(x=>({url:x.url,name:x.name??null,enabled:x.enabled??true,sort_order:x.sort_order??0}));return R(undefined,204)}
   case'sync_push_plugins':c.plugins[p]=b.p_plugins;return R(undefined,204);
   case'sync_pull_collections':return R(c.coll[p]?[{profile_id:p,collections_json:c.coll[p]}]:[]);
   case'sync_push_collections':c.coll[p]=b.p_collections_json??[];return R(undefined,204);
   case'sync_pull_profile_settings_blob':{const x=c.regl[p]?.[b.p_platform];return R(x?[{profile_id:p,settings_json:x}]:[])}
   case'sync_push_profile_settings_blob':(c.regl[p]??={})[b.p_platform]=b.p_settings_json;return R(undefined,204);
   case'sync_pull_home_catalog_settings':return R(b.p_platform==='home_catalog_shared'&&c.home[p]?[{profile_id:p,settings_json:c.home[p]}]:[]);
   case'sync_push_home_catalog_settings':if(b.p_platform!=='home_catalog_shared')return R({message:'plateforme'},400);c.home[p]=b.p_settings_json;return R(undefined,204);
   case'sync_pull_watched_items':{const z=b.p_page_size,L=(c.vus[p]||[]).slice((b.p_page-1)*z,b.p_page*z);return R(L.slice(0,1000))}      // le vrai service ne rend jamais plus de mille lignes
   case'sync_get_watched_items_delta_cursor':return R((c.journal||[]).length);
   case'sync_pull_watched_items_delta':return R((c.journal||[]).map((x,i)=>({event_id:i+1,...x})).filter(x=>x.event_id>b.p_since_event_id&&x.p===p).slice(0,b.p_limit));
   case'sync_pull_library':return R((c.biblio?.[p]||[]).slice(b.p_offset,b.p_offset+b.p_limit));
   case'sync_pull_watch_progress':return R((c.cours[p]||[]).slice(0,b.p_limit));
  }return R({message:'fonction inconnue '+f},404)};
 // --- KV ---
 const M=new Map();E.kv=M;E.kvEcrits=0;E.kvHist=[];const K={get:async(k,t)=>{const v=M.get(k);return v===undefined?null:t==='json'?JSON.parse(v):v},put:async(k,v)=>{E.kvEcrits++;E.kvHist.push(k.replace(/[0-9a-z]{32}/,'…'));M.set(k,v)},list:async({prefix})=>({keys:[...M.keys()].filter(k=>k.startsWith(prefix)).map(name=>({name}))})};E.K=K;
 const vrai=globalThis.fetch;globalThis.fetch=async(u,o={})=>{u=String(u);if(u.startsWith('https://maxndash-sketch.github.io/ma-tele/')){let f=u.slice(41).replace(/^\//,'').replace(/\?v=.*$/,'');if(E.gh?.(f))return new Response('panne',{status:503});if(f==='installer.html')return new Response(fs.readFileSync(E.html));if(f==='vu.html')return new Response(fs.readFileSync(D+f));if(f==='base/base.bin'){E.baseLue=(E.baseLue||0)+1;return new Response(fs.readFileSync(E.base))}try{return new Response(fs.readFileSync(PUB+f))}catch(e){return new Response('',{status:404})}}
  if(u.startsWith('https://api.nuvio.tv')){const h={};for(const[k,v]of Object.entries(o.headers||{}))h[k.toLowerCase()]=v;const r=E.api(o.method||'GET',u,h,o.body,'worker');return new Response(r.b||null,{status:r.s})}throw new TypeError('réseau interdit '+u)};
 E.demarrer=async()=>{const S=(await import(worker+'?'+Math.random())).default;E.S=S;const srv=http.createServer((q,s)=>{const L=[];q.on('data',d=>L.push(d));q.on('end',async()=>{try{if(E.coupeServeur?.(q.url)){q.socket.destroy();return}const r=await S.fetch(new Request('http://'+q.headers.host+q.url,{method:q.method,headers:q.headers,body:q.method==='POST'?Buffer.concat(L):undefined}),{K,N:E.N},{});const h={};r.headers.forEach((v,k)=>h[k]=v);s.writeHead(r.status,h);s.end(Buffer.from(await r.arrayBuffer()))}catch(e){s.writeHead(500);s.end(String(e))}})});await new Promise(r=>srv.listen(0,'localhost',r));E.port=srv.address().port;E.O='http://localhost:'+E.port;E.fermer=()=>srv.close();return E};
 return E}
// --- configuration type, adresses fictives ---
const MT='https://maxndash-sketch.github.io/ma-tele/',film=(k,j)=>({content_id:'tt'+k,content_type:'movie',season:null,episode:null,watched_at:Date.now()-j*864e5});
const serie=(k,n,j)=>Array.from({length:n},(_,e)=>({content_id:'tt'+k,content_type:'series',season:1,episode:e+1,watched_at:Date.now()-j*864e5-e*1e6}));
export const coll=(id,addon,cats)=>[{id,title:id,pinToTop:true,folders:cats.map(c=>({id:c,title:c,sources:[{addonId:addon,catalogId:c,type:'movie'}],catalogSources:[{addonId:addon,catalogId:c,type:'movie'}]}))}];
const regl=n=>({tv:{version:1,features:{theme:{value:n},player_settings:{lang:'fr'},trakt_settings:{lien:'trakt-de-'+n},mdblist_settings:{cle:'CLE-MDB'}}},mobile:{version:1,features:{theme:{value:n+'-mobile'}}}});
export const A=[
 {p:{profile_index:1,name:'Maxndash',avatar_id:'av1',avatar_color_hex:'#111111'},addons:[[MT+'manifest.json','Ma télé'],['https://watchly.elfhosted.com/SECRETW1/manifest.json','Watchly'],['https://cataloguefr.pages.dev/SECRETCF/manifest.json','Accueil France'],['https://xperience-app.com/SECRETX/manifest.json','Xperience',false],['https://torrentio.example/torbox=SECRETTB/manifest.json','Torrentio'],['https://comet.example/SECRETCO/manifest.json','Comet']],plugins:[{url:'https://plugins.example/repo.json',name:'Dépôt',enabled:true,sort_order:0}],coll:coll('decouvrir','fr.maxndash.matele',['nouveau','tele-semaine']),regl:regl('max'),vus:[...serie('0903747',30,3),film('0816692',5),film('0172495',9)]},
 {p:{profile_index:2,name:'Kids',avatar_url:'https://img.example/kids.png',uses_primary_plugins:true},addons:[[MT+'kids/manifest.json','Accueil Kids'],['https://recherche-kids.x.workers.dev/manifest.json','Recherche Kids'],['https://comet.example/SECRETCO/manifest.json','Comet'],['https://torrentio.example/torbox=SECRETTB/manifest.json','Torrentio',false]],coll:coll('univers','fr.maxndash.kids',['disney','pixar']),regl:regl('kids'),vus:[film('0126029',2),film('0114709',6)]},
 {p:{profile_index:3,name:'Nika',avatar_id:'av3',uses_primary_plugins:true,pin_enabled:true},addons:[['https://nika-perso.x.workers.dev/SECRETN/manifest.json','Accueil Nika'],[MT+'nika/manifest.json','Accueil Nika (secours)',false],['https://cataloguefr.pages.dev/FICHES/manifest.json','Fiches FR'],['https://watchly.elfhosted.com/SECRETW3/manifest.json','Watchly'],['https://torrentio.example/torbox=SECRETTB/manifest.json','Torrentio']],coll:coll('nika','fr.maxndash.nika',['pour-toi','deja-vus','autres-sorties','a-rattraper']),regl:regl('nika'),vus:serie('0988824',50,2)},
 ...['Famille','Cécile','Vincent'].map((n,i)=>({p:{profile_index:4+i,name:n,avatar_id:'av'+(4+i),uses_primary_addons:true,uses_primary_plugins:true},addons:[['https://xperience-app.com/VIEUX/manifest.json','Xperience ancien'],['https://comet.example/VIEUX/manifest.json','Comet ancien']],coll:coll('decouvrir','fr.maxndash.matele',['nouveau']),regl:regl(n)}))];
