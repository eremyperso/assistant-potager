"""
tests/test_us364_rattachement_culture.py — Rattacher un geste à SA culture de saison [US-364]
==============================================================================================

À l'écriture d'une récolte, d'une perte, d'une fin de culture, d'un soin ou d'une note,
le service des gestes écrit dans `source_evenement_ids` l'id de l'origine de la série
(la même valeur que `serie_id`, US-320). Une seule culture en place : sans question ;
plusieurs : « Quelle parcelle ? » par boutons. La lecture se fie d'abord au lien.

Phrases et données de ce fichier : de son cru (règle G2), aucune n'est tirée du jeu
d'évaluation du compagnon.
"""
from __future__ import annotations

from datetime import date, datetime

import pytest

from app.services import evenements as svc
from app.services import rattachement_culture as svc_rat
from app.services import recalage_calendrier as svc_recalage
from app.services.context import TenantContext
from database.models import CultureConfig, Evenement, Parcelle, Potager, User
from utils.parcelles import calcul_occupation_parcelles

CTX = TenantContext(user_id=1, potager_id=1, role="owner")
CENTRALE, P17, SUD = 1, 2, 3
NOMS = {CENTRALE: "Planche centrale", P17: "Parcelle 17", SUD: "Carré sud"}
JOUR = date(2026, 7, 15)


@pytest.fixture
def db(test_db):
    test_db.add(User(id=1, email="a@potager.test"))
    test_db.flush()
    test_db.add(Potager(id=1, nom="Jardin", proprietaire_id=1))
    test_db.flush()
    test_db.add_all([
        Parcelle(id=i, nom=nom, nom_normalise=nom.lower().replace(" ", ""), ordre=i, actif=True, potager_id=1)
        for i, nom in NOMS.items()
    ])
    test_db.add_all([
        CultureConfig(nom="pâtisson", type_organe_recolte="reproducteur", potager_id=None),
        CultureConfig(nom="tomate", type_organe_recolte="reproducteur", potager_id=None),
        CultureConfig(nom="laitue", type_organe_recolte="végétatif", potager_id=None),
        CultureConfig(nom="haricot", type_organe_recolte="reproducteur", potager_id=None),
    ])
    test_db.commit()
    return test_db


def _evt(db, action, jour, parcelle_id, culture, quantite=4, unite="plants", variete=None, **champs):
    evenement = Evenement(
        type_action=action, culture=culture, variete=variete, parcelle_id=parcelle_id,
        quantite=quantite, unite=unite, date=datetime.combine(jour, datetime.min.time()),
        potager_id=1, **champs,
    )
    db.add(evenement)
    db.commit()
    return evenement


def _planter(db, culture, parcelle, quantite, jour=date(2026, 5, 2), variete=None):
    return _evt(db, "plantation", jour, parcelle, culture, quantite, variete=variete)


def _ecrire(db, action, culture, quantite=2.0, unite="kg", parcelle=None, variete=None, jour=JOUR, **extra):
    parsed = {"action": action, "culture": culture, "variete": variete, "quantite": quantite,
              "unite": unite, "date": jour.isoformat(), "parcelle": NOMS.get(parcelle), **extra}
    objet = db.get(Parcelle, parcelle) if parcelle else None
    return svc.creer_evenement_confirme(db, CTX, parsed, "test", objet)


def _item(action, culture, **champs):
    return {"action": action, "culture": culture, "date": JOUR.isoformat(), **champs}


def _patissons(db):
    return _planter(db, "pâtisson", CENTRALE, 4), _planter(db, "pâtisson", P17, 3)


# ═════════════════════════════════════════════════════════════════════════════
# CA3 — plusieurs cultures en place : la question par boutons (Gherkin 1)
# ═════════════════════════════════════════════════════════════════════════════
def test_ca3_deux_parcelles_question_quels_patissons(db):
    _patissons(db)
    item = _item("recolte", "pâtisson", quantite=2, unite="kg")
    question = svc_rat.question(db, CTX, item)
    assert question["question"] == "Quelle parcelle ?"
    assert [o["libelle"] for o in question["options"]] == ["Parcelle 17 · 3 pieds", "Planche centrale · 4 pieds"]
    assert item[svc_rat.CLE_QUESTION] is question
    assert "parcelle" not in item   # rien n'est choisi à la place du jardinier


