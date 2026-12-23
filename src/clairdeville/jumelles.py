"""Les villes jumelles : les communes au profil le plus proche, jamais choisies sur leurs finances."""

import numpy as np
from sklearn.neighbors import NearestNeighbors

from .config import NB_JUMELLES


def trouver(communes: list[dict], k: int = NB_JUMELLES) -> list[list[int]]:
    """Renvoie, pour chaque commune, les positions de ses k voisines."""
    revenus = [c["tranche_rev"] for c in communes if c["tranche_rev"] is not None]
    revenu_median = float(np.median(revenus)) if revenus else 0.0
    profil = np.array([
        [
            np.log(max(c["pop"], 1)) * 2.0,  # la taille compte le plus
            (revenu_median if c["tranche_rev"] is None else c["tranche_rev"]) * 0.5,
            c["rural"] or 0,
            c["montagne"] or 0,
            c["touristique"] or 0,
        ]
        for c in communes
    ])
    k = min(k, len(communes) - 1)
    if k < 1:
        return [[] for _ in communes]
    voisins = NearestNeighbors(n_neighbors=k + 1).fit(profil).kneighbors(profil, return_distance=False)
    return [[int(j) for j in ligne if j != i][:k] for i, ligne in enumerate(voisins)]


def comparaison_fragile(commune: dict, voisines: list[dict]) -> bool:
    """Vrai si la voisine médiane est deux fois plus petite ou plus grande (Paris, par exemple)."""
    if not voisines:
        return True
    ratio = np.median([v["pop"] for v in voisines]) / max(commune["pop"], 1)
    return bool(ratio < 0.5 or ratio > 2)
