"""[US-394] CA8 à CA14 et CA20 : le sort de chaque opération, les contrôles sur les faits, l'écriture après accord.

Aucun appel de modèle : les fiches sont composées à la main. Une base SQLite neuve par test.
"""
import ast
import inspect
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.services import evenements as svc_evenements
from app.services import gestes as svc_gestes
from app.services import parcelles as svc_parcelles
from app.services.compagnon import propositions as svc_propositions
from app.services.context import TenantContext
from app.services.operations import etat, proposition, verification
from app.services.operations.proposition import ABANDONNEE, ECHOUEE, ECRITE, EN_ATTENTE, abandonner, confirmer, lire, preparer
from app.services.operations.verification import A_PRECISER, IMPOSSIBLE, PRETE, verifier
from database.db import Base
from database.models import (ActionMenee, CultureConfig, Evenement, FaitCarnet, OperationProposee, Parcelle, Potager, Proposition,
                             Rappel, User)
from utils.stock import calcul_godets, calcul_godets_par_culture, calcul_lots_pepiniere

JOUR = date(2026, 6, 15)
CTX = TenantContext(user_id=1, potager_id=1, role="owner")
RACINE = Path(__file__).resolve().parents[1]
MODULES = sorted((RACINE / "app" / "services" / "operations").glob("*.py"))


# ═════════════════════════════════════════════════════════════════════════════
# Le potager
# ═════════════════════════════════════════════════════════════════════════════
@pytest.fixture
def base(monkeypatch):
    """Un potager : une serre (pépinière) et trois planches. Rend la fabrique de sessions."""
    moteur = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=moteur)
    fabrique = sessionmaker(bind=moteur, autocommit=False, autoflush=False)
    monkeypatch.setattr(svc_propositions, "SessionLocal", fabrique)
    with fabrique() as db:
        db.add(User(id=1, email="jardinier@example.invalid"))
        db.add(Potager(id=1, nom="Essai", proprietaire_id=1))
        for i, (nom, pepiniere) in enumerate((("serre", True), ("Planche salades", False), ("Planche courges", False),
                                              ("Planche tomates", False)), 1):
            db.add(Parcelle(nom=nom, nom_normalise=nom.lower().replace(" ", ""), ordre=i, actif=True, potager_id=1,
                            est_pepiniere=pepiniere, type_pepiniere="froide" if pepiniere else None))
        for nom, organe in (("salade", "végétatif"), ("carotte", "végétatif"), ("courgette", "reproducteur"),
                            ("tomate", "reproducteur"), ("aubergine", "reproducteur"), ("fenouil", "végétatif")):
            db.add(CultureConfig(nom=nom, type_organe_recolte=organe))
        db.commit()
    yield fabrique
    moteur.dispose()


def case(valeur, source="dite", **autres):
    return {"valeur": valeur, **autres, "source": source}


def op(type_, culture=None, parcelle=None, quantite=None, unite="plants", variete=None, jour=JOUR, **autres):
    o = {"type": type_, **autres}
    if culture:
        o["culture"] = culture
    if parcelle:
        o["parcelle"] = case(parcelle)
    if quantite is not None:
        o["quantite"] = case(quantite, unite=unite)
    if variete:
        o["variete"] = case(variete)
    if jour:
        o["date"] = case(jour.isoformat())
    return o


def proposer(operations, phrase="une phrase d'essai"):
    return preparer(CTX, operations, phrase, aujourd_hui=JOUR)


def noter(*operations, phrase="une phrase d'essai", au_bouton=True):
    """Proposition puis accord. Toutes les opérations doivent être prêtes et écrites."""
    p = proposer(list(operations), phrase)
    assert [o.sort for o in p.operations] == [PRETE] * len(operations), [o.motifs for o in p.operations]
    accord = confirmer(CTX, p.id, au_bouton=au_bouton)
    assert not accord.echecs and not accord.refus, (accord.echecs, accord.refus)
    return p, accord


def evenements(base, action=None):
    with base() as db:
        q = db.query(Evenement).order_by(Evenement.id)
        if action:
            q = q.filter(Evenement.type_action == action)
        return q.all()


def controler(base, *operations, ctx=CTX):
    with base() as db:
        return verifier(db, ctx, list(operations), JOUR)


def semis_en_serre(culture="tomate", variete=None, graines=20, jour=date(2026, 3, 1)):
    noter(op("semis", culture, "serre", graines, "graines", variete, jour))


