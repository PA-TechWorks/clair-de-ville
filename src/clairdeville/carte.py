"""Statistiques de la carte : par département, par taille de commune et par critère."""

from collections import defaultdict
from statistics import median, quantiles

# Bornes de population : la dernière tranche est ouverte.
TRANCHES = {"toutes": (0, None), "village": (0, 500), "bourg": (500, 3500), "petite": (3500, 10_000),
            "grandes": (10_000, None)}
CRITERES = ["taux", "ans", "dette_hab", "equip_hab", "rigidite", "evolution", "prix", "tfb"]
MINIMUM = 5  # en dessous, la médiane ne dirait rien du département


def dans_tranche(pop: int, tranche: str) -> bool:
    bas, haut = TRANCHES[tranche]
    return pop >= bas and (haut is None or pop < haut)


def valeurs(communes: list[dict], critere: str) -> list[float]:
    """Sans épargne, le délai de remboursement est infini : on le garde, pour ne pas embellir la médiane."""
    brutes = [c["ind"].get(critere) for c in communes]
    if critere == "ans":
        return [float("inf") if v is None else v for v in brutes]
    return [v for v in brutes if v is not None]


def fini(x: float):
    return None if x == float("inf") else round(x, 5)


def resumer(communes: list[dict]) -> dict:
    resume = {"n": len(communes)}
    if len(communes) < MINIMUM:
        return resume
    resume["soleil"] = round(sum(c["meteo"] == "soleil" for c in communes) / len(communes), 5)
    for critere in CRITERES:
        v = valeurs(communes, critere)
        if len(v) >= MINIMUM:
            resume[critere] = fini(median(v))
    return resume


def carte(communes: list[dict]) -> dict:
    par_dep = defaultdict(list)
    for c in communes:
        par_dep[c["dep_code"]].append(c)
    cinquiemes = {}
    for critere in CRITERES:
        v = valeurs(communes, critere)
        if len(v) >= MINIMUM:
            cinquiemes[critere] = [fini(q) for q in quantiles(v, n=5, method="inclusive")]
    return {
        "tranches": TRANCHES, "minimum": MINIMUM,
        "departements": {
            dep: {"nom": groupe[0]["dep_nom"],
                  "stats": {t: resumer([c for c in groupe if dans_tranche(c["pop"], t)]) for t in TRANCHES}}
            for dep, groupe in sorted(par_dep.items())
        },
        "france": {t: resumer([c for c in communes if dans_tranche(c["pop"], t)]) for t in TRANCHES},
        "cinquiemes": cinquiemes,
    }
