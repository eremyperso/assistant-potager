"""app/services/operations/message_modele.py — [US-395 / CA1] Ce que le modèle reçoit avec le message.

La date, les parcelles et pépinières, les cultures en place, les lots, les derniers gestes, les derniers échanges et la
demande en préparation, sous la forme mesurée par l'essai de lecture de l'US-394. Les identifiants C…, L… et G… sont ceux
d'`etat.lire`, que les contrôles savent relire.

Le message du jardinier est recopié en fin, tel quel : rien ici ne le lit.
"""
from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.services.context import TenantContext
from app.services.operations import etat, proposition
from database.models import Parcelle
from utils.reste_pieds import lire_cycles
from utils.stock import calcul_lots_pepiniere

#: Les derniers échanges montrés au modèle.
NB_ECHANGES = 5
#: Une culture terminée reste citée ce temps-là : on en reparle encore après coup.
JOURS_TERMINEES = 30
_SORTS = {"prete": "prête", "a_preciser": "à préciser", "impossible": "impossible"}


def _nombre(q: float) -> str:
    return f"{q:g}".replace(".", ",")


def _cumul(recoltes: list) -> str:
    """Les récoltes unité par unité, sans rien convertir."""
    total: dict[str, float] = {}
    for e in recoltes:
        if e.quantite:
            total[e.unite or ""] = total.get(e.unite or "", 0) + float(e.quantite)
    return " + ".join(f"{_nombre(round(q, 3))} {u}".strip() for u, q in total.items())


def _culture(cible: etat.CultureCible, cycle) -> str:
    morceaux = [f"{cible.culture} {cible.variete}".strip(), cible.parcelle or "sans parcelle"]
    if cible.depuis:
        morceaux.append(f"depuis le {cible.depuis.isoformat()}")
    cumul = _cumul(cycle.recoltes) if cycle else ""
    if cible.restant is not None:
        morceaux.append(f"{_nombre(cible.restant)} plant(s) restant(s)")
    else:
        morceaux.append("en récolte, nombre de plants inconnu" if cumul else "nombre de plants inconnu")
    if cumul:
        morceaux.append(f"déjà récolté : {cumul}")
    return f"- {cible.id} : " + ", ".join(morceaux)


def _lot(cible: etat.LotCible, lot: dict) -> str:
    morceaux = [f"{cible.culture} {cible.variete}".strip(), cible.parcelle or "sans parcelle"]
    if lot.get("date_semis"):
        morceaux.append(f"semé le {lot['date_semis']:%Y-%m-%d}")
    if lot.get("graines_semees"):
        morceaux.append(f"{_nombre(lot['graines_semees'])} graines semées")
    leves = lot.get("nb_leves")
    morceaux.append(f"{_nombre(leves)} levées" if leves is not None else "levée non notée")
    morceaux.append(f"{cible.godets} plants en godet" if lot.get("nb_mises_en_godet") else "pas encore en godet")
    return f"- {cible.id} : " + ", ".join(morceaux)


def etat_du_potager(db: Session, ctx: TenantContext, potager: etat.Potager, jour: date) -> str:
    pid = ctx.potager_id
    cycles = lire_cycles(db, pid, datetime.combine(jour, time.max))
    par_geste = {e.id: c for c in cycles if c.clos_le is None for e in c.installations}
    fiches = {p.id: p for p in db.query(Parcelle).filter(Parcelle.potager_id == pid)}
    lots = {lot.get("semis_id"): lot for lot in calcul_lots_pepiniere(db, None, potager_id=pid)}

    blocs: list[tuple[str, list[str]]] = []
    parcelles = []
    for p in potager.parcelles:
        fiche = fiches.get(p.id)
        surface = f", {_nombre(fiche.superficie_m2)} m²" if fiche is not None and fiche.superficie_m2 else ""
        abri = ""
        if p.pepiniere:
            abri = f", pépinière {fiche.type_pepiniere}" if fiche is not None and fiche.type_pepiniere else ", pépinière"
        parcelles.append(f"- {p.nom}{surface}{abri}")
    blocs.append(("PARCELLES", parcelles))
    blocs.append(("CULTURES EN PLACE", [_culture(c, par_geste.get(int(c.id[1:]))) for c in potager.cultures]))
    limite = jour - timedelta(days=JOURS_TERMINEES)
    blocs.append(("CULTURES TERMINÉES", [
        f"- {' '.join(x for x in (c.culture, c.variete) if x)}, {c.parcelle or 'sans parcelle'}, "
        f"terminée le {c.clos_le:%Y-%m-%d}"
        for c in cycles if c.clos_le is not None and c.clos_le.date() >= limite
    ]))
    blocs.append(("LOTS EN PÉPINIÈRE", [_lot(x, lots.get(x.semis_id) or {}) for x in potager.lots]))
    blocs.append(("DERNIERS GESTES NOTÉS", [f"- {g.id} : {g.libelle}" + (f", {g.parcelle}" if g.parcelle else "")
                                            for g in reversed(potager.gestes)]))
    lignes = [ligne for titre, contenu in blocs if contenu for ligne in (titre, *contenu)]
    return "\n".join(lignes) or "Le potager est vide."


def demande_en_preparation(demande: list[tuple[int, dict, dict]]) -> str:
    """`demande` : (numéro, fiche, sort) de chaque opération qui attend. La fiche est rendue pour pouvoir être recopiée."""
    lignes = []
    for rang, fiche, sort in demande:
        fait = _SORTS.get(sort.get("sort"), sort.get("sort") or "")
        if sort.get("motifs"):
            fait += " (" + " ".join(sort["motifs"]) + ")"
        if sort.get("au_bouton"):
            fait += " (ne s'écrit qu'au bouton)"
        lignes.append(f"{rang}. {fait} — {json.dumps(fiche, ensure_ascii=False)}")
    return "\n".join(lignes)


def composer(
    db: Session, ctx: TenantContext, potager: etat.Potager, message: str, instant: datetime, jour: date,
    echanges: list[tuple[datetime, str, str]], demande: list[tuple[int, dict, dict]], perimee: bool = False,
) -> str:
    """L'envoi d'un message. `instant` et les moments des `echanges` sont à l'heure du jardinier."""
    blocs = [f"Nous sommes le {jour.isoformat()}, il est {instant:%H:%M}.",
             "ÉTAT DU POTAGER\n" + etat_du_potager(db, ctx, potager, jour)]
    if echanges:
        blocs.append("DERNIERS ÉCHANGES\n" + "\n".join(
            f"[{quand:%Y-%m-%d %H:%M}] Jardinier : {dit}\n[{quand:%Y-%m-%d %H:%M}] Toi : {reponse}"
            for quand, dit, reponse in echanges[-NB_ECHANGES:]))
    if demande:
        blocs.append("DEMANDE EN PRÉPARATION (rien n'en est noté)\n" + demande_en_preparation(demande))
    elif perimee:
        blocs.append(f"La dernière demande, restée sans réponse plus de {int(proposition.DELAI_ACCORD.total_seconds())} "
                     "secondes, est périmée : elle n'a pas été notée.")
    blocs.append("LE JARDINIER DIT\n" + message)
    return "\n\n".join(blocs)
