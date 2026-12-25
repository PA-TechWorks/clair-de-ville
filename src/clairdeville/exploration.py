"""Analyse exploratoire : des questions simples, posées à toutes les communes à la fois.

Choix de méthode : médianes et quartiles plutôt que moyennes (quelques communes ont des valeurs
extrêmes), corrélations de rang de Spearman, comparaisons à taille égale, et aucun chiffre sur un
groupe de moins de MINIMUM communes. Rien ici ne prouve une cause.
"""

from collections import defaultdict

import numpy as np
from scipy.stats import rankdata

from .verdict import METEOS

MINIMUM = 30
TAILLES = [("Moins de 200", 0, 200), ("200 à 499", 200, 500), ("500 à 1 999", 500, 2000),
           ("2 000 à 9 999", 2000, 10_000), ("10 000 à 49 999", 10_000, 50_000),
           ("50 000 et plus", 50_000, float("inf"))]
VARIABLES = {
    "taux": "Épargne", "dette_hab": "Dette par habitant", "equip_hab": "Équipement par habitant",
    "rigidite": "Poids du personnel et des intérêts", "prix": "Prix des logements", "tfb": "Taxe foncière",
    "pop": "Population",
}


def r(x, n=4):
    return None if x is None else round(float(x), n)


def valeur(c: dict, cle: str):
    return c["pop"] if cle == "pop" else c["ind"].get(cle)


def tranche(pop: int) -> int:
    return next(i for i, (_, bas, haut) in enumerate(TAILLES) if bas <= pop < haut)


def resume(v: list[float]) -> dict | None:
    if len(v) < MINIMUM:
        return None
    p10, q1, med, q3, p90 = np.percentile(v, [10, 25, 50, 75, 90])
    return {"n": len(v), "p10": r(p10), "q1": r(q1), "mediane": r(med), "q3": r(q3), "p90": r(p90)}


def distribution(taux: list[float]) -> dict:
    """Classes de 2,5 points. Les extrêmes sont regroupés aux deux bouts, jamais supprimés."""
    bornes = np.arange(-0.10, 0.5001, 0.025)
    effectifs, _ = np.histogram(np.clip(taux, bornes[0], bornes[-1] - 1e-9), bins=bornes)
    return {"debut": -0.10, "pas": 0.025, "effectifs": effectifs.tolist(), "resume": resume(taux),
            "negatif": r(np.mean(np.array(taux) <= 0)), "moyenne": r(np.mean(taux))}


def evolution(communes: list[dict]) -> list[dict]:
    """Toujours les mêmes communes d'une année à l'autre : sinon l'évolution mélange deux effets."""
    toutes = sorted({a["annee"] for c in communes for a in c["annees"]})
    par_annee = defaultdict(list)
    for c in communes:
        serie = {a["annee"]: a["eb"] / a["rec"] for a in c["annees"] if a["rec"] and a["rec"] > 0 and a["eb"] is not None}
        if len(serie) == len(toutes):
            for annee, taux in serie.items():
                par_annee[annee].append(taux)
    return [{"annee": a} | s for a in toutes if (s := resume(par_annee[a]))]


def spearman(a: list, b: list):
    paires = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if len(paires) < MINIMUM:
        return None
    x, y = (rankdata(v) for v in zip(*paires))
    return None if np.std(x) == 0 or np.std(y) == 0 else float(np.corrcoef(x, y)[0, 1])


def correlations(communes: list[dict]) -> dict:
    colonnes = {k: [valeur(c, k) for c in communes] for k in VARIABLES}
    # Une variable sans données (source en panne) disparaît du tableau.
    cles = [k for k in VARIABLES if sum(v is not None for v in colonnes[k]) >= MINIMUM]
    return {"noms": [VARIABLES[k] for k in cles],
            "valeurs": [[r(spearman(colonnes[i], colonnes[j]), 2) for j in cles] for i in cles]}


