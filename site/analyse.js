// L'analyse exploratoire : une question, une réponse, un graphique, et les chiffres en tableau.
// Les réponses sont écrites à partir des données : elles suivent chaque mise à jour.
import { $, NOMS, echappe, nb, lire } from "./commun.js";

const RAMPE = ["#6b6340", "#8f8350", "#b3a468", "#d5c482", "#f8ebb4"];
const p100 = (x, d = 1) => `${nb(x * 100, d)} %`;
const pts = (x) => { const a = Math.round(x * 1000) / 10 || 0; return `${a > 0 ? "+" : ""}${nb(a, 1)} pt`; };
const rho = (x) => x === null ? "n. c." : (Math.round(x * 100) / 100 || 0).toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

const tableau = (entetes, lignes, titre = "Voir les chiffres") => `<details><summary>${titre}</summary><div class="defile"><table><thead><tr>${entetes.map((e) => `<th scope="col">${e}</th>`).join("")}</tr></thead><tbody>${lignes.map(([a, ...l]) => `<tr><th scope="row">${a}</th>${l.map((x) => `<td>${x}</td>`).join("")}</tr>`).join("")}</tbody></table></div></details>`;
const bloc = (id, question, reponse, dessin, lecture, chiffres = "") => `<section id="${id}" class="bloc"><h2>${question}</h2><p class="reponse">${reponse}</p>${dessin}<p class="note">${lecture}</p>${chiffres}</section>`;

/* Couleurs des cases : le texte reste lisible sur chaque fond. */
function rampe(x, min, max) {
  const i = Math.min(4, Math.floor(((x - min) / (max - min || 1)) * 5));
  return `background:${RAMPE[i]};color:${i < 1 ? "#fff" : "#101b3b"}`;
}
function polarite(x) {
  if (x === null) return "";
  const a = Math.min(1, Math.abs(x) / 0.6), c = x < 0 ? [240, 138, 108] : [143, 224, 184], f = [42, 55, 100];
  return `background:rgb(${f.map((v, i) => Math.round(v + (c[i] - v) * a))});color:${a > 0.45 ? "#101b3b" : "#fff"}`;
}

function repartition(d) {
  const max = Math.max(...d.effectifs), total = d.effectifs.reduce((a, b) => a + b), n = d.effectifs.length;
  const place = (x) => ((x - d.debut) / (d.pas * n)) * 100;
  const nom = (i) => { const a = d.debut + i * d.pas, b = a + d.pas; return i === 0 ? `Moins de ${p100(b)}` : i === n - 1 ? `${p100(a)} et plus` : `${p100(a)} à ${p100(b)}`; };
  return [`<div class="histo"><div class="barres">${d.effectifs.map((e, i) => `<i class="${d.debut + i * d.pas < 0.0999 ? "bas" : ""}" style="height:${(e / max) * 100}%" data-t="${nom(i)} : ${nb(e)} communes (${p100(e / total)})"></i>`).join("")}</div>
    <b class="repere-v" style="left:${place(d.resume.mediane)}%"><span>Médiane ${p100(d.resume.mediane)}</span></b>
    <div class="axe">${[0, 0.1, 0.2, 0.3, 0.4].map((x) => `<span style="left:${place(x)}%">${p100(x, 0)}</span>`).join("")}</div></div>`,
  tableau(["Taux d'épargne", "Communes", "Part"], d.effectifs.map((e, i) => [nom(i), nb(e), p100(e / total)]))];
}

function boites(t) {
  const min = Math.min(0, ...t.map((x) => x.p10)), max = Math.max(...t.map((x) => x.p90)), l = (x) => ((x - min) / (max - min)) * 100;
  return `<div class="boites">${t.map((x) => `<div class="ligne" data-t="${x.nom} habitants : médiane ${p100(x.mediane)}, la moitié entre ${p100(x.q1)} et ${p100(x.q3)}, ${nb(x.n)} communes"><span>${x.nom}</span><div class="piste"><i class="fin" style="left:${l(x.p10)}%;width:${l(x.p90) - l(x.p10)}%"></i><i class="large" style="left:${l(x.q1)}%;width:${l(x.q3) - l(x.q1)}%"></i><i class="point" style="left:${l(x.mediane)}%"></i></div><strong>${p100(x.mediane)}</strong></div>`).join("")}</div>`;
}

