"""[US-395] Le moteur court : préparer, préciser et confirmer dans une seule conversation suivie.

Modèle FACTICE : chaque test écrit lui-même les réponses du modèle. Aucun appel payant. Une base SQLite neuve par test.
Les phrases sont inventées pour ces tests (CA20) : le moteur ne les lit pas, seul le modèle factice décide.
"""
import ast
import json
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.services.compagnon import conversations as svc_conversations
from app.services.compagnon import propositions as svc_propositions
from app.services.context import TenantContext
from app.services.operations import contrat, etat, moteur, proposition, verification
from database.db import Base
from database.models import (CultureConfig, EchangeConversation, Evenement, Parcelle, Potager, Proposition, User)
from llm import passerelle

CTX = TenantContext(user_id=1, potager_id=1, role="owner")
RACINE = Path(__file__).resolve().parents[1]
JOUR = date(2026, 6, 15)
T0 = datetime(2026, 6, 15, 8, 0)      # UTC : 10 h chez le jardinier

#: Les phrases des tests, toutes de ce fichier.
P = {
    "geste": "gloubi boulga numéro un",
    "autre": "gloubi boulga numéro deux",
    "oui": "tope là camarade",
    "rectif": "ah non, pas tant que ça",
    "lieu": "du côté du fond",
    "stop": "laisse tomber tout ça",
    "question": "dis donc, une petite curiosité",
}


# ═════════════════════════════════════════════════════════════════════════════
# Le potager et le modèle factice
# ═════════════════════════════════════════════════════════════════════════════
@pytest.fixture
def base(monkeypatch):
    moteur_sql = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=moteur_sql)
    fabrique = sessionmaker(bind=moteur_sql, autocommit=False, autoflush=False)
    monkeypatch.setattr(svc_propositions, "SessionLocal", fabrique)
    monkeypatch.setattr(svc_conversations, "SessionLocal", fabrique)
    with fabrique() as db:
        db.add(User(id=1, email="jardinier@example.invalid"))
        db.add(Potager(id=1, nom="Essai", proprietaire_id=1))
        for i, (nom, pepiniere) in enumerate((("serre", True), ("Planche nord", False), ("Planche sud", False)), 1):
            db.add(Parcelle(nom=nom, nom_normalise=nom.lower().replace(" ", ""), ordre=i, actif=True, potager_id=1,
                            est_pepiniere=pepiniere, type_pepiniere="froide" if pepiniere else None, superficie_m2=6))
        for nom, organe in (("poireau", "végétatif"), ("chou", "végétatif"), ("petit pois", "reproducteur"),
                            ("tomate", "reproducteur")):
            db.add(CultureConfig(nom=nom, type_organe_recolte=organe))
        db.commit()
    yield fabrique
    moteur_sql.dispose()


class ModeleFactice:
    """Rend les réponses dans l'ordre où le test les donne, et garde ce qu'il a reçu."""

    def __init__(self):
        self.reponses: list = []
        self.recus: list[dict] = []

    def dit(self, *reponses) -> None:
        self.reponses += reponses

    def __call__(self, **kwargs):
        self.recus.append(kwargs)
        assert self.reponses, "un appel de plus que prévu"
        reponse = self.reponses.pop(0)
        if isinstance(reponse, Exception):
            raise reponse
        return reponse


@pytest.fixture
def modele(monkeypatch):
    factice = ModeleFactice()
    monkeypatch.setattr(passerelle, "appeler_chat_outils", factice)
    return factice


def reponse(*appels, statut="ok", texte=""):
    return passerelle.ReponseOutils(
        texte=texte, modele="factice", appel_type="lecture", statut=statut,
        appels=tuple(passerelle.AppelOutil(nom, args, True, f"abcde{n:04d}", json.dumps(args))
                     for n, (nom, args) in enumerate(appels)))


def noter(*operations):
    return (contrat.NOTER, {"operations": list(operations)})


ACCORD = (contrat.ACCORDER, {})
HORS = (contrat.HORS_CARNET, {"nature": "question"})


def abandon(*numeros):
    return (contrat.ABANDONNER, {"operations": list(numeros)} if numeros else {})


def demander(question):
    return (contrat.DEMANDER, {"question": question})


def case(valeur, source="dite", **autres):
    return {"valeur": valeur, **autres, "source": source}


