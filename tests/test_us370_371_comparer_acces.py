"""[US-370, US-371] Comparer les saisons, et les accès garantis au bilan."""
import asyncio
from datetime import date
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.services import bilan_saison as svc_bilan
from tests.test_us366_bilan_saison import (  # noqa: F401  (fixtures et aides partagées)
    LU_LE, _geste, _potager, db, patisson,
)
from utils.parcelles import create_parcelle
from utils.stock import calcul_rendement_mensuel

REF = "date_ref=2026-12-15"


@pytest.fixture
def client(db, patisson):
    from app.api.main import app, get_current_user_ctx
    app.dependency_overrides[get_current_user_ctx] = lambda: patisson.ctx
    with patch("app.api.main.SessionLocal", return_value=db), patch.object(db, "close", lambda: None):
        with TestClient(app) as c:
            yield c
    app.dependency_overrides.pop(get_current_user_ctx, None)


# ── US-370 : la comparaison ──────────────────────────────────────────────────
@pytest.fixture
def deux_saisons(db):
    """Le Gherkin d'US-370 : 6 tomates et 18,4 kg en 2025, 5 et 15 kg en 2026 ; 40 bottes de radis en 2026."""
    ctx = _potager(db)
    serre = create_parcelle(db, "serre", potager_id=ctx.potager_id)
    for annee, pieds, kg in ((2025, 6, 18.4), (2026, 5, 15)):
        _geste(db, ctx, "plantation", date(annee, 5, 2), "tomate", serre, quantite=pieds)
        _geste(db, ctx, "recolte", date(annee, 8, 1), "tomate", serre, quantite=kg, unite="kg")
        _geste(db, ctx, "fin_culture", date(annee, 10, 20), "tomate", serre, quantite=pieds)
    _geste(db, ctx, "semis", date(2026, 4, 1), "radis", serre, quantite=60, unite="graines")
    _geste(db, ctx, "recolte", date(2026, 5, 10), "radis", serre, quantite=40, unite="bottes")
    return ctx


def _ligne(db, ctx, annee, culture):
    synthese = svc_bilan.synthese_de_saison(db, ctx, annee, LU_LE)
    return next((l for l in synthese["comparaison"] if l["culture"] == culture), None)


def test_us370_gherkin_par_pied_bottes_et_absence(db, deux_saisons):
    assert _ligne(db, deux_saisons, 2025, "tomate")["kg_par_pied"] == pytest.approx(3.067, abs=0.001)
    assert _ligne(db, deux_saisons, 2026, "tomate")["kg_par_pied"] == 3.0
    radis = _ligne(db, deux_saisons, 2026, "radis")
    assert radis["autres"] == [{"unite": "bottes", "quantite": 40.0}] and radis["kg"] == 0
    assert _ligne(db, deux_saisons, 2025, "radis") is None


@pytest.mark.parametrize("annee", [2025, 2026])
def test_us370_ca5_totaux_identiques_a_stats_rendement(db, deux_saisons, annee):
    synthese = svc_bilan.synthese_de_saison(db, deux_saisons, annee, LU_LE)
    rendement = calcul_rendement_mensuel(db, annee, LU_LE, potager_id=deux_saisons.potager_id)
    assert sum(l["kg"] for l in synthese["comparaison"]) == pytest.approx(rendement["total_general_kg"])
    assert synthese["kg_recoltes"] == pytest.approx(rendement["total_general_kg"])


def test_us370_recolte_sans_culture_comptee_et_sans_carte(db, deux_saisons):
    _geste(db, deux_saisons, "recolte", date(2026, 7, 1), "haricot", None, quantite=1, unite="kg")
    ligne = _ligne(db, deux_saisons, 2026, "haricot")
    assert ligne["kg"] == 1.0 and ligne["culture_id"] is None and ligne["cultivee"] is False


# ── US-371 : les accès ───────────────────────────────────────────────────────
def test_us371_ca6_bilans_apres_fin(db, patisson):
    bilans = svc_bilan.bilans_apres_fin(db, patisson.ctx, [patisson.fin.id])
    assert bilans == [{
        "annee": 2026, "id": f"{patisson.semis.id}-{patisson.centrale.id}", "culture": "pâtisson",
        "variete": "année 2024", "parcelle": "planche centrale",
    }]
    assert svc_bilan.bilans_apres_fin(db, patisson.ctx, [patisson.recolte.id]) == []
    assert svc_bilan.bilans_apres_fin(db, patisson.ctx, []) == []


def test_us371_ca6_potager_etranger_rien(db, patisson):
    autre = _potager(db, "autre@example.com")
    assert svc_bilan.bilans_apres_fin(db, autre, [patisson.fin.id]) == []


