"""
tests/test_us344_ecritures_deux_canaux.py — Écrire par le registre, avec carte et confirmation [US-344]
=======================================================================================================
Un bloc par critère d'acceptance (CA1 à CA5) et le scénario Gherkin, joués de bout en bout dans la PWA : le registre
réel, une base SQLite, un modèle TOUJOURS simulé. CA6 (parité mesurée sur le vrai modèle) n'est pas couvert ici : il se
mesure avec `tools/evaluer_compagnon.py`, sur accord ; seule la capacité de la mesure à jouer ces écritures est testée.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from types import SimpleNamespace

import pytest

from app.services import telegram_notify
from app.services.compagnon import boucle as svc_boucle
from app.services.compagnon import decisions as svc_decisions
from app.services.compagnon import echange_pwa as svc_echange
from app.services.compagnon import fil as svc_fil
from app.services.compagnon import gestes_conversation as svc_gestes_dits
from app.services.compagnon import propositions as svc_propositions
from app.services.context import TenantContext
from database.models import CultureConfig, Evenement, Parcelle, Proposition
from llm import passerelle
from tests.test_us290_serveur_mcp import fabrique, jardin  # noqa: F401 — fixtures partagées
from tests.test_us342_boucle_compagnon import ModeleScripte, _appel, _reponse, pwa  # noqa: F401
from tools.jeu_evaluation import moteurs


@pytest.fixture
def potager(pwa, monkeypatch):  # noqa: F811
    """La planche sud porte 12 pieds de haricot (reproductrice) et 20 laitues (végétative), plantés il y a 30 jours."""
    jour = datetime.combine(date.today() - timedelta(days=30), datetime.min.time())
    with pwa.fabrique() as db:
        planche = db.query(Parcelle).filter(Parcelle.nom == "Planche sud").one()
        planche.nb_rangs, planche.nom_normalise = 2, "planchesud"
        db.add_all([CultureConfig(nom="haricot", type_organe_recolte="reproducteur"),
                    CultureConfig(nom="laitue", type_organe_recolte="végétatif")])
        for culture, quantite in (("haricot", 12), ("laitue", 20)):
            db.add(Evenement(type_action="plantation", culture=culture, quantite=quantite, unite="plants", date=jour,
                             potager_id=pwa.ctx.potager_id, parcelle_id=planche.id))
        db.commit()

    def dire(phrase: str, *reponses, ctx=None):
        """Une phrase dans la PWA ; rend la réponse et le modèle simulé (ses appels)."""
        modele = ModeleScripte(*reponses)
        monkeypatch.setattr(passerelle, "appeler_chat_outils", modele)
        return svc_echange.repondre(ctx or pwa.ctx, phrase), modele

    return SimpleNamespace(**vars(pwa), dire=dire)


def _confirmer(numero: int, reponse: str = "accord", **arguments):
    return _appel("confirmer_proposition", proposition=numero, reponse_du_jardinier=reponse, **arguments)


def _nb(potager, **filtre) -> int:
    with potager.fabrique() as db:
        return db.query(Evenement).filter_by(**filtre).count()


def _etat(potager, numero: int) -> str:
    with potager.fabrique() as db:
        return db.get(Proposition, numero).etat


def _parcelle(potager, nom: str):
    with potager.fabrique() as db:
        return db.query(Parcelle).filter(Parcelle.nom == nom).first()


def _recolte(culture="haricot", quantite=800, unite="g", **plus):
    return _appel("proposer_geste", type="recolte", culture=culture, quantite=quantite, unite=unite, **plus)


def _carte_de_recolte(potager) -> dict:
    reponse, _ = potager.dire("ce matin, 800 g de haricots ramassés", _reponse(_recolte()), _reponse(texte="Voilà."))
    return reponse.propositions[0]


def _carte_de_commande(potager, phrase="passe la planche sud à 3 rangs", **donnees) -> dict:
    donnees = donnees or {"nom": "Planche sud", "nb_rangs": 3}
    reponse, _ = potager.dire(phrase, _reponse(_appel("proposer_commande", commande="parcelle modifier", arguments=donnees)),
                              _reponse(texte="Voilà."))
    return reponse.propositions[0]


def _lu_par_le_modele(modele) -> str:
    return modele.appels[-1]["historique"][-1]["content"]


# ═════════════════════════════════════════════════════════════════════════════
# CA1 — un geste, une commande : proposés, jamais écrits avant l'accord
# ═════════════════════════════════════════════════════════════════════════════
def test_ca1_un_geste_et_une_commande_sont_ranges_sans_rien_ecrire(potager):
    avant = _nb(potager)
    geste, commande = _carte_de_recolte(potager), _carte_de_commande(potager)
    assert geste["nature"] == svc_propositions.NATURE_GESTE and commande["nature"] == svc_propositions.NATURE_COMMANDE
    assert geste["confirmable"] and commande["confirmable"]
    assert _nb(potager) == avant and _parcelle(potager, "Planche sud").nb_rangs == 2
    with potager.fabrique() as db:
        assert {l.canal for l in db.query(Proposition).all()} == {svc_propositions.CANAL_PWA}


def test_ca1_le_jardinier_lit_ce_qui_change_ecrit_par_l_application(potager):
    reponse, _ = potager.dire(
        "passe la planche sud à 3 rangs",
        _reponse(_appel("proposer_commande", commande="parcelle modifier", arguments={"nom": "Planche sud", "nb_rangs": 3})),
        _reponse(texte="C'est fait !"))
    assert "2 rangs → 3 rangs" in reponse.texte and "Rien n'est fait avant ta confirmation." in reponse.texte
    assert "C'est fait" not in reponse.texte and reponse.vers == svc_echange.VERS_COMMANDE


@pytest.mark.parametrize("sorte", ["chaude", "froide"])
def test_ca1_creer_une_pepiniere_chaude_ou_froide(potager, sorte):
    reponse, _ = potager.dire(
        f"il me faudrait une pépinière {sorte}, appelle-la Nurserie",
        _reponse(_appel("proposer_commande", commande="parcelle ajouter",
                        arguments={"nom": "Nurserie", "est_pepiniere": True, "type_pepiniere": sorte})),
        _reponse(texte="Voilà."))
    carte = reponse.propositions[0]
    assert carte["nature"] == svc_propositions.NATURE_PLAN and _parcelle(potager, "Nurserie") is None
    potager.dire("entendu, crée-la", _reponse(_confirmer(carte["id"])), _reponse(texte="ok"))
    creee = _parcelle(potager, "Nurserie")
    assert creee.est_pepiniere and creee.type_pepiniere == sorte and creee.potager_id == potager.ctx.potager_id


def test_ca1_le_modele_lit_les_caracteristiques_possibles():
    [outil] = [s for s in svc_boucle.schemas_des_outils() if s["function"]["name"] == "proposer_commande"]
    description = outil["function"]["parameters"]["properties"]["arguments"]["description"]
    for attendu in ("est_pepiniere", "type_pepiniere (chaude / froide)", "longueur_m (nombre)", "exposition ("):
        assert attendu in description
    assert "proposer_correction" in svc_boucle.CAPACITES_ECARTEES   # US-345


def test_ca1_une_commande_en_remplace_une_autre_et_le_dit(potager):
    premiere = _carte_de_commande(potager)
    reponse, _ = potager.dire(
        "plutôt 5 rangs sur la planche sud",
        _reponse(_appel("proposer_commande", commande="parcelle modifier", arguments={"nom": "Planche sud", "nb_rangs": 5})),
        _reponse(texte="Voilà."))
    assert _etat(potager, premiere["id"]) == svc_propositions.ETAT_REMPLACEE
    assert "remplace la précédente" in reponse.texte and "3" in reponse.texte


def test_ca1_un_lecteur_ne_propose_ni_ne_confirme(potager):
    carte = _carte_de_commande(potager)
    lecteur = TenantContext(user_id=potager.ctx.user_id, potager_id=potager.ctx.potager_id, role="lecteur")
    _, modele = potager.dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="Tu es lecteur."), ctx=lecteur)
    assert "lecteur" in _lu_par_le_modele(modele) and _etat(potager, carte["id"]) == "en_attente"


# ═════════════════════════════════════════════════════════════════════════════
# CA2 — le contrôle refuse ou demande ; aucune valeur n'est inventée
# ═════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("phrase, arguments, attendu", [
    ("5 laitues mises en terre, planche lunaire", {"parcelle": "planche lunaire"}, "introuvable"),
    ("5 laitues mises en terre, planche sud, pour après-demain",
     {"parcelle": "Planche sud", "date": (date.today() + timedelta(days=2)).isoformat()}, "Date future refusée"),
])
def test_ca2_parcelle_inconnue_et_date_future_refusees(potager, phrase, arguments, attendu):
    reponse, modele = potager.dire(
        phrase, _reponse(_appel("proposer_geste", type="plantation", culture="laitue", quantite=5, unite="plants", **arguments)),
        _reponse(texte="Je ne peux pas noter cela tel quel."))
    assert attendu in _lu_par_le_modele(modele) and reponse.propositions == []
    with potager.fabrique() as db:
        assert db.query(Proposition).count() == 0


def test_ca2_une_parcelle_inconnue_oriente_vers_sa_creation(potager):
    _, modele = potager.dire(
        "5 laitues mises en terre, planche lunaire",
        _reponse(_appel("proposer_geste", type="plantation", culture="laitue", quantite=5, unite="plants",
                        parcelle="planche lunaire")), _reponse(texte="Elle n'existe pas."))
    assert "proposer_commande « parcelle ajouter »" in _lu_par_le_modele(modele)


def test_ca2_une_quantite_non_dite_est_demandee(potager):
    reponse, _ = potager.dire("les haricots, c'est ramassé", _reponse(_recolte(quantite=3, unite="kg")),
                              _reponse(texte="Tu en as eu 3 kg, c'est ça ?"))
    assert reponse.propositions == [] and "Quelle quantité" in reponse.texte and "3 kg" not in reponse.texte


# ═════════════════════════════════════════════════════════════════════════════
# CA3 — la carte est dans les deux canaux ; une décision ici se lit là-bas
# ═════════════════════════════════════════════════════════════════════════════
@pytest.fixture
def telegram(potager, monkeypatch):
    """Le jardinier a lié Telegram : ce qui y est posté, ce qui y est réécrit."""
    from database.models import User

    postes, reecrits = [], []
    with potager.fabrique() as db:
        db.get(User, potager.ctx.user_id).telegram_chat_id = 4242
        db.commit()

    def envoyer(*args, **kwargs):
        postes.append((args, kwargs))
        return 100 + len(postes)

    monkeypatch.setattr(telegram_notify, "envoyer", envoyer)
    monkeypatch.setattr(telegram_notify, "editer_message", lambda *a, **k: reecrits.append((a, k)) or True)
    return SimpleNamespace(postes=postes, reecrits=reecrits)


@pytest.mark.parametrize("preparer", [_carte_de_recolte, _carte_de_commande])
def test_ca3_la_carte_part_dans_telegram_et_y_est_reecrite_apres_l_accord(potager, telegram, preparer):
    carte = preparer(potager)
    assert len(telegram.postes) == 1 and "Confirmer" in str(telegram.postes) and "Annuler" in str(telegram.postes)
    with potager.fabrique() as db:
        assert db.get(Proposition, carte["id"]).telegram_message_id is not None
    potager.dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="ok"))
    assert telegram.reecrits and "Confirmé" in str(telegram.reecrits[-1])


def test_ca3_confirmee_dans_telegram_un_accord_ici_ne_refait_rien(potager):
    carte = _carte_de_recolte(potager)
    svc_gestes_dits.confirmer(potager.ctx, carte["id"], canal=svc_propositions.CANAL_TELEGRAM)
    reponse, _ = potager.dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="C'est noté."))
    assert _nb(potager, type_action="recolte") == 1
    assert "Telegram" in reponse.texte and "rien n'est refait" in reponse.texte


# ═════════════════════════════════════════════════════════════════════════════
# CA4 — confirmer ou abandonner par une phrase
# ═════════════════════════════════════════════════════════════════════════════
def test_gherkin_une_recolte_confirmee_par_une_phrase(potager):
    carte = _carte_de_recolte(potager)
    assert _nb(potager, type_action="recolte") == 0
    reponse, _ = potager.dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="Bravo !"))
    assert _nb(potager, type_action="recolte") == 1
    assert reponse.vers == svc_echange.VERS_DECISION and reponse.texte.startswith("✅ Confirmé") and "haricot" in reponse.texte
    [decidee] = reponse.propositions
    assert decidee["id"] == carte["id"] and decidee["etat"] == "confirmee" and not decidee["confirmable"]
    assert decidee["enregistres"] and decidee["erreur"] is None


def test_ca4_laisser_tomber_n_ecrit_rien(potager):
    carte = _carte_de_recolte(potager)
    reponse, _ = potager.dire("bah, oublie", _reponse(_appel("abandonner_proposition", proposition=carte["id"])),
                              _reponse(texte="Entendu."))
    assert reponse.texte == svc_decisions.TEXTE_ABANDONNEE and _etat(potager, carte["id"]) == "abandonnee"
    assert _nb(potager, type_action="recolte") == 0


def test_ca4_une_commande_se_confirme_par_une_phrase(potager):
    carte = _carte_de_commande(potager)
    reponse, _ = potager.dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="ok"))
    assert reponse.texte.startswith("✅") and _parcelle(potager, "Planche sud").nb_rangs == 3


def test_ca4_la_carte_du_tour_meme_ne_se_confirme_pas(potager):
    """Le modèle propose puis confirme dans la foulée : le jardinier n'a rien lu."""
    modele = [_reponse(_recolte())]

    class Enchaine(ModeleScripte):
        def __call__(self, **arguments):
            reponse = super().__call__(**arguments)
            if len(self.appels) == 2:
                [numero] = _numeros(potager)
                return _reponse(_confirmer(numero))
            return reponse

    enchaine = Enchaine(*modele, _reponse(texte="-"), _reponse(texte="Voilà."))
    from unittest.mock import patch
    with patch.object(passerelle, "appeler_chat_outils", enchaine):
        reponse = svc_echange.repondre(potager.ctx, "800 g de haricots ramassés, note et confirme")
    assert _nb(potager, type_action="recolte") == 0 and svc_boucle.TEXTE_CARTE_PAS_VUE in _lu_par_le_modele(enchaine)
    assert reponse.propositions[0]["confirmable"]