def op(type_, culture=None, parcelle=None, quantite=None, unite="plants", jour=JOUR, **autres):
    o = {"type": type_, **autres}
    if culture:
        o["culture"] = culture
    if parcelle:
        o["parcelle"] = case(parcelle)
    if quantite is not None:
        o["quantite"] = case(quantite, unite=unite)
    if jour:
        o["date"] = case(jour.isoformat())
    return o


def dire(phrase, secondes=0, **kw):
    return moteur.traiter(CTX, phrase, canal="pwa", maintenant=T0 + timedelta(seconds=secondes), **kw)


def evenements(base, action=None):
    with base() as db:
        q = db.query(Evenement).order_by(Evenement.id)
        if action:
            q = q.filter(Evenement.type_action == action)
        return q.all()


def poser(base, action, culture, parcelle=None, quantite=None, unite="plants", jour=date(2026, 5, 1), **autres):
    """Un geste déjà au carnet, posé directement."""
    with base() as db:
        pid = db.query(Parcelle.id).filter(Parcelle.nom == parcelle).scalar() if parcelle else None
        e = Evenement(potager_id=1, type_action=action, culture=culture, parcelle_id=pid, quantite=quantite,
                      unite=unite, date=datetime.combine(jour, datetime.min.time()), **autres)
        db.add(e)
        db.commit()
        return e.id


def en_attente(base):
    with base() as db:
        return db.query(Proposition).filter(Proposition.etat == "en_attente").all()


PLANTATION = op("plantation", "poireau", "Planche nord", 6, origine="achete")
ARROSAGE = op("arrosage", parcelle="Planche sud")
DESHERBAGE = op("desherbage", parcelle="Planche sud")
SEMIS_SANS_LIEU = op("semis", "poireau", quantite=12, unite="graines")


# ═════════════════════════════════════════════════════════════════════════════
# Les scénarios de l'US
# ═════════════════════════════════════════════════════════════════════════════
def test_us395_gherkin_le_oui_porte_sur_la_demande_en_preparation(base, modele):
    modele.dit(reponse(noter(PLANTATION)), reponse(ACCORD))
    prepare = dire(P["geste"])
    assert prepare.nature == moteur.DEMANDE and [o.sort for o in prepare.operations] == ["prete"]
    assert not prepare.ecrites and evenements(base) == []

    accord = dire(P["oui"], 1)
    assert accord.nature == moteur.ACCORD and len(accord.ecrites) == 1
    assert [(e.type_action, e.culture, e.quantite) for e in evenements(base)] == [("plantation", "poireau", 6)]
    assert accord.demande_id is None and accord.operations == [] and en_attente(base) == []


def test_us395_gherkin_une_correction_ne_touche_que_l_operation_visee(base, modele):
    poser(base, "plantation", "chou", "Planche nord", 8)
    perte = op("perte", "chou", "Planche nord", 5, touche="en_place")
    modele.dit(reponse(noter(ARROSAGE, perte)),
               reponse(noter({**perte, "quantite": case(3, unite="plants"), "reprend": 2})))
    premier = dire(P["geste"])
    corrige = dire(P["rectif"], 1)

    assert corrige.nature == moteur.DEMANDE and corrige.demande_id != premier.demande_id
    assert corrige.operations[0].lignes == premier.operations[0].lignes
    assert "3 plants" in corrige.operations[1].lignes[0]
    assert [e.type_action for e in evenements(base)] == ["plantation"]        # rien avant un nouvel accord

    modele.dit(reponse(ACCORD))
    dire(P["oui"], 2)
    assert [(e.type_action, e.quantite) for e in evenements(base, "perte")] == [("perte", 3)]
    assert len(evenements(base, "arrosage")) == 1


def test_us395_gherkin_une_operation_a_preciser_n_en_bloque_pas_une_autre(base, modele):
    modele.dit(reponse(noter(DESHERBAGE, SEMIS_SANS_LIEU)), reponse(demander("Sur quelle planche ?")),
               reponse(ACCORD))
    prepare = dire(P["geste"])
    assert [o.sort for o in prepare.operations] == ["prete", "a_preciser"]
    assert prepare.question == "Sur quelle planche ?" and prepare.operations[1].choix

    accord = dire(P["oui"], 1)
    assert [e.type_action for e in evenements(base)] == ["desherbage"]
    assert [(o.type, o.sort) for o in accord.operations] == [("semis", "a_preciser")]
    assert accord.question and moteur.AVIS_RESTE in accord.avis


