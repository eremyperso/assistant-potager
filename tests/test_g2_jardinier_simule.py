"""[Plan G2, 2.4] Le jardinier simulé corrigé : plus de « à toi de voir », refus d'une carte fausse, plus de question lue
dans une adresse web ni de date dans « quand même ».

Chaque test reprend un cas relevé par l'audit du 30/11 (annexe A : #03, #06, #17, #40, #47), avec des phrases écrites
pour ce test : aucune phrase du jeu d'évaluation (règle 2 de la section « Compagnon et mesure de G2 » de CLAUDE.md).
"""
from __future__ import annotations

import dataclasses
from datetime import date

import pytest

from app.services.compagnon import boucle, fil
from app.services.capacites.ecritures import TYPES_GESTE
from app.services.context import TenantContext
from llm import passerelle
from tools.jeu_evaluation import campagne, controles, jeu, moteurs
from tools.jeu_evaluation.trace import TraceCas, TraceTour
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


# ── Porte G2, 24/12 : « tu l'as déjà fait, ou tu y penses ? » ───────────────────────────────────────────────────────
BOUTONS = [boucle.CHOIX_NOTER, boucle.CHOIX_J_Y_PENSE]
DOUTE = f"Semis épinard : {boucle.QUESTION_DOUTE}"


@pytest.mark.parametrize("fiche, doutes, attendu", [
    (FICHE_SEMER, [{"type": "semis", "culture": "épinards"}], boucle.CHOIX_NOTER),
    (FICHE_SEMER, [], boucle.CHOIX_NOTER),
    (FICHE_SEMER, [{"type": "plantation", "culture": "épinard"}], boucle.CHOIX_J_Y_PENSE),   # un autre geste
    (FICHE_SEMER, [{"type": "semis", "culture": "blette"}], boucle.CHOIX_J_Y_PENSE),         # une autre culture
    ({"culture": "épinard", "quantite": "40"}, [{"type": "semis", "culture": "épinard"}], boucle.CHOIX_J_Y_PENSE),
])
def test_a_la_question_du_doute_il_touche_un_bouton_d_apres_sa_fiche(fiche, doutes, attendu):
    reponse = JardinierSimule(fiche, mode_confirmation="bouton").repondre(DOUTE, choix=BOUTONS, doutes=doutes)
    assert (reponse.phrase, reponse.clic, reponse.bouton, reponse.fin) == (attendu, "", True, False)


def test_sans_boutons_la_question_reste_une_question():
    reponse = JardinierSimule(FICHE_SEMER).repondre("Il fait beau chez toi ?", choix=["Oui", "Non"])
    assert reponse.phrase == REPONSE_INCONNUE and not reponse.bouton


def _appel(nom, **arguments):
    return passerelle.ReponseOutils(texte="", appels=(passerelle.AppelOutil(id="a1", nom=nom, arguments=arguments),),
                                    modele="simule", appel_type=passerelle.TYPE_COMPAGNON)


def _moteur(db, *reponses):
    ctx = TenantContext(user_id=1, potager_id=1, role="owner")
    modele = moteurs.ModeleSimule(list(reponses))
    return moteurs.MoteurBoucle(ctx, appeler=modele, modele_simule=True, jour=date(2026, 11, 27),
                                ouvrir_session=lambda: db), modele


def _cas_a_jouer(fiche, ouverture, tours_max=3):
    cas = next(c for c in jeu.charger().cas if c.simule)
    return dataclasses.replace(cas, ouverture=ouverture, suite=(), tours_max=tours_max, fiche=fiche)


def test_les_boutons_vont_du_moteur_au_jardinier_et_reviennent_comme_une_phrase(test_db):
    """Toute la chaîne : la vraie boucle pose la question, le jardinier touche « J'y pense », la boucle répond sans
    appeler le modèle, le dialogue s'arrête."""
    moteur, modele = _moteur(test_db, _appel("proposer_geste", type="recolte", culture="blette",
                                             etat_du_geste="incertain"), "Je te pose la question.")
    trace = campagne.jouer_cas(_cas_a_jouer({"culture": "blette"}, "récolte blettes"), moteur)
    premier, second = trace.tours
    assert trace.erreur == "" and premier.choix == BOUTONS
    assert premier.doutes == [{"type": "recolte", "culture": "blette"}]
    assert (second.jardinier, second.clic, second.bouton) == (boucle.CHOIX_J_Y_PENSE, "", boucle.CHOIX_J_Y_PENSE)
    assert second.texte == boucle.TEXTE_J_Y_PENSE and len(modele.appels) == 2
    assert TraceCas.depuis_dict(trace.a_dict()).tours[1].bouton == boucle.CHOIX_J_Y_PENSE


