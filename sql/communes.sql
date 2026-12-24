-- Des lignes OFGL (une par commune, année et agrégat) à une ligne par commune et année.
-- Les deux repères entre accolades sont remplis par construire.py à partir de config.py.

CREATE OR REPLACE TABLE brut AS
SELECT DISTINCT
    CAST(left(exer, 4) AS INTEGER)                    AS annee,
    com_code                                          AS code,
    com_name                                          AS nom,
    -- Le département se déduit du code Insee : même notation que les fonds de carte (2A, 971).
    CASE WHEN com_code LIKE '97%' THEN left(com_code, 3) ELSE left(com_code, 2) END AS dep_code,
    dep_name                                          AS dep_nom,
    epci_name                                         AS epci,
    TRY_CAST(regexp_extract(tranche_population, '\d+') AS INTEGER) AS tranche_pop,
    TRY_CAST(regexp_extract(tranche_revenu_imposable_par_habitant, '\d+') AS INTEGER) AS tranche_rev,
    CAST(lower(rural) = 'oui' AS INTEGER)             AS rural,
    CAST(lower(montagne) = 'oui' AS INTEGER)          AS montagne,
    CAST(lower(touristique) = 'oui' AS INTEGER)       AS touristique,
    replace(agregat, '’', '''')                       AS agregat,
    TRY_CAST(montant AS DOUBLE)                       AS montant,
    TRY_CAST(ptot AS INTEGER)                         AS pop
FROM read_csv({fichiers}, delim = ';', header = true, all_varchar = true, union_by_name = true)
WHERE type_de_budget = 'Budget principal';

-- Après une fusion, l'OFGL garde les anciens comptes séparés sous le code de la commune nouvelle :
-- on les additionne pour retrouver le même territoire d'une année à l'autre.
CREATE OR REPLACE TABLE sommes AS
SELECT
    code, annee,
    any_value(nom) AS nom, any_value(dep_code) AS dep_code, any_value(dep_nom) AS dep_nom,
    any_value(epci) AS epci, any_value(tranche_pop) AS tranche_pop,
    any_value(tranche_rev) AS tranche_rev, any_value(rural) AS rural,
    any_value(montagne) AS montagne, any_value(touristique) AS touristique,
    CAST(sum(pop) FILTER (agregat = 'Recettes de fonctionnement') AS INTEGER) AS pop,
    count(*) FILTER (agregat = 'Recettes de fonctionnement') AS morceaux,
    {pivot}
FROM brut
GROUP BY code, annee;

-- Une vraie fusion redonne à peu près la population actuelle. Sinon, c'est un doublon : on l'écarte.
CREATE OR REPLACE TABLE doublons AS
SELECT s.code, s.annee
FROM sommes s
JOIN (SELECT code, arg_max(pop, annee) FILTER (morceaux = 1) AS reference FROM sommes GROUP BY code) r
    USING (code)
WHERE s.morceaux > 1
  AND (r.reference IS NULL OR s.pop IS NULL OR s.pop NOT BETWEEN 0.75 * r.reference AND 1.33 * r.reference);

CREATE OR REPLACE TABLE comptes AS
SELECT * FROM sommes WHERE (code, annee) NOT IN (SELECT (code, annee) FROM doublons);

-- Contrôle comptable : recettes - dépenses = épargne brute, à 1 euro près.
CREATE OR REPLACE TABLE ecarts AS
SELECT code, annee, rec - dep - eb AS ecart
FROM comptes WHERE abs(rec - dep - eb) > 1;
