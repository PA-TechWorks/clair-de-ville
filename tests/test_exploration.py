import json

import pytest

from clairdeville.exploration import (
    controle_du_bareme,
    departements,
    distribution,
    prix_a_taille_egale,
    spearman,
)


def commune(taux, pop=100, dep="01", prix=None, meteo="soleil"):
    return {"pop": pop, "dep_code": dep, "dep_nom": dep, "meteo": meteo, "annees": meteo,
            "ind": {"taux": taux, "prix": prix}}


def test_les_extremes_restent_comptes():
    d = distribution([-5.0, 3.0] + [.2] * 48)
    assert sum(d["effectifs"]) == 50 and d["effectifs"][0] == 1 and d["effectifs"][-1] == 1


def test_spearman_mesure_l_ordre_pas_la_forme():
    x = list(range(1, 41))
    assert spearman(x, [v**5 for v in x]) == pytest.approx(1)
    assert spearman(x, [-v for v in x]) == pytest.approx(-1)
    assert spearman(x[:10], x[:10]) is None  # trop peu de communes


def test_ajuster_a_la_taille_supprime_un_faux_ecart():
    # Les petites épargnent 30 %, les grandes 10 %. « 01 » n'a que des petites, « 02 » que des grandes.
    # Leur écart brut ne vient que de la taille : à taille égale, il disparaît.
    groupe = [commune(.3, 100, "01")] * 60 + [commune(.1, 5000, "02")] * 40
    r = {d["code"]: d for d in departements(groupe)}
    assert r["02"]["brut"] == pytest.approx(-.2)
    assert r["01"]["ajuste"] == r["02"]["ajuste"] == 0


def test_prix_range_du_moins_cher_au_plus_cher():
    ligne = prix_a_taille_egale([commune(i / 1000, prix=i) for i in range(200)])[0]
    assert ligne["medianes"] == sorted(ligne["medianes"]) and ligne["rho"] == 1


def test_controle_du_bareme_compte_les_passages():
    groupe = [commune(.2, meteo="soleil")] * 30 + [commune(.2, meteo="orage")] * 10
    t = controle_du_bareme(groupe, lambda *_: {"meteo": "soleil"}, 2025)
    assert t["lignes"] == [{"meteo": "soleil", "n": 40, "parts": [.25, 0, 0, .75]}] and t["stables"] == .75


def test_analyse_du_site(site):
    a = json.loads((site / "analyse.json").read_text())
    assert a["n"] == sum(a["distribution"]["effectifs"]) == 179
    assert a["test"]["avant"] == 2022 and [e["annee"] for e in a["evolution"]] == list(range(2018, 2026))
