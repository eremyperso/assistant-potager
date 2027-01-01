-- ═════════════════════════════════════════════════════════════════════════════
-- migration_v82.sql — Les valeurs Wind River passent sous l'origine « redaction_interne »
-- ═════════════════════════════════════════════════════════════════════════════
-- Le référentiel des cultures tient désormais en un seul fichier de rédaction interne
-- (data/referentiel/cultures_redaction_interne.json). L'import n'écrase qu'une valeur de
-- SA PROPRE origine : sans ce transfert, les valeurs déjà posées sous « wind_river_greens »
-- resteraient figées et ne suivraient plus le fichier.
-- Ne touche ni aux valeurs saisies au bot (saisie_manuelle) ni aux calendriers de potager.
-- La ligne « wind_river_greens » de referentiel_source est conservée. Idempotent.
-- ═════════════════════════════════════════════════════════════════════════════

BEGIN;

UPDATE itineraire_cultural SET source_id = (SELECT id FROM referentiel_source WHERE code = 'redaction_interne')
 WHERE source_id = (SELECT id FROM referentiel_source WHERE code = 'wind_river_greens');
UPDATE fenetre_culturale SET source_id = (SELECT id FROM referentiel_source WHERE code = 'redaction_interne')
 WHERE source_id = (SELECT id FROM referentiel_source WHERE code = 'wind_river_greens');
UPDATE duree_culturale SET source_id = (SELECT id FROM referentiel_source WHERE code = 'redaction_interne')
 WHERE source_id = (SELECT id FROM referentiel_source WHERE code = 'wind_river_greens');
UPDATE association_culture SET source_id = (SELECT id FROM referentiel_source WHERE code = 'redaction_interne')
 WHERE source_id = (SELECT id FROM referentiel_source WHERE code = 'wind_river_greens');

UPDATE culture_config SET exposition_source_id = (SELECT id FROM referentiel_source WHERE code = 'redaction_interne')
 WHERE exposition_source_id = (SELECT id FROM referentiel_source WHERE code = 'wind_river_greens');
UPDATE culture_config SET besoin_eau_source_id = (SELECT id FROM referentiel_source WHERE code = 'redaction_interne')
 WHERE besoin_eau_source_id = (SELECT id FROM referentiel_source WHERE code = 'wind_river_greens');
UPDATE culture_config SET profondeur_semis_source_id = (SELECT id FROM referentiel_source WHERE code = 'redaction_interne')
 WHERE profondeur_semis_source_id = (SELECT id FROM referentiel_source WHERE code = 'wind_river_greens');
UPDATE culture_config SET rusticite_min_source_id = (SELECT id FROM referentiel_source WHERE code = 'redaction_interne')
 WHERE rusticite_min_source_id = (SELECT id FROM referentiel_source WHERE code = 'wind_river_greens');

COMMIT;

-- Vérification : doit renvoyer 0 partout.
SELECT (SELECT COUNT(*) FROM fenetre_culturale   WHERE source_id = s.id) AS fenetres,
       (SELECT COUNT(*) FROM duree_culturale     WHERE source_id = s.id) AS durees,
       (SELECT COUNT(*) FROM association_culture WHERE source_id = s.id) AS associations
FROM referentiel_source s WHERE s.code = 'wind_river_greens';
