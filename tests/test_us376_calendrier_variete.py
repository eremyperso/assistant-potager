"""
tests/test_us376_calendrier_variete.py — [US-376]

Un calendrier peut être propre à une variété. Une variété qui n'en a pas lit
celui de sa culture ; une variété qui en a un prend SES fenêtres en bloc et
hérite des durées qu'elle ne renseigne pas.
"""
from __future__ import annotations

import asyncio
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app import bot
from app.bot import commandes_calendrier as bot_cal
from app.services import calendrier_cultural as cal
from app.services import confiance_semis, echeances_lots, fiche_culture
from app.services import import_referentiel as svc_import
from app.services.context import TenantContext
from database.models import CultureConfig, Evenement, ItineraireCultural, Potager, User

CTX = TenantContext(user_id=1, potager_id=1, role="owner")


@pytest.fixture
def db(test_db):
    test_db.add(User(id=1, email="a@potager.test"))
    test_db.flush()
    test_db.add(Potager(id=1, nom="Jardin A", proprietaire_id=1))
    test_db.add(CultureConfig(nom="laitue", type_organe_recolte="végétatif"))
    test_db.commit()
    return test_db


def _entree(variete=None, semis="mars-mai", recolte="mai-juillet", levee=None, plantation=None):
    entree = {
        "culture": "laitue", "itineraire": "standard",
        "durees": {"levee": levee},
        "fenetres": {"oceanique": {"semis_pleine_terre": semis, "plantation": plantation, "recolte": recolte}},
    }
    if variete is not None:
        entree["variete"] = variete
    return entree


def _importer(db, *entrees):
    return svc_import.importer(db, {
        "source": {
            "code": "wikidata", "libelle": "Wikidata", "licence": "CC0",
            "attribution": "Wikidata — CC0 1.0 Universal (domaine public)",
            "url": "https://www.wikidata.org/", "partageable": True,
        },
        "cultures_calendriers": list(entrees),
    })


@pytest.fixture
def laitues(db):
    """La culture, et la seule variété d'hiver avec son calendrier."""
    _importer(
        db,
        _entree(levee="7-10", plantation="avril"),
        _entree("Merveille d'hiver", semis="août-septembre", recolte="mars-avril"),
    )
    return db


def _fenetres(calendrier):
    return {f.phase: (f.mois_debut, f.mois_fin) for f in calendrier.itineraires[0].fenetres}


class TestImport:

    def test_les_varietes_ne_s_ecrasent_pas(self, db):
        _importer(db, _entree(), _entree("Batavia", semis="juin"), _entree("Romaine", semis="juillet"))
        assert db.query(ItineraireCultural).count() == 3
        assert cal.lire_calendrier(db, "laitue", 1).varietes == ["Batavia", "Romaine"]
        assert _fenetres(cal.lire_calendrier(db, "laitue", 1, "batavia"))["semis_pleine_terre"] == (6, 6)
        assert _fenetres(cal.lire_calendrier(db, "laitue", 1))["semis_pleine_terre"] == (3, 5)

    def test_rejouer_ne_cree_aucun_doublon(self, laitues):
        _importer(laitues, _entree("merveille d hiver", semis="août-septembre", recolte="mars-avril"))
        assert laitues.query(ItineraireCultural).count() == 2

    def test_variete_nulle_est_la_culture(self, db):
        entree = _entree()
        entree["variete"] = None
        _importer(db, entree)
        assert db.query(ItineraireCultural).one().variete_normalisee == ""


class TestLecture:

    def test_sans_variete_rien_ne_change(self, laitues):
        calendrier = cal.lire_calendrier(laitues, "laitue", 1)
        assert _fenetres(calendrier) == {
            "semis_pleine_terre": (3, 5), "plantation": (4, 4), "recolte": (5, 7),
        }
        assert not calendrier.variete_propre

    def test_la_variete_prend_ses_fenetres_en_bloc_et_herite_des_durees(self, laitues):
        calendrier = cal.lire_calendrier(laitues, "laitue", 1, "MERVEILLE D HIVER")
        assert calendrier.variete_propre
        # La plantation de printemps de la culture ne vaut pas pour une laitue d'hiver.
        assert _fenetres(calendrier) == {"semis_pleine_terre": (8, 9), "recolte": (3, 4)}
        assert calendrier.itineraires[0].duree(cal.ETAPE_LEVEE).jours_min == 7

    def test_variete_inconnue_lit_la_culture(self, laitues):
        calendrier = cal.lire_calendrier(laitues, "laitue", 1, "feuille de chêne")
        assert not calendrier.variete_propre
        assert _fenetres(calendrier)["semis_pleine_terre"] == (3, 5)

    def test_les_fenetres_de_semis_par_culture_ignorent_les_varietes(self, laitues):
        _, fenetres = echeances_lots.fenetres_de_phase(laitues, 1, cal.PHASE_SEMIS_PLEINE_TERRE)
        assert fenetres == [("laitue", 3, 5)]