def _numeros(potager) -> list[int]:
    with potager.fabrique() as db:
        return [l.id for l in db.query(Proposition).order_by(Proposition.id).all()]


def test_ca4_une_carte_jamais_montree_ici_ne_se_confirme_pas(potager):
    """Préparée par un assistant extérieur : elle attend, mais le jardinier ne l'a pas lue dans la conversation."""
    item = {"action": "recolte", "culture": "haricot", "quantite": 5, "unite": "kg", "parcelle": "Planche sud",
            "date": date.today().isoformat()}
    geste = svc_gestes_dits.proposer(potager.ctx, [item], "[Claude via MCP]", canal="mcp", client="Claude")
    _, modele = potager.dire("entendu", _reponse(_confirmer(geste.id)), _reponse(texte="De quoi parles-tu ?"))
    assert "rien n'est fait" in _lu_par_le_modele(modele)
    assert _etat(potager, geste.id) == "en_attente" and _nb(potager, type_action="recolte") == 0


def test_ca4_la_carte_d_un_autre_jardinier_ou_d_un_autre_potager_est_hors_d_atteinte(potager):
    carte = _carte_de_recolte(potager)
    from app.services.capacites import registre
    with potager.fabrique() as db:
        for ctx in (TenantContext(user_id=potager.ctx.user_id + 1, potager_id=potager.ctx.potager_id, role="owner"),
                    TenantContext(user_id=potager.ctx.user_id, potager_id=potager.ctx.potager_id + 1, role="owner")):
            with pytest.raises(registre.RefusCapacite) as refus:
                registre.appeler(db, ctx, "confirmer_proposition", {"proposition": carte["id"]})
            assert refus.value.motif == "introuvable"
            assert svc_fil.charger(ctx).cartes_montrees == ()
    assert _nb(potager, type_action="recolte") == 0


