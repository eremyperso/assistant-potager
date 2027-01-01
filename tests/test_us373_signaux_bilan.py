"""[US-373] Signaux du bilan de saison : calcul sans modèle, restitutions, veilleur."""
from datetime import date, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import config
from app.services import bilan_reponse, bilan_saison, connaissance
from app.services.compagnon import boucle, redaction_signal, reponse_signal, veilleur, veilleur_passage
from app.services.context import TenantContext
from database.db import Base
from database.models import CultureConfig, Evenement, FamilleBotanique, Parcelle

CTX = TenantContext(user_id=None, potager_id=1)
AUJOURD_HUI = date(2026, 12, 15)


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    famille = FamilleBotanique(nom="Cucurbitacées", nom_normalise="cucurbitacees", delai_retour_annees=3)
    session.add(famille)
    session.flush()
    for nom, organe in (("courge", "reproducteur"), ("courgette", "reproducteur"), ("radis", "végétatif")):
        session.add(CultureConfig(nom=nom, type_organe_recolte=organe, famille_id=famille.id))
    session.add_all([Parcelle(id=1, nom="Est", nom_normalise="est", potager_id=1),
                     Parcelle(id=2, nom="Ouest", nom_normalise="ouest", potager_id=1)])
    session.commit()
    yield session
    session.close()


def _geste(db, action, culture, jour, quantite=None, unite=None, parcelle=1, **autres):
    e = Evenement(potager_id=1, type_action=action, culture=culture, date=datetime.fromisoformat(jour),
                  quantite=quantite, unite=unite, parcelle_id=parcelle, **autres)
    db.add(e)
    db.commit()
    return e


def _cultures(db, jour=AUJOURD_HUI):
    return {(c.culture, c.en_terre_le.year): c for c in bilan_saison.lire_bilan(db, CTX, jour).cultures}


def _libelles(culture):
    return {s["code"]: s["libelle"] for s in culture.signaux}


def test_ca1_fin_notee_longtemps_apres_la_derniere_recolte(db):
    _geste(db, "plantation", "courge", "2026-05-10", 4, "plants")
    _geste(db, "recolte", "courge", "2026-08-14", 2, "kg")
    _geste(db, "fin_culture", "courge", "2026-12-13", 4, "plants")
    assert _libelles(_cultures(db)[("courge", 2026)])["fin_tardive"] == (
        "Fin notée 4 mois après la dernière récolte. Corriger la date ?")


def test_ca1_a_clore_avec_ses_chiffres_et_tu_dans_une_saison_ou_la_culture_continuait(db):
    _geste(db, "plantation", "courge", "2025-06-10", 3, "plants")
    culture = _cultures(db)[("courge", 2025)]
    assert _libelles(culture)["a_clore"].startswith("Fin non notée : aucun geste depuis le 10/06/2025 (")
    assert culture.signaux[0]["couvre"] == ["fin_non_notee"]
    assert "a_clore" in {s["code"] for s in culture.en_dict(2026, AUJOURD_HUI)["signaux"]}


def test_ca1_recolte_sans_poids_ni_parcelle(db):
    _geste(db, "plantation", "courge", "2026-05-10", 4, "plants")
    _geste(db, "recolte", "courge", "2026-08-14", 3, "pièces", parcelle=None)
    libelles = _libelles(_cultures(db)[("courge", 2026)])
    assert libelles["recolte_sans_poids"] == "1 récolte sans poids."
    assert libelles["recolte_sans_parcelle"] == "1 récolte sans parcelle : rattachement deviné."


def test_ca1_rendement_et_rotation_d_une_saison_a_l_autre(db):
    for annee, kg in (("2025", 4), ("2026", 8)):
        _geste(db, "plantation", "courge", f"{annee}-05-10", 4, "plants")
        _geste(db, "recolte", "courge", f"{annee}-09-01", kg, "kg")
        _geste(db, "fin_culture", "courge", f"{annee}-09-20", 4, "plants")
    cultures = _cultures(db)
    libelles = _libelles(cultures[("courge", 2026)])
    assert libelles["rendement"] == "Rendement par pied en hausse : 2 kg contre 1 kg en 2025."
    assert libelles["rotation"] == "Même famille (Cucurbitacées) sur Est deux saisons de suite : 2025 et 2026."
    assert not {"rendement", "rotation"} & set(_libelles(cultures[("courge", 2025)]))


