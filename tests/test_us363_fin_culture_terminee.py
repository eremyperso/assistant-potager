"""
[US-363] Une fin de culture compte des pieds « terminés », jamais « perdus ».
"""
from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.db import Base
from database.models import CultureConfig, Evenement, Parcelle
from app.services.capacites.lectures import _ligne_statistique
from app.services.reponses_chiffrees import _details_stock
from utils.stock import (
    calcul_stock_cultures,
    calcul_stock_par_variete,
    calcul_stock_varietes,
    format_stock_ligne_telegram,
    format_stock_stats_json,
    format_variete_bloc_telegram,
    stock_actif_variete,
)


@pytest.fixture
def db():
    moteur = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=moteur)
    session = sessionmaker(bind=moteur)()
    for nom, organe in (("laitue", "végétatif"), ("tomate", "reproducteur"),
                        ("haricot", "reproducteur"), ("pâtisson", "reproducteur")):
        session.add(CultureConfig(nom=nom, type_organe_recolte=organe))
    session.commit()
    yield session
    session.close()


def _geste(db, action, culture, quantite, unite="plants", parcelle_id=None):
    db.add(Evenement(type_action=action, culture=culture, quantite=quantite, unite=unite,
                     parcelle_id=parcelle_id, date=date(2026, 6, 1)))
    db.commit()


def _verifier(db, culture, plantes, perdus, termines, restants):
    fiche = calcul_stock_cultures(db)[culture]
    assert (fiche.plants_plantes, fiche.plants_perdus, fiche.plants_termines,
            fiche.stock_plants) == (plantes, perdus, termines, restants)
    [ligne] = calcul_stock_par_variete(db, culture)
    assert (ligne["plants_perdus"], ligne["plants_termines"]) == (perdus, termines)
    assert stock_actif_variete(ligne) == restants


def test_cycle_vegetatif(db):
    _geste(db, "plantation", "laitue", 10)
    _geste(db, "perte", "laitue", 2)
    _geste(db, "recolte", "laitue", 8)
    _verifier(db, "laitue", 10, 2, 0, 0)


def test_cycle_reproducteur_plante(db):
    _geste(db, "plantation", "tomate", 6)
    _geste(db, "perte", "tomate", 1)
    for _ in range(4):
        _geste(db, "recolte", "tomate", 1.5, unite="kg")
    _geste(db, "fin_culture", "tomate", 5)
    _verifier(db, "tomate", 6, 1, 5, 0)


def test_cycle_reproducteur_seme_en_pleine_terre(db):
    parcelle = Parcelle(nom="planche", nom_normalise="planche", est_pepiniere=False)
    db.add(parcelle)
    db.commit()
    _geste(db, "semis", "haricot", 40, unite="graines", parcelle_id=parcelle.id)
    for _ in range(3):
        _geste(db, "recolte", "haricot", 0.5, unite="kg")
    _geste(db, "fin_culture", "haricot", 40, unite="graines", parcelle_id=parcelle.id)
    _verifier(db, "haricot", 40, 0, 40, 0)


def test_affichages_patisson(db):
    _geste(db, "plantation", "pâtisson", 4)
    _geste(db, "recolte", "pâtisson", 2, unite="kg")
    _geste(db, "fin_culture", "pâtisson", 4)
    stocks = calcul_stock_cultures(db)

    ligne_bot = format_stock_ligne_telegram(stocks["pâtisson"])
    assert "perdu 0" in ligne_bot and "terminé 4" in ligne_bot
    [variete] = calcul_stock_par_variete(db, "pâtisson")
    bloc = format_variete_bloc_telegram(variete)
    assert "perdu 0" in bloc and "terminé 4" in bloc

    [entree] = format_stock_stats_json(stocks)
    assert (entree["plants_perdus"], entree["plants_termines"]) == (0, 4)
    [detail] = calcul_stock_varietes(db)
    assert (detail["plants_perdus"], detail["plants_termines"], detail["stock_actuel"]) == (0, 4, 0)

    compagnon = _ligne_statistique(entree)
    assert (compagnon["pieds_perdus"], compagnon["pieds_termines"]) == (0, 4)

    reponse = _details_stock({"unite": "plants", "perdus": 0, "termines": 4,
                              "recoltes_pieces": 0, "reproducteur": True})
    assert reponse == ", terminé 4"


def test_sans_fin_de_culture_pas_de_mention(db):
    _geste(db, "plantation", "tomate", 6)
    ligne = format_stock_ligne_telegram(calcul_stock_cultures(db)["tomate"])
    assert "perdu" not in ligne and "terminé" not in ligne
