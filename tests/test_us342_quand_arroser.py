"""[US-342] Quand arroser : la règle donnée par le porteur du produit à la relecture du 28/11/2026."""
from datetime import date, timedelta

import pytest

from app.services import arrosage
from database.models import CultureConfig

SAMEDI = date(2026, 11, 28)
#: Les pluies de la fiche B08 : tombée le 22/11, prévues le 29/11 et le 1er décembre.
PLUIES = {date(2026, 11, 22): 8.8, date(2026, 11, 28): 0.0, date(2026, 11, 29): 6.7, date(2026, 12, 1): 3.7}


def test_us342_la_derniere_pluie_prevue_ouvre_la_fenetre():
    r = arrosage.prochain_arrosage("élevé", False, SAMEDI, pluies=PLUIES)

    assert (r["du"], r["au"]) == ("2026-12-04", "2026-12-06")
    assert r["phrase"] == ("Non, pas nécessaire aujourd'hui. Prochain arrosage entre le 4 et le 6 décembre "
                           "(dernière eau : pluie prévue le 1er décembre (3,7 mm)). À revoir si cette pluie ne tombe pas.")


def test_us342_sous_2_mm_la_pluie_ne_compte_pas_et_l_arrosage_prime_s_il_est_plus_recent():
    r = arrosage.prochain_arrosage("moyen", False, SAMEDI, pluies={date(2026, 11, 27): 1.9},
                                   arrosage=date(2026, 11, 25))

    assert (r["du"], r["au"]) == ("2026-12-02", "2026-12-05")
    assert "arrosage du 25 novembre" in r["phrase"] and "À revoir" not in r["phrase"]


def test_us342_aucune_eau_connue_ou_delai_depasse_c_est_aujourd_hui():
    assert arrosage.prochain_arrosage("moyen", False, SAMEDI, pluies={})["phrase"].startswith("Oui, arrose aujourd'hui")
    retard = arrosage.prochain_arrosage("élevé", False, SAMEDI, pluies={}, arrosage=date(2026, 11, 15))
    assert retard["du"] == retard["au"] == "2026-11-28"


def test_us342_sans_pluie_passee_ni_arrosage_il_n_y_a_pas_de_date():
    r = arrosage.prochain_arrosage("moyen", False, SAMEDI, pluies={}, pluie_passee_lue=False)
    assert "indisponible" in r and "du" not in r


@pytest.mark.parametrize("besoin,du,au", [("élevé", 1, 1), ("moyen", 2, 3), ("faible", 5, 7)])
def test_us342_en_canicule_les_delais_se_resserrent(besoin, du, au):
    r = arrosage.prochain_arrosage(besoin, True, SAMEDI, pluies={}, arrosage=SAMEDI)
    assert (r["du"], r["au"]) == tuple((SAMEDI + timedelta(days=n)).isoformat() for n in (du, au))
    assert r["conseil"] == arrosage.CONSEILS_CANICULE[besoin]


def _chaud(jour, nuit, midi):
    return {"date": date(2026, 4, jour).isoformat(), "temp_min": nuit, "temp_max": midi}


@pytest.mark.parametrize("zone,jours,attendu", [
    ("oceanique", [_chaud(j, 18, 31) for j in (1, 2, 3)], True),   # en avril aussi : jamais le calendrier
    ("oceanique", [_chaud(j, 17, 35) for j in (1, 2, 3)], False),  # nuits fraîches
    ("oceanique", [_chaud(j, 19, 32) for j in (1, 2, 4)], False),  # pas d'affilée
    ("mediterraneen", [_chaud(j, 20, 34) for j in (1, 2, 3)], False),
    ("montagnard", [_chaud(j, 18, 32) for j in (1, 2, 3)], True),
])
def test_us342_la_canicule_demande_trois_jours_et_trois_nuits(zone, jours, attendu):
    assert arrosage.en_canicule(jours, zone) is attendu


def test_us342_le_besoin_vient_de_la_fiche_sinon_de_la_liste_sinon_suppose(test_db):
    test_db.add_all([CultureConfig(nom="tomate", type_organe_recolte="reproducteur", besoin_eau="élevé"),
                     CultureConfig(nom="radis", type_organe_recolte="végétatif")])
    test_db.commit()

    assert arrosage.besoin_en_eau(test_db, "tomates") == ("élevé", "fiche")  # la fiche prime sur la liste
    assert arrosage.besoin_en_eau(test_db, "radis") == ("élevé", "liste")
    assert arrosage.besoin_en_eau(test_db, "pommes de terre") == ("moyen", "liste")
    assert arrosage.besoin_en_eau(test_db, "physalis") == ("moyen", "supposition")


def test_us342_fenetre_ouverte_c_est_oui_avec_la_date_limite():
    r = arrosage.prochain_arrosage("élevé", False, SAMEDI, pluies={}, arrosage=date(2026, 11, 25))

    assert r["phrase"].startswith("Oui, tu peux arroser aujourd'hui, au plus tard le 30 novembre (dernière eau")
