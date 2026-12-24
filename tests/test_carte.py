import json

from clairdeville.carte import carte, dans_tranche


def commune(dep, pop, taux, ans=1.0, meteo="soleil"):
    ind = {"taux": taux, "ans": ans, "dette_hab": 1, "equip_hab": 1, "rigidite": .5, "evolution": 0}
    return {"dep_code": dep, "dep_nom": "Test", "pop": pop, "ind": ind, "meteo": meteo}


def test_mediane_et_part_de_soleil():
    groupe = [commune("01", 100, t) for t in (.1, .2, .3, .4)] + [commune("01", 100, .9, meteo="orage")]
    stats = carte(groupe)["departements"]["01"]["stats"]
    assert stats["toutes"]["taux"] == .3 and stats["toutes"]["soleil"] == .8
    assert stats["village"]["n"] == 5 and stats["grandes"] == {"n": 0}


def test_trop_peu_de_communes_pas_de_mediane():
    assert carte([commune("75", 2_000_000, .1)] * 4)["departements"]["75"]["stats"]["toutes"] == {"n": 4}


def test_sans_epargne_compte_comme_le_pire_delai():
    groupe = [commune("01", 100, .1, a) for a in (1, 2, None, None, None)]
    assert carte(groupe)["departements"]["01"]["stats"]["toutes"]["ans"] is None
    groupe = [commune("01", 100, .1, a) for a in (1, 2, 3, None, None)]
    assert carte(groupe)["departements"]["01"]["stats"]["toutes"]["ans"] == 3


def test_chaque_commune_dans_une_seule_tranche():
    for pop in (0, 499, 500, 3499, 3500, 9999, 10_000, 2_000_000):
        assert sum(dans_tranche(pop, t) for t in ("village", "bourg", "petite", "grandes")) == 1


def test_carte_du_site(site):
    c = json.loads((site / "carte.json").read_text())
    assert sum(d["stats"]["toutes"]["n"] for d in c["departements"].values()) == c["france"]["toutes"]["n"] == 179
