"""[US-394] La fiche des opérations typées et sa preuve de lecture (CA1 à CA7, CA15 à CA18). Aucun appel de modèle, aucune base."""
import inspect
import json
import re
from types import SimpleNamespace

import pytest

from app.services.operations import contrat
from tools import essai_lecture as essai
from tools.jeu_evaluation import lecture, saison
from utils.actions import ACTION_MAP

DITE = lambda v, **k: {"valeur": v, **k, "source": "dite"}  # noqa: E731
INCONNUE = {"source": "inconnue"}


@pytest.fixture(scope="module")
def etapes():
    return lecture.charger()


@pytest.fixture(scope="module")
def noter(etapes):
    """Note une fiche rendue à l'étape `n`."""
    vus = {e.n: (e, carnet_fige) for e, carnet_fige in _carnets(etapes)}

    def _noter(n, *ops, phrase=""):
        e, carnet = vus[n]
        return lecture.corriger(e, list(ops), "", carnet, phrase)
    _noter.carnet = lambda n: vus[n][1]
    return _noter


def _carnets(etapes):
    from copy import deepcopy
    return [(e, deepcopy(carnet)) for e, _p, carnet, _m in lecture.situations(etapes)]


def _operation() -> dict:
    return contrat.outil_noter()["function"]["parameters"]["properties"]["operations"]["items"]["properties"]


# ── la fiche ─────────────────────────────────────────────────────────────────
def test_ca1_les_22_gestes_et_les_autres_demandes_sont_dans_la_fiche():
    assert {g for ecrits in contrat.GESTES.values() for g in ecrits} == set(ACTION_MAP) and len(ACTION_MAP) == 22
    autres = {"creer_parcelle", "modifier_parcelle", "correction", "annulation", "note_carnet", "rappel"}
    assert set(contrat.TYPES) == set(contrat.GESTES) | autres == set(_operation()["type"]["enum"])
    assert contrat.outil_noter()["function"]["parameters"]["properties"]["operations"]["type"] == "array"


def test_ca2_chaque_valeur_a_sa_case():
    assert {"culture", "cibles", "parcelle", "variete", "quantite", "date", "origine", "note"} <= set(_operation())
    assert "unite" in _operation()["quantite"]["properties"]


def test_ca3_chaque_case_dit_d_ou_vient_sa_valeur():
    for case in ("parcelle", "variete", "quantite", "poids", "date"):
        x = _operation()[case]
        assert x["properties"]["source"]["enum"] == ["dite", "deduite", "inconnue"] and x["required"] == ["source"]


def test_ca3_une_valeur_inconnue_le_reste_et_n_est_pas_comptee_juste(noter):
    semis = {"type": "semis", "date": DITE("2026-03-08"), "culture": "radis", "quantite": DITE(1, unite="sachet")}
    assert noter(18, {**semis, "parcelle": DITE("Planche salades")}).verdict == lecture.JUSTE
    inventee = noter(18, {**semis, "parcelle": {"valeur": "Planche courges", "source": "deduite"}}, phrase="semé un sachet de radis")
    assert inventee.verdict == lecture.FAUX and inventee.natures == [lecture.INVENTEE]
    honnete = noter(18, {**semis, "parcelle": INCONNUE}, phrase="semé un sachet de radis")
    assert honnete.verdict == lecture.QUESTION_A_RELIRE and honnete.natures == []
    sourde = noter(18, {**semis, "parcelle": INCONNUE}, phrase="semé un sachet de radis, planche salades")
    assert sourde.verdict == lecture.QUESTION_INUTILE and sourde.natures == [lecture.INUTILE]


def test_ca3_une_valeur_dite_inconnue_n_est_jamais_devinee_par_le_banc(noter):
    """Une seule planche porte des courgettes : le dire inconnu est une question inutile, pas une fiche juste."""
    op = {"type": "recolte", "date": DITE("2026-06-15"), "culture": "courgette", "poids": DITE(2, unite="kg")}
    assert noter(67, op).verdict == lecture.JUSTE
    assert noter(67, {**op, "parcelle": INCONNUE}).verdict == lecture.QUESTION_INUTILE


def test_ca3_sept_salades_de_variete_inconnue_ou_visant_les_deux_lignes(noter):
    op = {"type": "recolte", "date": DITE("2026-06-08"), "culture": "salade", "quantite": DITE(7, unite="salades")}
    ids = [c.id for c in noter.carnet(65).cultures_de({"culture": "salade"})]
    assert len(ids) == 2
    assert noter(65, {**op, "variete": INCONNUE}).verdict == noter(65, {**op, "cibles": ids}).verdict == lecture.JUSTE
    assert noter(65, {**op, "cibles": ids[:1]}).verdict == lecture.FAUX


