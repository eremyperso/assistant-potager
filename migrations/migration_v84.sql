-- =============================================================================
-- migration_v84.sql — [US-374] Clôture de saison assistée
-- `potagers.cloture_proposee_le` : la clôture a été proposée une fois (D8).
-- `clotures_ecartees` : « encore en place », jusqu'à un geste plus récent (CA3).
-- Idempotente.
-- =============================================================================
BEGIN;

ALTER TABLE potagers ADD COLUMN IF NOT EXISTS cloture_proposee_le TIMESTAMP;

CREATE TABLE IF NOT EXISTS clotures_ecartees (
    id                SERIAL PRIMARY KEY,
    potager_id        INTEGER NOT NULL REFERENCES potagers(id) ON DELETE CASCADE,
    culture_saison_id VARCHAR(40) NOT NULL,
    dernier_geste     DATE NOT NULL,
    ecartee_le        TIMESTAMP NOT NULL DEFAULT now(),
    CONSTRAINT uq_clotures_ecartees_culture UNIQUE (potager_id, culture_saison_id)
);

ALTER TABLE clotures_ecartees ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_clotures_ecartees ON clotures_ecartees;
CREATE POLICY tenant_isolation_clotures_ecartees ON clotures_ecartees
    USING      (potager_id = current_setting('app.potager_id')::int)
    WITH CHECK (potager_id = current_setting('app.potager_id')::int);

COMMIT;
