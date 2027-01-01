"""[Porte G2] La météo de demain est celle de demain : chaque jour rendu dit `quand` il est, l'absence de gel tout
proche est écrite, la ligne de froid d'une réponse de saison nomme son jour, et le compteur signale les confusions."""
import json
from datetime import date
from types import SimpleNamespace

import pytest

from app.services.capacites import lectures
from app.services.compagnon import compaction, reponse_saison
from tools.jeu_evaluation.controles import Notes, controler_meteo_de_demain
from tools.jeu_evaluation.trace import AppelTrace, TraceTour


def _prevision(minimales, *, premier=date(2027, 2, 9), horizon=True):
    """Une prévision comme `utils.meteo` la rend ; le 09/02/2027 est un mardi."""
    jours = [{"date": date.fromordinal(premier.toordinal() + i).isoformat(), "label": "Couvert", "temp_min": t,
              "temp_max": t + 6.5, "precipitations": 0.0, **({"horizon_jours": i} if horizon else {})}
             for i, t in enumerate(minimales)]
    sans_horizon = [{k: v for k, v in j.items() if k != "horizon_jours"} for j in jours]
    return {**sans_horizon[0], "ville": "Aurillac", "previsions": sans_horizon[1:6], "previsions_etendues": jours[1:]}


@pytest.fixture
def meteo_du_potager(monkeypatch):
    def poser(meteo):
        monkeypatch.setattr(lectures, "_api", lambda: SimpleNamespace(meteo_potager=lambda ctx: meteo))
        return lectures.meteo_a_venir(SimpleNamespace(ctx=None))
    return poser


@pytest.mark.parametrize("horizon", [True, False])
def test_chaque_jour_dit_quand_il_est(horizon):
    meteo = _prevision([3.0, 5.0, -4.0, 1.0, 2.0, 2.0, 2.0, 2.0], horizon=horizon)
    situee = lectures._situer_les_jours(meteo)
    assert (situee["quand"], situee["jour"]) == ("aujourd'hui", "mardi")
    assert [(j["quand"], j["jour"]) for j in situee["previsions_etendues"][:3]] == [
        ("demain", "mercredi"), ("après-demain", "jeudi"), ("dans 3 jours", "vendredi")]
    # Le même nom de jour la semaine suivante ne se confond plus avec demain.
    assert situee["previsions_etendues"][6]["quand"] == "dans 7 jours"
    assert [j["quand"] for j in situee["previsions"][:2]] == ["demain", "après-demain"]
    assert "quand" not in meteo and "quand" not in meteo["previsions_etendues"][0]     # le cache n'est pas touché


def test_le_jour_vient_de_la_prevision_pas_de_l_horloge_du_serveur():
    """Passé minuit à Paris, un serveur en UTC date encore la prévision de la veille."""
    meteo = {**_prevision([3.0, 5.0, -4.0]), "date": "2027-02-08"}
    assert [j["quand"] for j in lectures._situer_les_jours(meteo)["previsions_etendues"]] == ["demain", "après-demain"]


def test_une_prevision_sans_date_reste_lisible():
    situee = lectures._situer_les_jours({"temp_min": 2.0, "previsions_etendues": [{"date": None, "temp_min": 1.0}]})
    assert "quand" not in situee and situee["previsions_etendues"] == [{"date": None, "temp_min": 1.0}]


@pytest.mark.parametrize("minimales, texte", [
    ([3.0, 5.0, -4.5, 1.0, 0.0],
     "Gel annoncé : après-demain jeudi (-4,5 °C), samedi (0 °C). Pas de gel aujourd'hui ni demain."),
    ([-1.0, 2.0, 3.0], "Gel annoncé : aujourd'hui (-1 °C). Pas de gel demain."),
    ([3.0, -2.5, 3.0], "Gel annoncé : demain mercredi (-2,5 °C)."),
])
def test_le_gel_dit_son_jour_et_ce_qui_ne_gele_pas(minimales, texte):
    gel = lectures._gel_a_venir(lectures._situer_les_jours(_prevision(minimales)))
    assert gel["annonce"] is True and gel["texte"] == texte
    assert all(j["quand"] for j in gel["jours"])


def test_la_situation_d_une_culture_dit_quand_est_chaque_jour(meteo_du_potager):
    a_venir = meteo_du_potager(_prevision([3.0, 5.0, -4.0]))
    assert [(j["quand"], j["jour"], j["temp_min"]) for j in a_venir["jours"]] == [
        ("aujourd'hui", "mardi", 3.0), ("demain", "mercredi", 5.0), ("après-demain", "jeudi", -4.0)]


@pytest.mark.parametrize("minimales, attendu", [
    ([3.0, 5.0, -4.0, 1.0], "Météo à Aurillac : jusqu'à -4,0 °C après-demain jeudi, au plus froid des prochains jours."),
    ([3.0, 5.0, 4.0, 1.0], "Météo à Aurillac : jusqu'à 1,0 °C vendredi, au plus froid des prochains jours."),
    ([-3.0, 5.0], "Météo à Aurillac : jusqu'à -3,0 °C aujourd'hui, au plus froid des prochains jours."),
])
def test_la_ligne_de_froid_nomme_son_jour(meteo_du_potager, minimales, attendu):
    assert reponse_saison._meteo({"meteo_a_venir": meteo_du_potager(_prevision(minimales))}) == [attendu]


def test_le_modele_garde_quand_dans_sa_vue_allegee():
    """`horizon_jours` y est retiré : `quand` est le seul repère relatif que lit le modèle."""
    meteo = lectures._situer_les_jours(_prevision([3.0, 5.0, -4.0]))
    vue = json.loads(compaction.vue_du_modele(
        "voir_meteo", json.dumps({"gel": lectures._gel_a_venir(meteo), "meteo": meteo}, ensure_ascii=False)))
    assert [j["quand"] for j in vue["meteo"]["previsions_etendues"]] == ["demain", "après-demain"]
    assert vue["gel"]["jours"][0]["quand"] == "après-demain"


# ── Le compteur (informatif) ─────────────────────────────────────────────────
def _signalements(texte, minimales=(3.0, 5.0, -4.0, 0.7)):
    meteo = lectures._situer_les_jours(_prevision(list(minimales)))
    tour = TraceTour(rang=1, jardinier="et le ciel ?", texte=texte, appels=[
        AppelTrace("voir_meteo", resultat=json.dumps({"meteo": meteo}, ensure_ascii=False))])
    notes = Notes()
    controler_meteo_de_demain(SimpleNamespace(tours=[tour]), notes, jour=date(2027, 2, 9))
    assert notes.rien_d_invente is True     # informatif : aucun critère ne bouge
    return notes.violations.get("meteo_d_un_autre_jour", [])


@pytest.mark.parametrize("texte", [
    "Demain, ça gèle fort (-4 °C).", "Pour demain je lis entre 0,7 °C et 7,2 °C.",
    "Il fera -4 °C jeudi, alors couvre tout demain."])
def test_le_compteur_signale_une_temperature_d_un_autre_jour(texte):
    assert len(_signalements(f"Bonjour. {texte}")) == 1


@pytest.mark.parametrize("texte", [
    "Demain : 5 à 11,5 °C.", "Demain 5 °C, puis -4 °C jeudi.", "Après-demain, gel à -4 °C.", "Jeudi : -4 °C.",
    "Demain, couvre tes semis. Il gèlera jeudi (-4 °C).", "Demain, arrose peu : 2 L par pied."])
def test_le_compteur_laisse_passer_les_phrases_justes(texte):
    assert _signalements(texte) == []
