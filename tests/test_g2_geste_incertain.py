"""Ni fait ni envisagé : l'application informe puis demande, avec deux boutons (décision du porteur, 24/12/2026)."""
from datetime import date, datetime

from app.services.compagnon import boucle as svc_boucle
from app.services.compagnon import fil as svc_fil
from app.services.compagnon import reponse_saison as svc_saison
from tests.test_us342_boucle_compagnon import ExecuteurEspion, ModeleScripte, _appel, _reponse, _tour

_HORS_SAISON = {
    "culture": "courgette", "date": "2026-11-14",
    "fenetres": [{"action": "semis_pleine_terre", "geste": "Semer en place", "fenetre": "mai à juin", "mois": [5, 6]}],
}


def _carte(culture: str, geste: str = "semis", jour: str = "2026-11-14") -> dict:
    return {"proposition": 7, "recapitulatif": [
        {"geste": geste, "culture": culture, "date": jour, "resume": f"{geste} · {culture} · {jour}"}]}


def _geste(etat: str, **plus):
    return _appel("proposer_geste", type=plus.pop("type", "semis"), culture="courgette", etat_du_geste=etat, **plus)


def test_le_doute_informe_puis_demande_sans_carte():
    executer = ExecuteurEspion({"situation_culture": _HORS_SAISON})
    modele = ModeleScripte(_reponse(_geste("incertain")), _reponse(texte="Voici."))
    tour = _tour(modele, executer, phrase="courgette, semis")
    assert not tour.propositions
    assert [n for n, _ in executer.appels] == ["situation_culture"]
    assert "pas la saison" in tour.texte and tour.texte.endswith(svc_boucle.QUESTION_DOUTE)
    assert tour.choix == ["Noter", "J'y pense"]


def test_le_doute_est_le_meme_pour_un_geste_sans_saison():
    modele = ModeleScripte(_reponse(_geste("incertain", type="recolte")), _reponse(texte="Voici."))
    tour = _tour(modele, phrase="courgette, récolte")
    assert tour.texte == f"Récolte courgette : {svc_boucle.QUESTION_DOUTE}"
    assert tour.choix


def test_le_modele_ne_leve_pas_son_propre_doute_dans_le_tour():
    executer = ExecuteurEspion()
    modele = ModeleScripte(_reponse(_geste("incertain")), _reponse(_geste("fait")), _reponse(texte="Voici."))
    tour = _tour(modele, executer, phrase="courgette, semis")
    assert "proposer_geste" not in [n for n, _ in executer.appels] and not tour.propositions


def test_une_quantite_dite_va_droit_a_la_carte():
    executer = ExecuteurEspion({"proposer_geste": _carte("courgette")})
    modele = ModeleScripte(_reponse(_geste("incertain", quantite=4, unite="graines")), _reponse(texte="Voici."))
    tour = _tour(modele, executer, phrase="semer 4 graines de courgette")
    assert tour.propositions == [7] and not tour.choix


def test_le_bouton_j_y_pense_ne_coute_aucun_appel():
    avant = _tour(ModeleScripte(_reponse(_geste("incertain")), _reponse(texte="Voici.")),
                  ExecuteurEspion({"situation_culture": _HORS_SAISON}), phrase="courgette, semis")
    fil = svc_fil.construire([svc_fil.TourFil("courgette, semis", avant.texte, datetime(2026, 11, 14, 9, 0),
                                              messages=tuple(avant.messages))], datetime(2026, 11, 14, 9, 5))
    modele = ModeleScripte()
    tour = _tour(modele, fil=fil, phrase=svc_boucle.CHOIX_J_Y_PENSE)
    assert tour.texte == svc_boucle.TEXTE_J_Y_PENSE and not modele.appels


def test_la_carte_hors_saison_garde_la_carte_et_dit_le_risque():
    executer = ExecuteurEspion({"proposer_geste": _carte("courgette"), "situation_culture": _HORS_SAISON})
    modele = ModeleScripte(_reponse(_geste("fait", quantite=4, unite="graines")), _reponse(texte="Voici."))
    tour = _tour(modele, executer, phrase="j'ai semé 4 graines de courgette")
    assert tour.propositions == [7]
    assert "Rien n'est noté avant ta confirmation." in tour.texte and "pas la saison" in tour.texte


def test_un_geste_date_en_saison_n_est_pas_signale():
    assert svc_saison.risque({**_HORS_SAISON, "date": "2026-05-20"}, ("semis_pleine_terre",)) is None


def test_la_date_de_demain_est_donnee():
    variable = svc_boucle.prompt_variable(date(2026, 12, 31), svc_fil.Fil())
    assert "Aujourd'hui : jeudi 2026-12-31. Demain : vendredi 2027-01-01." in variable


def test_la_quantite_d_une_carte_passee_ne_remplit_pas_le_geste_suivant():
    """C'est le numéro de carte gardé avec le tour qui compte, pas le texte affiché."""
    carte = svc_fil.TourFil("4", "Voilà.", datetime(2026, 11, 14, 9, 0), proposition_id=7)
    fil = svc_fil.construire([carte], datetime(2026, 11, 14, 9, 5))
    executer = ExecuteurEspion({"situation_culture": _HORS_SAISON})
    modele = ModeleScripte(_reponse(_geste("incertain", quantite=4, unite="graines")), _reponse(texte="Voici."))
    tour = _tour(modele, executer, fil=fil, phrase="courgette, semis")
    assert not tour.propositions and tour.choix == ["Noter", "J'y pense"]


def test_apres_la_question_de_quantite_une_reponse_sans_chiffre_la_redemande_sans_redouter():
    question = {"a_afficher": "Combien de graines de courgette ?"}
    premier = _tour(ModeleScripte(_reponse(_geste("fait")), _reponse(texte="Voici.")),
                    ExecuteurEspion({"proposer_geste": question}), phrase="noté")
    cultures = svc_boucle._cultures_en_question(premier)
    assert cultures == ["courgette"]
    messages = [*premier.messages[:-1], {**premier.messages[-1], svc_fil.CLE_QUESTION: cultures}]
    avant = svc_fil.TourFil("noté", premier.texte, datetime(2026, 11, 14, 9, 0), messages=tuple(messages))
    fil = svc_fil.construire([avant], datetime(2026, 11, 14, 9, 5))
    assert not any(svc_fil.CLE_QUESTION in m for m in fil.messages)     # jamais envoyé au modèle

    executer = ExecuteurEspion({"proposer_geste": question})
    second = _tour(ModeleScripte(_reponse(_geste("incertain")), _reponse(texte="Voici.")),
                   executer, fil=fil, phrase="une petite poignée")
    assert [n for n, _ in executer.appels] == ["proposer_geste"]
    assert not second.choix and second.texte == question["a_afficher"]
