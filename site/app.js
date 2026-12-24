import { points, meteo, simuler } from "./verdict.js";

const $ = (s, r = document) => r.querySelector(s);
const page = $("#page"), champ = $("#champ"), liste = $("#liste");
const NOMS = { soleil: "Grand soleil", eclaircies: "Éclaircies", nuageux: "Nuageux", orage: "Orage" };
const echappe = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const normal = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
  .replace(/œ/g, "oe").replace(/[-'’]/g, " ").replace(/\bst\b/g, "saint").replace(/\bste\b/g, "sainte");
const nb = (x, d = 0) => x.toLocaleString("fr-FR", { maximumFractionDigits: d });
// Deux décimales si l'arrondi ferait croire qu'un seuil est atteint, comme dans verdict.py.
const precis = (x) => {
  const a = Math.round(x * 10) / 10;
  if (![8, 10, 12].includes(a) || Math.abs(x - a) < 1e-9) return nb(a, 1);
  return nb((x < a ? Math.floor(x * 100) : Math.ceil(x * 100)) / 100, 2);
};
const euros = (x) => x === null ? "n. c." : `${nb(x)} €`;
const pct = (x) => x === null ? "n. c." : `${precis(x * 100)} %`;
const ans = (x) => x === null ? "pas d'épargne" : x === 0 ? "aucune dette" : `${precis(x)} ${x < 2 ? "an" : "ans"}`;
const lire = async (f) => {
  const r = await fetch(`data/${f}.json`);
  if (!r.ok) throw new Error(f);
  return r.json();
};

let meta, index, choix = -1, visibles = [], tour = 0;

function icone(m) {
  const astre = `<circle cx="60" cy="50" r="${m === "soleil" ? 34 : 27}" fill="#f6e7a8"/>`;
  const nuage = (x, y, c) => `<path transform="translate(${x} ${y})" fill="${c}" d="M22 44a16 16 0 0 1 1-32 22 22 0 0 1 41-3 18 18 0 0 1 6 35z"/>`;
  const dessin = {
    soleil: astre,
    eclaircies: astre + nuage(28, 46, "#c9d3f2"),
    nuageux: nuage(34, 14, "#7f8fc4") + nuage(8, 40, "#c9d3f2"),
    orage: nuage(14, 14, "#7f8fc4") + `<path d="M62 60 44 88h14l-6 24 24-32H61l9-20z" fill="#f6e7a8"/>`,
  }[m];
  return `<svg class="icone" viewBox="0 0 120 116" aria-hidden="true">${dessin}</svg>`;
}

/* Recherche */
function suggerer() {
  const q = normal(champ.value.trim());
  visibles = !q ? [] : index
    .filter((c) => c.cle.includes(q) || c[0].startsWith(q.toUpperCase()))
    .sort((a, b) => (b.cle.startsWith(q) - a.cle.startsWith(q)) || b[3] - a[3])
    .slice(0, 8);
  choix = visibles.length ? 0 : -1;
  liste.innerHTML = visibles.map((c, i) =>
    `<li id="o${i}" role="option" aria-selected="${i === choix}" data-code="${echappe(c[0])}">${echappe(c[1])} <small>${echappe(c[2])}</small></li>`,
  ).join("") || (q ? `<li class="vide">Aucune commune à ce nom.</li>` : "");
  ouvrir(Boolean(q));
}
function ouvrir(oui) {
  liste.hidden = !oui;
  champ.setAttribute("aria-expanded", oui);
  if (oui && choix >= 0) champ.setAttribute("aria-activedescendant", `o${choix}`);
  else champ.removeAttribute("aria-activedescendant");
}
function aller(code) { champ.value = ""; ouvrir(false); champ.blur(); location.hash = `/${code}`; }
champ.addEventListener("input", suggerer);
champ.addEventListener("keydown", (e) => {
  if (e.key === "Escape") return ouvrir(false);
  if (!["ArrowDown", "ArrowUp"].includes(e.key) || !visibles.length) return;
  e.preventDefault();
  choix = (choix + (e.key === "ArrowDown" ? 1 : -1) + visibles.length) % visibles.length;
  [...liste.children].forEach((li, i) => li.setAttribute("aria-selected", i === choix));
  ouvrir(true);
});
$("#recherche").addEventListener("submit", (e) => { e.preventDefault(); if (visibles[choix]) aller(visibles[choix][0]); });
liste.addEventListener("pointerdown", (e) => { const li = e.target.closest("[data-code]"); if (li) { e.preventDefault(); aller(li.dataset.code); } });
champ.addEventListener("blur", () => ouvrir(false));

/* Accueil */
function accueil() {
  document.title = "Clair de Ville";
  document.body.className = "accueil";
  const exemples = ["soleil", "eclaircies", "nuageux", "orage"];
  page.innerHTML = `<div class="intro">
    <p>Les comptes des communes sont publics, mais difficiles à lire. Ici, chaque ville a sa météo financière, avec les calculs qui la justifient.</p>
    <button type="button" id="hasard">Voir une commune au hasard</button></div>
    <section class="ciel"><h2>Le ciel de ${meta.annee}</h2><ul>${exemples.map((m) => `<li>${icone(m)}<strong>${pct(meta.repartition[m] / meta.communes)}</strong>${NOMS[m]}</li>`).join("")}</ul>
    <p>Part des ${nb(meta.communes)} communes analysées.</p></section>`;
  $("#hasard").onclick = () => aller(index[Math.floor(Math.random() * index.length)][0]);
}

/* Fiche d'une commune */
function centEuros(s) {
  const d = (k) => s[k].at(-1), rec = d("rec");
  if (!(rec > 0) || d("eb") < 0) return "";
  const postes = [["Agents municipaux", d("per"), "#f6e7a8"], ["Achats et services", d("ach"), "#e9b872"],
    ["Subventions et aides", d("itv"), "#b7c4ee"], ["Intérêts de la dette", d("int"), "#e58f7b"]].filter((p) => p[1] > 0);
  const reste = d("dep") - postes.reduce((a, p) => a + p[1], 0);
  if (reste < 0) return "";
  postes.push(["Autres dépenses", reste, "#7f8fc4"], ["Mis de côté", d("eb"), "#8fd1b3"]);
  const parts = postes.map(([n, v, c]) => [n, v / rec * 100, c]).filter((p) => p[1] >= 0.05);
  return `<section><h2>Où vont 100 € de ta ville</h2>
    <div class="barre" aria-hidden="true">${parts.map(([, v, c]) => `<i style="flex:${v};background:${c}"></i>`).join("")}</div>
    <ul class="postes">${parts.map(([n, v, c]) => `<li><i style="background:${c}"></i>${n}<strong>${nb(v, 1)} €</strong></li>`).join("")}</ul>
    <p class="note">Recettes de fonctionnement ${meta.annee}, budget principal.</p></section>`;
}

function courbe(c) {
  const v = c.series.eb.map((e, i) => (c.series.rec[i] > 0 && e !== null ? e / c.series.rec[i] * 100 : null));
  const connus = v.filter((x) => x !== null);
  if (connus.length < 2) return "";
  const max = Math.max(12, ...connus) * 1.15, min = Math.min(0, ...connus) * 1.15;
  const x = (i) => 34 + i * (590 / (v.length - 1)), y = (t) => 14 + (max - t) / (max - min) * 170;
  let trace = "", leve = true;
  v.forEach((t, i) => { if (t === null) { leve = true; return; } trace += `${leve ? "M" : "L"}${x(i)} ${y(t)}`; leve = false; });
  return `<section><h2>Ce qu'elle garde, année après année</h2>
    <svg class="courbe" viewBox="0 0 660 215" role="img" aria-label="Taux d'épargne brute : ${c.annees.map((a, i) => `${a} ${v[i] === null ? "inconnu" : nb(v[i], 1) + " %"}`).join(", ")}">
    <line x1="34" x2="624" y1="${y(0)}" y2="${y(0)}" class="zero"/><line x1="34" x2="624" y1="${y(10)}" y2="${y(10)}" class="repere"/>
    <text x="34" y="${y(10) - 6}">repère : 10 €</text><path d="${trace}"/>
    ${v.map((t, i) => t === null ? "" : `<circle cx="${x(i)}" cy="${y(t)}" r="4"/>${i === v.length - 1 || i === 0 ? `<text class="val" x="${x(i)}" y="${y(t) - 11}" text-anchor="middle">${nb(t, 1)}</text>` : ""}`).join("")}
    ${c.annees.map((a, i) => `<text class="${(c.annees.length - 1 - i) % 2 ? "impair" : ""}" x="${x(i)}" y="209" text-anchor="middle">${a}</text>`).join("")}</svg>
    <p class="note">Épargne brute pour 100 € de recettes de fonctionnement.</p></section>`;
}

function position(c) {
  const v = c.jumelles.map((j) => j[5]).filter((t) => t !== null), moi = c.ind.taux;
  if (v.length < 5 || moi === null) return "";
  const tous = [...v, moi], min = Math.min(0, ...tous), max = Math.max(...tous), x = (t) => 30 + (t - min) / (max - min || 1) * 600;
  const dessous = v.filter((t) => t < moi).length;
  const constat = dessous === 0 ? "Aucune de ses jumelles n'épargne une plus petite part de ses recettes"
    : dessous === v.length ? "Elle épargne une plus grande part de ses recettes que toutes ses jumelles"
      : `Elle épargne une plus grande part de ses recettes que ${dessous} de ses ${v.length} jumelles`;
  return `<p><strong>${constat}.</strong></p>
    <svg class="points" viewBox="0 0 660 92" role="img" aria-label="${pct(moi)} d'épargne brute, contre ${pct(Math.min(...v))} à ${pct(Math.max(...v))} chez les jumelles">
    <line x1="30" x2="630" y1="52" y2="52"/>${v.map((t) => `<circle cx="${x(t)}" cy="52" r="8"/>`).join("")}<circle class="moi" cx="${x(moi)}" cy="52" r="13"/>
    <text class="val" x="${Math.min(530, Math.max(130, x(moi)))}" y="26" text-anchor="middle">${echappe(c.nom)}, ${pct(moi)}</text>
    <text x="30" y="88">${pct(min)}</text><text x="630" y="88" text-anchor="end">${pct(max)}</text></svg>`;
}

function comparaison(c) {
  const l = [["Épargne brute, sur 3 ans", pct, "taux"], ["Délai pour rembourser la dette", ans, "ans"],
    ["Dette par habitant", euros, "dette_hab"], ["Équipement par habitant et par an", euros, "equip_hab"],
    ["Part des recettes prise par le personnel et les intérêts", pct, "rigidite"]];
  return `<section><h2>Face à ses villes jumelles</h2>
    <p>${c.jumelles.length} communes proches par la taille, le revenu des habitants et le caractère rural, montagnard ou touristique.${c.fragile ? " <strong>Attention : cette commune a peu d'équivalents, la comparaison est fragile.</strong>" : ""}</p>
    ${position(c)}
    <div class="defile"><table><thead><tr><th scope="col">Indicateur</th><th scope="col">${echappe(c.nom)}</th><th scope="col">Médiane des jumelles</th></tr></thead>
    <tbody>${l.map(([n, f, k]) => `<tr><th scope="row">${n}</th><td>${f(c.ind[k])}</td><td>${f(c.mediane[k])}</td></tr>`).join("")}</tbody></table></div>
    <details><summary>Voir les villes jumelles</summary><ul class="jumelles">${c.jumelles.map(([code, nom, dep, pop, m]) => `<li><a href="#/${echappe(code)}">${echappe(nom)}</a> <small>${echappe(dep)}, ${nb(pop)} hab., ${NOMS[m].toLowerCase()}</small></li>`).join("")}</ul></details></section>`;
}

function simulateur() {
  const c = (id, nom, max, pas) => `<label for="${id}">${nom}<output id="v-${id}">0 %</output></label><input type="range" id="${id}" min="0" max="${max}" step="${pas}" value="0">`;
  return `<section class="simu"><h2>Et si… ?</h2><div class="deux"><div>
    ${c("emprunt", "Un nouvel emprunt, en part des recettes annuelles", 100, 5)}
    ${c("recettes", "Des recettes en baisse", 15, 0.5)}
    ${c("charges", "Des charges en hausse", 15, 0.5)}
    <button type="button" id="zero">Remettre à zéro</button></div><div id="resultat" aria-live="polite"></div></div>
    <p class="note">On rejoue les trois dernières années avec ces changements. Ce n'est pas une prévision. Emprunt sur 20 ans à 3,5 %, capital remboursé par parts égales.</p></section>`;
}

function brancher(c) {
  const ids = ["emprunt", "recettes", "charges"];
  const calculer = () => {
    const h = Object.fromEntries(ids.map((i) => [i, +$(`#${i}`).value / 100]));
    ids.forEach((i) => { $(`#v-${i}`).textContent = `${nb(h[i] * 100, 1)} %`; });
    const s = simuler(c.series, h), m = meteo(points(s, meta.seuils));
    $("#resultat").innerHTML = `${icone(m)}<p class="titre">${NOMS[m]}</p><p>Épargne : <strong>${pct(s.taux)}</strong><br>Dette : <strong>${ans(s.ans)}</strong></p>`;
  };
  ids.forEach((i) => $(`#${i}`).addEventListener("input", calculer));
  $("#zero").onclick = () => { ids.forEach((i) => { $(`#${i}`).value = 0; }); calculer(); };
  calculer();
}

function expert(c) {
  const l = [["Recettes de fonctionnement", "rec"], ["Dépenses de fonctionnement", "dep"], ["Épargne brute", "eb"], ["Remboursements d'emprunts", "remb"], ["Épargne nette", "en"], ["Encours de dette", "det"], ["Dépenses d'équipement", "eq"]];
  const s = meta.seuils, n = ["Épargne brute", "Désendettement", "Épargne nette"];
  return `<section><h2>Côté expert</h2>
    <p>Note : <strong>${c.points.reduce((a, b) => a + b)} sur 6</strong>. ${n.map((x, i) => `${x} : ${c.points[i]}/2`).join(", ")}.</p>
    <div class="defile"><table class="chiffres"><thead><tr><th scope="col">En euros</th>${c.annees.map((a) => `<th scope="col">${a}</th>`).join("")}</tr></thead>
    <tbody>${l.map(([nom, k]) => `<tr><th scope="row">${nom}</th>${c.series[k].map((v) => `<td>${v === null ? "n. c." : nb(v)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
    <details><summary>Comment la note est calculée</summary><ul>
      <li>Épargne brute sur recettes, sur trois ans : 2 points dès ${pct(s.taux_haut)}, 1 point dès ${pct(s.taux_bas)}.</li>
      <li>Dette divisée par l'épargne brute moyenne : 2 points sous ${s.ans_bas} ans, 1 point jusqu'à ${s.ans_haut} ans. Aucun point si l'épargne est nulle ou négative, même sans dette.</li>
      <li>Épargne nette positive : 2 points pour trois années sur trois, 1 point pour deux.</li>
      <li>6 points : grand soleil. 4 ou 5 : éclaircies. 2 ou 3 : nuageux. 0 ou 1 : orage.</li></ul>
      <p>Ces seuils s'inspirent d'usages courants. Ce ne sont pas des limites légales.</p></details>
    ${c.fusion ? `<p class="note">Commune issue d'une fusion : jusqu'en ${c.fusion}, les comptes des anciennes communes sont additionnés.</p>` : ""}
    <p class="note">Budget principal seul. Une partie des services peut être assurée par l'intercommunalité${c.epci ? ` (${echappe(c.epci)})` : ""} et n'apparaît pas ici.</p></section>`;
}

async function commune(code) {
  const moi = ++tour, ligne = index.find((c) => c[0] === code);
  document.body.className = "fiche";
  if (!ligne) { page.innerHTML = `<section><h1>Commune introuvable</h1><p>Vérifie le nom dans la recherche ci-dessus.</p></section>`; return; }
  const c = (await lire(ligne[2]))[code];
  if (moi !== tour) return;
  document.title = `${c.nom} · Clair de Ville`;
  if (c.absente) {
    page.innerHTML = `<section><h1>${echappe(c.nom)}</h1><p>Données absentes : les comptes des trois dernières années ne sont pas tous disponibles, donc aucun verdict n'est donné.</p></section>`;
  } else {
    page.innerHTML = `<section class="verdict"><div class="halo">${icone(c.meteo)}</div><div><h1>${echappe(c.nom)}</h1>
      <p class="titre">${NOMS[c.meteo]}</p>${c.phrases.map((p) => `<p>${echappe(p)}</p>`).join("")}
      <p class="note">${nb(c.pop)} habitants. Comptes de ${meta.annee - 2} à ${meta.annee}.</p>${code === "75056" ? `<p class="note">Paris est à la fois une commune et un département. Son budget couvre donc des missions que les autres villes n'ont pas : la comparaison a ses limites.</p>` : ""}</div></section>
      ${centEuros(c.series)}${courbe(c)}${comparaison(c)}${simulateur()}${expert(c)}`;
    brancher(c);
  }
  scrollTo(0, 0);
  page.focus({ preventScroll: true });
}

async function router() {
  const code = decodeURIComponent(location.hash.replace(/^#\/?/, ""));
  try { if (code) await commune(code); else { tour++; accueil(); } } catch { erreur(); }
}
function erreur() { page.innerHTML = `<section><h1>Les comptes ne se chargent pas</h1><p>Vérifie ta connexion, puis recharge la page.</p></section>`; }

try {
  [meta, index] = await Promise.all([lire("meta"), lire("index")]);
  index.forEach((c) => { c.cle = normal(c[1]); });
  $("#demo").hidden = !meta.demo;
  $("#pied").innerHTML = meta.demo
    ? "Communes fictives, générées pour la démonstration."
    : `Source : <a href="${meta.source}">OFGL, comptes des communes</a>, d'après la DGFiP. Licence Ouverte 2.0. Calculs du ${new Date(meta.construit_le).toLocaleDateString("fr-FR")}.`;
  addEventListener("hashchange", router);
  router();
} catch { erreur(); }
