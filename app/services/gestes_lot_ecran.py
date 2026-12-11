"""
app/services/gestes_lot_ecran.py — Les gestes d'un lot confirmés à l'écran [US-362]
===================================================================================
La carte d'un lot dormant, dans le Parcours de la pépinière, porte « Clôturer » : la
confirmation se fait SUR LA CARTE, puis « Annuler » reste proposé quelques secondes.

Rien n'est réinventé ici :

* la clôture passe par le chemin d'écriture de tous les gestes confirmés
  (`gestes_conversation.controler` puis `gestes.enregistrer_gestes`) — c'est la même
  clôture que celle dite au compagnon (US-216 / CA8) ;
* « Annuler » est la suppression d'événement existante (`evenements.supprimer_evenement`),
  bornée à un geste de CE lot : une clôture, ou une mise en terre confirmée dans Gaston.
"""
from __future__ import annotations

import logging
from datetime import date

from sqlalchemy.orm import Session

from app.services import evenements as svc_evenements
from app.services import gestes as svc_gestes
from app.services import stock as svc_stock
from app.services.compagnon import gestes_conversation as svc_gestes_dits
from app.services.context import TenantContext
from database.models import Evenement
from utils.actions import normalize_action

log = logging.getLogger("potager")

#: Les gestes qu'un « Annuler » de la carte peut défaire.
ACTIONS_ANNULABLES = ("cloture_lot", "plantation")


class LotIntrouvableError(LookupError):
    """Aucun lot de ce numéro dans ce potager."""


class ClotureImpossibleError(ValueError):
    """Le potager ne peut pas porter cette clôture ; le message dit pourquoi, rien n'est écrit."""


class GesteDuLotIntrouvableError(LookupError):
    """L'événement à annuler n'est pas un geste annulable de ce lot."""


def _lot(db: Session, ctx: TenantContext, numero: int) -> dict:
    lot = svc_stock.lot_pepiniere_par_numero(db, ctx, numero)
    if lot is None:
        raise LotIntrouvableError(f"Aucun lot n° {numero} dans ce potager")
    return lot


def cloturer_lot(db: Session, ctx: TenantContext, numero: int, date_geste: date | None = None) -> dict:
    """[US-362 / CA3, CA6] Clôture le lot `numero`, confirmée sur sa carte.

    `date_geste` est la date à laquelle l'écran lit le potager : la clôture la porte, sinon
    elle resterait invisible à l'écran. Absente ou à venir : aujourd'hui.

    Rend `{evenement_id, numero_lot, godets_soldes, graines_soldees}`. Lève
    `LotIntrouvableError`, `ClotureImpossibleError`, `PermissionInsuffisanteError`
    (un lecteur ne clôture pas) ou `PotagerArchiveError`.
    """
    lot = _lot(db, ctx, numero)
    texte = f"cloture du lot {numero}"
    item = {
        "action": "cloture_lot", "culture": lot.get("culture"), "variete": lot.get("variete"),
        "numero_lot_cite": numero, "date": min(date_geste or date.today(), date.today()).isoformat(), "origine_parsing": "ecran_parcours",
    }
    preparation = svc_gestes_dits.controler(db, ctx, [item], texte)
    if not preparation.items:
        raise ClotureImpossibleError(preparation.precision or f"Le lot {numero} ne peut pas être clôturé.")
    resultat = svc_gestes.enregistrer_gestes(db, ctx, preparation.items, texte)
    if not resultat.complet:
        raise ClotureImpossibleError(resultat.erreur or f"Le lot {numero} ne peut pas être clôturé.")
    ecrit, evenement_id = resultat.enregistres[0]
    log.info("[US-362] Lot n° %s clôturé depuis le Parcours : événement %s (potager %s)",
             numero, evenement_id, ctx.potager_id)
    return {
        "evenement_id": evenement_id, "numero_lot": numero,
        "godets_soldes": ecrit.get("quantite"), "graines_soldees": ecrit.get("nb_graines_semees"),
    }


def _appartient_au_lot(db: Session, ctx: TenantContext, evenement: Evenement, semis_id: int) -> bool:
    if evenement.origine_graines_id == semis_id:
        return True
    godets = {str(i) for i in svc_stock.ids_godets_du_lot(db, ctx, semis_id)}
    return bool(godets & set((evenement.source_evenement_ids or "").split(";")))


def annuler_geste_du_lot(db: Session, ctx: TenantContext, numero: int, evenement_id: int) -> None:
    """[US-362] « Annuler » : retire la clôture ou la mise en terre qui vient d'être confirmée.

    Seul un geste annulable de CE lot, dans CE potager, part ; tout autre identifiant lève
    `GesteDuLotIntrouvableError` sans rien supprimer.
    """
    lot = _lot(db, ctx, numero)
    evenement = db.get(Evenement, evenement_id)
    if (
        evenement is None
        or evenement.potager_id != ctx.potager_id
        or normalize_action(evenement.type_action) not in ACTIONS_ANNULABLES
        or lot.get("semis_id") is None
        or not _appartient_au_lot(db, ctx, evenement, lot["semis_id"])
    ):
        raise GesteDuLotIntrouvableError(f"Ce geste n'est pas annulable sur le lot n° {numero}")
    svc_evenements.supprimer_evenement(db, ctx, evenement_id)
    log.info("[US-362] Geste %s du lot n° %s annulé (potager %s)", evenement_id, numero, ctx.potager_id)