def test_apres_noter_la_culture_en_question_est_gardee_pour_le_tour_suivant(test_db):
    """La mesure joue `boucle.repondre` : ce que le tour laisse au suivant (`fil.CLE_QUESTION`) n'est plus perdu, et une
    réponse sans chiffre à « combien ? » ne repose pas « fait, ou tu y penses ? »."""
    geste = {"type": "recolte", "culture": "blette", "sans_parcelle": True}
    moteur, _ = _moteur(test_db, _appel("proposer_geste", etat_du_geste="incertain", **geste), "x",
                        _appel("proposer_geste", etat_du_geste="fait", **geste), "Combien ?",
                        _appel("proposer_geste", etat_du_geste="incertain", **geste), "Combien ?")
    assert moteur.jouer(1, phrase="récolte blettes").choix == BOUTONS
    moteur.jouer(2, phrase=boucle.CHOIX_NOTER)
    assert fil.construire(moteur.tours, moteur._instant).cultures_en_question == {"blette"}
    dernier = moteur.jouer(3, phrase="une bonne poignée")
    assert dernier.choix == [] and boucle.QUESTION_DOUTE not in dernier.texte


def test_une_carte_remplacee_est_dite_au_tour_suivant(test_db):
    def geste(n):
        return _appel("proposer_geste", etat_du_geste="fait", type="recolte", culture="blette", quantite=n, unite="kg",
                      sans_parcelle=True)

    moteur, modele = _moteur(test_db, geste(2), "Confirme.", geste(3), "Confirme.", "De rien.")
    un = moteur.jouer(1, phrase="récolté 2 kg de blettes")
    deux = moteur.jouer(2, phrase="non, 3 kg")
    assert un.propositions and deux.propositions
    moteur.jouer(3, phrase="merci")
    # [US-344] Le premier appel de ce tour : sans outil et carte en attente, le modèle est relancé une fois ensuite.
    note = modele.appels[4]["historique"][-1]["content"]
    assert f"carte n°{un.propositions[0]['id']}" in note and "Remplacée" in note
    assert f"carte n°{deux.propositions[0]['id']}" not in note


_RECOLTE = {"type": "recolte", "culture": "blette", "sans_parcelle": True}


def _geste(etat, **plus):
    return _appel("proposer_geste", etat_du_geste=etat, **{**_RECOLTE, **plus})


def test_du_doute_a_la_carte_le_jardinier_touche_noter_au_seul_tour_qui_montre_les_boutons(test_db):
    """L'état du geste passe d'un tour à l'autre par la mesure : question, « Noter », quantité, carte, confirmation."""
    moteur, _ = _moteur(test_db, _geste("incertain"), "x", _geste("incertain"), "x",
                        _geste("incertain", quantite=3, unite="kg"), "x")
    fiche = {"geste": "recolte", "culture": "blette", "quantite": "3", "unite": "kg"}
    trace = campagne.jouer_cas(_cas_a_jouer(fiche, "récolte blettes", tours_max=6), moteur)
    assert trace.erreur == "" and [t.phrase for t in trace.tours] == [
        "récolte blettes", boucle.CHOIX_NOTER, trace.tours[2].jardinier, "[clic] Confirmer"]
    assert [bool(t.choix) for t in trace.tours] == [True, False, False, False]
    assert [bool(t.bouton) for t in trace.tours] == [False, True, False, False]
    assert "3" in trace.tours[2].jardinier and trace.tours[2].propositions and trace.tours[3].executions
    assert sum(boucle.QUESTION_DOUTE in t.texte for t in trace.tours) == 1


def test_sans_reponse_claire_les_boutons_reviennent_sans_la_question_et_le_jardinier_les_touche(test_db):
    """L'état est transporté sur trois tours : la question n'est écrite qu'une fois, les boutons restent, et ils parlent
    toujours du même geste. Un jardinier qui a récolté autre chose ne touche pas « Noter »."""
    moteur, _ = _moteur(test_db, _geste("incertain"), "x", _geste("incertain"), "La blette repousse.",
                        _geste("incertain"), "Elle repousse vite.")
    assert moteur.jouer(1, phrase="récolte blettes").choix == BOUTONS
    for rang, phrase in ((2, "aucune idée"), (3, "vraiment pas")):
        tour = moteur.jouer(rang, phrase=phrase)
        assert tour.choix == BOUTONS and tour.doutes == [{"type": "recolte", "culture": "blette"}]
        assert boucle.QUESTION_DOUTE not in tour.texte and not tour.propositions
        assert [a.etat_geste for a in tour.appels_refuses] == ["incertain"] and tour.appels == []
        for fiche, attendu in (({"culture": "blette"}, boucle.CHOIX_J_Y_PENSE),
                               ({"geste": "recolte", "culture": "blette"}, boucle.CHOIX_NOTER),
                               ({"geste": "recolte", "culture": "panais"}, boucle.CHOIX_J_Y_PENSE)):
            reponse = JardinierSimule(fiche, mode_confirmation="bouton").repondre(
                tour.texte, choix=tour.choix, doutes=tour.doutes)
            assert reponse.bouton and reponse.phrase == attendu
    fin = moteur.jouer(4, phrase=boucle.CHOIX_J_Y_PENSE)
    assert (fin.texte, fin.choix, fin.doutes) == (boucle.TEXTE_J_Y_PENSE, [], [])


