"""
tests/test_us377_vivace_bilan.py — [US-377] Les vivaces ont un statut propre dans le bilan de saison
-----------------------------------------------------------------------------------------------
La mention « vivace » du référentiel (`durees.recolte`) donne le statut `vivace` : jamais « à clore »,
« terminée » dès qu'une fin est notée ; les annuelles gardent les seuils D7 (30 j / 60 j).
"""
import json
from datetime import date, datetime
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.services import auth as svc_auth
from app.services import bilan_saison as svc_bilan
from app.services import potagers as svc_potagers
from app.services.context import TenantContext
from database.db import Base
from database.models import (
    CultureConfig, DureeCulturale, Evenement, ItineraireCultural, ReferentielSource,
)
from utils.parcelles import create_parcelle

LU_LE = date(2026, 12, 18)
REFERENTIEL = Path(__file__).resolve().parent.parent / "data" / "referentiel" / "cultures_redaction_interne.json"


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine)()
    source = ReferentielSource(code="test", libelle="test", licence="CC0", attribution="test",
                               partageable=True, importee=True)
    session.add(source)
    session.flush()
    for nom, organe, mention in (
        ("ciboulette", "végétatif", "vivace"),
        ("laitue", "végétatif", None),
    ):
        fiche = CultureConfig(nom=nom, type_organe_recolte=organe, potager_id=None)
        session.add(fiche)
        session.flush()
        it = ItineraireCultural(culture_id=fiche.id, nom="standard", nom_normalise="standard",
                                variete="", variete_normalisee="", potager_id=None, source_id=source.id)
        session.add(it)
        session.flush()
        if mention:
            session.add(DureeCulturale(itineraire_id=it.id, etape="recolte", mention=mention,
                                       potager_id=None, source_id=source.id))
    session.commit()
    yield session
    session.close()
    engine.dispose()


def _potager(db):
    user = svc_auth.inscrire_utilisateur(db, "jardinier@example.com", "motdepasse123")
    potager = svc_potagers.creer_potager(db, user.id, "Potager de test")
    return TenantContext(user_id=user.id, potager_id=potager.id, role="owner")


def _geste(db, ctx, action, jour, culture, parcelle, **champs):
    if action in ("plantation", "fin_culture", "perte"):
        champs.setdefault("unite", "plants")
    db.add(Evenement(
        potager_id=ctx.potager_id, type_action=action, culture=culture, parcelle_id=parcelle.id,
        date=datetime.combine(jour, datetime.min.time()).replace(hour=9), **champs,
    ))
    db.commit()


def _ciboulette(db, ctx, parcelle):
    _geste(db, ctx, "plantation", date(2024, 4, 10), "ciboulette", parcelle, quantite=5)
    _geste(db, ctx, "recolte", date(2025, 9, 10), "ciboulette", parcelle, quantite=0.3, unite="kg")


def test_ca1_ciboulette_vivace_jamais_a_clore(db):
    ctx = _potager(db)
    p = create_parcelle(db, "Aromatiques", potager_id=ctx.potager_id)
    _ciboulette(db, ctx, p)
    c = svc_bilan.cultures_de_saison(db, ctx, 2026, LU_LE)[0]
    assert c["statut"] == svc_bilan.STATUT_VIVACE and c["vivace"] is True
    assert c["fin"] is None
    synthese = svc_bilan.synthese_de_saison(db, ctx, 2026, LU_LE)
    assert synthese["a_clore"] == []
    assert synthese["par_statut"]["a_clore"] == 0 and synthese["par_statut"]["vivace"] == 1
    assert [v["culture"] for v in synthese["vivaces"]] == ["ciboulette"]


