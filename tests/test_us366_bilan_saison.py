"""
tests/test_us366_bilan_saison.py — [US-366] Le service `bilan_saison`
---------------------------------------------------------------------
Chaque culture de saison, de son origine à sa fin, avec ses chiffres ; la synthèse d'une
saison ; les statuts (en cours, à clore, terminée) ; le cas réel du pâtisson (annexe A de
l'audit de l'ÉPIC 22) ; les vérifications de l'audit tranchées (CA8).

La date de référence ne dépasse jamais aujourd'hui (règle des temps, US-030) : le cas de
l'ail « à cheval sur deux saisons » (CA6) est donc joué un an plus tôt que dans l'US
(planté en octobre 2025, récolté en juillet 2026), à l'identique.
"""
from datetime import date, datetime
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.services import auth as svc_auth
from app.services import bilan_saison as svc_bilan
from app.services import potagers as svc_potagers
from app.services.context import TenantContext
from database.db import Base
from database.models import CultureConfig, Evenement
from utils.parcelles import calcul_occupation_parcelles, create_parcelle

LU_LE = date(2026, 12, 15)


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine)()
    session.add_all([
        CultureConfig(nom="pâtisson", type_organe_recolte="reproducteur", potager_id=None),
        CultureConfig(nom="tomate", type_organe_recolte="reproducteur", potager_id=None),
        CultureConfig(nom="haricot", type_organe_recolte="reproducteur", potager_id=None),
        CultureConfig(nom="radis", type_organe_recolte="végétatif", potager_id=None),
        CultureConfig(nom="salade", type_organe_recolte="végétatif", potager_id=None),
        CultureConfig(nom="ail", type_organe_recolte="végétatif", potager_id=None),
    ])
    session.commit()
    yield session
    session.close()
    engine.dispose()


def _potager(db, email="jardinier@example.com"):
    user = svc_auth.inscrire_utilisateur(db, email, "motdepasse123")
    potager = svc_potagers.creer_potager(db, user.id, "Potager de test")
    return TenantContext(user_id=user.id, potager_id=potager.id, role="owner")


def _geste(db, ctx, action, jour, culture, parcelle=None, **champs) -> Evenement:
    if action in ("plantation", "fin_culture", "perte", "perte_godet", "mise_en_godet"):
        champs.setdefault("unite", "plants")
    e = Evenement(
        potager_id=ctx.potager_id, type_action=action, culture=culture,
        parcelle_id=parcelle.id if parcelle is not None else None,
        date=datetime.combine(jour, datetime.min.time()).replace(hour=9), **champs,
    )
    db.add(e)
    db.commit()
    return e


def _par_parcelle(cultures, parcelle) -> dict:
    trouvees = [c for c in cultures if c["parcelle_id"] == parcelle.id]
    assert len(trouvees) == 1, trouvees
    return trouvees[0]


# ── Le pâtisson réel (annexe A) ──────────────────────────────────────────────
@pytest.fixture
def patisson(db):
    ctx = _potager(db)
    pepiniere = create_parcelle(db, "pépinière", potager_id=ctx.potager_id, est_pepiniere=True)
    centrale = create_parcelle(db, "planche centrale", potager_id=ctx.potager_id)
    p17 = create_parcelle(db, "parcelle 17", potager_id=ctx.potager_id)
    v = {"variete": "année 2024"}
    g = SimpleNamespace(ctx=ctx, pepiniere=pepiniere, centrale=centrale, p17=p17)
    g.semis = _geste(db, ctx, "semis", date(2026, 4, 1), "pâtisson", pepiniere, quantite=18,
                     unite="graines", numero_lot=11, **v)
    g.godet = _geste(db, ctx, "mise_en_godet", date(2026, 5, 2), "pâtisson", pepiniere, quantite=16,
                     nb_plants_godets=16, nb_graines_semees=16, origine_graines_id=g.semis.id, **v)
    g.plantation = _geste(db, ctx, "plantation", date(2026, 6, 6), "pâtisson", centrale, quantite=4,
                          source_evenement_ids=str(g.godet.id), **v)
    g.plantation_17 = _geste(db, ctx, "plantation", date(2026, 6, 10), "pâtisson", p17, quantite=3,
                             source_evenement_ids=str(g.godet.id), **v)
    g.perte_godet = _geste(db, ctx, "perte_godet", date(2026, 6, 15), "pâtisson", pepiniere, quantite=9, **v)
    g.recolte = _geste(db, ctx, "recolte", date(2026, 8, 14), "pâtisson", centrale, quantite=2, unite="kg", **v)
    g.cloture = _geste(db, ctx, "cloture_lot", date(2026, 8, 19), "pâtisson", None, quantite=2,
                       unite="graines", origine_graines_id=g.semis.id, **v)
    g.note = _geste(db, ctx, "observation", date(2026, 12, 13), "pâtisson", centrale,
                    commentaire="un vrai régal farci", **v)
    g.fin = _geste(db, ctx, "fin_culture", date(2026, 12, 13), "pâtisson", centrale, quantite=4, **v)
    return g


