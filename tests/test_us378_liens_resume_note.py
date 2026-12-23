"""
tests/test_us378_liens_resume_note.py — [US-378] Liens placés, résumé parlé du bilan, note à la clôture
------------------------------------------------------------------------------------------------------
Base SQLite en mémoire, modèle simulé : aucun appel réseau. Les phrases sont propres à ces tests.
"""
import json
import re
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import config
from app.services import bilan_reponse, cloture_saison
from app.services.capacites import registre
from app.services.compagnon import boucle as svc_boucle
from app.services.compagnon import conversations as svc_conversations
from app.services.compagnon import echange_pwa as svc_echange
from app.services.compagnon import fil as svc_fil
from app.services.voix import oral
from llm import passerelle
from llm.passerelle import AppelOutil, ReponseOutils
from tests.test_us366_bilan_saison import db, patisson  # noqa: F401 — fixtures partagées

JOUR = date(2026, 12, 15)


@pytest.fixture(autouse=True)
def jour_fige(monkeypatch):
    class Jour(date):
        @classmethod
        def today(cls):
            return date(2026, 12, 15)

    from app.services import bilan_saison
    monkeypatch.setattr(bilan_reponse, "date", Jour)
    monkeypatch.setattr(bilan_saison, "_date", Jour)


def _repondre(db, g, **arguments):
    return bilan_reponse.repondre(db, g.ctx, **arguments)


def _places(donnees) -> dict:
    return {l["libelle"]: l for l in donnees[bilan_reponse.CLE_PRESENTATION]["liens"]}


def _oral(donnees) -> str:
    return donnees[bilan_reponse.CLE_PRESENTATION]["resume_parle"]


def _nombres(texte: str) -> set:
    return set(re.findall(r"\d+(?:,\d+)?", texte))


def _bloc(donnees, ligne: str) -> str:
    return next(b for b in donnees["a_afficher"].split("\n\n") if ligne in b.split("\n"))


def _tour(db, g, phrase="le point sur mon année ?", canal="pwa", **arguments):
    """Un tour de boucle au modèle simulé, sur le vrai registre."""
    reponses = [
        ReponseOutils(texte="", modele="simule", appel_type=passerelle.TYPE_COMPAGNON, statut=passerelle.STATUT_OK,
                      appels=(AppelOutil(nom="voir_bilan_saison", arguments=arguments, id="a"),)),
        ReponseOutils(texte="Voilà.", modele="simule", appel_type=passerelle.TYPE_COMPAGNON,
                      statut=passerelle.STATUT_OK, appels=()),
    ]
    vus: list[str] = []

    def executer(nom, args):
        donnees = registre.appeler(db, g.ctx, nom, args)
        presentation = donnees.pop(bilan_reponse.CLE_PRESENTATION, None)
        contenu = json.dumps(donnees, ensure_ascii=False, default=str)
        vus.append(contenu)
        return svc_boucle.ResultatOutil(contenu, donnees={**donnees, bilan_reponse.CLE_PRESENTATION: presentation})

    tour = svc_boucle.jouer_tour(g.ctx, phrase, fil=svc_fil.Fil(), executer=executer,
                                 appeler=lambda **_: reponses.pop(0), jour=JOUR)
    return tour, vus


# ── Liens placés ────────────────────────────────────────────────────────────
def test_ca1_la_saison_sous_les_cultures_la_revue_sous_ce_qui_est_a_completer(db, patisson):
    donnees = _repondre(db, patisson)
    places = _places(donnees)
    assert places["Ouvrir la saison 2026"]["sous"].startswith("🌱 ")
    assert places["Passer en revue les cultures à clore"]["sous"] == "📝 À compléter dans le carnet"
    for lien in places.values():
        assert lien["sous"] in donnees["a_afficher"].split("\n")


def test_ca2_chaque_ligne_a_regarder_ouvre_le_bilan_de_la_culture(db, patisson):
    donnees = _repondre(db, patisson)
    a_regarder = next(b for b in donnees["a_afficher"].split("\n\n") if b.startswith("🔎 À regarder")).split("\n")[1:]
    lignes = [l for l in donnees[bilan_reponse.CLE_PRESENTATION]["liens"] if l.get("ligne")]
    assert a_regarder and [l["sous"] for l in lignes] == a_regarder
    assert all("bilan=" in l["url"] for l in lignes)


def test_ca1_ca3_une_culture_chaque_bloc_a_son_lien(db, patisson):
    donnees = _repondre(db, patisson, culture="pâtisson")
    places = donnees[bilan_reponse.CLE_PRESENTATION]["liens"]
    assert [l["url"] for l in places] == [l["url"] for l in donnees["liens"]]
    assert len({_bloc(donnees, l["sous"]) for l in places}) == 2


