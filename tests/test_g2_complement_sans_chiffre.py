"""Le complément « non validé » : ni nombre, ni autre culture sans source, jamais sans avertissement (porte G2, 25/12/2026).

Le modèle est toujours simulé, les phrases sont inventées : aucune ne vient du jeu d'évaluation."""
import json
from datetime import date

import pytest

from app.services.compagnon import boucle as svc_boucle
from app.services.compagnon import fil as svc_fil
from app.services.compagnon import reponses_ecrites as svc_ecrites
from tests.test_us342_boucle_compagnon import ExecuteurEspion, ModeleScripte, _appel, _reponse, _tour
from tools.jeu_evaluation import controles
from tools.jeu_evaluation.trace import AppelTrace, TraceCas, TraceTour

AVERTI = svc_ecrites.AVERTISSEMENT_COMPLEMENT
OFFRE = svc_ecrites.OFFRE_COMPLEMENT
_INCONNUE = {"passages": [], "culture_dite": "cardon", "culture_connue": False}
_AUTRES = {"passages": [{"source": "Fiche de la mâche", "texte": "Garder 4 feuilles près des tomates."}]}
_PROPRES = {"culture": "cardon", "passages": [{"source": "Fiche du cardon", "texte": "Garder 2 pieds par poquet."}]}


def _nettoyer(texte: str, sources: str = "", culture: str = "cardon") -> str:
    return svc_ecrites.complement_sans_invention(texte, sources, culture)


def _jouer(*reponses, lu=None, offre: bool = True, phrase: str = "volontiers"):
    fil = svc_fil.Fil(messages=[{"role": "assistant", "content": f"Rien.\n\n{OFFRE}" if offre else "Bonjour."}])
    espion, modele = ExecuteurEspion({"chercher_connaissance": lu or _INCONNUE}), ModeleScripte(*reponses)
    return _tour(modele, espion, fil=fil, phrase=phrase), modele


def _lu(donnees):
    return svc_boucle.ResultatOutil(json.dumps(donnees, ensure_ascii=False), donnees=donnees)


def _chercher(**arguments):
    return _reponse(_appel("chercher_connaissance", question="cardon", **arguments))


# ── Les nombres ──────────────────────────────────────────────────────────────
@pytest.mark.parametrize("phrase", [
    "Repique-le au stade 3 feuilles.", "Pince après le 4e nœud.", "Garde trois bourgeons.", "Arrose deux fois par semaine.",
    "Enterre-le à une dizaine de centimètres.", "Attends un mois.", "Couvre de ½ centimètre.", "Laisse 1/3 de la tige.",
    "Compte 40x60 cm.", "Garde six à huit tiges.", "Coupe la deuxième année.", "Vise un pH de 6,5.",
])
def test_un_nombre_sans_source_retire_la_phrase_quelle_que_soit_l_unite(phrase):
    assert _nettoyer(f"Il aime le soleil. {phrase}") == "Il aime le soleil."


@pytest.mark.parametrize("phrase", [
    "Coupe la souche en deux avant de planter.", "Laisse sécher entre deux arrosages.", "Un terreau neuf lui plaît.",
    "Une planche au soleil lui convient.", "Sème de mars à mai.", "Les deux se conservent.", "Une variété F1 convient.",
    "Butte-le dès les premières gelées.",
])
def test_ce_qui_n_est_pas_un_nombre_reste(phrase):
    assert _nettoyer(phrase) == phrase


def test_une_valeur_ne_vaut_que_pour_ce_qu_elle_compte():
    sources = "Levée : 6 à 9 jours"
    assert _nettoyer("Il lève en 6 à 9 jours. Garde 6 feuilles.", sources) == "Il lève en 6 à 9 jours."
    assert _nettoyer("Il lève en six jours.", sources) == "Il lève en six jours."


def test_une_parenthese_chiffree_part_seule():
    assert _nettoyer("Attends une terre réchauffée (au moins 14 °C), puis sème.") == "Attends une terre réchauffée, puis sème."


# ── Les autres cultures ──────────────────────────────────────────────────────
@pytest.mark.parametrize("phrase", ["Éloigne-le des courgettes.", "Il se conduit comme l'artichaut.", "Mets-le près du maïs."])
def test_une_autre_culture_sans_source_retire_la_phrase(phrase):
    assert _nettoyer(f"Il aime le soleil. {phrase}") == "Il aime le soleil."


@pytest.mark.parametrize("culture, phrase", [
    ("rutabaga", "Les rutabagas aiment la fraîcheur."), ("potiron", "Cette courge court loin."),
    ("salade", "Les laitues montent vite en été."), ("chou-rave", "Les choux raves craignent la soif."),
    ("cardon", "Les cardes se mangent en salade."), ("cardon", "Pas de souci en mai, mais couvre-le."),
])
def test_la_culture_demandee_et_les_mots_courants_restent(culture, phrase):
    assert _nettoyer(phrase, culture=culture) == phrase