def godets(culture="tomate", variete=None, plants=10, jour=date(2026, 4, 1), graines=20):
    semis_en_serre(culture, variete, graines, jour - timedelta(days=30))
    noter(op("mise_en_godet", culture, None, plants, "plants", variete, jour))


def plantation(culture, parcelle, plants, variete=None, jour=date(2026, 5, 1)):
    noter(op("plantation", culture, parcelle, plants, "plants", variete, jour, origine="achete"))


# ═════════════════════════════════════════════════════════════════════════════
# CA8 — un sort par opération
# ═════════════════════════════════════════════════════════════════════════════
def test_us394_ca8_chaque_operation_a_son_sort_et_aucune_n_en_bloque_une_autre(base):
    plantation("aubergine", "Planche tomates", 4)
    sorts = controler(base,
                      op("recolte", "aubergine", "Planche tomates", 3),
                      op("recolte", "fenouil", None, 2),
                      op("arrosage", parcelle="Planche salades", jour=JOUR + timedelta(days=2)))
    assert [s.sort for s in sorts] == [PRETE, A_PRECISER, IMPOSSIBLE]
    assert [s.rang for s in sorts] == [1, 2, 3]
    assert sorts[0].ecritures and not sorts[1].ecritures and not sorts[2].ecritures
    assert "fenouil" in sorts[1].motifs[0] and "à venir" in sorts[2].motifs[0]
    assert {c["libelle"].split(" · ")[0] for c in sorts[1].choix} == {"aubergine"}     # les choix réels du potager


def test_us394_gherkin_les_aubergines_sont_notees_le_fenouil_reste_a_preciser(base):
    plantation("aubergine", "Planche tomates", 4)
    p = proposer([op("recolte", "aubergine", None, 3), op("recolte", "fenouil", None, 1)])
    accord = confirmer(CTX, p.id, au_bouton=True)
    assert accord.ecrites == [1] and accord.non_pretes == [2]
    assert [e.culture for e in evenements(base, "recolte")] == ["aubergine"]
    assert [o.etat for o in lire(CTX, p.id).operations] == [ECRITE, EN_ATTENTE]   # rien ne disparaît


def test_us394_gherkin_une_parcelle_non_dite_n_est_pas_inventee(base):
    s = controler(base, op("semis", "salade", None, 30, "graines"))[0]
    assert s.sort == A_PRECISER and s.motifs == ["Semé où ?"]
    assert [c["valeur"] for c in s.choix] == ["serre", "Planche salades", "Planche courges", "Planche tomates"]


def test_us394_gherkin_les_recoltes_successives_d_une_reproductrice(base):
    plantation("courgette", "Planche courges", 4)
    noter(op("recolte", "courgette", None, 2, "kg", jour=date(2026, 6, 1)))
    noter(op("recolte", "courgette", None, 3, "kg", jour=date(2026, 6, 10)))
    assert [e.quantite for e in evenements(base, "recolte")] == [2, 3]


def test_us394_ca8_une_parcelle_creee_par_la_demande_sert_aux_operations_suivantes(base):
    sorts = controler(base, op("semis", "salade", "Carré neuf", 30, "graines"),
                      {"type": "creer_parcelle", "parcelle": case("Carré neuf"), "superficie_m2": 4})
    assert [s.sort for s in sorts] == [PRETE, PRETE]


def test_us394_ca8_un_type_inconnu_ou_une_operation_illisible_se_dit(base):
    sorts = controler(base, {"type": "danse"}, "n'importe quoi")
    assert [s.sort for s in sorts] == [IMPOSSIBLE, IMPOSSIBLE] and all(s.motifs for s in sorts)


def test_us394_ca8_un_lecteur_ne_peut_rien_ecrire(base):
    s = controler(base, op("arrosage", parcelle="serre"), ctx=TenantContext(user_id=1, potager_id=1, role="lecteur"))[0]
    assert s.sort == IMPOSSIBLE and s.motifs


