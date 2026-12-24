"""Chemins, agrégats OFGL et seuils : tout ce qu'on peut vouloir changer est ici."""

from datetime import date
from pathlib import Path

RACINE = Path.cwd()
BRUT = RACINE / "data" / "raw"
SITE_DATA = RACINE / "site" / "data"
SQL = RACINE / "sql" / "communes.sql"

API = "https://data.ofgl.fr/api/explore/v2.1/catalog/datasets/ofgl-base-communes/exports/csv"
SOURCE = "https://www.data.gouv.fr/datasets/comptes-des-communes-2018-2025"
ANNEES = range(2018, date.today().year)  # une année pas encore publiée est ignorée

COLONNES = [
    "exer", "com_code", "com_name", "dep_code", "dep_name", "epci_name",
    "tranche_population", "tranche_revenu_imposable_par_habitant",
    "rural", "montagne", "touristique", "type_de_budget", "agregat", "montant", "ptot",
]

# Nom court -> nom exact de l'agrégat dans la base OFGL
INDISPENSABLES = {
    "rec": "Recettes de fonctionnement",
    "dep": "Dépenses de fonctionnement",
    "eb": "Epargne brute",
    "en": "Epargne nette",
    "det": "Encours de dette",
}
FACULTATIFS = {
    "eq": "Dépenses d'équipement",
    "remb": "Remboursements d'emprunts hors GAD",
    "per": "Frais de personnel",
    "ach": "Achats et charges externes",
    "itv": "Dépenses d'intervention",
    "int": "Charges financières",
}
AGREGATS = INDISPENSABLES | FACULTATIFS

# Barème de la météo (voir METHODE.md). Le site relit ces valeurs dans meta.json.
SEUILS = {
    "taux_haut": 0.10, "taux_bas": 0.08, "ans_bas": 10.0, "ans_haut": 12.0,
    # Au-delà de cette part de la dette remboursée en un an, le surplus est jugé exceptionnel.
    "remb_courant": 0.15,
}

NB_JUMELLES = 20
TOLERANCE_ANOMALIES = 0.01  # au-delà de 1 % de lignes en anomalie, on ne publie pas
COMMUNES_MINIMUM = 30_000  # la France en compte environ 35 000 : en dessous, le fichier est tronqué
ANNEE_COMPLETE = 0.90  # une année ne compte que si elle couvre 90 % des communes de la mieux remplie