def test_ca7_patisson_deux_cultures_de_saison(db, patisson):
    g = patisson
    cultures = svc_bilan.cultures_de_saison(db, g.ctx, 2026, LU_LE)
    assert len(cultures) == 2
    centrale = _par_parcelle(cultures, g.centrale)
    p17 = _par_parcelle(cultures, g.p17)

    # Planche centrale : terminée, 4 pieds, 2 kg, 0,5 kg par pied, 69 jours plantation → 1re récolte
    assert centrale["id"] == f"{g.semis.id}-{g.centrale.id}"
    assert centrale["statut"] == svc_bilan.STATUT_TERMINEE
    assert centrale["fin"] == "2026-12-13" and centrale["fin_notee"] is True
    assert centrale["en_terre"]["pieds_plantes"] == 4
    assert centrale["en_terre"]["pieds_termines"] == 4
    assert centrale["en_terre"]["pieds_perdus"] == 0
    assert centrale["recolte"]["kg"] == 2.0
    assert centrale["recolte"]["nb_recoltes"] == 1
    assert centrale["rendement"]["kg_par_pied"] == 0.5
    assert centrale["durees"]["en_terre_premiere_recolte"] == 69
    assert centrale["durees"]["origine_premiere_recolte"] == 135

    # Parcelle 17 : à clore, 3 pieds, aucune récolte
    assert p17["statut"] == svc_bilan.STATUT_A_CLORE
    assert p17["en_terre"]["pieds_plantes"] == 3
    assert p17["recolte"] == {"kg": 0.0, "autres": [], "nb_recoltes": 0, "premiere": None, "derniere": None}
    assert p17["rendement"]["kg_par_pied"] is None
    assert any(m["libelle"] == "fin non notée" for m in p17["manquants"])

    # Lot n° 11 : 18 graines → 16 godets → 7 plantés, 9 perdus en pépinière
    for culture in (centrale, p17):
        assert culture["origine"]["type"] == svc_bilan.ORIGINE_LOT
        assert culture["origine"]["numero_lot"] == 11
    lot = centrale["pepiniere"]
    assert (lot["graines_semees"], lot["godets"], lot["perdus"]) == (18, 16, 9)
    assert (lot["plantes_ici"], lot["plantes_ailleurs"]) == (4, 3)
    assert (p17["pepiniere"]["plantes_ici"], p17["pepiniere"]["plantes_ailleurs"]) == (3, 4)


def test_ca2_etapes_et_famille(db, patisson):
    centrale = _par_parcelle(svc_bilan.cultures_de_saison(db, patisson.ctx, 2026, LU_LE), patisson.centrale)
    assert centrale["etapes"]["etape"] == "terminee"
    assert [e["code"] for e in centrale["etapes"]["etapes"]] == ["plantee", "en_recolte", "terminee"]
    assert centrale["culture"] == "pâtisson" and centrale["variete"] == "année 2024"
    assert centrale["parcelle"] == "planche centrale"
    assert "famille" in centrale


def test_ca4_recolte_rattachee_par_la_parcelle_est_nommee(db, patisson):
    centrale = _par_parcelle(svc_bilan.cultures_de_saison(db, patisson.ctx, 2026, LU_LE), patisson.centrale)
    libelles = [m["libelle"] for m in centrale["manquants"]]
    assert "récolte rattachée par la parcelle" in libelles
    assert "fin non notée" not in libelles


