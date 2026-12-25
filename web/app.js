/* Chat page. Nothing is kept: the context lives only in this tab. All text is inserted as text nodes, never as HTML. */
'use strict';

const UI = {
  fr: {
    toutes: 'Toutes les démarches', langue: 'Langue du site', conversation: 'Conversation',
    promesse: 'Le bon guichet, le trajet, le coût et les pièces, avant de partir.',
    question: 'Quelle démarche, dans quelle commune ?',
    champ: 'Votre démarche et votre commune', exempleChamp: 'Passeport à Ouarzazate',
    parler: 'Parler', envoyer: 'Envoyer', ecoute: "J'écoute", annuler: 'Annuler', langueVocal: 'Langue du vocal', fermer: 'Fermer',
    discret: "Aucun message n'est enregistré par notre serveur. N'envoyez ni nom ni numéro de carte.",
    vocalInfo: 'Vocal : votre voix est transcrite par Groq et Mistral, la réponse est lue par une voix de Mistral ou Microsoft.',
    listeTitre: 'Choisissez une démarche', filtrer: 'Chercher une démarche', listeVide: 'Aucune fiche avec ces mots. Fermez cette liste et écrivez votre demande : je cherche aussi dans la liste officielle.',
    recommencer: 'Idara Qriba, nouvelle demande', cherche: 'Je cherche…', panne: 'Le service ne répond pas. Réessayez dans un instant.',
    vocalPanne: 'Le vocal ne marche pas pour le moment. Écrivez votre demande.', micBloque: 'Le micro est bloqué. Autorisez-le dans le navigateur, ou écrivez votre demande.',
    vocalMoi: 'Message vocal', rienCompris: 'Message vocal, non compris', audio: 'Réponse audio', oui: 'Oui',
    officiel: 'officiel', calcule: 'calculé', hypothese: 'hypothèse', indisponible: 'indisponible',
    ou: 'Où aller', combien: 'Combien prévoir', quand: 'Délai', apporter: 'À apporter',
    sur: (a, b) => `${a} sur ${b} prêtes`, chezVous: 'Dans votre commune', douar: 'Depuis un douar éloigné, comptez plus.', aller: "à l'aller", instant: "Moins d'une minute",
    adresseInconnue: 'Adresse inconnue', manqueCommune: "C'est votre commune, mais l'adresse du bureau manque dans mes données.",
    manqueArr: "C'est votre arrondissement, mais l'adresse du bureau manque dans mes données.",
    manque: 'Je ne sais pas où il se trouve exactement : il manque dans mes données. Demandez à votre commune.',
    confirmer: 'À confirmer avant de partir.', carte: 'Voir sur la carte',
    arr: x => `Pour un trajet plus juste, donnez aussi votre arrondissement, par exemple « ${x} ».`,
    frais: 'Frais', transport: 'Transport', temps: 'Temps passé en route', variable: 'variables', horsFrais: 'Déplacements seulement, hors frais.',
    partage: 'en grand taxi partagé ou en car', taxi: 'en taxi', nonDispo: 'Coût total indisponible',
    fois: (n, x) => `${n} aller-retour x ${x}`,
    hyp: (n, km, h) => `Estimation avec ${n} déplacement(s), ${km} DH/km et ${h} DH pour une heure. L'attente n'est pas comptée.`,
    poche: x => `Argent à sortir : ${x} DH. Le reste est la valeur de votre temps.`, autre: (nom, x) => `En ${nom} : ${x} DH.`,
    sansPieces: "Je ne sais pas : je n'ai pas trouvé de liste officielle.", enLigne: 'En ligne', ouvrir: 'Ouvrir le site',
    source: (nom, d) => `Source : ${nom}, consultée le ${d}.`, voirSource: 'Voir la fiche officielle', voirListe: 'Voir les démarches', tableau: 'Tableau de bord', voirTableau: 'Voir cette commune sur le tableau de bord',
    exemples: ['Casier judiciaire à Imilchil', 'Acte de naissance à Tazarine', 'بغيت لاكارط فورزازات'],
  },
  ar: {
    toutes: 'المساطر كاملين', langue: 'لغة الموقع', conversation: 'المحادثة',
    promesse: 'الإدارة المناسبة، الطريق، الثمن والوثائق، قبل ما تمشي.',
    question: 'شنو الوثيقة، وفأينا جماعة؟',
    champ: 'الوثيقة والجماعة ديالك', exempleChamp: 'الباسبور فورزازات',
    parler: 'هضر', envoyer: 'صيفط', ecoute: 'كنسمع ليك', annuler: 'إلغاء', langueVocal: 'لغة الهضرة', fermer: 'سد',
    discret: 'السيرفور ديالنا ما كيسجل حتى رسالة. ما تصيفطش السمية ولا رقم البطاقة.',
    vocalInfo: 'الصوت: Groq و Mistral كيكتبو الهضرة ديالك، والجواب كيقراه صوت ديال Mistral ولا Microsoft.',
    listeTitre: 'ختار المسطرة', filtrer: 'قلب على مسطرة', listeVide: 'ما كايناش فيشة بهاد الكلمات. سد هاد اللائحة وكتب الطلب ديالك: كنقلب حتى فاللائحة الرسمية.',
    recommencer: 'إدارة قريبة، طلب جديد', cherche: 'كنقلب…', panne: 'الخدمة ما كتجاوبش. عاود من بعد شوية.',
    vocalPanne: 'الصوت ما خدامش دابا. كتب الطلب ديالك.', micBloque: 'الميكرو مسدود. سمح ليه فالمتصفح، ولا كتب الطلب ديالك.',
    vocalMoi: 'رسالة صوتية', rienCompris: 'رسالة صوتية، ما تفهماتش', audio: 'الجواب بالصوت', oui: 'نعم',
    officiel: 'رسمي', calcule: 'محسوب', hypothese: 'فرضية', indisponible: 'ما متوفرش',
    ou: 'فين تمشي', combien: 'شحال غادي يتقام', quand: 'المدة', apporter: 'الوثائق المطلوبة',
    sur: (a, b) => `${a} من ${b} واجدين`, chezVous: 'فالجماعة ديالك', douar: 'إلا كنتي فدوار بعيد، زيد الوقت.', aller: 'ذهاب', instant: 'أقل من دقيقة',
    adresseInconnue: 'العنوان ما معروفش', manqueCommune: 'هي الجماعة ديالك، ولكن العنوان ديال المكتب ما كاينش فالمعطيات ديالي.',
    manqueArr: 'هي المقاطعة ديالك، ولكن العنوان ديال المكتب ما كاينش فالمعطيات ديالي.',
    manque: 'ما عرفتش فين كاين بالضبط: ما كاينش فالمعطيات ديالي. سول الجماعة ديالك.',
    confirmer: 'تأكد من العنوان قبل ما تمشي.', carte: 'شوف فالخريطة',
    arr: () => 'باش تكون الطريق مضبوطة، قول ليا حتى المقاطعة ديالك.',
    frais: 'الواجبات', transport: 'النقل', temps: 'الوقت فالطريق', variable: 'كتبدل على حساب الحالة', horsFrais: 'التنقل بوحدو، بلا الواجبات.',
    taxi: 'بالطاكسي', nonDispo: 'التكلفة الإجمالية ما متوفراش',
    fois: (n, x) => `${n} ذهاب وإياب x ${x}`,
    hyp: (n, km, h) => `تقدير على حساب ${n} تنقل، ${iso(km + ' DH/km')} و ${iso(h + ' DH')} للساعة. الانتظار ما محسوبش.`,
    poche: x => `الفلوس اللي غادي تخرج: ${iso(x + ' DH')}. والباقي هو قيمة الوقت ديالك.`, autre: (nom, x) => `ب${nom}: ${iso(x + ' DH')}.`,
    sansPieces: 'ما عرفتش: ما لقيتش لائحة رسمية.', enLigne: 'فالأنترنت', ouvrir: 'حل الموقع',
    source: (nom, d) => `المصدر: ${nom}، ${d}.`, voirSource: 'شوف الفيشة الرسمية', voirListe: 'شوف المساطر', tableau: 'لوحة الأرقام', voirTableau: 'شوف هاد الجماعة فلوحة الأرقام (بالفرنسية)',
    exemples: ['بغيت لاكارط فورزازات', 'عقد الازدياد فتازارين', 'السجل العدلي فإملشيل'],
  },
};

