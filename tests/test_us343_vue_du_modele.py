"""[US-343] La vue que le modèle lit d'une grosse lecture : tout y tient, rien d'utile n'y manque.

Défaut mesuré à la porte G2 (27/11/2026) : une pépinière de 6 lots faisait 16 304 caractères, coupée à 6 000 ;
le compagnon ne voyait ni le semis en cours ni le repiquage en retard.
"""
import json

from app.services.compagnon import compaction, fil


def _lot(numero, *, cloture=False):
    bruit = {"parcelle": "planche", "exposition": {"libelle": "x" * 300}, "rangs_libres": 3}
    return {
        "lot_id": f"semis-{numero}", "numero_lot": numero, "culture": "tomate", "variete": None,
        "date_semis": "2026-04-10", "graines_semees": 20, "stock_residuel_godet": 0, "cloture": cloture,
        "emplacement": {"nom": "serre", "type_pepiniere": "froide", "parcelle_id": 1},
        "echeances": {"repiquage": {"libelle": "Repiquage en retard de 9 j"}, "mise_en_terre": {},
                      "raisons": ["délai inconnu", "délai inconnu"]},
        "action_suggeree": {"code": "repiquer", "libelle": "Repiquer"},
        "ou_mettre": {"suggestions": [bruit] * 5},
    }


def _vue(nom, donnees):
    return json.loads(compaction.vue_du_modele(nom, json.dumps(donnees, ensure_ascii=False)))


def test_tous_les_lots_tiennent_sous_la_coupure_les_ouverts_en_tete():
    donnees = {"total_lots": 12, "lots": [_lot(n, cloture=n <= 4) for n in range(1, 13)]}
    texte = compaction.vue_du_modele("voir_pepiniere", json.dumps(donnees, ensure_ascii=False))

    assert fil.tronquer_resultat(texte) == texte
    lots = json.loads(texte)["lots"]
    assert [lot["numero_lot"] for lot in lots] == [5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3, 4]
    assert lots[0]["stock_residuel_godet"] == 0  # zéro est une réponse, pas un vide
    assert lots[0]["echeances"] == {"repiquage": "Repiquage en retard de 9 j"}
    assert lots[0]["raisons"] == ["délai inconnu"]
    assert lots[0]["parcelles_avec_rangs_libres"] == ["planche"] * 5
    assert "echeances" not in lots[-1]  # un lot clos n'a plus d'échéance


def test_le_plan_garde_les_cultures_et_les_numeros_de_rangs_libres():
    parcelle = {"nom": "principal", "actif": True, "geometrie": {"placee": False}, "cultures": [{"culture": "radis"}],
                "disposition": {"rangs": [{"numero": 1, "libre": False, "culture": "radis", "part": 1.0},
                                          {"numero": 2, "libre": True, "longueur_m": 7.0}]}}
    vue = _vue("voir_plan", {"parcelles": [parcelle, {"nom": "Nord", "actif": False}]})

    assert vue["parcelles"] == [{"nom": "principal", "cultures": [{"culture": "radis"}],
                                 "rangs_occupes": [{"numero": 1, "culture": "radis"}], "numeros_rangs_libres": [2]}]
    assert vue["parcelles_inactives"] == ["Nord"]


def test_que_faire_ne_repete_pas_la_matiere_brute():
    vue = _vue("que_faire_maintenant", {"gestes": [{"geste": "levée à confirmer"}], "aujourdhui": {"a": [1]}})
    assert vue == {"gestes": [{"geste": "levée à confirmer"}]}


def test_une_autre_lecture_un_refus_ou_un_message_passent_tels_quels():
    assert compaction.vue_du_modele("voir_stock", '{"a": null}') == '{"a": null}'
    assert compaction.vue_du_modele("voir_pepiniere", "Parcelle introuvable.") == "Parcelle introuvable."


def test_le_juge_lit_la_meme_chose_que_le_compagnon():
    from tools.jeu_evaluation import juge, trace

    brut = json.dumps({"lots": [_lot(n) for n in range(1, 7)]}, ensure_ascii=False)
    assert 6000 < len(brut) <= trace.LONGUEUR_RESULTAT_MAX  # la trace garde tout
    assert juge.LONGUEUR_RESULTAT_JUGE == fil.RESULTAT_MAX_CARACTERES
    assert juge.vue_du_modele is compaction.vue_du_modele
