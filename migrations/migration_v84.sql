-- =============================================================================
-- migration_v84.sql — [US-374] Clôture de saison assistée
-- `potagers.cloture_proposee_le` : la clôture a été proposée une fois (D8).
-- Idempotente.
-- =============================================================================
BEGIN;

ALTER TABLE potagers ADD COLUMN IF NOT EXISTS cloture_proposee_le TIMESTAMP;

COMMIT;
