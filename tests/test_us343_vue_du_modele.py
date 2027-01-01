"""[US-343] La vue que le modèle lit d'une grosse lecture : tout y tient, rien d'utile n'y manque.

Défaut mesuré à la porte G2 (27/11/2026) : une pépinière de 6 lots faisait 16 304 caractères, coupée à 6 000 ;
le compagnon ne voyait ni le semis en cours ni le repiquage en retard.
"""
import json

import pytest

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


def test_us342_une_recolte_sans_carte_ne_conseille_pas_sans_parcelle():
    """Sur récolte et perte, « sans_parcelle » n'est honoré que si la question l'offre : le conseiller boucle."""
    from app.services.compagnon import boucle

    resultat = boucle.ResultatOutil("Sur quelle parcelle ? A, B.", donnees={"proposition": None})
    for type_geste, conseille in (("récolte", False), ("perte", False), ("plantation", True)):
        note = boucle._dire_la_parcelle_retiree(resultat, "A", type_geste).contenu
        assert ("sans_parcelle=true" in note) is conseille


def test_us342_la_meteo_et_l_arrosage_tiennent_sous_la_coupure():
    """« J'arrose ? » ajoute la pluie passée et à venir : la vue du modèle ne doit pas être coupée."""
    jour = {"jour": "mercredi", "date": "2026-11-29", "wmo_code": 61, "emoji": "🌧️", "label": "Pluie faible",
            "temp_max": 12.4, "temp_min": 6.1, "precipitations": 7.9}
    meteo = {**jour, "conseil": "x" * 120, "previsions": [jour] * 3,
             "previsions_etendues": [{**jour, "horizon_jours": i} for i in range(1, 15)]}
    arrosage = {"a_dire": "x" * 200, "pluie_tombee": {"total_mm": 33.5}, "derniers_arrosages": [{"texte": "x" * 450}] * 5}
    texte = compaction.vue_du_modele(
        "voir_meteo", json.dumps({"arrosage": arrosage, "meteo": meteo}, ensure_ascii=False))

    assert fil.tronquer_resultat(texte) == texte
    vue = json.loads(texte)["meteo"]
    assert "previsions" not in vue and len(vue["previsions_etendues"]) == 14
    assert vue["precipitations"] == 7.9 and vue["previsions_etendues"][0]["precipitations"] == 7.9


@pytest.mark.parametrize("lot,attendu", [
    ({"graines_semees": 20, "nb_leves": None}, "non levé (aucune levée notée), pas repiqué"),
    ({"graines_semees": 20, "nb_leves": 15}, "levé (15), pas encore repiqué ; 5 non levé(s)"),
    ({"graines_semees": 30, "nb_leves": 20, "plants_obtenus": 5, "graines_soldees": 5, "graines_non_soldees": 25,
      "stock_residuel_godet": 5, "unite": "graines"},   # le lot 3 de cornichon de la relecture
     "repiqué en partie : 15 levé(s) pas encore repiqué(s), 10 non levé(s) ; 5 plant(s) mis en godet, 5 godet(s) "
     "encore en pépinière"),
    ({"graines_semees": 0, "nb_leves": None}, "quantité semée non notée, pas repiqué"),
    ({"graines_semees": 20, "plants_obtenus": 20, "stock_residuel_godet": 0}, "repiqué : 20 plant(s) mis en godet, "
     "plus aucun godet en pépinière"),
])
def test_us342_ou_en_est_un_lot(lot, attendu):
    from app.services.lots_pepiniere import ou_en_est

    assert ou_en_est(lot) == attendu


def test_us342_les_semis_en_pleine_terre_et_leur_levee(test_db):
    from datetime import date, datetime

    from app.services.context import TenantContext
    from app.services.lots_pepiniere import semis_en_pleine_terre
    from database.models import Evenement, Parcelle

    ctx = TenantContext(user_id=1, potager_id=1, role="owner")
    planche = Parcelle(nom="principal", nom_normalise="principal", potager_id=1)
    serre = Parcelle(nom="serre", nom_normalise="serre", potager_id=1, est_pepiniere=True)
    test_db.add_all([planche, serre])
    test_db.commit()

    def geste(type_action, culture, parcelle, jour, **champs):
        e = Evenement(type_action=type_action, culture=culture, parcelle_id=parcelle.id, potager_id=1,
                      date=datetime(2026, 10, jour), **champs)
        test_db.add(e)
        test_db.commit()
        return e

    geste("semis", "radis", planche, 1, quantite=8, unite="graines")
    haricot = geste("semis", "haricot", planche, 2, quantite=50, unite="graines")
    geste("levee", "haricot", planche, 12, origine_graines_id=haricot.id)
    geste("semis", "tomate", serre, 3, quantite=20, unite="graines")
    geste("semis", "carotte", planche, 4, quantite=100, unite="graines")
    geste("fin_culture", "carotte", planche, 20)

    lus = {s["culture"]: s["ou_en_est"] for s in semis_en_pleine_terre(test_db, ctx, date(2026, 11, 28))}
    assert lus == {"radis": "non levé (aucune levée notée)", "haricot": "levé le 2026-10-12"}


