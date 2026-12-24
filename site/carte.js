// La carte de France par département, puis la carte des communes d'un département.
import { $, NOMS, echappe, normal, nb, euros, pct, ans, lire } from "./commun.js";

const RAMPE = ["#6b6340", "#8f8350", "#b3a468", "#d5c482", "#f8ebb4"];
const EVOLUTION = ["#f08a6c", "#a5695f", "#55608a", "#4f8f7c", "#8fe0b8"];
const VIDE = "#1f2b55";
const pts = (x) => {
  if (x === null) return "n. c.";
  const a = Math.round(x * 1000) / 10 || 0; // « || 0 » évite un « -0 »
  return `${a > 0 ? "+" : ""}${nb(a, 1)} pt`;
};

const CRITERES = {
  soleil: { nom: "Météo financière", dep: "Part de communes en grand soleil", f: pct, aide: "Plus c'est clair, plus les communes en grand soleil sont nombreuses." },
  taux: { nom: "Épargne brute", dep: "Épargne brute médiane, sur 3 ans", f: pct, aide: "Ce que la commune garde sur ses recettes courantes. Plus c'est clair, plus elle épargne." },
  ans: { nom: "Délai pour rembourser la dette", dep: "Délai médian de remboursement", f: ans, aide: "En années d'épargne. Plus c'est clair, plus le délai est long." },
  dette_hab: { nom: "Dette par habitant", dep: "Dette médiane par habitant", f: euros, aide: "Plus c'est clair, plus la dette est élevée." },
  equip_hab: { nom: "Équipement par habitant", dep: "Équipement médian par habitant et par an", f: euros, aide: "Ce que la commune investit chaque année. Plus c'est clair, plus elle investit." },
  rigidite: { nom: "Poids du personnel et des intérêts", dep: "Part médiane des recettes", f: pct, aide: "Part des recettes déjà engagée. Plus c'est clair, moins la commune a de marge." },
  evolution: { nom: "Évolution de l'épargne", dep: "Évolution médiane du taux d'épargne", f: pts, aide: "Les trois dernières années comparées aux trois précédentes. Vert : l'épargne monte. Orange : elle baisse." },
  prix: { nom: "Prix des logements", dep: "Prix médian au mètre carré", f: (x) => x === null ? "n. c." : `${nb(x)} €/m²`, aide: "Prix médian des ventes de maisons et d'appartements. Plus c'est clair, plus c'est cher. L'Alsace, la Moselle et Mayotte ne sont pas couvertes." },
  tfb: { nom: "Taxe foncière", dep: "Taux médian de taxe foncière", f: pct, aide: "Taux voté par toutes les collectivités réunies, pas seulement la commune. Plus c'est clair, plus le taux est élevé." },
};
const TAILLES = { toutes: "Toutes les communes", village: "Moins de 500 habitants", bourg: "De 500 à 3 499 habitants", petite: "De 3 500 à 9 999 habitants", grandes: "10 000 habitants et plus" };
const METEOS = ["orage", "nuageux", "eclaircies", "soleil"];

let memoCarte, memoFrance;
// Un critère dont la source était indisponible disparaît du menu.
const chargerCarte = () => memoCarte ??= lire("carte").then((c) => {
  Object.keys(CRITERES).filter((k) => !(k in c.france.toutes)).forEach((k) => delete CRITERES[k]);
  return c;
}).catch((e) => { memoCarte = null; throw e; });
const lireGeo = async (nom) => { const r = await fetch(`geo/${nom}.json`); return r.ok ? r.json() : null; };
const chargerFrance = () => memoFrance ??= lireGeo("france");

