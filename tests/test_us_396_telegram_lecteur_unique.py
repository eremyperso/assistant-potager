"""[US-396] Telegram, texte ou voix : un seul lecteur.

Modèle factice (aucun appel payant), base SQLite en mémoire, phrases inventées ici (CA17). Telegram est simulé.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app import config
from app.bot import aide, etat as bot_etat, lecteur, messages
from app.services.context import TenantContext, set_current_context
from app.services.operations import contrat, moteur, verification
from database.models import Evenement, Parcelle, Proposition
from llm import passerelle
from llm.passerelle import LLMIndisponibleError
from tests.test_us_395_moteur_court import (ACCORD, JOUR, base, case, demander, modele, noter, op, poser,  # noqa: F401
                                            reponse)

CTX = TenantContext(user_id=1, potager_id=1, role="owner")
HORS_QUESTION = (contrat.HORS_CARNET, {"nature": "question"})
HORS_BAVARDAGE = (contrat.HORS_CARNET, {"nature": "bavardage"})
PLANTATION = op("plantation", "poireau", "Planche nord", 6, origine="achete", jour=None)


# ═════════════════════════════════════════════════════════════════════════════
# Telegram simulé
# ═════════════════════════════════════════════════════════════════════════════
class Envoi:
    """Un message du bot : son texte, ses boutons, et ses réécritures."""

    def __init__(self, fil: list, texte: str, boutons=None):
        self.fil, self.texte, self.boutons, self.supprime = fil, texte, boutons, False

    async def edit_text(self, texte, reply_markup=None, **_):
        self.texte, self.boutons = texte, reply_markup

    async def delete(self):
        self.supprime = True


class Fil(list):
    async def repondre(self, texte, reply_markup=None, **_):
        envoi = Envoi(self, texte, reply_markup)
        self.append(envoi)
        return envoi

    @property
    def visibles(self) -> list[str]:
        return [e.texte for e in self if not e.supprime]


def message(fil: Fil, texte: str = ""):
    return SimpleNamespace(text=texte, message_id=1, reply_to_message=None, reply_text=fil.repondre)


def update_de(fil: Fil, texte: str):
    msg = message(fil, texte)
    return SimpleNamespace(message=msg, effective_message=msg, callback_query=None,
                           effective_user=SimpleNamespace(id=1, first_name="Essai"),
                           effective_chat=SimpleNamespace(id=1))


@pytest.fixture
def fil():
    return Fil()


@pytest.fixture
def tg(base, modele, monkeypatch):
    """Le bot ; tout ce qui lit encore un geste hors du moteur lève s'il est appelé."""

    def interdit(*a, **k):
        raise AssertionError("l'ancien lecteur a lu un geste (CA5)")

    for nom in ("_parse_and_save", "_corr_annuler_dernier", "_corr_start", "_depl_start"):
        monkeypatch.setattr(messages, nom, interdit)
    monkeypatch.setattr(messages, "_verifier_liaison_ou_onboarding", AsyncMock(return_value=True))
    for nom in ("proposer_rappel", "proposer_bilan", "proposer_derniere", "send_voice_reply"):
        monkeypatch.setattr(lecteur, nom, AsyncMock())
    monkeypatch.setattr(lecteur, "reprendre_reponse", lambda update, texte: texte)
    monkeypatch.setattr(messages, "phrase_de_carnet", AsyncMock(return_value=False))
    set_current_context(CTX)
    for nom, valeur in vars(bot_etat).items():
        if nom.endswith("_PENDING") and isinstance(valeur, dict):
            valeur.clear()
    yield SimpleNamespace(base=base, modele=modele, bot=SimpleNamespace(user_data={}))
    set_current_context(None)


def ecrire(tg, fil, texte):
    asyncio.run(messages.handle_text(update_de(fil, texte), tg.bot))
    return fil


