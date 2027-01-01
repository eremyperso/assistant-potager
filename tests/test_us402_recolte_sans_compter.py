"""
tests/test_us402_recolte_sans_compter.py — Récolter en kg, en bottes ou en pieds sans compter [US-402]

Un reste en pieds n'est donné que s'il est sûr. Un test par critère d'acceptance, puis les canaux.
"""
from datetime import date, datetime, time
from types import SimpleNamespace

import pytest

from app.services import bilan_saison as svc_bilan
from app.services import derniere_recolte as svc_derniere
from app.services import evenements as svc_evenements
from app.services import gestes as svc_gestes
from app.services import normalisation_gestes as svc_normalisation
from app.services import stock as svc_stock
from app.services.compagnon import gestes_conversation as svc_dits
from app.services.compagnon import noter as svc_noter
from app.services.context import TenantContext
from database.models import CultureConfig, Evenement, Parcelle, Potager
from utils.parcelles import calcul_occupation_parcelles
from utils.reste_pieds import est_en_pieds, libelle_sans_nombre, poids_et_pieds, texte_quantite
from utils.stock import calcul_stock_cultures, calcul_stock_varietes, format_stock_ligne_telegram

CTX = TenantContext(user_id=1, potager_id=1, role="owner")


@pytest.fixture
def db(test_db):
    test_db.add(Potager(id=1, nom="Test", proprietaire_id=1))
    for nom, organe in (("carotte", "végétatif"), ("betterave", "végétatif"), ("radis", "végétatif"),
                        ("tomate", "reproducteur")):
        test_db.add(CultureConfig(nom=nom, type_organe_recolte=organe))
    test_db.add_all([
        Parcelle(id=1, nom="Est", nom_normalise="est", potager_id=1, superficie_m2=10, nb_rangs=6, longueur_m=4),
        Parcelle(id=2, nom="Ouest", nom_normalise="ouest", potager_id=1),
        Parcelle(id=3, nom="Serre", nom_normalise="serre", potager_id=1, est_pepiniere=True),
    ])
    test_db.commit()
    return test_db


def geste(db, action, jour, quantite=None, unite=None, culture="carotte", parcelle=1, texte=None, **autres):
    e = Evenement(potager_id=1, type_action=action, culture=culture, quantite=quantite, unite=unite,
                  parcelle_id=parcelle, date=datetime.combine(date.fromisoformat(jour), time(9)),
                  texte_original=texte or f"{action} {jour} {quantite} {unite}", **autres)
    db.add(e)
    db.commit()
    return e


def au_plan(db, jour=None, parcelle="Est"):
    jour = date.fromisoformat(jour) if jour else None
    return calcul_occupation_parcelles(db, date_ref=jour, potager_id=1).get(parcelle, [])


def dit(db, jour=None):
    """Ce que le Plan dit de la seule culture de la parcelle Est."""
    (ligne,) = au_plan(db, jour)
    return texte_quantite(ligne)


def confirmer(db, texte="phrase", **item):
    item.setdefault("culture", "carotte")
    return svc_gestes.enregistrer_gestes(db, CTX, [item], texte)


def cultures(db, jour):
    return svc_bilan.lire_bilan(db, CTX, date.fromisoformat(jour)).cultures


