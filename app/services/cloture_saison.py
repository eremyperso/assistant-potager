"""
app/services/cloture_saison.py — Clore les cultures oubliées en une confirmation [US-374]
=======================================================================================

Ce que la revue liste (les cultures « à clore » du bilan d'US-366), la date proposée, et les trois gestes du
jardinier : clore, écarter (« encore en place »), corriger la date d'une fin. Aucune écriture propre : une fin
passe par le chemin de confirmation existant (`creer_evenement_confirme`), une date par `corriger_evenement`.

Une fin de culture retire TOUTE la ligne (culture, variété, parcelle) du Plan (US-320) : une ligne qui porte
aussi une culture non cochée ou encore en cours n'est pas close, elle est refusée et dite.
"""
from __future__ import annotations

import logging
from datetime import date as _date, datetime

from sqlalchemy.orm import Session

from app.services import bilan_saison as svc_bilan
from app.services import evenements as svc_evenements
from app.services import recalage_calendrier as svc_recalage
from app.services.context import TenantContext
from app.services.permissions import require_potager_non_archive, require_role
from database.models import ClotureEcartee, Evenement, Potager

log = logging.getLogger("potager")

TEXTE_CLOTURE = "Clôture de saison"
COMMENTAIRE_RECOLTEE = "Récoltée en entier"
MOTIF_RECOLTE = "derniere_recolte"
MOTIF_GESTE = "dernier_geste"


class ClotureRefusee(ValueError):
    """Le geste demandé ne peut pas s'écrire ; le message se lit tel quel."""


def _date_proposee(c: svc_bilan.CultureDeSaison) -> tuple[_date, str]:
    """[CA2] La dernière récolte, sinon le dernier geste."""
    derniere = c.recolte.get("derniere")
    return (_date.fromisoformat(derniere), MOTIF_RECOLTE) if derniere else (c.dernier_geste, MOTIF_GESTE)


def _est_vegetative(db: Session, ctx: TenantContext, culture: str) -> bool:
    return svc_evenements.get_type_organe(db, culture, potager_id=ctx.potager_id) == svc_recalage.ORGANE_VEGETATIF


_LIBELLES_GESTE = {"recolte": "récolte", "observation": "note", "mise_en_godet": "mise en godet", "levee": "levée"}


def _libelle_dernier_geste(c: svc_bilan.CultureDeSaison) -> str | None:
    """Ce qu'était le dernier geste (« plantation »), pour dire d'où vient la date proposée."""
    du_jour = [g for g in c._gestes if g.date and g.date.date() == c.dernier_geste
               and (g.parcelle_id == c.parcelle_id or g.id in c.rattachements)]
    if not du_jour:
        return None
    action = max(du_jour, key=lambda g: g.id).type_action
    return _LIBELLES_GESTE.get(action, action.replace("_", " "))


def _est_recoltee(db: Session, ctx: TenantContext, c: svc_bilan.CultureDeSaison) -> bool:
    """[CA4] Le motif se déduit, sans choix du jardinier : une culture végétative qui a été récoltée l'a été en
    entier ; toute autre fin est une « fin de culture »."""
    return bool(c.recolte.get("derniere")) and _est_vegetative(db, ctx, c.culture)


def lire_revue(db: Session, ctx: TenantContext, date_ref: _date | None = None) -> dict:
    """[CA1, CA2] Les cultures à clore, chacune avec son dernier geste et la date proposée. Les « encore en
    place » y restent, marquées `ecartee` : la revue permet de les remettre à clore (CA3)."""
    bilan = svc_bilan.lire_bilan(db, ctx, date_ref)
    cultures = []
    for c in bilan.cultures:
        if c.statut != svc_bilan.STATUT_A_CLORE:
            continue
        proposee, motif = _date_proposee(c)
        cultures.append({
            "id": c.id, "ecartee": c.ecartee, "culture": c.culture, "variete": c.variete, "parcelle": c.parcelle,
            "en_terre_le": c.en_terre_le.isoformat(), "dernier_geste": c.dernier_geste.isoformat(),
            "derniere_recolte": c.recolte.get("derniere"), "date_proposee": proposee.isoformat(), "motif": motif,
            "vegetative": _est_vegetative(db, ctx, c.culture), "recoltee": _est_recoltee(db, ctx, c),
            "nb_recoltes": c.recolte.get("nb_recoltes", 0), "dernier_geste_libelle": _libelle_dernier_geste(c),
        })
    potager = db.get(Potager, ctx.potager_id)
    return {
        "date_ref": bilan.jour.isoformat(),
        "deja_proposee": bool(potager is not None and potager.cloture_proposee_le),
        "cultures": cultures,
    }