const $ = id => document.getElementById(id);
const corps = document.body, fil = $('fil'), composeur = $('composeur'), saisie = $('saisie'), envoi = $('envoyer'), mic = $('micro');
let ctx = null, tour = 0, occupe = false, lecteur = null, demarches = null, surAccueil = true, tableau = null;
let site = (navigator.language || '').toLowerCase().startsWith('ar') ? 'ar' : 'fr';
let langueVocal = 'ar';

/* ---------- small helpers ---------- */
function el(tag, attrs = {}, ...enfants) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) n[k] = v; else n.setAttribute(k, v === true ? '' : v);
  }
  n.append(...enfants.flat().filter(e => e != null && e !== false));
  return n;
}
function icone(nom, classe) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), u = document.createElementNS('http://www.w3.org/2000/svg', 'use');
  u.setAttribute('href', '#' + nom); s.setAttribute('aria-hidden', 'true'); if (classe) s.setAttribute('class', classe); s.append(u); return s;
}
const iso = t => `\u2066${t}\u2069`; // keeps a number and its unit together in right-to-left text
const colle = t => (t || '').replace(/-(?=\S)/g, '-\u2060'); // « Er-Rich » stays on one line
const sites = u => /^https?:\/\//.test(u || '') ? u : null;
const lien = (href, texte) => sites(href) && el('a', { href, target: '_blank', rel: 'noopener', class: 'lien-fort' }, texte);
/** Same rounding as the server: no decimals from 100 DH up or for whole amounts. */
function dh(v) {
  const d = Number.isInteger(v) || v >= 100 ? 0 : 2;
  const [a, b] = v.toFixed(d).split('.');
  return a.replace(/\B(?=(\d{3})+$)/g, '\u202f') + (b ? ',' + b : '');
}
function duree(m, l) {
  const t = Math.round(m), h = Math.floor(t / 60), r = t % 60;
  if (!t) return UI[l].instant;
  if (l === 'ar') return h && r ? `${h} س و ${r} د` : h ? `${h} س` : `${r} دقيقة`;
  return h ? `${h} h ${String(r).padStart(2, '0')}` : `${r} min`;
}
/** Text of the bot: links become links, *bold* becomes bold. */
function riche(t) {
  return t.split(/(https?:\/\/[^\s]+|\*[^*\n]+\*)/).map(p =>
    /^https?:\/\//.test(p) ? el('a', { href: p, target: '_blank', rel: 'noopener' }, p) : /^\*[^*\n]+\*$/.test(p) ? el('strong', {}, p.slice(1, -1)) : p);
}

/* ---------- answer sheet: every value keeps its label ---------- */
function etiquette(e, l) {
  const k = { 'officiel': 'officiel', 'calculé': 'calcule', 'hypothèse': 'hypothese', 'indisponible': 'indisponible' }[e];
  return k ? el('span', { class: 'etq ' + k }, UI[l][k]) : null;
}
function trajet(r, l) {
  const t = UI[l], loc = r.guichet.localise, depart = l === 'ar' ? r.commune.nom_ar || r.commune.nom_affiche : r.commune.nom_affiche;
  const ici = loc && loc.dans_la_commune, min = r.trajet.minutes_aller.valeur, km = r.trajet.km_aller.valeur;
  const milieu = !loc ? el('span', {}, t.adresseInconnue) : ici ? el('span', {}, t.chezVous)
    : el('span', {}, duree(min, l), el('small', {}, `${iso(dh0(km) + ' km')} ${t.aller} `, `(${t.calcule})`));
  return el('div', { class: 'trajet' + (loc ? '' : ' inconnu') },
    el('span', { class: 'depart', 'aria-hidden': 'true' }), el('span', { class: 'ligne', 'aria-hidden': 'true' }), icone('i-epingle', 'epingle'),
    el('div', { class: 'durees' }, el('span', {}, colle(depart)), milieu, el('span', {}, loc ? colle(l === 'ar' ? loc.commune_ar : loc.commune) : '')));
}
const dh0 = v => v.toFixed(0).replace(/\B(?=(\d{3})+$)/g, '\u202f');

function lieu(r, l) {
  const t = UI[l], g = r.guichet, loc = g.localise, s = el('section', {}, el('h3', {}, t.ou), el('p', {}, g.competent[l]));
  if (loc) {
    const nonVerifie = (loc.a_confirmer || '').startsWith('à confirmer');
    s.append(el('p', {}, el('strong', {}, l === 'ar' ? `${loc.nom_type_ar}، ${loc.commune_ar}` : colle(loc.nom))));
    if (loc.a_confirmer || g.etiquette !== 'officiel') {
      const raison = l === 'fr' && loc.a_confirmer ? loc.a_confirmer.replace(/^à confirmer\s*:\s*/, '') : '';
      s.append(el('p', { class: 'petit' }, el('span', { class: 'averti' }, t.confirmer), raison ? ` ${raison[0].toUpperCase()}${raison.slice(1)}.` : '',
        g.etiquette !== 'officiel' && !nonVerifie ? [' ', etiquette(g.etiquette, l)] : ''));
    }
    if (loc.dans_la_commune) s.append(el('p', { class: 'petit' }, t.douar));
    if (loc.lat != null) s.append(lien(`https://www.openstreetmap.org/?mlat=${loc.lat}&mlon=${loc.lon}#map=17/${loc.lat}/${loc.lon}`, t.carte));
  } else {
    s.append(el('p', { class: 'averti' }, g.type === 'commune' ? (r.commune.niveau === 'arrondissement' ? t.manqueArr : t.manqueCommune) : t.manque));
  }
  if (r.commune.arrondissements.length) s.append(el('p', { class: 'petit' }, t.arr(r.commune.arrondissements[0])));
  return s;
}
function cout(r, l) {
  const t = UI[l], c = r.cout, f = r.frais, h = r.hypotheses, n = h.nb_deplacements.valeur, loc = r.guichet.localise;
  const tr = c.transport_aller_retour.valeur, tp = c.temps_perdu_aller_retour.valeur, total = c.total.valeur, unite = x => iso(x + ' DH');
  const routes = tr != null && tp != null ? n * (tr + tp) : null, somme = total != null ? total : f.valeur == null ? routes : null;
  const moyen = !tr ? '' : loc.meme_ville ? t.taxi : l === 'fr' ? 'en ' + r.transport.nom.fr : 'ب' + r.transport.nom.ar;
  const s = el('section', {}, el('h3', {}, t.combien));
  s.append(el('p', { class: 'montant' + (somme == null ? ' rien' : '') }, somme == null ? t.nonDispo : unite(dh(somme))));
  if (total == null && somme != null) s.append(el('p', { class: 'petit' }, t.horsFrais));
  if (somme > 0) {
    const parts = [['c-frais', total != null ? f.valeur : 0], ['c-transport', n * tr], ['c-temps', n * tp]].filter(p => p[1] > 0);
    s.append(el('div', { class: 'part', 'aria-hidden': 'true' }, parts.map(([k, v]) => el('i', { class: k, style: `flex:${v} 1 0` }))));
  }
  const d = el('dl', { class: 'detail' });
  const rang = (k, nom, val, note) => d.append(el('div', {}, el('i', { class: k, 'aria-hidden': 'true' }), el('dt', {}, nom), el('dd', {}, val), note && el('small', {}, note)));
  // The detail of the fees exists in French only
  rang('c-frais', [t.frais, ' ', etiquette(f.etiquette, l)], f.valeur == null ? (f.etiquette === 'indisponible' ? t.indisponible : t.variable) : unite(dh(f.valeur)), l === 'fr' ? f.detail : '');
  if (routes != null) {
    rang('c-transport', [t.transport, ' ', etiquette('calculé', l)], unite(dh(n * tr)), tr ? `${t.fois(n, unite(dh(tr)))}${l === 'ar' ? '،' : ','} ${moyen}` : '');
    rang('c-temps', [t.temps, ' ', etiquette('calculé', l)], unite(dh(n * tp)), t.fois(n, unite(dh(tp))));
  }
  s.append(d);
  if (routes != null) {
    s.append(el('p', { class: 'petit' }, etiquette('hypothèse', l), ' ' + t.hyp(n, dh(h.tarif_km_dh.valeur), dh(h.valeur_heure_dh.valeur))));
    if (loc && !loc.meme_ville && f.valeur != null) {
      const autres = Object.values(r.transport.autres).filter(o => o.valeur != null).map(o => ' ' + t.autre(o.nom[l], dh(o.valeur)));
      s.append(el('p', { class: 'petit' }, t.poche(dh(f.valeur + n * tr)), ...autres));
    }
  }
  return s;
}
function pieces(r, l) {
  const t = UI[l], docs = r.pieces[l], s = el('section', { class: 'pieces' });
  if (!docs || !docs.length) { s.append(el('h3', {}, t.apporter), el('p', {}, t.sansPieces)); return s; }
  const compte = el('span', { class: 'compte', role: 'status' }), liste = el('ul', {}, docs.map(d => el('li', {}, el('label', {}, el('input', { type: 'checkbox' }), el('span', {}, d)))));
  const dire = () => { compte.textContent = t.sur(liste.querySelectorAll(':checked').length, docs.length); };
  liste.onchange = dire; dire();
  s.append(el('h3', {}, t.apporter, ' ', docs.length > 1 && compte), liste);
  return s;
}
function fiche(r, l) {
  const t = UI[l], e = r.en_ligne, jour = r.source.consulte_le.split('-').reverse().join('/');
  return el('article', { class: 'fiche', lang: l, dir: l === 'ar' ? 'rtl' : 'ltr' },
    el('div', { class: 'fiche-tete' }, el('h2', {}, r.demarche[l]), trajet(r, l)),
    el('div', { class: 'fiche-corps' },
      e && el('section', { class: 'enligne large' }, el('h3', {}, t.enLigne), el('p', {}, e[l]), lien(e.url, t.ouvrir)),
      el('div', { class: 'colonne' }, lieu(r, l), pieces(r, l)),
      el('div', { class: 'colonne' }, cout(r, l), el('section', {}, el('h3', {}, t.quand), el('p', {}, r.delai[l]))),
      r.precision && el('p', { class: 'large petit' }, r.precision[l]),
      el('div', { class: 'source large petit' }, el('p', {}, t.source(r.source.nom, jour)), lien(r.source.url, t.voirSource),
        tableau && el('br'), tableau && lien(`${tableau}/fiche?${new URLSearchParams({ commune: r.commune.ville, demarche: r.demarche.id })}`, t.voirTableau))));
}

/* ---------- conversation ---------- */
function message(r) {
  if (r.type === 'reponse' && r.resultat) return fiche(r.resultat, r.langue);
  const l = r.langue === 'ar' ? 'ar' : 'fr';
  let t = r.texte, long = false;
  // The buttons already show the numbered choices, and the list has its own window
  if (r.options.length) t = t.replace(/\n\d+\. .*/g, '');
  t = t.replace(/(?:Je connais|كنعرف) ?: [^\n]*/g, () => { long = true; return ''; }).trim();
  const b = el('div', { class: 'dit' + (r.type === 'je_ne_sais_pas' ? ' nsp' : ''), lang: l, dir: l === 'ar' ? 'rtl' : 'ltr' });
  for (const p of t.split(/\n{2,}/)) b.append(el('p', {}, riche(p.replace(/^\p{Extended_Pictographic}\uFE0F? */gmu, ''))));
  if (long) b.append(el('button', { type: 'button', class: 'lien', onclick: ouvrirListe }, UI[l].voirListe));
  return b;
}
const moi = t => { const m = el('div', { class: 'moi', dir: 'auto' }, t); fil.append(m); return m; };
const avis = t => el('div', { class: 'dit nsp' }, el('p', {}, t));
const calme = () => matchMedia('(prefers-reduced-motion:reduce)').matches;
const montrer = n => n.scrollIntoView({ block: 'start', behavior: calme() ? 'auto' : 'smooth' });
function choix(liste) {
  if (!liste || !liste.length) return;
  fil.append(el('div', { class: 'choix' + (liste.every(o => o.length < 6) ? ' court' : '') }, liste.map(o => el('button', { type: 'button', dir: 'auto', onclick: () => envoyer(o) }, o))));
}
function occuper(v) { occupe = v; envoi.disabled = mic.disabled = v; }

/** The composer and the logo travel between the cover and the conversation. */
function passer(accueil) {
  if (surAccueil === accueil) return;
  surAccueil = accueil; // the transition changes the page a little later
  const f = () => { corps.classList.toggle('accueil', accueil); $(accueil ? 'place-couverture' : 'place-bas').append(composeur); scrollTo(0, 0); };
  if (document.startViewTransition && !calme()) document.startViewTransition(f); else f();
}
async function poster(url, corpsJson) {
  const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpsJson) });
  if (!r.ok) throw new Error(r.status);
  return r;
}
/** One exchange. `demande` returns the answer of the server; a restart in the meantime cancels it. */
async function echange(bulle, demande, rate) {
  const mien = ++tour, att = el('p', { class: 'attend' }, UI[site].cherche);
  fil.querySelectorAll('.choix').forEach(e => e.remove());
  occuper(true); fil.append(att); montrer(bulle);
  let r = null;
  try { r = await demande(); } catch { /* shown below */ }
  if (mien !== tour) return null;
  att.remove(); occuper(false);
  if (!r) { fil.append(avis(rate)); return null; }
  ctx = r.contexte;
  const m = message(r); fil.append(m); choix(r.options); montrer(bulle);
  return { r, m };
}
async function envoyer(texte, dire = texte, contexte = ctx) {
  texte = texte.trim();
  if (!texte || occupe) return;
  passer(false); saisie.value = '';
  const fini = await echange(moi(dire), async () => (await poster('/chat', { message: texte, contexte })).json(), UI[site].panne);
  if (!fini && !occupe && !surAccueil) saisie.value = dire;
  if (matchMedia('(hover:hover)').matches) saisie.focus({ preventScroll: true });
}
function recommencer() {
  tour++; ctx = null; occuper(false); if (lecteur) lecteur.pause(); if (prise) prise.arreter(false);
  fil.replaceChildren(); saisie.value = ''; passer(true);
}