def dicter(tg, fil, texte, monkeypatch):
    """Un vocal : téléchargement et transcription simulés, le reste est le vrai `handle_voice`."""
    monkeypatch.setattr(passerelle, "transcrire", lambda **k: SimpleNamespace(texte=texte))
    update = update_de(fil, "")
    update.message.voice = SimpleNamespace(get_file=AsyncMock(
        return_value=SimpleNamespace(download_to_drive=AsyncMock())))
    asyncio.run(messages.handle_voice(update, tg.bot))
    return fil


def boutons(envoi) -> dict[str, str]:
    return {b.text: b.callback_data for rangee in envoi.boutons.inline_keyboard for b in rangee}


def appuyer(tg, fil, envoi, libelle):
    donnees = next(d for t, d in boutons(envoi).items() if libelle in t)

    async def retirer(reply_markup=None):
        envoi.boutons = reply_markup

    query = SimpleNamespace(data=donnees, answer=AsyncMock(), edit_message_reply_markup=retirer,
                            message=SimpleNamespace(reply_text=fil.repondre, edit_text=envoi.edit_text))
    update = SimpleNamespace(message=None, callback_query=query, effective_message=query.message,
                             effective_user=SimpleNamespace(id=1), effective_chat=SimpleNamespace(id=1))
    asyncio.run(lecteur.lecture_cb(update, tg.bot))
    return fil


@pytest.fixture(autouse=True)
def jardinier_du_clic(monkeypatch):
    monkeypatch.setattr(lecteur, "_jardinier_au_clic", lambda update: 1)
    monkeypatch.setattr(lecteur, "_contexte_sur", lambda user_id, potager_id: CTX if potager_id == 1 else None)


def gestes(tg):
    with tg.base() as db:
        return db.query(Evenement).order_by(Evenement.id).all()


def parcelle_de(tg, evenement):
    with tg.base() as db:
        return db.get(Parcelle, evenement.parcelle_id).nom if evenement.parcelle_id else None


# ═════════════════════════════════════════════════════════════════════════════
# Un seul chemin (CA1 à CA5)
# ═════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("phrase", [
    "supprimer gloubi des parages", "gloubi puis annuler", "corriger boulga", "godets zinzins", "déplacer zorg",
    "note pour zorg", "annuler", "bilan",
])
def test_us396_ca1_aucun_mot_ne_change_le_chemin(tg, fil, phrase):
    tg.modele.dit(reponse(noter(PLANTATION)))
    ecrire(tg, fil, phrase)
    assert len(tg.modele.recus) == 1 and tg.modele.recus[0]["message_utilisateur"].endswith(phrase)
    assert len(fil.visibles) == 1 and "poireau" in fil.visibles[0] and gestes(tg) == []


def test_us396_ca2_le_vocal_suit_le_chemin_du_texte_et_montre_ce_qui_est_compris(tg, fil, monkeypatch):
    tg.modele.dit(reponse(noter(PLANTATION)), reponse(ACCORD))
    dicter(tg, fil, "gloubi boulga dicté", monkeypatch)
    assert fil.visibles == [fil[0].texte] and fil[0].texte.startswith("🗣 « gloubi boulga dicté »")
    assert "plantation · 6 plants · poireau · Planche nord" in fil[0].texte and gestes(tg) == []

    dicter(tg, fil, "tope là camarade", monkeypatch)       # CA11 : l'accord à la voix
    assert [(e.type_action, e.quantite) for e in gestes(tg)] == [("plantation", 6)]
    assert "C'est noté" in fil.visibles[-1]


def test_us396_ca3_une_question_armee_par_une_commande_recoit_sa_reponse(tg, fil, monkeypatch):
    question = AsyncMock()
    monkeypatch.setattr(messages, "_ask_question", question)
    tg.bot.user_data["mode"] = "ask"                       # posé par /ask ou un bouton
    ecrire(tg, fil, "combien de gloubi")
    question.assert_awaited_once()
    assert tg.modele.recus == []


