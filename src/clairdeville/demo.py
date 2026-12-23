"""Fabrique des communes FICTIVES au format exact de l'OFGL, pour la démo et les tests."""

import csv

import numpy as np

from .config import AGREGATS, BRUT, COLONNES

ANNEES = range(2018, 2026)  # fixe, pour que les tests ne dépendent pas de la date

DEBUTS = ["Val", "Mont", "Roche", "Clair", "Font", "Bois", "Pierre", "Haute", "Belle", "Aigue",
          "Noir", "Champ", "Vert", "Grand"]
FINS = ["brume", "lune", "sorel", "vigne", "mare", "corbe", "lande", "merle", "grive", "saule",
        "ombre", "neige", "rive", "tilleul"]


def noms(n: int, alea) -> list[str]:
    tous = [f"{a}{b}" for a in DEBUTS for b in FINS]
    return [tous[i] for i in alea.permutation(len(tous))[:n]]


def fabriquer(n: int = 180, graine: int = 7) -> None:
    alea = np.random.default_rng(graine)
    BRUT.mkdir(parents=True, exist_ok=True)
    for ancien in BRUT.glob("*.csv"):
        ancien.unlink()
    lignes: dict[int, list] = {a: [] for a in ANNEES}

    for i, nom in enumerate(noms(n, alea)):
        pop = int(np.exp(alea.normal(7.3, 1.3))) + 60
        taux = alea.normal(0.13, 0.055)
        dette_ans = max(0.0, alea.gamma(2.2, 2.4))
        rec = pop * (750 + 90 * np.log(pop) / 2) * alea.uniform(0.85, 1.2)
        dette = dette_ans * 0.13 * rec
        infos = [f"9{9 if i % 2 else 8}{i:03d}", nom, "99" if i % 2 else "98",
                 "Pays de Lune" if i % 2 else "Pays de Brume",
                 f"Communauté fictive {i % 6 + 1}",
                 int(np.digitize(pop, [100, 200, 500, 2000, 3500, 5000, 10000, 20000, 50000])),
                 int(alea.integers(1, 6)), "Oui" if pop < 2000 else "Non",
                 "Oui" if alea.random() < 0.2 else "Non", "Oui" if alea.random() < 0.15 else "Non"]
        if i == 0:
            dette = 0.0            # cas limite : aucune dette
        if i == 1:
            taux = -0.04           # cas limite : épargne négative
        for a in ANNEES:
            if i == 2 and a == 2025:
                continue           # cas limite : derniers comptes absents
            rec *= 1 + alea.normal(0.025, 0.012)
            t = taux + alea.normal(0, 0.018)
            depenses = rec * (1 - t)
            eb = rec - depenses
            remb = dette * alea.uniform(0.07, 0.12)
            per, ach = depenses * alea.uniform(.45, .55), depenses * alea.uniform(.24, .30)
            itv, inte = depenses * alea.uniform(.05, .10), dette * .025
            equip = max(0.0, rec * alea.gamma(3, 0.08))
            v = {"rec": rec, "dep": depenses, "eb": eb, "en": eb - remb, "det": dette,
                 "eq": equip, "remb": remb, "per": per, "ach": ach, "itv": itv, "int": inte}
            v = {k: round(x, 2) for k, x in v.items()}
            v["eb"] = round(v["rec"] - v["dep"], 2)
            v["en"] = round(v["eb"] - v["remb"], 2)
            for court, long in AGREGATS.items():
                lignes[a].append([a, *infos, "Budget principal", long, v[court], pop])
            if i:
                dette = max(0.0, dette - remb + equip * alea.uniform(0, .3))

    for a, contenu in lignes.items():
        with (BRUT / f"communes_{a}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(COLONNES)
            w.writerows(contenu)
    (BRUT / "DEMO").touch()
    print(f"{n} communes fictives créées")