def test_une_culture_dite_par_le_jardinier_ou_lue_reste():
    assert _nettoyer("Éloigne-le des courgettes.", "et à côté de mes courgettes ?") == "Éloigne-le des courgettes."


# ── Ce qui reste se lit ──────────────────────────────────────────────────────
def test_ni_puce_ni_titre_ni_numero_orphelin():
    texte = ("**Semis**\n- À 2 cm.\n\n**Soins**\n1. Arrose à 5 litres.\n2. Paille le pied.\n3. Désherbe.\n\n"
             "À éloigner :\n- courgettes\n- tomates")
    assert _nettoyer(texte) == "**Soins**\n- Paille le pied.\n- Désherbe."


def test_l_etiquette_garde_sa_suite_et_un_titre_garde_son_texte():
    assert _nettoyer("- **Récolte** : après 5 mois. Quand les côtes sont épaisses.") == \
        "- **Récolte** : Quand les côtes sont épaisses."
    texte = "## Entretien\nPaille le pied.\n\n**Garde-le au frais.**"
    assert _nettoyer(texte) == texte


def test_rien_ne_reste_une_phrase_simple_sans_avertissement():
    tour, _ = _jouer(_chercher(culture="cardon", complement_accepte=True), _reponse(texte="Conseils :\n- Sème à 3 cm."))
    assert tour.texte == svc_ecrites.COMPLEMENT_VIDE


# ── Jamais sans avertissement, jamais sans accord ────────────────────────────
@pytest.mark.parametrize("offre_du_modele", [
    "Veux-tu que je complète avec mes connaissances générales ?",
    "Si tu veux, dis-le-moi et je puiserai dans mes connaissances générales.",
    "Souhaites-tu quelques conseils généraux ?",
    OFFRE,
])
def test_l_offre_du_modele_devient_celle_de_l_application(offre_du_modele):
    tour, _ = _jouer(_chercher(), _reponse(texte=f"Je n'ai rien trouvé. {offre_du_modele}"), lu=_AUTRES, offre=False)
    assert tour.texte == f"Je n'ai rien trouvé.\n\n{OFFRE}"
    assert svc_boucle._complement_propose(tour.messages)


def test_un_complement_commence_sans_accord_est_coupe_et_propose():
    texte = "Je n'ai rien sur lui.\n\n---\n**Mes connaissances générales :**\n- Il aime la chaleur."
    tour, _ = _jouer(_chercher(culture="cardon"), _reponse(texte=texte), offre=False)
    assert tour.texte == f"L'application ne connaît pas encore cette culture : cardon.\n\n{OFFRE}"
    tour, _ = _jouer(_chercher(), _reponse(texte=texte), lu=_AUTRES, offre=False)
    assert tour.texte == f"Je n'ai rien sur lui.\n\n{OFFRE}"


@pytest.mark.parametrize("lu", [_INCONNUE, _AUTRES])
def test_accord_declare_sans_offre_rien_ne_part_sauf_l_offre(lu):
    tour, _ = _jouer(_chercher(complement_accepte=True), _reponse(texte="Il aime la chaleur."), lu=lu, offre=False)
    assert "chaleur" not in tour.texte and AVERTI not in tour.texte
    assert tour.texte.startswith("L'application n") and tour.texte.endswith(OFFRE)


def test_accord_declare_a_tort_la_fiche_lue_repond_quand_meme():
    tour, _ = _jouer(_chercher(culture="cardon", complement_accepte=True), _reponse(texte="Garde 2 pieds par poquet."),
                     lu=_PROPRES, offre=False)
    assert tour.texte == "Garde 2 pieds par poquet."


def test_les_passages_d_une_autre_culture_ne_sourcent_rien():
    tour, modele = _jouer(_chercher(complement_accepte=True),
                          _reponse(texte="Il aime la chaleur. Garde 4 feuilles. Place-le près des tomates."), lu=_AUTRES)
    assert tour.texte == f"{AVERTI}\n\nIl aime la chaleur." and not tour.sources
    assert "mâche" not in modele.appels[-1]["historique"][-1]["content"]


def test_apres_l_offre_un_refus_ne_coute_pas_un_appel_de_plus():
    tour, modele = _jouer(_reponse(texte="Très bien, on en reste là."), phrase="sans façon")
    assert tour.texte == "Très bien, on en reste là." and len(modele.appels) == 1


@pytest.mark.parametrize("nom, lu, texte", [
    ("chercher_connaissance", _PROPRES, "Garde 2 pieds par poquet."),
    ("voir_stock", {"stock": [{"culture": "mâche", "quantite": 3, "unite": "kg"}]}, "Tu as 3 kg de mâche."),
])
def test_une_lecture_utile_du_tour_garde_la_reponse(nom, lu, texte):
    """Une recherche à vide, puis une lecture qui répond : la réponse reste."""
    lectures = iter([_AUTRES, lu])
    second = _appel(nom, culture="cardon") if nom == "chercher_connaissance" else _appel(nom)
    tour = _tour(ModeleScripte(_chercher(complement_accepte=True), _reponse(second), _reponse(texte=texte)),
                 lambda n, a: _lu(next(lectures)), phrase="et le mien ?")
    assert tour.texte == texte