@pytest.mark.parametrize("declare, lu", [("change_une_valeur", svc_boucle.TEXTE_CARTE_CHANGEE),
                                         ("pas_clair", svc_boucle.TEXTE_SANS_ACCORD), ("", svc_boucle.TEXTE_SANS_ACCORD)])
def test_ca4_sans_accord_declare_rien_n_est_confirme(potager, declare, lu):
    carte = _carte_de_recolte(potager)
    _, modele = potager.dire("hmm", _reponse(_confirmer(carte["id"], declare)), _reponse(texte="Dis-moi."))
    assert lu in _lu_par_le_modele(modele)
    assert _etat(potager, carte["id"]) == "en_attente" and _nb(potager, type_action="recolte") == 0


def test_ca4_confirmer_et_reproposer_le_meme_geste_c_est_le_changer(potager):
    """« entendu mais 900 g » lu comme un accord ET une nouvelle récolte : l'ancienne valeur n'est jamais écrite."""
    carte = _carte_de_recolte(potager)
    reponse, _ = potager.dire("entendu mais 900 g", _reponse(_confirmer(carte["id"]), _recolte(quantite=900)),
                              _reponse(texte="Voilà."))
    assert _nb(potager, type_action="recolte") == 0 and _etat(potager, carte["id"]) == "remplacee"
    assert reponse.propositions[-1]["items"][0]["quantite"] == 900


