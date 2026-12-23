"""[US-374] Clôture de saison assistée : revue, fin écrite par le chemin existant, écartées, date corrigée."""
from datetime import date, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.services import bilan_reponse, bilan_saison, cloture_saison, evenements
from app.services.compagnon import veilleur_passage
from app.services.context import TenantContext
from app.services.permissions import PermissionInsuffisanteError
from database.db import Base
from database.models import CultureConfig, Evenement, Parcelle, Potager

CTX = TenantContext(user_id=None, potager_id=1, role="owner")
JOUR = date(2026, 12, 15)


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    session.add(Potager(id=1, nom="Test", proprietaire_id=1))
    for nom, organe in (("pâtisson", "reproducteur"), ("salade", "végétatif"), ("tomate", "reproducteur")):
        session.add(CultureConfig(nom=nom, type_organe_recolte=organe))
    session.add_all([Parcelle(id=1, nom="Est", nom_normalise="est", potager_id=1),
                     Parcelle(id=2, nom="Bordure", nom_normalise="bordure", potager_id=1)])
    session.commit()
    yield session
    session.close()


def _geste(db, action, culture, jour, quantite=None, unite=None, parcelle=1, **autres):
    e = Evenement(potager_id=1, type_action=action, culture=culture, date=datetime.fromisoformat(jour),
                  quantite=quantite, unite=unite, parcelle_id=parcelle, **autres)
    db.add(e)
    db.commit()
    return e


def _gherkin(db):
    _geste(db, "plantation", "pâtisson", "2026-06-10", 3, "plants")
    _geste(db, "plantation", "salade", "2026-07-01", 5, "plants", parcelle=2, variete="batavia")
    _geste(db, "recolte", "salade", "2026-09-20", 1, "kg", parcelle=2, variete="batavia")


def _revue(db, jour=JOUR):
    """Les cultures proposées : les « encore en place » restent dans la revue, mais à part."""
    return {c["culture"]: c for c in cloture_saison.lire_revue(db, CTX, jour)["cultures"] if not c["ecartee"]}


def _clore(db, *ids, **commun):
    return cloture_saison.clore(db, CTX, [{"id": i, **commun} for i in ids], JOUR)


def _fins(db):
    return db.query(Evenement).filter(Evenement.type_action == "fin_culture").order_by(Evenement.date).all()


def _statuts(db):
    return {c.culture: c for c in bilan_saison.lire_bilan(db, CTX, JOUR).cultures}


def test_ca1_ca2_la_revue_propose_la_derniere_recolte_sinon_le_dernier_geste(db):
    _gherkin(db)
    revue = _revue(db)
    assert (revue["pâtisson"]["date_proposee"], revue["pâtisson"]["motif"]) == ("2026-06-10", "dernier_geste")
    assert (revue["salade"]["date_proposee"], revue["salade"]["motif"]) == ("2026-09-20", "derniere_recolte")
    assert revue["salade"]["vegetative"] and not revue["pâtisson"]["vegetative"]


def test_ca3_ca4_gherkin_deux_fins_datees_et_deux_cultures_terminees(db):
    _gherkin(db)
    retour = _clore(db, *[c["id"] for c in _revue(db).values()])
    assert not retour["refus"]
    assert [f.date.date().isoformat() for f in _fins(db)] == ["2026-06-10", "2026-09-20"]
    assert {c.statut for c in _statuts(db).values()} == {"terminee"}
    assert all(f.source_evenement_ids for f in _fins(db)), "rattachées à leur culture de saison (US-364)"
    assert _revue(db) == {}


def test_ca4_le_motif_est_deduit_et_les_pieds_sont_termines(db):
    _gherkin(db)
    revue = _revue(db)
    assert revue["salade"]["recoltee"] and not revue["pâtisson"]["recoltee"]
    assert revue["pâtisson"]["dernier_geste_libelle"] == "plantation" and revue["salade"]["nb_recoltes"] == 1
    _clore(db, revue["salade"]["id"])
    assert _fins(db)[0].commentaire == "Récoltée en entier"
    en_terre = _statuts(db)["salade"].en_terre
    assert (en_terre["pieds_termines"], en_terre["pieds_perdus"]) == (5, 0)


