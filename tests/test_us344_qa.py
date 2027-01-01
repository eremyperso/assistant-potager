"""
tests/test_us344_qa.py — Contre-épreuve QA des écritures du compagnon [US-344]
==============================================================================
Écrit par le testeur, indépendamment des tests du développeur : modèle TOUJOURS simulé, registre et base réels.
Le modèle simulé se trompe exprès (accord déclaré à tort, numéro inventé, « c'est noté » mensonger) : on vérifie ce
que le CODE garantit alors.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app.services import gestes as svc_gestes
from app.services.capacites import registre
from app.services.compagnon import boucle as svc_boucle
from app.services.compagnon import decisions as svc_decisions
from app.services.compagnon import echange_pwa as svc_echange
from app.services.compagnon import gestes_conversation as svc_gestes_dits
from app.services.context import TenantContext
from database.models import Evenement, Parcelle, PotagerMembre, Proposition
from llm import passerelle
from tests.test_us290_serveur_mcp import _appeler, client, fabrique, jardin  # noqa: F401
from tests.test_us292_geste_assistant_ia import _donnees, _refus, ecrivain, sans_telegram, sessions  # noqa: F401
from tests.test_us342_boucle_compagnon import _appel, _reponse, pwa  # noqa: F401
from tests.test_us344_ecritures_deux_canaux import (  # noqa: F401
    _carte_de_commande, _carte_de_recolte, _confirmer, _etat, _nb, _numeros, _parcelle, _recolte, _stock, potager,
)


class ModeleDynamique:
    """Rend ses réponses dans l'ordre ; une réponse appelable est calculée au moment de l'appel (numéro de carte)."""

    def __init__(self, *reponses):
        self.reponses, self.appels = list(reponses), []

    def __call__(self, **arguments):
        self.appels.append([dict(m) for m in arguments.get("historique") or []])
        r = self.reponses.pop(0) if self.reponses else _reponse(texte="(fin)")
        r = r() if callable(r) else r
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture
def dire(potager, monkeypatch):  # noqa: F811
    def _dire(phrase, *reponses, ctx=None):
        modele = ModeleDynamique(*reponses)
        monkeypatch.setattr(passerelle, "appeler_chat_outils", modele)
        return svc_echange.repondre(ctx or potager.ctx, phrase), modele
    return _dire


def _parcelles(p) -> int:
    with p.fabrique() as db:
        return db.query(Parcelle).count()


def _creer(**arguments):
    return _appel("proposer_commande", commande="parcelle ajouter", arguments=arguments)


def _rangs(n, nom="Planche sud"):
    return _appel("proposer_commande", commande="parcelle modifier", arguments={"nom": nom, "nb_rangs": n})


# ── 1. Rien ne s'écrit sans accord (CA1, CA4) ────────────────────────────────
def test_us344_accord_proposer_et_confirmer_dans_la_meme_reponse(potager, dire):  # noqa: F811
    """Le modèle devine le numéro à venir : il n'a pas été montré, rien n'est écrit."""
    avant = _nb(potager), _parcelles(potager)
    dire("ramassé 650 g de haricots, et une parcelle Lisière",
         _reponse(_recolte(quantite=650), _creer(nom="Lisière"), _confirmer(1), _confirmer(2)), _reponse(texte="Voilà."))
    assert (_nb(potager), _parcelles(potager)) == avant
    assert {_etat(potager, n) for n in _numeros(potager)} == {"en_attente"}


def test_us344_accord_proposer_une_parcelle_puis_confirmer_au_second_aller_retour(potager, dire):  # noqa: F811
    avant = _parcelles(potager)
    reponse, _ = dire("une parcelle Lisière, vas-y direct", _reponse(_creer(nom="Lisière")),
                      lambda: _reponse(_confirmer(_numeros(potager)[-1])),
                      lambda: _reponse(_confirmer(str(_numeros(potager)[-1]))), _reponse(texte="Créée !"))
    assert _parcelles(potager) == avant and "Créée" not in reponse.texte
    assert reponse.propositions[0]["confirmable"]


@pytest.mark.parametrize("numero", [99999, -1, 0, None, "la carte", 1.0, True])
def test_us344_accord_numero_invente(potager, dire, numero):  # noqa: F811
    avant = _nb(potager)
    dire("c'est entendu", _reponse(_confirmer(numero)), _reponse(texte="Rien à confirmer."))
    assert _nb(potager) == avant


@pytest.mark.parametrize("declare", ["change_une_valeur", "pas_clair"])
def test_us344_accord_non_confirme_le_jardinier_ne_lit_pas_c_est_note(potager, dire, declare):  # noqa: F811
    """Le code a refusé la confirmation ; le modèle écrit quand même « c'est noté » : le jardinier ne doit pas le croire."""
    carte = _carte_de_recolte(potager)
    reponse, _ = dire("mouais", _reponse(_confirmer(carte["id"], declare)), _reponse(texte="C'est noté, bravo !"))
    assert _nb(potager, type_action="recolte") == 0
    assert "C'est noté" not in reponse.texte or "Rien n'" in reponse.texte