def test_ca3_reponse_au_bouton_ecrit_le_geste_rattache(db):
    centrale, _ = _patissons(db)
    item = _item("recolte", "pâtisson", quantite=2, unite="kg")
    question = svc_rat.question(db, CTX, item)
    numero = next(o["numero"] for o in question["options"] if o["parcelle"] == "Planche centrale")
    assert svc_rat.appliquer_choix(item, numero)
    assert svc_rat.CLE_QUESTION not in item and item["parcelle"] == "Planche centrale"

    event = svc.creer_evenement_confirme(db, CTX, item, "récolte", db.get(Parcelle, CENTRALE))
    assert event.parcelle_id == CENTRALE
    assert event.source_evenement_ids == str(centrale.id)


def test_ca3_choix_inconnu_refuse(db):
    _patissons(db)
    item = _item("recolte", "pâtisson", quantite=2, unite="kg")
    svc_rat.question(db, CTX, item)
    assert not svc_rat.appliquer_choix(item, 9)
    assert not svc_rat.appliquer_choix(item, "deux")
    assert svc_rat.CLE_QUESTION in item


def test_ca3_deux_varietes_sans_variete_dite(db):
    _planter(db, "tomate", CENTRALE, 3, variete="Cœur de bœuf")
    _planter(db, "tomate", CENTRALE, 5, variete="Noire de Crimée")
    question = svc_rat.question(db, CTX, _item("recolte", "tomate", parcelle="Planche centrale"))
    assert question["question"] == "Quelles tomates ?"
    assert sorted(o["libelle"] for o in question["options"]) == [
        "Planche centrale · Cœur de bœuf · 3 pieds", "Planche centrale · Noire de Crimée · 5 pieds",
    ]


def test_ca3_deux_series_successives_sur_la_meme_ligne(db):
    _planter(db, "laitue", SUD, 10, jour=date(2026, 6, 1))
    _planter(db, "laitue", SUD, 12, jour=date(2026, 7, 1))
    question = svc_rat.question(db, CTX, _item("recolte", "laitue", quantite=4, unite="pièces"))
    assert [o["libelle"] for o in question["options"]] == [
        "Carré sud · planté le 01/06 · 10 pieds", "Carré sud · planté le 01/07 · 12 pieds",
    ]


def test_ca3_premiere_serie_videe_plus_de_question(db):
    _planter(db, "laitue", SUD, 10, jour=date(2026, 6, 1))
    seconde = _planter(db, "laitue", SUD, 12, jour=date(2026, 7, 1))
    _evt(db, "recolte", date(2026, 7, 5), SUD, "laitue", 10, unite="pièces")   # la 1re série, par la date
    item = _item("recolte", "laitue", quantite=4, unite="pièces")
    assert svc_rat.question(db, CTX, item) is None
    assert item[svc_rat.CLE_CHOIX] == str(seconde.id)


# ═════════════════════════════════════════════════════════════════════════════
# CA2 — une seule culture correspond : sans question (Gherkin 2)
# ═════════════════════════════════════════════════════════════════════════════
def test_ca2_culture_sur_une_seule_parcelle(db):
    tomates = _planter(db, "tomate", P17, 6)
    item = _item("recolte", "tomate", quantite=1.5, unite="kg")
    assert svc_rat.question(db, CTX, item) is None
    assert item["parcelle"] == "Parcelle 17"

    event = _ecrire(db, "recolte", "tomate", 1.5)
    assert (event.parcelle_id, event.source_evenement_ids) == (P17, str(tomates.id))


def test_ca2_parcelle_dite_departage(db):
    centrale, _ = _patissons(db)
    assert svc_rat.question(db, CTX, _item("recolte", "pâtisson", parcelle="Planche centrale")) is None
    event = _ecrire(db, "recolte", "pâtisson", parcelle=CENTRALE)
    assert event.source_evenement_ids == str(centrale.id)


