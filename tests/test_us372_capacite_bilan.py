"""
tests/test_us372_capacite_bilan.py — [US-372] Le bilan de saison au compagnon, aux assistants IA et au bot
--------------------------------------------------------------------------------------------------------
Base SQLite en mémoire, modèle simulé : aucun appel réseau. Les phrases sont propres à ces tests.
"""
import json
from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.bot import bilan as bot_bilan
from app.services import menu_commandes as svc_menu
from app.services.capacites import registre
from app.services.compagnon import boucle as svc_boucle
from app.services.compagnon import fil as svc_fil
from app.services.mcp import guides as svc_guides
from app.services.reponses_chiffrees import annee_de_saison
from llm import passerelle
from llm.passerelle import AppelOutil, ReponseOutils
from tests.test_us366_bilan_saison import db, patisson  # noqa: F401 — fixtures partagées

JOUR = date(2026, 12, 15)
JOUR_HEURE = datetime(2026, 12, 15, 10, 0)


@pytest.fixture(autouse=True)
def jour_fige(monkeypatch):
    """La date du jour des capacités et du service est celle du cas pâtisson."""
    class Jour(date):
        @classmethod
        def today(cls):
            return date(2026, 12, 15)

    from app.services import bilan_reponse, bilan_saison
    monkeypatch.setattr(bilan_reponse, "date", Jour)
    monkeypatch.setattr(bilan_saison, "_date", Jour)


def _bilan(db, g, **arguments) -> dict:
    return registre.appeler(db, g.ctx, "voir_bilan_saison", arguments)


def test_ca1_culture_deux_cultures_chiffres_signaux_et_liens(db, patisson):
    donnees = _bilan(db, patisson, culture="pâtissons")
    assert donnees["saison"] == 2026
    par_parcelle = {c["parcelle"]: c for c in donnees["cultures"]}
    centrale, p17 = par_parcelle["planche centrale"], par_parcelle["parcelle 17"]
    assert (centrale["statut"], centrale["recolte_saison"]["kg"], centrale["rendement"]["kg_par_pied"]) == (
        "terminee", 2.0, 0.5)
    assert p17["statut"] == "a_clore" and p17["recolte_saison"]["kg"] == 0
    assert any(s.startswith("Fin non notée : ") for s in p17["signaux"])  # [US-373] le signal chiffré le dit
    assert f"bilan={centrale['id']}" in centrale["lien"] and "vue=saison" in centrale["lien"]
    texte = donnees["a_afficher"]
    assert "terminée\n     2 kg · 0,5 kg par pied" in texte
    assert "à clore\n     aucune récolte en 2026" in texte
    assert len(donnees["liens"]) == 2


def test_ca1_sans_culture_synthese_et_lien_saison(db, patisson):
    donnees = _bilan(db, patisson)
    assert donnees["synthese"]["kg_recoltes"] == 2.0
    assert "Récolté : 2 kg" in donnees["a_afficher"]
    assert "🥇 Pâtisson : 2 kg" in donnees["a_afficher"]
    assert donnees["liens"][0] == {"url": donnees["lien_saison"], "libelle": "Ouvrir la saison 2026"}
    # [US-374 / CA1] Des cultures à clore : le parcours de clôture s'ajoute.
    assert [l["libelle"] for l in donnees["liens"][1:]] == ["Passer en revue les cultures à clore"]


def test_ca1_filtre_parcelle(db, patisson):
    donnees = _bilan(db, patisson, parcelle="Parcelle-17")
    assert [c["parcelle"] for c in donnees["cultures"]] == ["parcelle 17"]


def test_ca1_culture_absente_et_saison_vide(db, patisson):
    assert "Aucune culture" in _bilan(db, patisson, culture="radis")["a_afficher"]
    assert _bilan(db, patisson, saison="l'an dernier")["a_afficher"] == "Aucune culture notée pour la saison 2025."


@pytest.mark.parametrize("dite, annee", [
    ("cette année", 2026), ("cette saison", 2026), ("l'an dernier", 2025), ("l’année dernière", 2025),
    ("en 2024", 2024), ("2025", 2025), ("un de ces jours", None),
])
def test_ca2_periodes_resolues_par_le_code(dite, annee):
    assert annee_de_saison(dite, JOUR) == annee


def test_ca2_saison_non_comprise_refusee(db, patisson):
    with pytest.raises(registre.RefusCapacite):
        _bilan(db, patisson, saison="autrefois")


def test_ca3_guide_mcp_appelle_la_capacite():
    texte = svc_guides.PROMPTS["bilan-de-saison-d-une-culture"]["texte"]
    assert "voir_bilan_saison" in texte and "voir_statistiques" not in texte


def test_ca4_menu():
    assert "bilan" in svc_menu.DESCRIPTIONS and "bilan" in svc_menu.ORDRE_METIER
    assert "saison" not in svc_menu.DESCRIPTIONS["stats"].lower()