/* Classes de couleur */
function classes(critere, bornes) {
  // bornes : 4 limites croissantes. Les limites identiques fusionnent des classes.
  if (critere === "evolution") return { bornes: [-0.03, -0.01, 0.01, 0.03], couleurs: EVOLUTION };
  const uniques = [...new Set(bornes)];
  const choix = { 4: [0, 1, 2, 3, 4], 3: [0, 1, 3, 4], 2: [0, 2, 4], 1: [0, 4], 0: [2] }[uniques.length];
  return { bornes: uniques, couleurs: choix.map((i) => RAMPE[i]) };
}
const couleur = (v, { bornes, couleurs }) => couleurs[bornes.filter((b) => v > b).length];
function cinquiemes(valeurs) {
  const t = valeurs.filter(Number.isFinite).sort((a, b) => a - b);
  if (!t.length) return [];
  return [0.2, 0.4, 0.6, 0.8].map((q) => { const p = q * (t.length - 1), i = Math.floor(p); return t[i] + (p - i) * ((t[i + 1] ?? t[i]) - t[i]); });
}
function legende(critere, k, vide) {
  const f = CRITERES[critere].f, n = k.couleurs.length;
  const texte = (i) => n === 1 ? "Toutes" : i === 0 ? `Jusqu'à ${f(k.bornes[0])}` : i === n - 1 ? `Plus de ${f(k.bornes[i - 1])}${critere === "ans" ? ", ou aucune épargne" : ""}` : `${f(k.bornes[i - 1])} à ${f(k.bornes[i])}`;
  return liste([...k.couleurs.map((c, i) => [c, texte(i)]), [VIDE, vide]]);
}
const liste = (l) => `<ul class="legende">${l.map(([c, t]) => `<li><i style="background:${c}"></i>${t}</li>`).join("")}</ul>`;

/* Éléments communs aux deux cartes */
const options = (o, choisi) => Object.entries(o).map(([v, t]) => `<option value="${v}"${v === choisi ? " selected" : ""}>${t}</option>`).join("");
function filtres(critere, taille, plus = "") {
  return `<div class="filtres"><label>Critère<select id="critere">${options(Object.fromEntries(Object.entries(CRITERES).map(([k, c]) => [k, c.nom])), critere)}</select></label>
    <label>Taille des communes<select id="taille">${options(TAILLES, taille)}</select></label>${plus}</div>`;
}
const traces = (t, x) => Object.entries(t).map(([c, d]) => `<path d="${d}" data-c="${c}"${x ?? ""}/>`).join("");

/** Survol à la souris, premier toucher sur mobile : une bulle. Clic à la souris : on ouvre la page. */
function brancherBulle(cadre, contenu, lien) {
  const bulle = $(".bulle", cadre);
  let actif;
  const fermer = () => { cadre.querySelectorAll(".actif").forEach((e) => e.classList.remove("actif")); bulle.hidden = true; actif = null; };
  const ouvrir = (e, tactile) => {
    const p = e.target.closest("[data-c]");
    if (!p) return fermer();
    if (p.dataset.c !== actif) {
      fermer();
      actif = p.dataset.c;
      cadre.querySelectorAll(`[data-c="${CSS.escape(actif)}"]`).forEach((x) => { x.classList.add("actif"); if (!x.closest(".encart")) x.parentNode.append(x); });
      bulle.innerHTML = contenu(actif) + (tactile && lien(actif) ? `<a href="${lien(actif)}">Ouvrir</a>` : "");
      bulle.hidden = false;
    }
    bulle.classList.toggle("tactile", tactile);
    if (tactile) { bulle.style.transform = ""; return; }
    const r = cadre.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    bulle.style.transform = `translate(${Math.min(x + 16, r.width - bulle.offsetWidth - 4)}px, ${y + 20 + bulle.offsetHeight > r.height ? y - bulle.offsetHeight - 14 : y + 20}px)`;
  };
  const svg = $("svg", cadre);
  let tactile = false;
  svg.addEventListener("pointerdown", (e) => { tactile = e.pointerType !== "mouse"; });
  svg.addEventListener("pointermove", (e) => { if (e.pointerType === "mouse") ouvrir(e, false); });
  svg.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") fermer(); });
  svg.addEventListener("click", (e) => {
    if (tactile) return ouvrir(e, true);
    const p = e.target.closest("[data-c]");
    if (p && lien(p.dataset.c)) location.hash = lien(p.dataset.c).slice(1);
  });
}