# ═════════════════════════════════════════════════════════════════════════════
# CA9 — aucun contrôle ne reçoit la phrase
# ═════════════════════════════════════════════════════════════════════════════
def test_us394_ca9_les_modules_ne_lisent_aucun_texte_par_mots_cles_ni_expression_reguliere():
    interdits = ("re", "regex", "llm", "app.services.normalisation_gestes", "utils.validation",
                 "app.services.interpreteur_commandes", "app.services.vocabulaire_parcelle")
    assert {p.name for p in MODULES} >= {"contrat.py", "etat.py", "verification.py", "proposition.py"}
    for chemin in MODULES:
        for noeud in ast.walk(ast.parse(chemin.read_text(encoding="utf-8"))):
            noms = ([a.name for a in noeud.names] if isinstance(noeud, ast.Import)
                    else [noeud.module, *(f"{noeud.module}.{a.name}" for a in noeud.names)]
                    if isinstance(noeud, ast.ImportFrom) else [])
            for nom in noms:
                if chemin.name == "moteur.py" and nom in ("llm", "llm.passerelle"):
                    continue                  # [US-395] le moteur appelle le modèle par la passerelle, et par elle seule
                assert not any(nom == i or nom.startswith(i + ".") for i in interdits), f"{chemin.name} : {nom}"


def test_us394_ca9_aucun_controle_ne_recoit_la_phrase():
    for module in (verification, etat):
        for nom, fonction in inspect.getmembers(module, inspect.isfunction):
            if fonction.__module__ == module.__name__ and not nom.startswith("_texte"):
                assert not {"phrase", "texte", "message"} & set(inspect.signature(fonction).parameters), nom


def test_us394_ca9_les_services_d_ecriture_ne_recoivent_pas_la_phrase_qui_reste_la_trace(base, monkeypatch):
    recus = []
    original = svc_gestes.enregistrer_gestes

    def espion(db, ctx, items, texte, *a, **k):
        recus.append(texte)
        return original(db, ctx, items, texte, *a, **k)

    monkeypatch.setattr(svc_gestes, "enregistrer_gestes", espion)
    phrase = "j'ai semé des godets en pépinière, vendus, perdus"      # des mots que les anciens chemins liraient
    noter(op("semis", "salade", "Planche salades", 1, "sachet"), phrase=phrase)
    ecrit = evenements(base)[0]
    assert recus == [None]
    assert (ecrit.type_action, ecrit.unite, ecrit.texte_original) == ("semis", "sachets", phrase)      # « sachets » : la graphie d'unité du carnet (US-402)


def test_us394_ca9_la_phrase_ne_change_ni_le_sort_ni_ce_qui_sera_ecrit(base):
    operations = [op("semis", "salade", "Planche salades", 1, "sachet")]
    a, b = proposer(operations, "blabla"), proposer(operations, "tout arraché, fini, 40 kg sur la serre")
    with base() as db:
        contenus = [o.contenu["sort"] for o in db.query(OperationProposee).order_by(OperationProposee.id)]
    assert contenus[0] == contenus[1] and a.operations[0].sort == b.operations[0].sort == PRETE


# ═════════════════════════════════════════════════════════════════════════════
# CA10 — rien n'est remplacé, complété ni effacé
# ═════════════════════════════════════════════════════════════════════════════
def test_us394_ca10_les_valeurs_dites_sont_ecrites_telles_quelles(base):
    plantation("tomate", "Planche tomates", 6, "cerise")
    plantation("tomate", "Planche tomates", 6, "noire")
    p, _ = noter(op("recolte", "tomate", "Planche tomates", 3, "bottes", jour=date(2026, 6, 12)))
    e = evenements(base, "recolte")[0]
    assert (e.quantite, e.unite, e.variete, e.date.date()) == (3, "bottes", None, date(2026, 6, 12))
    assert "noté sans variété" in p.operations[0].signalements[0]


def test_us394_ca10_un_nom_du_carnet_s_ecrit_comme_au_carnet_et_rien_d_autre(base):
    plantation("tomate", "Planche tomates", 6, "Cœur de bœuf")
    noter(op("recolte", "Tomates", "planche tomates", 2, "kg", "coeur de boeuf"))
    e = evenements(base, "recolte")[0]
    assert (e.culture, e.variete, e.quantite) == ("tomate", "Cœur de bœuf", 2)


def test_us394_ca10_poids_et_nombre_sur_une_recolte_qui_arrache_le_nombre_seul_note_et_annonce(base):
    plantation("carotte", "Planche salades", 40)
    recolte = op("recolte", "carotte", None, 28, "plants") | {"poids": case(2.5, unite="kg")}
    p, _ = noter(recolte)
    assert "kg" not in p.operations[0].lignes[0] and "28 plants" in p.operations[0].lignes[0]
    assert [(e.quantite, e.unite) for e in evenements(base, "recolte")] == [(28, "plants")]