@pytest.mark.parametrize("perdus,attendu", [(9, "9 godets perdus sur 16 en pépinière (lot 3)."), (2, None)])
def test_ca1_ca2_pertes_en_pepiniere_selon_le_seuil(perdus, attendu):
    from app.services import bilan_signaux
    faux = type("C", (), {"pepiniere": {"perdus": perdus, "godets": 16, "numero_lot": 3}})()
    signal = bilan_signaux._pertes_pepiniere(faux)
    assert (signal and signal["libelle"]) == attendu


def test_ca1_ca2_ecart_au_calendrier(monkeypatch):
    from app.services import bilan_signaux
    faux = type("C", (), {"durees": {"ecart_calendrier_jours": -21}})()
    assert bilan_signaux._ecart_calendrier(faux)["libelle"] == "1re récolte 21 jours plus tôt que prévu."
    monkeypatch.setattr(config, "SIGNAL_ECART_CALENDRIER_JOURS", 30)
    assert bilan_signaux._ecart_calendrier(faux) is None


def test_ca2_le_seuil_de_fin_est_reglable(db, monkeypatch):
    monkeypatch.setattr(config, "SIGNAL_ECART_FIN_JOURS", 200)
    _geste(db, "plantation", "courge", "2026-05-10", 4, "plants")
    _geste(db, "recolte", "courge", "2026-08-14", 2, "kg")
    _geste(db, "fin_culture", "courge", "2026-12-13", 4, "plants")
    assert "fin_tardive" not in _libelles(_cultures(db)[("courge", 2026)])


def _saison_en_hausse(db):
    for annee, kg in (("2024", 4), ("2025", 8)):
        _geste(db, "plantation", "courge", f"{annee}-05-10", 4, "plants")
        _geste(db, "recolte", "courge", f"{annee}-09-01", kg, "kg")
        _geste(db, "fin_culture", "courge", f"{annee}-09-20", 4, "plants")


def test_ca3_ca6_sans_fiche_le_bilan_le_dit_et_ne_donne_aucun_conseil(db):
    _saison_en_hausse(db)
    reponse = bilan_reponse.repondre(db, CTX, saison="2025", culture="courge")
    assert "Rendement par pied en hausse" in reponse["a_afficher"]
    assert "Je n'ai pas de fiche de conseils sur : courge." in reponse["a_afficher"]
    assert "conseils" not in reponse
    assert any("Rendement" in s for s in reponse["cultures"][0]["signaux"])
    saison = bilan_reponse.repondre(db, CTX, saison="2025")
    assert "rendement" in {s["code"] for s in saison["signaux"]}
    assert "🔎 À regarder" in saison["a_afficher"]


def test_ca6_avec_fiche_les_passages_du_corpus_sont_joints(db, monkeypatch):
    _saison_en_hausse(db)
    passage = type("P", (), {"source": "courge-conduite", "contenu": "Arroser au pied."})()
    monkeypatch.setattr(connaissance, "a_une_fiche", lambda *a, **k: True)
    monkeypatch.setattr(connaissance, "rechercher",
                        lambda *a, **k: type("R", (), {"passages": (passage,)})())
    reponse = bilan_reponse.repondre(db, CTX, saison="2025", culture="courge")
    assert reponse["conseils"][0]["passages"] == [{"source": "courge-conduite", "contenu": "Arroser au pied."}]
    assert "pas de fiche" not in reponse["a_afficher"]


@pytest.mark.parametrize("texte,garde", [("Garde un paillage épais au pied.", True),
                                         ("Arrose 3 fois par semaine.", False)])
def test_ca6_le_conseil_du_modele_suit_le_bilan_seulement_sans_chiffre(texte, garde):
    tour = boucle.TourBoucle(phrase="x")
    tour.affichage.update(bilan="BILAN", conseil="oui")
    compose = boucle._composer(texte, tour)
    assert "BILAN" in compose
    assert (texte in compose) is garde


