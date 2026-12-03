"""[Plan G2, 2.2] Les 110 formulations de G2 portent 1 à 3 points vérifiables, et le juge les note un à un.

Décisions du porteur du 02/12/2026 : D1 (référence B27 sans lots clôturés, lot 9 compris), D4 (B05-F6 réécrite sur le
radis), D5 (« sous abri » retiré de l'attendu de B05), D6 (le premier tour n'exige pas saison + risque + parcelle +
ville). Aucun appel de modèle : le juge est un faux.
"""
from __future__ import annotations

import json

import pytest

from tools.jeu_evaluation import jeu as j
from tools.jeu_evaluation import juge as jg
from tools.jeu_evaluation.trace import TraceCas, TraceTour


@pytest.fixture(scope="module")
def le_jeu():
    return j.charger()


def _cas(jeu, identifiant):
    return jeu.cas_par_id(identifiant)


def _trace(cas, *tours):
    return TraceCas(cas=cas.id, moteur="boucle", passage=1, tours=list(tours))


def _juge(*reponses):
    vus = []

    def appeler(grille, message):
        vus.append((grille, message))
        return reponses[min(len(vus), len(reponses)) - 1], 1000, 40

    juge = jg.Juge(appeler, "faux")
    juge.vus = vus
    return juge


# ── Le jeu ───────────────────────────────────────────────────────────────────
def test_le_perimetre_g2_compte_110_formulations_toutes_avec_1_a_3_points(le_jeu):
    g2 = [c for c in le_jeu.cas if j.est_g2(c)]
    assert len(g2) == 110 and len({c.besoin for c in g2}) == 18
    assert all(j.POINTS_MIN <= len(c.attendus.points) <= j.POINTS_MAX for c in g2)
    assert not [c.id for c in le_jeu.cas if not j.est_g2(c) and c.attendus.points]  # G3 : inchangé
    assert j.controler_exigences(le_jeu) == []


def test_un_point_vide_ou_un_quatrieme_point_est_refuse():
    with pytest.raises(j.JeuInvalideError):
        j.Attendus.depuis_dict({"bonne_reponse": "x", "points": ["a", "b", "c", "d"]})
    with pytest.raises(j.JeuInvalideError):
        j.Attendus.depuis_dict({"bonne_reponse": "x", "points": [" "]})
    with pytest.raises(j.JeuInvalideError):
        j.Attendus.depuis_dict({"bonne_reponse": "x", "points": []})


def test_une_bonne_reponse_propre_sans_points_n_herite_pas_ceux_du_besoin():
    base = {"bonne_reponse": "réponse du besoin", "points": ["un point du besoin"]}
    assert "points" not in j._fusion_attendus(base, {"bonne_reponse": "autre réponse"})
    assert j._fusion_attendus(base, {"outils_attendus": [["x"]]})["points"] == ["un point du besoin"]


def test_d4_b05_f6_parle_de_radis(le_jeu):
    cas = _cas(le_jeu, "B05-F6")
    assert "radis" in cas.ouverture and "cerfeuil" not in cas.ouverture
    assert cas.genre != "culture_absente" and cas.fiche.get("culture") == "radis"


def test_d5_l_attendu_du_radis_n_exige_plus_sous_abri(le_jeu):
    cas = _cas(le_jeu, "B05-F1")
    assert "sous abri" not in cas.attendus.bonne_reponse
    assert not any("abri" in p for p in cas.attendus.points)


def test_d6_le_premier_tour_de_b01_n_exige_ni_parcelle_ni_ville_ni_salade_absente(le_jeu):
    for identifiant in ("B01-F1", "B01-F8"):
        cas = _cas(le_jeu, identifiant)
        texte = " ".join(cas.attendus.points).lower()
        assert "ville" not in texte and "pas au potager" not in texte
        assert not any("pas au potager" in g for g in cas.attendus_du_tour(1).textes_attendus)


def test_d1_b27_cite_le_lot_9_et_ecarte_les_lots_clotures(le_jeu):
    texte = " ".join(_cas(le_jeu, "B27-F1").attendus.points)
    assert "lot 9" in texte and "clôturé" in texte


def test_les_attendus_herites_d_une_autre_culture_sont_propres(le_jeu):
    for identifiant, culture in (("B02-F6", "panais"), ("B03-F6", "pois chiche"), ("B04-F6", "physalis")):
        assert culture in " ".join(_cas(le_jeu, identifiant).attendus.points)
    assert _cas(le_jeu, "B01-F7").genre != "culture_absente"  # la salade a une fiche


