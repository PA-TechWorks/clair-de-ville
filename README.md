# Clair de Ville

**[Ouvrir le site](https://pa-techworks.github.io/clair-de-ville/)**

**Le vrai bilan de ta ville, en clair.** On tape le nom d'une commune : le site donne sa météo financière, trois phrases simples et les calculs qui la justifient.

![Fiche d'une commune fictive](docs/apercu.png)

*Capture réalisée avec des données fictives.*

## Ce que fait le projet

- **Un verdict lisible.** De « grand soleil » à « orage », selon un [barème public](METHODE.md).
- **Une comparaison juste.** Chaque commune est comparée à 20 villes jumelles, choisies sur leur profil et non sur leurs finances.
- **Une carte.** Sept critères, un filtre par taille de commune, et un zoom sur les communes de chaque département.
- **Un simulateur.** Nouvel emprunt, recettes en baisse, charges en hausse : la météo change en direct.
- **Des contrôles.** Si les comptes ne s'équilibrent pas, le site n'est pas publié.

## Essayer en deux minutes

Il faut [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run clair demo         # communes fictives
uv run clair construire   # contrôles, calculs et fichiers du site
uv run clair servir       # http://localhost:8000
```

Pour les vrais comptes, remplacer `demo` par `telecharger`.

## Comment ça marche

```
CSV de l'OFGL → DuckDB (SQL) → contrôles → Python (verdict, jumelles) → JSON → site statique
```

| Dossier | Contenu |
| --- | --- |
| `sql/` | Mise en forme et contrôle comptable |
| `src/clairdeville/` | Téléchargement, verdict, villes jumelles, export |
| `site/` | Le site, sans framework ni bibliothèque |
| `outils/` | Fabrication des fonds de carte, à lancer seulement si le découpage change |
| `tests/` | Seuils, cas limites, égalité entre Python et JavaScript |

## Publier

1. Dans **Settings > Pages**, choisir **GitHub Actions** comme source.
2. Dans **Actions > Publier le site**, lancer le workflow avec les données `reelles` ou `demo`.

Le site se met ensuite à jour chaque mois. GitHub suspend cette tâche après 60 jours sans activité sur le dépôt : il suffit alors de la réactiver dans l'onglet Actions.

## À faire

- [x] Première publication avec les données réelles
- [ ] [Contrôle de 10 communes par leur balance](docs/controle-balances.md)
- [ ] Test de lecture avec cinq personnes
- [ ] Comptes de l'intercommunalité

## Licences

Code sous licence MIT. Données de l'OFGL et fonds de carte de l'IGN (via [france-geojson](https://github.com/gregoiredavid/france-geojson)) sous Licence Ouverte. Police Bricolage Grotesque sous SIL OFL 1.1.
