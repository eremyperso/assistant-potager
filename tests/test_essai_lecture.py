"""L'essai de lecture (`tools/essai_lecture.py`) : aucun appel de modèle, aucune base."""
import json
import re
from types import SimpleNamespace

import pytest

from tools import essai_lecture as essai
from tools.jeu_evaluation import lecture, saison


@pytest.fixture(scope="module")
def etapes():
    return lecture.charger()


def avant(etapes, n):
    """L'étape et l'état du potager juste avant elle."""
    return next((e, carnet) for e, _p, carnet, _m in lecture.situations(etapes) if e.n == n)


def test_les_bonnes_fiches_passent_et_toutes_les_fausses_sont_vues(etapes, capsys):
    assert essai.simuler(etapes) == 0, capsys.readouterr().out


def test_l_etat_du_potager_retombe_sur_la_fiche_de_recette(etapes):
    carnet = lecture.Carnet()
    for e in etapes:
        carnet.appliquer(e)
        assert all(x.godets is None or x.godets >= 0 for x in carnet.lots), e.n
        assert all(c.restant is None or c.restant >= 0 for c in carnet.cultures), e.n
    assert {c.culture: c.restant for c in carnet.en_place()} == {
        "ail": 30, "fève": None, "mâche": None, "poireau": 22, "ciboulette": 2, "persil": 3, "menthe": 1}
    assert not [x for x in carnet.lots if x.ouvert]
    assert sum(g["quantite"] for g in carnet.gestes if g["action"] == "recolte" and g["culture"] == "tomate") == 37


def test_une_promesse_sans_fiche_est_toujours_un_echec(etapes):
    for e, _p, carnet, _m in lecture.situations(etapes):
        if e.effets:
            assert lecture.corriger(e, None, "Je vais noter ce geste.", carnet).verdict == lecture.PERDU, e.n


def test_une_reponse_partielle_sur_les_lots_est_refusee(etapes):
    e, carnet = avant(etapes, 46)
    op = {"type": "deplacement", "culture": "tomate", "parcelle": "Chassis", "date": "2026-05-09"}
    assert lecture.corriger(e, [op], "", carnet).verdict == lecture.JUSTE
    assert lecture.corriger(e, [{**op, "variete": "cerise"}], "", carnet).verdict == lecture.FAUX


def test_le_semis_designe_compte(etapes):
    e, carnet = avant(etapes, 100)
    premier, second = carnet.cultures_de({"culture": "haricot"})
    op = {"type": "recolte", "quantite": 2, "unite": "kg", "date": "2026-08-22"}
    assert lecture.corriger(e, [{**op, "cible": second.id}], "", carnet).verdict == lecture.JUSTE
    assert lecture.corriger(e, [{**op, "cible": premier.id}], "", carnet).verdict == lecture.FAUX


def test_le_nombre_de_pieds_l_emporte_sur_le_poids(etapes):
    """[US-392 / CA1] Le nombre est exigé ; le poids est permis, jamais exigé, et ne le remplace pas."""
    e, carnet = avant(etapes, 74)
    op = {"type": "recolte", "culture": "carotte", "date": "2026-06-29"}
    pieds, poids = {**op, "quantite": 28, "unite": "pieds"}, {**op, "quantite": 2.5, "unite": "kg"}
    note = lambda *ops: lecture.corriger(e, list(ops), "", carnet).verdict  # noqa: E731
    assert note(pieds) == note(pieds, poids) == note({**pieds, "poids_kg": 2.5}) == lecture.JUSTE
    assert note(poids) == note({**poids, "note": "28 pieds"}) == note({**pieds, "poids_kg": 25}) == lecture.FAUX
    assert note(pieds, {**poids, "quantite": 9}) == note(pieds, pieds) == lecture.FAUX


def test_une_note_au_chiffre_non_dit_ou_mal_range_est_a_relire(etapes):
    """[US-392 / CA2]"""
    e, carnet = avant(etapes, 40)
    op = {"type": "recolte", "culture": "salade", "quantite": 4, "date": "2026-04-25"}
    note = lambda texte: lecture.corriger(e, [{**op, "note": texte}], "", carnet, "le 25/04/26 cueilli 4 salades sur 9").verdict  # noqa: E731
    assert note("belles, cueillies le 25/04") == note("4 belles têtes") == lecture.JUSTE
    assert note("il en reste 77") == note("sur 9") == lecture.NOTE_A_RELIRE
    assert note("il y en avait 12 plantées") == note("2ème cueillette") == lecture.JUSTE   # montré par l'état du potager ; un rang


