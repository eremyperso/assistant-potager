"""[US-012] Une question sur une culture la retrouve sans ses accents, sans sa casse, au pluriel.

L'extraction d'intention rend la culture comme le jardinier l'a écrite (« patisson »), alors que
la base porte le nom canonique (« pâtisson ») : l'égalité stricte répondait « aucune donnée ».
"""
from datetime import datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.db import Base
from database.models import Evenement
from llm.sql_agent import QueryAgent


@pytest.fixture
def agent():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine)()
    maintenant = datetime.now()
    db.add_all([
        Evenement(type_action="recolte", culture="céleri", quantite=3.0, unite="kg",
                  date=maintenant, potager_id=1),
        Evenement(type_action="recolte", culture="poire", quantite=5.0, unite="kg",
                  date=maintenant, potager_id=1),
        Evenement(type_action="recolte", culture="maïs", quantite=7.0, unite="kg",
                  date=maintenant, potager_id=2),
    ])
    db.commit()
    yield QueryAgent(db, potager_id=1)
    db.close()


@pytest.mark.parametrize("ecrit", ["céleri", "celeri", "Celeri", "céleris", " CELERIS "])
@pytest.mark.parametrize("query_type", ["quantite", "date", "historique"])
def test_culture_retrouvee_quelle_que_soit_l_ecriture(agent, ecrit, query_type):
    texte, confiant = agent.answer_avec_confiance(
        "ma récolte", {"action": "recolte", "culture": ecrit, "query_type": query_type})
    assert confiant
    assert "3 kg" in texte


def test_historique_sans_geste(agent):
    texte, confiant = agent.answer_avec_confiance("et alors", {"action": None, "culture": "celeri"})
    assert confiant
    assert "3 kg" in texte


def test_pas_de_rapprochement_approximatif(agent):
    """« pois » est à deux lettres de « poire » : une autre culture, pas une faute de frappe."""
    texte, confiant = agent.answer_avec_confiance("ma récolte", {"action": "recolte", "culture": "pois"})
    assert not confiant
    assert "5 kg" not in texte


def test_culture_d_un_autre_potager_non_lue(agent):
    texte, confiant = agent.answer_avec_confiance("ma récolte", {"action": "recolte", "culture": "mais"})
    assert not confiant
    assert "7 kg" not in texte
