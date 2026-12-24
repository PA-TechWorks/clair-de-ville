"""Sources complémentaires. Aucune n'est indispensable : en cas de panne, le site se publie sans elle.

Chaque source a une adresse, un fichier local et une fonction de lecture. Les noms de colonnes sont
vérifiés à la lecture : s'ils changent, la source est déclarée indisponible au lieu d'être mal lue.
"""

import json
import urllib.parse
from collections import defaultdict
from datetime import date
from pathlib import Path

import duckdb

from .config import INDISPENSABLES

OFGL_GFP = "https://data.ofgl.fr/api/explore/v2.1/catalog/datasets/ofgl-base-gfp-consolidee/exports/csv?"
AGREGATS_GFP = {k: INDISPENSABLES[k] for k in ("rec", "eb", "det")}
VENTES_MINIMUM = 10  # en dessous, un prix médian ne veut rien dire
ANNEES_MARCHES = 3

SOURCES = {
    "geo": {
        "nom": "API Découpage administratif", "producteur": "Etalab, d'après l'Insee et l'IGN",
        "page": "https://geo.api.gouv.fr/decoupage-administratif",
        "usage": "Codes postaux, superficie et lien avec l'intercommunalité",
        "fichier": "geo.json",
        "url": "https://geo.api.gouv.fr/communes?fields=code,siren,codesPostaux,surface,codeEpci",
    },
    "prix": {
        "nom": "Statistiques DVF", "producteur": "data.gouv.fr, d'après la DGFiP",
        "page": "https://www.data.gouv.fr/datasets/statistiques-dvf",
        "usage": "Prix médian des logements au mètre carré",
        "fichier": "dvf.csv",
        "url": "https://data-pipeline-open.s3.sbg.io.cloud.ovh.net/dvf/stats_whole_period.csv",
    },
    "taxe": {
        "nom": "Fiscalité locale des particuliers", "producteur": "DGFiP",
        "page": "https://www.data.gouv.fr/datasets/fiscalite-locale-des-particuliers",
        "usage": "Taux global de taxe foncière sur les propriétés bâties",
        "fichier": "taxe.csv",
        "url": "https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/"
               "fiscalite-locale-des-particuliers/exports/csv?delimiter=%3B",
    },
    "interco": {
        "nom": "Comptes consolidés des intercommunalités", "producteur": "OFGL, d'après la DGFiP",
        "page": "https://www.data.gouv.fr/datasets/comptes-consolides-des-groupements-a-fiscalite-propre-2012-2020",
        "usage": "Épargne et dette de l'intercommunalité",
        "fichier": "interco.csv",
        "url": OFGL_GFP + urllib.parse.urlencode({
            "delimiter": ";",
            "where": "agregat in ({})".format(", ".join(f'"{a}"' for a in AGREGATS_GFP.values())),
        }),
    },
    "marches": {
        "nom": "Données essentielles de la commande publique", "producteur": "Colin Maudry (decp.info)",
        "page": "https://www.data.gouv.fr/datasets/608c055b35eb4e6ee20eb325",
        "usage": "Derniers marchés publics attribués par la commune",
        "fichier": "decp.parquet",
        "url": "https://www.data.gouv.fr/api/1/datasets/r/11cea8e8-df3e-4ed1-932b-781e2635e432",
    },
}


class ColonnesInattendues(ValueError):
    pass


def ouvrir(chemin: Path):
    """Ouvre un CSV (séparateur deviné) ou un Parquet et renvoie la connexion et ses colonnes."""
    con = duckdb.connect()
    nom = str(chemin).replace("'", "''")
    lecture = f"read_parquet('{nom}')" if chemin.suffix == ".parquet" else \
        f"read_csv('{nom}', header = true, all_varchar = true, delim = '{separateur(chemin)}', " \
        "quote = '\"', escape = '\"')"
    con.execute(f"CREATE VIEW t AS SELECT * FROM {lecture}")
    return con, {r[0] for r in con.execute("DESCRIBE t").fetchall()}


def separateur(chemin: Path) -> str:
    with chemin.open(encoding="utf-8-sig") as f:
        entete = f.readline()
    return ";" if entete.count(";") > entete.count(",") else ","


def exiger(colonnes: set, *choix: str) -> str:
    """Première colonne présente parmi plusieurs noms possibles."""
    for c in choix:
        if c in colonnes:
            return f'"{c}"'
    raise ColonnesInattendues(f"aucune colonne parmi {choix} ; colonnes : {sorted(colonnes)[:60]}")


def lire_geo(chemin: Path) -> dict:
    return {
        c["code"]: {"cp": c.get("codesPostaux", []), "siren": c.get("siren"), "epci": c.get("codeEpci"),
                    "km2": round(c["surface"] / 100, 2) if c.get("surface") else None}
        for c in json.loads(chemin.read_text(encoding="utf-8"))
    }


def lire_prix(chemin: Path) -> dict:
    con, cols = ouvrir(chemin)
    code, echelle = exiger(cols, "code_geo"), exiger(cols, "echelle_geo")
    prix, ventes = exiger(cols, "med_prix_m2_whole_apt_maison"), exiger(cols, "nb_ventes_whole_apt_maison")
    return dict(con.execute(f"""
        SELECT {code}, TRY_CAST({prix} AS DOUBLE) FROM t
        WHERE {echelle} = 'commune' AND TRY_CAST({ventes} AS DOUBLE) >= {VENTES_MINIMUM}
          AND TRY_CAST({prix} AS DOUBLE) > 0""").fetchall())


