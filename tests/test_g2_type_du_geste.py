"""Le type d'un geste en doute suit le verbe que le modèle déclare d'abord (Plan G2, cas « planter » mal écrit).

La phrase n'est jamais lue par le code : ces tests comparent deux déclarations du modèle, `verbe_du_jardinier` et `type`."""
from datetime import datetime

import pytest

from app.services.capacites import registre as svc_registre
from app.services.compagnon import boucle as svc_boucle
from app.services.compagnon import fil as svc_fil
from tests.test_us342_boucle_compagnon import ExecuteurEspion, ModeleScripte, _appel, _reponse, _tour

_SEMER = {"action": "semis_pleine_terre", "geste": "Semer en place", "fenetre": "avril à mai", "mois": [4, 5]}
_PLANTER = {"action": "plantation", "geste": "Planter", "fenetre": "mai à juin", "mois": [5, 6]}


_TOUR = svc_boucle.TourBoucle(phrase="")


def _situation(*fenetres: dict) -> dict:
    return {"situation_culture": {"culture": "chou-rave", "date": "2026-11-14", "fenetres": list(fenetres)}}


def _geste(verbe: str, type_geste: str, etat: str = "incertain", **plus):
    return _appel("proposer_geste", verbe_du_jardinier=verbe, type=type_geste, culture="chou-rave",
                  etat_du_geste=etat, **plus)


def _jouer(appel, *fenetres: dict, phrase: str = "chou-rave au fond du jardin"):
    executer = ExecuteurEspion(_situation(*fenetres))
    tour = _tour(ModeleScripte(_reponse(appel), _reponse(texte="Voici.")), executer, phrase=phrase)
    return tour, executer


def _parametres() -> dict:
    return next(s["function"]["parameters"] for s in svc_boucle.schemas_des_outils()
                if s["function"]["name"] == "proposer_geste")


def test_le_verbe_se_declare_avant_le_type_et_le_mcp_ne_le_connait_pas():
    parametres = _parametres()
    assert list(parametres["properties"])[:2] == [svc_boucle.VERBE, "type"]
    assert parametres["required"] == [svc_boucle.VERBE, "type", svc_boucle.ETAT_GESTE]
    registre = svc_registre.REGISTRE["proposer_geste"].schema_entree()
    assert svc_boucle.VERBE not in registre["properties"] and svc_boucle.VERBE not in registre["required"]


def test_planter_declare_avec_semis_pose_la_question_et_la_saison_de_la_plantation():
    tour, _ = _jouer(_geste("planter", "semis"), _SEMER, _PLANTER)
    assert tour.texte.endswith(f"Plantation chou-rave : {svc_boucle.QUESTION_DOUTE}")
    assert "plantation de mai à juin" in tour.texte and "pas la saison pour planter" in tour.texte
    assert [(g.type, g.culture) for g in tour.suspens] == [("plantation", "chou-rave")]
    assert not tour.propositions and tour.appels[0].verbe == "planter"


def test_semer_declare_avec_plantation_pose_la_question_du_semis():
    tour, _ = _jouer(_geste("semer", "plantation"), _SEMER, _PLANTER)
    assert tour.texte.endswith(f"Semis chou-rave : {svc_boucle.QUESTION_DOUTE}")


def test_le_meme_desaccord_repete_ne_pose_qu_une_question():
    modele = ModeleScripte(_reponse(_geste("planter", "semis")),
                           _reponse(_geste("planter", "semis", sans_parcelle=True)), _reponse(texte="Voici."))
    tour = _tour(modele, ExecuteurEspion(_situation(_SEMER, _PLANTER)), phrase="chou-rave au fond du jardin")
    assert tour.doutes == [("plantation", "chou-rave")]


def test_une_culture_qui_ne_se_plante_pas_reste_un_semis():
    tour, _ = _jouer(_geste("planter", "semis"), _SEMER)
    assert tour.texte.endswith(f"Semis chou-rave : {svc_boucle.QUESTION_DOUTE}")


def test_sans_fenetre_connue_le_verbe_l_emporte():
    tour, _ = _jouer(_geste("planter", "semis"))
    assert tour.doutes == [("plantation", "chou-rave")]


@pytest.mark.parametrize("verbe, type_geste", [("autre", "semis"), ("", "semis"), ("planter", "recolte"),
                                               ("semer", "semis"), ("planter", "plantation")])