def test_us395_gherkin_recolte_suivante_d_une_reproductrice_semee_en_pleine_terre(base, modele):
    poser(base, "semis", "petit pois", "Planche nord", 40, "graines")
    poser(base, "recolte", "petit pois", "Planche nord", 0.5, "kg", date(2026, 6, 1))
    with base() as db:
        avant = [(c.id, c.restant) for c in etat.lire(db, CTX, JOUR).cultures]
    recolte = op("recolte", "petit pois", "Planche nord", cibles=[avant[0][0]])
    recolte["poids"] = case(1, unite="kg")
    modele.dit(reponse(noter(recolte)), reponse(ACCORD))
    dire(P["geste"])
    dire(P["oui"], 1)

    assert sum(e.quantite for e in evenements(base, "recolte")) == 1.5
    with base() as db:
        assert [(c.id, c.restant) for c in etat.lire(db, CTX, JOUR).cultures] == avant


def test_us395_gherkin_accord_trop_tardif(base, modele):
    modele.dit(reponse(noter(PLANTATION)), reponse(ACCORD))
    dire(P["geste"])
    tard = dire(P["oui"], 61)
    assert tard.nature == moteur.PERIMEE and moteur.AVIS_PERIMEE in tard.avis
    assert evenements(base) == [] and tard.operations == [] and en_attente(base) == []
    assert "périmée" in modele.recus[-1]["message_utilisateur"]


# ═════════════════════════════════════════════════════════════════════════════
# Lire (CA1 à CA3)
# ═════════════════════════════════════════════════════════════════════════════
def test_us395_ca1_le_modele_recoit_tout_ce_qui_situe_le_message(base, modele):
    poser(base, "plantation", "poireau", "Planche nord", 6)
    poser(base, "semis", "tomate", "serre", 20, "graines", date(2026, 4, 1))
    modele.dit(reponse(noter(ARROSAGE)), reponse(HORS))
    dire(P["geste"])
    dire(P["question"], 1)

    envoi = modele.recus[-1]["message_utilisateur"]
    for attendu in ("2026-06-15", "Planche nord, 6 m²", "serre, 6 m², pépinière froide", "CULTURES EN PLACE", "- C1 : poireau",
                    "LOTS EN PÉPINIÈRE", "- L2 : tomate", "DERNIERS GESTES NOTÉS", "- G1 : plantation",
                    "DERNIERS ÉCHANGES", P["geste"], "DEMANDE EN PRÉPARATION", "1. prête"):
        assert attendu in envoi, attendu
    assert envoi.endswith("LE JARDINIER DIT\n" + P["question"])

    appel = modele.recus[0]
    assert appel["appel_type"] == "lecture" and appel["reflexion"] == "low" and appel["reasoning"] is False
    assert [o["function"]["name"] for o in appel["outils"]] == ["noter", "accorder", "abandonner", "demander", "hors_carnet"]
    assert len(modele.recus) == 2                      # un seul modèle, un seul appel quand rien ne bloque


def test_us395_ca1_la_reflexion_demandee_part_vers_le_fournisseur(monkeypatch):
    client = MagicMock()
    client.chat.completions.create.return_value.choices = [MagicMock(message=MagicMock(content="", tool_calls=[]))]
    monkeypatch.setattr(passerelle, "_resoudre_client", lambda ctx, modele="": client)
    monkeypatch.setattr(passerelle, "_clore_appel", lambda *a: (0, 0, 0))
    passerelle.appeler_chat_outils(ctx=CTX, appel_type=passerelle.TYPE_LECTURE, outils=contrat.outils_lecture(),
                                   prompt_fixe="x", reasoning=False, reflexion="low")
    envoye = client.chat.completions.create.call_args.kwargs
    assert envoye["model"] == "mistral-large-4-0" and envoye["reasoning_effort"] == "low"


def test_us395_ca2_le_fait_est_rendu_une_fois_au_modele_qui_corrige(base, modele):
    modele.dit(reponse(noter(SEMIS_SANS_LIEU)),
               reponse(noter({**SEMIS_SANS_LIEU, "parcelle": case("Planche sud")})))
    r = dire(P["geste"])
    assert [o.sort for o in r.operations] == ["prete"] and len(modele.recus) == 2
    retour = modele.recus[1]["historique"]
    assert [m["role"] for m in retour] == ["assistant", "tool"]
    assert retour[1]["tool_call_id"] == retour[0]["tool_calls"][0]["id"]
    assert "à préciser" in retour[1]["content"] and "Planche nord" in retour[1]["content"]


