"""La fiche de saison se donne une seule fois par conversation, puis la réponse est courte (décision du porteur, 25/12/2026).

Le modèle est toujours simulé, les phrases sont inventées : aucune ne vient du jeu d'évaluation."""
from datetime import timedelta

import pytest

from app.services.compagnon import boucle as svc_boucle
from app.services.compagnon import fil as svc_fil
from app.services.compagnon import reponse_saison as svc_saison
from app.services.compagnon import reponses_ecrites as svc_ecrites
from tests.test_us342_boucle_compagnon import CTX, JOUR, MAINTENANT, ExecuteurEspion, ModeleScripte, _appel, _reponse

_FICHES = {
    "fenouil": {
        "culture": "fenouil", "date": "2026-11-14", "zone_climatique": "océanique (déduite)",
        "fenetres": [
            {"action": "semis_pleine_terre", "geste": "Semer en place", "fenetre": "mai à juillet", "mois": [5, 6, 7]},
            {"action": "plantation", "geste": "Planter", "fenetre": "juin à août", "mois": [6, 7, 8]}],
        "fiche": {"recolte": "août à octobre", "levee": "8 à 12 jours"}, "serre_chauffee": False},
    "aubergine": {
        "culture": "aubergine", "date": "2026-11-14", "zone_climatique": "océanique (déduite)",
        "fenetres": [{"action": "plantation", "geste": "Planter", "fenetre": "mai à juin", "mois": [5, 6]}],
        "fiche": {"recolte": "août à septembre"}, "serre_chauffee": False},
}
_CARTE = {"proposition": 7, "recapitulatif": [
    {"geste": "plantation", "culture": "fenouil", "date": "2026-11-14", "resume": "plantation · fenouil"}]}
_FENOUIL = svc_saison.ecrire(_FICHES["fenouil"], ("plantation",))
_BREF = svc_saison.en_bref(_FENOUIL)


class _Lectures(ExecuteurEspion):
    def __call__(self, nom, arguments):
        if nom == "situation_culture":
            self.donnees[nom] = _FICHES[arguments["culture"].rstrip("s")]
        return super().__call__(nom, arguments)


class Conversation:
    def __init__(self):
        self.tours: list = []
        self.instant = MAINTENANT

    def dire(self, phrase, *reponses, **options):
        self.instant += timedelta(minutes=1)
        self.executer, self.modele = _Lectures({"proposer_geste": _CARTE}), ModeleScripte(*reponses)
        tour = svc_boucle.jouer_tour(CTX, phrase, fil=svc_fil.construire(self.tours, self.instant), jour=JOUR,
                                     executer=self.executer, appeler=self.modele, maintenant=self.instant, **options)
        self.tours.append(svc_fil.TourFil(phrase, tour.texte, self.instant, messages=tuple(tour.messages),
                                          proposition_id=tour.propositions[-1] if tour.propositions else None))
        return tour


def _lire(culture="fenouil", envisage="planter", **plus):
    return _reponse(_appel("situation_culture", culture=culture, envisage=envisage, **plus))


def _texte(texte="Entendu."):
    return _reponse(texte=texte)


def _fiche_lue() -> Conversation:
    c = Conversation()
    assert c.dire("des fenouils à mettre en terre, ça me plairait", _lire(), _texte()).texte == _FENOUIL
    return c


def _vu(c: Conversation, appel: int = 0) -> str:
    return "\n".join(str(m.get("content")) for m in c.modele.appels[appel]["historique"] if m["role"] == "assistant")


# ── La cause : le modèle relisait la fiche et la recopiait ───────────────────
def test_le_modele_ne_relit_que_la_trace_de_la_fiche():
    c = _fiche_lue()
    c.dire("volontiers", _texte("Vise plutôt le mois de juin."))
    assert "- Récolter" not in _vu(c) and "Fiche de saison « fenouil »" in _vu(c) and "de juin à août" in _vu(c)
    assert c.tours[0].messages[-1]["content"] == _FENOUIL       # l'historique du jardinier, lui, la garde
    assert c.tours[1].texte_compagnon == "Vise plutôt le mois de juin."


def test_un_accord_apres_la_fiche_relance_le_modele_qui_la_recopie():
    c = _fiche_lue()
    tour = c.dire("volontiers", _texte(_FENOUIL), _texte("Alors on se retrouve en juin."))
    assert tour.texte == "Alors on se retrouve en juin." and len(c.modele.appels) == 2
    assert c.modele.appels[1]["historique"][-1]["content"] == svc_boucle.RAPPEL_FICHE_DEJA_DONNEE
    assert not any(svc_boucle.RAPPEL_FICHE_DEJA_DONNEE == m.get("content") for m in tour.messages)


def test_le_modele_qui_insiste_laisse_la_reponse_courte_de_l_application():
    c = _fiche_lue()
    tour = c.dire("volontiers", _texte(_FENOUIL), _texte(_FENOUIL))
    assert tour.texte == _BREF and len(c.modele.appels) == 2 and not tour.propositions


def test_une_date_ensuite_garde_seulement_ce_que_la_reponse_a_de_nouveau():
    c = _fiche_lue()
    tour = c.dire("après-demain", _texte(_FENOUIL.replace("maintenant", "après-demain")))
    assert tour.texte == ("Ce n'est pas la saison pour planter des fenouils : en les plantant après-demain, tu risques le gel "
                          "et une mauvaise reprise.")
    assert len(c.modele.appels) == 1