def test_us394_ca10_poids_et_nombre_sur_une_reproductrice_les_deux_notes(base):
    plantation("courgette", "Planche courges", 4)
    p, _ = noter(op("recolte", "courgette", None, 5, "pièces") | {"poids": case(2, unite="kg")})
    assert "2 kg" in p.operations[0].lignes[0]
    assert sorted((e.quantite, e.unite) for e in evenements(base, "recolte")) == [(2, "kg"), (5, "pièces")]


def test_us394_ca10_une_valeur_dite_inconnue_et_remplie_se_demande(base):
    s = controler(base, {"type": "semis", "culture": "salade", "parcelle": case("serre", "inconnue")})[0]
    assert s.sort == A_PRECISER


def test_us394_ca10_un_nom_de_parcelle_voisin_n_est_pas_corrige(base):
    s = controler(base, op("arrosage", parcelle="Planche salade rouge"))[0]
    assert s.sort == A_PRECISER and "n'existe pas" in s.motifs[0]


def test_us394_ca10_le_poids_d_une_perte_va_a_la_note(base):
    plantation("salade", "Planche salades", 10)
    noter(op("perte", "salade", None, 2, touche="en_place") | {"poids": case(1, unite="kg")})
    assert evenements(base, "perte")[0].commentaire == "poids : 1 kg"


# ═════════════════════════════════════════════════════════════════════════════
# CA11 — récolte au-delà du stock, ou stock inconnu
# ═════════════════════════════════════════════════════════════════════════════
def test_us394_ca11_une_recolte_au_dela_du_stock_est_prete_et_signalee(base):
    plantation("salade", "Planche salades", 3)
    s = controler(base, op("recolte", "salade", "Planche salades", 9))[0]
    assert s.sort == PRETE and s.signalements
    noter(op("recolte", "salade", "Planche salades", 9))
    assert evenements(base, "recolte")[0].quantite == 9


def test_us394_ca11_une_recolte_au_stock_inconnu_est_prete_et_signalee(base):
    noter(op("semis", "carotte", "Planche salades", 1, "sachet", jour=date(2026, 3, 1)))
    s = controler(base, op("recolte", "carotte", "Planche salades", 5))[0]
    assert s.sort == PRETE and any("pas sûr" in m or "Aucun pied" in m for m in s.signalements)


# ═════════════════════════════════════════════════════════════════════════════
# CA12 — rien sans accord
# ═════════════════════════════════════════════════════════════════════════════
def test_us394_ca12_preparer_n_ecrit_rien(base):
    proposer([op("semis", "salade", "serre", 30, "graines"), {"type": "creer_parcelle", "parcelle": case("Carré neuf")},
              {"type": "note_carnet", "note": "je n'arrose que le soir"},
              {"type": "rappel", "note": "acheter des graines", "date": case("2026-07-01")}])
    with base() as db:
        assert not db.query(Evenement).count() and db.query(Parcelle).count() == 4
        assert not db.query(FaitCarnet).count() and not db.query(Rappel).count()
        assert db.query(OperationProposee).count() == 4


def test_us394_ca12_une_annulation_n_est_executee_qu_au_bouton(base):
    _, accord = noter(op("arrosage", parcelle="serre"))
    geste = f"G{accord.evenement_ids[0]}"
    p = proposer([{"type": "annulation", "cibles": [geste]}])
    assert p.operations[0].au_bouton

    a_l_ecrit = confirmer(CTX, p.id)
    assert a_l_ecrit.au_bouton == [1] and not a_l_ecrit.ecrites and len(evenements(base)) == 1
    assert lire(CTX, p.id).etat == EN_ATTENTE

    assert confirmer(CTX, p.id, au_bouton=True).ecrites == [1]
    assert not evenements(base)


def test_us394_ca12_un_renoncement_ferme_la_proposition(base):
    p = proposer([op("arrosage", parcelle="serre")])
    assert abandonner(CTX, p.id) and not abandonner(CTX, p.id)
    assert confirmer(CTX, p.id, au_bouton=True).refus and not evenements(base)
    assert lire(CTX, p.id).operations[0].etat == ABANDONNEE


