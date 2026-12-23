-- rollback_v83.sql — [US-376] Supprime les calendriers de variété puis les colonnes.
BEGIN;

DELETE FROM itineraire_cultural WHERE variete_normalisee <> '';

DROP INDEX IF EXISTS uq_itineraire_cultural_partage;
DROP INDEX IF EXISTS uq_itineraire_cultural_local;
ALTER TABLE itineraire_cultural DROP COLUMN IF EXISTS variete;
ALTER TABLE itineraire_cultural DROP COLUMN IF EXISTS variete_normalisee;

CREATE UNIQUE INDEX uq_itineraire_cultural_partage
    ON itineraire_cultural (culture_id, nom_normalise) WHERE potager_id IS NULL;
CREATE UNIQUE INDEX uq_itineraire_cultural_local
    ON itineraire_cultural (culture_id, nom_normalise, potager_id) WHERE potager_id IS NOT NULL;

COMMIT;