def test_la_trace_recopiee_ne_se_montre_pas():
    c = _fiche_lue()
    trace = svc_fil._trace_de_fiche("fenouil", _FENOUIL)
    assert c.dire("volontiers", _texte(f"{trace}\nOn attend juin.")).texte == "On attend juin."
    assert c.dire("volontiers", _texte(trace), _texte(trace)).texte == _BREF


def test_citer_une_periode_de_la_fiche_reste_possible():
    c = _fiche_lue()
    citation = "La bonne fenêtre : plantation de juin à août."
    assert c.dire("rappelle-moi juste les mois", _texte(citation)).texte == citation


# ── Une envie redéclarée ─────────────────────────────────────────────────────
@pytest.mark.parametrize("texte, attendu", [("Le massif du fond convient.", "Le massif du fond convient."), ("", _BREF)])
def test_une_envie_redeclaree_ne_redonne_pas_la_fiche(texte, attendu):
    c = _fiche_lue()
    tour = c.dire("volontiers, au fond", _lire(), _texte(texte))
    assert tour.texte == attendu and not tour.propositions
    lu = [m["content"] for m in c.modele.appels[1]["historique"] if m["role"] == "tool"][-1]
    assert svc_boucle.NOTE_FICHE_DEJA_DONNEE in lu


def test_un_autre_geste_sur_la_meme_culture_ne_donne_que_ce_qui_est_nouveau():
    tour = _fiche_lue().dire("ou alors en graines", _lire(envisage="semer"), _texte())
    assert "La bonne fenêtre : semis en place de mai à juillet." in tour.texte and "zone océanique" not in tour.texte


def test_une_autre_culture_a_sa_fiche_et_la_premiere_ne_revient_pas():
    c = _fiche_lue()
    assert "Aubergine, zone océanique :" in c.dire("et des aubergines", _lire("aubergine"), _texte()).texte
    assert c.dire("finalement les fenouils", _lire("fenouils"), _texte("Va pour le fenouil.")).texte == "Va pour le fenouil."


@pytest.mark.parametrize("envisage", ["planter", "aucune"])
def test_la_fiche_redemandee_est_redonnee(envisage):
    c = _fiche_lue()
    c.dire("volontiers", _texte())
    tour = c.dire("remontre-moi tout le calendrier du fenouil", _lire(envisage=envisage, revoir_la_fiche=True), _texte())
    assert tour.texte == _FENOUIL
    assert all("revoir_la_fiche" not in a for _, a in c.executer.appels)
    assert "- Récolter" not in c.dire("merci", _texte("Avec plaisir.")).texte


def test_une_nouvelle_conversation_redonne_la_fiche():
    c = _fiche_lue()
    c.instant += svc_fil.PAUSE + timedelta(minutes=5)
    assert c.dire("je repense aux fenouils", _lire(), _texte()).texte == _FENOUIL


def test_la_fiche_reste_donnee_quand_son_tour_est_compacte():
    c = _fiche_lue()
    for _ in range(svc_fil.TOURS_COMPLETS + 1):
        c.dire("bon", _texte("Bien."))
    assert svc_fil.construire(c.tours, c.instant).tours_compactes
    assert c.dire("ces fenouils, alors", _lire(), _texte("Toujours en juin.")).texte == "Toujours en juin."


# ── Ce qui doit rester ───────────────────────────────────────────────────────
def test_la_carte_hors_saison_garde_son_avertissement():
    geste = _reponse(_appel("proposer_geste", type="plantation", culture="fenouil", quantite=9, unite="plants"))
    tour = _fiche_lue().dire("9 plants de fenouil sont en terre", geste, _texte(_FENOUIL))
    assert tour.propositions == [7] and "Attention : ce n'est pas la saison" in tour.texte
    assert "- Récolter" not in tour.texte


def test_la_fiche_donnee_avec_la_question_du_doute_garde_la_question_dans_le_fil():
    c = Conversation()
    doute = _reponse(_appel("proposer_geste", type="plantation", culture="fenouil", etat_du_geste="incertain"))
    assert _FENOUIL in c.dire("fenouil, plantation", doute, _texte()).texte
    c.dire("euh", _texte("Prends ton temps."))
    assert svc_boucle.QUESTION_DOUTE in _vu(c) and "- Récolter" not in _vu(c)


def test_sans_les_reponses_ecrites_rien_ne_change():
    c = Conversation()
    c.dire("des fenouils à mettre en terre, ça me plairait", _lire(), _texte(_FENOUIL), reponses_ecrites=False)
    assert svc_fil.CLE_FICHES not in c.tours[0].messages[-1]
    tour = c.dire("volontiers", _lire(), _texte(_FENOUIL), reponses_ecrites=False)
    assert tour.texte == _FENOUIL and len(c.modele.appels) == 2 and _FENOUIL in _vu(c)
    lu = [m["content"] for m in c.modele.appels[1]["historique"] if m["role"] == "tool"][-1]
    assert svc_boucle.NOTE_FICHE_DEJA_DONNEE not in lu
    assert svc_boucle.REVOIR not in str(c.modele.appels[0]["outils"])
    assert svc_boucle.REVOIR in str(svc_boucle.schemas_des_outils())


def test_en_dessous_de_la_moitie_le_texte_est_intact():
    texte = "Tu peux viser :\n- Planter : juin à août\n- Récolter : août à octobre"
    assert svc_ecrites.sans_fiche_recopiee(texte, _FENOUIL) == texte
    assert svc_ecrites.sans_fiche_recopiee(f"**Bonne idée.**\n\n{_FENOUIL}", _FENOUIL) == "**Bonne idée.**"
