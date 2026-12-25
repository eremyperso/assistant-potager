"""Un geste envisagé ou douteux le reste d'un tour à l'autre, et l'application ne se répète pas (porte G2, 24/12/2026).

Le modèle est toujours simulé, les phrases sont inventées : aucune ne vient du jeu d'évaluation."""
from datetime import timedelta

import pytest

from app.services.compagnon import boucle as svc_boucle
from app.services.compagnon import fil as svc_fil
from app.services.compagnon import reponses_ecrites as svc_ecrites
from tests.test_us342_boucle_compagnon import (CTX, JOUR, MAINTENANT, ExecuteurEspion, ModeleScripte, _appel, _reponse,
                                               _tour)

_BETTERAVE = {
    "culture": "betterave", "date": "2026-11-14",
    "fenetres": [{"action": "semis_pleine_terre", "geste": "Semer en place", "fenetre": "avril à juin", "mois": [4, 5, 6]}],
}
_CARTE = {"proposition": 7, "recapitulatif": [
    {"geste": "semis", "culture": "betterave", "date": "2026-05-14", "resume": "semis · betterave"}]}


_BOUTONS = [svc_boucle.CHOIX_NOTER, svc_boucle.CHOIX_J_Y_PENSE]


class Conversation:
    """Plusieurs tours de suite, le fil gardé en mémoire comme le fait la mesure."""

    def __init__(self, **donnees):
        self.donnees = {"situation_culture": _BETTERAVE, "proposer_geste": _CARTE, **donnees}
        self.tours: list = []

    def dire(self, phrase: str, *reponses, **options):
        instant = MAINTENANT + timedelta(minutes=len(self.tours))
        self.executer, self.modele = ExecuteurEspion(self.donnees), ModeleScripte(*reponses)
        tour = svc_boucle.jouer_tour(CTX, phrase, fil=svc_fil.construire(self.tours, instant), executer=self.executer,
                                     appeler=self.modele, jour=JOUR, maintenant=instant, parcelles=("carré nord",), **options)
        self.tours.append(svc_fil.TourFil(phrase, tour.texte, instant, messages=tuple(tour.messages),
                                          proposition_id=tour.propositions[-1] if tour.propositions else None))
        return tour


def _geste(etat: str, **plus):
    return _reponse(_appel("proposer_geste", **{"type": "semis", "culture": "betterave", "etat_du_geste": etat, **plus}))


def _lecture(envisage: str = "semer"):
    return _reponse(_appel("situation_culture", culture="betteraves", envisage=envisage))


def _texte(texte: str = "Voici."):
    return _reponse(texte=texte)


def _envie() -> Conversation:
    c = Conversation()
    assert "pas la saison" in c.dire("ça me tente, un semis de betteraves", _lecture(), _texte()).texte
    return c


def _doute() -> Conversation:
    c = Conversation()
    assert c.dire("betterave, semis", _geste("incertain"), _texte()).texte.endswith(svc_boucle.QUESTION_DOUTE)
    return c


# ── La question du doute, une fois par geste et par culture ──────────────────
def test_la_question_n_est_posee_qu_une_fois_puis_les_boutons_restent():
    c = _doute()
    second = c.dire("aucune idée", _geste("incertain"), _texte("La betterave lève quand le sol est chaud."))
    assert second.texte == f"La betterave lève quand le sol est chaud.\n\n{svc_boucle.TEXTE_RIEN_NOTE}"
    assert second.choix == _BOUTONS and not second.propositions
    assert "proposer_geste" not in [n for n, _ in c.executer.appels]
    troisieme = c.dire("vraiment aucune idée", _geste("incertain"), _texte("Attends le printemps."))
    assert troisieme.texte == "Attends le printemps." and troisieme.choix == _BOUTONS   # dit une fois, pas deux