function courbe(e) {
  const max = Math.max(...e.map((x) => x.q3)) * 1.1, x = (i) => 40 + i * (580 / (e.length - 1)), y = (v) => 14 + (1 - v / max) * 200;
  const haut = e.map((v, i) => `${x(i)} ${y(v.q3)}`), bas = e.map((v, i) => `${x(i)} ${y(v.q1)}`).reverse();
  return `<svg class="courbe" viewBox="0 0 660 245" role="img" aria-label="Taux d'épargne médian : ${e.map((v) => `${v.annee} ${p100(v.mediane)}`).join(", ")}">
    <polygon points="${[...haut, ...bas].join(",")}" class="bande"/><line x1="40" x2="620" y1="${y(0)}" y2="${y(0)}" class="zero"/>
    <path d="M${e.map((v, i) => `${x(i)} ${y(v.mediane)}`).join("L")}"/>
    ${e.map((v, i) => `<g data-t="${v.annee} : médiane ${p100(v.mediane)}, la moitié entre ${p100(v.q1)} et ${p100(v.q3)}"><rect x="${x(i) - 36}" y="0" width="72" height="225" fill="transparent"/><circle cx="${x(i)}" cy="${y(v.mediane)}" r="4.5"/></g><text class="val ${i % 2 && i !== e.length - 1 ? "impair" : ""}" x="${x(i)}" y="${y(v.mediane) - 13}" text-anchor="middle">${nb(v.mediane * 100, 1)}</text><text class="${(e.length - 1 - i) % 2 ? "impair" : ""}" x="${x(i)}" y="240" text-anchor="middle">${v.annee}</text>`).join("")}</svg>`;
}

const grille = (coin, colonnes, lignes, classe = "") => `<div class="defile"><table class="grille ${classe}"><thead><tr><th scope="col">${coin}</th>${colonnes.map((c) => `<th scope="col">${c}</th>`).join("")}</tr></thead><tbody>${lignes.join("")}</tbody></table></div>`;

function ecarts(deps) {
  const n = Math.min(8, Math.floor(deps.length / 2)), choix = [...deps.slice(0, n), ...deps.slice(-n)];
  const m = Math.max(...choix.flatMap((d) => [Math.abs(d.brut), Math.abs(d.ajuste)])) * 1.05, l = (x) => 50 + (x / m) * 50;
  const ligne = (d) => `<div class="ligne" data-t="${echappe(d.nom)} : écart brut ${pts(d.brut)}, à taille égale ${pts(d.ajuste)}"><a href="#/departement/${d.code}/taux">${echappe(d.nom)}</a><div class="piste milieu"><i class="fin" style="left:${Math.min(l(d.brut), l(d.ajuste))}%;width:${Math.abs(l(d.brut) - l(d.ajuste))}%"></i><i class="point creux" style="left:${l(d.brut)}%"></i><i class="point" style="left:${l(d.ajuste)}%"></i></div><strong>${pts(d.ajuste)}</strong></div>`;
  return `<ul class="legende"><li><i class="rond creux"></i>Écart brut</li><li><i class="rond"></i>Écart à taille égale</li></ul><div class="boites"><p class="sous">Les plus hauts</p>${choix.slice(0, n).map(ligne).join("")}<p class="sous">Les plus bas</p>${choix.slice(n).map(ligne).join("")}</div>`;
}

const COULEURS_METEO = [RAMPE[0], RAMPE[1], RAMPE[3], RAMPE[4]], ORDRE = ["orage", "nuageux", "eclaircies", "soleil"];
function empile(m) {
  return `<ul class="legende">${ORDRE.map((o, i) => `<li><i style="background:${COULEURS_METEO[i]}"></i>${NOMS[o]}</li>`).join("")}</ul>
    <div class="boites">${m.map((x) => `<div class="ligne"><span>${x.nom}</span><div class="pile">${x.parts.map((p, i) => p ? `<i style="flex:${p};background:${COULEURS_METEO[i]}" data-t="${x.nom} habitants, ${NOMS[ORDRE[i]].toLowerCase()} : ${p100(p)}"></i>` : "").join("")}</div><strong>${p100(x.parts[3], 0)}</strong></div>`).join("")}</div>`;
}