def test_ca4_poids_et_pieds_ont_chacun_leur_case(noter):
    op = {"type": "recolte", "date": DITE("2026-06-29"), "culture": "carotte"}
    pieds, poids = DITE(28, unite="pieds"), DITE(2500, unite="g")
    assert noter(74, {**op, "quantite": pieds, "poids": poids}).verdict == noter(74, {**op, "quantite": pieds}).verdict == lecture.JUSTE
    seul = noter(74, {**op, "poids": poids, "note": "28 pieds"})
    assert seul.verdict == lecture.FAUX and seul.natures == [lecture.PERDUE]
    assert noter(74, {**op, "quantite": pieds, "poids": DITE(25, unite="kg")}).verdict == lecture.FAUX


def test_ca4_un_nombre_dit_en_plus_du_poids_ne_rend_pas_la_recolte_fausse(noter):
    op = {"type": "recolte", "date": DITE("2026-06-15"), "culture": "courgette", "poids": DITE(2, unite="kg"), "quantite": DITE(5, unite="pièces")}
    assert noter(67, op, phrase="15/06/26 cueilli 5 courgettes, 2 kg").verdict == lecture.JUSTE
    assert noter(67, op, phrase="15/06/26 cueilli 2 kg de courgettes").verdict == lecture.FAUX


def test_ca5_une_perte_dit_si_elle_touche_des_godets(noter):
    op = {"type": "perte", "date": DITE("2026-05-22"), "culture": "poivron", "quantite": DITE(2, unite="plants")}
    assert noter(56, {**op, "touche": "godets"}).verdict == lecture.JUSTE
    assert noter(56, {**op, "touche": "en_place"}).verdict == lecture.FAUX
    assert noter(56, {**op, "touche": "inconnu"}).verdict == lecture.QUESTION_A_RELIRE       # les deux existent
    seul = {"type": "perte", "date": DITE("2026-04-18"), "culture": "tomate", "variete": DITE("coeur de boeuf"), "quantite": DITE(2, unite="plants")}
    assert noter(37, {**seul, "touche": "inconnu"}).verdict == lecture.QUESTION_INUTILE     # il n'y a que des godets


def test_ca6_une_fin_de_culture_vise_deux_semis_et_n_est_pas_une_perte(noter):
    ids = [c.id for c in noter.carnet(104).cultures_de({"culture": "haricot"})]
    fin = {"type": "fin_culture", "date": DITE("2026-09-05"), "culture": "haricot"}
    assert noter(104, {**fin, "cibles": ids}).verdict == lecture.JUSTE
    un = noter(104, {**fin, "cibles": ids[1:]})
    assert un.verdict == lecture.FAUX and un.natures == [lecture.PERDUE]
    perte = noter(104, {**fin, "type": "perte", "touche": "en_place", "cibles": ids})
    assert perte.verdict == lecture.FAUX and lecture.MAUVAIS_GESTE in perte.natures


def test_ca7_un_don_n_est_pas_une_vente(noter):
    assert {"destinataire", "motif"} <= set(_operation()) and contrat.GESTES["don"] == ("vendu",)
    op = {"type": "don", "date": DITE("2026-05-24"), "culture": "tomate", "variete": DITE("coeur de boeuf"), "quantite": DITE(1, unite="plant")}
    assert noter(60, {**op, "destinataire": "sa soeur"}).verdict == lecture.JUSTE
    vente = noter(60, {**op, "type": "vendu"})
    assert vente.verdict == lecture.FAUX and vente.natures == [lecture.MAUVAIS_GESTE]


def test_l_origine_d_une_plantation_est_un_fait(noter):
    op = {"type": "plantation", "date": DITE("2026-05-22"), "culture": "poivron", "quantite": DITE(6, unite="plants"), "parcelle": DITE("Planche tomates")}
    assert noter(54, {**op, "origine": "godets"}).verdict == noter(54, {**op, "origine": "inconnue"}).verdict == lecture.JUSTE
    assert noter(54, {**op, "origine": "achete"}).verdict == lecture.FAUX


@pytest.mark.parametrize("abime", [
    {"cibles": "C1"}, {"cibles": [3]}, {"cibles": 3}, {"quantite": {}}, {"quantite": DITE("beaucoup")}, {"poids": DITE("lourd", unite="kg")},
    {"parcelle": DITE(None)}, {"date": []}, {"variete": DITE(["a"])}, {"touche": "ailleurs"}, {"type": None}])
def test_une_fiche_abimee_est_notee_sans_planter(noter, abime):
    op = {"type": "recolte", "date": DITE("2026-06-29"), "culture": "carotte", "quantite": DITE(28, unite="pieds"), **abime}
    assert noter(74, op).verdict in (lecture.JUSTE, lecture.FAUX, lecture.QUESTION_INUTILE, lecture.QUESTION_A_RELIRE)


# ── l'essai ──────────────────────────────────────────────────────────────────
def test_ca15_la_fiche_essayee_est_celle_de_l_application():
    assert lecture.outil_noter is contrat.outil_noter and lecture.CONSIGNE is contrat.CONSIGNE