def test_us371_ca4_journal_marque_les_cultures_terminees(client, patisson):
    lignes = client.get(f"/historique?series=true&limit=50&{REF}").json()["evenements"]
    par_id = {l["id"]: l for l in lignes}
    assert par_id[patisson.fin.id]["bilan_annee"] == 2026
    assert par_id[patisson.recolte.id]["bilan_annee"] == 2026
    assert par_id[patisson.plantation_17.id]["bilan_annee"] is None


def test_us371_ca4_ligne_soldee_sans_fin_est_terminee(db):
    ctx = _potager(db)
    bac = create_parcelle(db, "bac", potager_id=ctx.potager_id)
    _geste(db, ctx, "plantation", date(2026, 4, 1), "salade", bac, quantite=4)
    r = _geste(db, ctx, "recolte", date(2026, 6, 1), "salade", bac, quantite=4, unite="pieces")
    _, annees = svc_bilan.series_et_bilans(db, ctx, [r], LU_LE)
    assert annees == {r.id: 2026}


def test_us371_ca3_acces_au_bilan(client, patisson):
    ident = f"{patisson.semis.id}-{patisson.p17.id}"
    corps = client.get(f"/saisons/cultures/{ident}?{REF}").json()
    assert corps == {"id": ident, "annee": 2026, "statut": "a_clore", "nb_recoltes": 0}
    assert client.get(f"/saisons/cultures/999-999?{REF}").status_code == 404
    assert client.get(f"/saisons/cultures/abc?{REF}").status_code == 404


def test_us370_suivi_d_une_serie_d_avant_l_horizon(db, deux_saisons):
    """La carte d'une culture de la saison d'avant garde son carnet."""
    from app.services import culture_de_saison as svc_saison
    ligne = _ligne(db, deux_saisons, 2025, "tomate")
    serie, parcelle = (int(x) for x in ligne["culture_id"].split("-"))
    suivi = svc_saison.suivi_serie(db, deux_saisons, serie, parcelle, date(2026, 12, 15))
    assert len(suivi["carnet"]) == 3


@pytest.mark.parametrize("front, attendu", [("https://potager.example", 1), ("http://localhost:3000", 0)])
def test_us371_ca6_bouton_du_bot(db, patisson, front, attendu):
    from app.bot import bilan
    message = AsyncMock()
    with patch("app.bot.bilan.SessionLocal", return_value=db), patch.object(db, "close", lambda: None), \
            patch("app.bot.bilan.FRONTEND_URL", front):
        asyncio.run(bilan.proposer_bilan(message, patisson.ctx, [patisson.fin.id]))
    assert message.reply_text.await_count == attendu
    if attendu:
        bouton = message.reply_text.await_args.kwargs["reply_markup"].inline_keyboard[0][0]
        assert "vue=saison" in bouton.url and f"bilan={patisson.semis.id}-{patisson.centrale.id}" in bouton.url
        assert "annee=2026" in bouton.url


def test_us371_ca6_confirmation_pwa_porte_les_bilans():
    from app.services.compagnon.echange_pwa import ResultatConfirmation
    r = ResultatConfirmation(carte={}, texte="", bilans=[{"id": "1-2"}])
    assert r.en_donnees()["bilans"] == [{"id": "1-2"}]


def test_us371_ca6_lecture_des_bilans_par_le_canal_pwa(db, patisson):
    """La lecture passe par la session du potager ; son échec ne casse pas la confirmation."""
    from contextlib import contextmanager

    from app.services.compagnon import echange_pwa

    @contextmanager
    def session_sur(_potager_id):
        yield db

    with patch.object(echange_pwa.svc_propositions, "session_sur", session_sur):
        assert echange_pwa._bilans_apres_fin(patisson.ctx, [patisson.fin.id])[0]["annee"] == 2026
        with patch.object(echange_pwa.svc_bilan_saison, "bilans_apres_fin", side_effect=RuntimeError):
            assert echange_pwa._bilans_apres_fin(patisson.ctx, [patisson.fin.id]) == []


def test_us371_ca7_le_corpus_dit_les_acces():
    from pathlib import Path
    dossier = Path(__file__).resolve().parent.parent / "data" / "connaissance" / "doc_app"
    bilans = (dossier / "statistiques-et-bilans.md").read_text(encoding="utf-8")
    assert "cinq rubriques" in bilans and "Voir le bilan" in bilans
    assert "Voir le bilan" in (dossier / "recoltes-et-pertes.md").read_text(encoding="utf-8")