def test_us395_ca2_un_seul_retour_puis_la_demande_est_montree_telle_quelle(base, modele):
    modele.dit(reponse(noter(SEMIS_SANS_LIEU)), reponse(noter(SEMIS_SANS_LIEU)))
    r = dire(P["geste"])
    assert len(modele.recus) == 2 and [o.sort for o in r.operations] == ["a_preciser"]
    assert r.question and r.operations[0].motifs


def test_us395_ca2_une_fiche_corrigee_ne_fait_pas_disparaitre_un_geste(base, modele):
    modele.dit(reponse(noter(DESHERBAGE, SEMIS_SANS_LIEU)), reponse(noter(DESHERBAGE)))
    assert [o.type for o in dire(P["geste"]).operations] == ["desherbage", "semis"]


def test_us395_ca2_retour_sans_reponse_la_premiere_fiche_est_gardee(base, modele):
    modele.dit(reponse(noter(SEMIS_SANS_LIEU)), passerelle.QuotaLLMDepasseError("quota"))
    r = dire(P["geste"])
    assert r.nature == moteur.DEMANDE and [o.sort for o in r.operations] == ["a_preciser"]


def test_us395_ca3_aucun_controle_ne_recoit_le_message_ni_ne_change_une_valeur(base, modele, monkeypatch):
    vus = []
    vrai = verification.verifier

    def espion(db, ctx, operations, *a):
        vus.append(json.dumps(operations, default=str, ensure_ascii=False))
        return vrai(db, ctx, operations, *a)

    for module in (moteur, proposition):
        monkeypatch.setattr(module, "verifier", espion)
    modele.dit(reponse(noter(PLANTATION)), reponse(ACCORD))
    dire(P["geste"])
    dire(P["oui"], 1)
    assert vus and not any(phrase in vu for vu in vus for phrase in P.values())
    assert all(json.loads(vu) == [PLANTATION] for vu in vus)
    assert evenements(base)[0].texte_original == P["geste"]            # la trace, posée après


# ═════════════════════════════════════════════════════════════════════════════
# Garder la demande (CA4 à CA13)
# ═════════════════════════════════════════════════════════════════════════════
def test_us395_ca4_une_seule_demande_gardee_en_base(base, modele):
    modele.dit(reponse(noter(PLANTATION)), reponse(noter(ARROSAGE)))
    dire(P["geste"])
    second = dire(P["autre"], 1)
    moteur._verrous.clear()                                             # comme après un redémarrage
    assert [p.id for p in en_attente(base)] == [second.demande_id]
    relue = moteur.demande_en_cours(CTX, T0 + timedelta(seconds=2))
    assert relue.demande_id == second.demande_id and [o.type for o in relue.operations] == ["plantation", "arrosage"]


def test_us395_ca5_l_accord_envoye_deux_fois_n_ecrit_qu_une_fois(base, modele):
    modele.dit(reponse(noter(PLANTATION)), reponse(ACCORD), reponse(ACCORD))
    dire(P["geste"])
    dire(P["oui"], 1)
    encore = dire(P["oui"], 2)
    assert encore.nature == moteur.SANS_DEMANDE and encore.ecrites == [] and moteur.AVIS_DEJA_NOTE in encore.avis
    assert len(evenements(base)) == 1


def test_us395_ca6_une_correction_suspend_l_accord_du_meme_message(base, modele):
    modele.dit(reponse(noter(PLANTATION)),
               reponse(noter({**PLANTATION, "quantite": case(4, unite="plants"), "reprend": 1}), ACCORD))
    dire(P["geste"])
    r = dire(P["rectif"], 1)
    assert evenements(base) == [] and moteur.AVIS_CHANGEE in r.avis and "4 plants" in r.operations[0].lignes[0]


def test_us395_ca6_une_fiche_recopiee_sans_changement_ne_suspend_pas_l_accord(base, modele):
    modele.dit(reponse(noter(PLANTATION)), reponse(noter({**PLANTATION, "reprend": 1}), ACCORD))
    dire(P["geste"])
    dire(P["oui"], 1)
    assert len(evenements(base)) == 1


