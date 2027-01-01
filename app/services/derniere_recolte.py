"""
app/services/derniere_recolte.py — « C'était la dernière » [US-402 / CA10 à CA13]
---------------------------------------------------------------------------------
Quand le nombre de pieds en terre n'est pas connu, aucune récolte ne termine la culture : c'est le
jardinier qui le dit, d'un bouton facultatif proposé après sa récolte (Telegram et PWA). Sans réponse,
rien n'est écrit et rien n'est redemandé.

Le bouton note une `fin_culture` par le chemin de tout geste confirmé (`creer_evenement_confirme`) :
elle se lit au carnet et s'annule comme les autres.
"""
from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy.orm import Session

from app.services import evenements as svc_evenements
from app.services import rattachement_culture as svc_rattachement
from app.services.context import TenantContext
from app.services.permissions import require_role
from database.models import Evenement, Parcelle
from utils.actions import normalize_action
from utils.reste_pieds import Cycle, lire_cycles

log = logging.getLogger("potager")

LIBELLE_BOUTON = "C'était la dernière"
TEXTE_ORIGINE = "[C'était la dernière récolte]"
COMMENTAIRE = "Récoltée en entier"


class RecolteIntrouvableError(LookupError):
    """Ce numéro ne désigne aucune récolte de ce potager."""


def _cycle_de(db: Session, ctx: TenantContext, recolte: Evenement) -> Optional[Cycle]:
    for cycle in lire_cycles(db, ctx.potager_id, culture=recolte.culture):
        if any(e.id == recolte.id for e in cycle.recoltes):
            return cycle
    return None


def _a_terminer(cycle: Optional[Cycle]) -> bool:
    """[CA10, CA11, CA15, CA16] Une culture encore ouverte dont le reste n'est pas connu — jamais une
    reproductrice ni une vivace, jamais une ligne dont le reste est compté."""
    return cycle is not None and cycle.clos_le is None and cycle.reste_inconnu


def _seule_sur_sa_ligne(db: Session, ctx: TenantContext, cycle: Cycle) -> bool:
    """[CA12] Une fin retire toute la ligne : avec deux semis successifs au même endroit, le bouton
    terminerait aussi l'autre. La fin se note alors à la main."""
    if cycle.parcelle_id is None:
        return True
    return len(svc_rattachement.cultures_en_place(
        db, ctx, cycle.culture, cycle.variete or None, cycle.parcelle_id, variete_exacte=True)) <= 1


def a_proposer(db: Session, ctx: TenantContext, evenement_ids: list[int]) -> list[dict]:
    """[CA11] Les récoltes qui viennent d'être notées et dont la culture peut être dite terminée."""
    if not evenement_ids:
        return []
    recoltes = (
        db.query(Evenement)
        .filter(Evenement.potager_id == ctx.potager_id, Evenement.id.in_(evenement_ids),
                Evenement.type_action == "recolte", Evenement.culture.isnot(None))
        .order_by(Evenement.id).all()
    )
    propositions: dict[tuple, dict] = {}
    for recolte in recoltes:
        cycle = _cycle_de(db, ctx, recolte)
        if _a_terminer(cycle) and _seule_sur_sa_ligne(db, ctx, cycle):
            propositions[(cycle.culture, cycle.variete, cycle.parcelle_id)] = {
                "evenement_id": recolte.id, "culture": cycle.culture, "variete": cycle.variete or None,
                "parcelle": cycle.parcelle, "libelle": LIBELLE_BOUTON,
            }
    return list(propositions.values())


def noter(db: Session, ctx: TenantContext, evenement_id: int) -> dict:
    """[CA12, CA13] La fin de la culture de cette récolte, à la date de sa dernière récolte et sans aucun
    nombre de pieds. Un second appui n'écrit rien : `deja` est vrai.

    Rend `{"deja", "evenement_id", "culture", "variete", "parcelle", "date"}`."""
    require_role(ctx, "editor", "enregistrer d'action")
    recolte = db.get(Evenement, evenement_id)
    if (recolte is None or recolte.potager_id != ctx.potager_id or not recolte.culture
            or normalize_action(recolte.type_action) != "recolte"):
        raise RecolteIntrouvableError(evenement_id)
    cycle = _cycle_de(db, ctx, recolte)
    rendu = {
        "deja": True, "evenement_id": None, "culture": recolte.culture, "variete": recolte.variete or None,
        "parcelle": cycle.parcelle if cycle is not None else None, "date": recolte.date.date().isoformat(),
    }
    if not _a_terminer(cycle) or not _seule_sur_sa_ligne(db, ctx, cycle):
        log.info("[US-402 / CA12] Récolte %s : rien à terminer (potager %s)", evenement_id, ctx.potager_id)
        return rendu
    jour = max(e.date for e in cycle.recoltes).date()
    parcelle = db.get(Parcelle, cycle.parcelle_id) if cycle.parcelle_id is not None else None
    parsed = {
        "action": "fin_culture", "culture": cycle.culture, "variete": cycle.variete or None,
        "parcelle": parcelle.nom if parcelle is not None else None, "date": jour.isoformat(),
        "commentaire": COMMENTAIRE, "_ligne_exacte": True,
        "_series": svc_rattachement.series_de_fin(db, ctx, cycle.culture, cycle.variete or None, parcelle, jour),
    }
    fin = svc_evenements.creer_evenement_confirme(db, ctx, parsed, TEXTE_ORIGINE, parcelle)
    log.info("[US-402 / CA12] « C'était la dernière » : fin %s de %s (récolte %s, potager %s)",
             fin.id, cycle.culture, evenement_id, ctx.potager_id)
    return {**rendu, "deja": False, "evenement_id": fin.id, "variete": cycle.variete or None,
            "date": jour.isoformat()}