def test_ca1_culture_de_saison_avec_ses_gestes(db, patisson):
    g = patisson
    detail = svc_bilan.culture_de_saison(db, g.ctx, f"{g.semis.id}-{g.centrale.id}", LU_LE)
    par_id = {x["id"]: x for x in detail["gestes"]}
    assert {g.semis.id, g.godet.id, g.plantation.id, g.recolte.id, g.note.id, g.fin.id} <= set(par_id)
    assert g.plantation_17.id not in par_id
    assert par_id[g.plantation.id]["rattachement"] == "ecrit"
    assert par_id[g.recolte.id]["rattachement"] == "parcelle"
    assert par_id[g.recolte.id]["rattachement_libelle"] == "rattachée par la parcelle"
    assert par_id[g.note.id]["rattachement"] == svc_bilan.RATTACHE_LIGNE


def test_ca1_culture_inconnue(db, patisson):
    with pytest.raises(LookupError):
        svc_bilan.culture_de_saison(db, patisson.ctx, "999-999", LU_LE)
    with pytest.raises(LookupError):
        svc_bilan.culture_de_saison(db, patisson.ctx, "pas-un-id", LU_LE)
    with pytest.raises(LookupError):
        svc_bilan.culture_de_saison(db, patisson.ctx, (patisson.semis.id, patisson.centrale.id), LU_LE, saison=2025)


def test_ca1_lien_ecrit_dit_ecrit(db, patisson):
    """[US-364] Une récolte liée à sa série n'est pas « rattachée par la parcelle »."""
    g = patisson
    liee = _geste(db, g.ctx, "recolte", date(2026, 8, 20), "pâtisson", g.centrale, quantite=1, unite="kg",
                  variete="année 2024", source_evenement_ids=str(g.semis.id))
    detail = svc_bilan.culture_de_saison(db, g.ctx, (g.semis.id, g.centrale.id), LU_LE)
    assert {x["id"]: x for x in detail["gestes"]}[liee.id]["rattachement"] == "ecrit"
    assert detail["recolte"]["kg"] == 3.0


def test_ca5_synthese_patisson(db, patisson):
    s = svc_bilan.synthese_de_saison(db, patisson.ctx, 2026, LU_LE)
    assert s["nb_cultures"] == 2
    assert s["par_statut"] == {"en_cours": 0, "a_clore": 1, "terminee": 1, "vivace": 0}
    assert s["kg_recoltes"] == 2.0
    assert s["classement"] == [{"culture": "pâtisson", "kg": 2.0, "nb_cultures": 2}]
    assert s["pertes"] == {"pepiniere": 9, "en_terre": 0}
    assert [c["parcelle"] for c in s["a_clore"]] == ["parcelle 17"]
    assert s["saison_precedente"] is None
    assert s["manquants"] == []


def test_ca1_date_ref_recule_la_lecture(db, patisson):
    """Le 01/09, la planche centrale est en cours (récoltée il y a 18 jours), la parcelle 17 aussi."""
    cultures = svc_bilan.cultures_de_saison(db, patisson.ctx, 2026, date(2026, 9, 1))
    assert _par_parcelle(cultures, patisson.centrale)["statut"] == svc_bilan.STATUT_EN_COURS
    assert _par_parcelle(cultures, patisson.p17)["statut"] == svc_bilan.STATUT_A_CLORE   # 83 jours sans geste
    cultures = svc_bilan.cultures_de_saison(db, patisson.ctx, 2026, date(2026, 7, 1))
    assert _par_parcelle(cultures, patisson.p17)["statut"] == svc_bilan.STATUT_EN_COURS


def test_ca1_filtre_par_potager(db, patisson):
    autre = _potager(db, "voisin@example.com")
    assert svc_bilan.cultures_de_saison(db, autre, 2026, LU_LE) == []
    assert svc_bilan.saisons_disponibles(db, autre, LU_LE) == []
    with pytest.raises(LookupError):
        svc_bilan.culture_de_saison(db, autre, (patisson.semis.id, patisson.centrale.id), LU_LE)


