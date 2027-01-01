"""
tests/test_us320_recolte_apres_fin_culture.py — Pas de récolte sur une culture terminée [US-320 / E10, CA13]
===========================================================================================================

Une récolte est refusée quand, à SA date, la culture est terminée là où on la note :
une `fin_culture` d'un jour antérieur, sans plantation ni semis en pleine terre depuis.

Les numéros (C01…) sont ceux de la cartographie
`docs/CAHIER DE TESTS/RECOLTE ET FIN DE CULTURE.md`.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services import evenements as svc
from app.services import rattachement_culture as svc_rat   # [US-364]
from app.services.capacites import ecritures as svc_ecritures
from app.services.compagnon import gestes_conversation as svc_dits
from app.services.context import TenantContext
from database.models import CultureConfig, Evenement, Parcelle, Potager, User

CTX = TenantContext(user_id=1, potager_id=1, role="owner")
FIN = date(2026, 6, 10)
A, B, C = 1, 2, 3
NOMS = {A: "planche sud", B: "planche nord", C: "carre est"}


@pytest.fixture
def db(test_db):
    test_db.add(User(id=1, email="a@potager.test"))
    test_db.flush()
    test_db.add_all([
        Potager(id=1, nom="Jardin A", proprietaire_id=1),
        Potager(id=2, nom="Jardin B", proprietaire_id=1),
    ])
    test_db.flush()
    test_db.add_all([
        Parcelle(id=i, nom=nom, nom_normalise=nom.replace(" ", ""), ordre=i, actif=True, potager_id=1)
        for i, nom in NOMS.items()
    ])
    test_db.add_all([
        CultureConfig(nom="courge", type_organe_recolte="reproducteur", potager_id=None),
        CultureConfig(nom="navet", type_organe_recolte="végétatif", potager_id=None),
    ])
    test_db.commit()
    return test_db


def _evt(db, action, jour, parcelle_id=A, culture="courge", variete=None, **champs):
    champs.setdefault("quantite", 4)
    champs.setdefault("unite", "plants")
    evenement = Evenement(
        type_action=action, culture=culture, variete=variete, parcelle_id=parcelle_id,
        date=datetime.combine(jour, datetime.min.time()), potager_id=champs.pop("potager_id", 1), **champs,
    )
    db.add(evenement)
    db.commit()
    return evenement


def _plante(db, jour=date(2026, 4, 1), parcelle=A, **champs):
    return _evt(db, "plantation", jour, parcelle, **champs)


def _fin(db, jour=FIN, parcelle=A, **champs):
    return _evt(db, "fin_culture", jour, parcelle, **champs)


def _recolter(db, jour, parcelle=A, culture="courge", variete=None, quantite=2, unite="kg"):
    parsed = {"action": "recolte", "culture": culture, "variete": variete, "quantite": quantite,
              "unite": unite, "date": jour.isoformat(), "parcelle": NOMS.get(parcelle)}
    objet = db.get(Parcelle, parcelle) if parcelle else None
    return svc.creer_evenement_confirme(db, CTX, parsed, "test", objet)


def _refusee(db, jour, **kw):
    with pytest.raises(svc.CultureTermineeError) as info:
        _recolter(db, jour, **kw)
    assert db.query(Evenement).filter(Evenement.type_action == "recolte").count() == 0
    return str(info.value)


# ── 1. La date de la récolte face à la fin de culture ─────────────────────────
class TestDate:
    def test_c01_culture_en_place(self, db):
        _plante(db)
        assert _recolter(db, FIN).id

    def test_c02_le_jour_de_la_fin(self, db):
        _plante(db)
        _fin(db)
        assert _recolter(db, FIN).id

    def test_c03_le_lendemain(self, db):
        _plante(db)
        _fin(db)
        message = _refusee(db, FIN + timedelta(days=1))
        assert "planche sud" in message and "10/06/2026" in message

    def test_c04_six_mois_apres(self, db):
        _plante(db)
        _fin(db)
        _refusee(db, FIN + timedelta(days=180))

    def test_c05_saisie_en_retard_datee_d_avant_la_fin(self, db):
        _plante(db)
        _fin(db)
        assert _recolter(db, FIN - timedelta(days=5)).id

    def test_c06_plantation_et_fin_le_meme_jour_recolte_le_lendemain(self, db):
        """Le cas du porteur : tout a été saisi le même jour."""
        _plante(db, FIN)
        _fin(db)
        _refusee(db, FIN + timedelta(days=1))


# ── 2. Les cycles successifs ──────────────────────────────────────────────────
class TestCycles:
    def test_c07_replantee_apres_la_fin(self, db):
        _plante(db)
        _fin(db)
        _plante(db, FIN + timedelta(days=20))
        assert _recolter(db, FIN + timedelta(days=60)).id

    def test_c08_recolte_datee_entre_la_fin_et_la_replantation(self, db):
        _plante(db)
        _fin(db)
        _plante(db, FIN + timedelta(days=20))
        _refusee(db, FIN + timedelta(days=10))

    def test_c09_fin_puis_replantation_le_meme_jour(self, db):
        _plante(db)
        _fin(db)
        _plante(db, FIN)
        assert _recolter(db, FIN + timedelta(days=30)).id

    def test_c10_deux_cycles_termines_le_message_donne_la_derniere_fin(self, db):
        _plante(db)
        _fin(db)
        _plante(db, date(2026, 7, 1))
        _fin(db, date(2026, 9, 15))
        assert "15/09/2026" in _refusee(db, date(2026, 10, 1))

    def test_c11_semis_en_pleine_terre_termine(self, db):
        _evt(db, "semis", date(2026, 4, 1), unite="graines", contexte_semis="pleine_terre")
        _fin(db)
        _refusee(db, FIN + timedelta(days=1))

    def test_c12_resemee_en_pleine_terre_apres_la_fin(self, db):
        _plante(db)
        _fin(db)
        _evt(db, "semis", FIN + timedelta(days=5), unite="graines", contexte_semis="pleine_terre")
        assert _recolter(db, FIN + timedelta(days=90)).id


# ── 3. Plusieurs parcelles ────────────────────────────────────────────────────
class TestParcelles:
    def test_c13_terminee_au_sud_recolte_au_sud(self, db):
        _plante(db)
        _plante(db, parcelle=B)
        _fin(db)
        message = _refusee(db, FIN + timedelta(days=1))
        assert "planche nord" in message   # où la récolte reste possible

    def test_c14_terminee_au_sud_recolte_au_nord(self, db):
        _plante(db)
        _plante(db, parcelle=B)
        _fin(db)
        assert _recolter(db, FIN + timedelta(days=1), parcelle=B).id

    def test_c15_terminee_au_sud_recolte_sans_parcelle(self, db):
        _plante(db)
        _plante(db, parcelle=B)
        _fin(db)
        assert _recolter(db, FIN + timedelta(days=1), parcelle=None).id

    def test_c16_terminee_partout_recolte_sans_parcelle(self, db):
        _plante(db)
        _plante(db, parcelle=B)
        _fin(db)
        _fin(db, parcelle=B)
        _refusee(db, FIN + timedelta(days=1), parcelle=None)

    def test_c17_une_autre_culture_de_la_meme_planche_n_est_pas_touchee(self, db):
        _plante(db)
        _plante(db, culture="navet", quantite=20)
        _fin(db)
        assert _recolter(db, FIN + timedelta(days=1), culture="navet").id


# ── 4. Les variétés ───────────────────────────────────────────────────────────
class TestVarietes:
    @pytest.fixture(autouse=True)
    def deux_varietes(self, db):
        _plante(db, variete="butternut")
        _plante(db, variete="musquee")
        _fin(db, variete="butternut")

    def test_c18_la_variete_terminee(self, db):
        _refusee(db, FIN + timedelta(days=1), variete="butternut")

    def test_c19_l_autre_variete(self, db):
        assert _recolter(db, FIN + timedelta(days=1), variete="musquee").id

    def test_c20_sans_variete_dite(self, db):
        assert _recolter(db, FIN + timedelta(days=1)).id

    def test_c21_sans_variete_dite_les_deux_terminees(self, db):
        _fin(db, variete="musquee")
        _refusee(db, FIN + timedelta(days=1))


# ── 5. Ce que la règle ne doit pas toucher ────────────────────────────────────
class TestPerimetre:
    def test_c22_le_vegetatif_en_pieces_est_refuse_pour_la_bonne_raison(self, db):
        _plante(db, culture="navet", quantite=20)
        _fin(db, culture="navet", quantite=20)
        _refusee(db, FIN + timedelta(days=1), culture="navet", quantite=3, unite="pièces")

    def test_c23_une_fin_d_un_autre_potager_ne_compte_pas(self, db):
        _plante(db)
        _fin(db, potager_id=2)
        assert _recolter(db, FIN + timedelta(days=1)).id

    def test_c24_une_observation_reste_possible_apres_la_fin(self, db):
        _plante(db)
        _fin(db)
        svc.valider_evenement(db, CTX, action="observation", culture="courge",
                              parcelle=db.get(Parcelle, A))


# ── 6. Les autres chemins d'écriture ──────────────────────────────────────────
class TestAutresChemins:
    @pytest.fixture(autouse=True)
    def terminee(self, db):
        _plante(db)
        _fin(db)

    def _parsed(self):
        return {"action": "recolte", "culture": "courge", "quantite": 2, "unite": "kg",
                "date": (FIN + timedelta(days=1)).isoformat(), "parcelle": NOMS[A]}

    def test_c25_message_a_plusieurs_lignes(self, db):
        with pytest.raises(svc.CultureTermineeError):
            svc.creer_evenement_ligne(db, CTX, self._parsed(), "test")

    def test_c26_enregistrement_direct(self, db):
        with pytest.raises(svc.CultureTermineeError):
            svc.creer_evenement_depuis_parse(db, CTX, self._parsed(), "test")

    def test_c27_correction_de_la_date_apres_la_fin(self, db):
        recolte = _recolter(db, FIN - timedelta(days=2))
        with pytest.raises(svc.CultureTermineeError):
            svc.corriger_evenement(db, CTX, recolte.id, {"date": (FIN + timedelta(days=3)).isoformat()}, "")
        assert db.get(Evenement, recolte.id).date.date() == FIN - timedelta(days=2)

    def test_c28_correction_de_la_parcelle_vers_une_parcelle_terminee(self, db):
        _plante(db, parcelle=B)
        recolte = _recolter(db, FIN + timedelta(days=1), parcelle=B)
        with pytest.raises(svc.CultureTermineeError):
            svc.corriger_evenement(db, CTX, recolte.id, {"parcelle": NOMS[A], "_parcelle_id": A}, "")

    def test_c29_une_ancienne_recolte_fautive_reste_corrigeable(self, db):
        """Les récoltes déjà en base (#698) : corriger leur quantité ne doit pas être bloqué."""
        ancienne = _evt(db, "recolte", FIN + timedelta(days=1), quantite=5, unite="kg")
        corrigee = svc.corriger_evenement(db, CTX, ancienne.id, {"quantite": 3}, "")
        assert corrigee.quantite == 3


# ── 7. Telegram : ce que le jardinier voit avant « Confirmer » ────────────────
@pytest.mark.asyncio
class TestTelegram:
    @staticmethod
    async def _dire(db, **item):
        parsed = {"action": "recolte", "culture": "courge", "quantite": 2, "unite": "kg", **item}
        update = MagicMock()
        update.effective_user.id = 1
        update.message = AsyncMock()
        update.effective_message = update.message
        from app import bot as bot_module
        for attente in (bot_module._ACTION_PENDING, bot_module._QUANTITE_PENDING):
            attente.pop(1, None)
        with (
            patch("app.bot.parse_commande", return_value=[parsed]),
            patch("app.bot._normalize_items", return_value=[parsed]),
            patch("app.bot.SessionLocal", return_value=db),
            patch("app.bot.current_context", lambda: CTX),
        ):
            await bot_module._parse_and_save(update, "cueillette de courge")
        appel = update.message.reply_text.call_args
        texte = appel[0][0] if appel else ""
        clavier = appel[1].get("reply_markup") if appel else None
        boutons = [b.callback_data for rang in getattr(clavier, "inline_keyboard", ()) for b in rang]
        attente = bot_module._ACTION_PENDING.pop(1, None)
        bot_module._QUANTITE_PENDING.pop(1, None)
        return texte, boutons, attente

    @staticmethod
    def _parcelles_proposees(boutons):
        prefixe = "action_parcelle:"
        return {b[len(prefixe):] for b in boutons if b.startswith(prefixe)}

    @staticmethod
    def _cultures_proposees(attente):
        """[US-364 / CA3] « Quels … ? » : la parcelle de chaque culture proposée par bouton."""
        posee = (attente or {"items": [{}]})["items"][0].get(svc_rat.CLE_QUESTION) or {}
        return {o["parcelle"] for o in posee.get("options", [])}

    async def test_c30_deux_parcelles_en_place_la_question_est_posee(self, db):
        _plante(db)
        _plante(db, parcelle=B)
        texte, boutons, attente = await self._dire(db, date=FIN.isoformat())
        # [US-364 / CA3] « Dans quelle parcelle ? » est devenu « Quelle parcelle ? », un bouton par culture.
        assert "Quelle parcelle ?" in texte and len([b for b in boutons if b.startswith("action_rattacher:")]) == 2
        assert self._cultures_proposees(attente) == {NOMS[A], NOMS[B]}

    async def test_c31_trois_parcelles_dont_une_terminee(self, db):
        for p in (A, B, C):
            _plante(db, parcelle=p)
        _fin(db)
        _, _, attente = await self._dire(db, date=(FIN + timedelta(days=1)).isoformat())
        assert self._cultures_proposees(attente) == {NOMS[B], NOMS[C]}

    async def test_c32_une_seule_parcelle_encore_en_place_est_prise_d_office(self, db):
        _plante(db)
        _plante(db, parcelle=B)
        _fin(db)
        texte, _, attente = await self._dire(db, date=(FIN + timedelta(days=1)).isoformat())
        assert attente["items"][0]["parcelle"] == NOMS[B]
        assert "correct" in texte

    async def test_c33_date_d_avant_la_fin_les_deux_parcelles_sont_proposees(self, db):
        _plante(db)
        _plante(db, parcelle=B)
        _fin(db)
        _, _, attente = await self._dire(db, date=(FIN - timedelta(days=3)).isoformat())
        assert self._cultures_proposees(attente) == {NOMS[A], NOMS[B]}

    async def test_c34_parcelle_terminee_citee_refus_sans_bascule_sur_l_autre(self, db):
        _plante(db)
        _plante(db, parcelle=B)
        _fin(db)
        texte, boutons, attente = await self._dire(
            db, parcelle=NOMS[A], date=(FIN + timedelta(days=1)).isoformat())
        assert "terminée" in texte and NOMS[A] in texte
        assert attente is None and not self._parcelles_proposees(boutons)

    async def test_c35_terminee_partout_refus_sans_question_de_parcelle(self, db):
        _plante(db)
        _fin(db)
        texte, boutons, attente = await self._dire(db, date=(FIN + timedelta(days=1)).isoformat())
        assert "terminée" in texte
        assert attente is None and not self._parcelles_proposees(boutons)

    async def test_c36_terminee_refus_avant_de_demander_la_quantite(self, db):
        _plante(db)
        _fin(db)
        texte, _, _ = await self._dire(
            db, quantite=None, unite=None, date=(FIN + timedelta(days=1)).isoformat())
        assert "terminée" in texte and "quantité" not in texte.lower()


# ── 8. Gaston (PWA) et assistants IA (MCP) ────────────────────────────────────
class TestGastonEtMcp:
    @staticmethod
    def _gaston(db, monkeypatch, jour, **champs):
        item = {"action": "recolte", "culture": "courge", "quantite": 2, "unite": "kg",
                "date": jour.isoformat(), **champs}
        monkeypatch.setattr(svc_dits.svc_normalisation, "parser_items", lambda texte, ctx: [dict(item)])
        return svc_dits.preparer(db, CTX, "cueillette de 2 kg de courge")

    def test_c37_gaston_deux_parcelles_la_question_est_posee(self, db, monkeypatch):
        _plante(db)
        _plante(db, parcelle=B)
        preparation = self._gaston(db, monkeypatch, FIN)
        # [US-364 / CA3] La question n'est plus un texte à redire : elle est portée par la carte.
        [item] = preparation.items
        assert {o["parcelle"] for o in item[svc_rat.CLE_QUESTION]["options"]} == {NOMS[A], NOMS[B]}

    def test_c38_gaston_une_seule_parcelle_encore_en_place(self, db, monkeypatch):
        _plante(db)
        _plante(db, parcelle=B)
        _fin(db)
        preparation = self._gaston(db, monkeypatch, FIN + timedelta(days=1))
        assert [i["parcelle"] for i in preparation.items] == [NOMS[B]]

    def test_c39_gaston_terminee_partout(self, db, monkeypatch):
        _plante(db)
        _fin(db)
        preparation = self._gaston(db, monkeypatch, FIN + timedelta(days=1))
        assert not preparation.items
        assert "terminée" in preparation.precision

    def test_c40_mcp_la_question_ne_propose_pas_la_parcelle_terminee(self, db):
        for p in (A, B, C):
            _plante(db, parcelle=p)
        _fin(db)
        item = {"action": "recolte", "culture": "courge", "date": (FIN + timedelta(days=1)).isoformat()}
        # [US-364 / CA3] Plus de question de parcelle en texte : la carte demande « Quelles courges ? ».
        assert svc_ecritures._parcelle_de_la_culture(db, CTX, dict(item), {}) is None
        question = svc_rat.question(db, CTX, item)
        assert {o["parcelle"] for o in question["options"]} == {NOMS[B], NOMS[C]}

    def test_c41_mcp_date_d_avant_la_fin_la_parcelle_reste_proposee(self, db):
        _plante(db)
        _plante(db, parcelle=B)
        _fin(db)
        item = {"action": "recolte", "culture": "courge", "date": (FIN - timedelta(days=3)).isoformat()}
        assert svc_ecritures._parcelle_de_la_culture(db, CTX, dict(item), {}) is None
        question = svc_rat.question(db, CTX, item)
        assert {o["parcelle"] for o in question["options"]} == {NOMS[A], NOMS[B]}