def test_ca5_veilleur_cloture_a_partir_de_novembre_seulement(db):
    _geste(db, "plantation", "courge", "2026-05-10", 3, "plants")
    sans_fin = veilleur_passage.cultures_sans_fin(db, CTX, date(2026, 11, 5))
    etat = veilleur.EtatPotager(potager_id=1, maintenant=datetime(2026, 11, 5, 9), sans_fin=sans_fin)
    signal, = veilleur.detecter_fins_non_notees(etat)
    assert (signal.cle_unique, signal.donnees["nb"]) == ("cloture:2026", 1)
    octobre = veilleur.EtatPotager(potager_id=1, maintenant=datetime(2026, 10, 30, 9), sans_fin=sans_fin)
    assert veilleur.detecter_fins_non_notees(octobre) == []
    a_dire = redaction_signal.SignalARediger("suivis", signal.cle_unique, signal.expire_le, signal.donnees)
    assert redaction_signal.gabarit(a_dire, date(2026, 11, 5)) == "🗂️ 1 culture n’a pas de fin notée."


def test_ca5_veilleur_fin_apres_la_derniere_recolte_propose_sans_ecrire(db):
    _geste(db, "plantation", "radis", "2026-04-01", 10, "plants")
    _geste(db, "recolte", "radis", "2026-05-20", 10, "pièces")
    sans_fin = veilleur_passage.cultures_sans_fin(db, CTX, date(2026, 5, 21))
    etat = veilleur.EtatPotager(potager_id=1, maintenant=datetime(2026, 5, 21, 9), sans_fin=sans_fin)
    signal, = veilleur.detecter_fin_apres_recolte(etat)
    a_dire = redaction_signal.SignalARediger("suivis", signal.cle_unique, signal.expire_le, signal.donnees)
    assert redaction_signal.gabarit(a_dire, date(2026, 5, 21)).endswith("Je note la fin de culture ?")
    assert reponse_signal.reformuler([a_dire], "oui") == "fin de culture de radis sur Est"
    assert reponse_signal.reformuler([a_dire], "pas encore") is None
    assert db.query(Evenement).filter(Evenement.type_action == "fin_culture").count() == 0


def test_ca3_la_saison_lue_par_les_routes_porte_les_signaux(db):
    _saison_en_hausse(db)
    lu = bilan_saison.lire_saison(db, CTX, 2025)
    codes = {s["code"] for c in lu["cultures"] for s in c["signaux"]}
    assert {"rendement", "rotation"} <= codes


def test_ca5_le_passage_du_veilleur_lit_les_cultures_sans_fin(db):
    _geste(db, "plantation", "courge", "2026-05-10", 3, "plants")
    potager = veilleur_passage.PotagerVeille(id=1, latitude=None, longitude=None)
    etat = veilleur_passage.lire_etat(db, potager, datetime(2026, 11, 5, 9))
    assert [c.a_clore for c in etat.sans_fin] == [True]


def test_ca6_les_sources_des_conseils_sont_citees_au_tour():
    tour = boucle.TourBoucle(phrase="x")
    appel = type("A", (), {"nom": "voir_bilan_saison", "arguments": {}, "donnees": {
        "a_afficher": "BILAN", "conseils": [{"passages": [{"source": "courge-conduite"}]}]}})()
    boucle._retenir_l_affichage(appel, tour)
    assert tour.sources == ["courge-conduite"] and tour.affichage["conseil"] == "oui"


def test_ca2_les_seuils_sont_documentes():
    from pathlib import Path
    exemple = (Path(__file__).parents[1] / ".env.example").read_text(encoding="utf-8")
    for nom in ("SIGNAL_ECART_FIN_JOURS", "SIGNAL_PART_PERTES_PCT", "SIGNAL_ECART_CALENDRIER_JOURS",
                "SIGNAL_ECART_RENDEMENT_PCT"):
        assert nom in exemple and hasattr(config, nom)
    assert "à mesurer" in exemple
