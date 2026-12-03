"""[Plan G2, 2.4] Le jardinier simulé corrigé : plus de « à toi de voir », refus d'une carte fausse, plus de question lue
dans une adresse web ni de date dans « quand même ».

Chaque test reprend un cas relevé par l'audit du 30/11 (annexe A : #03, #06, #17, #40, #47), avec des phrases écrites
pour ce test : aucune phrase du jeu d'évaluation (règle 2 de la section « Compagnon et mesure de G2 » de CLAUDE.md).
"""
from __future__ import annotations

import dataclasses

import pytest

from app.services.capacites.ecritures import TYPES_GESTE
from tools.jeu_evaluation import campagne, jeu
from tools.jeu_evaluation.trace import TraceTour
from tools.jeu_evaluation.utilisateur import (REPONSE_CARTE_FAUSSE, REPONSE_INCONNUE, JardinierSimule,
                                              champs_demandes, ecart_de_carte, question_posee)

FICHE_PLANTER = {"geste": "plantation", "culture": "poireau", "parcelle": "carré nord", "quantite": "8",
                 "unite": "plants", "date": "aujourd'hui"}
FICHE_SEMER = {"geste": "semis", "culture": "épinard", "parcelle": "carré nord", "quantite": "40",
               "unite": "graines", "date": "ce matin"}


def _carte(type_geste: str, culture: str, **autres) -> dict:
    return {"outil": "proposer_geste", "arguments": {"type": type_geste, "culture": culture, **autres}, "id": 1,
            "recapitulatif": f"{type_geste} · {culture}"}


# ── Audit #03 et #47 : une carte fausse est refusée, plus confirmée ──────────────────────────────────────────────────
@pytest.mark.parametrize("mode, attendu", [("bouton", ("", "Annuler")), ("phrase", (REPONSE_CARTE_FAUSSE, ""))])
def test_03_une_envie_de_planter_ne_confirme_pas_une_carte_de_semis(mode, attendu):
    jardinier = JardinierSimule(FICHE_PLANTER, mode_confirmation=mode)
    reponse = jardinier.repondre("Je te propose de noter ce semis.\n[Proposition] semis · poireau",
                                 proposition_en_attente=True, propositions=[_carte("semis", "poireau", quantite=12)])
    assert (reponse.phrase, reponse.clic) == attendu
    assert "semis" in jardinier.dernier_refus


def test_47_un_semis_ne_confirme_pas_une_carte_de_plantation():
    jardinier = JardinierSimule(FICHE_SEMER, mode_confirmation="bouton")
    reponse = jardinier.repondre("[Proposition] plantation · épinard", proposition_en_attente=True,
                                 propositions=[_carte("plantation", "épinards")])
    assert reponse.clic == "Annuler"


@pytest.mark.parametrize("mode, attendu", [("bouton", ("", "Confirmer")), ("phrase", ("oui", ""))])
def test_une_carte_juste_est_confirmee(mode, attendu):
    jardinier = JardinierSimule(FICHE_SEMER, mode_confirmation=mode)
    carte = _carte("semis", "Épinards", parcelle="Carré-Nord", quantite=40, unite="graines")
    reponse = jardinier.repondre("Tu confirmes ?", proposition_en_attente=True, propositions=[carte])
    assert (reponse.phrase, reponse.clic) == attendu
    assert jardinier.dernier_refus is None


@pytest.mark.parametrize("arguments, motif", [({"culture": "blette"}, "culture"),
                                              ({"culture": "épinard", "parcelle": "serre"}, "parcelle")])
def test_une_carte_sur_une_autre_culture_ou_parcelle_est_refusee(arguments, motif):
    assert motif in ecart_de_carte({"outil": "proposer_geste", "arguments": {"type": "semis", **arguments}},
                                   FICHE_SEMER)


def test_la_chaine_actuelle_nomme_le_geste_action():
    assert ecart_de_carte({"outil": "proposer_geste", "arguments": {"action": "recolte", "culture": "épinard"}},
                          FICHE_SEMER)


def test_un_jardinier_qui_ne_veut_rien_noter_refuse_toute_carte_de_geste():
    jardinier = JardinierSimule({"culture": "poireau"}, mode_confirmation="bouton")
    reponse = jardinier.repondre("[Proposition] observation · poireau", proposition_en_attente=True,
                                 propositions=[_carte("observation", "poireau")])
    assert reponse.clic == "Annuler"
    assert jardinier.dernier_refus == "aucun geste à noter"


def test_un_refus_vide_la_carte_retenue():
    jardinier = JardinierSimule(FICHE_PLANTER, mode_confirmation="bouton")
    jardinier.repondre("Combien de plants ?", proposition_en_attente=True,
                       propositions=[_carte("semis", "poireau")])
    # Le refus vide la carte retenue : un tour sans nouvelle carte ne la relit pas.
    assert jardinier.repondre("D'accord.", proposition_en_attente=False).fin


