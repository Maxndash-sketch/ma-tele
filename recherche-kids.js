// Recherche Kids : une recherche tolérante (mots dans le désordre, mots oubliés, fautes de frappe) DANS une liste fermée de titres jeunesse.
// La liste vient du dépôt ma-tele, refaite chaque jour par GitHub. Aucune requête vers un moteur de recherche : un titre absent de la liste ne peut pas apparaître.
const LISTE = 'https://maxndash-sketch.github.io/ma-tele/kids/index.json', PRETE = 'https://maxndash-sketch.github.io/ma-tele/kids/recherche.bin';
const VIDE = new Set('le la les l de du des d et a au aux un une en the of s c qu n y dans sur pour par ou est'.split(' '));
const norm = s => (s || '').replace(/œ/g, 'oe').replace(/æ/g, 'ae').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
// Comme ça se prononce : patte = pat, neige = neiges, fée = fe, ph = f
const son = m => m.replace(/ph/g, 'f').replace(/qu|ck|q/g, 'k').replace(/c(?=[aou]|$)/g, 'k').replace(/eau|au/g, 'o').replace(/(ey|ei|ie|y)$/, 'i').replace(/y/g, 'i').replace(/(.)\1+/g, '$1').replace(/(es|e|s|x|t)$/, r => (m.length > 3 ? '' : r)) || m;
const mots = s => { const w = norm(s).split(' ').filter(Boolean), u = w.filter(x => !VIDE.has(x)); return u.length ? u : w; };
const RANGS = [0, 1, 2].map(() => new Uint8Array(260));                          // réutilisés : rien à nettoyer en mémoire pendant une recherche
export function ecart(a, b, max, y = b.length) {  // distance de frappe entre a et les y premières lettres de b, coupée dès que ça dépasse max (1 ou 2)
  let x = a.length, d = 0; if (Math.abs(x - y) > max) return 9;
  while (x && y && a[x - 1] === b[y - 1]) x--, y--; while (d < x && d < y && a[d] === b[d]) d++;      // le début et la fin communs ne comptent pas
  const n = x - d, m = y - d; if (!n || !m) return n + m;
  if (max === 1) return (n === 1 && m === 1) || (n === 2 && m === 2 && a[d] === b[d + 1] && a[d + 1] === b[d]) ? 1 : 9;
  let [p, c, q] = RANGS; for (let j = 0; j <= m; j++) p[j] = j;
  for (let i = 1; i <= n; i++) {
    let min = c[0] = i; const l = a[d + i - 1];
    for (let j = 1; j <= m; j++) {
      const k = b[d + j - 1]; let v = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (l === k ? 0 : 1));
      if (i > 1 && j > 1 && l === b[d + j - 2] && a[d + i - 2] === k) v = Math.min(v, q[j - 2] + 1);
      c[j] = v; if (v < min) min = v;
    }
    if (min > max) return 9; const z = q; q = p; p = c; c = z;
  }
  return p[m];
}
// Liste préparée : elle arrive toute faite de GitHub (kids/recherche.bin, écrit par preparer() dans kids.py) et se lit sans calcul.
// 8 entiers [version, mots, noms, titres, liens, tailles des 3 textes], les tableaux ci-dessous, puis une fiche par ligne, décodée seulement si elle est affichée.
//   poids : par titre · fiches : début de chaque fiche · debut + liens : noms qui contiennent le mot · colle : début du nom collé · ordre : mots rangés par prononciation
//   lettres, rang, long : lettres présentes, mot et longueur, du mot le plus court au plus long · titre et nb : titre du nom, nombre de mots · film : 1 ou 0
export function ouvrir(t) {
  const [v, V, N, T, L, a, b, c] = new Uint32Array(t, 0, 8); let o = 32; if (v !== 1) throw new Error('version');
  const lis = (X, n) => { const x = new X(t, o, n); o += x.byteLength; return x; }, D = new TextDecoder(), texte = n => D.decode(lis(Uint8Array, n));
  const P = { poids: lis(Uint32Array, T), fiches: lis(Uint32Array, T + 1), lettres: lis(Uint32Array, V), debut: lis(Uint32Array, V + 1), colle: lis(Uint32Array, N), liens: lis(Uint16Array, L), ordre: lis(Uint16Array, V), rang: lis(Uint16Array, V), titre: lis(Uint16Array, N), nb: lis(Uint8Array, N), film: lis(Uint8Array, T), long: lis(Uint8Array, V) };
  P.vocab = texte(a).split(' '); P.sons = texte(b).split(' '); P.colles = texte(c); const F = new Uint8Array(t, o);
  if (P.vocab.length !== V || P.sons.length !== V || F.length !== P.fiches[T]) throw new Error('fichier incomplet');
  P.fiche = i => JSON.parse(D.decode(F.subarray(P.fiches[i], P.fiches[i + 1]))); return P;
}
const lettres = m => { let l = 0; for (let i = 0; i < m.length; i++) { const c = m.charCodeAt(i); l |= 1 << (c > 96 ? c - 97 : 26 + c % 6); } return l >>> 0; };
const alpha = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
export function preparer(L) {                     // secours, si le fichier préparé manque : même préparation, faite ici. L : [id, 'm'|'s', nom, année, affiche, poids, autres noms]
  const M = new Map(), titre = [], nb = [], colle = []; let colles = '';
  L.forEach((x, i) => { for (const n of [x[2], ...(x[6] || [])]) {
    const w = mots(n), k = titre.length; for (const m of w) { const l = M.get(m); if (!l) M.set(m, [k]); else if (l[l.length - 1] !== k) l.push(k); }
    if (k) colles += ' '; colle.push(colles.length); colles += norm(n).replace(/ /g, ''); titre.push(i); nb.push(w.length);
  } });
  const vocab = [...M.keys()].sort(alpha), S = vocab.map(son), ordre = vocab.map((_, k) => k).sort((a, b) => alpha(S[a], S[b]) || a - b), rang = [...ordre].sort((a, b) => vocab[a].length - vocab[b].length || a - b), debut = [0], liens = [];
  for (const m of vocab) { liens.push(...M.get(m)); debut.push(liens.length); }
  return { poids: L.map(x => x[5] || 0), lettres: rang.map(k => lettres(vocab[k])), debut, colle, liens, ordre, rang, titre, nb, film: L.map(x => +(x[1] === 'm')), long: rang.map(k => vocab[k].length), vocab, sons: ordre.map(k => S[k]), colles, fiche: i => L[i].slice(0, 5) };
}
const place = (A, m) => { let a = 0, b = A.length; while (a < b) { const c = (a + b) >> 1; if (A[c] < m) a = c + 1; else b = c; } return a; };   // premier rang où A n'est plus avant m
function pareils(P, a, dernier, pose) {           // tous les mots de la liste qui ressemblent au mot tapé, notés de 0 à 1
  const { vocab, sons, lettres: B, long, rang } = P, V = vocab.length, s = son(a), n = a.length;
  for (let k = place(vocab, a); k < V && vocab[k].startsWith(a); k++) if (vocab[k].length === n) pose(k, 1); else if (n > 1 || dernier) pose(k, .9);
  if (s.length > 2) for (let k = place(sons, s); k < V && sons[k] === s; k++) pose(P.ordre[k], .85);
  if (n < 4) return;
  const m = n >= 7 ? 2 : 1, moi = lettres(a), min = Math.max(4, n - m), fin = dernier ? 255 : n + 1;
  for (let j = place(long, min); j < V && long[j] <= fin; j++) {
    const autre = B[j], entier = long[j] <= n + 1; let x = moi & ~autre; x &= x - 1; if (m > 1) x &= x - 1; if (x) continue;           // plus de m lettres absentes de l'autre mot : inutile de comparer
    if (entier) { x = autre & ~moi; x &= x - 1; if (m > 1) x &= x - 1; if (x) continue; }
    const k = rang[j], e = ecart(a, vocab[k], m, entier ? vocab[k].length : n); if (e <= m) pose(k, .75 - .1 * e);
  }
}
export function chercher(P, texte, max = 30, type = '') {
  texte = norm(texte).replace(/^scoubi ?dou$/, 'scooby doo').replace(/\bkpop\b/, 'k pop');
  const w = mots(texte).slice(0, 8), W = w.length, colle = norm(texte).replace(/ /g, ''); if (!W || colle.length < 2) return [];
  const N = P.titre.length, touche = new Uint8Array(N), { debut, liens, titre } = P;
  const M = w.map((a, i) => { const t = new Float32Array(N); pareils(P, a, i === W - 1, (k, v) => { for (let j = debut[k], f = debut[k + 1]; j < f; j++) { const n = liens[j]; if (t[n] < v) { t[n] = v; touche[n] |= 1; } } }); return t; });
  if (colle.length >= 5) for (let p = P.colles.indexOf(colle), n = 0; p >= 0; p = P.colles.indexOf(colle, p + 1)) { while (n + 1 < N && P.colle[n + 1] <= p) n++; touche[n] |= 2; }
  const R = [];
  for (let n = 0; n < N;) {
    const i = titre[n]; let b = 0;
    for (; n < N && titre[n] === i; n++) {
      if (!touche[n]) continue;
      let t = 0, rates = 0; for (const v of M) if (v[n]) t += v[n]; else rates++;
      let v = rates && (W < 3 || rates > 1) ? 0 : t / W - (rates ? .25 : 0) + .15 * Math.min(1, W / P.nb[n]);
      if (v < 1 && touche[n] & 2) v = 1;
      if (v > b) b = v;
    }
    if (b > .5) R.push([b + Math.log10(10 + P.poids[i]) * .05, i, b]);
  }
  R.sort((a, b) => b[0] - a[0]); const haut = R.length ? R[0][0] : 0, net = R.some(r => r[2] >= 1);   // dès qu'un titre correspond vraiment, les simples ressemblances de frappe disparaissent
  return R.filter(r => r[0] > haut - .45 && (!net || r[2] > .84) && (!type || P.film[r[1]] === +(type === 'm'))).slice(0, max).map(r => P.fiche(r[1]));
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
  const lis = async u => { const r = await fetch(u, { cf: { cacheTtl: 3600, cacheEverything: true } }); if (!r.ok) throw new Error(r.status); return r; };
  try { P = ouvrir(await (await lis(PRETE)).arrayBuffer()); }
  catch (e) { if (P && e.message !== '404') return P; try { P = preparer((await (await lis(LISTE)).json()).titres); } catch (x) { if (!P) throw x; return P; } }     // fichier préparé absent : l'ancienne liste, plus lente
  quand = Date.now(); return P;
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