def test_us394_ca12_une_proposition_expiree_n_ecrit_rien(base):
    p = proposer([op("arrosage", parcelle="serre")])
    accord = confirmer(CTX, p.id, au_bouton=True, maintenant=datetime.utcnow() + timedelta(days=1))
    assert "expiré" in accord.refus and not evenements(base) and lire(CTX, p.id).etat == "perimee"


def test_us394_ca12_un_autre_jardinier_ne_confirme_pas(base):
    p = proposer([op("arrosage", parcelle="serre")])
    autre = TenantContext(user_id=2, potager_id=1, role="owner")
    assert lire(autre, p.id) is None and confirmer(autre, p.id, au_bouton=True).refus
    assert not abandonner(autre, p.id) and not evenements(base)


def test_us394_la_purge_efface_la_proposition_et_ses_operations(base):
    proposer([op("arrosage", parcelle="serre")])
    assert svc_propositions.purger(datetime.utcnow() + timedelta(days=40)) == 1
    with base() as db:
        assert not db.query(Proposition).count()


# ═════════════════════════════════════════════════════════════════════════════
# CA13 — une fois, et une seule
# ═════════════════════════════════════════════════════════════════════════════
def test_us394_ca13_confirmer_deux_fois_ne_cree_pas_de_doublon(base):
    p, _ = noter(op("arrosage", parcelle="serre"), op("arrosage", parcelle="Planche salades"))
    deux = confirmer(CTX, p.id, au_bouton=True)
    assert deux.refus and deux.deja_ecrites == [1, 2] and len(evenements(base)) == 2
    assert lire(CTX, p.id).etat == "confirmee"


def test_us394_ca13_l_echec_d_une_operation_laisse_passer_les_autres_et_la_reprise_ne_double_rien(base, monkeypatch):
    p = proposer([op("arrosage", parcelle="serre"), op("paillage", parcelle="Planche salades"),
                  op("desherbage", parcelle="Planche courges")])
    original = svc_gestes.enregistrer_gestes

    def en_panne(db, ctx, items, texte, *a, **k):
        if items[0]["action"] == "paillage":
            raise RuntimeError("panne simulée")
        return original(db, ctx, items, texte, *a, **k)

    monkeypatch.setattr(svc_gestes, "enregistrer_gestes", en_panne)
    premier = confirmer(CTX, p.id, au_bouton=True)
    assert premier.ecrites == [1, 3] and premier.echecs == {2: "panne simulée"}
    assert [o.etat for o in lire(CTX, p.id).operations] == [ECRITE, ECHOUEE, ECRITE]
    assert lire(CTX, p.id).confirmable

    monkeypatch.setattr(svc_gestes, "enregistrer_gestes", original)
    reprise = confirmer(CTX, p.id, au_bouton=True)
    assert reprise.ecrites == [2] and reprise.deja_ecrites == [1, 3]
    assert sorted(e.type_action for e in evenements(base)) == ["arrosage", "desherbage", "paillage"]
    assert lire(CTX, p.id).etat == "confirmee"


def test_us394_ca13_une_operation_qui_echoue_a_mi_chemin_ne_laisse_rien(base, monkeypatch):
    p = proposer([{"type": "creer_parcelle", "parcelle": case("Tunnel"), "pepiniere": "chaude"}])

    def en_panne(*_a, **_k):
        raise RuntimeError("panne après la création")

    original = svc_parcelles.modifier_parcelle
    monkeypatch.setattr(svc_parcelles, "modifier_parcelle", en_panne)
    assert confirmer(CTX, p.id, au_bouton=True).echecs
    with base() as db:
        assert not db.query(Parcelle).filter(Parcelle.nom == "Tunnel").count()

    monkeypatch.setattr(svc_parcelles, "modifier_parcelle", original)
    assert confirmer(CTX, p.id, au_bouton=True).ecrites == [1]
    with base() as db:
        tunnel = db.query(Parcelle).filter(Parcelle.nom == "Tunnel").one()
        assert tunnel.est_pepiniere and tunnel.type_pepiniere == "chaude"