# ── CA1, CA2, CA3 : la table de la fiche ─────────────────────────────────────
@pytest.mark.parametrize("semis,recoltes,attendu", [
    ((None, None), [], "en place"),
    ((None, None), [(3, "bottes"), (2, "kg")], "en récolte · 3 bottes et 2 kg récoltés"),
    ((20, "pieds"), [(6, "pieds")], "14 pieds"),
    ((20, "pieds"), [(6, "têtes")], "14 pieds"),
    ((20, "pieds"), [(6, "pieds"), (2, "kg")], "en récolte · 6 pieds et 2 kg récoltés"),
    ((40, "pieds"), [(3, "bottes")], "en récolte · 3 bottes récoltées"),
    ((40, "pieds"), [(1, "botte")], "en récolte · 1 botte récoltée"),
    ((10, "graines"), [(6, "pieds")], "en récolte · 6 pieds récoltés"),
    ((2, "m²"), [(6, "pieds")], "en récolte · 6 pieds récoltés"),
    ((1, "sachets"), [(6, "pieds")], "en récolte · 6 pieds récoltés"),
    ((10, "graines"), [], "10 graines"),
    ((40, "pieds"), [(500, "g"), (1.5, "kg")], "en récolte · 2 kg récoltés"),
])
def test_ca1_ca2_ca3_ce_que_dit_le_plan(db, semis, recoltes, attendu):
    geste(db, "semis", "2026-03-21", *semis)
    for n, (q, u) in enumerate(recoltes):
        geste(db, "recolte", f"2026-06-{10 + n}", q, u)
    assert dit(db) == attendu


def test_ca1_unites_qui_valent_un_pied():
    assert all(est_en_pieds(u) for u in ("pied", "Pieds", "plants", "tête", "têtes", "pièce", None))
    assert not any(est_en_pieds(u) for u in ("botte", "kg", "g", "graines", "sachet", "m²", "poquets", "rangs"))
    assert not est_en_pieds(None, semis=True)


def test_ca1_plantation_pesee_devient_en_recolte(db):
    geste(db, "plantation", "2026-04-01", 40, "plants")
    assert dit(db, "2026-05-01") == "40 plants"
    geste(db, "recolte", "2026-06-01", 1, "kg")
    assert dit(db) == "en récolte · 1 kg récolté"
    assert dit(db, "2026-05-31") == "40 plants", "avant la récolte, l'affichage est inchangé"


# ── CA4, CA5 : plusieurs parcelles, toutes les vues ──────────────────────────
def _deux_planches(db):
    geste(db, "plantation", "2026-04-01", 12, "plants", parcelle=1)
    geste(db, "plantation", "2026-04-01", 30, "plants", parcelle=2)
    geste(db, "recolte", "2026-06-01", 2, "kg", parcelle=2)


def test_ca4_une_planche_comptee_l_autre_en_recolte(db):
    _deux_planches(db)
    stock = calcul_stock_cultures(db, potager_id=1)["carotte"]
    assert stock.texte_reste == "12 plants, et une planche en récolte"
    assert "12 plants, et une planche en récolte" in format_stock_ligne_telegram(stock)
    assert texte_quantite(au_plan(db)[0]) == "12 plants"
    assert texte_quantite(au_plan(db, parcelle="Ouest")[0]) == "en récolte · 2 kg récoltés"


def test_ca4_un_geste_sans_parcelle_rend_les_deux_restes_incertains(db):
    geste(db, "plantation", "2026-04-01", 12, "plants", parcelle=1)
    geste(db, "plantation", "2026-04-01", 30, "plants", parcelle=2)
    geste(db, "recolte", "2026-06-01", 2, "kg", parcelle=None)
    assert {l["etat_reste"] for p in ("Est", "Ouest") for l in au_plan(db, parcelle=p)} == {"en_recolte"}
    assert calcul_stock_cultures(db, potager_id=1)["carotte"].texte_reste == "en récolte · 2 kg récoltés"


def test_ca5_toutes_les_vues_disent_la_meme_chose(db):
    from app.services import reponses_chiffrees as rc
    from app.services import suivi_culture as svc_suivi

    geste(db, "plantation", "2026-04-01", 40, "plants")
    geste(db, "recolte", "2026-06-01", 3, "bottes")
    phrase = "en récolte · 3 bottes récoltées"
    assert dit(db) == phrase
    assert svc_suivi.suivi_culture(db, CTX, 1, "carotte", None)["libelle_quantite"] == phrase
    assert calcul_stock_cultures(db, potager_id=1)["carotte"].texte_reste == phrase
    assert calcul_stock_varietes(db, potager_id=1)[0]["texte_reste"] == phrase
    assert rc._agreger_stock_culture(db, CTX, "carotte")["reste"] == phrase
    assert rc._agreger_cultures_en_place(db, CTX)["cultures"][0]["reste"] == phrase
    assert rc._agreger_occupation_parcelle(db, CTX, "Est")["entrees"][0]["nb_plants"] is None
    (culture,) = cultures(db, "2026-06-10")
    assert culture.recolte["autres"] == [{"unite": "bottes", "quantite": 3.0}]
    assert any(m["libelle"] == "nombre de pieds récoltés non connu" for m in culture.manquants)


