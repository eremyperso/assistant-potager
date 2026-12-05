"""[Plan G2, 1.3 et 2.6] Une mesure porte le commit du code mesuré ; une note manquante la rend invalide.

Synthèse du 02/12/2026 (`docs/EPIC 20 - COMPAGNON CLIENT DES CAPACITES/RAPPORT_AUDIT.md`, §1.1 et §6 étape 0).
Aucun appel de modèle.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tools import evaluer_compagnon as lanceur
from tools.jeu_evaluation import campagne, etat_code, rapport


def _mesure(verdicts: list, *, juge: str = "juge-x", passages: int = 1) -> campagne.Mesure:
    """Un résultat par verdict ; `None` = passage non noté (quota, juge illisible, cas en erreur)."""
    resultats = []
    for i, verdict in enumerate(verdicts):
        notes = {"intention_gardee": True, "rien_d_invente": True, "ecriture_sure": True, "hors_sujet": 0}
        resultats.append(campagne.ResultatCas(
            cas=f"B0{i % 9 + 1}-F1", passage=i // 9 + 1, besoin=f"B0{i % 9 + 1}", notes=notes, verdict=verdict,
            tours=1, latences_ms=[1000], tokens_in_par_tour=[1000], tokens_cache_par_tour=[800]))
    return campagne.Mesure(moteur="boucle", modele="m", juge=juge, passages=passages, resultats=resultats,
                           jeu="jeu.json", date="2026-12-02T10:00:00")


OUI = {"utile": True, "aboutit": True}
NON = {"utile": False, "aboutit": False}


# ── 2.6 : une note manquante reste au dénominateur et invalide la mesure ─────
def test_une_note_manquante_reste_au_denominateur():
    c = rapport.resumer(_mesure([OUI, OUI, OUI, None])).criteres["utile"]
    assert c.valeur == pytest.approx(3 / 4)  # et non 3/3 comme avant le 02/12
    assert c.manquantes == 1 and c.cas_manquants == ["B04-F1"]


def test_une_mesure_avec_note_manquante_ne_conclut_pas():
    r = rapport.resumer(_mesure([OUI, OUI, OUI, OUI, None]))
    assert r.invalide and r.manquantes == 2  # utile et aboutit
    assert r.criteres["utile"].tient is None and r.criteres["aboutit"].tient is None


def test_un_verdict_illisible_compte_comme_manquant():
    illisible = {"utile": None, "aboutit": None, "illisible": True}
    r = rapport.resumer(_mesure([OUI, illisible]))
    assert r.criteres["utile"].manquantes == 1 and r.invalide


def test_une_note_partielle_compte_pour_le_seul_critere_absent():
    r = rapport.resumer(_mesure([OUI, {"utile": True, "aboutit": None}]))
    assert r.criteres["utile"].manquantes == 0 and r.criteres["aboutit"].manquantes == 1


def test_un_juge_prevu_sans_aucun_verdict_rend_la_mesure_invalide():
    r = rapport.resumer(_mesure([None, None], juge="juge-x"))
    assert r.criteres["utile"].manquantes == 2 and r.invalide


def test_une_mesure_sans_juge_n_est_pas_invalide():
    r = rapport.resumer(_mesure([None, None], juge=""))
    assert not r.invalide and r.criteres["utile"].valeur is None and r.criteres["utile"].tient is None


def test_une_mesure_complete_conclut_comme_avant():
    r = rapport.resumer(_mesure([OUI] * 4 + [NON]))
    assert not r.invalide and r.criteres["utile"].valeur == pytest.approx(0.8) and r.criteres["utile"].tient is True


def test_le_rapport_affiche_les_notes_manquantes_et_refuse_de_conclure():
    texte = rapport.rediger_rapport([_mesure([OUI, OUI, None])])
    assert "MESURE INVALIDE" in texte and "AUCUNE CONCLUSION" in texte
    assert "⚠️ 1 manquante(s)" in texte and "B03-F1" in texte
    assert "MESURE INVALIDE" not in rapport.rediger_rapport([_mesure([OUI, OUI])])


def test_une_comparaison_avec_une_mesure_invalide_ne_conclut_pas():
    avant, apres = _mesure([OUI, NON]), _mesure([OUI, None])
    comparaison = rapport.comparer(avant, apres)
    assert comparaison.invalide and comparaison.bloquee
    utile = next(l for l in comparaison.lignes if l.critere == "utile")
    assert utile.verdict.startswith("NON COMPARABLE")
    assert "Comparaison sans conclusion" in rapport.rediger_rapport([avant, apres], comparaison=comparaison)


def test_le_lanceur_rend_1_sur_une_mesure_invalide(capsys):
    assert lanceur._signaler_invalidite([_mesure([OUI, None])]) == 1
    assert "MESURE INVALIDE" in capsys.readouterr().err
    assert lanceur._signaler_invalidite([_mesure([OUI, OUI])]) == 0


def test_les_complements_informatifs_gardent_none_pour_sans_objet():
    assert rapport._taux([True, None, None]) == 1.0  # « sans objet » ne compte pas
    assert rapport._taux_note([True, None], attendue=True) == (0.5, 1)
    assert rapport._taux_note([None, None], attendue=False) == (None, 0)


# ── 1.3 : chaque mesure porte son commit ─────────────────────────────────────
def _depot(tmp_path: Path) -> Path:
    depot = tmp_path / "depot"
    depot.mkdir()
    for args in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        subprocess.run(["git", *args], cwd=depot, check=True)
    (depot / "a.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=depot, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=depot, check=True,
                   env={**__import__("os").environ, "GIT_COMMITTER_DATE": "2026-11-20T10:00:00",
                        "GIT_AUTHOR_DATE": "2026-11-20T10:00:00"})
    return depot


def test_l_etat_d_une_copie_propre_porte_le_commit(tmp_path):
    depot = _depot(tmp_path)
    etat = etat_code.ecrire_etat(tmp_path / "mesure", racine=depot)
    attendu = subprocess.run(["git", "rev-parse", "HEAD"], cwd=depot, capture_output=True, text=True).stdout.strip()
    assert etat["commit"] == attendu and etat["copie_propre"] is True and etat["estime"] is False
    assert etat_code.lire_etat(tmp_path / "mesure")["commit"] == attendu
    assert not (tmp_path / "mesure" / etat_code.FICHIER_DIFF).exists()


def test_une_copie_modifiee_garde_son_diff(tmp_path):
    depot = _depot(tmp_path)
    (depot / "a.py").write_text("x = 2\n", encoding="utf-8")
    etat = etat_code.ecrire_etat(tmp_path / "mesure", racine=depot)
    assert etat["copie_propre"] is False and etat["fichiers_modifies"] == ["a.py"]
    assert "+x = 2" in (tmp_path / "mesure" / etat_code.FICHIER_DIFF).read_text(encoding="utf-8")
    assert "non commité" in etat_code.resume_etat(etat)


def test_une_ancienne_mesure_recoit_un_commit_estime(tmp_path):
    depot = _depot(tmp_path)
    mesures = tmp_path / "rapports"
    ancienne = mesures / "M_20261121"
    ancienne.mkdir(parents=True)
    (ancienne / "resultats_boucle.json").write_text(json.dumps({"moteur": "boucle", "date": "2026-11-21T09:00:00"}),
                                                    encoding="utf-8")
    trop_tot = mesures / "M_20261101"
    trop_tot.mkdir()
    (trop_tot / "resultats_boucle.json").write_text(json.dumps({"moteur": "boucle", "date": "2026-11-01T09:00:00"}),
                                                    encoding="utf-8")
    faits = dict(etat_code.etiqueter_anciennes(mesures, racine=depot))
    assert faits["M_20261121"]["estime"] is True and faits["M_20261121"]["commit"]
    assert faits["M_20261101"]["commit"] is None  # aucun commit avant cette date
    assert "estimé" in etat_code.resume_etat(etat_code.lire_etat(ancienne))
    # un état déjà posé n'est jamais remplacé
    assert etat_code.etiqueter_anciennes(mesures, racine=depot) == []


def test_le_commit_suit_la_mesure_et_figure_au_rapport(tmp_path):
    m = _mesure([OUI])
    m.code = {"commit": "a" * 40, "commit_court": "aaaaaaa", "branche": "b", "copie_propre": True, "estime": False}
    relue = campagne.Mesure.lire(m.ecrire(tmp_path / "resultats_boucle.json"))
    assert relue.code["commit_court"] == "aaaaaaa"
    assert "code : `aaaaaaa` (b)" in rapport.rediger_rapport([relue])
    # une mesure écrite avant le 02/12 se relit toujours, sans commit
    d = m.a_dict()
    d.pop("code")
    assert "commit inconnu" in rapport.rediger_rapport([campagne.Mesure.depuis_dict(d)])