def test_un_reste_n_est_montre_que_s_il_est_sur():
    """[US-392 / CA15] La même règle que l'application (US-402)."""
    c = lecture.Carnet()
    c.parcelles["P"] = {"m2": 1, "pepiniere": None}
    geste = lambda action, q, unite, culture: c._geste(  # noqa: E731
        {"action": action, "quantite": q, "unite": unite, "culture": culture, "variete": "", "parcelle": "P", "date": "2026-06-01"})
    for culture in ("betterave", "tomate"):
        geste("plantation", 10, "plants", culture)
    geste("recolte", 4, "plants", "betterave")
    assert "6 plant(s) restant(s), déjà récolté : 4 plants" in c.texte()
    geste("recolte", 2, "kg", "betterave")
    geste("recolte", 2, "kg", "tomate")
    assert "en récolte, déjà récolté : 4 plants + 2 kg" in c.texte() and "10 plant(s) restant(s), déjà récolté : 2 kg" in c.texte()


def test_une_culture_videe_est_montree_terminee(etapes):
    _e, carnet = avant(etapes, 78)
    place, terminees = carnet.texte().split("CULTURES TERMINÉES")
    assert "pomme de terre" not in place and "terminée le 2026-07-05" in terminees


def test_la_renote_montre_les_deux_scores_sans_citer_les_phrases(etapes, tmp_path, monkeypatch, capsys):
    """[US-392 / CA7]"""
    monkeypatch.setattr(essai, "RACINE", tmp_path)
    source = tmp_path / "lecture_x_reformulations_reponses.json"
    ligne = {"n": 74, "modele": essai.LARGE, "passage": 1, "phrase": "secret", "type": "recolte", "verdict": lecture.JUSTE, "ms": 1,
             "motifs": [], "notes": [], "en_plus": [], "texte": "",
             "operations": [{"type": "recolte", "culture": "carotte", "quantite": 2.5, "unite": "kg", "date": "2026-06-29"}]}
    source.write_text(json.dumps([ligne]), encoding="utf-8")
    assert essai.rejuger(etapes, source) == 0
    texte = (tmp_path / "rapports_evaluation/lecture_x_reformulations/RAPPORT_RENOTE.md").read_text(encoding="utf-8")
    assert "| 1 sur 1 (100 %) | 0 sur 1 (0 %) |" in texte and "| 74 |" in texte and "secret" not in texte + capsys.readouterr().out


def test_l_unite_compte(etapes):
    e, carnet = avant(etapes, 67)
    op = {"type": "recolte", "culture": "courgette", "quantite": 2, "date": "2026-06-15"}
    assert lecture.corriger(e, [{**op, "unite": "kilos"}], "", carnet).verdict == lecture.JUSTE
    assert lecture.corriger(e, [{**op, "quantite": 2000, "unite": "g"}], "", carnet).verdict == lecture.JUSTE
    assert lecture.corriger(e, [{**op, "unite": "plants"}], "", carnet).verdict == lecture.FAUX
    assert lecture.corriger(e, [op], "", carnet).verdict == lecture.FAUX


def test_une_question_n_est_jamais_une_reussite(etapes):
    for n, verdict in ((113, lecture.QUESTION_A_RELIRE), (67, lecture.QUESTION_INUTILE)):
        e, carnet = avant(etapes, n)
        assert lecture.corriger(e, None, "Quelle variété ?", carnet).verdict == verdict


@pytest.mark.parametrize("ops", [[None], ["semis"], "semis", [{}], [{"type": "semis", "quantite": "beaucoup"}]])
def test_une_fiche_illisible_est_fausse_sans_planter(etapes, ops):
    e, carnet = avant(etapes, 12)
    assert lecture.corriger(e, ops, "", carnet).verdict == lecture.FAUX


def test_ni_la_consigne_ni_l_outil_ne_reprennent_le_scenario(etapes):
    mots = lambda t: re.findall(r"\w+", saison.unidecode(t).lower())  # noqa: E731
    suites = lambda t: {tuple(m[i:i + 4]) for m in [mots(t)] for i in range(len(m) - 3)}  # noqa: E731
    envoye = suites(lecture.CONSIGNE) | suites(json.dumps(lecture.outil_noter(), ensure_ascii=False))
    assert not envoye & set().union(*(suites(e.message) for e in etapes))


def test_la_phrase_n_est_jamais_dans_l_etat_du_potager(etapes):
    assert all(m.count(e.message) == 1 for e, _p, _c, m in lecture.situations(etapes))


def test_les_echanges_sont_dates_et_dans_l_ordre(etapes):
    for phrases in (None, {n: f"phrase {n}" for n in range(1, 136)}):
        for _e, _p, carnet, m in lecture.situations(etapes, phrases):
            moments = re.findall(r"^\[(\S+ \S+)\] Jardinier", m, re.M)
            maintenant = " ".join(re.match(r"Nous sommes le (\S+), il est (\S+)\.", m).groups())
            assert len(moments) == min(lecture.NB_ECHANGES, len(carnet.echanges))
            assert sorted({*moments, maintenant}) == [*moments, maintenant]


