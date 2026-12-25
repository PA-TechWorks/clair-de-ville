"""Des CSV bruts aux fichiers JSON du site, avec les contrôles qui autorisent la publication."""

import json
import shutil
from collections import Counter, defaultdict
from datetime import date
from statistics import median

import duckdb

from .carte import carte
from .complements import lire_tout
from .config import (
    AGREGATS,
    ANNEE_COMPLETE,
    BRUT,
    COMMUNES_MINIMUM,
    FACULTATIFS,
    INDISPENSABLES,
    SEUILS,
    SITE_DATA,
    SOURCE,
    SQL,
    TOLERANCE_ANOMALIES,
)
from .exploration import explorer
from .jumelles import comparaison_fragile, trouver
from .verdict import METEOS, meteo, nettes, phrases, points, signaux


class ControleEchoue(RuntimeError):
    """Les données ne sont pas assez sûres pour être publiées."""


def charger() -> tuple[list[dict], dict]:
    fichiers = sorted(str(p) for p in BRUT.glob("*.csv"))
    if not fichiers:
        raise ControleEchoue("Aucun CSV dans data/raw : lance d'abord « clair telecharger » ou « clair demo ».")
    pivot = ",\n    ".join(
        "sum(montant) FILTER (agregat = '{}') AS \"{}\"".format(nom.replace("'", "''"), court)
        for court, nom in AGREGATS.items()
    )
    con = duckdb.connect()
    con.execute(SQL.read_text(encoding="utf-8").replace("{fichiers}", str(fichiers)).replace("{pivot}", pivot))

    presents = {r[0] for r in con.execute("SELECT DISTINCT agregat FROM brut").fetchall()}
    absents = [n for n in INDISPENSABLES.values() if n not in presents]
    if absents:
        raise ControleEchoue(f"Agrégats introuvables : {absents}. Agrégats présents : {sorted(presents)}")

    curseur = con.execute("SELECT * FROM comptes ORDER BY code, annee")
    colonnes = [d[0] for d in curseur.description]
    lignes = [dict(zip(colonnes, r)) for r in curseur.fetchall()]
    compter = lambda t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    controle = {
        "lignes": len(lignes),
        "doublons": compter("doublons"),
        "ecarts": compter("ecarts"),
        "fusions": compter("(SELECT DISTINCT code FROM comptes WHERE morceaux > 1)"),
        "facultatifs_absents": [n for n in FACULTATIFS.values() if n not in presents],
    }
    verifier(controle)
    return lignes, controle


def verifier(controle: dict) -> None:
    if not controle["lignes"]:
        raise ControleEchoue("Aucune ligne exploitable.")
    for nom in ("doublons", "ecarts"):
        part = controle[nom] / controle["lignes"]
        if part > TOLERANCE_ANOMALIES:
            raise ControleEchoue(f"{controle[nom]} {nom} ({part:.1%} des lignes) : publication bloquée.")


def rapport(a, b):
    return a / b if a is not None and b else None


def indicateurs(annees: list[dict], s: dict) -> dict:
    der, cinq = annees[-1], annees[-5:]
    equipements = [rapport(a["eq"], a["pop"]) for a in cinq]
    equipements = [e for e in equipements if e is not None]
    rigide = None if der["per"] is None or der["int"] is None else rapport(der["per"] + der["int"], der["rec"])
    avant = [a for a in annees if der["annee"] - 6 < a["annee"] <= der["annee"] - 3]
    taux_avant = None
    if len(avant) == 3 and all(a["rec"] and a["eb"] is not None for a in avant):
        taux_avant = sum(a["eb"] for a in avant) / sum(a["rec"] for a in avant)
    return {
        "evolution": None if taux_avant is None or s["taux"] is None else s["taux"] - taux_avant,
        "taux": s["taux"], "ans": s["ans"], "dette_hab": rapport(der["det"], der["pop"]),
        "equip_hab": sum(equipements) / len(equipements) if equipements else None, "rigidite": rigide,
    }


def noter(annees: list[dict], derniere: int) -> dict | None:
    """Applique le barème aux trois années qui finissent en `derniere`. None s'il manque un compte."""
    trois = [a for a in annees if derniere - 3 < a["annee"] <= derniere]
    if len(trois) != 3 or not trois[-1]["pop"] or any(a[k] is None for a in trois for k in INDISPENSABLES):
        return None
    dettes = {a["annee"]: a["det"] for a in annees}
    eb, en = [a["eb"] for a in trois], [a["en"] for a in trois]
    corrigees = nettes(eb, en, [dettes.get(a["annee"] - 1) for a in trois])
    s = signaux([a["rec"] for a in trois], eb, corrigees, trois[-1]["det"])
    p = points(s)
    return {
        "signaux": s, "points": p, "meteo": meteo(p),
        "sans_correction": meteo(points(s | {"positives": sum(x > 0 for x in en)})),
        "exceptionnels": [a["annee"] for a, x, y in zip(trois, en, corrigees) if y - x > 0.01],
    }