def test_us396_ca4_une_question_recoit_la_reponse_actuelle(tg, fil, monkeypatch):
    question, distribuer = AsyncMock(), AsyncMock(return_value=SimpleNamespace(resultat=None))
    monkeypatch.setattr(lecteur, "_ask_question", question)
    monkeypatch.setattr(lecteur.svc_orchestrateur, "distribuer", distribuer)
    monkeypatch.setattr(lecteur, "phrase_de_profil", AsyncMock(return_value=False))
    tg.modele.dit(reponse(HORS_QUESTION))
    ecrire(tg, fil, "dis donc, une petite curiosité")
    assert question.await_args.args[1] == "dis donc, une petite curiosité"
    assert fil.visibles == [] and gestes(tg) == []


def test_us396_ca4_ca5_un_aiguillage_geste_de_l_ancien_interpreteur_n_ecrit_rien(tg, fil, monkeypatch):
    aiguillage = lecteur.svc_interpreteur.Aiguillage(vers=lecteur.svc_interpreteur.VERS_GESTE)
    monkeypatch.setattr(lecteur.svc_orchestrateur, "distribuer",
                        AsyncMock(return_value=SimpleNamespace(resultat=aiguillage)))
    monkeypatch.setattr(lecteur, "phrase_de_profil", AsyncMock(return_value=False))
    tg.modele.dit(reponse(HORS_BAVARDAGE))
    ecrire(tg, fil, "bien le bonsoir")
    assert fil.visibles == [lecteur.MSG_PAS_UN_GESTE] and gestes(tg) == []


@pytest.mark.parametrize("sous_commande,ecarte", [("corriger", True), ("annuler", True), ("autre", False)])
def test_us396_ca5_l_ancien_interpreteur_ne_touche_pas_a_un_geste(sous_commande, ecarte):
    proposition = SimpleNamespace(commande=lecteur.svc_corrections.COMMANDE, sous_commande=sous_commande)
    assert lecteur._touche_un_geste(proposition) is ecarte
    assert lecteur._touche_un_geste(SimpleNamespace(proposition=proposition)) is ecarte
    assert lecteur._touche_un_geste(SimpleNamespace(etapes=(proposition,))) is ecarte


# ═════════════════════════════════════════════════════════════════════════════
# La carte (CA6 à CA15)
# ═════════════════════════════════════════════════════════════════════════════
def test_us396_ca6_ca10_une_seule_carte_complete_avec_ses_deux_boutons(tg, fil):
    tg.modele.dit(reponse(noter(PLANTATION, op("arrosage", parcelle="Planche sud", note="eau de pluie", jour=None))))
    ecrire(tg, fil, "gloubi boulga numéro un")
    assert len(fil.visibles) == 1
    carte = fil[0]
    for morceau in ("plantation", "6 plants", "poireau", "Planche nord", "arrosage", "Planche sud", "note : eau de pluie",
                    "rien n'est encore noté", "60 secondes"):
        assert morceau in carte.texte
    assert set(boutons(carte)) == {"✅ Confirmer", "✖️ Annuler"}


def test_us396_ca7_deduit_et_inconnu_sont_dits(tg, fil):
    tg.modele.dit(reponse(noter(
        {"type": "semis", "culture": "poireau", "parcelle": case("Planche nord"),
         "variete": {"source": "inconnue"}, "date": case(JOUR.isoformat(), "deduite")})))
    ecrire(tg, fil, "gloubi boulga numéro un")
    assert "quantité inconnue" in fil[0].texte and "variété inconnue" in fil[0].texte
    assert "déduit : date" in fil[0].texte


def test_us396_ca6_le_lot_des_plants_est_montre(tg, fil):
    semis = poser(tg.base, "semis", "chou", "serre", 30, "graines", numero_lot=4)
    poser(tg.base, "mise_en_godet", "chou", "serre", 20, "plants", nb_plants_godets=20, origine_graines_id=semis)
    tg.modele.dit(reponse(noter(op("plantation", "chou", "Planche nord", 8, jour=None))))
    ecrire(tg, fil, "gloubi boulga numéro un")
    assert "lot 4 (serre)" in fil[0].texte