def test_ca2_vivace_avec_fin_notee_devient_terminee(db):
    ctx = _potager(db)
    p = create_parcelle(db, "Aromatiques", potager_id=ctx.potager_id)
    _ciboulette(db, ctx, p)
    _geste(db, ctx, "fin_culture", date(2026, 12, 1), "ciboulette", p, quantite=5)
    c = svc_bilan.cultures_de_saison(db, ctx, 2026, LU_LE)[0]
    assert c["statut"] == svc_bilan.STATUT_TERMINEE and c["fin"] == "2026-12-01"
    assert svc_bilan.synthese_de_saison(db, ctx, 2026, LU_LE)["par_statut"]["vivace"] == 0


def test_ca3_recoltes_de_l_annee_comptees_sans_consommer_les_pieds(db):
    ctx = _potager(db)
    p = create_parcelle(db, "Aromatiques", potager_id=ctx.potager_id)
    _ciboulette(db, ctx, p)
    _geste(db, ctx, "recolte", date(2026, 6, 1), "ciboulette", p, quantite=0.5, unite="kg")
    _geste(db, ctx, "recolte", date(2026, 7, 1), "ciboulette", p, quantite=5, unite="pieds")
    c = svc_bilan.cultures_de_saison(db, ctx, 2026, LU_LE)[0]
    assert c["statut"] == svc_bilan.STATUT_VIVACE and c["fin"] is None
    assert c["recolte_saison"]["kg"] == 0.5
    assert svc_bilan.synthese_de_saison(db, ctx, 2026, LU_LE)["kg_recoltes"] == 0.5


def test_ca4_plantee_dans_l_annee_reste_vivace_avec_l_annee_en_information(db):
    ctx = _potager(db)
    p = create_parcelle(db, "Aromatiques", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2026, 4, 10), "ciboulette", p, quantite=5)
    c = svc_bilan.cultures_de_saison(db, ctx, 2026, LU_LE)[0]
    assert c["statut"] == svc_bilan.STATUT_VIVACE and c["plantee_en"] == 2026
    # Une saison passée où elle a continué : elle reste vivace.
    _geste(db, ctx, "recolte", date(2027, 5, 1), "ciboulette", p, quantite=1, unite="kg")
    assert svc_bilan.cultures_de_saison(db, ctx, 2026, date(2027, 6, 1))[0]["statut"] == svc_bilan.STATUT_VIVACE


def test_ca5_la_mention_de_l_entree_sans_variete_vaut_pour_toutes_les_varietes(db):
    ctx = _potager(db)
    p = create_parcelle(db, "Aromatiques", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2024, 4, 10), "ciboulette", p, quantite=5, variete="Grosse de Chine")
    c = svc_bilan.cultures_de_saison(db, ctx, 2026, LU_LE)[0]
    assert c["statut"] == svc_bilan.STATUT_VIVACE


def test_ca8_annuelle_inchangee_a_clore_apres_30_jours(db):
    ctx = _potager(db)
    p = create_parcelle(db, "Planche", potager_id=ctx.potager_id)
    _geste(db, ctx, "semis", date(2026, 9, 1), "laitue", p, quantite=20, unite="graines")
    _geste(db, ctx, "recolte", date(2026, 11, 8), "laitue", p, quantite=2, unite="kg")   # 40 j avant le 18/12
    c = svc_bilan.cultures_de_saison(db, ctx, 2026, LU_LE)[0]
    assert c["statut"] == svc_bilan.STATUT_A_CLORE and c["vivace"] is False
    assert svc_bilan.synthese_de_saison(db, ctx, 2026, LU_LE)["par_statut"]["vivace"] == 0


def test_ca6_referentiel_porte_la_mention_pour_les_vivaces_courantes():
    donnees = json.loads(REFERENTIEL.read_text(encoding="utf-8"))["cultures_calendriers"]
    mentions = {e["culture"]: e["durees"]["recolte"] for e in donnees if e.get("variete") in (None, "")}
    for culture in ("ciboulette", "thym", "menthe", "rhubarbe", "estragon", "fraise"):
        assert mentions[culture] == "vivace", culture
