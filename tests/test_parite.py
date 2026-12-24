"""Le site (JavaScript) et le pipeline (Python) doivent donner exactement la même note."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = """
import { simuler, points, meteo } from "%s";
import { readFileSync } from "node:fs";
const { fiches, seuils } = JSON.parse(readFileSync(0));
console.log(JSON.stringify(fiches.map((f) => { const p = points(simuler(f, seuils, {}), seuils); return [p, meteo(p)]; })));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js absent")
def test_meme_verdict(site):
    seuils = json.loads((site / "meta.json").read_text())["seuils"]
    fiches = [c for f in ("98", "99") for c in json.loads((site / f"{f}.json").read_text()).values() if "series" in c]
    module = (Path(__file__).parents[1] / "site" / "verdict.js").as_uri()
    sortie = subprocess.run(["node", "--input-type=module", "-e", SCRIPT % module], capture_output=True, text=True,
                            check=True, input=json.dumps({"fiches": fiches, "seuils": seuils})).stdout
    assert json.loads(sortie) == [[c["points"], c["meteo"]] for c in fiches]


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js absent")
def test_simulateur_calcule_a_la_main():
    """Emprunt de 1 000 (100 % des recettes), recettes -5 %, charges +2 %."""
    module = (Path(__file__).parents[1] / "site" / "verdict.js").as_uri()
    seuils = {"remb_courant": 0.15}
    series = {"rec": [1000] * 3, "dep": [800] * 3, "eb": [200] * 3, "en": [150] * 3, "det": [500] * 3}
    commune = {"series": series, "annees": [2023, 2024, 2025]}
    script = f"""import {{ simuler }} from "{module}";
    console.log(JSON.stringify(simuler({json.dumps(commune)}, {json.dumps(seuils)}, {{ emprunt: 1, recettes: 0.05, charges: 0.02 }})));"""
    r = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True,
                                  check=True).stdout)
    # Épargne : 200 - 50 - 16 - 35 d'intérêts = 99. Nette : 99 - 50 - 50 de capital = -1.
    assert r["taux"] == pytest.approx(99 / 950)
    assert r["ans"] == pytest.approx(1500 / 99)
    assert r["positives"] == 0