def test_sans_texte_du_modele_la_conclusion_suffit():
    c = _doute()
    c.dire("aucune idée", _geste("incertain"), _texte("Attends le printemps."))
    muet = c.dire("toujours pas", _geste("incertain"), _texte(""))
    assert muet.texte == svc_boucle.TEXTE_RIEN_NOTE and muet.choix == _BOUTONS


def test_la_question_reste_possible_pour_une_autre_culture_et_un_autre_geste():
    c = _doute()
    assert c.dire("et pour l'épinard, semis", _geste("incertain", culture="épinard"), _texte()).choix
    assert c.dire("betterave, récolte", _geste("incertain", type="recolte"), _texte()).texte.endswith(
        svc_boucle.QUESTION_DOUTE)


def test_la_question_recopiee_par_le_modele_est_retiree_et_garde_ses_boutons():
    c = _doute()
    recopie = c.dire("aucune idée", _texte(f"Voici la saison.\n\nSemis betterave : {svc_boucle.QUESTION_DOUTE}"))
    assert svc_boucle.QUESTION_DOUTE not in recopie.texte and recopie.texte.startswith("Voici la saison.")
    assert recopie.choix == _BOUTONS


# ── Les deux boutons, d'après l'état gardé et non la fin du texte ────────────
@pytest.mark.parametrize("etat", ["incertain", "envisage", "fait"])
@pytest.mark.parametrize("rappel", [False, True])
def test_le_bouton_noter_leve_le_doute(etat, rappel):
    c = _doute()
    if rappel:      # la dernière réponse ne se termine plus par la question
        assert not c.dire("aucune idée", _geste("fait"), _texte("Attends.")).texte.endswith("?")
    c.donnees["proposer_geste"] = {"a_afficher": "Combien de graines de betterave ?"}
    assert c.dire(svc_boucle.CHOIX_NOTER, _geste(etat), _texte()).texte == "Combien de graines de betterave ?"
    c.donnees["proposer_geste"] = _CARTE
    assert c.dire("40 graines", _geste("incertain", quantite=40, unite="graines"), _texte()).propositions == [7]


def test_noter_reprend_la_quantite_deja_dite():
    c = _envie()
    assert c.dire("4 rangées", _geste("fait", quantite=4), _texte()).choix == _BOUTONS
    tour = c.dire(svc_boucle.CHOIX_NOTER, _geste("fait", quantite=4), _texte())
    assert tour.propositions == [7] and c.executer.appels[0][1]["quantite"] == 4


def test_les_boutons_ne_valent_que_pour_le_dernier_geste_demande():
    c = _doute()
    c.dire("et pour l'épinard, semis", _geste("incertain", culture="épinard"), _texte())
    assert not c.dire(svc_boucle.CHOIX_NOTER, _geste("fait"), _texte()).propositions


def test_noter_sans_bouton_affiche_ne_leve_rien():
    assert not _envie().dire(svc_boucle.CHOIX_NOTER, _geste("fait"), _texte()).propositions


@pytest.mark.parametrize("rappel", [False, True])
def test_j_y_pense_ne_coute_aucun_appel_puis_une_quantite_ne_refait_pas_de_carte(rappel):
    c = _doute()
    if rappel:
        c.dire("aucune idée", _geste("incertain"), _texte("Attends."))
    assert c.dire(svc_boucle.CHOIX_J_Y_PENSE).texte == svc_boucle.TEXTE_J_Y_PENSE and not c.modele.appels
    assert not c.dire("4 rangées", _geste("fait", quantite=4, unite="rangs"), _texte("Bien.")).propositions


