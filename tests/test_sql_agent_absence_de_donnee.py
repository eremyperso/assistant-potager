"""[US-093 / CA6, révisé le 16/12] Une recherche qui ne trouve rien se dit telle quelle.

« J'ai cherché ce geste sur cette culture, il n'y a rien » est une réponse : le modèle n'est pas
appelé pour improviser à sa place. « Je n'ai pas compris la question » garde sa remontée.
"""
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.services.context import TenantContext
from database.db import Base
from database.models import Evenement
from llm import routeur
from llm.sql_agent import AbsenceDeDonnee, QueryAgent


@pytest.fixture
def agent():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine)()
    maintenant = datetime.now()
    db.add_all([
        Evenement(type_action="plantation", culture="céleri", quantite=6.0, unite="plants",
                  date=maintenant, potager_id=1),
        Evenement(type_action="recolte", culture="fève", date=maintenant, potager_id=1),
    ])
    db.commit()
    yield QueryAgent(db, potager_id=1)
    db.close()


@pytest.mark.parametrize("intent, attendu", [
    ({"action": "recolte", "culture": "celeri", "query_type": "quantite"},
     "Je n'ai aucune récolte enregistrée pour céleri sur les 12 derniers mois."),
    ({"action": "semis", "culture": "celeri", "query_type": "date"},
     "Je n'ai aucun semis enregistré pour céleri sur les 12 derniers mois."),
    ({"action": None, "culture": "panais"},
     "Je n'ai rien d'enregistré pour panais sur les 12 derniers mois."),
])
def test_recherche_vide_signalee(agent, intent, attendu):
    texte, confiant = agent.answer_avec_confiance("question", intent)
    assert not confiant
    assert isinstance(texte, AbsenceDeDonnee)
    assert texte == attendu


def test_geste_sans_quantite_n_est_pas_une_absence(agent):
    texte, confiant = agent.answer_avec_confiance(
        "question", {"action": "recolte", "culture": "feve", "query_type": "quantite"})
    assert confiant
    assert "sans quantité" in texte
    assert "aucune" not in texte.lower()


@pytest.mark.parametrize("intent", [
    {"action": None, "culture": None},
    {"action": "observation", "culture": None},
])
def test_question_non_comprise_n_est_pas_une_absence(agent, intent):
    texte, confiant = agent.answer_avec_confiance("blabla", intent)
    assert not confiant
    assert not isinstance(texte, AbsenceDeDonnee)


def _cascade(texte_donnees):
    decision = routeur.DecisionRoutage(
        nature=routeur.NATURE_QUESTION_DATA, origine=routeur.ORIGINE_AGENT, confiance=1.0)
    with (
        patch("app.services.questions.repondre_question_detaille",
              return_value=(texte_donnees, False, None)),
        patch("app.services.carnet_compagnon.faits_pour_question", return_value=()),
        patch("app.services.cache_questions.servir", return_value=None),
        patch("llm.routeur._persister_routage_log", return_value=None),
        patch("llm.passerelle.appeler_chat", return_value=MagicMock(texte="du modèle")) as modele,
    ):
        reponse = routeur.repondre_avec_cascade(
            TenantContext(user_id=1, potager_id=1, role="owner"), "question", decision=decision)
    return reponse, modele


def test_cascade_dit_l_absence_sans_appeler_le_modele():
    phrase = AbsenceDeDonnee("Je n'ai aucune récolte enregistrée pour céleri sur les 12 derniers mois.")
    reponse, modele = _cascade(phrase)
    modele.assert_not_called()
    assert reponse.texte == phrase
    assert reponse.etage_resolveur == routeur.ETAGE_DONNEE


def test_cascade_remonte_toujours_sur_une_question_non_comprise():
    reponse, modele = _cascade("Je n'ai pas compris la question. Formulez autrement.")
    modele.assert_called_once()
    assert reponse.texte == "du modèle"
    assert reponse.etage_resolveur == routeur.ETAGE_RAISONNEMENT
