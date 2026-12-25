"""Une culture que l'application ne connaît pas : ce qui est possible est dit juste, aucun menu inventé (porte G2).

Le modèle est toujours simulé, les phrases et les cultures sont inventées : aucune ne vient du jeu d'évaluation."""
from pathlib import Path

import pytest

from app.services import connaissance
from app.services.capacites import registre
from app.services.capacites.lectures import TEXTE_AJOUTER_UNE_CULTURE
from app.services.compagnon import fil as svc_fil
from app.services.compagnon import gestes_conversation as svc_gestes_dits
from app.services.compagnon import reponses_ecrites as svc_ecrites
from app.services.context import TenantContext
from database.models import CultureConfig, Potager, User
from tests.test_us342_boucle_compagnon import MAINTENANT, ExecuteurEspion, ModeleScripte, _appel, _reponse, _tour
from tools import ingerer_connaissance as ing

RACINE = Path(__file__).resolve().parents[1]
CTX = TenantContext(user_id=1, potager_id=1, role="owner")
INCONNUE = {"passages": [], "culture_dite": "crosne", "culture_connue": False,
            "message": "« crosne » n'est pas dans le référentiel des cultures : Rien dans le corpus."}


@pytest.fixture
def base(test_db):
    test_db.add(User(id=1, email="a@potager.test"))
    test_db.flush()
    test_db.add(Potager(id=1, nom="Jardin A", proprietaire_id=1, zone_climatique="oceanique"))
    test_db.add(CultureConfig(nom="blette", type_organe_recolte="végétatif"))
    test_db.commit()
    return test_db


# ── 1. Ce que l'application permet vraiment ──────────────────────────────────
def test_une_plantation_d_une_culture_inconnue_se_note(base):
    item = {"action": "plantation", "culture": "crosne", "quantite": 6, "unite": "plants"}
    preparation = svc_gestes_dits.controler(base, CTX, [item], "planté 6 crosnes")
    assert not preparation.precision and preparation.items


def test_un_premier_semis_d_une_culture_inconnue_passe_par_telegram(base):
    item = {"action": "semis", "culture": "crosne", "quantite": 12, "unite": "graines"}
    preparation = svc_gestes_dits.controler(base, CTX, [item], "semé 12 crosnes")
    assert "Telegram" in preparation.precision and not preparation.items


# ── 2. Les outils le disent sur place ────────────────────────────────────────
@pytest.mark.parametrize("outil, arguments", [
    ("situation_culture", {"culture": "crosne"}),
    ("chercher_connaissance", {"question": "conduite du crosne", "culture": "crosne"}),
    ("chercher_connaissance", {"question": "mode d'emploi", "culture": "crosne", "domaine": "application"}),
])
def test_la_lecture_porte_la_reponse_sans_renvoyer_a_une_recherche(base, outil, arguments):
    assert registre.appeler(base, CTX, outil, arguments)["pour_l_ajouter"] == TEXTE_AJOUTER_UNE_CULTURE


def test_le_texte_dit_la_limite_et_ne_renvoie_a_aucun_outil():
    assert "chercher_connaissance" not in TEXTE_AJOUTER_UNE_CULTURE
    assert TEXTE_AJOUTER_UNE_CULTURE.startswith("À dire seulement si le jardinier demande")
    assert "ne sait pas encore ajouter" in TEXTE_AJOUTER_UNE_CULTURE and "geste" not in TEXTE_AJOUTER_UNE_CULTURE


def test_ce_qui_se_note_quand_meme_n_est_dit_qu_a_qui_demande_le_mode_d_emploi(base):
    demande = {"question": "mode d'emploi", "culture": "crosne"}
    assert "pour_completer" not in registre.appeler(base, CTX, "chercher_connaissance", demande)
    dit = registre.appeler(base, CTX, "chercher_connaissance", {**demande, "domaine": "application"})["pour_completer"]
    assert "plantation ici" in dit and "semis sur Telegram" in dit


# ── 3. Le mode d'emploi se retrouve ──────────────────────────────────────────
@pytest.mark.parametrize("question", [
    "comment faire entrer dans l'application une culture qu'elle ne connaît pas ?",
    "peut-on proposer une nouvelle culture absente du catalogue ?",
])
def test_la_bonne_fiche_sort_dans_les_trois_premiers(base, question):
    rapport = ing.Rapport()
    for chemin in sorted((RACINE / "data" / "connaissance" / "doc_app").glob("*.md")):
        if chemin.name != "README.md":
            ing.ingerer_fichier(base, chemin, RACINE, rapport)
    passages = connaissance.rechercher(base, CTX, question, domaine="application").passages[:3]
    assert any("culture qu'elle ne connaît pas" in (p.intitule or "") for p in passages)