def test_ca1_saisons_disponibles(db, patisson):
    _geste(db, patisson.ctx, "arrosage", date(2025, 7, 1), "tomate", patisson.centrale)
    assert svc_bilan.saisons_disponibles(db, patisson.ctx, LU_LE) == [2025, 2026]
    assert svc_bilan.saisons_disponibles(db, patisson.ctx, date(2025, 12, 31)) == [2025]


# ── Cycles de vie (CA6) ──────────────────────────────────────────────────────
def test_ca6_vegetatif_semis_et_recolte_terminale(db):
    ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=ctx.potager_id)
    _geste(db, ctx, "semis", date(2026, 4, 1), "radis", p, quantite=30, unite="graines")
    _geste(db, ctx, "recolte", date(2026, 5, 10), "radis", p, quantite=30, unite="pièces")
    radis = svc_bilan.cultures_de_saison(db, ctx, 2026, LU_LE)[0]
    assert radis["origine"]["type"] == svc_bilan.ORIGINE_SEMIS_DIRECT
    assert radis["statut"] == svc_bilan.STATUT_TERMINEE
    assert radis["fin"] == "2026-05-10" and radis["fin_notee"] is False
    assert radis["recolte"]["kg"] == 0.0
    assert radis["recolte"]["autres"] == [{"unite": "pièces", "quantite": 30.0}]
    assert radis["en_terre"]["semis"] == {"quantite": 30.0, "unite": "graines"}
    libelles = [m["libelle"] for m in radis["manquants"]]
    assert "fin non notée" in libelles and "récolte sans poids" in libelles


def test_ca6_vegetatif_recolte_partielle_puis_a_clore(db):
    """[D7] Une végétative récoltée en partie est en cours 30 jours, à clore ensuite."""
    ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2026, 4, 1), "salade", p, quantite=12)
    _geste(db, ctx, "recolte", date(2026, 6, 1), "salade", p, quantite=5, unite="pièces")
    assert svc_bilan.cultures_de_saison(db, ctx, 2026, date(2026, 6, 25))[0]["statut"] == svc_bilan.STATUT_EN_COURS
    assert svc_bilan.cultures_de_saison(db, ctx, 2026, date(2026, 7, 5))[0]["statut"] == svc_bilan.STATUT_A_CLORE


def test_ca6_reproducteur_plante_premiere_niemes_recoltes_et_fin(db):
    ctx = _potager(db)
    p = create_parcelle(db, "serre", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2026, 5, 1), "tomate", p, quantite=6)
    _geste(db, ctx, "recolte", date(2026, 7, 20), "tomate", p, quantite=1, unite="kg")
    assert svc_bilan.cultures_de_saison(db, ctx, 2026, date(2026, 7, 21))[0]["statut"] == svc_bilan.STATUT_EN_COURS
    _geste(db, ctx, "recolte", date(2026, 8, 10), "tomate", p, quantite=2, unite="kg")
    _geste(db, ctx, "recolte", date(2026, 9, 1), "tomate", p, quantite=1500, unite="g")
    _geste(db, ctx, "fin_culture", date(2026, 10, 1), "tomate", p, quantite=6)
    tomate = svc_bilan.cultures_de_saison(db, ctx, 2026, LU_LE)[0]
    assert tomate["origine"]["type"] == svc_bilan.ORIGINE_PLANT_ACHETE
    assert tomate["statut"] == svc_bilan.STATUT_TERMINEE
    assert tomate["recolte"] == {"kg": 4.5, "autres": [], "nb_recoltes": 3,
                                 "premiere": "2026-07-20", "derniere": "2026-09-01"}
    assert tomate["rendement"]["kg_par_pied"] == 0.75
    assert tomate["durees"]["en_terre_premiere_recolte"] == 80
    assert tomate["durees"]["en_terre_fin"] == 153
    assert tomate["en_terre"]["pieds_termines"] == 6 and tomate["en_terre"]["pieds_perdus"] == 0


