"""La règle de la météo et sa traduction en phrases.

site/verdict.js applique la même règle pour le simulateur ; un test vérifie leur égalité.
"""

import math

from .config import SEUILS

METEOS = ["orage", "nuageux", "eclaircies", "soleil"]


def nettes(eb, en, dettes_avant, part=SEUILS["remb_courant"]) -> list[float]:
    """Épargne nette hors remboursements exceptionnels.

    Rembourser d'un coup un prêt relais allège la dette : ce n'est pas un signe de faiblesse.
    Le remboursement compté est donc plafonné à une part de la dette de l'année précédente.
    """
    sortie = []
    for brute, nette, avant in zip(eb, en, dettes_avant):
        remboursement = brute - nette
        if avant is not None and avant > 0:
            remboursement = min(remboursement, part * avant)
        sortie.append(brute - remboursement)
    return sortie


def signaux(rec, eb, en, dette) -> dict:
    """rec, eb, en : trois dernières années. dette : encours de la dernière année."""
    total_rec, total_eb = sum(rec), sum(eb)
    taux = total_eb / total_rec if total_rec > 0 else None
    moyenne = total_eb / len(eb)
    if dette <= 0:
        ans = 0.0
    elif moyenne > 0:
        ans = dette / moyenne
    else:
        ans = None  # pas d'épargne : le délai n'a pas de sens
    return {"taux": taux, "ans": ans, "positives": sum(x > 0 for x in en)}


def points(s: dict, seuils: dict = SEUILS) -> list[int]:
    taux, ans = s["taux"], s["ans"]
    p_taux = 0 if taux is None else 2 if taux >= seuils["taux_haut"] else 1 if taux >= seuils["taux_bas"] else 0
    # Vivre au-dessus de ses moyens annule le bonus « pas de dette ».
    p_ans = 0 if ans is None or taux is None or taux <= 0 else 2 if ans < seuils["ans_bas"] else 1 if ans <= seuils["ans_haut"] else 0
    p_nette = {3: 2, 2: 1}.get(s["positives"], 0)
    return [p_taux, p_ans, p_nette]


def meteo(p: list[int]) -> str:
    total = sum(p)
    return METEOS[3 if total == 6 else 2 if total >= 4 else 1 if total >= 2 else 0]


def _nombre(x: float) -> str:
    """Une décimale, ou deux si l'arrondi ferait croire qu'un seuil est atteint (9,97 et non 10)."""
    arrondi = round(x, 1)
    if arrondi in (8, 10, 12) and abs(x - arrondi) > 1e-9:
        arrondi = math.floor(x * 100) / 100 if x < arrondi else math.ceil(x * 100) / 100
    return f"{arrondi:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def phrases(s: dict) -> list[str]:
    taux, ans = s["taux"], s["ans"]
    if taux is None:
        un = "Ses recettes ne permettent pas de calculer son épargne."
    elif 0 < taux < 0.001:
        un = "Ses recettes couvrent tout juste ses dépenses du quotidien."
    elif taux > 0:
        un = (f"Sur 100 € encaissés pour son quotidien, elle en garde {_nombre(taux * 100)} "
              "pour rembourser ses emprunts et investir.")
    else:
        un = "Son quotidien lui coûte autant ou plus que ce qu'elle encaisse."
        if taux <= -0.001:
            un = (f"Pour 100 € encaissés, elle en dépense {_nombre(100 - taux * 100)} "
                  "pour son seul quotidien.")

    if ans is None:
        deux = "Elle a des dettes, mais aucune épargne pour les rembourser."
    elif ans == 0:
        deux = "Elle n'a pas de dette."
    elif ans < 1:
        deux = "Moins d'un an de cette épargne suffirait à rembourser toute sa dette."
    else:
        unite = "an" if ans < 2 else "ans"
        deux = f"Il faudrait {_nombre(ans)} {unite} de cette épargne pour rembourser toute sa dette."

    trois = {
        3: "Une fois ses remboursements courants payés, il lui est resté de l'argent chaque année depuis trois ans.",
        2: "À surveiller : une année sur trois, il ne restait rien après les remboursements courants.",
        1: "Point faible : deux années sur trois, il ne restait rien après les remboursements courants.",
        0: "Point faible : depuis trois ans, il ne reste rien après les remboursements courants.",
    }[s["positives"]]
    return [un, deux, trois]
