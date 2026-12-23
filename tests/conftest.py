import pytest

from clairdeville import config, construire, demo


@pytest.fixture(scope="session")
def site(tmp_path_factory):
    """Construit une fois le site de démonstration dans un dossier temporaire."""
    dossier = tmp_path_factory.mktemp("clair")
    for module in (config, demo, construire):
        for nom, valeur in {"BRUT": dossier / "raw", "SITE_DATA": dossier / "site"}.items():
            if hasattr(module, nom):
                setattr(module, nom, valeur)
    demo.fabriquer()
    construire.construire()
    return dossier / "site"