def test_sans_desaccord_rien_ne_change_et_rien_n_est_relu(verbe, type_geste):
    arguments = {"type": type_geste, "culture": "chou-rave", "etat_du_geste": "incertain"}
    executer = ExecuteurEspion(_situation(_SEMER, _PLANTER))
    assert svc_boucle._accorder_au_verbe(arguments, verbe, _TOUR, executer) is arguments
    assert not executer.appels


@pytest.mark.parametrize("etat, plus", [("fait", {}), ("incertain", {"quantite": 30}), ("incertain", {"unite": "graines"})])
def test_un_geste_fait_ou_precise_garde_son_type(etat, plus):
    """« J'ai planté 30 graines » est un semis : l'écriture ne dépend pas du verbe."""
    arguments = {"type": "semis", "culture": "chou-rave", "etat_du_geste": etat, **plus}
    executer = ExecuteurEspion(_situation(_SEMER, _PLANTER))
    assert svc_boucle._accorder_au_verbe(arguments, "planter", _TOUR, executer) is arguments
    assert not executer.appels


def _fil_apres_la_question() -> svc_fil.Fil:
    avant, _ = _jouer(_geste("planter", "semis"), _SEMER, _PLANTER)
    instant = datetime(2026, 11, 14, 9, 0)
    return svc_fil.construire([svc_fil.TourFil(avant.phrase, avant.texte, instant, messages=tuple(avant.messages))],
                              datetime(2026, 11, 14, 9, 5))


def test_le_bouton_noter_garde_le_type_de_la_question():
    """La question disait « Plantation » : le modèle qui revient à `semis` ne change pas ce que le jardinier a accepté."""
    executer = ExecuteurEspion({"proposer_geste": {"proposition": None, "a_afficher": "Combien de plants ?"}})
    tour = _tour(ModeleScripte(_reponse(_geste("planter", "semis", "fait")), _reponse(texte="Voici.")), executer,
                 fil=_fil_apres_la_question(), phrase=svc_boucle.CHOIX_NOTER)
    assert [a["type"] for n, a in executer.appels if n == "proposer_geste"] == ["plantation"]
    assert tour.texte == "Combien de plants ?"


def test_une_quantite_dite_ensuite_ne_pose_pas_une_question_sur_l_autre_geste():
    modele = ModeleScripte(_reponse(_geste("planter", "semis", quantite=8, unite="plants")), _reponse(texte="Voici."))
    tour = _tour(modele, ExecuteurEspion(), fil=_fil_apres_la_question(), phrase="8")
    assert not tour.propositions and not tour.doutes
    assert [(g.type, g.culture) for g in tour.suspens] == [("plantation", "chou-rave")]


def test_la_capacite_ne_recoit_jamais_le_verbe():
    executer = ExecuteurEspion({"proposer_geste": {"proposition": 5, "recapitulatif": []}})
    _tour(ModeleScripte(_reponse(_geste("semer", "semis", "fait", quantite=30, unite="graines")),
                        _reponse(texte="Voici.")), executer, phrase="chou-rave en terrine ce matin, une trentaine")
    (nom, arguments), = [a for a in executer.appels if a[0] == "proposer_geste"]
    assert svc_boucle.VERBE not in arguments and arguments["type"] == "semis"


def test_le_type_ne_vient_pas_de_la_phrase():
    """Deux phrases quelconques, mêmes déclarations : même réponse."""
    textes = {_jouer(_geste("planter", "semis"), _SEMER, _PLANTER, phrase=p)[0].texte for p in ("chou-rave", "semer")}
    assert len(textes) == 1


@pytest.mark.parametrize("demande", [False, True])
def test_un_geste_fait_apres_une_envie_garde_son_type(demande):
    """Il songeait à planter, il a semé en godet : l'envie d'avant ne change pas le geste déclaré fait."""
    tour = svc_boucle.TourBoucle(phrase="", suspens=[svc_fil.GesteEnSuspens("plantation", "chou-rave", demande)])
    declare = {"type": "semis", "culture": "chou-rave", "quantite": 30, svc_boucle.ETAT_GESTE: svc_boucle.FAIT}
    assert svc_boucle._accorder_au_verbe(dict(declare), "planter", tour, None) == declare