def test_ca5_une_culture_en_recolte_garde_sa_place(db):
    from app.services import repartition_rangs as rr

    geste(db, "plantation", "2026-04-01", 40, "plants", rang=1)
    avant = calcul_occupation_parcelles(db, potager_id=1)
    geste(db, "recolte", "2026-06-01", 2, "kg")
    apres = calcul_occupation_parcelles(db, potager_id=1)
    parcelle = db.get(Parcelle, 1)
    plans = [rr.repartition_du_plan(db, [parcelle], o, 1) for o in (avant, apres)]
    lignes = [p["lignes"][rr.cle_ligne("Est", o["Est"][0])] for p, o in zip(plans, (avant, apres))]
    assert lignes[0]["numeros_rangs"] == lignes[1]["numeros_rangs"]
    assert lignes[1]["quantite_par_rang"] is None
    assert plans[0]["dispositions"]["Est"]["rangs_occupes"] == plans[1]["dispositions"]["Est"]["rangs_occupes"]


# ── CA7 : poids et pieds, une seule récolte ──────────────────────────────────
def test_ca7_poids_et_pieds_le_nombre_l_emporte(db):
    geste(db, "plantation", "2026-04-01", 20, "plants", culture="betterave")
    items = svc_normalisation.reunir_recoltes([
        {"action": "recolte", "culture": "betterave", "quantite": 6, "unite": "pieds", "date": "2026-06-10"},
        {"action": "recolte", "culture": "betterave", "quantite": 1.5, "unite": "kg", "date": "2026-06-10"},
    ])
    assert len(items) == 1
    svc_gestes.privilegier_le_nombre(db, CTX.potager_id, items)
    assert svc_gestes.texte_quantite(items[0]) == "6 pieds", "la carte n'annonce que ce qui sera écrit"
    resultat = svc_gestes.enregistrer_gestes(db, CTX, items, "ramassé des betteraves")
    assert resultat.complet and len(resultat.enregistres) == 1 and not resultat.avertissements
    recoltes = db.query(Evenement).filter_by(type_action="recolte").all()
    assert [(e.quantite, e.unite) for e in recoltes] == [(6.0, "plants")]
    assert dit(db) == "14 plants"


def test_ca7_en_bottes_aussi_le_nombre_l_emporte(db):
    geste(db, "plantation", "2026-04-01", 20, "plants", culture="betterave")
    items = svc_normalisation.reunir_recoltes([
        {"action": "recolte", "culture": "betterave", "quantite": 2, "unite": "bottes", "date": "2026-06-10"},
        {"action": "recolte", "culture": "betterave", "quantite": 1, "unite": "kg", "date": "2026-06-10"},
    ])
    assert len(items) == 1
    assert svc_gestes.enregistrer_gestes(db, CTX, items, "deux bottes pour un kilo").complet
    recoltes = db.query(Evenement).filter_by(type_action="recolte").all()
    assert [(e.quantite, e.unite) for e in recoltes] == [(2.0, "bottes")]


def test_ca7_tout_ramasse_pese_et_compte_termine_la_culture(db):
    geste(db, "plantation", "2026-04-01", 6, "plants")
    confirmer(db, action="recolte", quantite=6, unite="pieds", poids_recolte=2, unite_poids="kg", date="2026-06-10")
    assert au_plan(db) == []
    assert cultures(db, "2026-06-12")[0].fin == date(2026, 6, 10)