def test_us396_ca8_ca10_le_choix_manquant_est_propose_en_boutons_puis_ecrit(tg, fil):
    tg.modele.dit(reponse(noter(op("semis", "poireau", quantite=12, unite="graines", jour=None))),
                  reponse(demander("Semé où ?")))
    ecrire(tg, fil, "gloubi boulga numéro un")
    carte = fil[0]
    assert "❓" in carte.texte and "Semé où ?" in carte.texte
    assert {"serre", "Planche nord", "Planche sud", "✖️ Annuler"} == set(boutons(carte))

    appuyer(tg, fil, carte, "Planche sud")                  # sans appel au modèle
    assert len(tg.modele.recus) == 2 and gestes(tg) == []
    assert "Planche sud" in carte.texte and "✅ Confirmer" in boutons(carte)

    appuyer(tg, fil, carte, "Confirmer")
    assert [(e.type_action, parcelle_de(tg, e)) for e in gestes(tg)] == [("semis", "Planche sud")]
    assert "C'est noté" in carte.texte and carte.boutons is None


def test_us396_ca9_recolte_au_dela_du_stock_proposee_avec_signalement(tg, fil):
    poser(tg.base, "plantation", "poireau", "Planche nord", 3)
    tg.modele.dit(reponse(noter(op("recolte", "poireau", "Planche nord", 9, jour=None))))
    ecrire(tg, fil, "gloubi boulga numéro un")
    assert "⚠️" in fil[0].texte and "✅ Confirmer" in boutons(fil[0])


def test_us396_ca12_l_ancienne_carte_n_ecrit_rien_et_le_dit(tg, fil):
    tg.modele.dit(reponse(noter(PLANTATION)),
                  reponse(noter({**PLANTATION, "quantite": case(4, unite="plants"), contrat.REPREND: 1})))
    ecrire(tg, fil, "gloubi boulga numéro un")
    ancienne = fil[0]
    ecrire(tg, fil, "ah non, pas tant que ça")
    nouvelle = fil[-1]
    assert "4 plants" in nouvelle.texte

    appuyer(tg, fil, ancienne, "Confirmer")
    assert gestes(tg) == [] and fil.visibles[-1] == lecteur.MSG_CARTE_PERIMEE and ancienne.boutons is None
    appuyer(tg, fil, nouvelle, "Confirmer")
    assert [e.quantite for e in gestes(tg)] == [4]


def test_us396_ca10_annuler_au_bouton(tg, fil):
    tg.modele.dit(reponse(noter(PLANTATION)))
    ecrire(tg, fil, "gloubi boulga numéro un")
    appuyer(tg, fil, fil[0], "Annuler")
    assert gestes(tg) == [] and moteur.AVIS_ABANDON in fil[0].texte and fil[0].boutons is None


def test_us396_ca11_un_effacement_attend_le_bouton(tg, fil):
    identifiant = poser(tg.base, "arrosage", None, "Planche sud", jour=JOUR)
    tg.modele.dit(reponse(noter({"type": "annulation", "cibles": [f"G{identifiant}"]})), reponse(ACCORD))
    ecrire(tg, fil, "gloubi boulga numéro un")
    ecrire(tg, fil, "tope là camarade")
    assert len(gestes(tg)) == 1 and moteur.AVIS_BOUTON in fil.visibles[-1]
    appuyer(tg, fil, fil[-1], "Confirmer")
    assert gestes(tg) == []


def test_us396_ca13_apres_l_accord_le_note_et_le_non_note(tg, fil):
    tg.modele.dit(reponse(noter(PLANTATION, op("semis", "poireau", quantite=12, unite="graines", jour=None))),
                  reponse(demander("Semé où ?")), reponse(ACCORD))
    ecrire(tg, fil, "gloubi boulga numéro un")
    ecrire(tg, fil, "tope là camarade")
    compte_rendu = fil.visibles[-1]
    assert "C'est noté" in compte_rendu and "Pas encore noté" in compte_rendu and "Semé où ?" in compte_rendu
    assert [e.type_action for e in gestes(tg)] == ["plantation"]
    lecteur.proposer_rappel.assert_awaited_once()