def test_ca6_reproducteur_seme_en_pleine_terre_recoltes_sans_baisse(db):
    ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=ctx.potager_id)
    _geste(db, ctx, "semis", date(2026, 5, 15), "haricot", p, quantite=50, unite="graines")
    for jour in (date(2026, 7, 20), date(2026, 7, 27), date(2026, 8, 3)):
        _geste(db, ctx, "recolte", jour, "haricot", p, quantite=0.8, unite="kg")
    haricot = svc_bilan.cultures_de_saison(db, ctx, 2026, date(2026, 8, 10))[0]
    assert haricot["statut"] == svc_bilan.STATUT_EN_COURS
    assert haricot["recolte"]["nb_recoltes"] == 3 and haricot["recolte"]["kg"] == 2.4
    assert haricot["en_terre"]["semis"]["quantite"] == 50.0
    assert haricot["en_terre"]["pieds_perdus"] == 0
    assert haricot["rendement"]["kg_par_pied"] is None   # 50 graines ne sont pas 50 pieds


def test_ca6_perte_totale(db):
    ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2026, 4, 1), "salade", p, quantite=10)
    _geste(db, ctx, "perte", date(2026, 4, 20), "salade", p, quantite=4)
    _geste(db, ctx, "perte", date(2026, 5, 2), "salade", p, quantite=6)
    salade = svc_bilan.cultures_de_saison(db, ctx, 2026, LU_LE)[0]
    assert salade["statut"] == svc_bilan.STATUT_TERMINEE
    assert salade["fin"] == "2026-05-02"
    assert salade["en_terre"]["pieds_perdus"] == 10
    synthese = svc_bilan.synthese_de_saison(db, ctx, 2026, LU_LE)
    assert synthese["pertes"]["en_terre"] == 10


def test_ca6_ail_a_cheval_sur_deux_saisons(db):
    """Planté le 15/10/2025, récolté le 10/07/2026 : en cours en 2025, terminé en 2026,
    ses kg ne comptent qu'en 2026."""
    ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2025, 10, 15), "ail", p, quantite=40)
    _geste(db, ctx, "recolte", date(2026, 7, 10), "ail", p, quantite=40, unite="têtes")
    _geste(db, ctx, "recolte", date(2026, 7, 10), "ail", p, quantite=3, unite="kg")

    en_2025 = svc_bilan.cultures_de_saison(db, ctx, 2025, LU_LE)
    en_2026 = svc_bilan.cultures_de_saison(db, ctx, 2026, LU_LE)
    assert [c["statut"] for c in en_2025] == [svc_bilan.STATUT_EN_COURS]
    assert [c["statut"] for c in en_2026] == [svc_bilan.STATUT_TERMINEE]
    assert en_2025[0]["id"] == en_2026[0]["id"]
    assert en_2025[0]["recolte_saison"]["kg"] == 0.0
    assert en_2026[0]["recolte_saison"]["kg"] == 3.0
    assert svc_bilan.synthese_de_saison(db, ctx, 2025, LU_LE)["kg_recoltes"] == 0.0
    s2026 = svc_bilan.synthese_de_saison(db, ctx, 2026, LU_LE)
    assert s2026["kg_recoltes"] == 3.0
    assert s2026["recoltes_en_pieces"] == [{"culture": "ail", "unite": "têtes", "quantite": 40.0}]
    assert s2026["saison_precedente"] == {"saison": 2025, "kg": 0.0, "nb_cultures": 1, "ecart_kg": 3.0}
    assert svc_bilan.cultures_de_saison(db, ctx, 2024, LU_LE) == []


def test_ca6_ail_en_hiver_reste_en_cours_si_la_recolte_est_attendue(db):
    """Sans calendrier, 60 jours sans geste rendent l'ail « à clore » au cœur de l'hiver :
    seule la récolte attendue du calendrier recalé l'en dispense (pas de référentiel ici)."""
    ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2025, 10, 15), "ail", p, quantite=40)
    ail = svc_bilan.cultures_de_saison(db, ctx, 2026, date(2026, 1, 31))[0]
    assert ail["statut"] == svc_bilan.STATUT_A_CLORE
    assert ail["durees"]["recolte_attendue"] is None