@pytest.mark.parametrize("appel", [
    noter({**PLANTATION, "quantite": case(4, unite="plants"), "reprend": 7}), abandon(7),
], ids=["correction", "retrait"])
def test_us395_ca6_un_numero_qui_ne_designe_rien_suspend_l_accord(base, modele, appel):
    modele.dit(reponse(noter(PLANTATION)), reponse(appel, ACCORD))
    dire(P["geste"])
    r = dire(P["rectif"], 1)
    assert evenements(base) == [] and moteur.AVIS_CHANGEE in r.avis and r.operations


def test_us395_ca7_un_abandon_vide_la_demande(base, modele):
    modele.dit(reponse(noter(PLANTATION)), reponse(abandon()), reponse(ACCORD))
    dire(P["geste"])
    r = dire(P["stop"], 1)
    assert r.nature == moteur.ABANDON and r.operations == [] and moteur.AVIS_ABANDON in r.avis
    assert en_attente(base) == []
    dire(P["oui"], 2)
    assert evenements(base) == []


def test_us395_ca7_abandonner_une_seule_operation_garde_les_autres(base, modele):
    modele.dit(reponse(noter(PLANTATION, ARROSAGE)), reponse(abandon(1)))
    dire(P["geste"])
    r = dire(P["stop"], 1)
    assert r.nature == moteur.DEMANDE and [o.type for o in r.operations] == ["arrosage"] and r.retirees == [1]


def test_us395_ca8_un_nouveau_geste_s_ajoute_a_la_demande(base, modele):
    modele.dit(reponse(noter(PLANTATION)), reponse(noter(ARROSAGE)), reponse(ACCORD))
    premier = dire(P["geste"])
    second = dire(P["autre"], 1)
    assert [o.type for o in second.operations] == ["plantation", "arrosage"]
    assert second.operations[0].lignes == premier.operations[0].lignes
    dire(P["oui"], 2)
    assert {e.type_action for e in evenements(base)} == {"plantation", "arrosage"}
    assert [e.texte_original for e in evenements(base)] == [P["geste"], P["autre"]]


def test_us395_ca8_un_accord_suivi_d_un_geste_ecrit_le_montre_et_prepare_le_nouveau(base, modele):
    modele.dit(reponse(noter(PLANTATION)), reponse(ACCORD, noter(ARROSAGE)))
    dire(P["geste"])
    r = dire(P["oui"], 1)
    assert [e.type_action for e in evenements(base)] == ["plantation"]
    assert [o.type for o in r.operations] == ["arrosage"] and len(r.ecrites) == 1


def test_us395_ca9_une_reponse_complete_l_operation_sans_rien_redemander(base, modele):
    modele.dit(reponse(noter(SEMIS_SANS_LIEU)), reponse(demander("Où ?")),
               reponse(noter({**SEMIS_SANS_LIEU, "parcelle": case("Planche sud"), "reprend": 1})), reponse(ACCORD))
    dire(P["geste"])
    complete = dire(P["lieu"], 1)
    assert [o.sort for o in complete.operations] == ["prete"] and complete.question is None
    assert json.dumps(SEMIS_SANS_LIEU, ensure_ascii=False) in modele.recus[2]["message_utilisateur"]
    dire(P["oui"], 2)
    (semis,) = evenements(base, "semis")
    assert (semis.culture, semis.quantite, semis.unite) == ("poireau", 12, "graines")
    assert semis.texte_original == f"{P['geste']} | {P['lieu']}"


def test_us395_ca10_oui_sans_rien_de_pret_n_ecrit_rien_et_le_dit(base, modele):
    modele.dit(reponse(noter(SEMIS_SANS_LIEU)), reponse(demander("Où ?")), reponse(ACCORD))
    avant = dire(P["geste"])
    r = dire(P["oui"], 1)
    assert evenements(base) == [] and moteur.AVIS_PAS_PRETE in r.avis and r.demande_id == avant.demande_id


def test_us395_ca11_un_nouveau_geste_apres_peremption_repart_seul(base, modele):
    modele.dit(reponse(noter(PLANTATION)), reponse(noter(ARROSAGE)))
    dire(P["geste"])
    r = dire(P["autre"], 90)
    assert [o.type for o in r.operations] == ["arrosage"] and moteur.AVIS_OUBLIEE in r.avis