def test_ca4_accepter_et_dicter_un_autre_geste_dans_la_meme_phrase(potager):
    """L'accord se joue avant la nouvelle carte, même si le modèle les donne dans l'autre ordre."""
    carte = _carte_de_recolte(potager)
    reponse, _ = potager.dire("entendu, et 4 laitues coupées aussi",
                              _reponse(_recolte("laitue", 4, "plants"), _confirmer(carte["id"])), _reponse(texte="Voilà."))
    assert _nb(potager, type_action="recolte", culture="haricot") == 1
    assert [c["etat"] for c in reponse.propositions] == ["confirmee", "en_attente"] and reponse.vers == svc_echange.VERS_GESTE
    assert "✅ Confirmé" in reponse.texte and "J'ai préparé" in reponse.texte


@pytest.mark.parametrize("destruction", ["supprimer", "hors_service"])
def test_ca4_une_action_destructrice_ne_se_confirme_qu_au_bouton(potager, destruction):
    from app.services import interpreteur_commandes as svc_interpreteur
    from app.services.menu_commandes import FORMES_DICTABLES

    cle, valeurs = {"supprimer": (("parcelle", "supprimer"), {"nom": "Planche sud"}),
                    "hors_service": (("parcelle", "modifier"), {"nom": "Planche sud", "modification": "actif=non"})}[destruction]
    forme = next(f for f in FORMES_DICTABLES if f.cle == cle)
    commande = svc_interpreteur._construire_commande(forme, valeurs, svc_interpreteur.ORIGINE_AGENT, 1.0, "")
    svc_echange._noter(potager.ctx, "retire la planche sud", svc_echange._proposer_une_commande(potager.ctx, commande, "Voici."),
                       proposition_id=_numeros(potager)[-1])
    [numero] = _numeros(potager)
    reponse, _ = potager.dire("entendu", _reponse(_confirmer(numero)), _reponse(texte="C'est supprimé."))
    assert reponse.texte == svc_decisions.TEXTE_BOUTON_SEUL and _etat(potager, numero) == "en_attente"
    assert _parcelle(potager, "Planche sud").actif is True
    assert [c["id"] for c in reponse.propositions] == [numero]      # remontrée, avec son bouton


