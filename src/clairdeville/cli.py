"""Commandes : clair demo | clair telecharger | clair construire | clair servir"""

import argparse
import functools
import http.server
import json
import sys


def main() -> None:
    analyseur = argparse.ArgumentParser(prog="clair", description="Clair de Ville")
    analyseur.add_argument("commande", choices=["demo", "telecharger", "construire", "servir"])
    commande = analyseur.parse_args().commande
    if commande == "demo":
        from .demo import fabriquer
        fabriquer()
    elif commande == "telecharger":
        from .telecharger import telecharger
        telecharger()
    elif commande == "construire":
        from .construire import ControleEchoue, construire
        try:
            print(json.dumps(construire(), ensure_ascii=False, indent=2))
        except ControleEchoue as e:
            sys.exit(f"Contrôle échoué : {e}")
    else:
        print("http://localhost:8000")
        gestionnaire = functools.partial(http.server.SimpleHTTPRequestHandler, directory="site")
        http.server.ThreadingHTTPServer(("127.0.0.1", 8000), gestionnaire).serve_forever()
