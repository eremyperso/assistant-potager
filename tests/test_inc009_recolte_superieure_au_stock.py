"""
tests/test_inc009_recolte_superieure_au_stock.py — [INC-009] Le garde-fou de
quantité de `valider_evenement` (`StockInsuffisantError`) couvrait la perte
(jardin, godet) mais pas la récolte : une récolte destructive (culture
végétative, en pièces) pouvait dépasser le stock en place sans être refusée ni
même signalée. Reproduction exacte : « récolte de 50 salades » acceptée alors
que 23 plants seulement étaient en place.

[US-402 / CA8] Règle remplacée : aucune récolte n'est refusée à cause du stock, l'écart est signalé.
Le contrôle de la perte, lui, ne change pas.
"""
from datetime import datetime

import pytest

from app.services.context import TenantContext
from app.services import evenements as svc_evenements
from app.services.evenements import StockInsuffisantError
from database.models import CultureConfig, Evenement, Parcelle
from utils.stock import calcul_stock_cultures


@pytest.fixture
def ctx():
    return TenantContext(user_id=1, potager_id=1, role="owner")


@pytest.fixture
def db_salade(test_db):
    """[INC-009] Le jeu de test du déclarant : 23 plants de salade en place,
    aucune récolte ni perte préalable."""
    test_db.add(CultureConfig(nom="salade", type_organe_recolte="végétatif"))
    test_db.add(CultureConfig(nom="tomate", type_organe_recolte="reproducteur"))
    test_db.commit()
    test_db.add(Evenement(
        type_action="plantation", culture="salade", quantite=23, unite="plants",
        date=datetime(2026, 9, 1), potager_id=1,
    ))
    test_db.commit()
    return test_db


def _recolter(db, ctx, culture: str, quantite: float, unite: str = "plants", variete=None):
    parsed = {"action": "recolte", "culture": culture, "variete": variete,
              "quantite": quantite, "unite": unite}
    return svc_evenements.creer_evenement_confirme(db, ctx, parsed, "texte", None)


# ── Le scénario rapporté ──────────────────────────────────────────────────────

def test_us402_ca8_recolte_superieure_au_stock_notee(db_salade, ctx):
    """[US-402 / CA8, remplace INC-009] 23 plants au carnet, 50 récoltés : le jardinier a raison, la
    récolte est notée. L'écart est dit, le reste ne devient pas négatif."""
    item = {"action": "recolte", "culture": "salade", "quantite": 50, "unite": "plants"}
    ecart = svc_evenements.ecart_de_recolte(db_salade, ctx, item, None)
    assert "il restait 23 pieds au carnet" in ecart
    assert _recolter(db_salade, ctx, "salade", 50).quantite == 50
    assert calcul_stock_cultures(db_salade, potager_id=1)["salade"].stock_plants == 0


def test_inc009_recolte_dans_la_limite_du_stock_acceptee(db_salade, ctx):
    """23 en place, récolte de 20 : acceptée, l'événement est bien écrit."""
    event = _recolter(db_salade, ctx, "salade", 20)
    assert event.id is not None
    assert event.quantite == 20


def test_inc009_recolte_exactement_le_stock_acceptee(db_salade, ctx):
    """Limite : récolter exactement ce qu'il reste n'est pas un dépassement."""
    event = _recolter(db_salade, ctx, "salade", 23)
    assert event.id is not None


# ── Exclusions volontaires ────────────────────────────────────────────────────

def test_inc009_recolte_reproductrice_non_controlee(db_salade, ctx):
    """Une tomate laisse le pied en place après cueillette (US-036) : la récolte
    n'est jamais soumise à ce contrôle, quelle que soit la quantité plantée."""
    db_salade.add(Evenement(
        type_action="plantation", culture="tomate", quantite=2, unite="plants",
        date=datetime(2026, 9, 1), potager_id=1,
    ))
    db_salade.commit()
    event = _recolter(db_salade, ctx, "tomate", 500)
    assert event.id is not None


def test_inc009_recolte_pesee_non_controlee(db_salade, ctx):
    """Une récolte en kg n'est pas un décompte de pieds : jamais comparée au
    stock de plants, même très supérieure en apparence."""
    event = _recolter(db_salade, ctx, "salade", 500, unite="kg")
    assert event.id is not None


# ── Assiette du contrôle ──────────────────────────────────────────────────────

def test_inc009_filtre_par_variete(db_salade, ctx):
    """Deux variétés distinctes : la récolte d'une ne porte pas sur le stock
    de l'autre."""
    db_salade.add(Evenement(
        type_action="plantation", culture="salade", variete="batavia", quantite=10,
        unite="plants", date=datetime(2026, 9, 1), potager_id=1,
    ))
    db_salade.commit()
    item = {"action": "recolte", "culture": "salade", "variete": "batavia", "quantite": 11, "unite": "plants"}
    assert "il restait 10 pieds" in svc_evenements.ecart_de_recolte(db_salade, ctx, item, None)
    # La ligne "romaine" (23 plants, sans variété précisée) n'est pas concernée.
    event = _recolter(db_salade, ctx, "salade", 10, variete="batavia")
    assert event.id is not None


# ── Correction d'un événement existant ───────────────────────────────────────

def test_us402_ca8_correction_non_refusee(db_salade, ctx):
    """Corriger une récolte au-delà du stock n'est pas refusé non plus."""
    event = _recolter(db_salade, ctx, "salade", 10)
    assert svc_evenements.corriger_evenement(db_salade, ctx, event.id, {"quantite": 40}, " | corr").quantite == 40


# ── Non-régression : la perte garde son propre contrôle et son propre message ──

def test_inc009_perte_refusee_avec_verbe_perte(db_salade, ctx):
    parsed = {"action": "perte", "culture": "salade", "variete": None,
              "quantite": 50, "unite": "plants"}
    with pytest.raises(StockInsuffisantError) as exc:
        svc_evenements.creer_evenement_confirme(db_salade, ctx, parsed, "texte", None)
    assert "Perte de 50" in str(exc.value)