def test_ca2_variete_qui_departage(db):
    _planter(db, "tomate", CENTRALE, 3, variete="Cœur de bœuf")
    noire = _planter(db, "tomate", CENTRALE, 5, variete="Noire de Crimée")
    event = _ecrire(db, "recolte", "tomate", parcelle=CENTRALE, variete="Noire de Crimée")
    assert event.source_evenement_ids == str(noire.id)


def test_ca2_variete_completee_quand_unique(db):
    _planter(db, "pâtisson", CENTRALE, 4, variete="année 2024")
    event = _ecrire(db, "recolte", "pâtisson")
    assert (event.variete, event.parcelle_id) == ("année 2024", CENTRALE)


def test_ca3_culture_aussi_sans_parcelle_reste_un_choix(db):
    """Une culture plantée sur une parcelle ET sans parcelle : rien n'est rattaché d'office."""
    _planter(db, "pâtisson", CENTRALE, 4)
    _planter(db, "pâtisson", None, 2)
    item = _item("recolte", "pâtisson", quantite=1, unite="kg")
    question = svc_rat.question(db, CTX, item)
    assert [o["libelle"] for o in question["options"]] == ["Planche centrale · 4 pieds", "Sans parcelle"]
    assert svc_rat.appliquer_choix(item, 2) and item["parcelle"] is None
    event = svc.creer_evenement_confirme(db, CTX, item, "récolte", None)
    assert (event.parcelle_id, event.source_evenement_ids) == (None, None)
    soin = _ecrire(db, "arrosage", "pâtisson", None, unite=None)
    assert soin.source_evenement_ids is None   # ambigu pour un soin : sans lien, sans question


def test_seulement_sans_parcelle_rien_a_demander(db):
    _planter(db, "pâtisson", None, 2)
    assert svc_rat.question(db, CTX, _item("recolte", "pâtisson", quantite=1, unite="kg")) is None


def test_ambigu_sans_reponse_ecrit_sans_lien(db):
    """À l'écriture, rien n'est jamais refusé : sans réponse, le calcul actuel s'applique."""
    _patissons(db)
    event = _ecrire(db, "recolte", "pâtisson")
    assert event.source_evenement_ids is None and event.parcelle_id is None


def test_aucune_culture_en_place_rien_ne_change(db):
    _planter(db, "radis", None, 20)   # plantée sans parcelle : aucune culture de saison à désigner
    assert svc_rat.question(db, CTX, _item("recolte", "radis", quantite=1, unite="botte")) is None
    event = _ecrire(db, "recolte", "radis", 1, unite="botte")
    assert event.source_evenement_ids is None


def test_lien_dicte_par_le_canal_ignore(db):
    """Le lien n'est décidé que par le service : un `source_evenement_ids` venu d'ailleurs ne s'écrit pas."""
    _patissons(db)
    event = _ecrire(db, "recolte", "pâtisson", source_evenement_ids="999")
    assert event.source_evenement_ids is None


# ═════════════════════════════════════════════════════════════════════════════
# CA5 — cycles de vie
# ═════════════════════════════════════════════════════════════════════════════
def test_ca5_vegetatif_recolte_qui_arrache_clot_sa_serie(db):
    premiere = _planter(db, "laitue", SUD, 10, jour=date(2026, 6, 1))
    seconde = _planter(db, "laitue", SUD, 12, jour=date(2026, 7, 1))
    item = _item("recolte", "laitue", quantite=12, unite="pièces")
    question = svc_rat.question(db, CTX, item)
    svc_rat.appliquer_choix(item, 2)   # la seconde série, plus récente que la date ne le dirait
    event = svc.creer_evenement_confirme(db, CTX, item, "récolte", db.get(Parcelle, SUD))
    assert event.source_evenement_ids == str(seconde.id)

    [tuile], index = svc_recalage.lire_tuiles(db, ["laitue"], 1, JOUR)
    series = svc_recalage.construire_series(tuile.origines, index)
    par_serie, close = svc_recalage.rattacher_recoltes(series, tuile.recoltes, tuile.organe)
    assert [len(r) for r in par_serie] == [0, 1] and close == [False, True]
    assert premiere.id == series[0].origine.id and question is not None