function etat(critere, taille) {
  return [Object.hasOwn(CRITERES, critere ?? "") ? critere : "soleil", Object.hasOwn(TAILLES, taille ?? "") ? taille : "toutes"];
}
const infini = (critere, v) => v === undefined ? undefined : v === null && critere === "ans" ? Infinity : v;

/* Carte de France */
function svgFrance(geo) {
  const [l, h] = geo.taille;
  return `<svg viewBox="-4 -4 ${l + 38} ${h + 8}" role="img" aria-label="Carte de France par département. Le tableau sous la carte donne les mêmes valeurs."><g>${traces(geo.traces)}</g>
    ${geo.encarts.map((e) => `<g class="encart">${traces(e.traces)}</g>`).join("")}<text x="${geo.encarts[0].x + geo.encarts[0].taille[0] / 2}" y="${geo.encarts[0].taille[1] + 44}" text-anchor="middle">Petite couronne</text></svg>`;
}
function colorerFrance(racine, carte, critere, taille) {
  const v = Object.fromEntries(Object.entries(carte.departements).map(([d, x]) => [d, infini(critere, x.stats[taille][critere])]));
  const k = classes(critere, cinquiemes(Object.values(v)));
  racine.querySelectorAll("path[data-c]").forEach((p) => { const x = v[p.dataset.c]; p.style.fill = x === undefined ? VIDE : couleur(x, k); });
  return { v, k };
}

export async function apercuCarte(el) {
  const [carte, geo] = await Promise.all([chargerCarte(), chargerFrance()]);
  if (!geo) return;
  el.innerHTML = `<div><h2>Et dans ton département ?</h2><p>Compare les départements sur l'épargne, la dette, l'investissement ou la météo, puis zoome sur chaque commune.</p><a class="bouton" href="#/carte">Explorer la carte</a></div><a href="#/carte" class="mini" tabindex="-1" aria-hidden="true">${svgFrance(geo)}</a>`;
  colorerFrance(el, carte, "soleil", "toutes");
  el.hidden = false;
}

export async function pageCarte(page, meta, actuel, c0, t0) {
  const [carte, geo] = await Promise.all([chargerCarte(), chargerFrance()]);
  if (!actuel()) return;
  let [critere, taille] = etat(c0, t0);
  document.title = "Carte de France · Clair de Ville";
  document.body.className = "carte";
  const dessinable = geo && !meta.demo;
  page.innerHTML = `<section class="tete"><h1>La carte des comptes</h1>${filtres(critere, taille)}<p id="aide" class="note"></p>
    ${dessinable ? `<div class="cadre">${svgFrance(geo)}<div class="bulle" hidden></div></div><div id="legende"></div>
    <p class="note">Chaque département affiche la valeur du milieu : la moitié de ses communes fait plus, l'autre moins. Clique sur un département pour voir ses communes.</p>` : `<p>La carte n'apparaît qu'avec les vraies données. Le tableau fonctionne avec les communes fictives.</p>`}</section>
    <section><h2 id="titre-table"></h2><div id="table"></div></section>`;
  let v, inverse = false;
  const lien = (d) => { const s = carte.departements[d]; return s && `#/departement/${d}/${critere}/${taille}`; };
  const bulle = (d) => {
    const x = carte.departements[d];
    if (!x) return `<strong>${echappe(d)}</strong><span>Données absentes</span>`;
    const s = x.stats[taille], f = CRITERES[critere].f;
    return `<strong>${echappe(x.nom)} (${d})</strong>${v[d] === undefined ? `<span>Trop peu de communes pour une valeur fiable</span>` : `<span>${CRITERES[critere].dep} : <b>${f(s[critere])}</b></span><span>France : ${f(carte.france[taille][critere] ?? null)}</span>`}<span>${nb(s.n)} commune${s.n > 1 ? "s" : ""}</span>`;
  };
  const table = () => {
    const l = Object.entries(carte.departements).filter(([d]) => v[d] !== undefined).sort((a, b) => (v[b[0]] === v[a[0]] ? 0 : v[b[0]] - v[a[0]]) * (inverse ? -1 : 1));
    $("#titre-table").textContent = CRITERES[critere].dep;
    $("#table").innerHTML = `<button type="button" id="ordre">${inverse ? "Afficher les plus élevés d'abord" : "Afficher les plus faibles d'abord"}</button>
      <ol class="rang">${l.map(([d, x]) => `<li><a href="${lien(d)}">${echappe(x.nom)}</a><span>${CRITERES[critere].f(x.stats[taille][critere])}</span></li>`).join("")}</ol>`;
    $("#ordre").onclick = () => { inverse = !inverse; table(); $("#ordre").focus(); };
  };
  const dessiner = () => {
    let k;
    ({ v, k } = colorerFrance(page, carte, critere, taille));
    $("#aide").textContent = CRITERES[critere].aide;
    if (dessinable) $("#legende").innerHTML = legende(critere, k, `Moins de ${carte.minimum} communes`);
    table();
  };
  const changer = () => {
    critere = $("#critere").value; taille = $("#taille").value;
    history.replaceState(null, "", `#/carte/${critere}/${taille}`);
    dessiner();
  };
  $("#critere").onchange = changer; $("#taille").onchange = changer;
  dessiner();
  if (dessinable) brancherBulle($(".cadre"), bulle, lien);
  scrollTo(0, 0);
  page.focus({ preventScroll: true });
}