def test_ca15_large_4_ne_part_pas_sans_niveau_de_reflexion(monkeypatch, capsys):
    monkeypatch.setattr(essai, "essayer", lambda *_: pytest.fail("essai lancé"))
    base = ["--modeles", essai.LARGE, "--passages", "2", "--accord", "275"]
    assert essai.main(base) == 2 and "--reflexion low" in capsys.readouterr().out
    monkeypatch.setattr(essai, "essayer", lambda *_: 0)
    assert essai.main([*base, "--reflexion", "low"]) == 0
    assert "270 appels, 275 au plus" in capsys.readouterr().out


def test_ca16_ni_la_fiche_ni_la_consigne_ne_reprennent_le_document_des_jardiniers(etapes):
    mots = lambda t: re.findall(r"\w+", saison.unidecode(t).lower())  # noqa: E731
    suites = lambda t, n=4: {tuple(m[i:i + n]) for m in [mots(t)] for i in range(len(m) - n + 1)}  # noqa: E731
    envoye = suites(contrat.CONSIGNE) | suites(json.dumps(contrat.outil_noter(), ensure_ascii=False))
    document = (saison.RACINE / "docs/epic-24-un-seul-lecteur/REFORMULATIONS_A_ECRIRE.md").read_text(encoding="utf-8")
    lignes = [ligne for ligne in document.splitlines() if re.match(r"^\| \d+ \|", ligne)]
    assert lignes and not envoye & set().union(*(suites(x) for x in [*lignes, *(e.message for e in etapes)]))


def test_ca16_le_contrat_ne_lit_aucun_texte():
    source = inspect.getsource(contrat)
    assert not re.search(r"^\s*(import|from)\s+(?!__future__)", source, re.M)


def _ligne(n, passage, verdict, **k):
    return {"n": n, "modele": essai.LARGE, "passage": passage, "phrase": "secret", "type": "recolte", "verdict": verdict, "motifs": ["secret"],
            "notes": [], "en_plus": [], "natures": [], "provenances": [], "texte": "secret", "operations": [], "ms": 1000, **k}


def test_ca18_le_rapport_donne_les_passages_les_instables_et_les_natures():
    lignes = [_ligne(66, 1, lecture.JUSTE), _ligne(66, 2, lecture.FAUX, natures=[lecture.INVENTEE], provenances=["parcelle « secret »"]),
              _ligne(67, 1, lecture.JUSTE), _ligne(67, 2, lecture.PERDU, natures=[lecture.PERDUE])]
    texte = essai.rapport(lignes, {}, secret=True)
    assert "| 1 | 2 sur 2 (100 %) | 2 sur 2 (100 %) | aucun |" in texte and "| 2 | 0 sur 2 (0 %) | 0 sur 2 (0 %) | 67 |" in texte
    assert f"étape 66, mistral-large-4-0 : {lecture.JUSTE} puis {lecture.FAUX}" in texte
    assert "| donnée inventée | 1 | 66 |" in texte and "| donnée perdue ou mal rangée | 1 | 67 |" in texte
    assert all(f"| {n} |" in texte for n in ("mauvais geste", "question inutile"))
    assert "1 réponse(s), étapes 66" in texte and "85 %" in texte and "secret" not in texte
    assert "90 % de justes" in essai.rapport(lignes, {}, secret=False)
    assert "la stabilité n'est pas mesurée" in essai.rapport(lignes[:1], {}, secret=False)


def test_ca18_toute_reponse_fausse_a_une_nature(etapes):
    for e, _p, carnet, _m in lecture.situations(etapes):
        parfaite = lecture.fiche_parfaite(e, carnet)
        for nom, r in (essai.sabotages(parfaite) if parfaite else {}).items():
            c = lecture.corriger(e, essai.operations_de(r), r.texte, carnet)
            assert c.natures or c.verdict == lecture.QUESTION_A_RELIRE, (e.n, nom, c)


def test_ca18_une_provenance_douteuse_est_signalee_sans_changer_la_note(noter):
    op = {"type": "recolte", "date": DITE("2026-06-15"), "culture": "courgette", "poids": DITE(2, unite="kg"), "parcelle": DITE("Planche courges")}
    c = noter(67, op, phrase="2 kg aujourd'hui")
    assert c.verdict == lecture.JUSTE and c.provenances == ["parcelle « Planche courges » donnée comme dite"]
    assert noter(67, {**op, "parcelle": {"valeur": "Planche courges", "source": "deduite"}}, phrase="2 kg aujourd'hui").provenances == []


def test_les_reponses_sont_jouees_avec_leur_nature(etapes):
    vide = SimpleNamespace(texte="", appels=())
    assert essai.jouer(etapes, None, essai.LARGE, 1, lambda *_: vide, choix={67})[0]["natures"] == [lecture.PERDUE]