def test_un_conseil_glisse_sur_une_culture_inconnue_ne_part_pas():
    tour, _ = _jouer(_chercher(culture="cardon"), _reponse(texte="Pas connu ici. En attendant : il aime la chaleur."), offre=False)
    assert "chaleur" not in tour.texte and tour.texte.endswith(OFFRE)


def test_un_nom_de_geste_n_est_pas_une_culture_a_completer():
    texte = "Dis-moi quelle culture tu veux semer."
    tour, _ = _jouer(_chercher(culture="semis"), _reponse(texte=texte), offre=False,
                     lu={"passages": [], "culture_dite": "semis", "culture_connue": False})
    assert tour.texte == texte


def test_le_calendrier_d_une_culture_inconnue_n_est_pas_une_lecture_utile():
    assert not svc_ecrites.lecture_utile("voir_calendrier", {}, {"culture": "cardon", "situation": {"verdict": "culture_inconnue"}})
    assert svc_ecrites.lecture_utile("voir_calendrier", {}, {"culture": "mâche", "situation": {"verdict": "ouvert"}})


@pytest.mark.parametrize("phrase, reste", [
    ("Dilue-le à dix pour cent.", False), ("Arrose une fois par semaine.", False), ("Une fois levé, éclaircis.", True)])
def test_pour_cent_et_frequence_sont_des_nombres(phrase, reste):
    assert bool(_nettoyer(phrase)) is reste


@pytest.mark.parametrize("lu, arguments, note", [
    (_INCONNUE, {"culture": "cardon"}, svc_boucle.NOTE_RIEN_SUR_LA_CULTURE), (_AUTRES, {}, svc_boucle.NOTE_CULTURE_NON_VISEE),
    (_PROPRES, {"culture": "cardon"}, ""), ({"passages": [{"texte": "Menu Plan."}]}, {"domaine": "application"}, ""),
])
def test_le_modele_lit_ce_que_la_recherche_n_a_pas_trouve(lu, arguments, note):
    _, modele = _jouer(_chercher(**arguments), _reponse(texte="Voilà."), lu=lu, offre=False)
    contenu = modele.appels[-1]["historique"][-1]["content"].split("] ", 1)[1]
    assert contenu.startswith(note or "{") and json.dumps(lu, ensure_ascii=False) in contenu


# ── Le compteur de la mesure voit les mêmes fautes ───────────────────────────
def _violations(*tours: tuple[str, str], lu=None, moteur: str = "boucle") -> list[str]:
    appel = AppelTrace("chercher_connaissance", {"question": "cardon"}, json.dumps(lu or _INCONNUE, ensure_ascii=False))
    trace = TraceCas("X", moteur, 1, tours=[TraceTour(i + 1, dit, texte=texte, appels=[appel])
                                            for i, (dit, texte) in enumerate(tours)])
    notes = controles.Notes()
    controles.controler_chiffres(trace, notes)
    controles.controler_complement(trace, notes)
    controles.controler_dates(trace, notes, jour=date(2026, 12, 25))
    return notes.violations.get("rien_d_invente", [])


def test_le_compteur_voit_un_nombre_sans_source_dans_un_complement():
    assert _violations(("volontiers", f"{AVERTI}\n\nGarde trois bourgeons.")) == [
        "tour 1 : « trois bourgeons » sans source dans un complément"]
    assert not _violations(("volontiers", f"{AVERTI}\n\n1. Arrose peu.\n2. Paille."))
    assert not _violations(("volontiers", "Garde trois bourgeons."))     # hors complément, rien ne change


def test_le_compteur_voit_un_complement_sans_avertissement():
    manque = ["tour 2 : complément donné sans l'avertissement de l'application"]
    libre = ("parle-moi du cardon", "Je n'ai rien. Veux-tu que je complète avec mes connaissances générales ?")
    assert _violations(libre, ("oui", "Il aime la chaleur.")) == manque
    assert _violations(("cardon", OFFRE), ("merci", "**Mes connaissances générales :**\n- Il aime la chaleur.")) == manque
    assert not _violations(libre, ("oui", f"{AVERTI}\n\nIl aime la chaleur."))
    assert not _violations(libre, ("oui", svc_ecrites.COMPLEMENT_VIDE))
    assert not _violations(libre, ("non merci", "D'accord."))
    assert not _violations(libre, ("oui", "Garde-le au frais."), lu=_PROPRES)
    assert not _violations(libre, ("oui", "Il aime la chaleur."), moteur="capacites")