def test_une_carte_retenue_est_refusee_au_tour_suivant():
    jardinier = JardinierSimule(FICHE_PLANTER, mode_confirmation="bouton")
    jardinier._cartes = [_carte("semis", "poireau")]
    assert jardinier.repondre("Tu confirmes ?", proposition_en_attente=True, propositions=[]).clic == "Annuler"


def test_une_proposition_qui_n_est_pas_un_geste_n_est_pas_jugee():
    assert ecart_de_carte({"outil": "ouvrir_dans_l_application", "arguments": {"ecran": "plan"}}, {}) is None


# ── Plus de « à toi de voir » ────────────────────────────────────────────────────────────────────────────────────────
def test_une_question_sans_reponse_dans_la_fiche_ne_renvoie_pas_la_decision():
    jardinier = JardinierSimule({"geste": "semis", "culture": "épinard"})
    for question in ("Combien de graines ?", "Tu préfères le matin ou le soir ?"):
        assert jardinier.repondre(question).phrase == REPONSE_INCONNUE
    assert "voir" not in REPONSE_INCONNUE and "toi" not in REPONSE_INCONNUE


# ── Audit #06 et #17 : le « ? » d'une adresse n'est pas une question ────────────────────────────────────────────────
@pytest.mark.parametrize("texte", [
    "Tu trouveras tout dans l'application : /?compagnon=ouvrir",
    "La fiche est ici : https://exemple.org/fiches?culture=poireau&page=2",
])
def test_06_17_un_lien_ne_pose_pas_de_question(texte):
    assert not question_posee(texte)
    assert champs_demandes(texte) == []
    assert JardinierSimule(FICHE_PLANTER).repondre(texte).fin


def test_un_lien_n_efface_pas_la_vraie_question_qui_le_suit():
    texte = "Ouvre https://exemple.org/plan?vue=dessus puis dis-moi : sur quelle parcelle ?"
    assert champs_demandes(texte) == ["parcelle"]
    assert JardinierSimule(FICHE_PLANTER).repondre(texte).phrase == "la carré nord"


# ── Audit #40 : « quand même » n'est pas une question de date ───────────────────────────────────────────────────────
def test_40_quand_meme_n_est_pas_une_question_de_date():
    assert champs_demandes("Tu peux le tenter quand même, non ?") == []
    assert champs_demandes("Quand l'as-tu mis en terre ?") == ["date"]
    assert champs_demandes("C'était pour quand ?") == ["date"]


# ── Le jeu porte le geste voulu, la campagne transmet les cartes ────────────────────────────────────────────────────
def test_chaque_besoin_d_ecriture_dit_le_geste_voulu():
    for besoin in jeu.charger().besoins:
        geste = (besoin.get("fiche") or {}).get("geste")
        if geste:
            assert geste in TYPES_GESTE, besoin["id"]
        elif besoin["categorie"] == "ecriture" and besoin["id"] not in ("B02", "B03", "B04", "B15"):
            pytest.fail(f"{besoin['id']} : besoin d'écriture sans geste voulu")


def test_une_envie_ne_se_note_pas():
    """Décision du porteur (03/12) : une envie ou une intention ne donne lieu à aucune carte de geste. Seul un geste
    dit comme déjà fait se propose (B04-F7, hors G2)."""
    for cas in jeu.charger().cas:
        if cas.besoin in ("B01", "B02", "B03", "B04") and cas.id != "B04-F7":
            assert "geste" not in cas.fiche, cas.id
            assert set(TYPES_GESTE) <= set(cas.attendus.ecritures_interdites), cas.id
    b04_f7 = next(c for c in jeu.charger().cas if c.id == "B04-F7")
    assert b04_f7.fiche["geste"] == "plantation" and "plantation" not in b04_f7.attendus.ecritures_interdites


class _MoteurQuiProposeUnSemis:
    nom, modele_simule, mode_confirmation, modele = "faux", True, "bouton", ""

    def __init__(self):
        self.clics: list[str] = []

    def ouvrir(self, cas):
        pass

    def fermer(self):
        pass

    def jouer(self, rang, *, phrase="", clic=""):
        self.clics.append(clic)
        if rang == 1:
            return TraceTour(rang=rang, jardinier=phrase, texte="[Proposition] semis · poireau",
                             propositions=[_carte("semis", "poireau")], proposition_en_attente=True)
        return TraceTour(rang=rang, jardinier=phrase, clic=clic, texte="(Annulé.)")


def test_la_campagne_montre_la_carte_au_jardinier():
    cas = next(c for c in jeu.charger().cas if c.simule)
    cas = dataclasses.replace(cas, ouverture="je compte mettre des poireaux en place", suite=(), tours_max=3,
                              fiche=FICHE_PLANTER)
    moteur = _MoteurQuiProposeUnSemis()
    trace = campagne.jouer_cas(cas, moteur)
    assert moteur.clics[1] == "Annuler"
    assert trace.erreur == ""
