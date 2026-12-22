"""Une plantation puise dans les godets qui existent à sa date, ventes comprises, et prévient
quand il en manque (défaut vu le 22/12 sur les lots 18 et 23)."""
from datetime import date, datetime

from app.services import gestes as svc_gestes
from app.services import suivi_culture as svc_suivi
from tests.test_us322_suivi_culture import _ctx, _geste, _potager, db, _engine  # noqa: F401
from utils.parcelles import create_parcelle
from utils.stock import _find_plantation_sources, calcul_lots_pepiniere


def _lot(db, potager, serre, numero, godets, jour):
    semis = _geste(db, potager, type_action="semis", culture="tomate", variete="cerise", quantite=10,
                   unite="graines", parcelle_id=serre.id, numero_lot=numero, date=jour)
    return _geste(db, potager, type_action="mise_en_godet", culture="tomate", variete="cerise",
                  nb_plants_godets=godets, origine_graines_id=semis.id, parcelle_id=serre.id, date=jour)


def _jardin(db):
    user, potager = _potager(db)
    serre = create_parcelle(db, "serre", potager_id=potager.id)
    serre.est_pepiniere, serre.type_pepiniere = True, "froide"
    courges = create_parcelle(db, "planche courges", potager_id=potager.id)
    db.commit()
    return user, potager, serre, courges


def _planter(db, potager, parcelle, quantite, jour):
    _, sources = _find_plantation_sources(db, "tomate", "cerise", quantite, potager.id, jour.date())
    _geste(db, potager, type_action="plantation", culture="tomate", variete="cerise", quantite=quantite,
           unite="plants", parcelle_id=parcelle.id, source_evenement_ids=sources, date=jour)
    return sources


def _par_lot(db, potager):
    return {x["numero_lot"]: (x["nb_plantes"], x["nb_vendus"], x["stock_residuel_godet"])
            for x in calcul_lots_pepiniere(db, potager_id=potager.id)}


def test_un_lot_seme_apres_ne_fournit_rien(db):
    user, potager, serre, courges = _jardin(db)
    godet18 = _lot(db, potager, serre, 18, 5, datetime(2026, 4, 18, 9))
    _planter(db, potager, courges, 3, datetime(2026, 6, 3, 9))
    for jour in (4, 17):
        _geste(db, potager, type_action="vendu", culture="tomate", variete="cerise", quantite=1,
               unite="plants", date=datetime(2026, 6, jour, 9))

    items = [{"action": "plantation", "culture": "tomate", "variete": "cerise", "quantite": 3,
              "date": "2026-09-02"}]
    (avis,) = svc_gestes.evaluer_avertissements(db, _ctx(user, potager), items)
    assert "0 en godet au 02/09" in avis and "3 sans lot" in avis
    assert _planter(db, potager, courges, 3, datetime(2026, 9, 2, 9)) is None

    _lot(db, potager, serre, 23, 5, datetime(2026, 9, 15, 9))
    assert _par_lot(db, potager) == {18: (3, 2, 0), 23: (0, 0, 5)}
    assert godet18.id


def test_deux_lots_en_une_fois(db):
    _user, potager, serre, courges = _jardin(db)
    a = _lot(db, potager, serre, 18, 2, datetime(2026, 4, 18, 9))
    b = _lot(db, potager, serre, 23, 5, datetime(2026, 4, 20, 9))
    assert _planter(db, potager, courges, 3, datetime(2026, 9, 2, 9)) == f"{a.id};{b.id}"
    assert _par_lot(db, potager) == {18: (2, 0, 0), 23: (1, 0, 4)}


def test_deux_lots_en_deux_fois(db):
    _user, potager, serre, courges = _jardin(db)
    a = _lot(db, potager, serre, 18, 2, datetime(2026, 4, 18, 9))
    b = _lot(db, potager, serre, 23, 5, datetime(2026, 4, 20, 9))
    assert _planter(db, potager, courges, 2, datetime(2026, 9, 2, 9)) == str(a.id)
    assert _planter(db, potager, courges, 1, datetime(2026, 9, 2, 10)) == str(b.id)
    assert _par_lot(db, potager) == {18: (2, 0, 0), 23: (1, 0, 4)}


def test_pas_d_avis_quand_les_godets_suffisent_ou_n_existent_pas(db):
    user, potager, serre, _courges = _jardin(db)
    items = [{"action": "plantation", "culture": "tomate", "variete": "cerise", "quantite": 3,
              "date": "2026-09-02"}]
    assert svc_gestes.evaluer_avertissements(db, _ctx(user, potager), items) == []
    _lot(db, potager, serre, 18, 5, datetime(2026, 4, 18, 9))
    assert svc_gestes.evaluer_avertissements(db, _ctx(user, potager), items) == []


def test_la_fiche_de_culture_n_affirme_pas_un_lot_vide(db):
    _user, potager, serre, courges = _jardin(db)
    godet = _lot(db, potager, serre, 18, 3, datetime(2026, 4, 18, 9))
    juste, fausse = [
        _geste(db, potager, type_action="plantation", culture="tomate", variete="cerise", quantite=3,
               unite="plants", parcelle_id=courges.id, source_evenement_ids=str(godet.id), date=jour)
        for jour in (datetime(2026, 6, 3, 9), datetime(2026, 9, 2, 9))
    ]
    assert svc_suivi._origine(db, juste, None)["a_verifier"] is False
    assert svc_suivi._origine(db, fausse, None)["a_verifier"] is True