def analyser(lignes: list[dict]) -> tuple[list[dict], list[dict], int]:
    """Sépare les communes analysées de celles dont les trois derniers comptes sont incomplets."""
    par_annee = Counter(x["annee"] for x in lignes)
    derniere = max(a for a, n in par_annee.items() if n >= ANNEE_COMPLETE * max(par_annee.values()))
    par_commune = defaultdict(list)
    for x in lignes:
        if x["annee"] <= derniere:
            par_commune[x["code"]].append(x)
    analysees, absentes = [], []
    for annees in par_commune.values():
        note = noter(annees, derniere)
        if note:
            analysees.append(annees[-1] | note | {"annees": annees, "ind": indicateurs(annees, note["signaux"])})
        else:
            absentes.append(annees[-1])
    return analysees, absentes, derniere


def completer(communes: list[dict], donnees: dict) -> None:
    """Ajoute à chaque commune ce que disent les sources complémentaires."""
    for c in communes:
        geo = donnees["geo"].get(c["code"], {})
        taux, annee_taxe = donnees["taxe"].get(c["code"], (None, None))
        c["ind"]["prix"] = donnees["prix"].get(c["code"])
        c["ind"]["tfb"] = taux
        c["cp"] = geo.get("cp", [])
        c["plus"] = {
            "km2": geo.get("km2"), "interco": donnees["interco"].get(geo.get("epci")),
            "annee_taxe": annee_taxe, "marches": donnees["marches"].get(geo.get("siren")),
        }


def sensibilite(communes: list[dict]) -> dict:
    """Part des communes dont la météo change quand un seul seuil bouge."""
    variantes = {"taux_haut": .01, "taux_bas": .01, "ans_bas": 1, "ans_haut": 1}
    resultat = {}
    for cle, pas in variantes.items():
        for signe in (-1, 1):
            seuils = SEUILS | {cle: SEUILS[cle] + signe * pas}
            n = sum(meteo(points(c["signaux"], seuils)) != c["meteo"] for c in communes)
            resultat[f"{cle}{'+' if signe > 0 else '-'}"] = round(n / len(communes), 4)
    return resultat


def arrondi(x, n=4):
    return None if x is None else round(x, n)


def fiche(c: dict, voisines: list[dict]) -> dict:
    mediane = {}
    for cle in c["ind"]:
        # Sans épargne, le délai est infini : on le garde dans la médiane plutôt que de l'oublier.
        valeurs = [float("inf") if cle == "ans" and v["ind"][cle] is None else v["ind"][cle] for v in voisines]
        valeurs = [v for v in valeurs if v is not None]
        m = median(valeurs) if valeurs else None
        mediane[cle] = None if m == float("inf") else arrondi(m)
    return {
        "nom": c["nom"], "pop": c["pop"], "epci": c["epci"],
        "annees": [a["annee"] for a in c["annees"]],
        "series": {k: [arrondi(a[k], 2) for a in c["annees"]] for k in AGREGATS},
        "points": c["points"], "meteo": c["meteo"], "phrases": phrases(c["signaux"]),
        "ind": {k: arrondi(v, 6) for k, v in c["ind"].items()}, "mediane": mediane,
        "jumelles": [[v["code"], v["nom"], v["dep_code"], v["pop"], v["meteo"], arrondi(v["ind"]["taux"])]
                     for v in voisines],
        "fusion": max((a["annee"] for a in c["annees"] if a["morceaux"] > 1), default=None),
        "exceptionnels": c["exceptionnels"], "plus": c["plus"],
        "fragile": comparaison_fragile(c, voisines),
    }


def ecrire(chemin, contenu) -> None:
    chemin.write_text(json.dumps(contenu, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
                      encoding="utf-8")


def construire() -> dict:
    lignes, controle = charger()
    communes, absentes, derniere = analyser(lignes)
    if not communes:
        raise ControleEchoue("Aucune commune n'a trois années complètes.")
    demo = (BRUT / "DEMO").exists()
    if not demo and len(communes) < COMMUNES_MINIMUM:
        raise ControleEchoue(f"{len(communes)} communes analysables, moins de {COMMUNES_MINIMUM} : "
                             "le téléchargement est sans doute incomplet.")
    donnees, sources = lire_tout(BRUT / "complements")
    completer(communes, donnees)
    voisins = trouver(communes)

    departements = defaultdict(dict)
    for c, positions in zip(communes, voisins):
        departements[c["dep_code"]][c["code"]] = fiche(c, [communes[j] for j in positions])
    for c in absentes:
        departements[c["dep_code"]][c["code"]] = {"nom": c["nom"], "absente": True}

    if SITE_DATA.exists():
        shutil.rmtree(SITE_DATA)
    SITE_DATA.mkdir(parents=True)
    for dep, contenu in departements.items():
        ecrire(SITE_DATA / f"{dep}.json", contenu)
    ecrire(SITE_DATA / "carte.json", carte(communes))
    ecrire(SITE_DATA / "analyse.json", explorer(communes, noter, derniere))
    ecrire(SITE_DATA / "index.json",
           [[c["code"], c["nom"], c["dep_code"], c["pop"] or 0, *donnees["geo"].get(c["code"], {}).get("cp", [])]
            for c in communes + absentes])
    meta = {
        "demo": demo, "annee": derniere, "construit_le": date.today().isoformat(),
        "communes": len(communes), "absentes": len(absentes), "source": SOURCE, "seuils": SEUILS,
        "repartition": {m: Counter(c["meteo"] for c in communes)[m] for m in METEOS},
        "sensibilite": sensibilite(communes),
        "corrigees": sum(c["meteo"] != c["sans_correction"] for c in communes), "controle": controle, "sources": sources,
    }
    ecrire(SITE_DATA / "meta.json", meta)
    return meta