def test_us395_ca11_une_demande_perimee_depuis_longtemps_n_est_plus_rappelee(base, modele):
    modele.dit(reponse(noter(PLANTATION)), reponse(HORS), reponse(HORS))
    dire(P["geste"])
    dire(P["question"], 61)
    dire(P["question"], 61 + 3 * 24 * 3600)
    assert "périmée" in modele.recus[1]["message_utilisateur"]
    assert "La dernière demande" not in modele.recus[2]["message_utilisateur"]


def test_us395_ca12_une_annulation_attend_le_bouton(base, modele):
    geste = poser(base, "arrosage", None, "Planche sud")
    modele.dit(reponse(noter(op("annulation", jour=None, cibles=[f"G{geste}"]))), reponse(ACCORD))
    dire(P["geste"])
    r = dire(P["oui"], 1)
    assert len(evenements(base)) == 1 and r.au_bouton == [1] and moteur.AVIS_BOUTON in r.avis

    bouton = moteur.accorder_au_bouton(CTX, r.demande_id, canal="pwa", maintenant=T0 + timedelta(seconds=2))
    assert bouton.nature == moteur.ACCORD and evenements(base) == []


def test_us395_ca12_le_bouton_d_une_demande_remplacee_n_ecrit_rien(base, modele):
    modele.dit(reponse(noter(PLANTATION)), reponse(noter(ARROSAGE)))
    ancienne = dire(P["geste"]).demande_id
    nouvelle = dire(P["autre"], 1).demande_id
    r = moteur.accorder_au_bouton(CTX, ancienne, canal="pwa", maintenant=T0 + timedelta(seconds=2))
    assert r.ecrites == [] and moteur.AVIS_PLUS_ACTUELLE in r.avis and evenements(base) == []

    abandonnee = moteur.abandonner_au_bouton(CTX, nouvelle, canal="pwa", maintenant=T0 + timedelta(seconds=3))
    assert abandonnee.nature == moteur.ABANDON and en_attente(base) == []


def test_us395_ca13_une_parcelle_supprimee_avant_l_accord(base, modele):
    modele.dit(reponse(noter(PLANTATION, ARROSAGE)), reponse(ACCORD))
    dire(P["geste"])
    with base() as db:
        db.query(Parcelle).filter(Parcelle.nom == "Planche nord").update({"actif": False})
        db.commit()
    r = dire(P["oui"], 1)
    assert [e.type_action for e in evenements(base)] == ["arrosage"]
    assert [(o.type, o.sort) for o in r.operations] == [("plantation", "a_preciser")]
    assert moteur.AVIS_POTAGER_CHANGE in r.avis


def test_us395_ca13_un_lot_vide_avant_l_accord(base, modele):
    semis = poser(base, "semis", "tomate", "serre", 20, "graines", date(2026, 4, 1))
    poser(base, "mise_en_godet", "tomate", None, 10, "plants", date(2026, 5, 1), origine_graines_id=semis,
          nb_plants_godets=10, nb_graines_semees=20)
    sortie = op("plantation", "tomate", "Planche sud", 10, cibles=[f"L{semis}"], origine="godets")
    modele.dit(reponse(noter(sortie)), reponse(ACCORD))
    assert [o.sort for o in dire(P["geste"]).operations] == ["prete"]
    poser(base, "perte_godet", "tomate", None, 10, "plants", date(2026, 6, 14), origine_graines_id=semis)
    r = dire(P["oui"], 1)
    assert evenements(base, "plantation") == [] and r.ecrites == []
    assert r.operations[0].sort != "prete" and moteur.AVIS_POTAGER_CHANGE in r.avis


# ═════════════════════════════════════════════════════════════════════════════
# Dire ce qui se passe (CA14 à CA17)
# ═════════════════════════════════════════════════════════════════════════════
def test_us395_ca14_le_resultat_est_structure(base, modele):
    modele.dit(reponse(noter(op("arrosage", parcelle="Planche sud", jour=None))))
    r = dire(P["geste"])
    (o,) = r.operations
    assert (o.rang, o.type, o.sort, o.au_bouton) == (1, "arrosage", "prete", False)
    assert o.deduites == ["date"] and o.signalements == [] and r.ecrites == [] and r.confirmable