function phrasePrix(l) {
  if (Math.max(...l.map((x) => Math.abs(x.rho))) < 0.1) return "Non, le lien est presque nul : à taille égale, les communes chères n'épargnent ni plus ni moins que les autres.";
  const ecart = l.map((x) => x.medianes[4] - x.medianes[0]), plus = ecart.filter((e) => e > 0.01).length, moins = ecart.filter((e) => e < -0.01).length;
  if (moins === l.length) return "Non, c'est même l'inverse : à taille égale, les communes les plus chères épargnent moins que les moins chères.";
  if (plus === l.length) return "Oui, un peu : à taille égale, les communes les plus chères épargnent plus que les moins chères.";
  if (!plus && !moins) return "Non : à taille égale, les plus chères et les moins chères épargnent presque autant.";
  return `Pas forcément : à taille égale, les communes les plus chères épargnent davantage dans ${plus} catégorie${plus > 1 ? "s" : ""} de taille sur ${l.length}, et moins dans ${moins}.`;
}

/** Une seule bulle pour toute la page, au survol et au toucher. */
function bulles(page) {
  const b = document.createElement("div");
  b.className = "bulle libre"; b.hidden = true;
  page.append(b);
  const montrer = (e) => {
    const c = e.target.closest("[data-t]");
    if (!c) { b.hidden = true; return; }
    b.textContent = c.dataset.t; b.hidden = false;
    b.style.left = `${Math.max(8, Math.min(e.clientX + 14, innerWidth - b.offsetWidth - 8))}px`;
    b.style.top = `${e.clientY + 20 + b.offsetHeight > innerHeight ? e.clientY - b.offsetHeight - 12 : e.clientY + 20}px`;
  };
  page.addEventListener("pointermove", montrer); page.addEventListener("pointerdown", montrer);
  page.addEventListener("pointerleave", () => { b.hidden = true; });
}