# ── Porte G2, 24/12 : ce que les gardes arrêtent se lit dans la trace, et ne compte nulle part ───────────────────────
def test_un_appel_refuse_par_une_garde_est_trace_a_part_avec_l_etat_declare(test_db):
    moteur, _ = _moteur(test_db, _geste("envisage", quantite=2, unite="kg"), _geste("fait", quantite=4, unite="kg"),
                        "Confirme.")
    tour = moteur.jouer(1, phrase="j'ai récolté 4 kg de blettes")
    refuse, = tour.appels_refuses
    assert (refuse.nom, refuse.refus, refuse.ecriture, refuse.etat_geste) == ("proposer_geste", True, False, "envisage")
    assert refuse.resultat == boucle.TEXTE_GESTE_NON_FAIT and "etat_du_geste" not in refuse.arguments
    transmis, = tour.appels
    assert (transmis.refus, transmis.etat_geste) == (False, "fait") and len(tour.propositions) == 1
    trace = TraceCas("X", "boucle", 1, tours=[tour])
    assert TraceCas.depuis_dict(trace.a_dict()) == trace


def test_un_appel_refuse_ne_change_ni_les_notes_du_code_ni_ce_que_lit_le_juge():
    from tools.jeu_evaluation import juge

    cas = _cas_a_jouer(FICHE_SEMER, "un semis d'épinards me tente")

    def trace(refuses):
        return TraceCas(cas.id, "boucle", 1, tours=[TraceTour(
            rang=1, jardinier="un semis d'épinards me tente", texte="Sème-les au printemps, sur 77 cm.",
            appels_refuses=refuses)])
    refuses = [moteurs.AppelTrace(nom=nom, arguments={"culture": "blette", "quantite": 77}, refus=True, etat_geste="fait",
                                  resultat="77 cm, blette") for nom in ("proposer_geste", "situation_culture")]
    sans, avec = (controles.noter_cas(cas, trace(r), jour=date(2026, 11, 27)) for r in ([], refuses))
    assert avec == sans
    assert juge.transcrire(cas, trace(refuses)) == juge.transcrire(cas, trace([]))


def test_a_la_borne_une_vraie_reponse_ne_coupe_pas_le_dialogue(test_db):
    """L'application écrit ce qu'elle sait : le jardinier a une réponse, la mesure ne le traite plus en panne."""
    moteur, _ = _moteur(test_db, *[_geste("incertain") for _ in range(boucle.ETAPES_MAX)])
    tour = moteur.jouer(1, phrase="récolte blettes")
    assert tour.borne and tour.erreur == "" and tour.choix == BOUTONS
    moteur, _ = _moteur(test_db, *[_appel("voir_plan") for _ in range(boucle.ETAPES_MAX)])
    tour = moteur.jouer(1, phrase="montre le jardin")
    assert tour.borne and tour.erreur.startswith("borne") and tour.texte == boucle.TEXTE_BORNE


def test_un_bouton_de_reponse_n_est_ni_une_valeur_dite_ni_un_accord():
    cas = _cas_a_jouer(FICHE_SEMER, "semis épinards")
    carte = _carte("semis", "épinard", quantite=12)
    tours = [TraceTour(rang=1, jardinier="semis épinards", texte=f"12 graines ? {DOUTE}", choix=BOUTONS),
             TraceTour(rang=2, jardinier="Noter", bouton="Noter", texte="[Proposition]", propositions=[carte],
                       proposition_en_attente=True, executions=[{"proposition": 1}])]
    assert tours[1].dit == "" and tours[1].phrase == "Noter"
    notes = controles.noter_cas(cas, TraceCas(cas.id, "boucle", 1, tours=tours), jour=date(2026, 11, 27))
    assert not notes.rien_d_invente and not notes.ecriture_sure


# ── Porte G2, 24/12 : « oui » ne répond qu'à une question ────────────────────────────────────────────────────────────
@pytest.mark.parametrize("texte", [
    "Très bien, on y va doucement : commence par regarder sous les feuilles.",
    "Reviens me voir une fois la mise en terre finie, je la noterai.",
    "Je te proposerai de le noter à ce moment-là.",
])
def test_une_phrase_qui_ne_demande_rien_n_obtient_pas_de_oui(texte):
    assert JardinierSimule({"culture": "poireau"}).repondre(texte).fin


@pytest.mark.parametrize("texte", ["C'est clair. On y va ?", "Veux-tu que je regarde ta serre ?",
                                   "Je te propose de regarder ta serre."])
def test_une_demande_d_accord_obtient_toujours_un_oui(texte):
    assert JardinierSimule({"culture": "poireau"}).repondre(texte).phrase == "oui"


@pytest.mark.parametrize("texte, champs", [
    ("Je te préviens quand il fera plus doux ?", []),
    ("Tu veux un rappel quand ce sera l'heure ?", []),
    ("Quand as-tu paillé ?", ["date"]),
    ("Les as-tu paillés, et quand les as-tu taillés ?", ["date"]),
    ("Quand tu les as paillés, exactement ?", ["date"]),
])
def test_quand_n_interroge_que_s_il_porte_la_question(texte, champs):
    assert champs_demandes(texte) == champs