async def _commande(monkeypatch, db, g, *args) -> tuple[str, object]:
    monkeypatch.setattr(bot_bilan, "SessionLocal", lambda: db)
    monkeypatch.setattr(bot_bilan, "current_context", lambda: g.ctx)
    message = SimpleNamespace(reply_text=AsyncMock())
    update = MagicMock(effective_message=message)
    await bot_bilan.cmd_bilan(update, SimpleNamespace(args=list(args)))
    appel = message.reply_text.await_args
    return appel.args[0], appel.kwargs.get("reply_markup")


@pytest.mark.asyncio
async def test_ca4_commande_bilan_culture_avec_boutons(monkeypatch, db, patisson):
    from app.services import bilan_reponse
    monkeypatch.setattr(bilan_reponse, "FRONTEND_URL", "https://potager.example")
    texte, clavier = await _commande(monkeypatch, db, patisson, "pâtisson")
    assert "Planche centrale" in texte and "Parcelle 17" in texte
    urls = [ligne[0].url for ligne in clavier.inline_keyboard]
    assert len(urls) == 2 and all("bilan=" in u for u in urls)


@pytest.mark.asyncio
async def test_ca4_commande_bilan_annee_et_adresse_locale(monkeypatch, db, patisson):
    from app.services import bilan_reponse
    monkeypatch.setattr(bilan_reponse, "FRONTEND_URL", "http://localhost:5173")
    texte, clavier = await _commande(monkeypatch, db, patisson, "2025")
    assert "2025" in texte and clavier is None


def test_ca6_les_chiffres_du_modele_sont_remplaces(db, patisson):
    """Un modèle simulé qui invente des chiffres : la réponse ne porte que ceux de la capacité."""
    ctx = patisson.ctx
    reponses = [
        ReponseOutils(texte="", modele="simule", appel_type=passerelle.TYPE_COMPAGNON, statut=passerelle.STATUT_OK,
                      appels=(AppelOutil(nom="voir_bilan_saison", arguments={"culture": "pâtisson"}, id="a"),)),
        ReponseOutils(texte="Bravo, 57 kg récoltés, soit 9 kg par pied !", modele="simule",
                      appel_type=passerelle.TYPE_COMPAGNON, statut=passerelle.STATUT_OK, appels=()),
    ]

    def executer(nom, arguments):
        donnees = registre.appeler(db, ctx, nom, arguments)
        return svc_boucle.ResultatOutil(json.dumps(donnees, ensure_ascii=False), donnees=donnees)

    tour = svc_boucle.jouer_tour(ctx, "où en sont mes courges plates ?", fil=svc_fil.Fil(), executer=executer,
                                 appeler=lambda **_: reponses.pop(0), jour=JOUR)
    assert "57" not in tour.texte and "9 kg" not in tour.texte
    assert tour.texte.startswith(svc_boucle.INTRODUCTION_BILAN)
    assert "0,5 kg par pied" in tour.texte
    assert len(tour.liens) == 2


def test_ca5_commande_dans_l_aide_les_guides_et_la_fiche():
    from pathlib import Path

    from app.bot import aide

    racine = Path(__file__).resolve().parents[1]
    assert "/bilan" in aide._HELP_CONTEXTUEL["bilan"]
    for chemin in ("docs/MANUEL/guide assistant.md", "data/connaissance/guide user/guide assistant.md",
                   "docs/CONFIGURATION/SETUP.md", "data/connaissance/doc_app/statistiques-et-bilans.md"):
        assert "/bilan" in (racine / chemin).read_text(encoding="utf-8"), chemin
    assert "la-commande-bilan" in (racine / "tests/corpus/us099_questions_fonctionnement.csv").read_text("utf-8")


@pytest.mark.asyncio
async def test_ca4_commande_bilan_panne_dite_sans_trace(monkeypatch, db, patisson):
    def panne(*_a, **_k):
        raise RuntimeError("base indisponible")

    monkeypatch.setattr(bot_bilan.svc_reponse, "repondre", panne)
    texte, clavier = await _commande(monkeypatch, db, patisson)
    assert "Je n'arrive pas" in texte and "base indisponible" not in texte and clavier is None


def test_ca7_la_commande_bilan_est_enregistree_et_jamais_deduite_d_une_phrase():
    from app.bot import application

    assert not any(f.commande == "bilan" for f in svc_menu.FORMES_DICTABLES)
    assert "bilan" in svc_menu.MOTIFS_EXCLUSION_INTERPRETEUR
    assert "_enregistrer_commande(app, \"bilan\"" in __import__("inspect").getsource(application)


def test_ca6_un_bilan_passe_n_est_pas_relu_dans_le_fil():
    """Le modèle ne peut pas recopier un bilan précédent : le fil n'en garde que la trace."""
    messages = (
        {"role": "user", "content": "où en sont mes courges ?"},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "a", "function": {
            "name": "voir_bilan_saison", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": "a", "content": "Récolté : 77 kg"},
        {"role": "assistant", "content": f"{svc_boucle.INTRODUCTION_BILAN}\n\nRécolté : 77 kg"},
    )
    tour = svc_fil.TourFil("où en sont mes courges ?", messages[-1]["content"], JOUR_HEURE, messages=messages)
    assert "77" not in str(tour.en_messages()) and "77" not in svc_fil.resumer([tour])
    assert tour.en_messages()[1]["tool_calls"] and messages[2]["content"] == "Récolté : 77 kg"