def test_ca7_deux_saisies_du_meme_jour_restent_deux_recoltes(db):
    a = geste(db, "recolte", "2026-06-10", 6, "pieds", texte="une phrase")
    b = geste(db, "recolte", "2026-06-10", 2, "kg", texte="une autre")
    assert poids_et_pieds([a, b]) == {}
    b.texte_original = "une phrase | [CORR 11/06] quantite: 1→2"
    assert poids_et_pieds([a, b]) == {b.id: a.id}


def test_ca7_la_correction_garde_une_paire_deja_au_carnet(db):
    """Les récoltes écrites en deux lignes avant cette règle restent lues comme une seule."""
    geste(db, "plantation", "2026-04-01", 20, "plants")
    poids = geste(db, "recolte", "2026-06-10", 1.5, "kg", texte="une phrase")
    geste(db, "recolte", "2026-06-10", 6, "plants", texte="une phrase")
    svc_evenements.corriger_evenement(db, CTX, poids.id, {"quantite": 1.8}, " | [CORR 11/06] quantite")
    assert dit(db) == "14 plants · 1,8 kg récolté"


@pytest.mark.parametrize("phrase,attendu", [
    ("6 pieds, 1,5 kg", [(6, "pieces"), (1.5, "kg")]), ("800 grammes", [(0.8, "kg")]), ("3 bottes", [(3, "bottes")]),
    ("rien", []),
])
def test_ca7_les_mesures_dites_au_raccourci(phrase, attendu):
    assert svc_noter.lire_recolte(phrase) == attendu


# ── CA8, CA9 : dépassement et pertes ─────────────────────────────────────────
def test_ca8_recolte_au_dela_du_reste_notee_et_signalee(db):
    geste(db, "plantation", "2026-04-01", 5, "plants")
    resultat = confirmer(db, action="recolte", quantite=8, unite="pieds", date="2026-06-10")
    assert resultat.complet
    assert resultat.avertissements[0] == "⚠️ Carotte : il restait 5 pieds au carnet, 8 récoltés : c'est noté."
    assert calcul_stock_cultures(db, potager_id=1)["carotte"].stock_plants == 0
    # Replantée ensuite : l'excédent ne se retire pas de la nouvelle culture.
    geste(db, "plantation", "2026-07-01", 10, "plants")
    assert dit(db) == "10 plants"
    assert calcul_stock_cultures(db, potager_id=1)["carotte"].stock_plants == 10


@pytest.mark.parametrize("quantite,unite", [(5, "pieds"), (50, "kg"), (9, "bottes")])
def test_ca8_aucun_signal_sans_depassement(db, quantite, unite):
    geste(db, "plantation", "2026-04-01", 5, "plants")
    confirmation = confirmer(db, action="recolte", quantite=quantite, unite=unite, date="2026-06-10").avertissements
    assert not any("au carnet" in a for a in confirmation)


def test_ca8_plus_rien_au_carnet(db):
    geste(db, "plantation", "2026-04-01", 5, "plants")
    geste(db, "recolte", "2026-06-01", 5, "pieds")
    resultat = confirmer(db, action="recolte", quantite=2, unite="pieds", date="2026-06-10")
    assert resultat.complet and "il ne restait plus de pied au carnet" in resultat.avertissements[0]


def test_ca9_perte_sur_reste_inconnu_notee(db):
    geste(db, "plantation", "2026-04-01", 5, "plants")
    geste(db, "recolte", "2026-06-01", 1, "kg")
    assert confirmer(db, action="perte", quantite=20, unite="plants", date="2026-06-10").complet
    assert dit(db) == "en récolte · 1 kg récolté"


def test_ca9_perte_sur_reste_connu_toujours_plafonnee(db):
    geste(db, "plantation", "2026-04-01", 5, "plants")
    assert "5 plant" in confirmer(db, action="perte", quantite=6, unite="plants", date="2026-06-10").erreur
    assert confirmer(db, action="perte", quantite=2, unite="plants", date="2026-06-10").complet
    assert dit(db) == "3 plants"