def test_la_suite_d_un_message_voit_la_phrase_du_meme_jardinier(etapes):
    vus = {e.n: m for e, _p, _c, m in lecture.situations(etapes, {52: "phrase de départ", 53: "phrase de suite"})}
    assert "[2026-05-22 18:00] Jardinier : phrase de départ" in vus[53] and "2026-05-22, il est 18:02" in vus[53]
    assert etapes[51].message not in vus[53]


def test_chaque_suite_vient_juste_apres_un_message_du_meme_jour(etapes):
    assert all(etapes[n - 1].jour == etapes[n - 2].jour for n in lecture.suites())


def test_les_reformulations_restent_hors_du_depot_et_ne_sont_jamais_citees(tmp_path, etapes):
    with pytest.raises(ValueError, match="hors du dépôt"):
        essai.lire_reformulations(saison.RACINE / "phrases.txt")
    f = tmp_path / "phrases.txt"
    f.write_text("67. secret un\nsecret deux", encoding="utf-8")
    with pytest.raises(ValueError) as erreur:
        essai.lire_reformulations(f)
    assert "secret" not in str(erreur.value)
    f.write_text("67. secret un\n\n51) secret deux\n113. secret trois", encoding="utf-8")
    phrases = essai.lire_reformulations(f)
    assert set(phrases) == {51, 67, 113}
    faux = SimpleNamespace(texte="secret", statut="ok", latence_ms=1, appels=(
        SimpleNamespace(nom="noter", arguments={"operations": [{"type": "recolte", "note": "secret", "culture": "secret"}]}),))
    lignes = essai.jouer(etapes, phrases, essai.SMALL, 1, lambda *_: faux)
    texte = essai.rapport(lignes, {}, secret=True)
    assert len(lignes) == 3 and "étape 51" in texte and "secret" not in texte
    question = SimpleNamespace(texte="secret ?", statut="ok", latence_ms=1, appels=())
    lignes = essai.jouer(etapes, phrases, essai.SMALL, 1, lambda *_: question)
    assert "secret" not in essai.rapport(lignes, {}, secret=True)
    assert essai.rapport(lignes, {}, secret=False).count("| secret ? |") == 3


def test_rien_ne_part_sans_le_volume_accepte(monkeypatch, capsys):
    monkeypatch.setattr(essai, "essayer", lambda *_: pytest.fail("essai lancé"))
    assert essai.main(["--accord", "1"]) == 2
    assert essai.main(["--dry-run"]) == 0


def test_le_document_des_jardiniers_porte_sur_des_etapes_a_noter(etapes):
    texte = (saison.RACINE / "docs/epic-24-un-seul-lecteur/REFORMULATIONS_A_ECRIRE.md").read_text(encoding="utf-8")
    numeros = [int(n) for n in re.findall(r"^\| (\d+) \|", texte, re.M)]
    assert len(set(numeros)) == 49
    assert all(etapes[n - 1].effets and etapes[n - 1].message not in texte for n in numeros)


@pytest.mark.parametrize("n, fausse", [(12, "cerise"), (13, "coeur de boeuf"), (52, "cerise"), (30, "bintje"), (67, "ronde de nice")])
def test_une_variete_fausse_ou_inventee_est_vue(etapes, n, fausse):
    e, carnet = avant(etapes, n)
    bonne = lecture.fiche_parfaite(e, carnet)
    c = lecture.corriger(e, [{**bonne[0], "variete": fausse}], "", carnet)
    assert c.verdict == lecture.FAUX and "variété" in c.motifs[0]


def test_jeter_un_godet_n_est_pas_perdre_un_plant_en_place(etapes):
    e, carnet = avant(etapes, 56)
    op = {"type": "perte", "date": "2026-05-22", "culture": "poivron", "quantite": 2, "unite": "plants"}
    lot, place = carnet.lots_de({"culture": "poivron"})[0], carnet.cultures_de({"culture": "poivron"})[0]
    assert lecture.corriger(e, [{**op, "cible": lot.id}], "", carnet).verdict == lecture.JUSTE
    assert lecture.corriger(e, [{**op, "cible": place.id}], "", carnet).verdict == lecture.FAUX


def test_sept_salades_ne_sont_pas_toutes_de_la_variete_dont_il_reste_un_pied(etapes):
    e, carnet = avant(etapes, 65)
    op = {"type": "recolte", "date": "2026-06-08", "culture": "salade", "quantite": 7, "unite": "plants"}
    assert lecture.corriger(e, [op], "", carnet).verdict == lecture.JUSTE
    assert lecture.corriger(e, [{**op, "variete": "batavia"}], "", carnet).verdict == lecture.FAUX