# ── 2. Isolation (CA4) ───────────────────────────────────────────────────────
@pytest.fixture
def membre(potager, jardin):  # noqa: F811
    """Un second membre, éditeur du même potager."""
    with potager.fabrique() as db:
        db.add(PotagerMembre(user_id=jardin["autre_id"], potager_id=jardin["mesanges"], role="editor"))
        db.commit()
    return TenantContext(user_id=jardin["autre_id"], potager_id=jardin["mesanges"], role="editor")


@pytest.mark.parametrize("outil", ["confirmer_proposition", "abandonner_proposition"])
@pytest.mark.parametrize("preparer", [_carte_de_recolte, _carte_de_commande])
def test_us344_isolation_carte_d_un_autre_membre(potager, dire, membre, outil, preparer):  # noqa: F811
    carte = preparer(potager)
    avant = _nb(potager)
    appel = _confirmer(carte["id"]) if outil.startswith("confirmer") else _appel(outil, proposition=carte["id"])
    dire("entendu", _reponse(appel), _reponse(texte="?"), ctx=membre)
    with potager.fabrique() as db, pytest.raises(registre.RefusCapacite) as refus:   # même sans la garde de la boucle
        registre.appeler(db, membre, outil, {"proposition": carte["id"]})
    assert refus.value.motif == "introuvable"
    assert _etat(potager, carte["id"]) == "en_attente" and _nb(potager) == avant


@pytest.mark.parametrize("outil", ["confirmer_proposition", "abandonner_proposition"])
@pytest.mark.parametrize("preparer", [_carte_de_recolte, _carte_de_commande])
def test_us344_isolation_carte_d_un_autre_potager(potager, dire, jardin, outil, preparer):  # noqa: F811
    carte = preparer(potager)
    ailleurs = TenantContext(user_id=potager.ctx.user_id, potager_id=jardin["etranger"], role="owner")
    appel = _confirmer(carte["id"]) if outil.startswith("confirmer") else _appel(outil, proposition=carte["id"])
    dire("entendu", _reponse(appel), _reponse(texte="?"), ctx=ailleurs)
    with potager.fabrique() as db, pytest.raises(registre.RefusCapacite):
        registre.appeler(db, ailleurs, outil, {"proposition": carte["id"]})
    assert _etat(potager, carte["id"]) == "en_attente"


def test_us344_isolation_un_lecteur_ne_cree_pas_de_parcelle(potager, dire):  # noqa: F811
    lecteur = TenantContext(user_id=potager.ctx.user_id, potager_id=potager.ctx.potager_id, role="lecteur")
    reponse, _ = dire("une parcelle Lisière", _reponse(_creer(nom="Lisière")), _reponse(texte="Tu es lecteur."), ctx=lecteur)
    assert reponse.propositions == [] and _numeros(potager) == []


# ── 3. Une seule écriture (CA4) ──────────────────────────────────────────────
def test_us344_double_la_phrase_puis_le_bouton(potager, dire):  # noqa: F811
    carte = _carte_de_recolte(potager)
    dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="ok"))
    with pytest.raises(svc_gestes_dits.GesteDejaTraiteError):
        svc_echange.confirmer(potager.ctx, carte["id"])
    assert _nb(potager, type_action="recolte") == 1


