"""
tests/test_us362_dormants.py — Les lots dormants dans le Parcours [US-362]
==========================================================================

L'écran (bandeau, cartes, Mot de Gaston) est testé côté frontend
(`frontend/src/lib/us362_dormants.test.js`). Ici, le CÔTÉ SERVEUR :

- CA3, CA6  clôturer depuis la carte écrit la même clôture que le compagnon ; le lot quitte les
            dormants ; « Annuler » le rend tel qu'il était
- CA4       un lot dormant n'a aucune étiquette de colonne
- « Mettre en terre » : Gaston reçoit le numéro du lot (contexte) et propose une plantation
            sur la parcelle choisie, sans rang

Aucun appel réseau, aucun appel au modèle.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

from app.services import echeances_lots as svc_echeances
from app.services import file_gestes as svc_file
from app.services import gestes_lot_ecran as svc_ecran
from app.services.compagnon import contexte_ecran as svc_contexte
from app.services.compagnon import gestes_conversation as svc_gestes_dits
from app.services.compagnon import placement as svc_placement
from app.services.context import TenantContext
from app.services.permissions import PermissionInsuffisanteError
from database.models import CultureConfig, Evenement, Parcelle, Potager, User
from utils.stock import calcul_lots_pepiniere

CTX = TenantContext(user_id=1, potager_id=1, role="owner")
CTX_LECTEUR = TenantContext(user_id=1, potager_id=1, role="viewer")
ANCIEN = datetime.combine(date.today() - timedelta(days=196), datetime.min.time())


@pytest.fixture
def db(test_db):
    test_db.add(User(id=1, email="a@potager.test"))
    test_db.flush()
    test_db.add(Potager(id=1, nom="Jardin A", proprietaire_id=1))
    for nom in ("cornichon", "chou"):
        test_db.add(CultureConfig(nom=nom, type_organe_recolte="reproducteur"))
    test_db.add_all([
        Parcelle(id=1, nom="Planche centrale", nom_normalise="planchecentrale", potager_id=1),
        Parcelle(id=2, nom="Serre chaude", nom_normalise="serrechaude", potager_id=1, est_pepiniere=True),
    ])
    test_db.commit()
    return test_db


def _lot_oublie(db, culture="cornichon", godets=5):
    """Un lot semé et mis en godet il y a plus de 60 jours, sans geste depuis."""
    semis = Evenement(type_action="semis", culture=culture, quantite=float(godets), unite="graines",
                      parcelle_id=2, date=ANCIEN, potager_id=1)
    db.add(semis)
    db.commit()
    db.add(Evenement(type_action="mise_en_godet", culture=culture, nb_plants_godets=godets,
                     nb_graines_semees=godets, origine_graines_id=semis.id, potager_id=1,
                     parcelle_id=2, date=ANCIEN + timedelta(days=1)))
    db.commit()
    return semis


def _lot(db, semis):
    return next(l for l in calcul_lots_pepiniere(db, None, potager_id=1) if l["semis_id"] == semis.id)


def _est_dormant(db, semis):
    suite = svc_echeances.echeances_d_un_lot(db, CTX, _lot(db, semis), date.today())
    return suite["echeances"]["dormance"]["est_dormant"]


class TestClotureDepuisLaCarte:

    def test_us362_cloture_solde_le_lot_et_le_sort_des_dormants(self, db):
        semis = _lot_oublie(db)
        assert _est_dormant(db, semis) is True

        resultat = svc_ecran.cloturer_lot(db, CTX, semis.numero_lot)

        assert resultat["godets_soldes"] == 5
        assert _lot(db, semis)["cloture"] is True
        assert _est_dormant(db, semis) is False

    def test_us362_annuler_rend_le_lot_dormant_avec_ses_godets(self, db):
        semis = _lot_oublie(db)
        evenement = svc_ecran.cloturer_lot(db, CTX, semis.numero_lot)["evenement_id"]

        svc_ecran.annuler_geste_du_lot(db, CTX, semis.numero_lot, evenement)

        lot = _lot(db, semis)
        assert (lot["cloture"], lot["stock_residuel_godet"]) == (False, 5)
        assert _est_dormant(db, semis) is True

    def test_us362_annuler_refuse_le_geste_d_un_autre_lot(self, db):
        semis, autre = _lot_oublie(db), _lot_oublie(db, culture="chou")
        evenement = svc_ecran.cloturer_lot(db, CTX, autre.numero_lot)["evenement_id"]

        with pytest.raises(svc_ecran.GesteDuLotIntrouvableError):
            svc_ecran.annuler_geste_du_lot(db, CTX, semis.numero_lot, evenement)
        assert db.get(Evenement, evenement) is not None

    def test_us362_annuler_ne_supprime_jamais_le_semis(self, db):
        semis = _lot_oublie(db)
        with pytest.raises(svc_ecran.GesteDuLotIntrouvableError):
            svc_ecran.annuler_geste_du_lot(db, CTX, semis.numero_lot, semis.id)
        assert db.get(Evenement, semis.id) is not None

    def test_us362_lot_inconnu(self, db):
        with pytest.raises(svc_ecran.LotIntrouvableError):
            svc_ecran.cloturer_lot(db, CTX, 999)

    def test_us362_deja_cloture_rien_n_est_ecrit(self, db):
        semis = _lot_oublie(db)
        svc_ecran.cloturer_lot(db, CTX, semis.numero_lot)
        avant = db.query(Evenement).count()

        with pytest.raises(svc_ecran.ClotureImpossibleError):
            svc_ecran.cloturer_lot(db, CTX, semis.numero_lot)
        assert db.query(Evenement).count() == avant

    def test_us362_un_lecteur_ne_cloture_pas(self, db):
        semis = _lot_oublie(db)
        with pytest.raises(PermissionInsuffisanteError):
            svc_ecran.cloturer_lot(db, CTX_LECTEUR, semis.numero_lot)
        assert _lot(db, semis)["cloture"] is False


class TestGastonSurLeLot:

    def test_us362_le_numero_du_lot_est_verifie_et_dit_a_l_agent(self, db):
        semis = _lot_oublie(db)
        contexte = svc_contexte.resoudre(db, CTX, numero_lot=semis.numero_lot)
        assert contexte.pour_l_agent() == {"lot": semis.numero_lot, "culture": "cornichon"}
        assert contexte.pour_le_journal()["niveau"] == "lot"

    def test_us362_un_numero_inconnu_est_un_contexte_introuvable(self, db):
        with pytest.raises(svc_contexte.ContexteIntrouvableError):
            svc_contexte.resoudre(db, CTX, numero_lot=999)

    def test_us362_un_geste_sans_culture_porte_sur_le_lot(self):
        lot = svc_contexte.ContexteLot(numero=3, culture="cornichon")
        items = svc_contexte.appliquer(
            [{"action": "plantation", "culture": None, "parcelle": "Planche centrale", "quantite": 3}], lot, "x")
        assert (items[0]["numero_lot_cite"], items[0]["culture"]) == (3, "cornichon")

    def test_us362_une_autre_culture_dite_l_emporte(self):
        lot = svc_contexte.ContexteLot(numero=3, culture="cornichon")
        items = svc_contexte.appliquer([{"action": "plantation", "culture": "chou"}], lot, "x")
        assert "numero_lot_cite" not in items[0]

    def test_us362_une_recolte_n_est_pas_rattachee_au_lot(self):
        lot = svc_contexte.ContexteLot(numero=3, culture="cornichon")
        items = svc_contexte.appliquer([{"action": "recolte", "culture": None}], lot, "x")
        assert "numero_lot_cite" not in items[0]

    def test_us362_la_parcelle_touchee_donne_une_plantation_du_lot_sans_rang(self, db):
        semis = _lot_oublie(db)
        carte = svc_placement.lire_placement({
            "culture": "cornichon", "quantite": 5, "numero_lot": semis.numero_lot, "sans_rang": True})
        contexte = svc_contexte.resoudre(db, CTX, parcelle_id=1)

        lecture = svc_placement.items_du_placement(carte, contexte)
        preparation = svc_gestes_dits.controler(db, CTX, lecture.items, "Mettre en terre le lot")

        assert preparation.items, preparation.precision
        item = preparation.items[0]
        assert (item["action"], item["parcelle"], item["quantite"]) == ("plantation", "Planche centrale", 5)
        assert item["_lot_numero"] == semis.numero_lot
        assert db.query(Evenement).filter(Evenement.type_action == "plantation").count() == 0

    def test_us362_la_mise_en_terre_confirmee_s_annule(self, db):
        semis = _lot_oublie(db)
        carte = svc_placement.lire_placement({
            "culture": "cornichon", "quantite": 3, "numero_lot": semis.numero_lot, "sans_rang": True})
        lecture = svc_placement.items_du_placement(carte, svc_contexte.resoudre(db, CTX, parcelle_id=1))
        preparation = svc_gestes_dits.controler(db, CTX, lecture.items, "Mettre en terre")
        from app.services import gestes as svc_gestes
        _, evenement = svc_gestes.enregistrer_gestes(db, CTX, preparation.items, "x").enregistres[0]
        assert _lot(db, semis)["stock_residuel_godet"] == 2
        assert _est_dormant(db, semis) is False   # un geste vient d'être noté

        svc_ecran.annuler_geste_du_lot(db, CTX, semis.numero_lot, evenement)

        assert _lot(db, semis)["stock_residuel_godet"] == 5

    def test_us362_sans_rang_sans_lot_reste_refuse(self):
        carte = svc_placement.lire_placement({"culture": "chou", "sans_rang": True})
        contexte = svc_contexte.ContexteEcran(parcelle_id=1, parcelle="Planche centrale")
        assert svc_placement.items_du_placement(carte, contexte).precision == svc_placement.TEXTE_SANS_RANG


class TestRoutes:

    @pytest.fixture
    def client(self):
        from fastapi.testclient import TestClient

        from app.api.main import app, get_current_user_ctx

        app.dependency_overrides[get_current_user_ctx] = lambda: CTX
        with patch("app.api.main.SessionLocal", return_value=MagicMock()), \
             patch("app.api.main.ctx_pour_potager_consulte", return_value=CTX):
            yield TestClient(app)
        app.dependency_overrides.clear()

    @pytest.mark.parametrize("erreur, statut", [
        (svc_ecran.LotIntrouvableError("x"), 404),
        (svc_ecran.ClotureImpossibleError("x"), 409),
        (PermissionInsuffisanteError("viewer", "clôturer"), 403),
    ])
    def test_us362_refus_de_cloture(self, client, erreur, statut):
        with patch.object(svc_ecran, "cloturer_lot", side_effect=erreur):
            assert client.post("/pepiniere/lots/3/cloture").status_code == statut

    def test_us362_cloture_creee(self, client):
        with patch.object(svc_ecran, "cloturer_lot", return_value={"evenement_id": 7, "numero_lot": 3}):
            reponse = client.post("/pepiniere/lots/3/cloture")
        assert (reponse.status_code, reponse.json()["evenement_id"]) == (201, 7)

    def test_us362_annulation(self, client):
        with patch.object(svc_ecran, "annuler_geste_du_lot") as annuler:
            assert client.delete("/pepiniere/lots/3/gestes/7").status_code == 204
        assert annuler.call_args.args[2:] == (3, 7)


class TestCloturerEtSesConsequences:
    """Retour du porteur : calendrier placé dans le passé, la clôture restait sans effet à l'écran."""

    PASSE = date.today() - timedelta(days=90)

    def _lu_au(self, db, semis, quand):
        return next(l for l in calcul_lots_pepiniere(db, quand, potager_id=1) if l["semis_id"] == semis.id)

    def test_cloture_a_la_date_de_l_ecran_est_visible_a_cette_date(self, db):
        semis = _lot_oublie(db)
        numero = _lot(db, semis)["numero_lot"]
        rendu = svc_ecran.cloturer_lot(db, CTX, numero, self.PASSE)

        assert db.get(Evenement, rendu["evenement_id"]).date.date() == self.PASSE
        for quand in (self.PASSE, None):
            lot = self._lu_au(db, semis, quand)
            assert lot["cloture"] is True
            assert lot["stock_residuel_godet"] == 0
            assert lot["graines_en_germination"] == 0
            assert lot["graines_non_soldees"] == 0
            suite = svc_echeances.echeances_d_un_lot(db, CTX, lot, quand or date.today())
            assert suite["echeances"]["dormance"]["est_dormant"] is False

    def test_cloture_refusee_avant_un_geste_deja_note(self, db):
        semis = _lot_oublie(db)
        numero = _lot(db, semis)["numero_lot"]
        avant = db.query(Evenement).count()
        with pytest.raises(svc_ecran.ClotureImpossibleError, match="datée d'avant"):
            svc_ecran.cloturer_lot(db, CTX, numero, ANCIEN.date())
        assert db.query(Evenement).count() == avant

    def test_une_seule_cloture_par_lot(self, db):
        semis = _lot_oublie(db)
        numero = _lot(db, semis)["numero_lot"]
        svc_ecran.cloturer_lot(db, CTX, numero)
        with pytest.raises(svc_ecran.ClotureImpossibleError, match="déjà clôturé"):
            svc_ecran.cloturer_lot(db, CTX, numero, self.PASSE)
        assert db.query(Evenement).filter(Evenement.type_action == "cloture_lot").count() == 1

    @pytest.mark.parametrize("action", ["cloture_lot", "plantation", "perte_godet", "mise_en_godet"])
    def test_aucune_proposition_sur_un_lot_cloture(self, db, action):
        semis = _lot_oublie(db)
        numero = _lot(db, semis)["numero_lot"]
        svc_ecran.cloturer_lot(db, CTX, numero)
        item = {"action": action, "culture": "cornichon", "numero_lot_cite": numero, "quantite": 1}
        preparation = svc_gestes_dits.controler(db, CTX, [item], f"geste du lot {numero}")
        assert not preparation.items
        assert "déjà clôturé" in preparation.precision

    @pytest.mark.parametrize("action", ["cloture_lot", "plantation", "perte_godet"])
    def test_aucun_depot_dans_la_file_sur_un_lot_cloture(self, db, action):
        semis = _lot_oublie(db)
        svc_ecran.cloturer_lot(db, CTX, _lot(db, semis)["numero_lot"])
        with pytest.raises(svc_file.LotClotureError):
            svc_file._controler_geste_de_lot(db, CTX, semis.id, action, None)

    def test_annuler_rouvre_le_lot_cloture_dans_le_passe(self, db):
        semis = _lot_oublie(db)
        numero = _lot(db, semis)["numero_lot"]
        rendu = svc_ecran.cloturer_lot(db, CTX, numero, self.PASSE)
        svc_ecran.annuler_geste_du_lot(db, CTX, numero, rendu["evenement_id"])
        lot = self._lu_au(db, semis, self.PASSE)
        assert lot["cloture"] is False
        assert lot["stock_residuel_godet"] == 5