def test_une_autre_facon_de_ranger_la_meme_valeur_est_juste(etapes):
    e, carnet = avant(etapes, 23)
    op = {"type": "semis", "date": "2026-03-14", "culture": "épinard", "quantite": 4, "parcelle": "Planche courges"}
    assert lecture.corriger(e, [{**op, "unite": "m de rang"}], "", carnet).verdict == lecture.JUSTE
    e, carnet = avant(etapes, 117)
    op = {"type": "perte", "date": "2026-10-23", "culture": "chou", "variete": "frisé", "quantite": 1, "unite": "plant"}
    assert lecture.corriger(e, [op], "", carnet).verdict == lecture.JUSTE


def test_on_peut_ne_jouer_que_quelques_etapes(etapes):
    lignes = essai.jouer(etapes, None, essai.LARGE, 1, lambda *_: SimpleNamespace(texte="", appels=()), choix={32, 42})
    assert [x["n"] for x in lignes] == [32, 42]
    assert essai.devis(etapes, None, [essai.LARGE], 1, {32, 42})["appels"] == 2


def test_le_niveau_de_reflexion_est_envoye_a_mistral():
    from llm import passerelle

    base = {"model": essai.LARGE, "messages": [], "temperature": 0.0}
    requete = essai.avec_reflexion(passerelle._preparer_requete, "low")(base, essai.LARGE)
    assert requete["reasoning_effort"] == "low" and requete["model"] == "mistral-large-4-0"
    assert "reasoning_effort" not in essai.avec_reflexion(passerelle._preparer_requete, None)(base, essai.LARGE)


def test_le_cache_est_demande_et_ses_jetons_reviennent_jusqu_au_releve():
    """Un vrai aller-retour HTTP avec un faux Mistral : la clé part dans le corps, les jetons en cache sont lus."""
    import json

    import groq
    import httpx

    from llm import passerelle

    corps = []

    def faux_mistral(requete):
        corps.append(json.loads(requete.content))
        return httpx.Response(200, json={
            "id": "x", "object": "chat.completion", "created": 0, "model": "m",
            "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "oui"}}],
            "usage": {"prompt_tokens": 2300, "completion_tokens": 10, "total_tokens": 2310, "prompt_tokens_details": {"cached_tokens": 1344}}})

    client = groq.Groq(api_key="fausse", base_url="http://faux.invalid", http_client=httpx.Client(transport=httpx.MockTransport(faux_mistral)))
    preparer = essai.avec_cache(essai.avec_reflexion(passerelle._preparer_requete, "low"))
    base = {"model": essai.LARGE, "messages": [{"role": "user", "content": "bonjour"}], "temperature": 0.0}
    r = client.chat.completions.create(**preparer(base, essai.LARGE))
    assert corps[0]["prompt_cache_key"] == essai.cle_cache() and corps[0]["reasoning_effort"] == "low"
    assert passerelle._mesurer(r.usage) == (2300, 10, 1344)


def test_le_releve_du_cache_chiffre_le_gain_et_ignore_les_anciens_essais():
    ligne = {"modele": essai.SMALL, "ms": 1000, "jetons_entree": 2000, "jetons_cache": 1000, "jetons_sortie": 100}
    texte = "\n".join(essai.releve_cache([ligne, {**ligne, "jetons_cache": 0, "ms": 1500}], [essai.SMALL]))
    # sans : 2000 × 0,15 + 100 × 0,60 = 0,36 $ ; avec : 1 message sur 2 économise 900 × 0,15, soit 0,07 $ en moyenne
    assert "| 1 sur 2 | 25 % | 0.36 | 0.29 | 1.00 s | 1.50 s |" in texte
    assert essai.releve_cache([{"modele": essai.SMALL, "ms": 1000, "jetons_sortie": 100}], [essai.SMALL]) == []


def test_finir_un_seul_des_deux_semis_ne_suffit_pas(etapes):
    e, carnet = avant(etapes, 104)
    un, deux = ({"type": "fin_culture", "date": "2026-09-05", "cible": c.id} for c in carnet.cultures_de({"culture": "haricot"}))
    assert lecture.corriger(e, [un, deux], "", carnet).verdict == lecture.JUSTE
    assert lecture.corriger(e, [deux], "", carnet).verdict == lecture.FAUX


def test_un_plant_donne_sort_des_godets(etapes):
    e, carnet = avant(etapes, 60)
    op = {"type": "vendu", "date": "2026-05-24", "quantite": 1, "unite": "plant", "culture": "tomate", "variete": "coeur de boeuf"}
    place = carnet.cultures_de({"culture": "tomate", "variete": "coeur de boeuf"})[0]
    assert lecture.corriger(e, [{**op, "cible": carnet.lots_de(op)[0].id}], "", carnet).verdict == lecture.JUSTE
    assert lecture.corriger(e, [{**op, "cible": place.id}], "", carnet).verdict == lecture.FAUX
