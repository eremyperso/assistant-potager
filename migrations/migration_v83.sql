-- =============================================================================
-- migration_v83.sql — [US-376] Calendrier cultural propre à une variété
-- Une variété vide = calendrier de la culture (tout l'existant, inchangé).
-- Idempotente.
-- =============================================================================
BEGIN;

ALTER TABLE itineraire_cultural ADD COLUMN IF NOT EXISTS variete            VARCHAR NOT NULL DEFAULT '';
ALTER TABLE itineraire_cultural ADD COLUMN IF NOT EXISTS variete_normalisee VARCHAR NOT NULL DEFAULT '';

DROP INDEX IF EXISTS uq_itineraire_cultural_partage;
CREATE UNIQUE INDEX uq_itineraire_cultural_partage
    ON itineraire_cultural (culture_id, variete_normalisee, nom_normalise)
    WHERE potager_id IS NULL;

DROP INDEX IF EXISTS uq_itineraire_cultural_local;
CREATE UNIQUE INDEX uq_itineraire_cultural_local
    ON itineraire_cultural (culture_id, variete_normalisee, nom_normalise, potager_id)
    WHERE potager_id IS NOT NULL;

COMMIT;
