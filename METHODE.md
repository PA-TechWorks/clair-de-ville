# Méthode

## Données

- **Source :** [comptes des communes 2018-2025](https://www.data.gouv.fr/datasets/comptes-des-communes-2018-2025), calculés par l'OFGL à partir des balances de la DGFiP. Licence Ouverte 2.0.
- **Périmètre :** budget principal seul. Les budgets annexes et l'intercommunalité ne sont pas comptés.

## Six indicateurs

| Indicateur | Calcul |
| --- | --- |
| Taux d'épargne brute | Épargne brute / recettes de fonctionnement, totaux sur 3 ans |
| Désendettement | Dette de la dernière année / épargne brute annuelle moyenne sur 3 ans |
| Épargne nette | Épargne brute − remboursements d'emprunts courants, hors gestion active de la dette |
| Équipement par habitant | Dépenses d'équipement / population, moyenne sur 5 ans au plus |
| Évolution de l'épargne | Taux d'épargne brute des 3 dernières années − celui des 3 précédentes, en points |
| Rigidité | (Personnel + charges financières) / recettes de fonctionnement, dernière année |

## La météo

| Signal | 2 points | 1 point | 0 point |
| --- | --- | --- | --- |
| Taux d'épargne brute | 10 % ou plus | De 8 % à moins de 10 % | Moins de 8 % |
| Désendettement | Moins de 10 ans, ou aucune dette | De 10 à 12 ans | Plus de 12 ans, ou épargne nulle ou négative, même sans dette |
| Épargne nette positive | 3 années sur 3 | 2 années sur 3 | 0 ou 1 année |

6 points : grand soleil. 4 ou 5 : éclaircies. 2 ou 3 : nuageux. 0 ou 1 : orage.

Les seuils s'inspirent de repères d'usage cités par la [Banque des Territoires](https://www.banquedesterritoires.fr/ratios-danalyse-financiere-quels-usages-pour-les-collectivites-locales). Ce ne sont pas des limites légales, et le barème est un choix de ce projet. À chaque construction, `meta.json` indique la part de communes qui changent de météo quand un seuil bouge d'un point ou d'un an.

### Les remboursements exceptionnels

Rembourser d'un coup un prêt relais fait plonger l'épargne nette, alors que la dette baisse. Pour ne pas pénaliser ce cas, le remboursement compté chaque année est plafonné à 15 % de la dette de l'année précédente. Ce taux correspond à une dette remboursée en un peu moins de sept ans. C'est un choix du projet. `meta.json` indique combien de communes changent de météo grâce à cette règle (`corrigees`), et chaque fiche concernée le signale.

## La carte

- **Par département :** la valeur affichée est la médiane des communes. Chaque commune compte autant, quelle que soit sa taille : le filtre par taille permet de comparer ce qui est comparable. En dessous de 5 communes, aucune valeur n'est affichée.
- **Par commune :** les couleurs reprennent les cinquièmes de toutes les communes de France. Elles se comparent donc d'un département à l'autre.
- **Fonds de carte :** IGN Admin Express 2018, mis à jour avec les fusions connues du Code officiel géographique. Une commune rétablie depuis peut manquer sur la carte. Elle reste dans la liste.

## Données de contexte

Elles n'entrent jamais dans la météo.

- **Prix des logements :** médiane des ventes de maisons et d'appartements, à partir de 10 ventes. L'Alsace, la Moselle et Mayotte ne sont pas dans la source.
- **Taxe foncière :** taux global appliqué dans la commune. Il réunit la commune, l'intercommunalité, les syndicats et les taxes annexes. Il ne dit donc pas qui l'a augmenté.
- **Intercommunalité :** comptes consolidés sur trois ans, budgets annexes compris. La commune est présentée sur son seul budget principal : les deux ne s'additionnent pas.
- **Marchés publics :** déclarés par les acheteurs, avec des oublis et des erreurs de montant possibles. Aucun total n'est donc affiché. Le nom des entreprises n'est pas repris.

## Analyse exploratoire

- **Médianes et quartiles**, car quelques communes ont des valeurs extrêmes. Elles sont regroupées aux bords des graphiques, jamais supprimées.
- **Évolution à périmètre constant :** les mêmes communes chaque année.
- **Corrélation de rang de Spearman**, qui mesure l'ordre et résiste aux extrêmes. L'épargne et le poids du personnel sont liés par construction.
- **À taille égale :** chaque commune est comparée à la médiane de sa tranche de population, puis on prend la médiane des écarts par département.
- **Test du barème :** la météo calculée sur 2020-2022 est confrontée à celle de 2023-2025, sans année commune.
- **Aucun chiffre** sur un groupe de moins de 30 communes, sauf par département (5 au moins).

## Villes jumelles

Ce sont les 20 communes les plus proches selon la population (en logarithme, avec le poids le plus fort), la tranche de revenu et les caractères rural, montagnard et touristique. Les finances n'entrent pas dans ce choix. Une alerte s'affiche si la jumelle médiane est deux fois plus petite ou plus grande.

## Contrôles avant publication

- Les agrégats indispensables existent dans le fichier.
- Recettes − dépenses = épargne brute, à 1 € près.
- Pour une commune issue d'une fusion, les comptes des anciennes communes sont additionnés, si leur population totale est proche de la population actuelle (entre 75 % et 133 %). Sinon, l'année est écartée et comptée comme anomalie.
- Au moins 30 000 communes sont analysables, sinon le fichier est jugé tronqué.
- Une année trop incomplète (moins de 90 % des communes) est ignorée.
- Au-delà de 1 % d'anomalies, la publication est bloquée.
- Une commune sans trois années complètes affiche « données absentes », jamais zéro.

## Limites

- Paris est à la fois une commune et un département : son verdict et sa comparaison sont à lire avec prudence.
- Les trois signaux dépendent tous de l'épargne : la note mesure surtout une capacité à dégager des marges.
- Une dette élevée peut financer un investissement utile : la météo ne juge pas les choix politiques.
- Une vente exceptionnelle peut encore peser, même sur trois ans.
- Une commune qui a confié ses services à l'intercommunalité se compare mal à une autre.
- Le simulateur rejoue le passé. Il ne prévoit pas l'avenir.