export async function pageAnalyse(page, meta, actuel) {
  const a = await lire("analyse");
  if (!actuel()) return;
  document.title = "Analyse · Clair de Ville";
  document.body.className = "carte";
  const d = a.distribution, t = a.tailles, e = a.evolution, deps = a.departements;
  const bas = d.effectifs.reduce((s, x, i) => s + (d.debut + i * d.pas < 0.0999 ? x : 0), 0) / a.n;
  const haut = t.length && t.reduce((x, y) => (y.mediane > x.mediane ? y : x)), faible = t.length && t.reduce((x, y) => (y.mediane < x.mediane ? y : x));
  const creux = e.length && e.reduce((x, y) => (y.mediane < x.mediane ? y : x));
  const sommet = e.length && e.reduce((x, y) => (y.mediane > x.mediane ? y : x)), dernier = e.at(-1);
  const reduits = deps.filter((x) => Math.abs(x.ajuste) < Math.abs(x.brut)).length;
  const T = a.test, orage = T?.lignes.find((l) => l.meteo === "orage"), soleil = T?.lignes.find((l) => l.meteo === "soleil");
  const mSol = a.meteo.length && [a.meteo[0], a.meteo.at(-1)];

  const retenir = [
    `La commune du milieu garde <strong>${p100(d.resume.mediane)}</strong> de ses recettes courantes. ${p100(bas, 0)} des communes sont sous le repère de 10 %.`,
    t.length > 1 && `La taille compte : la médiane va de <strong>${p100(faible.mediane)}</strong> (${faible.nom.toLowerCase()} habitants) à <strong>${p100(haut.mediane)}</strong> (${haut.nom.toLowerCase()}).`,
    e.length > 1 && dernier.annee === creux.annee && `L'épargne recule : <strong>${p100(dernier.mediane)}</strong> en ${dernier.annee}, son plus bas niveau depuis ${e[0].annee}, contre ${p100(sommet.mediane)} en ${sommet.annee}.`,
    a.prix.length && `Une ville chère est-elle une ville qui épargne ? ${phrasePrix(a.prix)}`,
    soleil && orage && `La météo est une photo, pas une prévision : <strong>${p100(soleil.parts[3], 0)}</strong> des communes en grand soleil en ${T.avant} y sont encore en ${T.apres}, mais <strong>${p100(1 - orage.parts[0], 0)}</strong> de celles en orage en sont sorties.`,
  ].filter(Boolean);

  const [h1, h2] = repartition(d);
  page.innerHTML = `<section class="tete"><h1>Ce que disent ${nb(a.n)} communes</h1>
    <p class="chapeau">Pourquoi certaines communes épargnent-elles plus que d'autres ? Une question par graphique, avec ce qu'on peut en dire, et ce qu'on ne peut pas.</p>
    <ol class="retenir">${retenir.map((x) => `<li>${x}</li>`).join("")}</ol></section>
  ${bloc("repartition", "Combien les communes mettent-elles de côté ?", `La moitié des communes épargne entre ${p100(d.resume.q1)} et ${p100(d.resume.q3)} de ses recettes. ${p100(d.negatif)} n'épargnent rien.`, h1, `Chaque barre compte les communes d'une tranche de 2,5 points. En foncé, celles sous le repère de 10 %. Les valeurs extrêmes sont regroupées dans les barres du bord. La moyenne (${p100(d.moyenne)}) diffère un peu de la médiane : on garde la médiane, que les cas extrêmes ne tirent pas.`, h2)}
  ${t.length > 1 ? bloc("taille", "Les petites communes épargnent-elles plus ?", `La médiane la plus haute est celle des communes de ${haut.nom.toLowerCase()} habitants (${p100(haut.mediane)}), la plus basse celle des ${faible.nom.toLowerCase()} (${p100(faible.mediane)}).`, boites(t), "Le point est la médiane. La barre épaisse contient la moitié des communes, le trait fin 80 %. Plus le trait est long, plus les communes de cette taille se ressemblent peu.", tableau(["Habitants", "Communes", "1er quart", "Médiane", "3e quart"], t.map((x) => [x.nom, nb(x.n), p100(x.q1), p100(x.mediane), p100(x.q3)]))) : ""}
  ${e.length > 1 ? bloc("evolution", "L'épargne s'améliore-t-elle ?", `La médiane a atteint son plus haut en ${sommet.annee} (${p100(sommet.mediane)}). ${dernier.annee === sommet.annee ? "C'est la dernière année connue." : `En ${dernier.annee}, elle est à ${p100(dernier.mediane)}, soit ${pts(dernier.mediane - sommet.mediane)}${dernier.annee === creux.annee ? ` : le plus bas depuis ${e[0].annee}` : ""}.`}`, courbe(e), `Toujours les mêmes ${nb(e[0].n)} communes, présentes chaque année : sinon, un changement de liste passerait pour une évolution. La bande contient la moitié des communes.`, tableau(["Année", "1er quart", "Médiane", "3e quart"], e.map((x) => [x.annee, p100(x.q1), p100(x.mediane), p100(x.q3)]))) : ""}
  ${a.prix.length ? bloc("prix", "Une ville chère est-elle une ville qui épargne ?", phrasePrix(a.prix), grille("Habitants", ["Moins chères", "2", "3", "4", "Plus chères"], (() => { const v = a.prix.flatMap((x) => x.medianes), mi = Math.min(...v), ma = Math.max(...v); return a.prix.map((x) => `<tr><th scope="row">${x.nom}</th>${x.medianes.map((m) => `<td style="${rampe(m, mi, ma)}">${p100(m)}</td>`).join("")}</tr>`); })()), `Épargne médiane. Dans chaque taille, les communes sont rangées par prix au mètre carré, puis coupées en cinq groupes égaux. Comparer à taille égale évite de confondre « chère » et « grande ». Seules les communes avec assez de ventes sont comptées. Corrélation de rang par taille : ${a.prix.map((x) => rho(x.rho)).join(", ")}.`) : ""}
  ${deps.length > 3 ? bloc("departements", "Quels départements sortent du lot, à taille égale ?", `${echappe(deps[0].nom)} arrive en tête (${pts(deps[0].ajuste)}) et ${echappe(deps.at(-1).nom)} en dernier (${pts(deps.at(-1).ajuste)}). Tenir compte de la taille réduit l'écart de ${reduits} départements sur ${deps.length}.`, ecarts(deps), "Le rond vide compare le département à la médiane nationale. Le rond plein compare chaque commune à celles de sa taille. Quand les deux sont loin l'un de l'autre, la taille expliquait une bonne partie de l'écart.", tableau(["Département", "Communes", "Brut", "À taille égale"], deps.map((x) => [echappe(x.nom), nb(x.n), pts(x.brut), pts(x.ajuste)]), `Voir les ${deps.length} départements`)) : ""}
  ${bloc("liens", "Quelles variables bougent ensemble ?", "Vert : quand l'une monte, l'autre a tendance à monter. Orange : elle a tendance à baisser. Près de zéro : pas de lien régulier.", grille("", a.correlations.noms, a.correlations.noms.map((n, i) => `<tr><th scope="row">${n}</th>${a.correlations.valeurs[i].map((v, j) => i === j ? `<td class="vide"></td>` : `<td style="${polarite(v)}">${rho(v)}</td>`).join("")}</tr>`), "liens"), "Corrélation de rang de Spearman, de -1 à +1. Attention : l'épargne et le poids du personnel sont liés par construction, puisque le personnel est une dépense. Un lien n'est jamais une preuve de cause.")}
  ${a.meteo.length ? bloc("bareme", "La météo est-elle trop généreuse ?", `${p100(meta.repartition.soleil / meta.communes, 0)} des communes sont en grand soleil${mSol && a.meteo.length > 1 ? `, de ${p100(mSol[0].parts[3], 0)} pour ${mSol[0].nom.toLowerCase()} habitants à ${p100(mSol[1].parts[3], 0)} pour ${mSol[1].nom.toLowerCase()}` : ""}. Une note aussi fréquente sert à repérer les communes fragiles, pas à départager les autres.`, empile(a.meteo), "Le chiffre à droite est la part de grand soleil. Pour départager deux communes ensoleillées, mieux vaut regarder leur taux d'épargne et leurs villes jumelles.", tableau(["Habitants", ...ORDRE.map((o) => NOMS[o])], a.meteo.map((x) => [x.nom, ...x.parts.map((p) => p100(p))]))) : ""}
  ${T ? bloc("test", `La météo de ${T.avant} annonçait-elle celle de ${T.apres} ?`, `En partie seulement. ${p100(T.stables, 0)} des communes ont gardé la même météo.${soleil && orage ? ` Être en grand soleil trois ans plus tard arrive à ${p100(soleil.parts[3], 0)} de celles qui y étaient déjà, contre ${p100(orage.parts[3], 0)} de celles qui étaient en orage. Mais un orage dure rarement : ${p100(1 - orage.parts[0], 0)} en sont sorties.` : ""}`, grille(`En ${T.avant}`, ORDRE.map((o) => NOMS[o]), T.lignes.map((l) => `<tr><th scope="row">${NOMS[l.meteo]}<small>${nb(l.n)} communes</small></th>${l.parts.map((p) => `<td style="${rampe(p, 0, 1)}">${p100(p, 0)}</td>`).join("")}</tr>`)), `Chaque ligne part d'une météo de ${T.avant} et montre où en sont ces communes en ${T.apres}. Les deux notes utilisent des années différentes (${T.avant - 2} à ${T.avant}, puis ${T.apres - 2} à ${T.apres}). Le barème n'a pas été réglé d'après ces résultats.`) : ""}
  <section class="bloc"><h2>Comment lire cette analyse</h2><ul class="limites">
    <li><strong>Un lien n'est pas une cause.</strong> Une commune qui épargne peu a peut-être choisi d'offrir plus de services.</li>
    <li><strong>Une commune compte pour une</strong>, quelle que soit sa population. Ces chiffres décrivent les communes, pas les habitants.</li>
    <li><strong>Des données manquent.</strong> Le prix des logements couvre ${p100(a.couverture["Prix des logements"], 0)} des communes, surtout celles où les ventes sont assez nombreuses.</li>
    <li><strong>L'intercommunalité change la donne.</strong> Deux communes voisines peuvent lui avoir confié des services différents.</li></ul>
    <p><a href="https://github.com/PA-TechWorks/clair-de-ville/blob/main/src/clairdeville/exploration.py">Voir le code de l'analyse</a></p></section>`;
  bulles(page);
  scrollTo(0, 0);
  page.focus({ preventScroll: true });
}