def test_us395_ca15_noter_n_est_dit_que_pour_ce_qui_est_ecrit(base, modele):
    modele.dit(reponse(noter(PLANTATION)), reponse(ACCORD))
    avant = dire(P["geste"])
    assert "C'est noté" not in avant.resume() and "rien n'en est noté" in avant.resume()
    apres = dire(P["oui"], 1)
    assert apres.resume().startswith("C'est noté : plantation") and len(apres.ecrites) == len(evenements(base))


def test_us395_ca15_une_ecriture_en_echec_n_est_pas_annoncee(base, modele, monkeypatch):
    modele.dit(reponse(noter(PLANTATION)), reponse(ACCORD))
    dire(P["geste"])

    def refuse(*a, **k):
        raise proposition.EchecEcriture("refus d'essai")

    monkeypatch.setattr(proposition, "_ecrire_un", refuse)
    r = dire(P["oui"], 1)
    assert r.ecrites == [] and "C'est noté" not in r.resume() and any("refus d'essai" in a for a in r.avis)
    assert [o.type for o in r.operations] == ["plantation"]


@pytest.mark.parametrize("secondes", [1, 59])
def test_us395_ca16_une_question_ne_touche_pas_a_la_demande(base, modele, secondes):
    modele.dit(reponse(noter(PLANTATION)), reponse(HORS))
    avant = dire(P["geste"])
    r = dire(P["question"], secondes)
    assert r.nature == moteur.HORS_GESTE and r.demande_id == avant.demande_id and evenements(base) == []
    with base() as db:
        assert db.query(Proposition).count() == 1


def test_us395_ca16_une_question_avec_un_geste_les_signale_tous_les_deux(base, modele):
    modele.dit(reponse(noter(ARROSAGE), HORS))
    r = dire(P["geste"])
    assert r.nature == moteur.DEMANDE and r.aussi_hors_geste


def _illisible(nom, arguments, valides=True):
    return passerelle.ReponseOutils(texte="", modele="factice", appel_type="lecture",
                                    appels=(passerelle.AppelOutil(nom, arguments, valides, "abcde0000", "{oups"),))


@pytest.mark.parametrize("panne", [
    passerelle.DelaiLLMDepasseError("délai"),
    RuntimeError("panne inattendue"),
    reponse(statut="appel_invalide"),
    reponse(texte="C'est noté !"),
    reponse(("effacer_tout", {})),
    reponse(noter()),
    reponse(("noter", {"operations": "arrosage"})),
    reponse(("demander", {})),
    reponse(ACCORD, ("abandonner", {"operations": ["la première"]})),
    _illisible("noter", {}, valides=False),
], ids=["delai", "panne", "statut", "texte", "outil", "vide", "liste", "question", "abandon", "json"])
def test_us395_ca17_rien_n_est_ecrit_et_la_demande_est_conservee(base, modele, panne):
    modele.dit(reponse(noter(PLANTATION)), panne)
    avant = dire(P["geste"])
    r = dire(P["oui"], 1)
    assert r.nature == moteur.INDISPONIBLE and r.demande_id == avant.demande_id and r.ecrites == []
    assert moteur.AVIS_INDISPONIBLE in r.avis and moteur.AVIS_CONSERVEE in r.avis and "C'est noté" not in r.resume()
    assert evenements(base) == [] and len(modele.recus) == 2            # aucun autre lecteur


# ═════════════════════════════════════════════════════════════════════════════
# Prouver (CA18 à CA21)
# ═════════════════════════════════════════════════════════════════════════════
MODULES = sorted((RACINE / "app" / "services" / "operations").glob("*.py"))


def _imports(chemin: Path) -> set[str]:
    noms = set()
    for noeud in ast.walk(ast.parse(chemin.read_text(encoding="utf-8"))):
        if isinstance(noeud, ast.Import):
            noms |= {a.name for a in noeud.names}
        elif isinstance(noeud, ast.ImportFrom):
            noms |= {f"{noeud.module}.{a.name}" for a in noeud.names} | {noeud.module}
    return noms


