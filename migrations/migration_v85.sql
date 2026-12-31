-- =============================================================================
-- migration_v85.sql — [US-394] La fiche `noter` : sort de chaque opération, don
-- * `propositions.nature` accepte `operations` ;
-- * `operations_proposees` : une ligne par opération, son sort et ce qu'elle a écrit ;
-- * `evenements.motif`, `destinataire`, `est_don` : la raison dite, et un don
--   distingué d'une vente. Le poids et les pieds d'une récolte gardent leurs deux
--   événements (US-402), sans colonne nouvelle.
-- Droits de app_user : couverts par les DEFAULT PRIVILEGES de migration_v18.
-- À exécuter avec le rôle propriétaire de la base. Idempotente.
-- =============================================================================
BEGIN;

ALTER TABLE evenements ADD COLUMN IF NOT EXISTS motif TEXT;
ALTER TABLE evenements ADD COLUMN IF NOT EXISTS destinataire VARCHAR(120);
ALTER TABLE evenements ADD COLUMN IF NOT EXISTS est_don BOOLEAN;

ALTER TABLE propositions DROP CONSTRAINT IF EXISTS ck_propositions_nature;
ALTER TABLE propositions
    ADD CONSTRAINT ck_propositions_nature
    CHECK (nature IN ('geste', 'commande', 'plan', 'operations'));

CREATE TABLE IF NOT EXISTS operations_proposees (
    id             SERIAL PRIMARY KEY,
    proposition_id INTEGER NOT NULL REFERENCES propositions(id) ON DELETE CASCADE,
    potager_id     INTEGER NOT NULL REFERENCES potagers(id),
    rang           INTEGER NOT NULL,
    type           VARCHAR(32) NOT NULL DEFAULT '',
    sort           VARCHAR(12) NOT NULL,
    etat           VARCHAR(12) NOT NULL DEFAULT 'en_attente',
    contenu        JSON NOT NULL,
    evenement_ids  TEXT,
    motif_echec    TEXT,
    ecrite_le      TIMESTAMP,
    CONSTRAINT ck_operations_proposees_sort CHECK (sort IN ('prete', 'a_preciser', 'impossible')),
    CONSTRAINT ck_operations_proposees_etat CHECK (etat IN ('en_attente', 'ecrite', 'echouee', 'abandonnee')),
    CONSTRAINT uq_operations_proposees_rang UNIQUE (proposition_id, rang)
);
CREATE INDEX IF NOT EXISTS ix_operations_proposees_proposition_id ON operations_proposees (proposition_id);
CREATE INDEX IF NOT EXISTS ix_operations_proposees_potager_id ON operations_proposees (potager_id);

-- RLS : la même policy que `propositions`.
ALTER TABLE operations_proposees ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_operations_proposees ON operations_proposees;
CREATE POLICY tenant_isolation_operations_proposees ON operations_proposees
    USING (
        current_setting('app.potager_id', true) IS NULL
        OR current_setting('app.potager_id', true) = ''
        OR potager_id = current_setting('app.potager_id', true)::int
    )
    WITH CHECK (potager_id = current_setting('app.potager_id', true)::int);

COMMIT;