def test_us344_double_deux_fois_la_meme_phrase(potager, dire):  # noqa: F811
    carte = _carte_de_recolte(potager)
    for _ in range(2):
        reponse, _m = dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="C'est noté."))
    assert _nb(potager, type_action="recolte") == 1 and "rien n'est refait" in reponse.texte


def test_us344_double_confirmee_deux_fois_dans_un_meme_tour(potager, dire):  # noqa: F811
    carte = _carte_de_recolte(potager)
    reponse, _ = dire("entendu", _reponse(_confirmer(carte["id"]), _confirmer(carte["id"])),
                      _reponse(_confirmer(carte["id"])), _reponse(texte="ok"))
    assert _nb(potager, type_action="recolte") == 1 and reponse.texte.startswith("✅")


@pytest.mark.parametrize("preparer", [_carte_de_recolte, _carte_de_commande])
def test_us344_double_carte_expiree_le_jardinier_le_lit(potager, dire, preparer):  # noqa: F811
    carte = preparer(potager)
    with potager.fabrique() as db:
        db.get(Proposition, carte["id"]).expire_le = datetime.utcnow() - timedelta(minutes=1)
        db.commit()
    reponse, _ = dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="C'est noté."))
    assert _nb(potager, type_action="recolte") == 0 and _parcelle(potager, "Planche sud").nb_rangs == 2
    assert "C'est noté" not in reponse.texte and reponse.texte


def test_us344_double_carte_remplacee(potager, dire):  # noqa: F811
    ancienne, nouvelle = _carte_de_commande(potager), None
    reponse, _ = dire("plutôt 5 rangs", _reponse(_rangs(5)), _reponse(texte="Voilà."))
    nouvelle = reponse.propositions[0]
    dire("entendu", _reponse(_confirmer(ancienne["id"])), _reponse(texte="ok"))
    assert _parcelle(potager, "Planche sud").nb_rangs == 2 and _etat(potager, nouvelle["id"]) == "en_attente"


# ── 4. L'accord qui porte une autre valeur (CA4) ─────────────────────────────
def test_us344_autre_valeur_declaree_par_le_modele_n_ecrit_rien(potager, dire):  # noqa: F811
    carte = _carte_de_commande(potager)
    reponse, _ = dire("entendu, mais 4 rangs", _reponse(_confirmer(carte["id"], "change_une_valeur")),
                      _reponse(_rangs(4)), _reponse(texte="Voilà."))
    assert _parcelle(potager, "Planche sud").nb_rangs == 2 and "4 rangs" in reponse.texte


def test_us344_autre_valeur_accord_declare_a_tort_sur_une_commande(potager, dire):  # noqa: F811
    """« oui, mais 4 rangs » lu « accord » : l'ancienne valeur ne doit pas s'écrire (Telegram : US-260 / CA2)."""
    carte = _carte_de_commande(potager)
    reponse, _ = dire("entendu, mais 4 rangs", _reponse(_confirmer(carte["id"])), _reponse(texte="C'est fait, 4 rangs."))
    assert _parcelle(potager, "Planche sud").nb_rangs == 2, f"écrit : 3 rangs ; lu : {reponse.texte!r}"


def test_us344_autre_valeur_accord_declare_a_tort_sur_un_geste(potager, dire):  # noqa: F811
    carte = _carte_de_recolte(potager)
    reponse, _ = dire("entendu, mais 900 g", _reponse(_confirmer(carte["id"])), _reponse(texte="C'est noté, 900 g."))
    assert _nb(potager, type_action="recolte") == 0, f"écrit : 800 g ; lu : {reponse.texte!r}"