def noter_proposition(db: Session, ctx: TenantContext) -> None:
    """[CA6 / D8] La clôture a été proposée à ce potager : une seule fois, pour tous ses membres."""
    require_role(ctx, "editor", "clore des cultures")
    potager = db.get(Potager, ctx.potager_id)
    if potager is not None and potager.cloture_proposee_le is None:
        potager.cloture_proposee_le = datetime.now()
        db.commit()
        log.info("[US-374 / CA6] clôture de saison proposée (potager %s)", ctx.potager_id)


def ecarter(db: Session, ctx: TenantContext, culture_id: str, date_ref: _date | None = None) -> None:
    """[CA3] « Encore en place » : plus proposée tant qu'aucun geste plus récent n'apparaît."""
    require_role(ctx, "editor", "clore des cultures")
    require_potager_non_archive(db, ctx, "clore des cultures")
    c = next((c for c in svc_bilan.lire_bilan(db, ctx, date_ref).cultures if c.id == culture_id), None)
    if c is None:
        raise LookupError(culture_id)
    ligne = (db.query(ClotureEcartee)
             .filter(ClotureEcartee.potager_id == ctx.potager_id, ClotureEcartee.culture_saison_id == culture_id)
             .first())
    if ligne is None:
        ligne = ClotureEcartee(potager_id=ctx.potager_id, culture_saison_id=culture_id)
        db.add(ligne)
    ligne.dernier_geste = c.dernier_geste
    ligne.ecartee_le = datetime.now()
    db.commit()
    log.info("[US-374 / CA3] %s « encore en place » (potager %s)", culture_id, ctx.potager_id)


def reproposer(db: Session, ctx: TenantContext, culture_id: str) -> None:
    """[CA3] « Annuler » un « encore en place » : la culture revient dans la revue."""
    require_role(ctx, "editor", "clore des cultures")
    require_potager_non_archive(db, ctx, "clore des cultures")
    (db.query(ClotureEcartee)
     .filter(ClotureEcartee.potager_id == ctx.potager_id, ClotureEcartee.culture_saison_id == culture_id)
     .delete())
    db.commit()
    log.info("[US-374 / CA3] %s de nouveau à clore (potager %s)", culture_id, ctx.potager_id)


def _ligne(c: svc_bilan.CultureDeSaison) -> tuple:
    return (c.parcelle_id, c.cle_culture, (c.variete or "").strip().lower())


def _controler_date(c: svc_bilan.CultureDeSaison, jour: _date, aujourdhui: _date) -> None:
    plancher, quoi = c.en_terre_le, "la mise en terre"
    if c.recolte.get("derniere"):
        plancher, quoi = _date.fromisoformat(c.recolte["derniere"]), "la dernière récolte"
    if jour < plancher:
        raise ClotureRefusee(f"La date précède {quoi} ({plancher.strftime('%d/%m/%Y')}).")
    if jour > aujourdhui:
        raise ClotureRefusee("La date est dans le futur.")