def test_ca5_reproducteur_plante_premiere_puis_nieme_recolte(db):
    tomates = _planter(db, "tomate", P17, 6)
    for jour in (date(2026, 7, 20), date(2026, 8, 2), date(2026, 8, 20)):
        event = _ecrire(db, "recolte", "tomate", 1.2, jour=jour)
        assert event.source_evenement_ids == str(tomates.id)


def test_ca5_reproducteur_seme_en_pleine_terre(db):
    semis = _evt(db, "semis", date(2026, 5, 10), CENTRALE, "haricot", 40, unite="graines",
                 contexte_semis="pleine_terre")
    event = _ecrire(db, "recolte", "haricot", 0.8)
    assert (event.parcelle_id, event.source_evenement_ids) == (CENTRALE, str(semis.id))


def test_ca5_fin_de_culture_cite_ses_series(db):
    centrale, _ = _patissons(db)
    event = _ecrire(db, "fin_culture", "pâtisson", None, unite=None, parcelle=CENTRALE)
    assert event.type_action == "fin_culture" and event.source_evenement_ids == str(centrale.id)


def test_ca5_fin_de_culture_deux_series_meme_ligne(db):
    a = _planter(db, "laitue", SUD, 10, jour=date(2026, 6, 1))
    b = _planter(db, "laitue", SUD, 12, jour=date(2026, 7, 1))
    event = _ecrire(db, "fin_culture", "laitue", None, unite=None, parcelle=SUD)
    assert event.source_evenement_ids == f"{a.id};{b.id}"


def test_ca5_fin_de_culture_une_ligne_par_variete(db):
    coeur = _planter(db, "tomate", CENTRALE, 3, variete="Cœur de bœuf")
    noire = _planter(db, "tomate", CENTRALE, 5, variete="Noire de Crimée")
    _ecrire(db, "fin_culture", "tomate", None, unite=None, parcelle=CENTRALE)
    fins = db.query(Evenement).filter_by(type_action="fin_culture").all()
    assert {(f.variete, f.source_evenement_ids) for f in fins} == {
        ("Cœur de bœuf", str(coeur.id)), ("Noire de Crimée", str(noire.id)),
    }


def test_ca5_fin_sans_parcelle_question_par_parcelle(db):
    _patissons(db)
    question = svc_rat.question(db, CTX, _item("fin_culture", "pâtisson"))
    assert [o["parcelle"] for o in question["options"]] == ["Parcelle 17", "Planche centrale"]
    assert svc_rat.question(db, CTX, _item("fin_culture", "pâtisson", parcelle="Parcelle 17")) is None


def test_ca5_perte_totale_rattachee(db):
    _, p17 = _patissons(db)
    event = _ecrire(db, "perte", "pâtisson", 3, unite="plants", parcelle=P17)
    assert event.source_evenement_ids == str(p17.id)
    occupation = calcul_occupation_parcelles(db, date_ref=JOUR, potager_id=1)
    assert "Parcelle 17" not in occupation
    assert [l["nb_plants"] for l in occupation["Planche centrale"]] == [4]


def test_perte_rattachee_se_retire_de_sa_ligne_seulement(db):
    """Sans lien, une perte de pâtisson se répartissait au prorata des deux parcelles."""
    _patissons(db)
    item = _item("perte", "pâtisson", quantite=1, unite="plants")
    svc_rat.question(db, CTX, item)
    svc_rat.appliquer_choix(item, 2)   # Planche centrale
    svc.creer_evenement_confirme(db, CTX, item, "perte", db.get(Parcelle, CENTRALE))
    occupation = calcul_occupation_parcelles(db, date_ref=JOUR, potager_id=1)
    assert occupation["Planche centrale"][0]["nb_plants"] == 3
    assert occupation["Parcelle 17"][0]["nb_plants"] == 3


def test_perte_du_bot_avec_choix(db):
    """Le chemin du bot (`creer_evenement_perte`) rattache aussi, et prend la parcelle de la culture."""
    _, p17 = _patissons(db)
    item = _item("perte", "pâtisson", quantite=1, unite="plants")
    svc_rat.question(db, CTX, item)
    svc_rat.appliquer_choix(item, 1)   # Parcelle 17
    event = svc.creer_evenement_perte(db, CTX, item, "perte")
    assert (event.parcelle_id, event.source_evenement_ids) == (P17, str(p17.id))