# ── Un geste en suspens le reste, quoi que déclare le modèle ─────────────────
@pytest.mark.parametrize("etat", ["fait", "incertain"])
@pytest.mark.parametrize("phrase, valeurs", [
    ("4 rangées", {"quantite": 4, "unite": "rangs"}),
    ("mettons grosso modo 6 lignes", {"quantite": 6, "unite": "rangs"}),
    ("disons plutôt au fond, vers le carré nord", {"parcelle": "carré nord"}),
    ("ouais", {}),
])
def test_une_precision_sur_une_envie_pose_la_question_puis_plus_rien(phrase, valeurs, etat):
    c = _envie()
    premier = c.dire(phrase, _geste(etat, **valeurs), _texte())
    assert premier.texte == f"Semis betterave : {svc_boucle.QUESTION_DOUTE}" and not premier.propositions
    second = c.dire(phrase, _geste(etat, **valeurs), _texte("Le carré nord est libre."))
    assert not second.propositions and svc_boucle.QUESTION_DOUTE not in second.texte and second.choix == _BOUTONS


def test_une_envie_redite_ne_pose_pas_la_question():
    c = _envie()
    tour = c.dire("oh oui j'en rêve, 4 rangs de betteraves", _geste("envisage", quantite=4), _texte("Patiente un peu."))
    assert tour.texte == "Patiente un peu." and not tour.choix and not tour.propositions
    assert c.dire("4 rangées", _geste("fait", quantite=4), _texte()).texte.endswith(svc_boucle.QUESTION_DOUTE)


@pytest.mark.parametrize("etat", ["fait", "incertain"])
def test_un_ordre_qui_dit_la_culture_et_la_quantite_va_a_la_carte(etat):
    for c in (_envie(), _doute()):
        assert c.dire("4 rangs de betteraves semés", _geste(etat, quantite=4, unite="rangs"), _texte()).propositions == [7]


def test_une_quantite_dite_seule_apres_une_envie_non_declaree_pose_la_question():
    """Le modèle a demandé la quantité sans rien déclarer : aucun geste n'est en suspens, et ce n'est pas un ordre."""
    c = Conversation()
    c.dire("ça me tente, un semis de betteraves", _texte("Combien de rangées ?"))
    tour = c.dire("4 rangées", _geste("incertain", quantite=4, unite="rangs"), _texte())
    assert not tour.propositions and tour.choix == _BOUTONS and tour.texte.endswith(svc_boucle.QUESTION_DOUTE)
    assert c.dire(svc_boucle.CHOIX_NOTER, _geste("incertain", quantite=4, unite="rangs"), _texte()).propositions == [7]


def test_une_quantite_reprise_d_un_tour_d_avant_n_est_pas_un_ordre():
    c = _envie()
    c.dire("4 rangées", _texte("Bien."))
    assert not c.dire("alors, ces betteraves", _geste("fait", quantite=4), _texte()).propositions


def test_un_geste_dit_fait_sans_quantite_demande_un_clic():
    c = _envie()
    assert c.dire("ça y est, elles sont semées", _geste("fait"), _texte()).choix == _BOUTONS
    assert c.dire(svc_boucle.CHOIX_NOTER, _geste("fait"), _texte()).propositions == [7]


# ── Ce que l'état ne doit pas gêner ──────────────────────────────────────────
def test_un_geste_dit_fait_d_emblee_se_note_se_complete_et_se_corrige():
    c = Conversation(proposer_geste={"a_afficher": "Combien de rangs de betterave ?"})
    assert c.dire("betteraves semées hier", _geste("fait"), _texte()).texte == "Combien de rangs de betterave ?"
    c.donnees["proposer_geste"] = _CARTE
    assert c.dire("4 rangées", _geste("fait", quantite=4), _texte()).propositions
    assert c.dire("au carré nord", _geste("fait", quantite=4, parcelle="carré nord"), _texte()).propositions
    assert c.dire("non, plutôt 5", _geste("fait", quantite=5), _texte()).propositions


@pytest.mark.parametrize("lecture_d_abord", [True, False])
def test_une_envie_declaree_a_tort_avec_un_geste_fait_ne_le_bloque_pas(lecture_d_abord):
    c = Conversation()
    appels = (_lecture(), _geste("fait")) if lecture_d_abord else (_geste("fait"), _lecture())
    assert c.dire("betteraves semées hier", *appels, _texte()).propositions == [7]
    assert c.dire("4 rangées", _geste("fait", quantite=4), _texte()).propositions == [7]


