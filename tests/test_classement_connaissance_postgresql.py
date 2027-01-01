"""
tests/test_classement_connaissance_postgresql.py
[US-098 / CA4] Le classement de la recherche de savoir sous PostgreSQL

Défaut corrigé le 25/12/2026 : `ts_rank_cd` décidait de l'ordre. Sur une requête
en OU il compte chaque répétition à plein, et la section qui répète un mot de la
question battait celle qui les porte tous. Le repli SQLite n'a jamais eu ce
défaut : les tests ordinaires ne pouvaient pas le voir.

Deux niveaux :

- la REQUÊTE émise, vérifiée sans base (toujours joué) ;
- le COMPORTEMENT, sur un vrai PostgreSQL migré (sauté sans base) :

    $env:CONNAISSANCE_TEST_DATABASE_URL = "postgresql://…/potager_test"

  Rien n'est validé en base : la transaction est annulée à la fin.
"""
import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Query, sessionmaker

from app.services import connaissance
from app.services.context import TenantContext

URL_POSTGRESQL = os.environ.get("CONNAISSANCE_TEST_DATABASE_URL")
CTX = TenantContext(user_id=1, potager_id=1, role="owner")
SOURCE = "Source fictive du test de classement"


def test_us098_ca4_l_ordre_vient_de_ts_rank_et_le_score_reste_ts_rank_cd(monkeypatch):
    """CA4, CA7 — l'ordre ne dépend plus des répétitions, l'échelle du seuil ne bouge pas."""
    emises = []

    def _capturer(requete):
        emises.append(str(requete.statement.compile(dialect=postgresql.dialect())))
        return []

    monkeypatch.setattr(Query, "all", _capturer)
    # Le moteur n'ouvre aucune connexion : seul son dialecte est lu.
    db = sessionmaker(bind=create_engine("postgresql://personne@hote.invalid/aucune"))()
    connaissance._classer_postgresql(db, CTX, "où ranger mon arrosoir ?", None, None, 3)

    selection, ordre = emises[0].split("ORDER BY")
    assert "ts_rank_cd(" in selection and "AS rang" in selection
    assert "ts_rank(" not in selection
    assert ordre.strip().startswith("ts_rank(")
    assert "knowledge_chunks.id" in ordre, "à égalité, l'ordre doit rester stable"


@pytest.fixture
def base_postgresql():
    if not URL_POSTGRESQL:
        pytest.skip("CONNAISSANCE_TEST_DATABASE_URL non défini — comportement PostgreSQL non vérifié")
    moteur = create_engine(URL_POSTGRESQL)
    if not (moteur.url.database or "").endswith("_test"):
        pytest.fail("Base refusée : son nom doit finir par « _test »")
    db = sessionmaker(bind=moteur)()
    try:
        yield db
    finally:
        db.rollback()
        db.close()
        moteur.dispose()


def _classer(db, question, sections):
    """Écrit les sections sans valider, puis rend les références dans l'ordre servi."""
    document, _ = connaissance.enregistrer_document(
        db, reference="test/classement.md", titre="Ranger son matériel",
        famille=connaissance.FAMILLE_DOC_APP, source=SOURCE,
        niveau_confiance=connaissance.NIVEAU_VERIFIE, empreinte="classement",
    )
    connaissance.remplacer_fragments(db, document, [
        connaissance.FragmentAIngerer(
            reference=reference, ordre=ordre, intitule=intitule, contenu=contenu,
            culture_id=None, type=None)
        for ordre, (reference, intitule, contenu) in enumerate(sections)
    ])
    db.flush()
    return connaissance._classer_postgresql(
        db, CTX, question, None, None, 3, sources=frozenset({SOURCE}))


def test_us098_ca4_postgresql_la_repetition_ne_bat_pas_la_couverture(base_postgresql):
    """CA4 — la section qui porte tous les mots passe devant celle qui en répète un seul."""
    lignes = _classer(base_postgresql, "comment nettoyer un arrosoir ?", [
        ("repete", "L'arrosoir", "Un arrosoir vert, un arrosoir gris. " * 12),
        ("repond", "Nettoyer un arrosoir", "Rince-le à l'eau claire puis laisse-le sécher."),
    ])
    assert [fragment.reference for fragment, _, _ in lignes] == ["repond", "repete"]
    # Le score rendu garde l'ancienne échelle : la répétition y pèse toujours.
    scores = [score for _, _, score in lignes]
    assert all(0.0 < score < 1.0 for score in scores)
    assert scores[1] > scores[0]


def test_us098_ca4_postgresql_l_egalite_se_departage_par_l_ordre_d_ecriture(base_postgresql):
    """CA4 — deux sections de même pertinence sortent toujours dans le même ordre."""
    lignes = _classer(base_postgresql, "où est la brouette ?", [
        ("premiere", "La brouette", "Elle dort sous l'abri."),
        ("seconde", "La brouette", "Elle dort sous l'abri."),
    ])
    assert [fragment.reference for fragment, _, _ in lignes] == ["premiere", "seconde"]
