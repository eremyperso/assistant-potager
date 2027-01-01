"""
tests/test_us402_canaux.py — Les mêmes règles dans la PWA et dans Telegram [US-402 / CA6, CA7, CA8, CA11, CA12, CA20]
"""
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app import config
from app.services import normalisation_gestes as svc_normalisation
from app.services.compagnon import echange_pwa as svc_echange
from app.services.context import TenantContext
from database.models import CultureConfig, Evenement, Parcelle
from llm import routeur

CTX = TenantContext(user_id=1, potager_id=1, role="owner")


@pytest.fixture
def potager(memoire_compagnon, monkeypatch):
    monkeypatch.setattr(config, "AGENT_MODE", "off")
    monkeypatch.setattr(routeur, "classer_demande", lambda *a, **k: routeur.DecisionRoutage(
        nature=routeur.NATURE_ACTION, origine="regle", confiance=1.0))
    with memoire_compagnon() as db:
        db.add(Parcelle(nom="Est", nom_normalise="est", ordre=1, actif=True, potager_id=1))
        db.add(CultureConfig(nom="carotte", type_organe_recolte="végétatif"))
        db.commit()
    yield memoire_compagnon
    with memoire_compagnon() as db:
        for modele in (Evenement, Parcelle, CultureConfig):
            db.query(modele).delete()
        db.commit()


@pytest.fixture
def client(potager):
    from app.api.main import app, get_current_user_ctx
    app.dependency_overrides[get_current_user_ctx] = lambda: CTX
    yield TestClient(app)
    app.dependency_overrides.pop(get_current_user_ctx, None)


def comprendre(monkeypatch, *items):
    """La phrase est comprise ainsi, sans modèle."""
    monkeypatch.setattr(svc_normalisation, "parser_saisie", lambda texte, ctx=None: SimpleNamespace(
        reconnu=True, items=[dict(i) for i in items]))


def dire_et_confirmer(client, monkeypatch, phrase, *items):
    comprendre(monkeypatch, *items)
    reponse = client.post("/compagnon/messages", json={"texte": phrase}).json()
    assert len(reponse["propositions"]) == 1, reponse
    issue = client.post(f"/compagnon/propositions/{reponse['propositions'][0]['id']}/confirmer")
    assert issue.status_code == 200, issue.text
    return reponse["propositions"][0], issue.json()


def test_us402_pwa_une_saison_sans_compter(client, potager, monkeypatch):
    """Semis sans quantité, bottes, « C'était la dernière », second appui, annulation."""
    dire_et_confirmer(client, monkeypatch, "les carottes sont semées à l'Est",
                      {"action": "semis", "culture": "carotte", "parcelle": "Est"})
    _, issue = dire_et_confirmer(client, monkeypatch, "trois bottes de carottes ramassées",
                                 {"action": "recolte", "culture": "carotte", "quantite": 3, "unite": "bottes"})
    (derniere,) = issue["dernieres"]
    assert derniere["libelle"] == "C'était la dernière" and derniere["parcelle"] == "Est"
    route = f"/compagnon/recoltes/{derniere['evenement_id']}/derniere"
    fin = client.post(route).json()
    assert fin["deja"] is False and fin["bilans"], fin
    assert client.post(route).json()["deja"] is True
    with potager() as db:
        assert [e.quantite for e in db.query(Evenement).filter_by(type_action="fin_culture")] == [None]


def test_us402_pwa_recolte_inconnue(client):
    assert client.post("/compagnon/recoltes/99999/derniere").status_code == 404


def test_us402_pwa_comptee_et_pesee_le_nombre_puis_un_ecart_signale(client, potager, monkeypatch):
    dire_et_confirmer(client, monkeypatch, "cinq pieds de carotte plantés à l'Est",
                      {"action": "plantation", "culture": "carotte", "quantite": 5, "unite": "plants", "parcelle": "Est"})
    carte, issue = dire_et_confirmer(
        client, monkeypatch, "huit carottes pour un kilo",
        {"action": "recolte", "culture": "carotte", "quantite": 8, "unite": "pieds"},
        {"action": "recolte", "culture": "carotte", "quantite": 1, "unite": "kg"})
    assert len(carte["lignes"]) == 1 and "8 pieds" in carte["lignes"][0] and "kg" not in carte["lignes"][0]
    assert any("il restait 5 pieds au carnet" in a for a in issue["avertissements"])
    assert not issue.get("dernieres"), "reste connu, à zéro : la culture est terminée, aucun bouton"
    with potager() as db:
        assert db.query(Evenement).filter_by(type_action="recolte").count() == 1


# ── Telegram ─────────────────────────────────────────────────────────────────
def _semer_et_recolter(fabrique) -> int:
    from app.services import gestes as svc_gestes
    with fabrique() as db:
        svc_gestes.enregistrer_gestes(db, CTX, [{"action": "semis", "culture": "carotte", "parcelle": "Est",
                                                 "date": "2026-04-01"}], "semis")
        resultat = svc_gestes.enregistrer_gestes(db, CTX, [{"action": "recolte", "culture": "carotte", "quantite": 2,
                                                            "unite": "kg", "parcelle": "Est", "date": "2026-06-01"}], "r")
        return resultat.enregistres[0][1]


@pytest.mark.asyncio
async def test_us402_telegram_le_bouton_note_la_fin_une_seule_fois(potager):
    from app.bot import derniere_recolte as bot

    recolte = _semer_et_recolter(potager)
    message = AsyncMock()
    with patch.object(bot, "SessionLocal", potager), patch.object(bot, "current_context", return_value=CTX), \
         patch.object(bot, "proposer_bilan", new=AsyncMock()) as bilan:
        await bot.proposer_derniere(message, CTX, [recolte])
        bouton = message.reply_text.call_args.kwargs["reply_markup"].inline_keyboard[0][0]
        assert bouton.text == "C'était la dernière" and bouton.callback_data == f"derniere:1:{recolte}"
        query = AsyncMock(data=bouton.callback_data)
        await bot.derniere_recolte_cb(SimpleNamespace(callback_query=query), MagicMock())
        assert "terminée le 01/06/2026" in query.edit_message_text.call_args.args[0]
        bilan.assert_awaited_once()
        await bot.derniere_recolte_cb(SimpleNamespace(callback_query=query), MagicMock())
        assert "déjà terminée" in query.edit_message_text.call_args.args[0]
    with potager() as db:
        assert db.query(Evenement).filter_by(type_action="fin_culture").count() == 1


@pytest.mark.asyncio
async def test_us402_telegram_le_bouton_d_un_autre_potager_n_ecrit_rien(potager):
    from app.bot import derniere_recolte as bot

    recolte = _semer_et_recolter(potager)
    query = AsyncMock(data=f"derniere:2:{recolte}")
    with patch.object(bot, "SessionLocal", potager), patch.object(bot, "current_context", return_value=CTX):
        await bot.derniere_recolte_cb(SimpleNamespace(callback_query=query), MagicMock())
    with potager() as db:
        assert db.query(Evenement).filter_by(type_action="fin_culture").count() == 0


def test_us402_telegram_le_bouton_est_branche():
    from pathlib import Path
    source = Path("app/bot/application.py").read_text(encoding="utf-8")
    assert 'CallbackQueryHandler(derniere_recolte_cb, pattern=r"^derniere:")' in source