def test_ca4_une_carte_posee_par_un_raccourci_se_confirme_aussi(potager):
    """Sans appel d'outil dans le fil, le numéro de la carte est donné au modèle par l'application."""
    with potager.fabrique() as db:
        planche = db.query(Parcelle).filter(Parcelle.nom == "Planche sud").one().id
    carte = svc_echange.repondre(potager.ctx, "arrosé", contexte={"parcelle_id": planche, "culture": "haricot"},
                                 raccourci="arrose").propositions[0]
    _, modele = potager.dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="ok"))
    assert f"carte n°{carte['id']}" in modele.appels[0]["historique"][-1]["content"]
    assert _nb(potager, type_action="arrosage") == 1


def test_ca4_une_panne_apres_l_accord_ne_cache_pas_ce_qui_est_ecrit(potager):
    carte = _carte_de_recolte(potager)
    reponse, _ = potager.dire("entendu", _reponse(_confirmer(carte["id"])), passerelle.QuotaLLMDepasseError("429"))
    assert reponse.texte.startswith("✅ Confirmé") and _nb(potager, type_action="recolte") == 1


def test_ca4_a_la_borne_un_accord_deja_joue_est_dit(potager):
    carte = _carte_de_recolte(potager)
    reponse, _ = potager.dire("entendu", _reponse(_confirmer(carte["id"])), *[_reponse(_appel("voir_plan")) for _ in range(8)])
    assert "✅ Confirmé" in reponse.texte and "Rien n'a été noté" not in reponse.texte


def test_ca4_une_carte_expiree_ne_s_ecrit_pas(potager):
    carte = _carte_de_recolte(potager)
    with potager.fabrique() as db:
        db.get(Proposition, carte["id"]).expire_le = datetime.utcnow() - timedelta(minutes=1)
        db.commit()
    potager.dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="Trop tard."))
    assert _nb(potager, type_action="recolte") == 0


# ═════════════════════════════════════════════════════════════════════════════
# CA4b — une valeur avancée n'entre qu'acceptée ; une question ne tourne pas en rond
# ═════════════════════════════════════════════════════════════════════════════
def _planter_laitues(quantite=8):
    return _appel("proposer_geste", type="plantation", culture="laitue", quantite=quantite, unite="plants",
                  parcelle="Planche sud")


def test_ca4b_une_valeur_avancee_n_entre_qu_apres_l_accord(potager):
    reponse, _ = potager.dire("des laitues mises en terre planche sud hier", _reponse(_planter_laitues()),
                              _reponse(texte="Tu en as mis 8, ça te va ?"))
    assert reponse.propositions == []
    potager.dire("attends voir", _reponse(texte="Tu en as mis 8, ça te va ?"))
    reponse, _ = potager.dire("oui", _reponse(_planter_laitues()), _reponse(texte="Voilà."))
    assert reponse.propositions[0]["items"][0]["quantite"] == 8


def test_ca4b_la_question_sans_reponse_ne_revient_pas(potager):
    sans_quantite = _appel("proposer_geste", type="plantation", culture="laitue", parcelle="Planche sud")
    premiere, _ = potager.dire("des laitues mises en terre planche sud", _reponse(sans_quantite), _reponse(texte="?"))
    question = "Combien de plants de laitue as-tu plantés ?"
    assert question in premiere.texte
    seconde, modele = potager.dire("il fait gris ce matin", _reponse(sans_quantite),
                                   _reponse(texte=f"Oui, le ciel est couvert. {question}"))
    assert svc_boucle.NOTE_QUESTION_DEJA_POSEE in _lu_par_le_modele(modele)
    assert question not in seconde.texte and "le ciel est couvert" in seconde.texte
    assert svc_boucle.TEXTE_PAS_NOTE_SANS_REPONSE in seconde.texte and seconde.propositions == []
    troisieme, _ = potager.dire("6 plants de laitue planche sud", _reponse(_planter_laitues(6)), _reponse(texte="Voilà."))
    assert troisieme.propositions[0]["items"][0]["quantite"] == 6