@pytest.mark.parametrize("geste", ["arrosage", "desherbage", "paillage", "binage"])
def test_us396_ca14_sans_parcelle_le_geste_la_demande(tg, fil, geste):
    tg.modele.dit(reponse(noter(op(geste, jour=None))), reponse(demander("Sur quelle parcelle ?")))
    ecrire(tg, fil, "gloubi boulga numéro un")
    assert "Sur quelle parcelle ?" in fil[0].texte and "✅ Confirmer" not in boutons(fil[0])
    assert {"serre", "Planche nord", "Planche sud"} <= set(boutons(fil[0]))


def test_us396_ca14_plusieurs_cultures_dans_le_message(tg, fil):
    poser(tg.base, "plantation", "poireau", "Planche nord", 6)
    poser(tg.base, "plantation", "chou", "Planche nord", 4)
    poser(tg.base, "plantation", "chou", "Planche sud", 4)
    tg.modele.dit(reponse(noter(op("arrosage", "poireau", jour=None), op("arrosage", "chou", jour=None))),
                  reponse(demander("Et le chou ?")))
    ecrire(tg, fil, "gloubi boulga numéro un")
    carte = fil[0].texte
    assert "poireau · Planche nord" in carte and "parcelle" in carte      # un seul endroit : posé, et dit
    assert "arrosage · chou : Sur quelle parcelle ?" in carte             # deux endroits : demandé
    assert {"2 · Planche nord", "2 · Planche sud"} <= set(boutons(fil[0]))


def test_us396_ca14_ne_demande_rien_quand_il_n_y_a_qu_une_parcelle(tg):
    with tg.base() as db:
        db.query(Parcelle).filter(Parcelle.nom != "Planche nord").delete()
        db.commit()
        sorts = verification.verifier(db, CTX, [op("arrosage", jour=None)], JOUR)
    assert [s.sort for s in sorts] == ["prete"]


def test_us396_ca14_un_constat_sur_le_jardin_ne_demande_pas_de_parcelle(tg):
    with tg.base() as db:
        sorts = verification.verifier(db, CTX, [op("observation", note="il a gelé", jour=None)], JOUR)
    assert [s.sort for s in sorts] == ["prete"]


def test_us396_ca15_modele_muet_rien_n_est_note(tg, fil):
    tg.modele.dit(LLMIndisponibleError("panne"))
    ecrire(tg, fil, "gloubi boulga numéro un")
    assert fil.visibles == [moteur.AVIS_INDISPONIBLE] and "Réessayez" in fil.visibles[0] and gestes(tg) == []


def test_us396_ca12_une_demande_trop_vieille_n_ecrit_rien(tg, fil):
    tg.modele.dit(reponse(noter(PLANTATION)))
    ecrire(tg, fil, "gloubi boulga numéro un")
    with tg.base() as db:
        db.query(Proposition).update({"expire_le": datetime.utcnow() - timedelta(seconds=1)})
        db.commit()
    appuyer(tg, fil, fil[0], "Confirmer")
    assert gestes(tg) == [] and moteur.AVIS_PERIMEE in fil[0].texte


def test_us396_ca6_la_cloture_d_un_lot_montre_la_quantite_qui_sera_ecrite(tg, fil):
    semis = poser(tg.base, "semis", "chou", "serre", 30, "graines", numero_lot=4)
    poser(tg.base, "mise_en_godet", "chou", "serre", 20, "plants", nb_plants_godets=20, origine_graines_id=semis)
    tg.modele.dit(reponse(noter(op("cloture_lot", "chou", jour=None, cibles=[f"L{semis}"]))))
    ecrire(tg, fil, "gloubi boulga numéro un")
    assert "20 plants" in fil[0].texte and "lot 4 (serre)" in fil[0].texte and "quantité inconnue" not in fil[0].texte


