// Deux communes côte à côte.
import { $, NOMS, echappe, nb, euros, pct, ans, lire, icone, combobox } from "./commun.js";

const LIGNES = [["Épargne brute, sur 3 ans", pct, "taux"], ["Délai pour rembourser la dette", ans, "ans"], ["Dette par habitant", euros, "dette_hab"],
  ["Équipement par habitant et par an", euros, "equip_hab"], ["Part prise par le personnel et les intérêts", pct, "rigidite"],
  ["Taux de taxe foncière, toutes collectivités", pct, "tfb"], ["Prix médian au mètre carré", euros, "prix"]];

function courbes(a, b) {
  const annees = [...new Set([...a.annees, ...b.annees])].sort();
  const taux = (c) => annees.map((y) => { const i = c.annees.indexOf(y), r = c.series.rec[i], e = c.series.eb[i]; return i < 0 || !(r > 0) || e === null ? null : (e / r) * 100; });
  const va = taux(a), vb = taux(b), connus = [...va, ...vb].filter((x) => x !== null);
  if (connus.length < 3 || annees.length < 2) return "";
  const max = Math.max(12, ...connus) * 1.12, min = Math.min(0, ...connus) * 1.12, x = (i) => 34 + i * (590 / (annees.length - 1)), y = (t) => 14 + ((max - t) / (max - min)) * 190;
  const trace = (v, classe) => { let leve = true, d = ""; v.forEach((t, i) => { if (t === null) { leve = true; return; } d += `${leve ? "M" : "L"}${x(i)} ${y(t)}`; leve = false; }); return `<g class="${classe}"><path d="${d}"/>${v.map((t, i) => t === null ? "" : `<circle cx="${x(i)}" cy="${y(t)}" r="4"/>`).join("")}</g>`; };
  return `<section><h2>Leur épargne, année après année</h2><ul class="legende"><li><i class="rond"></i>${echappe(a.nom)}</li><li><i class="rond bleu"></i>${echappe(b.nom)}</li></ul>
    <svg class="courbe" viewBox="0 0 660 235" role="img" aria-label="${[[a, va], [b, vb]].map(([c, v]) => `${echappe(c.nom)} : ${annees.map((n, i) => `${n} ${v[i] === null ? "inconnu" : `${nb(v[i], 1)} %`}`).join(", ")}`).join(". ")}"><line x1="34" x2="624" y1="${y(0)}" y2="${y(0)}" class="zero"/><line x1="34" x2="624" y1="${y(10)}" y2="${y(10)}" class="repere"/><text x="34" y="${y(10) - 6}">repère : 10 €</text>${trace(va, "un")}${trace(vb, "deux-c")}${annees.map((n, i) => `<text class="${(annees.length - 1 - i) % 2 ? "impair" : ""}" x="${x(i)}" y="229" text-anchor="middle">${n}</text>`).join("")}</svg><p class="note">Épargne brute pour 100 € de recettes de fonctionnement.</p></section>`;
}

export async function pageComparer(page, meta, index, actuel, codeA, codeB) {
  const lignes = [codeA, codeB].map((c) => index.find((x) => x[0] === c));
  const fiches = await Promise.all(lignes.map(async (l) => (l ? (await lire(l[2]))[l[0]] : null)));
  if (!actuel()) return;
  const [a, b] = fiches;
  document.title = a && b ? `${a.nom} et ${b.nom} · Clair de Ville` : "Comparer · Clair de Ville";
  document.body.className = "carte";
  const champ = (i) => `<div class="choix"><label for="c${i}">${i ? "Deuxième commune" : "Première commune"}</label><div class="saisie"><input id="c${i}" type="search" autocomplete="off" placeholder="Nom ou code postal" value="${echappe(fiches[i]?.nom ?? "")}" role="combobox" aria-expanded="false" aria-controls="l${i}" aria-autocomplete="list"><ul id="l${i}" class="suggestions" role="listbox" aria-label="Communes" hidden></ul></div></div>`;
  let contenu = `<p>Choisis deux communes. Pour une comparaison juste, prends-les de taille proche.</p>`;
  if (a && b) {
    const vide = [a, b].find((c) => c.absente);
    if (vide) contenu = `<p>Les comptes de ${echappe(vide.nom)} sont incomplets sur les trois dernières années. Choisis une autre commune.</p>`;
    else {
      const ratio = Math.max(a.pop, b.pop) / Math.max(1, Math.min(a.pop, b.pop));
      contenu = `${ratio > 3 ? `<p class="alerte">Ces communes n'ont pas la même taille : l'une est ${nb(ratio)} fois plus peuplée. Les écarts viennent peut-être de là.</p>` : ""}
        <div class="duel">${[[a, codeA], [b, codeB]].map(([c, code]) => `<div>${icone(c.meteo)}<h2><a href="#/${code}">${echappe(c.nom)}</a></h2><p class="titre">${NOMS[c.meteo]}</p><p>${echappe(c.phrases[0])}</p><p class="note">${nb(c.pop)} habitants</p></div>`).join("")}</div></section>
        <section><h2>Leurs chiffres</h2><div class="defile"><table class="face"><thead><tr><th scope="col">Indicateur</th><th scope="col">${echappe(a.nom)}</th><th scope="col">${echappe(b.nom)}</th></tr></thead><tbody>
        ${LIGNES.filter(([, , k]) => a.ind[k] != null || b.ind[k] != null || k === "ans").map(([n, f, k]) => `<tr><th scope="row">${n}</th><td>${f(a.ind[k] ?? null)}</td><td>${f(b.ind[k] ?? null)}</td></tr>`).join("")}</tbody></table></div></section>${courbes(a, b)}<section class="fin"><p class="note">Budgets principaux seuls. Deux communes peuvent avoir confié des services différents à leur intercommunalité.</p>`;
    }
  }
  page.innerHTML = `<section class="tete"><h1>Comparer deux communes</h1><div class="filtres deux-choix">${champ(0)}${champ(1)}</div>${contenu}</section>`;
  [0, 1].forEach((i) => combobox($(`#c${i}`), $(`#l${i}`), index, (code) => {
    const c = [codeA ?? "", codeB ?? ""]; c[i] = code;
    location.hash = `/comparer/${c[0] || "-"}/${c[1] || "-"}`;
  }));
  scrollTo(0, 0);
  page.focus({ preventScroll: true });
}