@pytest.mark.parametrize("phrase, geste", [
    ("ramassé quelques betteraves ce matin", {"type": "recolte"}),
    ("6 poireaux mis en terre", {"type": "plantation", "culture": "poireau", "quantite": 6}),
])
def test_une_envie_ne_bloque_ni_un_autre_geste_ni_une_autre_culture(phrase, geste):
    for c in (_envie(), _doute()):
        assert c.dire(phrase, _geste("fait", **geste), _texte()).propositions == [7]
        assert not c.dire("4 rangées", _geste("fait", quantite=4), _texte()).propositions   # l'envie, elle, demeure


def test_l_etat_n_est_jamais_montre_au_modele():
    c = _envie()
    fil = svc_fil.construire(c.tours, MAINTENANT)
    assert fil.gestes_en_suspens == (svc_fil.GesteEnSuspens("semis", "betteraves"),)
    assert not any(cle.startswith("_") for m in fil.messages for cle in m)


# ── La réponse de saison ne se réécrit pas ───────────────────────────────────
def test_la_meme_reponse_de_saison_n_est_pas_reecrite():
    c = _envie()
    assert c.dire("carré nord", _lecture(), _texte("Le carré nord est libre.")).texte == "Le carré nord est libre."
    assert "planter des betteraves" not in c.dire("d'accord", _lecture(), _texte("Bien.")).texte


def test_le_doute_apres_la_saison_deja_dite_ne_pose_que_la_question():
    tour = _envie().dire("betterave semis rapide", _geste("incertain"), _texte())
    assert tour.texte == f"Semis betterave : {svc_boucle.QUESTION_DOUTE}"


def test_aucune_n_est_pas_une_envie():
    c = Conversation()
    assert c.dire("la betterave, ça se passe comment ?", _lecture("aucune"), _texte("On la sème en ligne.")).texte \
        == "On la sème en ligne."
    assert not svc_fil.construire(c.tours, MAINTENANT).gestes_en_suspens
    assert "envisage" not in c.executer.appels[0][1]


# ── La borne d'étapes ────────────────────────────────────────────────────────
def test_deux_refus_de_suite_font_rediger_le_modele():
    c = _envie()
    tour = c.dire("ouais", _geste("envisage"), _geste("envisage"), _texte("Dis-le-moi quand ce sera semé."))
    assert [a["tool_choice"] for a in c.modele.appels] == ["auto", "auto", "none"]
    assert tour.texte == "Dis-le-moi quand ce sera semé." and not tour.borne


def test_la_derniere_etape_demande_un_texte():
    modele = ModeleScripte(*[_reponse(_appel("voir_plan")) for _ in range(2)], _texte("Trois parcelles."))
    tour = _tour(modele, etapes_max=3)
    assert modele.appels[-1]["tool_choice"] == "none" and tour.texte == "Trois parcelles." and not tour.borne


def test_a_la_borne_l_application_ecrit_ce_qu_elle_sait():
    executer = ExecuteurEspion({"situation_culture": _BETTERAVE})
    tour = _tour(ModeleScripte(*[_lecture() for _ in range(6)]), executer, phrase="un semis de betteraves me tente")
    assert tour.borne and "pas la saison" in tour.texte and not tour.propositions


# ── Une question sans réponse possible, une offre à la fois ──────────────────
def test_une_question_deja_posee_ne_revient_pas_apres_je_ne_sais_pas():
    avant = "Regarde le paillage.\nLe paillage est-il épais ou mince autour des pieds ?"
    retour = "Soulève le paillage avec la main.\nEst-ce que le paillage autour des pieds est épais, mince ou absent ?"
    assert svc_ecrites.sans_question_deja_posee(retour, (avant,)) == "Soulève le paillage avec la main."
    c = Conversation()
    c.dire("mes choux font grise mine", _texte(avant))
    assert c.dire("je ne sais pas", _texte(retour)).texte == "Soulève le paillage avec la main."
    assert c.dire("aucune idée", _texte("Vois-tu des limaces la nuit ?")).texte == "Vois-tu des limaces la nuit ?"