# ── CA10 à CA14 : la fin d'une culture ───────────────────────────────────────
def test_ca10_reste_connu_a_zero_termine(db):
    geste(db, "semis", "2026-04-01", 10, "pieds")
    geste(db, "recolte", "2026-06-01", 10, "pieds")
    assert au_plan(db) == [] and cultures(db, "2026-06-02")[0].statut == "terminee"


def test_ca10_reste_inconnu_jamais_termine_par_une_recolte(db):
    geste(db, "semis", "2026-04-01", 10, "graines")
    geste(db, "recolte", "2026-06-01", 40, "pieds")
    assert dit(db) == "en récolte · 40 pieds récoltés"
    assert cultures(db, "2026-06-02")[0].statut == "en_cours"


def test_ca11_ca12_ca13_c_etait_la_derniere(db):
    geste(db, "plantation", "2026-04-01", 40, "plants", parcelle=1)
    geste(db, "plantation", "2026-04-01", 40, "plants", parcelle=2)
    premiere = geste(db, "recolte", "2026-06-01", 1, "kg", parcelle=1)
    geste(db, "recolte", "2026-06-08", 2, "kg", parcelle=1)
    (proposition,) = svc_derniere.a_proposer(db, CTX, [premiere.id])
    assert proposition["parcelle"] == "Est" and proposition["libelle"] == "C'était la dernière"
    fin = svc_derniere.noter(db, CTX, premiere.id)
    assert fin["deja"] is False and fin["date"] == "2026-06-08"
    ecrite = db.get(Evenement, fin["evenement_id"])
    assert (ecrite.type_action, ecrite.quantite, ecrite.unite, ecrite.parcelle_id) == ("fin_culture", None, None, 1)
    assert au_plan(db) == [] and len(au_plan(db, parcelle="Ouest")) == 1
    # Second appui : rien de plus.
    assert svc_derniere.noter(db, CTX, premiere.id)["deja"] is True
    assert db.query(Evenement).filter_by(type_action="fin_culture").count() == 1
    est = next(c for c in cultures(db, "2026-06-10") if c.parcelle == "Est")
    assert est.fin_notee and est.recolte["kg"] == 3 and est.en_terre["pieds_termines"] == 0
    assert "nombre de pieds récoltés non connu" in [m["libelle"] for m in est.manquants]
    # Annulable comme tout geste.
    svc_evenements.supprimer_evenement(db, CTX, fin["evenement_id"])
    assert dit(db) == "en récolte · 3 kg récoltés"


def test_ca11_jamais_propose_quand_le_reste_est_connu(db):
    geste(db, "plantation", "2026-04-01", 40, "plants")
    recolte = geste(db, "recolte", "2026-06-01", 6, "pieds")
    assert svc_derniere.a_proposer(db, CTX, [recolte.id]) == []
    with pytest.raises(svc_derniere.RecolteIntrouvableError):
        svc_derniere.noter(db, CTX, 999)


def test_ca12_pas_de_bouton_quand_il_terminerait_un_autre_semis(db):
    geste(db, "semis", "2026-04-01", None, None, culture="radis")
    geste(db, "semis", "2026-05-01", None, None, culture="radis")
    recolte = geste(db, "recolte", "2026-05-20", 1, "botte", culture="radis")
    assert svc_derniere.a_proposer(db, CTX, [recolte.id]) == []


def test_ca13_fin_dictee_sans_nombre_de_pieds(db):
    geste(db, "plantation", "2026-04-01", 40, "plants")
    geste(db, "recolte", "2026-06-01", 2, "kg")
    assert confirmer(db, action="fin_culture", parcelle="Est", date="2026-06-20").complet
    fin = db.query(Evenement).filter_by(type_action="fin_culture").one()
    assert fin.quantite is None and fin.source_evenement_ids and au_plan(db) == []