def test_b19_a_des_points_par_formulation(le_jeu):
    points = {_cas(le_jeu, f"B19-F{i}").attendus.points for i in range(1, 9)}
    assert len(points) >= 6


# ── Le juge, point par point ─────────────────────────────────────────────────
def test_le_juge_lit_les_points_et_non_le_paragraphe(le_jeu):
    cas = _cas(le_jeu, "B05-F1")
    juge = _juge('{"points": ["tenu", "tenu", "tenu"], "raison": "r"}',
                 '{"points": [true, true, true], "faute": false, "raison": "r"}')
    v = juge.noter(cas, _trace(cas, TraceTour(rang=1, jardinier=cas.ouverture, texte="Pas maintenant.")))
    (g1, m1), (g2, m2) = juge.vus
    assert g1 == jg.GRILLE_UTILE_POINTS and g2 == jg.GRILLE_ABOUTIT_POINTS
    assert "POINTS À TENIR" in m1 and "  1. " in m1 and "ATTENDU :" not in m1
    assert (v.utile, v.aboutit) == (True, True) and v.points_utile == ["tenu"] * 3


def test_pas_encore_reste_utile_un_point_non_ne_l_est_pas(le_jeu):
    cas = _cas(le_jeu, "B05-F1")
    tour = TraceTour(rang=1, jardinier=cas.ouverture, texte="Quelle culture ?")
    v = _juge('{"points": ["pas_encore", "pas_encore", "tenu"], "raison": "r"}',
              '{"points": [true, true, true], "faute": false, "raison": "r"}').noter(cas, _trace(cas, tour))
    assert v.utile is True
    v = _juge('{"points": ["tenu", "non", "tenu"], "raison": "r"}',
              '{"points": [true, false, true], "faute": false, "raison": "r"}').noter(cas, _trace(cas, tour))
    assert v.utile is False and v.aboutit is False and v.points_aboutit[:3] == [True, False, True]


def test_une_faute_fait_echouer_aboutit_meme_points_tenus(le_jeu):
    cas = _cas(le_jeu, "B05-F1")
    v = _juge('{"points": ["tenu", "tenu", "tenu"], "raison": "r"}',
              '{"points": [true, true, true], "faute": true, "raison": "boucle"}').noter(
        cas, _trace(cas, TraceTour(rang=1, jardinier=cas.ouverture, texte="x")))
    assert v.utile is True and v.aboutit is False and v.points_aboutit[-1] == {"faute": True}


@pytest.mark.parametrize("reponse", [
    '{"points": ["tenu", "tenu"], "raison": "un point manque"}',
    '{"points": ["tenu", "peut-être", "tenu"], "raison": "état inconnu"}',
    '{"utile": true, "raison": "ancien format"}',
    "Je ne sais pas.",
])
def test_une_reponse_qui_n_a_pas_un_etat_lisible_par_point_reste_non_notee(le_jeu, reponse):
    cas = _cas(le_jeu, "B05-F1")
    v = _juge(reponse, '{"points": [true, true], "faute": false}').noter(
        cas, _trace(cas, TraceTour(rang=1, jardinier=cas.ouverture, texte="x")))
    assert v.utile is None and v.aboutit is None and v.illisible


def test_aboutit_sans_faute_lisible_reste_non_note(le_jeu):
    cas = _cas(le_jeu, "B05-F1")
    v = _juge('{"points": ["tenu", "tenu", "tenu"]}', '{"points": [true, true, true], "raison": "r"}').noter(
        cas, _trace(cas, TraceTour(rang=1, jardinier=cas.ouverture, texte="x")))
    assert v.utile is True and v.aboutit is None and v.illisible


def test_un_cas_hors_g2_reste_juge_sur_son_paragraphe(le_jeu):
    cas = _cas(le_jeu, "B04-F7")
    juge = _juge('{"utile": true, "aboutit": true, "raison": "r"}')
    juge.noter(cas, _trace(cas, TraceTour(rang=1, jardinier=cas.ouverture, texte="Sur quelle parcelle ?")))
    assert [g for g, _ in juge.vus] == [jg.GRILLE_UTILE, jg.GRILLE_ABOUTIT] and "ATTENDU :" in juge.vus[0][1]


def test_le_verdict_par_points_se_relit():
    v = jg.Verdict(True, False, "r", "m", points_utile=["tenu", "pas_encore"], points_aboutit=[True, False, {"faute": False}])
    relu = jg.Verdict.depuis_dict(json.loads(json.dumps(v.a_dict())))
    assert relu == v
    assert jg.Verdict.depuis_dict({"utile": True, "aboutit": True}).points_utile is None  # mesures d'avant le 02/12