def test_perte_du_bot_ambigue_sans_parcelle_comme_avant(db):
    _patissons(db)
    event = svc.creer_evenement_perte(db, CTX, _item("perte", "pâtisson", quantite=1, unite="plants"), "perte")
    assert (event.parcelle_id, event.source_evenement_ids) == (None, None)


# ═════════════════════════════════════════════════════════════════════════════
# CA4 — soins et observations : rattachés quand c'est sûr, jamais de question
# ═════════════════════════════════════════════════════════════════════════════
def test_ca4_soin_sans_ambiguite_rattache(db):
    tomates = _planter(db, "tomate", P17, 6)
    event = _ecrire(db, "arrosage", "tomate", None, unite=None)
    assert (event.parcelle_id, event.source_evenement_ids) == (P17, str(tomates.id))


def test_ca4_soin_ambigu_sans_lien_ni_question(db):
    _patissons(db)
    item = _item("paillage", "pâtisson")
    assert svc_rat.question(db, CTX, item) is None and svc_rat.CLE_QUESTION not in item
    event = _ecrire(db, "paillage", "pâtisson", None, unite=None)
    assert event.source_evenement_ids is None


def test_ca4_note_rattachee(db):
    tomates = _planter(db, "tomate", P17, 6)
    event = svc.creer_evenement_observation(
        db, CTX, {"culture": "tomate", "constat": "feuilles jaunes en bas", "date": JOUR.isoformat()},
        "note", "Observation",
    )
    assert (event.parcelle_id, event.source_evenement_ids) == (P17, str(tomates.id))


# ═════════════════════════════════════════════════════════════════════════════
# CA6 — la lecture se fie d'abord au lien ; le rattachement par règle est marqué
# ═════════════════════════════════════════════════════════════════════════════
def test_ca6_lien_ecrit_prime_sur_la_regle(db):
    """Une récolte sans variété sur une parcelle à deux variétés : la règle la donnait aux deux."""
    _planter(db, "tomate", CENTRALE, 3, variete="Cœur de bœuf")
    noire = _planter(db, "tomate", CENTRALE, 5, variete="Noire de Crimée")
    liee = _evt(db, "recolte", JOUR, CENTRALE, "tomate", 2, unite="kg", source_evenement_ids=str(noire.id))
    tuiles, _ = svc_recalage.lire_tuiles(db, ["tomate"], 1, JOUR)
    recoltes = {t.nom_variete: [r.id for r in t.recoltes] for t in tuiles}
    assert recoltes == {"Cœur de bœuf": [], "Noire de Crimée": [liee.id]}
    noire_tuile = next(t for t in tuiles if t.nom_variete == "Noire de Crimée")
    assert noire_tuile.rattachements[liee.id] == svc_recalage.RATTACHE_ECRIT


def test_ca6_regles_actuelles_marquees(db):
    _planter(db, "tomate", P17, 6)
    par_parcelle = _evt(db, "recolte", JOUR, P17, "tomate", 1, unite="kg")
    sans_parcelle = _evt(db, "recolte", JOUR, None, "tomate", 1, unite="kg")
    [tuile], _ = svc_recalage.lire_tuiles(db, ["tomate"], 1, JOUR)
    assert tuile.rattachements == {
        par_parcelle.id: svc_recalage.RATTACHE_PARCELLE,
        sans_parcelle.id: svc_recalage.RATTACHE_SEULE_PARCELLE,
    }
    assert svc_recalage.LIBELLES_RATTACHEMENT[svc_recalage.RATTACHE_PARCELLE] == "rattaché par la parcelle"


def test_ca6_series_successives_marquees_par_la_date(db):
    _planter(db, "laitue", SUD, 10, jour=date(2026, 6, 1))
    _planter(db, "laitue", SUD, 12, jour=date(2026, 7, 1))
    recolte = _evt(db, "recolte", JOUR, SUD, "laitue", 3, unite="pièces")
    [tuile], _ = svc_recalage.lire_tuiles(db, ["laitue"], 1, JOUR)
    assert tuile.rattachements[recolte.id] == svc_recalage.RATTACHE_DATE


