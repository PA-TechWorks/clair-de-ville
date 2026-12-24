"""On abîme volontairement les fichiers : le pipeline doit s'arrêter ou s'adapter."""

import csv
import json

import pytest

from clairdeville import construire, demo


@pytest.fixture
def dossier(tmp_path, monkeypatch):
    monkeypatch.setattr(demo, "BRUT", tmp_path / "raw")
    monkeypatch.setattr(construire, "BRUT", tmp_path / "raw")
    monkeypatch.setattr(construire, "SITE_DATA", tmp_path / "site")
    demo.fabriquer()
    return tmp_path


def modifier(dossier, annee, transformer):
    chemin = dossier / "raw" / f"communes_{annee}.csv"
    with chemin.open(encoding="utf-8", newline="") as f:
        lignes = list(csv.DictReader(f, delimiter=";"))
    champs = list(lignes[0])
    with chemin.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, champs, delimiter=";")
        w.writeheader()
        w.writerows(transformer(lignes))


def test_telechargement_tronque(dossier):
    (dossier / "raw" / "DEMO").unlink()
    with pytest.raises(construire.ControleEchoue, match="incomplet"):
        construire.construire()


def test_derniere_annee_partielle_ignoree(dossier):
    modifier(dossier, 2025, lambda t: [x for x in t if x["com_code"] < "98010"])
    meta = construire.construire()
    assert meta["annee"] == 2024 and meta["communes"] == 180


def test_comptes_desequilibres(dossier):
    def fausser(t):
        return [x | {"montant": "1"} if x["agregat"] == "Epargne brute" else x for x in t]
    modifier(dossier, 2025, fausser)
    with pytest.raises(construire.ControleEchoue, match="ecarts"):
        construire.construire()


def test_doublons_contradictoires(dossier):
    modifier(dossier, 2024, lambda t: t + [x | {"montant": "1"} for x in t[:660]])
    with pytest.raises(construire.ControleEchoue, match="doublons"):
        construire.construire()


def test_communes_fusionnees_additionnees(dossier):
    """Avant la fusion, une commune apparaît en deux morceaux : 40 % et 60 %."""
    def couper(t):
        sortie = []
        for x in t:
            if x["com_code"] != "98000":
                sortie.append(x)
                continue
            m, p = float(x["montant"]), int(x["ptot"])
            sortie.append(x | {"montant": str(m * .4), "ptot": str(int(p * .4))})
            sortie.append(x | {"montant": str(m * .6), "ptot": str(p - int(p * .4))})
        return sortie
    construire.construire()
    avant = json.loads((dossier / "site" / "98.json").read_text())["98000"]
    modifier(dossier, 2023, couper)
    meta = construire.construire()
    apres = json.loads((dossier / "site" / "98.json").read_text())["98000"]
    assert meta["controle"]["fusions"] == 1 and meta["controle"]["doublons"] == 0
    assert apres["fusion"] == 2023 and apres["series"] == avant["series"] and apres["points"] == avant["points"]


def test_agregat_renomme(dossier):
    for annee in demo.ANNEES:
        modifier(dossier, annee, lambda t: [x for x in t if x["agregat"] != "Encours de dette"])
    with pytest.raises(construire.ControleEchoue, match="Encours de dette"):
        construire.construire()


def test_centimes_conserves(dossier):
    def centimes(t):
        return [x | {"montant": "0.3"} if x["agregat"] == "Epargne nette" and x["com_code"] == "98000" else x
                for x in t]
    modifier(dossier, 2025, centimes)
    construire.construire()
    fiche = json.loads((dossier / "site" / "98.json").read_text())["98000"]
    assert fiche["series"]["en"][-1] == 0.3