@pytest.mark.parametrize("phrase, donnees, gardes, retires", [
    ("ajoute la parcelle Verger", {"nom": "Verger", "superficie_m2": 12}, {"nom": "Verger"}, ["superficie_m2=12"]),
    ("ajoute une parcelle", {"nom": "Planche 9"}, {}, ["nom=Planche 9"]),
    ("ajoute la parcelle Verger, 4 m sur 3", {"nom": "Verger", "superficie_m2": 12}, {"nom": "Verger", "superficie_m2": 12}, []),
    ("ajoute la parcelle Verger de 120 cm", {"nom": "Verger", "longueur_m": 1.2}, {"nom": "Verger", "longueur_m": 1.2}, []),
])
def test_ca4b_un_nombre_ou_un_nom_non_dit_n_entre_pas_dans_une_commande(phrase, donnees, gardes, retires):
    ancres, dits = svc_boucle._ancrer_la_commande({"commande": "parcelle ajouter", "arguments": donnees}, phrase, [])
    assert ancres["arguments"] == gardes and dits == retires


def test_ca4b_une_commande_en_plan_est_ancree_etape_par_etape():
    plan = [{"commande": "parcelle ajouter", "arguments": {"nom": "Verger"}},
            {"commande": "parcelle modifier", "arguments": {"nom": "Verger", "modification": "rangs=4 longueur=9"}}]
    ancres, retires = svc_boucle._ancrer_la_commande({"plan": plan}, "ajoute la parcelle Verger avec 4 rangs", [])
    assert ancres["plan"][1]["arguments"] == {"nom": "Verger", "modification": "rangs=4"} and retires == ["longueur=9"]


# ═════════════════════════════════════════════════════════════════════════════
# CA5 — végétatif, reproducteur, fin de vie
# ═════════════════════════════════════════════════════════════════════════════
def _stock(potager, culture: str):
    from app.services.capacites.ecritures import _stock_de
    from database.db import tenant_scope

    with tenant_scope(potager.ctx.potager_id), potager.fabrique() as db:
        return _stock_de(db, potager.ctx, culture)


def _noter(potager, phrase: str, appel) -> None:
    reponse, _ = potager.dire(phrase, _reponse(appel), _reponse(texte="Voilà."))
    [carte] = reponse.propositions
    decision, _ = potager.dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="ok"))
    assert decision.propositions[0]["etat"] == "confirmee", decision.texte


def test_ca5_une_recolte_reproductrice_cumule_sans_toucher_aux_pieds(potager):
    for quantite in (800, 300):
        _noter(potager, f"{quantite} g de haricots ramassés", _recolte(quantite=quantite))
        assert _stock(potager, "haricot").stock_plants == 12
    assert _stock(potager, "haricot").rendement_total == 1.1   # kg


def test_ca5_une_recolte_vegetative_consomme_les_pieds(potager):
    _noter(potager, "5 laitues coupées", _recolte("laitue", 5, "plants"))
    assert _stock(potager, "laitue").stock_plants == 15


def test_ca5_la_fin_de_vie_passe_par_une_perte_ou_une_fin(potager):
    _noter(potager, "2 pieds de haricots grillés par le gel",
           _appel("proposer_geste", type="perte", culture="haricot", quantite=2, unite="plants", cause="gel"))
    assert _stock(potager, "haricot").stock_plants == 10
    _noter(potager, "les haricots sont arrachés, c'est terminé", _appel("proposer_geste", type="fin_culture", culture="haricot"))
    reste = _stock(potager, "haricot")
    assert reste is None or reste.stock_plants == 0


# ═════════════════════════════════════════════════════════════════════════════
# CA6 — non mesuré : seulement ce qu'il faut pour que la mesure puisse se jouer (modèle simulé)
# ═════════════════════════════════════════════════════════════════════════════
def test_ca6_la_mesure_joue_commandes_et_decisions_sans_rien_ecrire(potager):
    numeros = lambda t: t.propositions[-1]["id"]  # noqa: E731
    reponses = [_reponse(_appel("proposer_commande", commande="parcelle ajouter", arguments={"nom": "Verger"})),
                _reponse(texte="Voilà.")]
    m = moteurs.ModeleSimule(reponses)
    moteur = moteurs.MoteurBoucle(potager.ctx, appeler=m, modele_simule=True, ouvrir_session=potager.fabrique)
    premier = moteur.jouer(1, phrase="ajoute la parcelle Verger")
    assert premier.proposition_en_attente and "Verger" in premier.texte
    m._reponses = [_reponse(_confirmer(numeros(premier))), _reponse(texte="ok")]
    second = moteur.jouer(2, phrase="entendu")
    assert second.executions[0]["simule"] and "✅ Confirmé" in second.texte and not second.erreur
    assert [e.etat for e in moteur._traitees] == ["confirmee"]      # pas « remplacée »
    with potager.fabrique() as db:
        assert db.query(Proposition).count() == 0 and db.query(Parcelle).filter_by(nom="Verger").count() == 0


# ═════════════════════════════════════════════════════════════════════════════
# L'assistant extérieur garde ses règles
# ═════════════════════════════════════════════════════════════════════════════
def test_mcp_l_argument_du_compagnon_n_est_pas_au_registre():
    from app.services.capacites import registre

    schema = registre.REGISTRE["confirmer_proposition"].schema_entree()
    assert svc_boucle.REPONSE not in json.dumps(schema)
    assert schema["required"] == ["proposition"]


