import {creer,A} from './faux.mjs';import {nav,ouvrir,connecter,choix,installer,vue} from './page.mjs';
const b=await nav(),E=await creer().demarrer();const c=E.compte('max@exemple.fr','x',structuredClone(A));const avant=structuredClone(c);
const {p,J}=await ouvrir(b,E);console.log(await connecter(p,'max@exemple.fr','x'));await p.waitForSelector('#t .l');console.log(await choix(p),'réglages cochés:',await p.isChecked('#r'));
let e0=E.ecrits.length;console.log(await installer(p));console.log('téléchargement',J.tele.map(t=>[t.nom,'écritures déjà faites:',t.ecrits]));
console.log('écritures',E.ecrits.map(w=>w.f+(w.b.p_profile_id?':'+w.b.p_profile_id:'')+' ('+w.qui+')').join(', '));for(let i=1;i<=6;i++)console.log(i,vue(c,i));
{const k=c.coll[2],g=k.find(x=>x.id==='pour-les-grands');console.log('collections Kids',k.map(x=>x.title),'| cases des grands',g?.folders.map(f=>[f.id,f.title,f.sources[0].catalogId,f.sources.length,f.coverImageUrl.split('/').pop()].join(' ')),'| anciennes intactes',JSON.stringify(k.slice(0,-1))===JSON.stringify(avant.coll[2]));}
console.log('Nika inchangé',JSON.stringify(c.addons[3])===JSON.stringify(avant.addons[3]),JSON.stringify(c.coll[3])===JSON.stringify(avant.coll[3]),JSON.stringify(c.profils[2])===JSON.stringify(avant.profils[2]));
console.log('profils',c.profils.map(q=>[q.name,q.avatar_id,q.avatar_url,q.avatar_color_hex,q.pin_enabled]).join(' ; '));
const fs=await import('fs');const f=await J.tele[0].d.path();const s=JSON.parse(fs.readFileSync(f));console.log('sauvegarde: profils',Object.keys(s.addons),'champs',Object.keys(s),'jeton dedans?',/jwt\.|rt\./.test(JSON.stringify(s)));
const etat1=JSON.stringify([c.profils,c.addons,c.coll,c.regl]);
console.log('--- 2e installation, même page');console.log(await installer(p));console.log('identique',JSON.stringify([c.profils,c.addons,c.coll,c.regl])===etat1);
console.log('--- 2e installation, page rechargée');await p.reload();await connecter(p,'max@exemple.fr','x');await p.waitForSelector('#t .l');console.log(await choix(p));console.log(await installer(p));console.log('identique',JSON.stringify([c.profils,c.addons,c.coll,c.regl])===etat1);for(let i=1;i<=6;i++)console.log(i,vue(c,i));
console.log('console',J.console,'erreurs',J.erreurs,'dialogues',J.dial.length);console.log('adresses appelées avec secret ?',J.reqs.filter(r=>/SECRET|jwt\.|rt\.|max@/.test(r)));console.log('stockage',await p.evaluate(()=>[localStorage.length,sessionStorage.length,document.cookie,location.href.length]));
console.log('KV écritures',E.kvEcrits,E.kvHist.join(' '),'clés',[...E.kv.keys()].map(k=>k.replace(/[0-9a-z]{32}/,'…')));
console.log('DOM contient secret ?',/SECRET|jwt\.|rt\./.test(await p.content()));
await b.close();E.fermer();process.exit()