/* ---------- voice ---------- */
let prise = null; // current recording
async function lire(noeud, texte, langue) {
  const mien = tour;
  try {
    const son = await (await poster('/voix', { texte, langue })).blob();
    if (mien !== tour) return;
    if (lecteur) lecteur.pause();
    lecteur = el('audio', { controls: true, src: URL.createObjectURL(son), 'aria-label': UI[langue].audio });
    noeud.before(lecteur); lecteur.play().catch(() => {});
  } catch { /* the written answer is enough */ }
}
async function vocal(blob, langue) {
  passer(false);
  const bulle = moi(UI[site].vocalMoi);
  const fini = await echange(bulle, async () => {
    const u = new Uint8Array(await blob.arrayBuffer()); let s = '';
    for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768));
    return (await poster('/vocal', { audio: btoa(s), type: blob.type || 'audio/webm', langue, contexte: ctx })).json();
  }, UI[site].vocalPanne);
  if (!fini) return;
  bulle.textContent = fini.r.entendu || UI[site].rienCompris;
  if (fini.r.oral) lire(fini.m, fini.r.oral, fini.r.langue);
}
function choisirVocal(l) { langueVocal = l; document.querySelectorAll('[data-vocal]').forEach(b => b.setAttribute('aria-pressed', b.dataset.vocal === l)); }
mic.onclick = async () => {
  if (prise || occupe) return;
  if (lecteur) lecteur.pause();
  let flux;
  mic.disabled = true;
  try { flux = await navigator.mediaDevices.getUserMedia({ audio: true }); } catch {
    mic.disabled = false; passer(false); const a = avis(UI[site].micBloque); fil.append(a); montrer(a); return;
  }
  mic.disabled = false;
  const bouts = [], debut = Date.now(), rec = new MediaRecorder(flux), point = document.querySelector('.niveau');
  let garder = true, horloge = 0, son = null;
  try { // ring that follows the real sound level
    son = new AudioContext(); const an = son.createAnalyser(); an.fftSize = 512; son.createMediaStreamSource(flux).connect(an); const d = new Uint8Array(an.fftSize);
    const suivre = () => { if (!prise) return; an.getByteTimeDomainData(d); let m = 0; for (const x of d) m = Math.max(m, Math.abs(x - 128)); if (!calme()) point.style.setProperty('--son', 1 + m / 40); requestAnimationFrame(suivre); };
    requestAnimationFrame(suivre);
  } catch { /* no ring, the recording still works */ }
  const affiche = () => { const s = Math.floor((Date.now() - debut) / 1000); $('chrono').textContent = `0:${String(s).padStart(2, '0')}`; if (s >= 30) prise && prise.arreter(true); };
  prise = { arreter(envoyerSon) { garder = envoyerSon; if (rec.state !== 'inactive') rec.stop(); } };
  rec.ondataavailable = e => bouts.push(e.data);
  rec.onstop = () => {
    clearInterval(horloge); flux.getTracks().forEach(t => t.stop()); if (son) son.close(); prise = null;
    $('ecoute').hidden = true; $('formulaire').hidden = false;
    if (garder && Date.now() - debut > 600) vocal(new Blob(bouts, { type: rec.mimeType }), langueVocal); else mic.focus();
  };
  rec.start(); affiche(); horloge = setInterval(affiche, 250);
  $('formulaire').hidden = true; $('ecoute').hidden = false; $('terminer').focus();
};
$('terminer').onclick = () => prise && prise.arreter(true);
$('annuler').onclick = () => prise && prise.arreter(false);

