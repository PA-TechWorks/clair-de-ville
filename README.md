# Clair de Ville

**Le vrai bilan de ta ville, en clair.** Les comptes des communes sont publics, mais il faut être comptable pour les lire. Ce site les traduit : une météo financière, trois phrases simples, et les calculs qui les justifient, pour 34 858 communes.

### [Ouvrir le site](https://pa-techworks.github.io/clair-de-ville/)

[![Épargne médiane des communes, par département](docs/carte.jpg)](https://pa-techworks.github.io/clair-de-ville/#/carte/taux)

## Ce que les données racontent

L'[analyse exploratoire](https://pa-techworks.github.io/clair-de-ville/#/analyse) pose huit questions à toutes les communes. Résultats du 25 décembre 2026 :

1. **L'épargne recule.** La commune du milieu gardait 21,6 % de ses recettes en 2020, et 18,4 % en 2025 : le plus bas niveau depuis 2018, début des données.
2. **La taille compte beaucoup.** La médiane est de 24,6 % sous 200 habitants, et de 13,3 % entre 10 000 et 49 999.
3. **Ville chère ne veut pas dire ville qui épargne.** À taille égale, le lien entre prix des logements et épargne est presque nul (corrélation de rang entre -0,02 et 0,05).
4. **La météo est une photo, pas une prévision.** 74 % des communes « en orage » en 2022 en sont sorties trois ans plus tard.

![Épargne médiane de 2018 à 2025](docs/evolution.jpg)

![Épargne selon la taille de la commune](docs/taille.jpg)

Un lien n'est pas une cause : ces chiffres décrivent les communes, ils n'expliquent pas leurs choix.

## Ce qu'on peut faire sur le site

- **Chercher sa commune** par nom, code postal ou position, et lire son verdict.
- **Explorer la carte** selon neuf critères, avec un filtre par taille, jusqu'à la commune.
- **Comparer deux communes**, ou une commune à ses 20 « villes jumelles ».
- **Simuler** un emprunt, une baisse de recettes ou une hausse de charges.
- **Comprendre les mots** : tout est expliqué comme le budget d'un foyer.

## Trois pièges trouvés dans les données

**Les 709 doublons qui n'en étaient pas.** Certaines communes avaient plusieurs montants pour la même année. En regardant quelques cas de près, la cause est apparue : ce sont des communes fusionnées, dont les anciens comptes restent séparés sous le nouveau code. Il fallait les additionner, pas les supprimer. Il ne reste que 2 lignes écartées.

**Le remboursement qui faisait baisser la note.** Une commune qui rembourse d'un coup un prêt relais semblait en difficulté, alors que sa dette fondait. Le [barème](METHODE.md) ne compte plus que la part courante des remboursements.

**La carte trompeuse.** Comparer les départements sans tenir compte de la taille favorise ceux qui ont beaucoup de villages. L'analyse montre donc l'écart brut et l'écart à taille égale.

## Comment ça marche

```
6 sources publiques → DuckDB (SQL) → contrôles → Python → JSON → site statique
```

| Dossier | Contenu |
| --- | --- |
| [`sql/`](sql/communes.sql) | Mise en forme, fusions et contrôle comptable |
| [`src/clairdeville/`](src/clairdeville) | Téléchargement, verdict, villes jumelles, analyse exploratoire |
| [`site/`](site) | Le site, sans framework ni bibliothèque |
| [`tests/`](tests) | 58 tests : seuils, cas limites, fichiers abîmés, égalité entre Python et JavaScript |
| [`METHODE.md`](METHODE.md) | Les choix, les seuils et les limites |

**Rien n'est publié si les comptes ne s'équilibrent pas** (recettes − dépenses = épargne, à 1 € près), si le fichier est tronqué ou si plus de 1 % des lignes sont anormales.

### Essayer chez soi

Il faut [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run clair demo         # communes fictives ; « telecharger » pour les vrais comptes
uv run clair construire   # contrôles, calculs et fichiers du site
uv run clair servir       # http://localhost:8000
```

### Les sources

| Source | Producteur | Rôle |
| --- | --- | --- |
| [Comptes des communes](https://www.data.gouv.fr/datasets/comptes-des-communes-2018-2025) | OFGL | Indispensable : tous les calculs |
| [Comptes des intercommunalités](https://www.data.gouv.fr/datasets/comptes-consolides-des-groupements-a-fiscalite-propre-2012-2020) | OFGL | Épargne et dette de l'intercommunalité |
| [Fiscalité locale des particuliers](https://www.data.gouv.fr/datasets/fiscalite-locale-des-particuliers) | DGFiP | Taux de taxe foncière |
| [Statistiques DVF](https://www.data.gouv.fr/datasets/statistiques-dvf) | data.gouv.fr | Prix des logements |
| [Commande publique (DECP)](https://www.data.gouv.fr/datasets/608c055b35eb4e6ee20eb325) | Colin Maudry | Derniers marchés |
| [API Découpage administratif](https://geo.api.gouv.fr/decoupage-administratif) | Etalab | Codes postaux, superficie, géolocalisation |

Aucune clé n'est nécessaire. Si une source facultative tombe en panne, le site se publie sans elle et le signale.

### Publier

Dans **Settings > Pages**, choisir **GitHub Actions**, puis lancer **Actions > Publier le site**. La mise à jour est ensuite mensuelle. GitHub la suspend après 60 jours sans activité : il suffit de la réactiver dans l'onglet Actions.

## Comment ce projet a été fait

Le code a été écrit avec Claude, une IA d'Anthropic, et l'historique des commits le montre.

## À faire

- [x] Première publication avec les données réelles
- [ ] [Contrôle de 10 communes par leur balance comptable](docs/controle-balances.md)
- [ ] Relecture à la main de 20 verdicts
- [ ] Test de lecture avec cinq personnes

## Licences

Code sous licence MIT. Données de l'OFGL et fonds de carte de l'IGN (via [france-geojson](https://github.com/gregoiredavid/france-geojson)) sous Licence Ouverte. Police Bricolage Grotesque sous SIL OFL 1.1.