def test_us342_le_recapitulatif_des_semis_est_celui_du_porteur():
    from app.services.lots_pepiniere import recap_des_semis

    def lot(numero, culture, jour, semees, **autres):
        return {"numero_lot": numero, "culture": culture, "date_semis": jour, "graines_semees": semees,
                "unite": "graines", "plants_obtenus": 0, "nb_leves": None, "cloture": False, **autres}

    lots = [lot(3, "cornichon", "2026-04-15", 30, plants_obtenus=5, nb_leves=20, stock_residuel_godet=5,
                date_derniere_levee="2026-05-02"),
            lot(1, "courgette", "2026-03-30", 20, plants_obtenus=16, nb_leves=16, cloture=True),
            lot(8, "haricot", "2026-05-01", 0),
            lot(9, "courgette", "2026-11-05", 10, variete="jaune")]
    terre = [{"culture": c, "variete": None, "date_semis": j, "quantite": q, "unite": "graines",
              "parcelle": "principal", "ou_en_est": "non levé (aucune levée notée)", "levee_notee": False,
              "leves": None} for c, j, q in (("haricot", "2026-10-28", 50.0), ("radis", "2026-10-29", 8.0))]

    assert recap_des_semis(lots, terre).split("\n\n") == [
        "À repiquer (levés, pas encore en godet) :\n- Cornichon, lot 3, semis noté levé le 02/05 : 15",
        "Godets pas encore plantés :\n- Cornichon, lot 3, semis repiqué en godet, pas encore planté : 5",
        "Pas encore levés, en pépinière :\n- Courgette jaune, lot 9, semé le 05/11, pas encore noté levé : 10 graines\n"
        "- Cornichon, lot 3, semé le 15/04, pas encore noté levé : 10 graines",
        "En pleine terre (ne se repique pas) :\n"
        "- Radis (principal), semé le 29/10 : non levés encore\n"
        "- Haricot (principal), semé le 28/10 : non levés encore",
    ]


def test_us342_un_semis_en_pleine_terre_n_est_jamais_a_repiquer():
    from app.services.lots_pepiniere import recap_des_semis

    terre = [{"culture": "blette", "date_semis": "2026-09-02", "quantite": 12.0, "unite": "graines",
              "parcelle": "fond", "levee_notee": True, "leves": 9, "ou_en_est": "levé"}]

    texte = recap_des_semis([], terre)

    assert "Aucun semis levé à repiquer." in texte and "En pleine terre (ne se repique pas)" in texte


def test_us342_les_graines_aucun_stock_tenu_et_la_liste_proposee():
    from app.services.lots_pepiniere import reponse_sur_les_graines

    terre = [{"culture": "blette", "date_semis": "2026-09-02", "quantite": 12.0, "unite": "graines", "leves": None}]

    texte = reponse_sur_les_graines([], terre)

    assert "ne tient pas de stock de graines" in texte and "veux-tu que je te les liste ?" in texte


def test_us342_les_lots_oublies_sont_rappeles_ensemble():
    from app.services.lots_pepiniere import lots_a_mettre_a_jour, rappel_de_mise_a_jour

    def lot(numero, culture, jours, dormant=True, **autres):
        return {"numero_lot": numero, "culture": culture, "cloture": False, **autres, "echeances": {"dormance": {
            "est_dormant": dormant, "jours_sans_geste": jours, "dernier_geste": "2026-06-02", "seuil_jours": 60}}}

    lots = [lot(4, "poireau", 70), lot(2, "blette", 200), lot(5, "céleri", 3, dormant=False),
            lot(6, "fenouil", 90, cloture=True)]
    dormants = lots_a_mettre_a_jour(lots)

    assert [d["numero_lot"] for d in dormants] == [2, 4]
    texte = rappel_de_mise_a_jour(dormants)
    assert "- Blette, lot 2 (dernier geste le 02/06)\n- Poireau, lot 4" in texte and "Pépinière" in texte
    assert rappel_de_mise_a_jour([]) == ""
    assert "- et 2 autres" in rappel_de_mise_a_jour([lot(n, "navet", 80) for n in range(7)])
