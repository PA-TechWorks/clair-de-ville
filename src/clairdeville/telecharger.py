"""Télécharge les comptes des communes (OFGL), une année par fichier, puis les sources complémentaires."""

import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from .complements import SOURCES
from .config import AGREGATS, ANNEES, API, BRUT, COLONNES

ESSAIS = 3


def url(annee: int) -> str:
    noms = ", ".join(f'"{nom}"' for nom in AGREGATS.values())
    params = {
        "delimiter": ";",
        "select": ",".join(COLONNES),
        "where": f"exer=date'{annee}' and type_de_budget=\"Budget principal\" and agregat in ({noms})",
    }
    return f"{API}?{urllib.parse.urlencode(params)}"


def recuperer(adresse: str, cible) -> None:
    """Télécharge vers un fichier provisoire, avec trois essais : jamais de fichier à moitié écrit."""
    provisoire = cible.with_suffix(cible.suffix + ".partiel")
    for essai in range(1, ESSAIS + 1):
        try:
            requete = urllib.request.Request(adresse, headers={"User-Agent": "clair-de-ville"})
            with urllib.request.urlopen(requete, timeout=600) as reponse, provisoire.open("wb") as f:
                shutil.copyfileobj(reponse, f)
            provisoire.replace(cible)
            return
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429:  # demande refusée : réessayer ne changera rien
                raise RuntimeError(f"{e.code} : {e.read(300).decode(errors='replace')}") from e
            erreur = e
        except OSError as e:
            erreur = e
        if essai < ESSAIS:
            time.sleep(10 * essai)
    provisoire.unlink(missing_ok=True)
    raise RuntimeError(str(erreur))


def telecharger() -> None:
    if BRUT.exists():
        shutil.rmtree(BRUT)
    (BRUT / "complements").mkdir(parents=True)
    for annee in ANNEES:
        cible = BRUT / f"communes_{annee}.csv"
        try:
            recuperer(url(annee), cible)
        except RuntimeError as e:
            sys.exit(f"Comptes {annee} indisponibles : {e}")
        with cible.open(encoding="utf-8") as f:
            vide = sum(1 for _ in zip(f, range(2))) < 2
        if vide:
            cible.unlink()
            print(f"{annee} : pas encore publiée")
            continue
        print(f"{annee} : {cible.stat().st_size / 1e6:.1f} Mo")
    for source in SOURCES.values():
        cible = BRUT / "complements" / source["fichier"]
        try:
            recuperer(source["url"], cible)
            print(f"{source['nom']} : {cible.stat().st_size / 1e6:.1f} Mo")
        except RuntimeError as e:
            print(f"{source['nom']} : indisponible, le site se fera sans ({e})")