def test_c_est_fini_sur_une_culture_deja_soldee(db):
    """Décision du porteur (30/12) : « déjà terminée depuis… », ni erreur, ni second geste."""
    geste(db, "semis", "2026-04-01", 10, "pieds", culture="radis")
    geste(db, "recolte", "2026-06-23", 10, "pieds", culture="radis")
    item = {"action": "fin_culture", "culture": "radis", "parcelle": "Est", "date": "2026-06-30"}
    preparation = svc_dits.controler(db, CTX, [dict(item)], "la planche de radis est vide")
    assert preparation.rien_a_noter and "déjà terminée sur « Est » depuis le 23/06/2026" in preparation.precision
    resultat = svc_gestes.enregistrer_gestes(db, CTX, [dict(item)], "la planche de radis est vide")
    assert resultat.deja_fait and resultat.signe == "ℹ️" and not resultat.enregistres
    assert db.query(Evenement).filter_by(type_action="fin_culture").count() == 0
    # Jamais cultivée : le refus d'avant demeure.
    jamais = svc_gestes.enregistrer_gestes(db, CTX, [dict(item, parcelle="Ouest")], "fini")
    assert not jamais.deja_fait and jamais.erreur
    # Replantée : la fin se note normalement.
    geste(db, "semis", "2026-07-01", 5, "pieds", culture="radis")
    assert confirmer(db, action="fin_culture", culture="radis", parcelle="Est", date="2026-07-20").complet


def test_ca14_a_clore_trente_jours_apres_puis_de_nouveau_en_recolte(db):
    from app.services import cloture_saison

    geste(db, "semis", "2026-04-01")
    geste(db, "recolte", "2026-06-01", 2, "kg")
    assert cultures(db, "2026-07-01")[0].statut == "en_cours"
    assert cultures(db, "2026-07-02")[0].statut == "a_clore"
    assert len(cloture_saison.lire_revue(db, CTX, date(2026, 7, 2))["cultures"]) == 1
    geste(db, "recolte", "2026-07-02", 1, "kg")
    assert cultures(db, "2026-07-10")[0].statut == "en_cours"


# ── CA15, CA16 : reproductrices et vivaces ───────────────────────────────────
def test_ca15_une_reproductrice_ne_change_pas(db):
    geste(db, "plantation", "2026-05-01", 6, "plants", culture="tomate")
    recolte = geste(db, "recolte", "2026-07-01", 4, "kg", culture="tomate")
    geste(db, "recolte", "2026-07-02", 30, "pièces", culture="tomate")
    assert dit(db) == "6 plants"
    stock = calcul_stock_cultures(db, potager_id=1)["tomate"]
    assert (stock.stock_plants, stock.reste_dit) == (6, None)
    assert svc_derniere.a_proposer(db, CTX, [recolte.id]) == []


def test_ca16_une_vivace_garde_sa_regle(db, monkeypatch):
    monkeypatch.setattr(svc_bilan, "culture_vivace", lambda _db, culture, _p: culture == "carotte")
    geste(db, "plantation", "2026-04-01", 6, "plants")
    recolte = geste(db, "recolte", "2026-06-01", 1, "kg")
    assert dit(db) == "6 plants"
    assert svc_derniere.a_proposer(db, CTX, [recolte.id]) == []


# ── CA17, CA18 : l'historique ────────────────────────────────────────────────
def test_ca17_une_correction_recalcule(db):
    geste(db, "plantation", "2026-04-01", 40, "plants")
    recolte = geste(db, "recolte", "2026-06-01", 6, "kg")
    assert dit(db) == "en récolte · 6 kg récoltés"
    svc_evenements.corriger_evenement(db, CTX, recolte.id, {"unite": "pieds"}, " | [CORR 02/06] unite")
    assert dit(db) == "34 plants"