def test_ca2_date_modifiee_et_bornes(db):
    _gherkin(db)
    salade = _revue(db)["salade"]["id"]
    assert "précède la dernière récolte" in _clore(db, salade, date=date(2026, 9, 1))["refus"][0]["raison"]
    assert "futur" in _clore(db, salade, date=date(2027, 1, 1))["refus"][0]["raison"]
    assert not _fins(db)
    assert _clore(db, salade, date=date(2026, 10, 5))["closes"][0]["date"] == "2026-10-05"


def test_ca3_encore_en_place_jusqu_au_prochain_geste(db):
    _gherkin(db)
    patisson = _revue(db)["pâtisson"]["id"]
    cloture_saison.ecarter(db, CTX, patisson, JOUR)
    assert set(_revue(db)) == {"salade"}
    ecartees = [c["culture"] for c in cloture_saison.lire_revue(db, CTX, JOUR)["cultures"] if c["ecartee"]]
    assert ecartees == ["pâtisson"], "toujours dans la revue, pour pouvoir la remettre à clore"
    assert [c.culture for c in veilleur_passage.cultures_sans_fin(db, CTX, JOUR)] == ["salade"]
    assert bilan_saison.lire_saison(db, CTX, 2026, JOUR)["synthese"]["a_proposer"] == 1
    _geste(db, "arrosage", "pâtisson", "2026-07-01")
    _geste(db, "recolte", "pâtisson", "2026-07-15", 1, "kg")
    assert "pâtisson" in _revue(db)


def test_ca3_annuler_un_encore_en_place(db):
    _gherkin(db)
    patisson = _revue(db)["pâtisson"]["id"]
    cloture_saison.ecarter(db, CTX, patisson, JOUR)
    cloture_saison.reproposer(db, CTX, patisson)
    assert set(_revue(db)) == {"salade", "pâtisson"}


def test_ca3_une_ligne_qui_porte_une_culture_en_cours_n_est_pas_close(db):
    _geste(db, "plantation", "salade", "2026-05-01", 5, "plants")
    _geste(db, "recolte", "salade", "2026-07-01", 1, "kg")
    _geste(db, "plantation", "salade", "2026-07-10", 5, "plants")
    _geste(db, "recolte", "salade", "2026-12-10", 1, "kg")
    revue = cloture_saison.lire_revue(db, CTX, JOUR)["cultures"]
    assert [c["date_proposee"] for c in revue] == ["2026-07-01"]   # la 1re série seule est à clore
    retour = _clore(db, *[c["id"] for c in revue], date=date(2026, 12, 12))
    assert "même ligne" in retour["refus"][0]["raison"] and not _fins(db)


def test_ca3_sans_variete_les_autres_varietes_de_la_parcelle_restent(db):
    _geste(db, "plantation", "tomate", "2026-05-01", 2, "plants")
    _geste(db, "plantation", "tomate", "2026-05-02", 4, "plants", variete="cerise")
    _geste(db, "recolte", "tomate", "2026-12-10", 1, "kg", variete="cerise")
    cible, = [c for c in cloture_saison.lire_revue(db, CTX, JOUR)["cultures"] if not c["variete"]]
    assert not _clore(db, cible["id"])["refus"]
    assert [(f.variete, f.quantite) for f in _fins(db)] == [(None, 2)]


def test_ca8_reproducteur_seme_en_pleine_terre(db):
    _geste(db, "semis", "pâtisson", "2026-05-01", 4, "graines")
    retour = _clore(db, _revue(db)["pâtisson"]["id"])
    assert retour["closes"] and _statuts(db)["pâtisson"].statut == "terminee", retour