def test_us394_ca13_une_operation_annulee_ne_laisse_aucune_action_menee(base, monkeypatch, memoire_compagnon):
    p = proposer([op("arrosage", parcelle="serre")])

    def en_panne(*_a, **_k):
        raise RuntimeError("panne après l'écriture du geste")

    original = proposition._completer
    monkeypatch.setattr(proposition, "_completer", en_panne)
    assert confirmer(CTX, p.id, au_bouton=True).echecs == {1: "panne après l'écriture du geste"}
    with memoire_compagnon() as db:
        assert not db.query(ActionMenee).count()
    assert not evenements(base)

    monkeypatch.setattr(proposition, "_completer", original)
    assert confirmer(CTX, p.id, au_bouton=True).ecrites == [1]
    with memoire_compagnon() as db:
        assert db.query(ActionMenee).count() == 1


def test_us394_ca13_le_potager_a_change_depuis_la_proposition_l_operation_le_dit(base):
    p = proposer([{"type": "creer_parcelle", "parcelle": case("Verger")}])
    with base() as db:
        svc_parcelles.creer_parcelle(db, CTX, "Verger")
        db.commit()
    accord = confirmer(CTX, p.id, au_bouton=True)
    assert "existe déjà" in accord.echecs[1]
    with base() as db:
        assert db.query(Parcelle).filter(Parcelle.nom == "Verger").count() == 1


# ═════════════════════════════════════════════════════════════════════════════
# CA14 — godets écrits, plants sortis de leur lot
# ═════════════════════════════════════════════════════════════════════════════
def lots(base):
    with base() as db:
        return calcul_lots_pepiniere(db, None, potager_id=1)


def test_us394_ca14_une_mise_en_godet_confirmee_est_ecrite(base):
    godets("tomate", "cerise", 10)
    e = evenements(base, "mise_en_godet")[0]
    assert (e.nb_plants_godets, e.variete) == (10, "cerise") and e.origine_graines_id
    assert lots(base)[0]["stock_residuel_godet"] == 10


def test_us394_ca14_des_plants_pris_dans_un_lot_designe_en_sortent(base):
    godets("tomate", "cerise", 10, graines=10)
    godets("tomate", "cerise", 8, jour=date(2026, 4, 5))
    premier, second = sorted(lots(base), key=lambda x: x["semis_id"])
    ambigu = controler(base, op("plantation", "tomate", "Planche tomates", 3))[0]
    assert ambigu.sort == A_PRECISER and len([c for c in ambigu.choix if c["case"] == "cibles"]) == 2

    noter(op("plantation", "tomate", "Planche tomates", 3, cibles=[f"L{second['semis_id']}"], origine="godets"))
    restes = {x["semis_id"]: x["stock_residuel_godet"] for x in lots(base)}
    assert restes == {premier["semis_id"]: 10, second["semis_id"]: 5}


def test_us394_ca14_des_plants_achetes_ne_sont_rattaches_a_aucun_lot_et_la_limite_du_stock_est_signalee(base):
    godets("tomate", "cerise", 10)
    p, _ = noter(op("plantation", "tomate", "Planche tomates", 4, "plants", "cerise", date(2026, 5, 1), origine="achete"))
    assert evenements(base, "plantation")[0].source_evenement_ids is None
    assert "calcul du stock" in p.operations[0].signalements[0]


def test_us394_une_sortie_sans_variete_entre_deux_varietes_se_demande(base):
    godets("tomate", "cerise", 10, graines=10)
    godets("tomate", "noire", 6, graines=6)
    s = controler(base, op("perte", "tomate", None, 1, touche="godets"))[0]
    assert s.sort == A_PRECISER and len(s.choix) == 2


def test_us394_ca14_plus_de_godets_que_de_graines_est_impossible(base):
    semis_en_serre("tomate", None, 5)
    s = controler(base, op("mise_en_godet", "tomate", None, 9))[0]
    assert s.sort == IMPOSSIBLE and "graine" in s.motifs[0]


# ═════════════════════════════════════════════════════════════════════════════
# CA5, CA6, CA7 à l'écriture
# ═════════════════════════════════════════════════════════════════════════════
def test_us394_ca5_en_place_et_en_godets_sans_rien_pour_departager(base):
    godets("tomate", "cerise", 10)
    plantation("tomate", "Planche tomates", 4, "cerise")
    s = controler(base, op("perte", "tomate", None, 1, touche="inconnu"))[0]
    assert s.sort == A_PRECISER and {c["valeur"][0] for c in s.choix} == {"C", "L"}
    noter(op("perte", "tomate", None, 1, touche="godets"))
    assert evenements(base, "perte_godet") and not evenements(base, "perte")