class TestExploitation:

    def test_la_confiance_de_semis_suit_la_variete(self, laitues):
        def fenetre(variete):
            confiance = confiance_semis.evaluer(
                laitues, "laitue", "semis_pleine_terre", date(2026, 9, 10), 1, variete=variete,
            )
            return next(m for m in confiance.motifs if m.regle == confiance_semis.R1_FENETRE).etat

        assert fenetre("Merveille d'hiver") == confiance_semis.ETAT_GAGNE
        assert fenetre(None) != confiance_semis.ETAT_GAGNE

    def test_la_fiche_affiche_le_calendrier_de_la_variete(self, laitues):
        fiche = fiche_culture.fiche_pwa_en_dict(fiche_culture.composer_fiche_pwa(
            laitues, "laitue", 1, date(2026, 9, 10), "Merveille d'hiver",
        ))
        assert fiche["variete_propre"] and fiche["varietes_calendrier"] == ["Merveille d'hiver"]
        assert {f["phase"]: f["affichage"] for f in fiche["fenetres"]}["recolte"] == "mars → avril"


class TestCorrection:

    def test_corriger_une_variete_ne_touche_pas_la_culture(self, laitues):
        cal.corriger_fenetre(laitues, CTX, "laitue", "recolte", "avril", variete="Merveille d'hiver")
        assert _fenetres(cal.lire_calendrier(laitues, "laitue", 1, "Merveille d'hiver"))["recolte"] == (4, 4)
        assert _fenetres(cal.lire_calendrier(laitues, "laitue", 1))["recolte"] == (5, 7)

    def test_corriger_la_culture_ne_touche_pas_la_variete(self, laitues):
        cal.corriger_fenetre(laitues, CTX, "laitue", "recolte", "juin")
        assert _fenetres(cal.lire_calendrier(laitues, "laitue", 1, "Merveille d'hiver"))["recolte"] == (3, 4)

    def test_premiere_correction_d_une_variete_sans_calendrier_part_de_la_culture(self, laitues):
        cal.corriger_fenetre(laitues, CTX, "laitue", "recolte", "juin", variete="Batavia")
        assert _fenetres(cal.lire_calendrier(laitues, "laitue", 1, "Batavia")) == {
            "semis_pleine_terre": (3, 5), "plantation": (4, 4), "recolte": (6, 6),
        }

    def test_le_bot_reconnait_la_variete(self, laitues):
        assert cal.separer_variete(laitues, "laitue", "merveille d'hiver", 1) == ("Merveille d'hiver", "standard")
        assert cal.separer_variete(laitues, "laitue", "culture d'automne", 1) == ("", "culture d'automne")
        texte = bot_cal._formater_calendrier(cal.lire_calendrier(laitues, "laitue", 1, "Batavia"))
        assert "Pas de calendrier propre" in texte