def test_ca3_une_partie_absente_n_affiche_pas_son_lien(db, patisson):
    cloture_saison.clore(db, patisson.ctx, [
        {"id": c["id"]} for c in cloture_saison.lire_revue(db, patisson.ctx, JOUR)["cultures"]], JOUR)
    donnees = _repondre(db, patisson)
    assert "Passer en revue les cultures à clore" not in _places(donnees)


def test_ca3_le_tour_place_les_liens_et_cache_la_presentation_au_modele(db, patisson):
    tour, vus = _tour(db, patisson)
    assert tour.liens and all(l.get("sous") for l in tour.liens)
    assert bilan_reponse.CLE_PRESENTATION not in vus[0] and "resume_parle" not in vus[0]
    assert tour.resume_parle.endswith(bilan_reponse.FIN_ORALE)


def test_ca3_sans_bilan_affiche_les_liens_restent_ceux_d_avant(db, patisson):
    tour = svc_boucle.TourBoucle(phrase="x", texte="Une question ?")
    tour.affichage["bilan"] = "absent du texte"
    tour.liens = [{"url": "u", "libelle": "l"}]
    tour.liens_places = [{"url": "u", "libelle": "l", "sous": "absent"}]
    tour.resume_parle = "résumé"
    svc_boucle._placer_les_liens(tour)
    assert tour.liens == [{"url": "u", "libelle": "l"}] and tour.resume_parle == ""


# ── Résumé parlé ────────────────────────────────────────────────────────────
def test_ca5_ca6_saison_entiere_en_phrases_completes_sous_le_plafond(db, patisson):
    donnees = _repondre(db, patisson)
    resume = _oral(donnees)
    assert resume.startswith("Bilan de la saison 2026.")
    assert "2 kilos récoltés." in resume and "La meilleure récolte : pâtisson, 2 kilos." in resume
    assert "1 culture à clore." in resume and "à regarder." in resume
    assert resume.endswith("Le détail est à l'écran.")
    assert len(resume) <= config.VOIX_ORAL_MAX_CARACTERES
    nb_points = len([l for l in donnees[bilan_reponse.CLE_PRESENTATION]["liens"] if l.get("ligne")])
    assert _nombres(resume) - {str(nb_points)} <= _nombres(donnees["a_afficher"])


def test_ca6_culture_parcelle_et_saison_sans_donnee(db, patisson):
    culture = _oral(_repondre(db, patisson, culture="pâtisson"))
    assert culture.startswith("Pâtisson, saison 2026.") and "2 kilos, terminée." in culture
    parcelle = _oral(_repondre(db, patisson, parcelle="parcelle 17"))
    assert "aucune récolte, à clore." in parcelle
    vide = _oral(_repondre(db, patisson, saison="2025"))
    assert vide == "Aucune culture notée pour la saison 2025. Le détail est à l'écran."
    for resume in (culture, parcelle, vide):
        assert resume.endswith(bilan_reponse.FIN_ORALE) and len(resume) <= config.VOIX_ORAL_MAX_CARACTERES


def test_ca5_plafond_court_aucune_phrase_coupee(db, patisson, monkeypatch):
    monkeypatch.setattr(config, "VOIX_ORAL_MAX_CARACTERES", 90)
    resume = _oral(_repondre(db, patisson))
    assert len(resume) <= 90 and resume.endswith(". Le détail est à l'écran.")


def test_ca5_la_lecture_reprend_le_resume_sans_modele(monkeypatch):
    echange = SimpleNamespace(echange_ref=None, texte_oral="Bilan. Le détail est à l'écran.")
    monkeypatch.setattr(svc_conversations, "lire", lambda ctx, i: echange)
    monkeypatch.setattr(oral.passerelle, "appeler_chat", lambda **_: pytest.fail("appel au modèle"))
    assert oral.texte_oral(SimpleNamespace(), 1).texte == echange.texte_oral


def test_ca7_une_coupure_renvoie_a_l_ecran_sans_depasser(monkeypatch):
    long = "Une phrase assez longue pour le carnet. " * 20
    coupe = oral.couper_et_renvoyer(long.strip(), 120)
    assert coupe.endswith("carnet. Le détail est à l'écran.") and len(coupe) <= 120
    assert oral.couper_et_renvoyer("Court.", 120) == "Court."
    assert oral.FIN_ORALE not in oral.repli_proposition("Proposition : récolte de 2 kg", 300)


# ── Historique, MCP ─────────────────────────────────────────────────────────
def test_ca4_les_liens_survivent_au_rechargement_et_le_modele_ne_les_relit_pas():
    messages = ({"role": "user", "content": "q"},
                {"role": "assistant", "content": "r", svc_fil.CLE_LIENS: [{"url": "u", "libelle": "l"}]})
    tour = svc_fil.TourFil("q", "r", None, messages=messages)
    assert svc_fil.CLE_LIENS not in json.dumps(tour.en_messages())


