import json

import pytest

from clairdeville.config import AGREGATS
from clairdeville.construire import ControleEchoue, verifier
from clairdeville.telecharger import url


def fiches(site):
    return {k: v for f in ("98", "99") for k, v in json.loads((site / f"{f}.json").read_text()).items()}


def test_toutes_les_communes_sont_la(site):
    index = json.loads((site / "index.json").read_text())
    meta = json.loads((site / "meta.json").read_text())
    assert len(index) == len(fiches(site)) == 180 == meta["communes"] + meta["absentes"]
    assert meta["demo"] and sum(meta["repartition"].values()) == meta["communes"]


def test_cas_limites(site):
    f = fiches(site)
    assert f["98000"]["ind"]["ans"] == 0           # aucune dette
    assert f["99001"]["ind"]["ans"] is None        # épargne négative
    assert f["98002"] == {"nom": f["98002"]["nom"], "absente": True}  # comptes manquants, jamais zéro


def test_equilibre_comptable(site):
    for c in fiches(site).values():
        if "series" in c:
            s = c["series"]
            assert all(abs(r - d - e) <= 2 for r, d, e in zip(s["rec"], s["dep"], s["eb"]))


def test_une_commune_n_est_pas_sa_jumelle(site):
    for code, c in fiches(site).items():
        if "jumelles" in c:
            codes = [j[0] for j in c["jumelles"]]
            assert code not in codes and len(set(codes)) == 20


def test_publication_bloquee_si_trop_d_anomalies():
    verifier({"lignes": 1000, "doublons": 5, "ecarts": 0})
    with pytest.raises(ControleEchoue):
        verifier({"lignes": 1000, "doublons": 0, "ecarts": 20})


def test_url_demande_tous_les_agregats():
    from urllib.parse import unquote_plus
    adresse = unquote_plus(url(2025))
    assert all(nom in adresse for nom in AGREGATS.values()) and "Budget principal" in adresse
