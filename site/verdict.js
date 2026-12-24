// Même règle que src/clairdeville/verdict.py. tests/test_parite.py vérifie qu'elles concordent.
export const METEOS = ["orage", "nuageux", "eclaircies", "soleil"];
const somme = (t) => t.reduce((a, b) => a + b, 0);

// Hors remboursements exceptionnels : voir nettes() dans verdict.py.
export function nettes(eb, en, dettesAvant, part) {
  return eb.map((x, i) => {
    const r = x - en[i], avant = dettesAvant[i];
    return x - (avant > 0 ? Math.min(r, part * avant) : r);
  });
}

export function signaux(rec, eb, en, dette) {
  const totalRec = somme(rec), totalEb = somme(eb), moyenne = totalEb / eb.length;
  return {
    taux: totalRec > 0 ? totalEb / totalRec : null,
    ans: dette <= 0 ? 0 : moyenne > 0 ? dette / moyenne : null,
    positives: en.filter((x) => x > 0).length,
  };
}

export function points({ taux, ans, positives }, s) {
  return [
    taux === null ? 0 : taux >= s.taux_haut ? 2 : taux >= s.taux_bas ? 1 : 0,
    ans === null || taux === null || taux <= 0 ? 0 : ans < s.ans_bas ? 2 : ans <= s.ans_haut ? 1 : 0,
    positives === 3 ? 2 : positives === 2 ? 1 : 0,
  ];
}

export function meteo(p) {
  const t = somme(p);
  return METEOS[t === 6 ? 3 : t >= 4 ? 2 : t >= 2 ? 1 : 0];
}

// Rejoue les trois dernières années avec un emprunt, une baisse de recettes et une hausse de charges.
// Hypothèses de l'emprunt : 20 ans, capital remboursé par parts égales, intérêts à 3,5 % la première année.
export function simuler({ series, annees }, seuils, { emprunt = 0, recettes = 0, charges = 0 }) {
  const fin = (k) => series[k].slice(-3);
  const rec0 = fin("rec"), dep0 = fin("dep"), eb0 = fin("eb"), dette0 = series.det.at(-1);
  const avant = annees.slice(-3).map((a) => series.det[annees.indexOf(a - 1)] ?? null);
  const en0 = nettes(eb0, fin("en"), avant, seuils.remb_courant);
  const capital = emprunt * rec0[2];
  const rec = rec0.map((x) => x * (1 - recettes));
  const eb = rec0.map((x, i) => eb0[i] - x * recettes - dep0[i] * charges - capital * 0.035);
  const en = eb.map((x, i) => x - (eb0[i] - en0[i]) - capital / 20);
  return signaux(rec, eb, en, dette0 + capital);
}
