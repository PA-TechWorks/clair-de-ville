// Petites fonctions partagées par les pages.
export const $ = (s, r = document) => r.querySelector(s);
export const NOMS = { soleil: "Grand soleil", eclaircies: "Éclaircies", nuageux: "Nuageux", orage: "Orage" };
export const echappe = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
export const normal = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
  .replace(/œ/g, "oe").replace(/[-'’]/g, " ").replace(/\bst\b/g, "saint").replace(/\bste\b/g, "sainte");
export const nb = (x, d = 0) => x.toLocaleString("fr-FR", { maximumFractionDigits: d });
// Deux décimales si l'arrondi ferait croire qu'un seuil est atteint, comme dans verdict.py.
export const precis = (x) => {
  const a = Math.round(x * 10) / 10;
  if (![8, 10, 12].includes(a) || Math.abs(x - a) < 1e-9) return nb(a, 1);
  return nb((x < a ? Math.floor(x * 100) : Math.ceil(x * 100)) / 100, 2);
};
export const euros = (x) => x === null ? "n. c." : `${nb(x)} €`;
export const pct = (x) => x === null ? "n. c." : `${precis(x * 100)} %`;
export const ans = (x) => x === null ? "pas d'épargne" : x === 0 ? "aucune dette" : `${precis(x)} ${x < 2 ? "an" : "ans"}`;
export const lire = async (f) => {
  const r = await fetch(`data/${f}.json`);
  if (!r.ok) throw new Error(f);
  return r.json();
};

export function icone(m) {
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