# ── 4. Un écran ou un bouton qui n'existe pas ────────────────────────────────
def test_les_noms_connus_sont_ceux_de_l_application():
    lus = [f.read_text(encoding="utf-8") for f in (RACINE / "frontend" / "src").rglob("*.js*") if ".test." not in f.name]
    tout = svc_ecrites._nom_nu(" ".join(lus))
    absents = [n for n in svc_ecrites.NOMS_DE_L_APPLICATION if svc_ecrites._nom_nu(n) not in tout]
    assert absents == []


@pytest.mark.parametrize("texte, attendu", [
    ("Je n'ai pas sa fiche.\nVa dans **Réglages** > **Créer une espèce**. Elle sera ensuite validée.", "Je n'ai pas sa fiche."),
    ("Je n'ai pas sa fiche.\n\nTouche le bouton « Nouvelle espèce » en bas.", "Je n'ai pas sa fiche."),
    ("Ouvre **Outils > Espèces perso**.", svc_ecrites.SANS_CHEMIN),
])
def test_un_chemin_qui_n_existe_pas_est_retire(texte, attendu):
    assert svc_ecrites.sans_chemin_invente(texte, "crosne") == attendu


@pytest.mark.parametrize("texte", [
    "Ouvre **Pépinière** > **Lots**, puis touche **Noter**.",
    "Touche le bouton **Exporter la récolte**.",                       # lu dans un passage
    "Va dans **Plan** › la parcelle **carré du puits** › champ « Abri ».",  # une parcelle lue
    "Tape **/calendrier** ou le menu **/aide**.",
    "Le **crosne** aime un sol **frais > sec**, d'après la fiche « Sols ».\n- **Sol** : léger",
    "Source : Blette, rubrique \"Arroser la blette en plein été\".",
])
def test_un_vrai_chemin_et_un_simple_gras_restent(texte):
    lu = '{"parcelle": "carré du puits", "texte": "Le bouton **Exporter la récolte** ; sol frais, sec"}'
    assert svc_ecrites.sans_chemin_invente(texte, lu) == texte


def test_la_boucle_retire_le_chemin_invente():
    modele = ModeleScripte(
        _reponse(_appel("chercher_connaissance", question="ajouter une espèce", domaine="application")),
        _reponse(texte="L'application ne connaît pas le crosne.\nOuvre **Réglages** > **Créer une espèce**."))
    executer = ExecuteurEspion({"chercher_connaissance": {"passages": [], "message": "Rien dans le corpus."}})
    texte = _tour(modele, executer, svc_fil.construire([], MAINTENANT), phrase="et je l'ajoute où, ce crosne ?").texte
    assert texte == "L'application ne connaît pas le crosne."


# ── 5. L'offre n'est ni dédoublée ni orpheline ───────────────────────────────
@pytest.mark.parametrize("recopie", [
    svc_ecrites.OFFRE_COMPLEMENT,
    svc_ecrites.OFFRE_COMPLEMENT.replace("? ", "?\n\n"),
    "Je peux compléter sur le crosne ? Elles ne sont pas validées par l'application.",
])
def test_l_offre_recopiee_par_le_modele_n_apparait_qu_une_fois(recopie):
    modele = ModeleScripte(_reponse(_appel("chercher_connaissance", question="crosne", culture="crosne")),
                           _reponse(texte=f"L'application ne connaît pas le crosne.\n\n{recopie}"))
    texte = _tour(modele, ExecuteurEspion({"chercher_connaissance": INCONNUE}), svc_fil.construire([], MAINTENANT),
                  phrase="parle-moi du crosne").texte
    assert texte == f"{svc_ecrites.savoir_sans_fiche(INCONNUE)}\n\n{svc_ecrites.OFFRE_COMPLEMENT}"
    assert svc_ecrites.sans_question(f"Rien sur lui.\n\n{recopie}") == "Rien sur lui."


def test_une_phrase_utile_avant_l_offre_reste():
    texte = "Le crosne n'est pas connu de l'application. Ses périodes ne sont pas renseignées."
    assert svc_ecrites.sans_question(texte) == texte


@pytest.mark.parametrize("texte", ["L'option **pleine terre** est la plus sûre ici.", "Touche le bouton « J'y pense »."])
def test_une_option_de_culture_et_un_vrai_bouton_restent(texte):
    assert svc_ecrites.sans_chemin_invente(texte, "") == texte