# ── Vérifications de l'audit (CA8) ───────────────────────────────────────────
def test_ca8a_semis_pleine_terre_non_diminue_par_l_occupation(db):
    """[Audit § 3.8, `utils/parcelles.py:1299`] Tranché : l'occupation du Plan NE diminue PAS
    une ligne de semis en pleine terre par ses pertes ni ses récoltes ; le bilan, lui, les compte."""
    ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=ctx.potager_id)
    _geste(db, ctx, "semis", date(2026, 4, 1), "radis", p, quantite=30, unite="plants")
    _geste(db, ctx, "perte", date(2026, 4, 20), "radis", p, quantite=10)
    _geste(db, ctx, "recolte", date(2026, 5, 1), "radis", p, quantite=5, unite="pièces")
    occupation = calcul_occupation_parcelles(db, date_ref=date(2026, 5, 2), potager_id=ctx.potager_id)
    lignes = [l for l in occupation.get("planche", []) if l["culture"] == "radis"]
    assert [l["nb_plants"] for l in lignes] == [30]
    radis = svc_bilan.cultures_de_saison(db, ctx, 2026, date(2026, 5, 2))[0]
    assert radis["en_terre"]["pieds_perdus"] == 10
    assert radis["statut"] == svc_bilan.STATUT_EN_COURS


def test_ca8b_reproducteur_jamais_clos_sort_a_clore(db):
    """Une tomate plantée avant US-320, récoltée jusqu'en septembre, jamais close : « à clore »,
    pas « en cours » éternel — et une tomate de l'an passé jamais close l'est aussi."""
    ctx = _potager(db)
    p = create_parcelle(db, "serre", potager_id=ctx.potager_id)
    q = create_parcelle(db, "planche", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2026, 5, 1), "tomate", p, quantite=6)
    _geste(db, ctx, "recolte", date(2026, 9, 15), "tomate", p, quantite=2, unite="kg")
    _geste(db, ctx, "plantation", date(2025, 5, 1), "tomate", q, quantite=4)
    _geste(db, ctx, "recolte", date(2025, 8, 15), "tomate", q, quantite=1, unite="kg")
    cultures = svc_bilan.cultures_de_saison(db, ctx, 2026, LU_LE)
    assert {c["parcelle"]: c["statut"] for c in cultures} == {
        "serre": svc_bilan.STATUT_A_CLORE, "planche": svc_bilan.STATUT_A_CLORE,
    }
    ancienne = svc_bilan.cultures_de_saison(db, ctx, 2025, LU_LE)
    assert [c["statut"] for c in ancienne] == [svc_bilan.STATUT_A_CLORE]
    a_clore = svc_bilan.synthese_de_saison(db, ctx, 2026, LU_LE)["a_clore"]
    assert sorted(c["parcelle"] for c in a_clore) == ["planche", "serre"]


# ── Rendement : seulement si le dénominateur est connu (CA3) ─────────────────
def test_ca3_rendement_au_m2_et_au_metre_de_rang(db):
    ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=ctx.potager_id)
    q = create_parcelle(db, "rang", potager_id=ctx.potager_id)
    _geste(db, ctx, "semis", date(2026, 4, 1), "radis", p, quantite=2, unite="m2")
    _geste(db, ctx, "recolte", date(2026, 5, 1), "radis", p, quantite=3, unite="kg")
    _geste(db, ctx, "plantation", date(2026, 4, 1), "salade", q, quantite=10, rang_longueur_m=4)
    _geste(db, ctx, "recolte", date(2026, 6, 1), "salade", q, quantite=2, unite="kg")
    cultures = {c["culture"]: c for c in svc_bilan.cultures_de_saison(db, ctx, 2026, LU_LE)}
    assert cultures["radis"]["rendement"] == {"kg_par_pied": None, "kg_par_m2": 1.5, "kg_par_metre_rang": None}
    assert cultures["salade"]["rendement"] == {"kg_par_pied": 0.2, "kg_par_m2": None, "kg_par_metre_rang": 0.5}