def test_ca6_lien_vers_une_serie_inconnue_retombe_sur_la_regle(db):
    _planter(db, "tomate", P17, 6)
    perdue = _evt(db, "recolte", JOUR, P17, "tomate", 1, unite="kg", source_evenement_ids="98765")
    [tuile], _ = svc_recalage.lire_tuiles(db, ["tomate"], 1, JOUR)
    assert tuile.rattachements[perdue.id] == svc_recalage.RATTACHE_PARCELLE


# ═════════════════════════════════════════════════════════════════════════════
# CA7 — la plantation garde son sens ; aucun lien existant n'est réécrit
# ═════════════════════════════════════════════════════════════════════════════
def test_ca7_plantation_garde_ses_godets(db):
    godet = _evt(db, "mise_en_godet", date(2026, 4, 1), None, "tomate", 6, nb_plants_godets=6, variete="Rose")
    plantation = _ecrire(db, "plantation", "tomate", 6, unite="plants", parcelle=P17, variete="Rose")
    assert plantation.source_evenement_ids == str(godet.id)


def test_ca7_aucun_lien_existant_reecrit(db):
    tomates = _planter(db, "tomate", P17, 6)
    ancienne = _evt(db, "recolte", date(2026, 7, 1), P17, "tomate", 1, unite="kg")
    _ecrire(db, "recolte", "tomate", 1)
    db.refresh(ancienne)
    assert ancienne.source_evenement_ids is None and tomates.source_evenement_ids is None


# ═════════════════════════════════════════════════════════════════════════════
# Intitulé de la question
# ═════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("culture, attendu", [
    ("pâtisson", "Quels pâtissons ?"), ("tomate", "Quelles tomates ?"), ("chou", "Quels choux ?"),
    ("poireau", "Quels poireaux ?"), ("radis", "Quels radis ?"), ("concombre", "Quels concombres ?"),
    ("pomme de terre", "Quelles pommes de terre ?"),
])
def test_intitule(culture, attendu):
    assert svc_rat.intitule(culture) == attendu


# ═════════════════════════════════════════════════════════════════════════════
# CA1, CA3 — même chemin et même question pour Gaston (PWA), Telegram, MCP et le bot
# ═════════════════════════════════════════════════════════════════════════════
from unittest.mock import AsyncMock, MagicMock, patch   # noqa: E402

from app.services.capacites import ecritures as svc_ecritures   # noqa: E402
from app.services.compagnon import deux_canaux as svc_deux_canaux   # noqa: E402
from app.services.compagnon import echange_pwa as svc_echange   # noqa: E402
from app.services.compagnon import gestes_conversation as svc_dits   # noqa: E402
from app.services.compagnon import propositions as svc_propositions   # noqa: E402
from app.services.context import default_context   # noqa: E402
from database.models import Proposition   # noqa: E402

CTX_C = default_context()


@pytest.fixture
def potager_compagnon(memoire_compagnon):
    """Des pâtissons sur deux parcelles, dans la base du compagnon ; vidée en fin de test."""
    with memoire_compagnon() as db:
        for i, nom in ((CENTRALE, "Planche centrale"), (P17, "Parcelle 17")):
            db.add(Parcelle(id=100 + i, nom=nom, nom_normalise=nom.lower().replace(" ", ""), ordre=i,
                            actif=True, potager_id=CTX_C.potager_id))
        db.add(CultureConfig(nom="pâtisson", type_organe_recolte="reproducteur"))
        db.flush()
        for parcelle, pieds in ((101, 4), (102, 3)):
            db.add(Evenement(type_action="plantation", culture="pâtisson", quantite=pieds, unite="plants",
                             parcelle_id=parcelle, date=datetime(2026, 5, 2), potager_id=CTX_C.potager_id))
        db.commit()
    yield memoire_compagnon
    with memoire_compagnon() as db:
        db.query(Evenement).delete()
        db.query(Parcelle).delete()
        db.query(CultureConfig).delete()
        db.commit()