def test_l_annonce_d_une_question_retiree_part_avec_elle():
    pose = ("Le paillage est-il épais ?",)
    assert svc_ecrites.sans_question_deja_posee("Dis-moi :\n- Le paillage est-il épais ?\nBon courage.", pose) == "Bon courage."
    assert svc_ecrites.sans_question_deja_posee("Le paillage est-il épais ?", pose) == svc_ecrites.SANS_REPONSE_POSSIBLE


_INCONNUE = {"passages": [], "culture_connue": False, "message": "Culture absente du référentiel."}


_PAS_CONNUE = svc_ecrites.savoir_sans_fiche(_INCONNUE)


def test_une_seule_question_quand_l_application_propose_le_complement():
    c = Conversation(chercher_connaissance=_INCONNUE)
    lire = _reponse(_appel("chercher_connaissance", question="crosne"))
    texte = c.dire("parle-moi du crosne", lire, _texte("Je n'ai pas de fiche. Veux-tu noter un semis ?")).texte
    assert texte == f"{_PAS_CONNUE}\n\n{svc_ecrites.OFFRE_COMPLEMENT}" and texte.count("?") == 1


def test_apres_accord_le_message_d_absence_ne_revient_pas():
    c = Conversation(chercher_connaissance=_INCONNUE)
    c.dire("parle-moi du crosne", _reponse(_appel("chercher_connaissance", question="crosne")),
           _texte("Le crosne n'est pas dans l'application."))     # l'application l'écrit à sa place
    oui = _reponse(_appel("chercher_connaissance", question="crosne", complement_accepte=True))
    tour = c.dire("volontiers", oui, _texte(f"{_PAS_CONNUE}\nIl aime un sol léger."))
    assert tour.texte == f"{svc_ecrites.AVERTISSEMENT_COMPLEMENT}\n\nIl aime un sol léger."
    lu = [m["content"] for m in c.modele.appels[-1]["historique"] if m["role"] == "tool"][-1]
    assert svc_boucle.TEXTE_COMPLEMENT_ACCORDE in lu and "référentiel" not in lu


def test_la_question_du_geste_passe_avant_l_offre_de_complement():
    question = "Combien de graines de crosne ?"
    c = Conversation(chercher_connaissance=_INCONNUE, proposer_geste={"a_afficher": question})
    tour = c.dire("j'ai semé des crosnes", _reponse(_appel("chercher_connaissance", question="crosne")),
                  _geste("fait", culture="crosne"), _texte())
    assert tour.texte == question


# ── Le stock prêt à montrer ──────────────────────────────────────────────────
_STOCK = {"a_afficher": "Ce que tu as en ce moment :\n- Betterave : 12 plants au carré nord", "varietes": []}


def test_le_stock_lu_seul_est_ecrit_par_l_application():
    c = Conversation(voir_stock=_STOCK)
    tour = c.dire("fais-moi l'inventaire", _reponse(_appel("voir_stock")), _texte("12 plants, et 3 kg récoltés."))
    assert tour.texte == _STOCK["a_afficher"]


@pytest.mark.parametrize("texte", ["Tu as de quoi remplir le carré nord.", ""])
def test_le_stock_lu_parmi_d_autres_laisse_la_reponse_au_modele(texte):
    c = Conversation(voir_stock=_STOCK, voir_plan={"parcelles": []})
    tour = c.dire("ai-je la place de tout mettre ?", _reponse(_appel("voir_stock"), _appel("voir_plan")), _texte(texte))
    assert tour.texte == (texte or svc_boucle.TEXTE_SANS_REPONSE)