# ═════════════════════════════════════════════════════════════════════════════
# CA4 — ce que le code garantit quand le modèle se trompe (retour QA du 27/12/2026)
# ═════════════════════════════════════════════════════════════════════════════
def _rangs(n: int, nom: str = "Planche sud"):
    return _appel("proposer_commande", commande="parcelle modifier", arguments={"nom": nom, "nb_rangs": n})


@pytest.mark.parametrize("sortie_de_l_attente", [False, True])
def test_ca4_une_panne_a_la_confirmation_se_dit(potager, monkeypatch, sortie_de_l_attente):
    """La carte attend encore : elle est remontrée. Sortie de l'attente avant l'erreur : l'application n'affirme rien."""
    carte = _carte_de_commande(potager)

    def casse(ctx, proposition):
        raise RuntimeError("base coupée")

    if sortie_de_l_attente:
        monkeypatch.setattr(svc_echange, "_jouer_commande", casse)
    else:
        monkeypatch.setattr(svc_propositions, "consommer", lambda *a, **k: casse(None, None))
    reponse, _ = potager.dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="C'est enregistré !"))
    assert reponse.texte == (svc_boucle.TEXTE_PANNE_INCERTAINE if sortie_de_l_attente else svc_boucle.TEXTE_PANNE)
    assert [c["id"] for c in reponse.propositions] == ([] if sortie_de_l_attente else [carte["id"]])


def test_ca4_une_panne_se_dit_meme_avec_une_nouvelle_carte(potager, monkeypatch):
    carte = _carte_de_commande(potager)
    monkeypatch.setattr(svc_propositions, "consommer", lambda *a, **k: 1 / 0)
    reponse, _ = potager.dire("entendu, et 4 laitues coupées", _reponse(_confirmer(carte["id"]), _recolte("laitue", 4, "plants")),
                              _reponse(texte="Tout est noté."))
    assert svc_boucle.TEXTE_PANNE in reponse.texte and "J'ai préparé" in reponse.texte


@pytest.mark.parametrize("nouvelle", [
    _rangs(5, "planche-SUD"),
    _appel("proposer_commande", plan=[{"commande": "parcelle ajouter", "arguments": {"nom": "Lisière"}},
                                      {"commande": "parcelle modifier", "arguments": {"nom": "Planche sud", "nb_rangs": 5}}]),
])
def test_ca4_confirmer_et_reproposer_la_meme_parcelle_c_est_la_changer(potager, nouvelle):
    carte = _carte_de_commande(potager)
    reponse, modele = potager.dire("entendu avec 5 rangs, et ajoute Lisière", _reponse(_confirmer(carte["id"]), nouvelle),
                                   _reponse(texte="Voilà."))
    assert _parcelle(potager, "Planche sud").nb_rangs == 2 and _etat(potager, carte["id"]) == "remplacee"
    assert "5 rangs" in reponse.texte


def test_ca4_confirmer_une_commande_et_en_demander_une_autre(potager):
    """Une autre parcelle n'est pas un changement : la première s'écrit, la seconde attend."""
    carte = _carte_de_commande(potager)
    reponse, _ = potager.dire("entendu, et crée Lisière", _reponse(_confirmer(carte["id"]), _appel(
        "proposer_commande", commande="parcelle ajouter", arguments={"nom": "Lisière"})), _reponse(texte="Voilà."))
    assert _parcelle(potager, "Planche sud").nb_rangs == 3 and _parcelle(potager, "Lisière") is None
    assert [c["etat"] for c in reponse.propositions] == ["confirmee", "en_attente"]


@pytest.mark.parametrize("phrase", ["entendu, mais 4 rangs", "parfait avec quatre rangs", "entendu, à mi-ombre"])
def test_ca4_une_valeur_que_la_carte_ne_porte_pas_ne_la_confirme_pas(potager, phrase):
    """Accord déclaré à tort, et redit : la règle de Telegram (US-260 / CA2) arrête l'écriture et remontre la carte."""
    carte = _carte_de_commande(potager)
    reponse, modele = potager.dire(phrase, _reponse(_confirmer(carte["id"])), _reponse(_confirmer(carte["id"])),
                                   _reponse(texte="C'est fait."))
    assert _parcelle(potager, "Planche sud").nb_rangs == 2 and _etat(potager, carte["id"]) == "en_attente"
    assert "je ne la confirme pas d'un mot" in reponse.texte and "C'est fait" not in reponse.texte
    assert [c["id"] for c in reponse.propositions] == [carte["id"]] and reponse.propositions[0]["confirmable"]


def test_ca4_la_date_de_la_carte_ne_couvre_pas_une_quantite(potager):
    """Le jour, le mois ou l'année de la carte ne passent pas pour la valeur dite."""
    carte = _carte_de_recolte(potager)
    potager.dire(f"entendu, mais {date.today().year} g", _reponse(_confirmer(carte["id"])), _reponse(texte="ok"))
    assert _nb(potager, type_action="recolte") == 0


