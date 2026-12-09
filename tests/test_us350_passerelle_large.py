"""[US-350] Mistral Large : glouton avec `top_p=1`, contenu rendu en liste."""
from llm import passerelle as p


def _requete(modele: str, temperature: float = 0.0) -> dict:
    return p._preparer_requete({"model": modele, "temperature": temperature, "messages": []}, modele)


def test_large_en_glouton_envoie_top_p():
    for modele in ("mistral/mistral-large-2512", "mistral/mistral-large-4-0"):
        assert _requete(modele)["top_p"] == 1


def test_les_autres_appels_sont_inchanges():
    assert "top_p" not in _requete("mistral/mistral-small-2603")
    assert "top_p" not in _requete("mistral/ministral-3b-2512")
    assert "top_p" not in _requete("openai/gpt-oss-120b")
    assert "top_p" not in _requete("mistral/mistral-large-4-0", temperature=0.4)


def test_contenu_en_liste_ramene_au_texte_sans_le_raisonnement():
    contenu = [
        {"type": "thinking", "thinking": [{"type": "text", "text": "je réfléchis"}]},
        {"type": "text", "text": "Arrose ce soir, "},
        {"type": "text", "text": "au pied."},
    ]
    assert p._texte_du_contenu(contenu) == "Arrose ce soir, au pied."


def test_contenu_en_chaine_ou_absent():
    assert p._texte_du_contenu("  bonjour ") == "bonjour"
    assert p._texte_du_contenu(None) == ""
