-- rollback_v84.sql — [US-374] Oublie les cultures écartées et la proposition faite.
BEGIN;
ALTER TABLE potagers DROP COLUMN IF EXISTS cloture_proposee_le;
COMMIT;