def _recolte_dite():
    return {"action": "recolte", "culture": "pâtisson", "quantite": 2.0, "unite": "kg", "date": JOUR.isoformat()}


def _geste_propose(fabrique):
    with fabrique() as db:
        preparation = svc_dits.controler(db, CTX_C, [_recolte_dite()], "récolté 2 kg de pâtissons")
    return svc_dits.proposer(CTX_C, preparation.items, "récolté 2 kg de pâtissons")


class TestGaston:
    def test_la_carte_porte_la_question_et_ses_choix(self, potager_compagnon):
        geste = _geste_propose(potager_compagnon)
        carte = svc_echange.carte_de_geste(geste)
        assert carte["choix"]["question"] == "Quelle parcelle ?"
        assert [o["libelle"] for o in carte["choix"]["options"]] == ["Parcelle 17 · 3 pieds", "Planche centrale · 4 pieds"]

    def test_sans_reponse_rien_n_est_ecrit(self, potager_compagnon):
        geste = _geste_propose(potager_compagnon)
        with pytest.raises(svc_dits.ChoixManquantError):
            svc_echange.confirmer(CTX_C, geste.id)
        with pytest.raises(svc_dits.ChoixInconnuError):
            svc_echange.confirmer(CTX_C, geste.id, choix=7)
        with potager_compagnon() as db:
            assert db.query(Evenement).filter_by(type_action="recolte").count() == 0
        assert svc_dits.par_id(CTX_C, geste.id).en_attente

    def test_le_bouton_ecrit_le_geste_rattache(self, potager_compagnon):
        geste = _geste_propose(potager_compagnon)
        resultat = svc_echange.confirmer(CTX_C, geste.id, choix=2)   # Planche centrale
        assert resultat.erreur is None
        with potager_compagnon() as db:
            recolte = db.query(Evenement).filter_by(type_action="recolte").one()
            plantation = db.query(Evenement).filter_by(type_action="plantation", parcelle_id=101).one()
            assert (recolte.parcelle_id, recolte.source_evenement_ids) == (101, str(plantation.id))
        assert resultat.carte["choix"] is None and "Planche centrale" in resultat.carte["resume"]

    def test_une_seule_culture_pas_de_question(self, potager_compagnon):
        item = {**_recolte_dite(), "parcelle": "Parcelle 17"}
        with potager_compagnon() as db:
            preparation = svc_dits.controler(db, CTX_C, [item], "récolté 2 kg de pâtissons parcelle 17")
        assert preparation.precision is None, preparation.precision
        assert svc_rattachement_question(preparation.items[0]) is None

    def test_carte_telegram_un_bouton_par_culture(self, potager_compagnon):
        geste = _geste_propose(potager_compagnon)
        with potager_compagnon() as db:
            ligne = db.get(Proposition, geste.id)
            boutons = svc_deux_canaux.boutons_de(ligne)
            texte = svc_deux_canaux.texte_de_la_carte(ligne)
        rendus = [b for rang in boutons for b in rang]
        assert rendus[:2] == [("Parcelle 17 · 3 pieds", f"cmp:ok:{geste.code}:1"),
                              ("Planche centrale · 4 pieds", f"cmp:ok:{geste.code}:2")]
        assert rendus[-1][1] == f"cmp:non:{geste.code}" and texte.endswith("Quelle parcelle ?")

    def test_bouton_telegram_decode(self):
        from app.bot.cartes_compagnon import _choix, _decoder
        assert _decoder("cmp:ok:AB12:2") == ("ok", "AB12") and _choix("cmp:ok:AB12:2") == "2"
        assert _choix("cmp:ok:AB12") is None


def svc_rattachement_question(item):
    return item.get(svc_rat.CLE_QUESTION)


class TestMcp:
    def test_plus_de_question_de_parcelle_en_texte(self, potager_compagnon):
        with potager_compagnon() as db:
            assert svc_ecritures._parcelle_de_la_culture(db, CTX_C, _recolte_dite(), {}) is None

    def test_confirmer_proposition_accepte_un_choix(self):
        from app.services.capacites.registre import lister
        [confirmer] = [c for c in lister() if c.nom == "confirmer_proposition"]
        assert "choix" in confirmer.proprietes