def test_ca5_corriger_la_date_d_une_fin_sans_second_geste(db):
    _geste(db, "plantation", "pâtisson", "2026-05-10", 4, "plants")
    _geste(db, "recolte", "pâtisson", "2026-08-14", 2, "kg")
    fin = _geste(db, "fin_culture", "pâtisson", "2026-12-13", 4, "plants")
    assert _statuts(db)["pâtisson"].fin_id == fin.id
    with pytest.raises(cloture_saison.ClotureRefusee):
        cloture_saison.corriger_date_de_fin(db, CTX, fin.id, date(2026, 8, 1))
    cloture_saison.corriger_date_de_fin(db, CTX, fin.id, date(2026, 8, 20))
    assert [f.date.date() for f in _fins(db)] == [date(2026, 8, 20)]
    with pytest.raises(LookupError):
        cloture_saison.corriger_date_de_fin(db, CTX, 999, date(2026, 8, 20))


def test_ca6_proposee_une_seule_fois(db):
    _gherkin(db)
    assert cloture_saison.lire_revue(db, CTX, JOUR)["deja_proposee"] is False
    cloture_saison.noter_proposition(db, CTX)
    assert cloture_saison.lire_revue(db, CTX, JOUR)["deja_proposee"] is True


def test_un_lecteur_ne_clot_ni_n_ecarte(db):
    _gherkin(db)
    lecteur = TenantContext(user_id=None, potager_id=1, role="lecteur")
    identifiant = _revue(db)["salade"]["id"]
    for geste in (lambda: cloture_saison.clore(db, lecteur, [{"id": identifiant}], JOUR),
                  lambda: cloture_saison.ecarter(db, lecteur, identifiant, JOUR),
                  lambda: cloture_saison.noter_proposition(db, lecteur)):
        with pytest.raises(PermissionInsuffisanteError):
            geste()


def test_ca1_le_point_de_saison_mene_a_la_revue(db, monkeypatch):
    _gherkin(db)
    reponse = bilan_reponse.repondre(db, CTX, saison="2026")
    assert reponse["liens"][1]["libelle"] == "Passer en revue les cultures à clore"
    assert "revue=oui" in reponse["liens"][1]["url"]


def test_ca8_semis_sans_quantite_se_clot(db):
    """Semé sans quantité : aucun pied compté au plan, la culture doit pourtant pouvoir être close."""
    semis = _geste(db, "semis", "salade", "2026-08-25")
    _geste(db, "recolte", "salade", "2026-09-20", 0.5, "kg")
    retour = _clore(db, _revue(db)["salade"]["id"], date=date(2026, 9, 30))
    assert not retour["refus"] and retour["closes"], retour
    assert _statuts(db)["salade"].statut == "terminee"
    assert _fins(db)[0].quantite is None and _revue(db) == {}
    assert _fins(db)[0].source_evenement_ids == str(semis.id), "liée à son semis, pas retrouvée par la parcelle"


def _dicter_fin(db, culture, **autres):
    parsed = {"action": "fin_culture", "culture": culture, "date": "2026-09-30", **autres}
    return evenements.creer_evenement_confirme(db, CTX, parsed, "fin de culture", None)


def test_ca8_fin_dictee_d_un_semis_sans_quantite_liee_au_semis(db):
    semis = _geste(db, "semis", "salade", "2026-08-25")
    fin = _dicter_fin(db, "salade")
    assert (fin.parcelle_id, fin.quantite, fin.source_evenement_ids) == (1, None, str(semis.id))
    assert _statuts(db)["salade"].statut == "terminee"
    with pytest.raises(evenements.FinCultureRefuseeError):
        _dicter_fin(db, "salade")   # déjà terminée : il n'y a plus rien à terminer


def test_ca8_fin_dictee_sans_culture_en_terre_reste_refusee(db):
    with pytest.raises(evenements.FinCultureRefuseeError):
        _dicter_fin(db, "salade")


def test_ca8_fin_dictee_sans_quantite_sur_deux_parcelles_demande_laquelle(db):
    _geste(db, "semis", "salade", "2026-08-25")
    _geste(db, "semis", "salade", "2026-08-26", parcelle=2)
    with pytest.raises(evenements.FinCultureAmbigueError):
        _dicter_fin(db, "salade")
    assert not _fins(db)
