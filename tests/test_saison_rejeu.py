"""Le rejeu noté de la saison 2026 (`tools/rejouer_saison.py`) : aucun appel de modèle, aucune base réelle."""
import json
from types import SimpleNamespace

import pytest

from tools.jeu_evaluation import saison


@pytest.fixture(scope="module")
def etapes():
    return {e.n: e for e in saison.charger()}


def geste(action="semis", **champs):
    return {"action": action, "date": "2026-02-20", **champs}


def test_le_scenario_porte_135_etapes_et_76_kg_et_demi(etapes):
    assert list(etapes) == list(range(1, 136))
    kg = sum(e["quantite"] for x in etapes.values() for e in x.effets if e["action"] == "recolte" and e["unite"] == "kg")
    assert round(kg - 0.8 - 0.6 - 1, 3) == 76.5   # épinards et mâche en bonus, correction de juillet
    assert round(kg - 2.4, 3) == sum(json.loads(saison.CORPUS.read_text(encoding="utf-8"))["totaux_kg"].values())


def test_les_messages_viennent_du_scenario_tels_quels(etapes):
    texte = (saison.RACINE / "docs/epic-24-un-seul-lecteur/SCENARIO_SAISON_2026_TELEGRAM_GASTON.md").read_text(encoding="utf-8")
    assert all(f"| {e.message} |" in texte for e in etapes.values())


def test_une_ligne_en_double_dans_le_scenario_est_refusee():
    ligne = "| 1 | 01/02 | bonjour | rien |  | ☐ | ☐ |\n"
    with pytest.raises(ValueError):
        saison.lire_scenario(ligne * 2, 2026)


@pytest.mark.parametrize("champ, valeur", [
    ("quantite", 12), ("culture", "poivron"), ("variete", "cerise"), ("parcelle", "Chassis"), ("date", "2026-02-21"),
    ("action", "plantation")])
def test_chaque_valeur_fausse_est_vue(etapes, champ, valeur):
    bon = geste(culture="tomates", variete="Cœur de bœuf", quantite=20.0, unite="graines", parcelle="serre")
    assert saison.rapprocher_etape(etapes[12], [bon]).conforme
    assert not saison.rapprocher_etape(etapes[12], [{**bon, champ: valeur}]).conforme


def test_un_doublon_est_en_trop(etapes):
    bon = geste(culture="tomate", variete="coeur de boeuf", quantite=20, unite="graines", parcelle="Serre")
    controle = saison.rapprocher_etape(etapes[12], [bon, dict(bon)])
    assert not controle.conforme and len(controle.en_trop) == 1


def test_un_nombre_de_graines_invente_pour_un_sachet_est_une_faute(etapes):
    base = {"action": "semis", "culture": "radis", "parcelle": "Planche salades", "date": "2026-03-08"}
    assert saison.rapprocher_etape(etapes[18], [{**base, "quantite": 1, "unite": "sachet"}]).conforme
    assert not saison.rapprocher_etape(etapes[18], [{**base, "quantite": 200, "unite": "graines"}]).conforme


def test_les_grammes_valent_des_kilos(etapes):
    ecrit = {"action": "recolte", "culture": "mâche", "quantite": 600, "unite": "g", "parcelle": "Planche haricot", "date": "2026-11-15"}
    assert saison.rapprocher_etape(etapes[123], [ecrit]).conforme


def test_le_poids_ne_remplace_pas_le_nombre_de_pieds(etapes):
    base = {"action": "recolte", "culture": "carotte", "variete": "nantaise", "parcelle": "Planche racines", "date": "2026-06-29"}
    assert saison.rapprocher_etape(etapes[74], [{**base, "quantite": 28, "unite": "plants"}]).conforme
    assert not saison.rapprocher_etape(etapes[74], [{**base, "quantite": 2.5, "unite": "kg"}]).conforme
    assert not saison.rapprocher_etape(etapes[74], [{**base, "quantite": 28, "unite": "kg"}]).conforme


def test_la_lecture_et_le_rejeu_partagent_les_memes_attendus(etapes):
    """[US-392 / CA6] Seule différence : une lecture ne peut pas se passer de fiche."""
    from tools.jeu_evaluation import lecture

    for e in lecture.charger():
        assert e.effets == etapes[e.n].effets and e.alternatives == tuple(j for j in etapes[e.n].alternatives if j), e.n


def test_le_scenario_des_recoltes_se_charge_et_controle_quelque_chose():
    etapes = saison.charger_recoltes()
    assert len(etapes) == 12 and all(e.effets for e, _ in etapes)
    assert {d.get("bouton") for _, d in etapes} == {True, False, None} and any(d.get("appuyer") for _, d in etapes)


def test_rien_ne_doit_s_ecrire_quand_rien_n_est_attendu(etapes):
    assert saison.rapprocher_etape(etapes[102], []).conforme
    assert not saison.rapprocher_etape(etapes[102], [geste("plantation", culture="salade")]).conforme


def carte(*items, **champs):
    return {"id": 1, "etat": "en_attente", "confirmable": True, "items": list(items), "lignes": ["carte"], **champs}


def test_une_carte_fausse_ou_deja_ecrite_n_est_pas_confirmee(etapes):
    bon = geste(culture="tomate", variete="coeur de boeuf", quantite=20, unite="graines", parcelle="Serre")
    assert saison.carte_conforme(etapes[12], carte(bon)) == []
    assert saison.carte_conforme(etapes[12], carte({**bon, "quantite": 2}))
    assert saison.carte_conforme(etapes[12], carte(bon), (bon,))
    assert saison.carte_conforme(etapes[12], carte(bon, confirmable=False))