def test_us396_ca6_le_lot_trouve_par_le_service_est_montre_et_dit_deduit(tg, fil):
    poser(tg.base, "semis", "chou", "serre", 30, "graines", numero_lot=4)
    tg.modele.dit(reponse(noter(op("levee", "chou", quantite=18))))
    ecrire(tg, fil, "gloubi boulga numéro un")
    assert "lot 4 (serre)" in fil[0].texte and "déduit" in fil[0].texte


def test_us396_ca10_un_choix_de_culture_dit_le_lieu_sauf_pour_une_correction():
    choix = {"case": "cibles", "valeur": "C3", "libelle": "chou"}
    fiche = {"type": "arrosage", "parcelle": case("serre")}
    assert "parcelle" not in moteur._avec_le_choix(fiche, choix)
    assert moteur._avec_le_choix({**fiche, "type": "correction"}, choix)["parcelle"] == fiche["parcelle"]
    assert moteur._avec_le_choix({"type": "perte"}, choix)["touche"] == contrat.EN_PLACE
    assert moteur._avec_le_choix({"type": "perte"}, {**choix, "valeur": "L3"})["touche"] == contrat.GODETS
    assert moteur._avec_le_choix({"type": "plantation"}, choix)["origine"] == "godets"
    achat = {"case": "origine", "valeur": "achete", "libelle": "plants achetés"}
    assert moteur._avec_le_choix({"type": "plantation", "cibles": ["L3"]}, achat) == {
        "type": "plantation", "origine": "achete"}


def test_us396_ca11_un_oui_pour_une_commande_en_attente_ne_devient_pas_une_question(tg, fil, monkeypatch):
    question = AsyncMock()
    monkeypatch.setattr(lecteur, "_ask_question", question)
    monkeypatch.setattr(lecteur, "phrase_de_profil", AsyncMock(return_value=False))
    monkeypatch.setattr(lecteur, "_une_commande_attend", lambda contexte: True)
    monkeypatch.setattr(lecteur.svc_orchestrateur, "distribuer",
                        AsyncMock(return_value=SimpleNamespace(resultat=None)))
    tg.modele.dit(reponse(ACCORD))
    ecrire(tg, fil, "tope là camarade")
    question.assert_not_awaited()
    assert fil.visibles == [moteur.AVIS_RIEN_ATTEND]


def test_us396_reponse_a_un_message_spontane_seulement_sans_carte(tg, fil, monkeypatch):
    monkeypatch.setattr(lecteur, "reprendre_reponse", lambda update, texte: "gloubi reformulé")
    tg.modele.dit(reponse(noter(PLANTATION)), reponse(ACCORD))
    ecrire(tg, fil, "gloubi boulga numéro un")
    ecrire(tg, fil, "tope là camarade")
    assert tg.modele.recus[0]["message_utilisateur"].endswith("gloubi reformulé")
    assert tg.modele.recus[1]["message_utilisateur"].endswith("tope là camarade")     # la carte attendait
    assert len(gestes(tg)) == 1


def test_us396_un_incident_ne_laisse_pas_le_jardinier_sans_reponse(tg, fil, monkeypatch):
    def panne(*a, **k):
        raise RuntimeError("base coupée")

    monkeypatch.setattr(moteur, "traiter", panne)
    ecrire(tg, fil, "gloubi boulga numéro un")
    assert fil.visibles == [lecteur.MSG_INCIDENT]


# ═════════════════════════════════════════════════════════════════════════════
# L'aide (CA16) et le branchement
# ═════════════════════════════════════════════════════════════════════════════
def test_us396_ca16_l_aide_dit_la_carte(fil):
    asyncio.run(aide.cmd_help(update_de(fil, "/help"), SimpleNamespace(args=[])))
    assert "Une carte montre tout" in fil[0].texte


def test_us396_les_boutons_de_la_carte_sont_enregistres():
    import inspect

    from app.bot import application

    assert 'CallbackQueryHandler(lecture_cb, pattern=r"^lec:")' in inspect.getsource(application._construire_application)
