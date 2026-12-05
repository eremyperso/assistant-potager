"""[Plan G2, 2.5] Une mesure voit toujours le même jour, la même météo et le même potager rempli.

Critère de fin : deux rejeux à des jours différents voient les mêmes données (RAPPORT_AUDIT §1.7). Aucun appel réseau,
aucun appel de modèle.
"""
from __future__ import annotations

import datetime as dt
import json

import pytest

from tools.jeu_evaluation import conditions

JOUR = dt.date(2026, 11, 27)


# ── L'horloge ────────────────────────────────────────────────────────────────
def test_l_horloge_figee_atteint_les_capacites_et_l_outil():
    from app.services.capacites import lectures
    from tools.jeu_evaluation import moteurs

    with conditions.horloge_figee(JOUR):
        assert lectures.date.today() == JOUR
        assert moteurs.date.today() == JOUR
        assert dt.date.today() == JOUR  # un `from datetime import date` fait pendant la mesure
    # rendu à la sortie : les vraies classes, partout
    assert lectures.date is dt.date is conditions._DATE_REELLE and moteurs.date is conditions._DATE_REELLE


def test_l_heure_figee_est_9h_a_paris_et_avance():
    from app.services.compagnon import boucle

    with conditions.horloge_figee(JOUR):
        local = boucle.datetime.now()
        utc = boucle.datetime.utcnow()
        assert (local.date(), local.hour) == (JOUR, 9)
        assert utc.hour == 8  # heure d'hiver
        assert boucle.datetime.now(dt.timezone.utc).tzinfo is not None
        assert boucle.datetime.now() >= local


def test_les_vraies_dates_restent_des_dates_pendant_la_mesure():
    vraie = dt.date(2026, 3, 1)
    with conditions.horloge_figee(JOUR):
        from datetime import date, datetime

        assert isinstance(vraie, date) and isinstance(dt.datetime(2026, 3, 1, 8), datetime)
        assert type(date(2026, 1, 2)) is type(vraie)  # aucune date « figée » ne circule
        assert date.fromisoformat("2026-11-26") == JOUR - dt.timedelta(days=1)
        assert issubclass(datetime, date)


# ── La météo ─────────────────────────────────────────────────────────────────
def _jours_figes() -> dict:
    return {j["j"]: j for j in conditions.charger_meteo()["jours"]}


def test_la_prevision_vient_de_la_meteo_figee_et_du_vrai_code_d_analyse():
    from utils import meteo

    figee = _jours_figes()
    with conditions.figees(JOUR) as decrit:
        m = meteo.fetch_meteo(48.9, 2.2, "Europe/Paris")
    assert decrit["jour"] == "2026-11-27" and decrit["meteo_empreinte"]
    assert m["date"] == "2026-11-27" and m["temp_min"] == figee[0]["tmin"] and m["temp_max"] == figee[0]["tmax"]
    assert [p["date"] for p in m["previsions_etendues"]][:2] == ["2026-11-28", "2026-11-29"]
    assert m["previsions_etendues"][1]["temp_min"] == figee[2]["tmin"] < 0  # le gel de J+2


def test_l_archive_s_arrete_la_veille_du_jour_fige():
    from utils import meteo

    with conditions.figees(JOUR):
        jours = meteo.fetch_meteo_history(48.9, 2.2, days=21, timezone="Europe/Paris")
    assert len(jours) == 21 and jours[-1]["date"] == "2026-11-26"
    assert jours[-1]["precipitations"] == _jours_figes()[-1]["pluie"]


def test_la_lecture_en_cache_ne_garde_rien_d_une_mesure_a_l_autre():
    from app.services import previsions_meteo

    with conditions.figees(JOUR) as _:
        premiere = previsions_meteo.lire_previsions(48.9, 2.2)
    with conditions.figees(JOUR + dt.timedelta(days=1)):
        seconde = previsions_meteo.lire_previsions(48.9, 2.2)
    assert premiere.meteo["date"] == "2026-11-27" and seconde.meteo["date"] == "2026-11-28"
    assert premiere.source == seconde.source == previsions_meteo.SOURCE_OPEN_METEO