# ── Bot Telegram ─────────────────────────────────────────────────────────────
@pytest.mark.asyncio
class TestBot:
    @staticmethod
    async def _dire(db, parsed):
        from app import bot as bot_module
        update = MagicMock()
        update.effective_user.id = 1
        update.message = AsyncMock()
        update.effective_message = update.message
        bot_module._ACTION_PENDING.pop(1, None)
        # Items déjà analysés (comme après parse_message) : `_parser_items` ouvre sa
        # propre session, que le test ne contrôle pas.
        with (
            patch("app.bot._normalize_items", return_value=[parsed]),
            patch("app.bot.SessionLocal", return_value=db),
            patch("app.bot.current_context", lambda: CTX),
        ):
            await bot_module._parse_and_save(update, "récolté des pâtissons", pre_parsed_items=[parsed])
        appel = update.message.reply_text.call_args
        clavier = appel[1].get("reply_markup")
        boutons = [(b.text, b.callback_data) for rang in clavier.inline_keyboard for b in rang]
        return appel[0][0], boutons

    async def test_question_quels_patissons(self, db):
        _patissons(db)
        texte, boutons = await self._dire(db, {"action": "recolte", "culture": "pâtisson", "quantite": 2,
                                               "unite": "kg", "date": JOUR.isoformat()})
        assert "Quelle parcelle ?" in texte
        assert boutons[:2] == [("Parcelle 17 · 3 pieds", "action_rattacher:1"),
                               ("Planche centrale · 4 pieds", "action_rattacher:2")]
        from app import bot as bot_module
        bot_module._ACTION_PENDING.pop(1, None)

    async def test_le_bouton_enregistre_avec_la_culture_choisie(self, db):
        from app import bot as bot_module
        centrale_id = _patissons(db)[0].id
        await self._dire(db, {"action": "recolte", "culture": "pâtisson", "quantite": 2, "unite": "kg",
                              "date": JOUR.isoformat()})
        update = MagicMock()
        update.effective_user.id = 1
        update.callback_query = AsyncMock()
        update.callback_query.data = "action_rattacher:2"
        sauve = AsyncMock(return_value=True)
        with patch("app.bot._do_save_items", sauve), patch("app.bot.current_context", lambda: CTX):
            await bot_module._action_confirm_cb(update, MagicMock())
        [items, _texte] = sauve.call_args[0][1:3]
        assert items[0]["parcelle"] == "Planche centrale"
        assert items[0][svc_rat.CLE_CHOIX] == str(centrale_id)

    async def test_perte_ambigue_demande_la_culture(self, db):
        from app import bot as bot_module
        _patissons(db)
        update = MagicMock()
        update.effective_user.id = 1
        update.effective_message = AsyncMock()
        item = {"action": "perte", "culture": "pâtisson", "quantite": 1, "unite": "plants", "date": JOUR.isoformat()}
        with patch("app.bot.SessionLocal", return_value=db), patch("app.bot.current_context", lambda: CTX):
            await bot_module._save_perte_item(update, item, "perdu un pâtisson")
        clavier = update.effective_message.reply_text.call_args[1]["reply_markup"]
        assert [b.callback_data for rang in clavier.inline_keyboard for b in rang][:2] == [
            "perte_rattacher:1", "perte_rattacher:2"]
        assert db.query(Evenement).filter_by(type_action="perte").count() == 0
        bot_module._PERTE_PENDING.pop(1, None)


def test_titre_question_parcelle_ou_culture(db):
    """Des parcelles différentes : « Quelle parcelle ? » ; une même parcelle : le nom de la culture."""
    _patissons(db)
    assert svc_rat.question(db, CTX, {"action": "recolte", "culture": "pâtisson", "date": JOUR.isoformat()})["question"] \
        == "Quelle parcelle ?"
    _planter(db, "laitue", SUD, 10, jour=date(2026, 6, 1))
    _planter(db, "laitue", SUD, 12, jour=date(2026, 7, 1))
    assert svc_rat.question(db, CTX, {"action": "recolte", "culture": "laitue", "date": JOUR.isoformat()})["question"] \
        == "Quelles laitues ?"