def test_ca4_pieds_non_notes_et_recolte_sans_culture(db):
    ctx = _potager(db)
    p = create_parcelle(db, "serre", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2026, 5, 1), "tomate", p)
    _geste(db, ctx, "recolte", date(2026, 7, 20), "tomate", p, quantite=1, unite="kg")
    _geste(db, ctx, "recolte", date(2026, 7, 20), "courgette", None, quantite=2, unite="kg")
    tomate = svc_bilan.cultures_de_saison(db, ctx, 2026, date(2026, 8, 1))[0]
    assert tomate["rendement"]["kg_par_pied"] is None
    assert "nombre de pieds non noté" in [m["libelle"] for m in tomate["manquants"]]
    synthese = svc_bilan.synthese_de_saison(db, ctx, 2026, date(2026, 8, 1))
    assert synthese["kg_recoltes"] == 3.0   # aucun total de récolte ne change (D2)
    assert synthese["manquants"] == [{"code": "recolte_sans_culture", "libelle": "récolte rattachée à aucune culture",
                                      "nombre": 1, "kg": 2.0}]
    assert [c["culture"] for c in synthese["classement"]] == ["courgette", "tomate"]


# ── Aucune écriture, lectures existantes inchangées (CA10) ───────────────────
def test_ca10_aucune_ecriture(db, patisson):
    avant = db.query(Evenement).count()
    svc_bilan.synthese_de_saison(db, patisson.ctx, 2026, LU_LE)
    svc_bilan.culture_de_saison(db, patisson.ctx, (patisson.semis.id, patisson.centrale.id), LU_LE)
    assert db.query(Evenement).count() == avant
    assert not db.new and not db.dirty and not db.deleted


def test_ca10_lire_tuiles_garde_son_plancher_par_defaut(db):
    """Une série de plus de deux ans n'est lue que par le bilan (`toute_histoire`)."""
    from app.services import recalage_calendrier as svc_recalage
    ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2023, 5, 1), "tomate", p, quantite=4)
    assert svc_recalage.lire_tuiles(db, ["tomate"], ctx.potager_id, LU_LE)[0] == []
    tuiles, _ = svc_recalage.lire_tuiles(db, ["tomate"], ctx.potager_id, LU_LE, toute_histoire=True)
    assert len(tuiles) == 1
    assert [c["en_terre_le"] for c in svc_bilan.cultures_de_saison(db, ctx, 2023, LU_LE)] == ["2023-05-01"]


def test_aucun_appel_modele():
    import inspect
    source = inspect.getsource(svc_bilan)
    assert "passerelle" not in source and "llm" not in source


# ── Calendrier recalé : écart et récolte attendue (CA3, D7) ──────────────────
def _projection_simulee(monkeypatch, debut: date, fin: date):
    """Aucun référentiel en SQLite : la projection du calendrier recalé est simulée."""
    from app.services import recalage_calendrier as svc_recalage
    vraie = svc_recalage.projeter_serie

    def fausse(**kw):
        projection = vraie(**kw)
        return svc_recalage.Projection(
            parcelle_id=projection.parcelle_id, culture=projection.culture, variete=projection.variete,
            etat=svc_recalage.ETAT_A_VENIR, recolte_attendue=(debut, fin),
        )
    monkeypatch.setattr(svc_recalage, "projeter_serie", fausse)


def test_ca3_ecart_au_calendrier_recale(db, monkeypatch):
    _projection_simulee(monkeypatch, date(2026, 7, 1), date(2026, 7, 15))
    ctx = _potager(db)
    p = create_parcelle(db, "serre", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2026, 5, 1), "tomate", p, quantite=6)
    _geste(db, ctx, "recolte", date(2026, 7, 20), "tomate", p, quantite=1, unite="kg")
    durees = svc_bilan.cultures_de_saison(db, ctx, 2026, date(2026, 7, 25))[0]["durees"]
    assert durees["recolte_attendue"] == {"debut": "2026-07-01", "fin": "2026-07-15"}
    assert durees["ecart_calendrier_jours"] == 5


def test_ca3_ecart_en_avance_et_dans_la_fourchette():
    attendue = (date(2026, 7, 1), date(2026, 7, 15))
    assert svc_bilan._ecart(date(2026, 6, 25), attendue) == -6
    assert svc_bilan._ecart(date(2026, 7, 10), attendue) == 0
    assert svc_bilan._ecart(None, attendue) is None
    assert svc_bilan._ecart(date(2026, 7, 10), None) is None