def test_us394_ca6_deux_semis_de_la_meme_culture_sont_termines_ensemble_jamais_un_seul(base):
    noter(op("semis", "carotte", "Planche salades", 1, "sachet", jour=date(2026, 3, 1)))
    noter(op("semis", "carotte", "Planche salades", 1, "sachet", jour=date(2026, 4, 1)))
    with base() as db:
        cibles = [c.id for c in etat.lire(db, CTX, JOUR).cultures]
    assert len(cibles) == 2
    seul = controler(base, op("fin_culture", "carotte", cibles=cibles[:1]))[0]
    assert seul.sort == A_PRECISER
    noter(op("fin_culture", "carotte", cibles=cibles))
    with base() as db:
        assert not etat.lire(db, CTX, JOUR).cultures


def test_us394_ca7_un_don_sort_des_godets_sans_etre_une_vente(base):
    godets("tomate", "cerise", 10)
    noter(op("vendu", "tomate", None, 2))
    noter(op("don", "tomate", None, 3, destinataire="Marie", motif="trop de plants"))
    don = evenements(base, "vendu")[1]
    assert (don.est_don, don.destinataire, don.motif) == (True, "Marie", "trop de plants")
    lot = lots(base)[0]
    assert (lot["nb_vendus"], lot["nb_donnes"], lot["stock_residuel_godet"]) == (2, 3, 5)
    with base() as db:
        godet = calcul_godets(db, potager_id=1)["tomate (cerise)"]
        par_culture = calcul_godets_par_culture(db, "tomate", potager_id=1)[0]
        cycle = svc_evenements.cycle_vie_culture(db, CTX, "tomate", "cerise")
    for vue in (godet, par_culture):
        assert (vue["nb_vendus"], vue["nb_donnes"], vue["stock_residuel_godet"]) == (2, 3, 5)
    assert [v.quantite for v in cycle["ventes"]] == [2]
    assert [v.quantite for v in cycle["dons"]] == [3]


def test_us394_ca7_l_historique_lit_don_et_les_ventes_ne_le_comptent_pas(base):
    godets("tomate", "cerise", 10)
    noter(op("vendu", "tomate", None, 2))
    noter(op("don", "tomate", None, 3))
    with base() as db:
        lus = {a: [e.quantite for e in svc_evenements.lister_evenements(db, CTX, action=a)[1]] for a in ("vendu", "don")}
        ensemble = svc_evenements.lister_evenements(db, CTX, action="vendu,don")[0]
    assert lus == {"vendu": [2], "don": [3]} and ensemble == 2


# ═════════════════════════════════════════════════════════════════════════════
# Les autres opérations de la fiche, écrites pour de bon
# ═════════════════════════════════════════════════════════════════════════════
def test_us394_une_correction_change_la_seule_valeur_dite(base):
    plantation("courgette", "Planche courges", 4)
    _, accord = noter(op("recolte", "courgette", None, 4, "kg", jour=date(2026, 6, 1)))
    noter({"type": "correction", "cibles": [f"G{accord.evenement_ids[0]}"], "poids": case(3, unite="kg")})
    e = evenements(base, "recolte")[0]
    assert (e.quantite, e.unite, e.date.date()) == (3, "kg", date(2026, 6, 1))


def test_us394_une_correction_sans_geste_designe_propose_les_derniers(base):
    noter(op("arrosage", parcelle="serre"))
    s = controler(base, {"type": "correction", "poids": case(3, unite="kg")})[0]
    assert s.sort == A_PRECISER and s.choix and s.choix[0]["valeur"].startswith("G")


def test_us394_note_rappel_observation_et_parcelle_modifiee(base):
    noter({"type": "note_carnet", "note": "je n'arrose que le soir"},
          {"type": "rappel", "note": "acheter des graines", "date": case("2026-07-01")},
          {"type": "observation", "note": "des pucerons", "parcelle": case("serre")},
          {"type": "modifier_parcelle", "parcelle": case("Planche salades"), "nouveau_nom": "Carré nord",
           "superficie_m2": 6})
    with base() as db:
        assert db.query(FaitCarnet).one().texte == "je n'arrose que le soir"
        assert db.query(Rappel).count() == 1
        assert db.query(Parcelle).filter(Parcelle.nom == "Carré nord").one().superficie_m2 == 6
    assert evenements(base, "observation")[0].commentaire