def test_ca18_les_totaux_recoltes_ne_changent_pas(db):
    geste(db, "plantation", "2026-04-01", 40, "plants")
    for q, u in ((6, "plants"), (2, "kg"), (500, "g"), (3, "bottes")):
        geste(db, "recolte", "2026-06-01", q, u)
    synthese = svc_bilan.lire_bilan(db, CTX, date(2026, 6, 2)).synthese(2026)
    assert synthese["kg_recoltes"] == 2.5
    assert {(p["unite"], p["quantite"]) for p in synthese["recoltes_en_pieces"]} == {("plants", 6.0), ("bottes", 3.0)}
    assert calcul_stock_cultures(db, potager_id=1)["carotte"].rendement_total == 2.5


# ── CA20 à CA23 : semer sans compter ─────────────────────────────────────────
@pytest.mark.parametrize("culture", ["carotte", "tomate"])
def test_ca20_ca21_semis_en_pleine_terre_sans_quantite(db, culture):
    preparation = svc_dits.controler(
        db, CTX, [{"action": "semis", "culture": culture, "parcelle": "Est", "date": "2026-03-21"}],
        f"semé {culture} à l'Est")
    assert preparation.precision is None and len(preparation.items) == 1
    assert svc_gestes.enregistrer_gestes(db, CTX, preparation.items, "semé").complet
    semis = db.query(Evenement).filter_by(type_action="semis").one()
    assert (semis.quantite, semis.unite) == (None, None)
    (ligne,) = au_plan(db)
    assert libelle_sans_nombre(ligne) == "en place" and ligne["nb_plants"] is None
    assert ligne["date_plantation"].date() == date(2026, 3, 21)
    assert calcul_stock_cultures(db, potager_id=1)[culture].texte_reste == "en place"
    assert "0 " not in format_stock_ligne_telegram(calcul_stock_cultures(db, potager_id=1)[culture])


def test_ca20_un_semis_sans_quantite_n_est_pas_signale_incomplet(db):
    geste(db, "semis", "2026-03-21")
    en_serre = geste(db, "semis", "2026-03-21", parcelle=3)
    assert [e.id for e in svc_evenements.evenements_pepiniere_sans_quantite(db, CTX)] == [en_serre.id]


def test_ca22_graines_et_sachet_gardes_mais_jamais_un_stock_de_pieds(db):
    confirmer(db, "semé un sachet de carottes", action="semis", quantite=1, unite="sachet", parcelle="Est", date="2026-03-21")
    semis = db.query(Evenement).filter_by(type_action="semis").one()
    assert (semis.quantite, semis.unite) == (1, "sachets")
    geste(db, "recolte", "2026-06-10", 6, "pieds")
    assert dit(db) == "en récolte · 6 pieds récoltés"


@pytest.mark.parametrize("item", [
    {"action": "semis", "parcelle": "Serre"}, {"action": "semis", "contexte_semis": "pepiniere"},
    {"action": "plantation", "parcelle": "Est"}, {"action": "recolte", "parcelle": "Est"},
])
def test_ca23_la_quantite_reste_demandee(db, item):
    assert svc_evenements.quantite_a_demander(db, CTX, {"culture": "carotte", **item})


def test_ca23_un_semis_en_pepiniere_sans_quantite_est_refuse_a_l_ecriture(db):
    resultat = confirmer(db, action="semis", parcelle="Serre", date="2026-03-21")
    assert not resultat.complet and db.query(Evenement).count() == 0


def test_ca20_lieu_inconnu_on_demande_le_lieu(db):
    preparation = svc_dits.controler(db, CTX, [{"action": "semis", "culture": "carotte"}], "semé des carottes")
    assert preparation.precision == svc_dits.TEXTE_OU_SEMER


# ── CA6 : plus jamais « combien de pieds ? » ─────────────────────────────────
@pytest.mark.parametrize("quantite,unite", [(2, "kg"), (3, "bottes")])
def test_ca6_pwa_aucune_question(db, quantite, unite):
    geste(db, "semis", "2026-03-21")
    preparation = svc_dits.controler(
        db, CTX, [{"action": "recolte", "culture": "carotte", "quantite": quantite, "unite": unite}], "récolté des carottes")
    assert preparation.precision is None and preparation.items[0]["parcelle"] == "Est"