def clore(db: Session, ctx: TenantContext, choix: list[dict], date_ref: _date | None = None) -> dict:
    """[CA3, CA4] Écrit une `fin_culture` datée par ligne cochée. Chaque `choix` : `id`, `date`.

    Rend `closes` et `refus` (avec leur raison) : un refus n'empêche pas les autres clôtures."""
    require_role(ctx, "editor", "clore des cultures")
    require_potager_non_archive(db, ctx, "clore des cultures")
    bilan = svc_bilan.lire_bilan(db, ctx, date_ref)
    par_id = {c.id: c for c in bilan.cultures}
    closes: list[dict] = []
    refus: list[dict] = []
    lignes: dict[tuple, list[tuple]] = {}
    for item in choix:
        c = par_id.get(item["id"])
        if c is None or c.statut != svc_bilan.STATUT_A_CLORE:
            refus.append({"id": item["id"], "raison": "Cette culture n'est plus à clore."})
            continue
        jour = item.get("date") or _date_proposee(c)[0]
        try:
            _controler_date(c, jour, bilan.jour)
        except ClotureRefusee as exc:
            refus.append({"id": c.id, "raison": str(exc)})
            continue
        lignes.setdefault(_ligne(c), []).append((c, jour, _est_recoltee(db, ctx, c)))

    for cle, retenues in lignes.items():
        choisies = {c.id for c, _j, _r in retenues}
        jour = max(j for _c, j, _r in retenues)
        restent = [c for c in bilan.cultures
                   if _ligne(c) == cle and c.id not in choisies and c.fin is None and c.en_terre_le <= jour]
        if restent:
            raison = ("La même ligne porte une autre culture non cochée ou encore en cours : la fin les "
                      "retirerait toutes. Cochez-les ensemble ou notez une perte chiffrée.")
            refus += [{"id": c.id, "raison": raison} for c, _j, _r in retenues]
            continue
        c = retenues[0][0]
        parsed = {
            "action": "fin_culture", "culture": c.culture, "variete": c.variete, "parcelle": c.parcelle,
            "date": jour.isoformat(), "_ligne_exacte": True,
            "_series": ";".join(str(x.serie_id) for x, _j, _r in retenues),
            # [CA4] « récoltée » n'est qu'un libellé : la même fin, les mêmes pieds terminés (US-363).
            "commentaire": COMMENTAIRE_RECOLTEE if all(r for _c, _j, r in retenues) else None,
        }
        try:
            parcelle = (svc_evenements.resolve_parcelle(db, c.parcelle, potager_id=ctx.potager_id)
                        if c.parcelle else None)
            event = svc_evenements.creer_evenement_confirme(db, ctx, parsed, TEXTE_CLOTURE, parcelle)
        except svc_evenements.EvenementInvalideError as exc:
            db.rollback()
            log.info("[US-374] fin refusée pour %s : %s", c.id, exc)
            refus += [{"id": x.id, "raison": str(exc)} for x, _j, _r in retenues]
            continue
        closes += [{"id": x.id, "evenement_id": event.id, "date": jour.isoformat()} for x, _j, _r in retenues]
    log.info("[US-374 / CA3] clôture de saison : %d close(s), %d refus (potager %s)",
             len(closes), len(refus), ctx.potager_id)
    return {"closes": closes, "refus": refus}


def corriger_date_de_fin(db: Session, ctx: TenantContext, evenement_id: int, jour: _date) -> Evenement:
    """[CA5] La date d'une fin de culture existante, par la correction des gestes. Aucun second geste."""
    require_role(ctx, "editor", "corriger un événement")
    event = db.get(Evenement, evenement_id)
    if event is None or event.potager_id != ctx.potager_id or event.type_action != svc_recalage.ACTION_FIN_CULTURE:
        raise LookupError(evenement_id)
    bilan = svc_bilan.lire_bilan(db, ctx, None)
    c = next((c for c in bilan.cultures if c.fin_id == evenement_id), None)
    if c is not None:
        _controler_date(c, jour, bilan.jour)
    elif jour > bilan.jour:
        raise ClotureRefusee("La date est dans le futur.")
    ancienne = event.date.date().isoformat()
    corrige = svc_evenements.corriger_evenement(
        db, ctx, evenement_id, {"date": jour.isoformat()},
        f" [Corrigé le {_date.today().isoformat()} : date {ancienne} → {jour.isoformat()}]",
    )
    log.info("[US-374 / CA5] fin %s : %s → %s (potager %s)", evenement_id, ancienne, jour, ctx.potager_id)
    return corrige
