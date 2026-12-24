import json

from clairdeville import construire, demo
from clairdeville.complements import SOURCES, lire_interco, lire_marches, lire_prix, lire_taxe


def ecrire(chemin, texte):
    chemin.write_text(texte, encoding="utf-8")
    return chemin


def test_prix_ignore_les_communes_avec_peu_de_ventes(tmp_path):
    f = ecrire(tmp_path / "p.csv", "code_geo,echelle_geo,nb_ventes_whole_apt_maison,med_prix_m2_whole_apt_maison\n"
               "01001,commune,50,2000\n01002,commune,3,9000\n01,departement,900,2100\n")
    assert lire_prix(f) == {"01001": 2000}


def test_taxe_garde_la_derniere_annee_et_convertit(tmp_path):
    f = ecrire(tmp_path / "t.csv", "exercice;insee_com;taux_global_tfb\n2024;01001;40\n2025;01001;42,5\n")
    assert lire_taxe(f) == {"01001": (0.425, 2025)}


def test_interco_sur_trois_ans(tmp_path):
    lignes = ["exer;siren;epci_name;agregat;montant;ptot"]
    for a in (2023, 2024, 2025):
        lignes += [f"{a};200;Interco;Recettes de fonctionnement;1000;50",
                   f"{a};200;Interco;Epargne brute;100;50", f"{a};200;Interco;Encours de dette;500;50"]
    r = lire_interco(ecrire(tmp_path / "i.csv", "\n".join(lignes)))["200"]
    assert (r["taux"], r["ans"], r["dette_hab"]) == (.1, 5, 10)


def test_marches_un_marche_a_plusieurs_titulaires_compte_une_fois(tmp_path):
    import duckdb
    f = tmp_path / "d.parquet"
    duckdb.connect().execute(f"""COPY (
        SELECT 'a' AS uid, '21010001000011' AS acheteur_id, 'École' AS objet, 50000.0 AS montant,
               current_date - 10 AS "dateNotification", true AS "donneesActuelles" FROM range(3)
        UNION ALL SELECT 'b', '21010001000011', 'Ancien', 1.0, current_date - 3000, true
    ) TO '{f}' (FORMAT parquet)""")
    r = lire_marches(f)["210100010"]
    assert r["n"] == 1 and r["derniers"][0][1:] == ["École", 50000]


def test_une_source_cassee_ne_bloque_pas(tmp_path, monkeypatch):
    for module in (demo, construire):
        monkeypatch.setattr(module, "BRUT", tmp_path / "raw")
    monkeypatch.setattr(construire, "SITE_DATA", tmp_path / "site")
    demo.fabriquer()
    dossier = tmp_path / "raw" / "complements"
    ecrire(dossier / "taxe.csv", "autre;colonne\n1;2\n")
    (dossier / "decp.parquet").write_bytes(b"pas un parquet")
    (dossier / "geo.json").unlink()
    meta = construire.construire()
    etat = {s["cle"]: s["ok"] for s in meta["sources"]}
    assert etat == {"geo": False, "prix": True, "taxe": False, "interco": True, "marches": False}
    assert meta["communes"] == 179


def test_les_complements_arrivent_dans_les_fiches(site):
    meta = json.loads((site / "meta.json").read_text())
    assert len(meta["sources"]) == len(SOURCES) and all(s["ok"] for s in meta["sources"])
    fiches = [c for f in ("98", "99") for c in json.loads((site / f"{f}.json").read_text()).values() if "ind" in c]
    assert all(c["plus"]["interco"]["nom"].startswith("Communauté fictive") for c in fiches)
    assert any(c["plus"]["marches"] for c in fiches) and all(.1 < c["ind"]["tfb"] < .9 for c in fiches)
    assert len(json.loads((site / "index.json").read_text())[0]) == 5


def test_guillemets_apparus_tard_dans_le_fichier(tmp_path):
    """Le vrai fichier DVF n'a de guillemets qu'après 90 000 lignes : il faut les annoncer au lecteur."""
    entete = "code_geo,libelle_geo,echelle_geo,nb_ventes_whole_apt_maison,med_prix_m2_whole_apt_maison\n"
    corps = "".join(f"s{i},Section,section,1,1\n" for i in range(60_000))
    f = ecrire(tmp_path / "p.csv", entete + corps + '01001,"Bourg, le Grand",commune,50,2000\n')
    assert lire_prix(f) == {"01001": 2000}