# ── Scénario complet de la fiche ─────────────────────────────────────────────
def test_gherkin_saison_de_carottes_au_poids(db):
    confirmer(db, action="semis", parcelle="Est", date="2026-03-21")
    assert dit(db) == "en place"
    for jour, q, u in (("2026-06-10", 3, "bottes"), ("2026-06-20", 2, "kg")):
        assert confirmer(db, f"récolte du {jour}", action="recolte", quantite=q, unite=u, date=jour).complet
    assert dit(db) == "en récolte · 3 bottes et 2 kg récoltés"
    derniere = db.query(Evenement).filter_by(type_action="recolte").order_by(Evenement.id.desc()).first()
    svc_derniere.noter(db, CTX, derniere.id)
    (culture,) = cultures(db, "2026-06-30")
    assert culture.statut == "terminee" and culture.fin == date(2026, 6, 20)
    assert culture.recolte["kg"] == 2 and culture.recolte["autres"] == [{"unite": "bottes", "quantite": 3.0}]
    assert svc_stock.calcul_stock_cultures(db, CTX)["carotte"].est_en_place is False


# ── CA7 : une récolte pesée et comptée s'annule en une fois ──────────────────
@pytest.mark.parametrize("moitie", [0, 1])
def test_ca7_supprimer_une_moitie_retire_la_recolte_entiere(db, moitie):
    geste(db, "plantation", "2026-04-01", 20, "pieds")
    for jour in ("2026-06-01", "2026-06-10"):
        for quantite, unite in ((1.5, "kg"), (6, "plants")):   # paire écrite avant la règle
            geste(db, "recolte", jour, quantite, unite, texte=f"6 pieds et 1,5 kg le {jour}")
    requete = db.query(Evenement).filter_by(type_action="recolte").order_by(Evenement.id)
    recoltes = [e.id for e in requete]
    assert len(recoltes) == 4
    assert svc_evenements.supprimer_evenement(db, CTX, recoltes[2 + moitie])
    assert [e.id for e in requete] == recoltes[:2]


def test_ca7_supprimer_une_recolte_simple_ne_retire_qu_elle(db):
    geste(db, "plantation", "2026-04-01", 20, "pieds")
    confirmer(db, texte="3 bottes", action="recolte", quantite=3, unite="bottes", date="2026-06-01")
    confirmer(db, texte="2 kg", action="recolte", quantite=2, unite="kg", date="2026-06-01")
    recoltes = db.query(Evenement).filter_by(type_action="recolte").order_by(Evenement.id).all()
    assert svc_evenements.supprimer_evenement(db, CTX, recoltes[1].id)
    assert db.query(Evenement).filter_by(type_action="recolte").count() == 1


# ── Recette du 30/12 : la récolte qui vide le stock l'annonce ─────────────────
def _recolter(db, quantite, jour="2026-06-10", unite="plants", culture="betterave"):
    return svc_gestes.enregistrer_gestes(db, CTX, [{"action": "recolte", "culture": culture, "quantite": quantite,
                                                    "unite": unite, "date": jour}], f"{quantite} {unite} {jour}")


@pytest.mark.parametrize("quantite", [6, 12])
def test_la_recolte_qui_vide_le_stock_annonce_la_culture_terminee(db, quantite):
    geste(db, "plantation", "2026-04-01", 6, "plants", culture="betterave")
    annonces = [a for a in _recolter(db, quantite).avertissements if "culture terminée" in a]
    assert len(annonces) == 1 and annonces[0].startswith("✅ Betterave : culture terminée")


@pytest.mark.parametrize("quantite,unite", [(2, "plants"), (3, "bottes"), (1, "kg")])
def test_aucune_annonce_tant_qu_il_peut_en_rester(db, quantite, unite):
    geste(db, "plantation", "2026-04-01", 6, "plants", culture="betterave")
    assert not any("culture terminée" in a for a in _recolter(db, quantite, unite=unite).avertissements)