/* Carte d'un département */
export async function pageDepartement(page, meta, actuel, dep, c0, t0) {
  const carte = await chargerCarte();
  const info = carte.departements[dep];
  if (!info) { if (actuel()) page.innerHTML = `<section><h1>Département introuvable</h1><p><a href="#/carte">Revenir à la carte de France</a></p></section>`; return; }
  const [communes, geo] = await Promise.all([lire(dep), meta.demo ? null : lireGeo(dep)]);
  if (!actuel()) return;
  let [critere, taille] = etat(c0, t0), inverse = false, tout = false, cherche = "";
  document.title = `${info.nom} · Clair de Ville`;
  document.body.className = "carte";
  const deps = Object.fromEntries(Object.entries(carte.departements).map(([d, x]) => [d, `${d} ${x.nom}`]));
  page.innerHTML = `<section class="tete"><p class="fil"><a id="retour" href="#/carte">Retour à la carte de France</a></p><h1>${echappe(info.nom)}</h1>
    ${filtres(critere, taille, `<label>Département<select id="dep"></select></label>`)}<p id="aide" class="note"></p>
    ${geo ? `<div class="cadre commune"><svg viewBox="-6 -6 ${geo.taille[0] + 12} ${geo.taille[1] + 12}" role="img" aria-label="Carte des communes. Le tableau sous la carte donne les mêmes valeurs."><g>${traces(geo.traces)}</g></svg><div class="bulle" hidden></div></div><div id="legende"></div>
    <p class="note" id="echelle"></p>` : ""}</section>
    <section><h2 id="titre-table"></h2><div class="filtres"><label>Chercher dans la liste<input id="cherche" type="search" placeholder="Nom de la commune"></label><button type="button" id="ordre"></button></div><div id="table"></div></section>`;
  // Les entrées sont triées à part : un objet JavaScript placerait « 10 » avant « 01 ».
  $("#dep").innerHTML = Object.entries(deps).sort((a, b) => a[0].localeCompare(b[0])).map(([d, t]) => `<option value="${d}"${d === dep ? " selected" : ""}>${echappe(t)}</option>`).join("");
  const dedans = (c) => { const [bas, haut] = carte.tranches[taille]; return c.pop >= bas && (haut === null || c.pop < haut); };
  const valeur = (c) => critere === "soleil" ? METEOS.indexOf(c.meteo) : infini(critere, c.ind[critere]) ?? undefined;
  const texte = (c) => critere === "soleil" ? NOMS[c.meteo] : CRITERES[critere].f(c.ind[critere]);
  const analysees = Object.entries(communes).filter(([, c]) => !c.absente);
  const echelle = () => critere === "soleil" ? { bornes: [0, 1, 2], couleurs: [RAMPE[0], RAMPE[1], RAMPE[3], RAMPE[4]] } : classes(critere, (carte.cinquiemes[critere] ?? []).map((x) => x ?? Infinity).filter(Number.isFinite));
  const table = () => {
    const q = normal(cherche.trim());
    const l = analysees.filter(([, c]) => dedans(c) && valeur(c) !== undefined && normal(c.nom).includes(q))
      .sort((a, b) => { const x = valeur(a[1]), y = valeur(b[1]); return (x === y ? b[1].pop - a[1].pop : (y - x) * (inverse ? -1 : 1)); });
    const vus = tout ? l : l.slice(0, 40);
    $("#titre-table").textContent = `${nb(l.length)} commune${l.length > 1 ? "s" : ""} : ${CRITERES[critere].nom.toLowerCase()}`;
    $("#ordre").textContent = inverse ? "Les plus élevés d'abord" : "Les plus faibles d'abord";
    $("#table").innerHTML = (l.length ? `<ol class="rang">${vus.map(([code, c]) => `<li><a href="#/${code}">${echappe(c.nom)}</a><small>${nb(c.pop)} hab.</small><span>${texte(c)}</span></li>`).join("")}</ol>` : `<p>Aucune commune ne correspond. Change la taille ou le nom cherché.</p>`)
      + (vus.length < l.length ? `<button type="button" id="tout">Afficher les ${nb(l.length)} communes</button>` : "");
    if ($("#tout")) $("#tout").onclick = () => { tout = true; table(); };
  };
  const dessiner = () => {
    const k = echelle();
    page.querySelectorAll(".cadre path").forEach((p) => {
      const c = communes[p.dataset.c], ok = c && !c.absente && dedans(c), x = ok ? valeur(c) : undefined;
      p.style.fill = x === undefined ? VIDE : couleur(x, k);
    });
    $("#aide").textContent = critere === "soleil" ? "Plus c'est clair, meilleure est la météo de la commune." : CRITERES[critere].aide;
    if (geo) {
      $("#legende").innerHTML = critere === "soleil" ? liste([...METEOS.map((m, i) => [k.couleurs[i], NOMS[m]]), [VIDE, "Hors sélection ou sans données"]]) : legende(critere, k, "Hors sélection ou sans données");
      $("#echelle").textContent = critere === "soleil" || critere === "evolution" ? "" : "Les couleurs partagent toutes les communes de France en cinq groupes égaux : elles se comparent d'un département à l'autre.";
    }
    $("#retour").href = `#/carte/${critere}/${taille}`;
    table();
  };
  const changer = () => {
    critere = $("#critere").value; taille = $("#taille").value; tout = false;
    history.replaceState(null, "", `#/departement/${dep}/${critere}/${taille}`);
    dessiner();
  };
  $("#critere").onchange = changer; $("#taille").onchange = changer;
  $("#dep").onchange = (e) => { location.hash = `/departement/${e.target.value}/${critere}/${taille}`; };
  $("#cherche").oninput = (e) => { cherche = e.target.value; table(); };
  $("#ordre").onclick = () => { inverse = !inverse; table(); };
  dessiner();
  if (geo) brancherBulle($(".cadre"), (code) => {
    const c = communes[code];
    if (!c || c.absente) return `<strong>${echappe(c?.nom ?? code)}</strong><span>Données absentes</span>`;
    return `<strong>${echappe(c.nom)}</strong><span>${CRITERES[critere].nom} : <b>${texte(c)}</b></span>${critere === "soleil" ? "" : `<span>${NOMS[c.meteo]}</span>`}<span>${nb(c.pop)} habitants</span>`;
  }, (code) => communes[code] && `#/${code}`);
  scrollTo(0, 0);
  page.focus({ preventScroll: true });
}