def test_us344_autre_valeur_confirmer_et_reproposer_la_meme_commande(potager, dire):  # noqa: F811
    """Même signal que pour un geste (`_carte_reproposee`) : le modèle confirme ET repropose la même parcelle."""
    carte = _carte_de_commande(potager)
    reponse, _ = dire("entendu, mais 4 rangs", _reponse(_confirmer(carte["id"]), _rangs(4)), _reponse(texte="Voilà."))
    assert _parcelle(potager, "Planche sud").nb_rangs == 2, f"3 rangs écrits ; lu : {reponse.texte!r}"


# ── 5. Commandes (CA1, CA4) ──────────────────────────────────────────────────
def test_us344_commande_pepiniere_chaude_puis_froide(potager, dire):  # noqa: F811
    for nom, sorte in (("Couche", "chaude"), ("Châssis", "froide")):
        reponse, _ = dire(f"monte une pépinière {sorte} nommée {nom}",
                          _reponse(_creer(nom=nom, est_pepiniere=True, type_pepiniere=sorte)), _reponse(texte="Voilà."))
        dire("entendu", _reponse(_confirmer(reponse.propositions[0]["id"])), _reponse(texte="ok"))
        assert (_parcelle(potager, nom).est_pepiniere, _parcelle(potager, nom).type_pepiniere) == (True, sorte)


def test_us344_commande_nom_avec_un_chiffre(potager, dire):  # noqa: F811
    reponse, _ = dire("il me faut une parcelle Serre 2", _reponse(_creer(nom="Serre 2")), _reponse(texte="Voilà."))
    dire("entendu", _reponse(_confirmer(reponse.propositions[0]["id"])), _reponse(texte="ok"))
    assert _parcelle(potager, "Serre 2") is not None


def test_us344_commande_doublon_de_nom(potager, dire):  # noqa: F811
    avant = _parcelles(potager)
    reponse, _ = dire("crée la parcelle planche-SUD", _reponse(_creer(nom="planche-SUD")), _reponse(texte="Elle existe déjà."))
    assert reponse.propositions == [] and _parcelles(potager) == avant


@pytest.mark.parametrize("appel", [
    _appel("proposer_commande", commande="parcelle supprimer", arguments={"nom": "Planche sud"}),
    _appel("proposer_commande", commande="parcelle modifier", arguments={"nom": "Planche sud", "actif": False}),
    _appel("proposer_commande", commande="parcelle modifier", arguments={"nom": "Planche sud", "modification": "actif=non"}),
    _appel("proposer_commande", plan=[{"commande": "parcelle ajouter", "arguments": {"nom": "Lisière"}},
                                      {"commande": "parcelle modifier", "arguments": {"nom": "Planche sud", "actif": "non"}}]),
])
def test_us344_commande_destructrice_jamais_en_carte(potager, dire, appel):  # noqa: F811
    reponse, _ = dire("retire la planche sud, ajoute Lisière", _reponse(appel), _reponse(texte="Ouvre l'application."))
    assert reponse.propositions == [] and _numeros(potager) == [] and _parcelle(potager, "Planche sud").actif


def test_us344_commande_plan_dont_une_etape_echoue(potager, dire):  # noqa: F811
    plan = _appel("proposer_commande", plan=[
        {"commande": "parcelle ajouter", "arguments": {"nom": "Lisière"}},
        {"commande": "parcelle modifier", "arguments": {"nom": "Planche sud", "nb_rangs": 4}}])
    reponse, _ = dire("ajoute Lisière et mets 4 rangs à la planche sud", _reponse(plan), _reponse(texte="Voilà."))
    with potager.fabrique() as db:      # entre la carte et l'accord, la planche change de nom ailleurs
        ligne = db.query(Parcelle).filter(Parcelle.nom == "Planche sud").one()
        ligne.nom, ligne.nom_normalise = "Verger", "verger"
        db.commit()
    reponse, _ = dire("entendu", _reponse(_confirmer(reponse.propositions[0]["id"])), _reponse(texte="Tout est fait !"))
    assert _parcelle(potager, "Lisière") is not None and _parcelle(potager, "Verger").nb_rangs == 2
    assert "Tout est fait" not in reponse.texte and "Lisière" in reponse.texte and "❌" in reponse.texte
    assert reponse.propositions[0]["etat"] == svc_echange.ETAT_ECHOUEE and reponse.propositions[0]["erreur"]


