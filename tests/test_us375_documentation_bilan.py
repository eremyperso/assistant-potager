"""[US-375] Documentation du bilan de saison : guide, aide, fiches et questions de mesure."""
import re
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
GUIDES = [RACINE / "docs/MANUEL/guide assistant.md", RACINE / "data/connaissance/guide user/guide assistant.md"]
FICHES = sorted((RACINE / "data/connaissance/doc_app").glob("*.md"))
NOUVELLES = ("où voir ce que j'ai récolté cette année ?", "que veut dire à clore ?")


def _lire(chemin: Path) -> str:
    return chemin.read_text(encoding="utf-8")


@pytest.mark.parametrize("guide", GUIDES, ids=("manuel", "corpus"))
def test_us375_ca1_chapitre_bilan_sous_la_limite_telegram(guide):
    texte = _lire(guide)
    chapitre = texte[texte.index("## 15 bis. Le bilan de saison"):texte.index("\n## 16. ")]
    for mot in ("La vue Saison", "La carte bilan", "Comparer les saisons", "Clore les cultures"):
        assert mot in chapitre
    assert all(len(s) < 4096 for s in re.split(r"(?m)^(?=#{2,3} )", chapitre))


def test_us375_ca2_ca3_plus_aucune_mention_de_l_ecran_stocks():
    for chemin in FICHES:
        if chemin.name != "README.md":
            assert not re.search(r"\bStocks\b", _lire(chemin)), chemin.name
    aide = _lire(RACINE / "frontend/src/lib/aideDesVues.js")
    assert "saison: {" in aide
    assert "stocks: {" not in aide and "écran Stocks" not in aide


def test_us375_ca4_questions_ajoutees_et_hors_du_jeu_d_evaluation():
    mesure = _lire(RACINE / "tests/corpus/us099_questions_fonctionnement.csv")
    jeu = _lire(RACINE / "tests/corpus/jeu_evaluation_compagnon.json").lower()
    for question in NOUVELLES:
        assert question in mesure
        assert question.rstrip(" ?") not in jeu