def test_un_jour_hors_de_la_meteo_figee_arrete_la_mesure():
    from utils import meteo

    with conditions.figees(JOUR):
        with pytest.raises(conditions.MeteoFigeeError):
            meteo.fetch_meteo_history(48.9, 2.2, days=200, timezone="Europe/Paris")


def test_deux_rejeux_voient_les_memes_donnees():
    """Le critère de fin de 2.5 : les mêmes conditions, quel que soit le jour réel du rejeu."""
    from app.services.capacites import lectures
    from utils import meteo

    vues = []
    for _ in range(2):
        with conditions.figees(JOUR):
            vues.append((lectures.date.today(), meteo.fetch_meteo(48.9, 2.2, "Europe/Paris")["previsions_etendues"],
                         meteo.fetch_meteo_history(48.9, 2.2, days=21, timezone="Europe/Paris")))
    assert vues[0] == vues[1]


# ── Le potager rempli : recréé depuis l'instantané versionné ─────────────────
def _contenu_du_potager(db, potager_id: int) -> list[tuple]:
    from database.models import Evenement, Parcelle

    noms = {p.id: p.nom for p in db.query(Parcelle).filter(Parcelle.potager_id == potager_id)}
    return sorted((e.type_action, e.culture or "", str(e.date), e.numero_lot or 0, e.quantite or 0,
                   noms.get(e.parcelle_id, "")) for e in db.query(Evenement).filter(Evenement.potager_id == potager_id))


def test_l_instantane_versionne_porte_le_lot_9():
    contenu = json.loads(conditions.RACINE.joinpath("tests/corpus/potager_rempli_evaluation.json").read_text("utf-8"))
    lots = {e["numero_lot"]: e for e in contenu["tables"]["evenements"] if e.get("numero_lot")}
    assert lots[9]["culture"] == "courgette" and lots[9]["date"].startswith("2026-11-05")
    assert len(contenu["tables"]["parcelles"]) == 14


def test_le_potager_rempli_se_recree_a_l_identique_depuis_l_instantane(test_db):
    from database.models import Evenement, Parcelle
    from tools import creer_potager_test_rempli as script

    source = script.SourceFichier.lire()
    premier = script.copier(test_db, source, source_potager=source.potager_id)
    avant = _contenu_du_potager(test_db, premier.potager_id)
    second = script.copier(test_db, script.SourceFichier.lire(), source_potager=source.potager_id)
    assert second.potager_id == premier.potager_id and _contenu_du_potager(test_db, second.potager_id) == avant
    assert test_db.query(Parcelle).filter(Parcelle.potager_id == premier.potager_id).count() == 14
    lot_9 = test_db.query(Evenement).filter(Evenement.potager_id == premier.potager_id,
                                            Evenement.numero_lot == 9).one()
    assert lot_9.culture == "courgette" and lot_9.nb_graines_semees in (None, 10) and lot_9.quantite == 10


def test_exporter_puis_recreer_donne_le_meme_potager(test_db):
    from database.models import Evenement, Parcelle, Potager, User
    from tools import creer_potager_test_rempli as script

    proprio = User(email="source-g2@test.invalid")
    test_db.add(proprio)
    test_db.commit()
    pot = Potager(nom="Source", proprietaire_id=proprio.id, ville="Quelque part", latitude=45.0, longitude=4.0)
    test_db.add(pot)
    test_db.commit()
    planche = Parcelle(nom="planche", nom_normalise="planche", potager_id=pot.id)
    test_db.add(planche)
    test_db.commit()
    test_db.add(Evenement(type_action="semis", culture="radis", quantite=2, unite="rangs", parcelle_id=planche.id,
                          potager_id=pot.id, date=dt.datetime(2026, 11, 3), numero_lot=4))
    test_db.commit()

    contenu = script.exporter(script.SourceBase(test_db.get_bind().connect()), pot.id)
    contenu = json.loads(json.dumps(contenu))  # passe par le fichier : rien que du JSON
    copie = script.copier(test_db, script.SourceFichier(contenu), source_potager=pot.id)
    assert _contenu_du_potager(test_db, copie.potager_id) == [("semis", "radis", "2026-11-03 00:00:00", 4, 2,
                                                               "planche")]
    assert test_db.get(Potager, copie.potager_id).ville == "Quelque part"