def prix_a_taille_egale(communes: list[dict]) -> list[dict]:
    """Dans chaque taille, cinq groupes égaux du moins cher au plus cher : l'épargne change-t-elle ?"""
    groupes = defaultdict(list)
    for c in communes:
        if c["ind"].get("prix") is not None:
            groupes[tranche(c["pop"])].append(c)
    sortie = []
    for i, (nom, _, _) in enumerate(TAILLES):
        g = sorted(groupes[i], key=lambda c: c["ind"]["prix"])
        if len(g) < 5 * MINIMUM:
            continue
        paquets = np.array_split(np.array([c["ind"]["taux"] for c in g]), 5)
        sortie.append({"nom": nom, "n": len(g), "medianes": [r(np.median(p)) for p in paquets],
                       "rho": r(spearman([c["ind"]["prix"] for c in g], [c["ind"]["taux"] for c in g]), 2)})
    return sortie


def departements(communes: list[dict]) -> list[dict]:
    """Écart à la médiane nationale : brut, puis en comparant chaque commune à celles de sa taille."""
    par_taille = defaultdict(list)
    for c in communes:
        par_taille[tranche(c["pop"])].append(c["ind"]["taux"])
    reference = {t: np.median(v) for t, v in par_taille.items()}
    nationale = np.median([c["ind"]["taux"] for c in communes])
    par_dep = defaultdict(list)
    for c in communes:
        par_dep[c["dep_code"]].append(c)
    sortie = [
        {"code": d, "nom": g[0]["dep_nom"], "n": len(g),
         "brut": r(np.median([c["ind"]["taux"] for c in g]) - nationale),
         "ajuste": r(np.median([c["ind"]["taux"] - reference[tranche(c["pop"])] for c in g]))}
        for d, g in par_dep.items() if len(g) >= 5
    ]
    return sorted(sortie, key=lambda x: -x["ajuste"])


def meteo_par_taille(communes: list[dict]) -> list[dict]:
    sortie = []
    for i, (nom, _, _) in enumerate(TAILLES):
        g = [c["meteo"] for c in communes if tranche(c["pop"]) == i]
        if len(g) >= MINIMUM:
            sortie.append({"nom": nom, "n": len(g), "parts": [r(g.count(m) / len(g)) for m in METEOS]})
    return sortie


def controle_du_bareme(communes: list[dict], noter, derniere: int) -> dict | None:
    """La météo d'il y a trois ans annonçait-elle celle d'aujourd'hui ? Les deux périodes ne se croisent pas."""
    passage = np.zeros((4, 4), dtype=int)
    for c in communes:
        avant = noter(c["annees"], derniere - 3)
        if avant:
            passage[METEOS.index(avant["meteo"]), METEOS.index(c["meteo"])] += 1
    if passage.sum() < MINIMUM:
        return None
    lignes = [{"meteo": m, "n": int(t.sum()), "parts": [r(x / t.sum()) for x in t]}
              for m, t in zip(METEOS, passage) if t.sum() >= MINIMUM]
    return {"avant": derniere - 3, "apres": derniere, "n": int(passage.sum()),
            "stables": r(np.trace(passage) / passage.sum()), "lignes": lignes}


def explorer(communes: list[dict], noter, derniere: int) -> dict:
    communes = [c for c in communes if c["ind"]["taux"] is not None]
    taux = [c["ind"]["taux"] for c in communes]
    tailles = []
    for i, (nom, _, _) in enumerate(TAILLES):
        s = resume([c["ind"]["taux"] for c in communes if tranche(c["pop"]) == i])
        if s:
            tailles.append({"nom": nom} | s)
    return {
        "annee": derniere, "n": len(communes),
        "couverture": {VARIABLES[k]: r(sum(valeur(c, k) is not None for c in communes) / len(communes))
                       for k in VARIABLES},
        "distribution": distribution(taux), "tailles": tailles, "evolution": evolution(communes),
        "correlations": correlations(communes), "prix": prix_a_taille_egale(communes),
        "departements": departements(communes), "meteo": meteo_par_taille(communes),
        "test": controle_du_bareme(communes, noter, derniere),
    }
