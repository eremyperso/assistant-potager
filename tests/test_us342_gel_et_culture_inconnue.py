"""[US-342] Le gel annoncé est calculé par l'application, et le seul moyen de compléter une culture est dit."""
from app.services.capacites.lectures import TEXTE_COMPLETER_UNE_CULTURE, _gel_a_venir


def _jour(nom, temp_min):
    return {"jour": nom, "date": "2027-01-10", "temp_min": temp_min}


def test_gel_annonce_liste_les_jours_avec_leur_minimale():
    gel = _gel_a_venir({"temp_min": 4.0, "previsions_etendues": [_jour("mardi", -3.5), _jour("mercredi", 2.0),
                                                                 _jour("jeudi", 0.0)]})
    assert gel["annonce"] is True
    assert [j["jour"] for j in gel["jours"]] == ["mardi", "jeudi"]
    assert gel["texte"] == "Gel annoncé : mardi (-3,5 °C), jeudi (0 °C)."


def test_sans_minimale_negative_aucun_gel():
    gel = _gel_a_venir({"temp_min": 4.0, "previsions_etendues": [_jour("mardi", 1.0), _jour("mercredi", None)]})
    assert gel == {"annonce": False, "texte": "Aucun gel annoncé sur les 3 prochains jours."}


def test_le_gel_d_aujourd_hui_compte_et_l_horizon_est_borne():
    lointains = [_jour(f"j{i}", 5.0) for i in range(6)] + [_jour("trop loin", -8.0)]
    gel = _gel_a_venir({"temp_min": -1.0, "previsions_etendues": lointains})
    assert [j["jour"] for j in gel["jours"]] == ["aujourd'hui"]


def test_le_moyen_de_completer_une_culture_nomme_la_commande():
    assert "/calendrier" in TEXTE_COMPLETER_UNE_CULTURE


def test_le_stock_dit_la_nature_de_ce_qu_il_compte():
    from app.services.capacites.lectures import stock_en_clair

    lignes = stock_en_clair([
        {"culture": "navet", "variete": "Variété non précisée", "etat": "semis", "unite": "graines", "stock_actuel": 12},
        {"culture": "poireau", "variete": "d'hiver", "etat": "pep", "unite": "plants", "stock_actuel": 7},
        {"culture": "blette", "variete": None, "etat": "potager", "unite": "plants", "stock_actuel": 0},
    ])
    assert lignes == ["navet : 12 graines semées en pleine terre (ce ne sont plus des graines en réserve)",
                      "poireau d'hiver : 7 plants en pépinière"]


def test_la_pepiniere_en_bref_dit_aussi_ce_qui_n_est_pas_a_faire():
    from app.services.capacites.que_faire import pepiniere_en_bref

    assert pepiniere_en_bref({}) == "Pépinière : rien à repiquer, rien à endurcir."
    assert pepiniere_en_bref({"a_repiquer": {"lots": 2}}) == "Pépinière : 2 lot(s) à repiquer, rien à endurcir."


def test_le_stock_est_pret_a_montrer_sans_les_recoltes():
    from app.services.capacites.lectures import stock_a_afficher, stock_en_clair

    varietes = [{"culture": "blette", "variete": None, "etat": "potager", "unite": "plants", "stock_actuel": 4,
                 "rendement_total": 9.5, "unite_rendement": "kg"}]
    assert stock_a_afficher(stock_en_clair(varietes)) == "Ce que tu as en ce moment :\n- Blette : 4 plants au potager"
    assert stock_a_afficher([]).startswith("Rien en stock")
