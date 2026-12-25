// Recherche Kids : une recherche tolérante (mots dans le désordre, mots oubliés, fautes de frappe) DANS une liste fermée de titres jeunesse.
// La liste vient du dépôt ma-tele, refaite chaque jour par GitHub. Aucune requête vers un moteur de recherche : un titre absent de la liste ne peut pas apparaître.
const LISTE = 'https://maxndash-sketch.github.io/ma-tele/kids/index.json';
const VIDE = new Set('le la les l de du des d et a au aux un une en the of s c qu n y dans sur pour par ou est'.split(' '));
const norm = s => (s || '').replace(/œ/g, 'oe').replace(/æ/g, 'ae').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
// Comme ça se prononce : patte = pat, neige = neiges, fée = fe, ph = f
const son = m => m.replace(/ph/g, 'f').replace(/qu|ck|q/g, 'k').replace(/c(?=[aou]|$)/g, 'k').replace(/eau|au/g, 'o').replace(/(ey|ei|ie|y)$/, 'i').replace(/y/g, 'i').replace(/(.)\1+/g, '$1').replace(/(es|e|s|x|t)$/, r => (m.length > 3 ? '' : r)) || m;
const mots = s => { const w = norm(s).split(' ').filter(Boolean), u = w.filter(x => !VIDE.has(x)); return u.length ? u : w; };
function ecart(a, b, max) {                       // distance de frappe, coupée dès que ça dépasse max
  if (Math.abs(a.length - b.length) > max) return 9;
  let p = Array.from({ length: b.length + 1 }, (_, i) => i), q = null;
  for (let i = 1; i <= a.length; i++) {
    const c = [i]; let min = i;
    for (let j = 1; j <= b.length; j++) {
      let v = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (q && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) v = Math.min(v, q[j - 2] + 1);
      c.push(v); if (v < min) min = v;
    }
    if (min > max) return 9; q = p; p = c;
  }
  return p[b.length];
}
export function preparer(L) {                     // L : [id, 'm'|'s', nom, année, affiche, poids, autres noms]
  const V = new Map(), num = w => { let i = V.get(w); if (i === undefined) V.set(w, i = V.size); return i; };
  const T = L.map(x => ({ x, p: Math.log10(10 + (x[5] || 0)) * .05, noms: [x[2], ...(x[6] || [])].map(n => ({ w: mots(n).map(num), c: norm(n).replace(/ /g, '') })) }));
  const vocab = [...V.keys()]; return { T, vocab, sons: vocab.map(son) };
}
function pareil(a, s, w, sw, dernier) {           // ressemblance entre un mot tapé et un mot de titre, de 0 à 1
  if (w === a) return 1;
  if (w.startsWith(a) && (a.length > 1 || dernier)) return .9;
  if (sw === s && s.length > 2) return .85;
  if (a.length < 4 || w.length < 4) return 0;
  const m = a.length >= 7 ? 2 : 1, long = w.length > a.length + 1;
  if (long && !dernier) return 0;
  const e = ecart(a, long ? w.slice(0, a.length) : w, m); return e <= m ? .75 - .1 * e : 0;
}
export function chercher(P, texte, max = 30, type = '') {
  texte = norm(texte).replace(/^scoubi ?dou$/, 'scooby doo').replace(/\bkpop\b/, 'k pop');
  const w = mots(texte).slice(0, 8), colle = norm(texte).replace(/ /g, ''); if (!w.length || colle.length < 2) return [];
  const N = w.map((a, i) => { const s = son(a), t = new Float32Array(P.vocab.length); for (let k = 0; k < t.length; k++) t[k] = pareil(a, s, P.vocab[k], P.sons[k], i === w.length - 1); return t; });
  const R = [];
  for (const f of P.T) {
    let b = 0;
    for (const n of f.noms) {
      let t = 0, rates = 0;
      for (const v of N) { let m = 0; for (const k of n.w) if (v[k] > m) m = v[k]; if (m) t += m; else rates++; }
      let v = rates && (w.length < 3 || rates > 1) ? 0 : t / w.length - (rates ? .25 : 0) + .15 * Math.min(1, w.length / n.w.length);
      if (v < 1 && colle.length >= 5 && n.c.includes(colle)) v = 1;
      if (v > b) b = v;
    }
    if (b > .5) R.push([b + f.p, f.x, b]);
  }
  R.sort((a, b) => b[0] - a[0]); const haut = R.length ? R[0][0] : 0, net = R.some(r => r[2] >= 1);   // dès qu'un titre correspond vraiment, les simples ressemblances de frappe disparaissent
  return R.filter(r => r[0] > haut - .45 && (!net || r[2] > .84) && (!type || r[1][1] === type)).slice(0, max).map(r => r[1]);
}
const IMG = 'https://images.justwatch.com';
export const carte = x => ({ id: x[0], type: x[1] === 'm' ? 'movie' : 'series', name: x[2], releaseInfo: String(x[3] || ''), poster: IMG + x[4] });
const MANIFESTE = { id: 'fr.maxndash.kids.recherche', version: '1.1.0', name: 'Recherche Kids', description: 'Recherche tolérante dans une liste fermée de films et dessins animés pour enfants.', resources: ['catalog', { name: 'meta', types: ['movie', 'series'], idPrefixes: ['tt', 'tmdb:'] }], types: ['movie', 'series'], idPrefixes: ['tt', 'tmdb:'], catalogs: [{ type: 'movie', id: 'films', name: 'Films', extra: [{ name: 'search', isRequired: true }] }, { type: 'series', id: 'series', name: 'Dessins animés et séries', extra: [{ name: 'search', isRequired: true }] }] };
// Fiches en français (Catalogue FR), et Cinemeta en secours : résumé, saisons, épisodes.
const FICHES = ['https://cataloguefr.pages.dev/eyJuIjoiRmljaGVzIEZSIiwiciI6W10sImQiOjAsImMiOltdLCJzdiI6MSwic2ciOjEsInR2IjoyfQ/meta/', 'https://v3-cinemeta.strem.io/meta/'];
async function fiche(chemin) {
  for (const u of FICHES) try {
    const r = await fetch(u + chemin, { cf: { cacheTtl: 10800, cacheEverything: true }, signal: AbortSignal.timeout(7000) }), t = r.ok ? await r.text() : '';
    if (/^\s*\{\s*"meta"\s*:\s*\{\s*"/.test(t)) return new Response(t, { headers: { 'content-type': 'application/json; charset=utf-8', 'access-control-allow-origin': '*', 'cache-control': 'public, max-age=10800' } });
  } catch (e) {}
  return json({ meta: null }, 404, 60);
}
let P = null, quand = 0;
async function liste() {
  if (P && Date.now() - quand < 36e5) return P;
  try { const r = await fetch(LISTE, { cf: { cacheTtl: 3600, cacheEverything: true } }); if (!r.ok) throw new Error(r.status); P = preparer((await r.json()).titres); quand = Date.now(); } catch (e) { if (!P) throw e; }
  return P;
}
const json = (o, s = 200, t = 3600) => new Response(JSON.stringify(o), { status: s, headers: { 'content-type': 'application/json; charset=utf-8', 'access-control-allow-origin': '*', 'cache-control': `public, max-age=${t}` } });
export default {
  async fetch(req) {
    const u = new URL(req.url);
    if (u.pathname === '/' || u.pathname === '/manifest.json') return json(MANIFESTE);
    const f = u.pathname.match(/^\/meta\/((?:movie|series)\/(?:tt|tmdb(?::|%3A))\d+\.json)$/i); if (f) return fiche(f[1]);
    const m = u.pathname.match(/^\/catalog\/(movie|series)\/(recherche|films|series)\/search=([^&]+?)(?:&.*)?\.json$/);
    if (!m) return json({ metas: [] }, 404, 60);
    try { return json({ metas: chercher(await liste(), decodeURIComponent(m[3]), 30, m[2] === 'recherche' ? '' : m[1] === 'movie' ? 'm' : 's').map(carte) }); } catch (e) { return json({ metas: [] }, 200, 30); }
  }
};