class TestVarieteCultiveeSansCalendrier:
    """[CA7] La PREMIÈRE correction d'une variété passe par le bot : elle doit être
    reconnue parce qu'elle est cultivée, et non prise pour un itinéraire."""

    @pytest.fixture
    def cultivee(self, laitues):
        laitues.add(User(id=2, email="b@potager.test"))
        laitues.flush()
        laitues.add(Potager(id=2, nom="Jardin B", proprietaire_id=2))
        laitues.add_all([
            Evenement(potager_id=1, type_action="semis", culture="Laitue", variete="rouge grenobloise"),
            Evenement(potager_id=2, type_action="semis", culture="laitue", variete="romaine du voisin"),
        ])
        laitues.commit()
        return laitues

    def test_reconnue_sans_calendrier(self, cultivee):
        assert cal.separer_variete(cultivee, "laitue", "Rouge Grenobloise", 1) == ("rouge grenobloise", "standard")

    def test_suivie_d_un_itineraire(self, cultivee):
        assert cal.separer_variete(cultivee, "laitue", "rouge grenobloise culture d'automne", 1) == (
            "rouge grenobloise", "culture d'automne",
        )

    def test_la_variete_d_un_autre_potager_n_est_pas_reconnue(self, cultivee):
        assert cal.separer_variete(cultivee, "laitue", "romaine du voisin", 1) == ("", "romaine du voisin")

    def test_un_itineraire_existant_prime_sur_une_variete_cultivee_du_meme_nom(self, cultivee):
        _importer(cultivee, {**_entree(semis="septembre"), "itineraire": "tunnel"})
        cultivee.add(Evenement(potager_id=1, type_action="semis", culture="laitue", variete="tunnel"))
        cultivee.commit()
        assert cal.separer_variete(cultivee, "laitue", "tunnel", 1) == ("", "tunnel")

    @pytest.mark.parametrize("args, attendu", [
        ("duree laitue rouge grenobloise recolte 90", "recolte"),
        ("fenetre laitue rouge grenobloise recolte juin", "recolte"),
    ])
    def test_la_commande_corrige_la_variete_et_la_nomme(self, cultivee, monkeypatch, args, attendu):
        monkeypatch.setattr(bot, "SessionLocal", lambda: cultivee)
        monkeypatch.setattr(cultivee, "close", lambda: None)
        monkeypatch.setattr(bot_cal, "current_context", lambda: CTX)
        message = SimpleNamespace(reply_text=AsyncMock())
        asyncio.run(bot_cal.cmd_calendrier(
            SimpleNamespace(message=message, effective_message=message), SimpleNamespace(args=args.split()),
        ))
        reponse = message.reply_text.call_args.args[0]
        assert "rouge grenobloise" in reponse and "standard" in reponse
        locaux = cultivee.query(ItineraireCultural).filter(ItineraireCultural.potager_id == 1).all()
        assert [(i.variete_normalisee, i.nom_normalise) for i in locaux] == [("rougegrenobloise", "standard")]


class TestAncienneCultureDuMemeNom:
    """[CA7] Avant l'US, « courge pleine de Naples » était une culture ; elle reste en base.
    Son nom complet ne doit pas masquer la culture + variété qui porte le calendrier."""

    @pytest.fixture
    def ancienne(self, laitues):
        laitues.add(CultureConfig(nom="laitue merveille d'hiver", type_organe_recolte="végétatif"))
        laitues.commit()
        return laitues

    def _commande(self, db, monkeypatch, args):
        monkeypatch.setattr(bot, "SessionLocal", lambda: db)
        monkeypatch.setattr(db, "close", lambda: None)
        monkeypatch.setattr(bot_cal, "current_context", lambda: CTX)
        message = SimpleNamespace(reply_text=AsyncMock())
        asyncio.run(bot_cal.cmd_calendrier(
            SimpleNamespace(message=message, effective_message=message), SimpleNamespace(args=args.split()),
        ))
        return message.reply_text.call_args.args[0]

    def test_la_lecture_va_a_la_variete(self, ancienne):
        assert cal.separer_culture_variete_itineraire(ancienne, "laitue merveille d'hiver".split(), 1) == (
            "laitue", "Merveille d'hiver", "standard",
        )

    def test_une_culture_composee_sans_variete_de_ce_nom_reste_une_culture(self, ancienne):
        ancienne.add(CultureConfig(nom="laitue asperge", type_organe_recolte="végétatif"))
        ancienne.commit()
        assert cal.separer_culture_variete_itineraire(ancienne, "laitue asperge".split(), 1) == (
            "laitue asperge", "", "standard",
        )

    def test_la_correction_va_a_la_variete(self, ancienne, monkeypatch):
        self._commande(ancienne, monkeypatch, "fenetre laitue merveille d'hiver recolte avril")
        assert _fenetres(cal.lire_calendrier(ancienne, "laitue", 1, "Merveille d'hiver"))["recolte"] == (4, 4)
        local = ancienne.query(ItineraireCultural).filter(ItineraireCultural.potager_id == 1).one()
        assert local.variete_normalisee == "merveilledhiver"