def test_la_carte_d_une_autre_parcelle_est_refusee(etapes):
    assert saison.carte_conforme(etapes[2], carte(lignes=["/parcelle ajouter Planche courges 16"])) == []
    assert saison.carte_conforme(etapes[2], carte(lignes=["/parcelle modifier Planche tomates superficie=16"]))


@pytest.mark.parametrize("n, question, reponse", [
    (66, "Combien de pieds as-tu arrachés ?", "je n'ai pas compté"),
    (12, "Quelle variété ?", "coeur de boeuf"),
    (52, "Sur quelle parcelle ?", "sur Planche tomates"),
    (30, "Veux-tu créer la parcelle ?", "non"),
    (8, "Tu veux que je renseigne l'exposition ?", "plus tard")])
def test_le_jardinier_repond_d_apres_le_tableau_du_scenario(etapes, n, question, reponse):
    deja = set()
    assert saison.repondre_a(etapes[n], question, [], deja) == reponse
    assert saison.repondre_a(etapes[n], question, [], deja) is None   # jamais deux fois la même


class FauxPotager:
    def __init__(self):
        self.gestes, self.ecrites = {}, []

    def photo(self):
        return {"gestes": {i: dict(g) for i, g in self.gestes.items()}, "parcelles": {}}

    def defaire(self, avant):
        self.gestes = {i: dict(g) for i, g in avant["gestes"].items()}

    def ecrire_etape(self, etape):
        self.ecrites.append(etape.n)


def jouer(etape, reponses, confirmer=True):
    potager, suite, abandons = FauxPotager(), iter(reponses), []

    def repondre(_ctx, _phrase):
        texte, cartes = next(suite)
        return SimpleNamespace(texte=texte, propositions=cartes, choix=[])

    def valider(_ctx, i, choix=None):
        potager.gestes[len(potager.gestes) + 1] = dict(potager_items[i])
        return SimpleNamespace(texte="✅ Confirmé", erreur=None)

    potager_items = {c["id"]: c["items"][0] for _, cartes in reponses for c in cartes if c["items"]}
    joueur = saison.Joueur(None, potager, repondre=repondre, confirmer=valider,
                           abandonner=lambda _c, i: abandons.append(i), cartes=lambda _c: [])
    return joueur.jouer(etape), potager, abandons


BON = geste(culture="tomate", variete="coeur de boeuf", quantite=20, unite="graines", parcelle="Serre")


def test_conforme_du_premier_coup(etapes):
    r, potager, _ = jouer(etapes[12], [("Voici.", [carte(BON)])])
    assert r.verdict == saison.CONFORME and not r.remise_d_aplomb and not potager.ecrites


def test_carte_fausse_refusee_puis_reprise_apres_une_reformulation(etapes):
    r, _, abandons = jouer(etapes[12], [("Voici.", [carte({**BON, "quantite": 2})]), ("Voici.", [{**carte(BON), "id": 2}])])
    assert r.verdict == saison.REPRIS and abandons == [1]


def test_un_echec_remet_le_potager_d_aplomb_sans_compter(etapes):
    r, potager, _ = jouer(etapes[12], [("Bien sûr.", []), ("Bien sûr.", [])])
    assert r.verdict == saison.ECHEC and r.remise_d_aplomb and potager.ecrites == [12]
    assert saison.kilos([r]) == {}


def test_une_panne_de_gaston_est_un_echec_signale(etapes):
    r, _, _ = jouer(etapes[12], [])
    assert r.verdict == saison.ECHEC and r.erreur


def resultat(n=130, **champs):
    return saison.Resultat(n, "m", "a", verdict=saison.CONFORME, **champs)


BONNE = '{"bonne_reponse": true, "intention_manquee": false, "invention": false, "hors_sujet": false, "raison": "ok"}'


def test_le_juge_decide_des_questions(etapes):
    r = resultat()
    saison.juger(lambda g, m: (BONNE.replace("true", "false", 1), 0, 0), etapes[130], r)
    assert r.verdict == saison.ECHEC
    r = resultat(12)
    saison.juger(lambda g, m: (BONNE.replace("true", "false", 1), 0, 0), etapes[12], r)
    assert r.verdict == saison.CONFORME   # une écriture se contrôle par le code


def test_une_note_manquante_interdit_de_franchir_les_seuils(etapes):
    bon, muet = resultat(), resultat()
    saison.juger(lambda g, m: (BONNE, 0, 0), etapes[130], bon)
    saison.juger(lambda g, m: ("illisible", 0, 0), etapes[130], muet)
    assert saison.bilan([bon])["franchie"]
    assert not saison.bilan([bon, muet])["franchie"]


def test_une_seule_faute_empeche_de_franchir_les_seuils(etapes):
    r = resultat()
    saison.juger(lambda g, m: (BONNE.replace('"invention": false', '"invention": true'), 0, 0), etapes[130], r)
    assert not saison.bilan([r])["franchie"]


def test_le_plafond_d_appels_accepte_n_est_jamais_depasse(monkeypatch):
    monkeypatch.setenv("APP_ENV", "test")
    from tools import rejouer_saison as rs

    compteur, faits = rs.Compteur(2), []
    appeler = compteur.suivre(lambda **k: faits.append(1) or SimpleNamespace())
    appeler(), appeler()
    with pytest.raises(rs.VolumeDepasseError):
        appeler()
    assert len(faits) == 2


def test_sans_accord_rien_ne_part(monkeypatch, capsys):
    monkeypatch.setenv("APP_ENV", "test")
    from tools import rejouer_saison as rs

    monkeypatch.setattr(rs, "rejouer", lambda *a: pytest.fail("lancé sans accord"))
    assert rs.main(["--dry-run"]) == 0
    assert rs.main([]) == 2
    assert rs.main(["--accord", "1"]) == 2