def test_us395_ca18_le_moteur_ne_depend_pas_de_telegram():
    for chemin in MODULES:
        assert not [n for n in _imports(chemin) if n.split(".")[0] == "telegram" or n.startswith("app.bot")], chemin
    code = ("import sys, os; sys.path.insert(0, %r)\n"
            "import app.services.operations.moteur\n"
            "print([m for m in sys.modules if m.split('.')[0] == 'telegram' or m.startswith('app.bot')])") % str(RACINE)
    sortie = subprocess.run([sys.executable, "-X", "utf8", "-c", code], cwd=RACINE, capture_output=True, text=True,
                            encoding="utf-8", timeout=120)
    assert sortie.returncode == 0, sortie.stderr[-600:]
    assert sortie.stdout.strip().splitlines()[-1] == "[]"
    source = (RACINE / "app/services/operations/moteur.py").read_text(encoding="utf-8")
    for marque in ("InlineKeyboard", "parse_mode", "Markdown", "<b>", "reply_text", "callback_data"):
        assert marque not in source, marque


def test_us395_ca18_les_avis_ne_portent_aucune_mise_en_forme():
    avis = [v for k, v in vars(moteur).items() if k.startswith("AVIS_")]
    assert avis and not any(marque in texte for texte in avis for marque in ("*", "_", "<", "`", "["))


def test_us395_ca19_ni_expression_reguliere_ni_routeur_ni_mots_cles():
    interdits = ("re", "regex", "unidecode", "llm.routeur", "llm.parseur_deterministe",
                 "app.services.interpreteur_commandes", "app.services.anticipation_commande")
    for chemin in MODULES:
        fautifs = [n for n in _imports(chemin) if n in interdits]
        assert not fautifs or (chemin.name == "etat.py" and set(fautifs) <= {"unidecode", "unidecode.unidecode"}), (
            chemin.name, fautifs)
    # Le moteur ne lit pas le message : il ne le découpe, ne le met en minuscules ni ne le cherche nulle part.
    for nom in ("moteur.py", "message_modele.py"):
        arbre = ast.parse((RACINE / "app" / "services" / "operations" / nom).read_text(encoding="utf-8"))
        for noeud in ast.walk(arbre):
            if isinstance(noeud, ast.Attribute) and isinstance(noeud.value, ast.Name):
                assert noeud.value.id not in ("message", "envoi"), (nom, noeud.attr)
            if isinstance(noeud, ast.Compare):
                assert not any(isinstance(x, ast.Name) and x.id == "message" for x in (noeud.left, *noeud.comparators)), nom


def test_us395_ca20_les_phrases_des_tests_ne_viennent_d_aucun_jeu():
    jeux = [RACINE / "tests" / "corpus" / "jeu_evaluation_compagnon.json",
            *(RACINE / "tools" / "jeu_evaluation").glob("saison*")]
    contenu = "\n".join(j.read_text(encoding="utf-8") for j in jeux if j.is_file() and j.suffix != ".pyc")
    assert contenu and not [p for p in P.values() if p in contenu]


def test_us395_ca21_la_reponse_brute_est_gardee_pour_chaque_message(base, modele):
    modele.dit(reponse(noter(SEMIS_SANS_LIEU)), reponse(demander("Où ?")), passerelle.QuotaLLMDepasseError("quota 429"))
    dire(P["geste"])
    dire(P["lieu"], 1)
    with base() as db:
        premier, second = db.query(EchangeConversation).order_by(EchangeConversation.id).all()
    assert (premier.canal, premier.texte_jardinier) == ("pwa", P["geste"])
    brutes = premier.messages[1]["_lecture"]["reponses"]
    assert [a["nom"] for r in brutes for a in r["appels"]] == ["noter", "demander"]
    assert json.loads(brutes[0]["appels"][0]["arguments"]) == {"operations": [SEMIS_SANS_LIEU]}
    assert "quota 429" in second.messages[1]["_lecture"]["reponses"][0]["erreur"]


@pytest.mark.parametrize("secondes, nature", [(75, moteur.ACCORD), (81, moteur.PERIMEE)])
def test_us395_ca11_le_delai_part_de_l_affichage_de_la_demande(base, modele, monkeypatch, secondes, nature):
    """Le modèle met 20 s à lire : les 60 s courent à partir de là, comme les boutons de Telegram."""
    horloge = iter([0.0, 20.0, 100.0, 100.0])
    monkeypatch.setattr(moteur.time, "monotonic", lambda: next(horloge))
    modele.dit(reponse(noter(PLANTATION)), reponse(ACCORD))
    dire(P["geste"])
    assert dire(P["oui"], secondes).nature == nature
