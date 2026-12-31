-- rollback_v85.sql — [US-394] Oublie les propositions de la fiche `noter`, les motifs et les dons
-- (les gestes écrits restent ; un don redevient indiscernable d'une vente).
BEGIN;
DROP TABLE IF EXISTS operations_proposees;
DELETE FROM propositions WHERE nature = 'operations';
ALTER TABLE propositions DROP CONSTRAINT IF EXISTS ck_propositions_nature;
ALTER TABLE propositions
    ADD CONSTRAINT ck_propositions_nature
    CHECK (nature IN ('geste', 'commande', 'plan'));
ALTER TABLE evenements DROP COLUMN IF EXISTS motif;
ALTER TABLE evenements DROP COLUMN IF EXISTS destinataire;
ALTER TABLE evenements DROP COLUMN IF EXISTS est_don;
COMMIT;