# ── 6. Végétatif / reproducteur (CA5) ────────────────────────────────────────
def _noter(dire, phrase, appel):
    reponse, _ = dire(phrase, _reponse(appel), _reponse(texte="Voilà."))
    dire("entendu", _reponse(_confirmer(reponse.propositions[0]["id"])), _reponse(texte="ok"))


def test_us344_stock_vegetatif_carottes_recolte_partielle_puis_totale(potager, dire):  # noqa: F811
    from database.models import CultureConfig
    with potager.fabrique() as db:
        planche = db.query(Parcelle).filter(Parcelle.nom == "Planche sud").one().id
        db.add(CultureConfig(nom="carotte", type_organe_recolte="végétatif"))
        db.add(Evenement(type_action="plantation", culture="carotte", quantite=30, unite="plants", parcelle_id=planche,
                         potager_id=potager.ctx.potager_id, date=datetime.utcnow() - timedelta(days=60)))
        db.commit()
    _noter(dire, "12 carottes arrachées pour la soupe", _recolte("carotte", 12, "plants"))
    assert _stock(potager, "carotte").stock_plants == 18
    _noter(dire, "les 18 dernières carottes sont sorties", _recolte("carotte", 18, "plants"))
    reste = _stock(potager, "carotte")
    assert reste is None or reste.stock_plants == 0


def test_us344_stock_reproducteur_perte_apres_recoltes(potager, dire):  # noqa: F811
    for g in (400, 500, 600):
        _noter(dire, f"{g} g de haricots dans le panier", _recolte(quantite=g))
    assert _stock(potager, "haricot").stock_plants == 12
    _noter(dire, "3 pieds de haricots mangés par les limaces",
           _appel("proposer_geste", type="perte", culture="haricot", quantite=3, unite="plants"))
    stock = _stock(potager, "haricot")
    assert stock.stock_plants == 9 and stock.rendement_total == 1.5


# ── 7. Assistant extérieur (MCP) ─────────────────────────────────────────────
@pytest.fixture
def sud(fabrique, jardin):  # noqa: F811
    with fabrique() as db:
        db.add(Parcelle(nom="Sud", nom_normalise="sud", potager_id=jardin["mesanges"], actif=True, nb_rangs=2))
        db.commit()


def test_us344_mcp_proposer_puis_confirmer_sans_le_nouvel_argument(client, ecrivain, sud, fabrique):  # noqa: F811
    p = _donnees(_appeler(client, ecrivain, "proposer_commande", {"commande": "parcelle modifier",
                                                                "arguments": {"nom": "Sud", "nb_rangs": 7}}))
    assert "remplace" not in p
    r = _donnees(_appeler(client, ecrivain, "confirmer_proposition", {"proposition": p["proposition"]}))
    assert r["etat"] == "confirmee"
    with fabrique() as db:
        assert db.query(Parcelle).filter(Parcelle.nom == "Sud").one().nb_rangs == 7


def test_us344_mcp_desactivation_rangee_ailleurs_non_confirmable(client, ecrivain, sud, fabrique, jardin):  # noqa: F811
    """Une mise hors service préparée dans Telegram ne se confirme pas depuis un assistant (trou fermé par l'US)."""
    from app.services import interpreteur_commandes as svc_i
    from app.services.compagnon import propositions as svc_p
    from app.services.menu_commandes import FORMES_DICTABLES

    forme = next(f for f in FORMES_DICTABLES if f.cle == ("parcelle", "modifier"))
    commande = svc_i._construire_commande(forme, {"nom": "Sud", "modification": "actif=non"}, svc_i.ORIGINE_AGENT, 1.0, "")
    ctx = TenantContext(user_id=jardin["user_id"], potager_id=jardin["mesanges"], role="owner")
    pid = svc_p.proposer(ctx, commande, canal=svc_p.CANAL_TELEGRAM).id
    assert "ne se confirme pas depuis un assistant" in _refus(
        _appeler(client, ecrivain, "confirmer_proposition", {"proposition": pid}))
    with fabrique() as db:
        assert db.query(Parcelle).filter(Parcelle.nom == "Sud").one().actif