/* ---------- list of procedures ---------- */
const plat = s => s.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f\u064b-\u0655ـ]/g, '').replace(/[أإآٱ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/œ/g, 'oe');
function filtrer() {
  const mots = plat($('filtre').value).split(/\s+/).filter(Boolean);
  const vus = (demarches || []).filter(d => mots.every(m => plat(d.nom.fr + ' ' + d.nom.ar).includes(m)));
  $('liste-corps').replaceChildren(...vus.map(d => el('li', {}, el('button', { type: 'button', onclick: () => prendre(d) }, d.nom[site]))));
  $('liste-vide').hidden = !demarches || vus.length > 0;
}
async function chargerListe() {
  const r = await fetch('/demarches?toutes=true'); if (!r.ok) throw new Error(r.status);
  demarches = await r.json();
}
async function ouvrirListe() {
  $('filtre').value = ''; $('liste').showModal();
  if (!demarches) {
    try { await chargerListe(); } catch { $('liste-corps').replaceChildren(el('li', { class: 'liste-vide' }, UI[site].panne)); return; }
  }
  demarches.sort((a, b) => a.nom[site].localeCompare(b.nom[site], site));
  filtrer();
}
/** The sheet is sent by its identifier: "1" answers a question whose only choice is this sheet. */
function prendre(d) {
  $('liste').close();
  envoyer('1', d.nom[site], { demarche: null, commune: ctx ? ctx.commune : null, choix_demarche: [d.id], langue: site });
}

/* ---------- links with the dashboard ---------- */
async function relier() {
  try {
    tableau = sites((await (await fetch('/liens')).json()).tableau_de_bord);
    if (tableau) { $('tableau').href = tableau; $('tableau').hidden = false; }
  } catch { /* the page works without the dashboard */ }
  // Coming from the dashboard: /?commune=<code>&demarche=<id>
  const p = new URLSearchParams(location.search), commune = p.get('commune'), id = p.get('demarche');
  if (!/^\d{5,9}$/.test(commune || '') || !/^\w{2,40}$/.test(id || '')) return;
  history.replaceState(null, '', '/'); // a reload starts again from the cover
  await chargerListe().catch(() => {});
  const d = (demarches || []).find(x => x.id === id);
  if (d && surAccueil && !occupe) envoyer('1', d.nom[site], { demarche: null, commune, choix_demarche: [id], langue: site });
}

/* ---------- language of the page ---------- */
function traduire(l) {
  site = l;
  document.documentElement.lang = l; document.documentElement.dir = l === 'ar' ? 'rtl' : 'ltr';
  const t = UI[l];
  document.querySelectorAll('[data-t]').forEach(n => { n.textContent = t[n.dataset.t]; });
  document.querySelectorAll('[data-ta]').forEach(n => n.setAttribute('aria-label', t[n.dataset.ta]));
  document.querySelectorAll('[data-tp]').forEach(n => { n.placeholder = t[n.dataset.tp]; });
  document.querySelectorAll('[data-langue]').forEach(b => b.setAttribute('aria-pressed', b.dataset.langue === l));
  $('recommencer').setAttribute('aria-label', t.recommencer);
  $('exemples').replaceChildren(...t.exemples.map(x => el('li', {}, el('button', { type: 'button', dir: 'auto', onclick: () => envoyer(x) }, x))));
}

document.querySelectorAll('[data-langue]').forEach(b => { b.onclick = () => traduire(b.dataset.langue); });
document.querySelectorAll('[data-vocal]').forEach(b => { b.onclick = () => choisirVocal(b.dataset.vocal); });
document.querySelectorAll('[data-liste]').forEach(b => { b.onclick = ouvrirListe; });
$('liste-fermer').onclick = () => $('liste').close();
$('liste').onclick = e => { if (e.target === $('liste')) $('liste').close(); };
$('filtre').oninput = filtrer;
$('recommencer').onclick = recommencer;
$('formulaire').onsubmit = e => { e.preventDefault(); envoyer(saisie.value); };
$('place-couverture').append(composeur);
traduire(site); choisirVocal('ar'); relier();
if (matchMedia('(hover:hover)').matches) saisie.focus();