def test_d7_ail_en_hiver_en_cours_tant_que_la_recolte_est_attendue(db, monkeypatch):
    _projection_simulee(monkeypatch, date(2026, 6, 15), date(2026, 7, 31))
    ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2025, 10, 15), "ail", p, quantite=40)
    assert svc_bilan.cultures_de_saison(db, ctx, 2026, date(2026, 1, 31))[0]["statut"] == svc_bilan.STATUT_EN_COURS
    # Fourchette passée de plus de 60 jours, rien de noté : à clore.
    assert svc_bilan.cultures_de_saison(db, ctx, 2026, date(2026, 10, 5))[0]["statut"] == svc_bilan.STATUT_A_CLORE


# ── Cas limites ──────────────────────────────────────────────────────────────
def test_ca3_pieces_et_bottes_a_part_jamais_converties(db):
    ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=ctx.potager_id)
    _geste(db, ctx, "semis", date(2026, 4, 1), "radis", p, quantite=3, unite="rangs")
    _geste(db, ctx, "recolte", date(2026, 5, 1), "radis", p, quantite=2, unite="bottes")
    _geste(db, ctx, "recolte", date(2026, 5, 3), "radis", p, quantite=1, unite="botte")
    _geste(db, ctx, "recolte", date(2026, 5, 5), "radis", p, quantite=12, unite="pièce")
    _geste(db, ctx, "recolte", date(2026, 5, 6), "radis", p, quantite=500, unite="g")
    radis = svc_bilan.cultures_de_saison(db, ctx, 2026, date(2026, 5, 10))[0]
    assert radis["recolte"]["kg"] == 0.5
    assert radis["recolte"]["autres"] == [{"unite": "bottes", "quantite": 3.0}, {"unite": "pièces", "quantite": 12.0}]
    assert radis["recolte"]["nb_recoltes"] == 4
    assert radis["statut"] == svc_bilan.STATUT_EN_COURS   # 3 rangs ne se soldent pas en pièces
    assert {"code": "recolte_sans_poids", "libelle": "récolte sans poids", "nombre": 3} in radis["manquants"]


def test_ca5_annee_sans_geste_synthese_vide(db):
    ctx = _potager(db)
    s = svc_bilan.synthese_de_saison(db, ctx, 2026, LU_LE)
    assert s["nb_cultures"] == 0 and s["kg_recoltes"] == 0.0
    assert s["par_statut"] == {"en_cours": 0, "a_clore": 0, "terminee": 0, "vivace": 0}
    assert s["classement"] == [] and s["a_clore"] == [] and s["saison_precedente"] is None
    assert svc_bilan.saisons_disponibles(db, ctx, LU_LE) == []


def test_ca1_date_ref_future_ramenee_a_aujourd_hui(db, patisson):
    """Règle des temps (US-030) : une date future lit aujourd'hui."""
    bilan = svc_bilan.lire_bilan(db, patisson.ctx, date(2999, 1, 1))
    assert bilan.jour == date.today()


def test_ca10_lecture_par_defaut_d_us365_inchangee(db):
    """Une végétative close par sa 1re récolte : la fiche d'US-365 (lecture par défaut) garde la
    règle de projection ; seul le bilan (`toute_histoire`) reprend la récolte suivante."""
    from app.services import culture_de_saison as svc_saison
    ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2026, 4, 1), "salade", p, quantite=12)
    _geste(db, ctx, "recolte", date(2026, 6, 1), "salade", p, quantite=5, unite="pièces")
    seconde = _geste(db, ctx, "recolte", date(2026, 6, 8), "salade", p, quantite=7, unite="pièces")
    par_defaut = svc_saison.lire_saisons(db, ctx, ["salade"], date(2026, 6, 10))
    assert seconde.id not in par_defaut.appartenance
    salade = svc_bilan.cultures_de_saison(db, ctx, 2026, date(2026, 6, 10))[0]
    assert salade["recolte"]["nb_recoltes"] == 2
    assert salade["statut"] == svc_bilan.STATUT_TERMINEE and salade["fin"] == "2026-06-08"
