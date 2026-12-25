// Les mots du site, expliqués comme le budget d'un foyer.
import { NOMS, icone, pct } from "./commun.js";

export function pageComprendre(page, meta) {
  document.title = "Comprendre · Clair de Ville";
  document.body.className = "carte";
  const s = meta.seuils, parts = { soleil: "Elle met assez de côté, sa dette est légère, et il lui reste de l'argent chaque année.", eclaircies: "L'ensemble est sain, avec un point à surveiller.", nuageux: "Plusieurs signaux sont faibles : elle a peu de marge en cas d'imprévu.", orage: "Elle épargne trop peu pour sa dette. Cela ne veut pas dire qu'elle va faire faillite." };
  page.innerHTML = `<section class="tete"><h1>Comprendre en deux minutes</h1><p class="chapeau">Le budget d'une commune ressemble à celui d'un foyer. Prenons un foyer qui gagne 2 000 € par mois.</p>
    <ol class="foyer">
      <li><b>2 000 €</b><div><h2>Ce qui rentre</h2><p>Le salaire du foyer. Pour la commune, ce sont les <strong>recettes de fonctionnement</strong> : impôts, aides de l'État, cantine, piscine.</p></div></li>
      <li><b>− 1 700 €</b><div><h2>Le quotidien</h2><p>Loyer, courses, factures. Pour la commune, ce sont les <strong>dépenses de fonctionnement</strong> : agents, énergie, écoles, subventions.</p></div></li>
      <li class="cle"><b>= 300 €</b><div><h2>Ce qui reste</h2><p>C'est l'<strong>épargne brute</strong>, le chiffre le plus important du site. Ici, 300 € sur 2 000 €, soit 15 %. Le repère d'usage est d'environ 10 %.</p></div></li>
      <li><b>− 200 €</b><div><h2>Le crédit à rembourser</h2><p>Ce sont les <strong>remboursements d'emprunts</strong>.</p></div></li>
      <li class="cle"><b>= 100 €</b><div><h2>Ce qui finance les projets</h2><p>C'est l'<strong>épargne nette</strong>. Avec elle, la commune rénove une école ou une route sans s'endetter davantage.</p></div></li>
    </ol>
    <p><strong>Une grande différence :</strong> une commune n'a pas le droit d'emprunter pour payer son quotidien. Elle emprunte seulement pour investir.</p></section>
    <section><h2>La dette, en années</h2><p>Si le foyer doit 18 000 € et garde 3 600 € par an, il lui faudrait 5 ans pour tout rembourser en y mettant toute son épargne. C'est le <strong>délai de remboursement</strong>. Sous ${s.ans_bas} ans, elle est jugée raisonnable. Au-delà de ${s.ans_haut} ans, la dette pèse lourd.</p></section>
    <section><h2>Ce que veut dire la météo</h2><ul class="meteos">${["soleil", "eclaircies", "nuageux", "orage"].map((m) => `<li>${icone(m)}<div><h3>${NOMS[m]}</h3><p>${parts[m]}</p></div></li>`).join("")}</ul>
      <p class="note">Elle combine l'épargne (repères de ${pct(s.taux_bas)} et ${pct(s.taux_haut)}), le délai de remboursement et l'épargne nette, sur trois ans.</p></section>
    <section><h2>Trois réflexes avant de juger</h2><ol class="retenir">
      <li><strong>Regarde la tendance.</strong> Une mauvaise année arrive. Trois de suite, c'est un signal.</li>
      <li><strong>Compare à taille égale.</strong> Un village et une métropole n'ont pas les mêmes charges. Les villes jumelles servent à ça.</li>
      <li><strong>Pense à l'intercommunalité.</strong> Déchets, transports ou eau sont souvent payés par elle, pas par la commune.</li></ol>
      <p><a class="bouton" href="#/">Chercher ma commune</a></p></section>`;
  scrollTo(0, 0);
  page.focus({ preventScroll: true });
}