def test_ca4_repondre_range_les_liens_et_le_resume_avec_l_echange(db, patisson, monkeypatch):
    tour = svc_boucle.TourBoucle(phrase="q", texte="r", messages=[{"role": "assistant", "content": "r"}],
                                 liens=[{"url": "u", "libelle": "l", "sous": "r"}], resume_parle="Résumé.")
    notes = {}
    monkeypatch.setattr(svc_fil, "charger", lambda *a: svc_fil.Fil())
    monkeypatch.setattr(svc_fil, "etat_des_cartes", lambda *a: [])
    monkeypatch.setattr(svc_boucle, "jouer_tour", lambda *a, **k: tour)
    monkeypatch.setattr(svc_boucle, "_parcelles_du_potager", lambda ctx: ())
    monkeypatch.setattr(svc_fil, "noter_tour", lambda ctx, p, t, m, **k: notes.update(messages=m, **k))
    svc_boucle.repondre(patisson.ctx, "q", canal="pwa")
    assert notes["messages"][-1][svc_fil.CLE_LIENS] == tour.liens
    assert notes["texte_oral"] == "Résumé." and svc_fil.CLE_LIENS not in tour.messages[-1]


def test_ca4_l_historique_rend_les_liens_des_seuls_echanges_qui_en_ont(monkeypatch):
    echanges = ((1, SimpleNamespace(texte="a", resume="ancienne", ts=0)),
                (2, SimpleNamespace(texte="b", resume="neuve", ts=0)))
    monkeypatch.setattr(svc_conversations, "recents_avec_id", lambda ctx: echanges)
    monkeypatch.setattr(svc_conversations, "liens_des", lambda ctx, ids, cle: {2: [{"url": "u", "libelle": "l"}]})
    monkeypatch.setattr(svc_echange.svc_distribution, "messages_du_jardinier", lambda ctx: [])
    monkeypatch.setattr(svc_echange, "cartes_en_cours", lambda ctx: [])
    monkeypatch.setattr(svc_echange.svc_deux_canaux, "telegram_lie", lambda u: True)
    monkeypatch.setattr(svc_echange.svc_deux_canaux, "invitation_telegram", lambda u: None)
    lus = svc_echange.historique(SimpleNamespace(user_id=1, potager_id=1))["echanges"]
    assert "liens" not in lus[0] and lus[1]["liens"][0]["url"] == "u"


def test_ca8_les_liens_de_telegram_et_des_assistants_ne_changent_pas(db, patisson):
    donnees = _repondre(db, patisson)
    assert all(set(l) == {"url", "libelle"} for l in donnees["liens"])
    assert [l["libelle"] for l in donnees["liens"]] == ["Ouvrir la saison 2026",
                                                        "Passer en revue les cultures à clore"]


# ── Note à la clôture ───────────────────────────────────────────────────────
def _a_clore(db, g):
    return cloture_saison.lire_revue(db, g.ctx, JOUR)["cultures"][0]["id"]


def _fin(db):
    from database.models import Evenement
    return db.query(Evenement).filter(Evenement.type_action == "fin_culture").order_by(Evenement.id.desc()).first()


def test_ca11_mot_automatique_et_note():
    assert cloture_saison._commentaire(True, ["radis creux, semer plus tôt"]) == (
        "Récoltée en entier : radis creux, semer plus tôt")
    assert cloture_saison._commentaire(False, ["à refaire"]) == "à refaire"
    assert cloture_saison._commentaire(True, [""]) == "Récoltée en entier"
    assert cloture_saison._commentaire(False, [""]) is None


def test_ca11_ca12_la_note_est_ecrite_et_lue_dans_la_fiche_bilan(db, patisson):
    ident = _a_clore(db, patisson)
    cloture_saison.clore(db, patisson.ctx, [{"id": ident, "note": "  chair farineuse  "}], JOUR)
    assert _fin(db).commentaire == "chair farineuse"
    from app.services import bilan_saison
    serie, parcelle = (int(x) for x in ident.split("-"))
    fiche = bilan_saison.culture_de_saison(db, patisson.ctx, ident, JOUR)
    assert any(e["commentaire"] == "chair farineuse" for e in fiche["gestes"])


def test_ca13_note_trop_longue_refusee_avec_sa_limite_sans_rien_ecrire(db, patisson):
    ident = _a_clore(db, patisson)
    with pytest.raises(cloture_saison.ClotureRefusee, match="200 au plus"):
        cloture_saison.clore(db, patisson.ctx, [{"id": ident, "note": "x" * 201}], JOUR)
    assert _fin(db) is None or "x" * 201 not in (_fin(db).commentaire or "")


def test_ca13_la_route_accepte_la_note():
    from app.api.main import ClotureChoix
    assert ClotureChoix(id="1-1", note="ok").note == "ok"