def lire_taxe(chemin: Path) -> dict:
    con, cols = ouvrir(chemin)
    code = exiger(cols, "insee_com", "code_insee", "insee")
    annee, taux = exiger(cols, "exercice", "annee"), exiger(cols, "taux_global_tfb")
    lignes = con.execute(f"""
        WITH v AS (SELECT {code} AS code, CAST(left({annee}, 4) AS INTEGER) AS annee,
                          TRY_CAST(replace({taux}, ',', '.') AS DOUBLE) AS taux FROM t)
        SELECT code, taux / 100, annee FROM v
        WHERE taux > 0 AND annee = (SELECT max(annee) FROM v WHERE taux > 0)""").fetchall()
    return {c: (t, a) for c, t, a in lignes}


def lire_interco(chemin: Path) -> dict:
    con, cols = ouvrir(chemin)
    siren, annee = exiger(cols, "siren"), exiger(cols, "exer")
    montant, pop = exiger(cols, "montant"), exiger(cols, "ptot")
    nom = exiger(cols, "epci_name", "lbudg", "gfp_name")
    pivot = ", ".join(f"sum(TRY_CAST({montant} AS DOUBLE)) FILTER (agregat = '{a}') AS {k}"
                      for k, a in AGREGATS_GFP.items())
    lignes = con.execute(f"""
        SELECT {siren}, CAST(left({annee}, 4) AS INTEGER) AS annee, any_value({nom}),
               max(TRY_CAST({pop} AS INTEGER)), {pivot}
        FROM t GROUP BY 1, 2 ORDER BY 1, 2""").fetchall()
    if not lignes:
        return {}
    derniere = max(x[1] for x in lignes)
    groupes = defaultdict(list)
    for x in lignes:
        if x[1] > derniere - 3 and all(v is not None for v in x[3:]):
            groupes[x[0]].append(x)
    sortie = {}
    for code, trois in groupes.items():
        if len(trois) != 3 or not trois[-1][3]:
            continue
        rec, eb, dette = sum(x[4] for x in trois), sum(x[5] for x in trois), trois[-1][6]
        sortie[code] = {
            "nom": trois[-1][2], "pop": trois[-1][3], "annee": derniere,
            "taux": round(eb / rec, 5) if rec > 0 else None,
            "ans": 0 if dette <= 0 else round(dette / (eb / 3), 3) if eb > 0 else None,
            "dette_hab": round(dette / trois[-1][3], 2),
        }
    return sortie


def lire_marches(chemin: Path) -> dict:
    """Par SIREN d'acheteur : nombre de marchés récents et cinq derniers. Les titulaires ne sont pas repris."""
    con, cols = ouvrir(chemin)
    uid, acheteur = exiger(cols, "uid"), exiger(cols, "acheteur_id")
    jour, montant, objet = exiger(cols, "dateNotification"), exiger(cols, "montant"), exiger(cols, "objet")
    actuel = "WHERE CAST(donneesActuelles AS VARCHAR) = 'true'" if "donneesActuelles" in cols else ""
    debut = date.today().replace(year=date.today().year - ANNEES_MARCHES, day=1).isoformat()
    lignes = con.execute(f"""
        WITH m AS (
            SELECT {uid} AS uid, left(CAST(any_value({acheteur}) AS VARCHAR), 9) AS siren,
                   max(TRY_CAST({jour} AS DATE)) AS jour, max(TRY_CAST({montant} AS DOUBLE)) AS montant,
                   any_value(CAST({objet} AS VARCHAR)) AS objet
            FROM t {actuel} GROUP BY 1),
        r AS (
            SELECT *, count(*) OVER (PARTITION BY siren) AS n,
                   row_number() OVER (PARTITION BY siren ORDER BY jour DESC, uid) AS rang
            FROM m WHERE jour BETWEEN DATE '{debut}' AND current_date)
        SELECT siren, n, CAST(jour AS VARCHAR), montant, left(objet, 160)
        FROM r WHERE rang <= 5 ORDER BY siren, rang""").fetchall()
    sortie = {}
    for siren, n, jour, montant, objet in lignes:
        sortie.setdefault(siren, {"n": n, "depuis": debut[:4], "derniers": []})["derniers"].append(
            [jour, objet, round(montant) if montant and montant > 1 else None])
    return sortie


LECTEURS = {"geo": lire_geo, "prix": lire_prix, "taxe": lire_taxe, "interco": lire_interco,
            "marches": lire_marches}


def lire_tout(dossier: Path) -> tuple[dict, list[dict]]:
    """Renvoie les données lues et l'état de chaque source, affiché sur la page Sources du site."""
    donnees, etats = {}, []
    for cle, source in SOURCES.items():
        chemin, erreur = dossier / source["fichier"], None
        donnees[cle] = {}
        try:
            donnees[cle] = LECTEURS[cle](chemin) if chemin.exists() else {}
            if not donnees[cle]:
                erreur = "fichier absent ou vide"
        except Exception as e:  # noqa: BLE001 - une source facultative ne doit jamais arrêter la publication
            erreur = f"{type(e).__name__} : {e}"
        if erreur:
            print(f"Source « {source['nom']} » indisponible : {erreur}")
        etats.append({k: source[k] for k in ("nom", "producteur", "page", "usage")}
                     | {"cle": cle, "ok": not erreur, "lignes": len(donnees[cle])})
    return donnees, etats
