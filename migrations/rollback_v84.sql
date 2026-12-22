-- rollback_v84.sql — [US-374] Oublie les cultures écartées et la proposition faite.
BEGIN;
DROP TABLE IF EXISTS clotures_ecartees;
ALTER TABLE potagers DROP COLUMN IF EXISTS cloture_proposee_le;
COMMIT;
