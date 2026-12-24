import pytest

from clairdeville.verdict import meteo, nettes, phrases, points, signaux


@pytest.mark.parametrize("taux, attendu", [(.10, 2), (.0999, 1), (.08, 1), (.0799, 0), (-.05, 0), (None, 0)])
def test_seuils_epargne(taux, attendu):
    assert points({"taux": taux, "ans": 0, "positives": 3})[0] == attendu


@pytest.mark.parametrize("ans, attendu", [(0, 2), (9.99, 2), (10, 1), (12, 1), (12.01, 0), (None, 0)])
def test_seuils_dette(ans, attendu):
    assert points({"taux": .2, "ans": ans, "positives": 3})[1] == attendu


@pytest.mark.parametrize("p, attendu", [([2, 2, 2], "soleil"), ([2, 2, 1], "eclaircies"), ([2, 2, 0], "eclaircies"),
                                        ([1, 1, 1], "nuageux"), ([0, 2, 0], "nuageux"), ([0, 1, 0], "orage")])
def test_meteo(p, attendu):
    assert meteo(p) == attendu


def test_calcul_a_la_main():
    # 300 d'épargne pour 3 000 de recettes : 10 %. Dette de 500, épargne moyenne de 100 : 5 ans.
    s = signaux([1000] * 3, [90, 100, 110], [10, -5, 20], 500)
    assert s == {"taux": .10, "ans": 5.0, "positives": 2}


def test_sans_dette():
    s = signaux([1000] * 3, [100] * 3, [100] * 3, 0)
    assert s["ans"] == 0 and "pas de dette" in phrases(s)[1]


def test_epargne_negative():
    s = signaux([1000] * 3, [-50] * 3, [-60] * 3, 500)
    assert s["ans"] is None and meteo(points(s)) == "orage"
    assert "dépense 105" in phrases(s)[0] and "aucune épargne" in phrases(s)[1]


def test_sans_dette_mais_en_deficit_n_est_pas_rassurant():
    assert meteo(points(signaux([1000] * 3, [-50] * 3, [-50] * 3, 0))) == "orage"


def test_le_texte_ne_contredit_pas_le_seuil():
    s = signaux([1000] * 3, [99.7] * 3, [1] * 3, 0)
    assert points(s)[0] == 1 and "garde 9,97 " in phrases(s)[0]


def test_remboursement_exceptionnel_ne_penalise_pas():
    # 100 d'épargne, prêt relais de 400 remboursé sur une dette de 500 : on en compte 15 %, soit 75.
    assert nettes([100], [-300], [500]) == [25]


def test_remboursement_courant_inchange():
    assert nettes([100], [40], [500]) == [40]          # 60 remboursés, sous le plafond de 75
    assert nettes([100], [-300], [None]) == [-300]     # dette précédente inconnue : aucune correction