def test_ca4_redire_la_valeur_de_la_carte_la_confirme(potager):
    carte = _carte_de_commande(potager)
    potager.dire("entendu pour les 3 rangs de la planche sud", _reponse(_confirmer(carte["id"])), _reponse(texte="ok"))
    assert _parcelle(potager, "Planche sud").nb_rangs == 3


def test_ca4_un_abandon_qui_dit_autre_chose_est_renvoye_une_fois(potager):
    carte = _carte_de_commande(potager)
    abandon = _appel("abandonner_proposition", proposition=carte["id"])
    reponse, _ = potager.dire("bah non, plutôt 4 rangs", _reponse(abandon), _reponse(_rangs(4)), _reponse(texte="Voilà."))
    assert "4 rangs" in reponse.texte and _etat(potager, carte["id"]) == "remplacee"
    encore = _appel("abandonner_proposition", proposition=reponse.propositions[-1]["id"])
    reponse, _ = potager.dire("non, laisse les 7 rangs", _reponse(encore), _reponse(encore), _reponse(texte="ok"))
    assert reponse.texte == svc_decisions.TEXTE_ABANDONNEE


def test_ca4_un_accord_apres_un_abandon_ecarte_reste_controle(potager):
    carte = _carte_de_commande(potager)
    potager.dire("4 rangs", _reponse(_appel("abandonner_proposition", proposition=carte["id"])),
                 _reponse(_confirmer(carte["id"])), _reponse(texte="ok"))
    assert _parcelle(potager, "Planche sud").nb_rangs == 2


def test_ca4_sans_outil_le_modele_est_relance_une_fois_et_peut_decider(potager):
    carte = _carte_de_recolte(potager)
    reponse, modele = potager.dire("entendu", _reponse(texte="C'est enregistré."), _reponse(_confirmer(carte["id"])),
                                   _reponse(texte="ok"))
    assert modele.appels[1]["historique"][-1]["content"] == svc_boucle.RAPPEL_CARTE_ATTEND
    assert _nb(potager, type_action="recolte") == 1 and reponse.texte.startswith("✅ Confirmé")
    with potager.fabrique() as db:      # la relance n'est pas gardée dans la conversation
        from database.models import EchangeConversation
        assert not any(svc_boucle.RAPPEL_CARTE_ATTEND in json.dumps(e.messages or [], ensure_ascii=False)
                       for e in db.query(EchangeConversation).all())


def test_ca4_la_carte_en_attente_est_rappelee_sans_alourdir(potager):
    """Sans outil : relance la première fois, ligne à chaque fois. Après une lecture : la ligne une fois par carte."""
    _carte_de_recolte(potager)
    lecture = _appel("voir_stock", culture="haricot")
    reponse, _ = potager.dire("il me reste quoi ?", _reponse(lecture), _reponse(texte="Voilà."))
    assert reponse.texte.endswith(svc_boucle.TEXTE_CARTE_ATTEND)
    reponse, _ = potager.dire("et sinon, il me reste quoi ?", _reponse(lecture), _reponse(texte="Voilà."))
    assert svc_boucle.TEXTE_CARTE_ATTEND not in reponse.texte
    reponse, modele = potager.dire("entendu", _reponse(texte="C'est enregistré."))
    assert len(modele.appels) == 1 and reponse.texte.endswith(svc_boucle.TEXTE_CARTE_ATTEND)


def test_ca4_sans_carte_en_attente_rien_n_est_ajoute(potager):
    carte = _carte_de_recolte(potager)
    potager.dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="ok"))
    reponse, modele = potager.dire("bonne soirée", _reponse(texte="Bonne soirée !"))
    assert reponse.texte == "Bonne soirée !" and len(modele.appels) == 1


def test_ca4_une_reponse_a_qui_n_accepte_pas_est_gardee(potager):
    carte = _carte_de_recolte(potager)
    reponse, _ = potager.dire("bof", _reponse(_confirmer(carte["id"], "pas_clair")), _reponse(texte="Qu'est-ce qui cloche ?"))
    assert reponse.texte == f"{svc_boucle.TEXTE_RIEN_ENREGISTRE}\n\nQu'est-ce qui cloche ?"


def test_ca4_telegram_et_la_pwa_appellent_la_meme_regle(monkeypatch):
    from app.services.agent.interpreteur_agent import Propositions

    vus = []
    monkeypatch.setattr(svc_decisions, "valeurs_en_plus", lambda *a: vus.append(a) or ["4"])
    agent = SimpleNamespace(phrase="plutôt 4 rangs", contexte=SimpleNamespace(noms_parcelles=("Sud",)),
                            contexte_court=SimpleNamespace(en_attente=True, commandes=("/parcelle modifier Sud rangs=3",)))
    assert Propositions._dit_en_plus(agent) == ["4"]
    assert vus == [("plutôt 4 rangs", "/parcelle modifier Sud rangs=3", ("Sud",))]
