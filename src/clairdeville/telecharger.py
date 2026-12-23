"""Télécharge les comptes des communes (OFGL, Licence Ouverte 2.0), une année par fichier."""

import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request

from .config import AGREGATS, ANNEES, API, BRUT, COLONNES


def url(annee: int) -> str:
    noms = ", ".join(f'"{nom}"' for nom in AGREGATS.values())
    params = {
        "delimiter": ";",
        "select": ",".join(COLONNES),
        "where": f"exer=date'{annee}' and type_de_budget=\"Budget principal\" and agregat in ({noms})",
    }
    return f"{API}?{urllib.parse.urlencode(params)}"


def telecharger() -> None:
    BRUT.mkdir(parents=True, exist_ok=True)
    for ancien in BRUT.glob("*.csv"):
        ancien.unlink()
    for annee in ANNEES:
        cible = BRUT / f"communes_{annee}.csv"
        requete = urllib.request.Request(url(annee), headers={"User-Agent": "clair-de-ville"})
        try:
            with urllib.request.urlopen(requete, timeout=600) as reponse, cible.open("wb") as f:
                shutil.copyfileobj(reponse, f)
        except urllib.error.HTTPError as e:
            sys.exit(f"L'OFGL a refusé la demande pour {annee} ({e.code}) : {e.read(500).decode(errors='replace')}")
        with cible.open(encoding="utf-8") as f:
            vide = sum(1 for _, _ in zip(f, range(2))) < 2
        if vide:
            cible.unlink()
            print(f"{annee} : pas encore publiée")
            continue
        print(f"{annee} : {cible.stat().st_size / 1e6:.1f} Mo")
