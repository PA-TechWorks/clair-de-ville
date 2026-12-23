-- Des lignes OFGL (une par commune, année et agrégat) à une ligne par commune et année.
-- Les deux repères entre accolades sont remplis par construire.py à partir de config.py.

CREATE OR REPLACE TABLE brut AS
SELECT DISTINCT
    CAST(left(exer, 4) AS INTEGER)                    AS annee,
    com_code                                          AS code,
    com_name                                          AS nom,
    dep_code                                          AS dep_code,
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

-- Une même commune ne doit avoir qu'un montant par année et par agrégat.
CREATE OR REPLACE TABLE doublons AS
SELECT code, annee, agregat, count(*) AS n
FROM brut GROUP BY ALL HAVING count(*) > 1;

CREATE OR REPLACE TABLE comptes AS
SELECT
    code, annee,
    any_value(nom) AS nom, any_value(dep_code) AS dep_code, any_value(dep_nom) AS dep_nom,
    any_value(epci) AS epci, any_value(tranche_pop) AS tranche_pop,
    any_value(tranche_rev) AS tranche_rev, any_value(rural) AS rural,
    any_value(montagne) AS montagne, any_value(touristique) AS touristique,
    any_value(pop) AS pop,
    {pivot}
FROM brut
WHERE (code, annee) NOT IN (SELECT (code, annee) FROM doublons)
GROUP BY code, annee;

-- Contrôle comptable : recettes - dépenses = épargne brute, à 1 euro près.
CREATE OR REPLACE TABLE ecarts AS
SELECT code, annee, rec - dep - eb AS ecart
FROM comptes WHERE abs(rec - dep - eb) > 1;
