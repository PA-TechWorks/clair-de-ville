"""Fabrique site/geo/ : un fond des départements et un fond des communes par département.

À relancer seulement si le découpage change. Il faut Node.js et git.
  Tracés : IGN Admin Express 2018, via github.com/gregoiredavid/france-geojson (Licence Ouverte)
  Fusions : @etalab/decoupage-administratif, d'après le Code officiel géographique de l'Insee

Usage : uv run python outils/fonds_de_carte.py DOSSIER_DE_TRAVAIL
"""

import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

SITE = Path(__file__).parents[1] / "site" / "geo"
TRAVAIL = Path(sys.argv[1]).resolve()
OUTRE_MER = ["971", "972", "973", "974", "976"]
PETITE_COURONNE = ["75", "92", "93", "94"]


def lancer(*commande):
    subprocess.run(commande, check=True, cwd=TRAVAIL)


def departement(code):
    return code[:3] if code.startswith("97") else code[:2]


def codes_actuels():
    """Ancien code -> code de la commune qui l'a absorbée."""
    communes = json.loads(
        (TRAVAIL / "node_modules/@etalab/decoupage-administratif/data/communes.json").read_text())
    actuels = {c["code"]: c["code"] for c in communes if c["type"] == "commune-actuelle"}
    for c in communes:
        if c["type"] in ("commune-deleguee", "commune-associee"):
            actuels.setdefault(c["code"], c["chefLieu"])
        for ancien in c.get("anciensCodes", []):
            actuels.setdefault(ancien, c["code"])
    return actuels


def anneaux(geometrie):
    if geometrie["type"] == "GeometryCollection":
        return [a for g in geometrie["geometries"] for a in anneaux(g)]
    polygones = [geometrie["coordinates"]] if geometrie["type"] == "Polygon" else geometrie["coordinates"]
    return [a for p in polygones for a in p]


def cadre(formes):
    points = [p for f in formes for a in f for p in a]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def trace(forme, x0, y1, echelle, dx=0, dy=0):
    """Un chemin SVG en coordonnées entières relatives, bien plus court que du GeoJSON."""
    sortie = []
    for anneau in forme:
        points = []
        for x, y in anneau:
            p = (round((x - x0) * echelle + dx), round((y1 - y) * echelle + dy))
            if not points or p != points[-1]:
                points.append(p)
        if len(points) < 4:
            continue
        (px, py), morceaux = points[0], []
        for x, y in points[1:-1]:
            morceaux.append(f"{x - px} {y - py}")
            px, py = x, y
        sortie.append(f"M{points[0][0]} {points[0][1]}l{' '.join(morceaux)}z".replace(" -", "-"))
    return "".join(sortie)


def placer(formes, largeur, hauteur, dx=0, dy=0):
    x0, y0, x1, y1 = cadre(formes.values())
    echelle = min(largeur / (x1 - x0), hauteur / (y1 - y0))
    return ({k: trace(f, x0, y1, echelle, dx, dy) for k, f in formes.items()},
            [round((x1 - x0) * echelle), round((y1 - y0) * echelle)])


def ecrire(nom, contenu):
    (SITE / f"{nom}.json").write_text(json.dumps(contenu, separators=(",", ":")), encoding="utf-8")


def projeter(source, sortie, filtre, projection, simplification, champ):
    lancer("npx", "mapshaper", source, "-filter", filtre, "-dissolve", champ, "-proj", projection,
           "-simplify", simplification, "keep-shapes", "-o", sortie, "format=geojson", "force")
    contenu = json.loads((TRAVAIL / sortie).read_text())
    return {f["properties"][champ]: anneaux(f["geometry"]) for f in contenu["features"] if f["geometry"]}


def main():
    TRAVAIL.mkdir(parents=True, exist_ok=True)
    SITE.mkdir(parents=True, exist_ok=True)
    if not (TRAVAIL / "ign").exists():
        lancer("git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse",
               "https://github.com/gregoiredavid/france-geojson", "ign")
    (TRAVAIL / "package.json").write_text("{}")
    lancer("npm", "install", "--silent", "--no-save", "mapshaper", "@etalab/decoupage-administratif")

    actuels = codes_actuels()
    geo = json.loads((TRAVAIL / "ign" / "communes-avec-outre-mer.geojson").read_text())
    for f in geo["features"]:
        code = f["properties"]["code"]
        nouveau = actuels.get(code, code)
        f["properties"] = {"code": nouveau, "dep": departement(nouveau)}
    (TRAVAIL / "communes.geojson").write_text(json.dumps(geo))

    metropole, ailleurs = "!/^97/.test(dep)", "/^97/.test(dep)"
    communes = projeter("communes.geojson", "c1.json", metropole, "EPSG:2154", "interval=120", "code")
    communes |= projeter("communes.geojson", "c2.json", ailleurs, "webmercator", "interval=120", "code")
    par_dep = defaultdict(dict)
    for code, forme in communes.items():
        par_dep[departement(code)][code] = forme
    for dep, formes in par_dep.items():
        chemins, taille = placer(formes, 1600, 1600)
        ecrire(dep, {"taille": taille, "traces": chemins})

    deps = projeter("communes.geojson", "d1.json", metropole, "EPSG:2154", "interval=900", "dep")
    chemins, (largeur, hauteur) = placer(deps, 1000, 1000, 120)
    # Encarts : la petite couronne agrandie en haut à droite, l'outre-mer à gauche.
    fins = projeter("communes.geojson", "d3.json", f"{PETITE_COURONNE}.includes(dep)", "EPSG:2154",
                    "interval=120", "dep")
    zoom, taille_zoom = placer(fins, 150, 150, largeur + 40, 20)
    encarts = [{"nom": "Paris et petite couronne", "x": largeur + 40, "y": 20, "taille": taille_zoom,
                "traces": zoom}]
    loin = projeter("communes.geojson", "d2.json", ailleurs, "webmercator", "interval=900", "dep")
    for i, dep in enumerate(OUTRE_MER):
        y = 40 + i * 185
        formes, taille = placer({dep: loin[dep]}, 105, 130, 0, y)
        encarts.append({"nom": dep, "x": 0, "y": y, "taille": taille, "traces": formes})
    ecrire("france", {"taille": [largeur + 200, hauteur], "traces": chemins, "encarts": encarts})

    connus = {c for c, a in actuels.items() if c == a}
    print(f"{len(communes)} communes tracées, {len(connus - set(communes))} communes actuelles sans tracé")
    print(f"{sum(f.stat().st_size for f in SITE.glob('*.json')) / 1e6:.1f} Mo")


if __name__ == "__main__":
    main()