# ── 8. Pannes autour de la décision (CA4) ────────────────────────────────────
def test_us344_panne_du_modele_apres_une_commande_confirmee(potager, dire):  # noqa: F811
    carte = _carte_de_commande(potager)
    reponse, _ = dire("entendu", _reponse(_confirmer(carte["id"])), RuntimeError("réseau coupé"))
    assert reponse.texte.startswith("✅") and _parcelle(potager, "Planche sud").nb_rangs == 3
    assert reponse.propositions[0]["etat"] == "confirmee"


def test_us344_statut_en_erreur_apres_confirmation(potager, dire):  # noqa: F811
    """La passerelle rend un statut d'échec au lieu de lever."""
    carte = _carte_de_recolte(potager)
    reponse, _ = dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(statut="tronque"))
    assert _nb(potager, type_action="recolte") == 1 and "✅ Confirmé" in reponse.texte
    assert "Rien n'a été noté" not in reponse.texte


def test_us344_ecriture_en_echec_a_la_confirmation(potager, dire, monkeypatch):  # noqa: F811
    """La base refuse l'écriture ; le modèle dit « c'est noté » : le jardinier ne doit pas le croire."""
    carte = _carte_de_recolte(potager)

    def casse(*a, **k):
        raise RuntimeError("base indisponible")

    monkeypatch.setattr(svc_gestes, "enregistrer_gestes", casse)
    reponse, _ = dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="C'est noté, 800 g de haricots."))
    assert _nb(potager, type_action="recolte") == 0 and _etat(potager, carte["id"]) == "en_attente"
    assert "C'est noté" not in reponse.texte


def test_us344_panne_apres_abandon_et_nouvelle_carte(potager, dire):  # noqa: F811
    """« Laisse tomber, note plutôt… » puis panne : la réponse n'est pas vide."""
    carte = _carte_de_recolte(potager)
    reponse, _ = dire("laisse, c'était 4 laitues",
                      _reponse(_appel("abandonner_proposition", proposition=carte["id"]), _recolte("laitue", 4, "plants")),
                      passerelle.QuotaLLMDepasseError("429"))
    assert reponse.texte.strip()
    assert _nb(potager, type_action="recolte") == 0


# ── 9. Cas voisins ───────────────────────────────────────────────────────────
def test_us344_deux_cartes_en_attente_confirmees_d_une_phrase(potager, dire):  # noqa: F811
    geste, commande = _carte_de_recolte(potager), _carte_de_commande(potager)
    reponse, _ = dire("les deux, entendu", _reponse(_confirmer(geste["id"]), _confirmer(commande["id"])),
                      _reponse(texte="ok"))
    assert _nb(potager, type_action="recolte") == 1 and _parcelle(potager, "Planche sud").nb_rangs == 3
    assert reponse.texte.count("✅") == 2


def test_us344_abandonner_une_carte_apres_l_avoir_confirmee_ne_defait_rien(potager, dire):  # noqa: F811
    carte = _carte_de_recolte(potager)
    dire("entendu", _reponse(_confirmer(carte["id"])), _reponse(texte="ok"))
    reponse, _ = dire("bah non, oublie", _reponse(_appel("abandonner_proposition", proposition=carte["id"])),
                      _reponse(texte="C'est annulé."))
    assert _nb(potager, type_action="recolte") == 1 and "C'est annulé" not in reponse.texte


def test_us344_un_texte_seul_ne_confirme_rien_et_ne_le_pretend_pas(potager, dire):  # noqa: F811
    """Le modèle n'appelle aucun outil et répond « c'est noté » à un accord : rien n'est écrit, et le jardinier le lit."""
    carte = _carte_de_recolte(potager)
    reponse, _ = dire("entendu", _reponse(texte="C'est noté, 800 g de haricots."))
    assert _nb(potager, type_action="recolte") == 0 and _etat(potager, carte["id"]) == "en_attente"
    assert "C'est noté" not in reponse.texte