def test_us394_levee_deplacement_et_cloture_d_un_lot(base):
    semis_en_serre("tomate", "cerise", 20)
    noter(op("levee", "tomate", None, 15, jour=date(2026, 3, 10)))
    noter(op("mise_en_godet", "tomate", None, 10, jour=date(2026, 4, 1)))
    refuse = controler(base, op("deplacement", "tomate", "Planche tomates"))[0]
    assert refuse.sort == IMPOSSIBLE and "pépinière" in refuse.motifs[0]
    noter({"type": "creer_parcelle", "parcelle": case("Chassis"), "pepiniere": "froide"})
    noter(op("deplacement", "tomate", "Chassis", jour=date(2026, 4, 2)))
    assert lots(base)[0]["emplacement"]["nom"] == "Chassis"
    noter(op("cloture_lot", "tomate", jour=date(2026, 5, 1)))
    lot = lots(base)[0]
    assert lot["cloture"] and lot["stock_residuel_godet"] == 0


def test_us394_les_refus_sans_cible_posent_une_question(base):
    sorts = controler(base, {"type": "note_carnet"}, {"type": "rappel"}, {"type": "creer_parcelle"},
                      {"type": "modifier_parcelle", "parcelle": case("serre")}, {"type": "recolte"},
                      {"type": "deplacement"}, {"type": "cloture_lot"}, {"type": "mise_en_godet"},
                      {"type": "plantation"}, {"type": "semis"}, {"type": "levee"}, {"type": "perte"},
                      {"type": "observation"}, op("recolte", "salade", None, "beaucoup"))
    assert {s.sort for s in sorts} == {A_PRECISER}, [(s.type, s.sort, s.motifs) for s in sorts if s.sort != A_PRECISER]


# ═════════════════════════════════════════════════════════════════════════════
# CA20 — la saison, écrite par les fiches
# ═════════════════════════════════════════════════════════════════════════════
def test_us394_ca20_la_saison_entiere_s_ecrit_et_la_limite_du_stock_est_nommee(monkeypatch):
    """Les 135 étapes sur SQLite, avec le référentiel des cultures réduit à ce qui décide : la récolte arrache-t-elle ?"""
    from tools.creer_potager_test_neuf import creer_ou_reinitialiser
    from tools.jeu_evaluation import conditions, ecriture, saison

    moteur = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=moteur)
    fabrique = sessionmaker(bind=moteur, autocommit=False, autoflush=False)
    monkeypatch.setattr(svc_propositions, "SessionLocal", fabrique)
    etapes = saison.charger()
    vegetatives = set(saison.complement()["vegetatives"])
    cultures = {e["culture"] for x in etapes for e in x.effets if e.get("culture")}
    jour = date(2026, 11, 30)
    with conditions.figees(jour):
        with fabrique() as db:
            neuf = creer_ou_reinitialiser(db, email="saison@example.invalid", url_base="base de test",
                                          nom_potager="Rejeu test")
            for nom in sorted(cultures):
                organe = "végétatif" if saison.cle(nom) in {saison.cle(v) for v in vegetatives} else "reproducteur"
                db.add(CultureConfig(nom=nom, type_organe_recolte=organe))
            db.query(Parcelle).filter(Parcelle.potager_id == neuf.potager_id).delete()
            db.commit()
        ctx = TenantContext(user_id=neuf.utilisateur_id, potager_id=neuf.potager_id, role="owner")
        potager = saison.Potager(ctx, fabrique)
        joueur = ecriture.Joueur(ctx, potager, jour)
        resultats = [joueur.jouer(etape) for etape in etapes]
    bilan = ecriture.limites(resultats, etapes)
    assert bilan["étapes non écrites comme attendu"] == "aucune"
    assert all(r.verdict == saison.CONFORME for r in resultats)
    assert bilan["étapes faussées par le calcul du stock"].startswith("75 (")
    moteur.dispose()


def test_us394_ca20_une_etape_manquee_est_nommee_avec_son_fait():
    from tools.jeu_evaluation import ecriture, saison

    etapes = saison.charger()[:1]
    manquee = saison.Resultat(1, "m", "a", motifs=["recolte impossible : un fait"])
    assert ecriture.limites([manquee], etapes)["étapes non écrites comme attendu"] == "1 (recolte impossible : un fait)"
