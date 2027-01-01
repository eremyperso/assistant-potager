"""
[US-365] La culture de saison d'un geste, et la fiche d'une culture terminée
===========================================================================
Une **culture de saison** est une série (US-070, US-320) sur une parcelle : le couple
(`serie_id`, `parcelle_id`), `serie_id` étant l'id de son geste d'origine — la valeur
que US-364 écrit dans `source_evenement_ids`. Un même lot planté sur deux parcelles
fait donc deux cultures de saison.

Deux lectures, sans aucune écriture :

* `series_des_evenements` dit, pour des gestes du Journal, quelle fiche ils ouvrent ;
* `suivi_serie` rend le suivi d'UNE culture de saison, en place ou terminée, avec son
  carnet complet.

L'attribution d'un geste suit le lien écrit d'abord (US-364), sinon la série
reconstituée : les tuiles de `recalage_calendrier.lire_tuiles`, découpées aux fins de
culture. Horizon inchangé : les séries ouvertes depuis moins de 365 jours.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date as _date, datetime, time, timedelta
from typing import Iterable, Optional

from sqlalchemy.orm import Session, joinedload

from app.services import etapes_culture as svc_etapes
from app.services import rattachement_culture as svc_rattachement
from app.services import recalage_calendrier as svc_recalage
from app.services import suivi_culture as svc_suivi
from app.services.context import TenantContext
from database.models import Evenement, Parcelle
from utils.culture_resolve import normaliser_culture

log = logging.getLogger("potager")

#: (id de l'origine de la série, id de la parcelle)
Cle = tuple[int, int]


@dataclass
class _Saison:
    """Une culture de saison et les gestes de tuile (récoltes, levées, pertes, fin) qui sont les siens."""
    serie: svc_recalage.Serie
    tuile: svc_recalage.TuileLue
    fin: Optional[svc_recalage.Geste] = None
    recoltes: list[svc_recalage.Geste] = field(default_factory=list)
    suivis: list[svc_recalage.Geste] = field(default_factory=list)

    def ouverte_le(self, jour: _date) -> bool:
        return self.serie.origine.jour <= jour and (self.fin is None or jour <= self.fin.jour)


@dataclass
class _Lecture:
    saisons: dict[Cle, _Saison]
    #: id d'un événement → les cultures de saison auxquelles il appartient, la première ouvre sa fiche
    appartenance: dict[int, list[Cle]]
    evenements: dict[int, Evenement]


def _saisons_de_tuile(
    tuile: svc_recalage.TuileLue, index: dict[int, svc_recalage.Geste], jour: _date,
    toute_histoire: bool = False,
) -> list[_Saison]:
    """Les séries d'une tuile, chacune avec sa fin, ses récoltes et ses suivis.

    [US-366] `toute_histoire` garde aussi les séries ouvertes il y a plus de 365 jours."""
    horizon = jour - timedelta(days=svc_recalage.HORIZON_SERIE_JOURS)
    saisons = [
        _Saison(serie=s, tuile=tuile)
        for s in svc_recalage.construire_series(tuile.origines, index)
        if toute_histoire or s.origine.jour >= horizon
    ]
    par_origine = {s.serie.origine.id: s for s in saisons}

    fins = sorted(
        (g for g in tuile.suivis if g.action == svc_recalage.ACTION_FIN_CULTURE),
        key=lambda g: (g.jour, g.id),
    )
    for fin in fins:
        citees = [par_origine[i] for i in fin.source_ids if i in par_origine]
        closes = citees or [s for s in saisons if s.ouverte_le(fin.jour)]
        for saison in closes:
            if saison.fin is None:
                saison.fin = fin
                saison.suivis.append(fin)

    for geste in tuile.suivis:
        if geste.action == svc_recalage.ACTION_FIN_CULTURE:
            continue
        if geste.action == svc_recalage.ACTION_LEVEE:
            cible = next(
                (s for s in saisons if s.serie.semis is not None and s.serie.semis.id == geste.origine_graines_id), None,
            )
        else:
            cible = next((par_origine[i] for i in geste.source_ids if i in par_origine), None) \
                or next((s for s in saisons if s.ouverte_le(geste.jour)), None)
        if cible is not None:
            cible.suivis.append(geste)

    # Les récoltes sans lien ne traversent pas une fin de culture : chaque cycle répartit les siennes.
    sans_lien: dict[Optional[int], list[svc_recalage.Geste]] = {}
    for recolte in tuile.recoltes:
        liee = next((par_origine[i] for i in recolte.source_ids if i in par_origine), None)
        if liee is not None:
            liee.recoltes.append(recolte)
            continue
        ouverte = next((s for s in saisons if s.ouverte_le(recolte.jour)), None)
        if ouverte is not None:
            sans_lien.setdefault(ouverte.fin.id if ouverte.fin else None, []).append(recolte)
    for id_fin, recoltes in sans_lien.items():
        cycle = [s for s in saisons if (s.fin.id if s.fin else None) == id_fin]
        reparties, _ = svc_recalage.rattacher_recoltes([s.serie for s in cycle], recoltes, tuile.organe)
        for saison, siennes in zip(cycle, reparties):
            saison.recoltes.extend(siennes)
        if toute_histoire:
            # [US-366] Une végétative close par sa 1re récolte (règle de projection, US-070) garde
            # les suivantes — la pesée du même jour, la 2e cueillette : la série en terre la plus récente.
            prises = {g.id for siennes in reparties for g in siennes}
            for recolte in recoltes:
                if recolte.id in prises:
                    continue
                avant = [s for s in cycle if s.serie.origine.jour <= recolte.jour]
                if avant:
                    max(avant, key=lambda s: (s.serie.origine.jour, s.serie.origine.id)).recoltes.append(recolte)
    return saisons


def lire_saisons(
    db: Session, ctx: TenantContext, cultures: Iterable[str], jour: _date, *, toute_histoire: bool = False,
) -> _Lecture:
    """Les cultures de saison de `cultures` à `jour`, et l'appartenance de chaque événement.

    [US-366] `toute_histoire` : toutes les séries du potager, sans l'horizon de 365 jours
    ni le plancher de deux ans des gestes lus (le bilan de saison). Par défaut, inchangé."""
    cultures = [c for c in cultures if c and c.strip()]
    tuiles, index = svc_recalage.lire_tuiles(db, cultures, ctx.potager_id, jour, toute_histoire=toute_histoire)
    pepinieres = {
        pid for (pid,) in db.query(Parcelle.id)
        .filter(Parcelle.potager_id == ctx.potager_id, Parcelle.est_pepiniere.is_(True)).all()
    }
    saisons: dict[Cle, _Saison] = {}
    appartenance: dict[int, list[Cle]] = {}

    def ajouter(evenement_id: int, cle: Cle) -> None:
        cles = appartenance.setdefault(evenement_id, [])
        if cle not in cles:
            cles.append(cle)

    for tuile in tuiles:
        for saison in _saisons_de_tuile(tuile, index, jour, toute_histoire):
            # [US-194 / CA4] Un semis de pépinière pas encore planté n'est pas une culture de saison.
            if tuile.parcelle_id in pepinieres and saison.serie.plantation is None:
                continue
            cle = (saison.serie.origine.id, tuile.parcelle_id)
            saisons.setdefault(cle, saison)
            for geste in (*saison.recoltes, *saison.suivis):
                ajouter(geste.id, cle)

    demandees = {normaliser_culture(c) for c in cultures}
    requete = (
        db.query(Evenement)
        .options(joinedload(Evenement.parcelle_rel))
        .filter(Evenement.potager_id == ctx.potager_id, Evenement.culture.isnot(None))
        .filter(Evenement.date <= datetime.combine(jour, time.max))
    )
    if not toute_histoire:
        plancher = datetime.combine(jour - timedelta(days=2 * svc_recalage.HORIZON_SERIE_JOURS), time.min)
        requete = requete.filter(Evenement.date >= plancher)
    evenements = {e.id: e for e in requete.all() if normaliser_culture(e.culture) in demandees}

    par_semis: dict[int, list[Cle]] = {}
    for cle, saison in saisons.items():
        if saison.serie.semis is not None:
            par_semis.setdefault(saison.serie.semis.id, []).append(cle)

    for e in sorted(evenements.values(), key=lambda x: (x.date, x.id)):
        geste = svc_recalage._geste(e)
        action = e.type_action
        if action == svc_recalage.ACTION_PLANTATION:
            semis = svc_recalage.semis_chaine(geste, index)
            cle = (semis.id if semis else e.id, e.parcelle_id)
            if cle in saisons:
                ajouter(e.id, cle)
        elif action == svc_recalage.ACTION_SEMIS:
            for cle in par_semis.get(e.id, []):
                ajouter(e.id, cle)
        elif e.origine_graines_id in par_semis:
            # Godets et gestes du lot de pépinière : ils sont de chaque culture qui en sort.
            for cle in par_semis[e.origine_graines_id]:
                ajouter(e.id, cle)
        elif action in svc_rattachement.ACTIONS_SANS_QUESTION and e.parcelle_id is not None:
            # Soins et notes : le lien écrit, sinon les séries de la ligne ouvertes ce jour-là.
            de_la_ligne = [
                (cle, s) for cle, s in saisons.items()
                if cle[1] == e.parcelle_id and s.tuile.culture == geste.culture
                and (not geste.variete or s.tuile.variete in ("", geste.variete))
            ]
            liees = [cle for cle, _ in de_la_ligne if cle[0] in geste.source_ids]
            for cle in liees or [cle for cle, s in de_la_ligne if s.ouverte_le(geste.jour)]:
                ajouter(e.id, cle)

    return _Lecture(saisons=saisons, appartenance=appartenance, evenements=evenements)


def series_des_evenements(
    db: Session, ctx: TenantContext, evenements: Iterable[Evenement], date_ref: Optional[_date] = None,
) -> dict[int, Cle]:
    """[CA2] id d'événement → (serie_id, parcelle_id) de SA culture de saison.

    Un événement qu'aucune culture de saison ne revendique est absent du résultat."""
    evenements = list(evenements)
    cultures = {e.culture for e in evenements if e.culture}
    if not cultures:
        return {}
    today = _date.today()
    lecture = lire_saisons(db, ctx, cultures, min(date_ref, today) if date_ref else today)
    resultat: dict[int, Cle] = {}
    for e in evenements:
        cles = lecture.appartenance.get(e.id)
        if not cles:
            continue
        resultat[e.id] = next((c for c in cles if c[1] == e.parcelle_id), cles[0])
    return resultat


def suivi_serie(
    db: Session, ctx: TenantContext, serie_id: int,
    parcelle_id: Optional[int] = None, date_ref: Optional[_date] = None,
) -> dict:
    """[CA1, CA3, CA4, CA6] Le suivi d'une culture de saison, en place ou non.

    Même forme que `suivi_culture.suivi_culture`, plus `serie_id`, `en_place`,
    `terminee_le` et `carnet` (les `Evenement` de cette culture, du plus récent au plus
    ancien). Lève LookupError si la série n'existe pas dans ce potager à la date."""
    today = _date.today()
    dr = min(date_ref, today) if date_ref else None
    jour = dr or today
    origine = (
        db.query(Evenement)
        .filter(Evenement.id == serie_id, Evenement.potager_id == ctx.potager_id)
        .first()
    )
    if origine is None or not origine.culture:
        raise LookupError(f"série {serie_id}")

    # [US-370] La carte bilan d'une saison passée lit une série d'avant l'horizon de 365 jours :
    # on ne remonte toute l'histoire que si la lecture courante ne la trouve pas.
    for toute_histoire in (False, True):
        lecture = lire_saisons(db, ctx, [origine.culture], jour, toute_histoire=toute_histoire)
        cles = sorted(
            c for c in lecture.saisons if c[0] == serie_id and (parcelle_id is None or c[1] == parcelle_id)
        )
        if cles:
            break
    if not cles:
        raise LookupError(f"série {serie_id} au {jour.isoformat()}")
    cle = cles[0]
    saison = lecture.saisons[cle]
    tuile = saison.tuile
    parcelle = db.get(Parcelle, cle[1])
    carnet = sorted(
        (e for i, e in lecture.evenements.items() if cle in lecture.appartenance.get(i, ())),
        key=lambda e: (e.date, e.id), reverse=True,
    )

    # [CA6] En place à la date lue : pas de fin atteinte, la ligne au Plan, la série encore garnie.
    base = None
    if saison.fin is None or saison.fin.jour > jour:
        en_place = svc_rattachement.cultures_en_place(
            db, ctx, tuile.nom_culture, tuile.nom_variete or None, cle[1], jour, variete_exacte=True,
        )
        if any(str(serie_id) in c.series.split(";") for c in en_place):
            try:
                base = svc_suivi.suivi_culture(
                    db, ctx, cle[1], tuile.nom_culture, tuile.nom_variete or None, date_ref,
                )
            except LookupError:
                base = None

    mouvements = [g.jour for g in (*saison.recoltes, *saison.suivis) if g.action != svc_recalage.ACTION_LEVEE]
    if base is not None:
        terminee_le = None
    elif saison.fin is not None:
        terminee_le = saison.fin.jour
    else:
        terminee_le = max(mouvements) if mouvements else None   # soldée sans fin de culture

    if base is not None and (base.get("etapes") or {}).get("serie_id") == serie_id:
        etapes = base["etapes"]
    else:
        ids = {saison.serie.origine.id, *(g.id for g in (*saison.recoltes, *saison.suivis))}
        if saison.serie.plantation is not None:
            ids.add(saison.serie.plantation.id)
        etapes = svc_etapes.etapes_de_serie(
            serie=saison.serie, recoltes=saison.recoltes, suivis=saison.suivis,
            soldee_le=terminee_le if saison.fin is None else None,
            itineraire=tuile.itineraire, sources=svc_etapes._sources(db, ids), date_ref=jour,
        ).en_dict()

    seule_de_sa_ligne = sum(1 for s in lecture.saisons.values() if s.tuile is tuile) == 1
    if base is not None:
        suivi = dict(base)
    else:
        installation = db.get(
            Evenement, (saison.serie.plantation or saison.serie.origine).id,
        )
        suivi = {
            "parcelle_id": cle[1],
            "parcelle": parcelle.nom if parcelle is not None else None,
            "est_pepiniere": bool(parcelle is not None and parcelle.est_pepiniere),
            "culture": tuile.nom_culture,
            "variete": tuile.nom_variete or None,
            "quantite": None,
            "unite": "plants",
            "date_ref_effective": jour.isoformat(),
            "rangs": [],
            "position_source": None,
            "place": None,
            "origine": svc_suivi._origine(db, installation, origine),
        }
    suivi["etapes"] = etapes
    if base is None or not seule_de_sa_ligne:
        suivi["recolte"] = _cumul(lecture, saison)
        suivi["notes"] = [
            {"id": e.id, "date": e.date.date().isoformat(),
             "texte": (e.commentaire or e.texte_original or "").strip(), "dictee": None}
            for e in carnet if e.type_action == "observation"
        ][: svc_suivi.NOTES_MAX]
    suivi["serie_id"] = serie_id
    suivi["en_place"] = base is not None
    suivi["terminee_le"] = terminee_le.isoformat() if terminee_le else None
    suivi["carnet"] = carnet
    log.info(
        "[US-365] Suivi de saison : potager_id=%s serie=%s parcelle=%s en_place=%s terminee_le=%s carnet=%d",
        ctx.potager_id, serie_id, cle[1], suivi["en_place"], suivi["terminee_le"], len(carnet),
    )
    return suivi


def _cumul(lecture: _Lecture, saison: _Saison) -> Optional[dict]:
    """Ce qui a été récolté sur cette culture de saison, avec les unités de `suivi_culture` (S7)."""
    kg = 0.0
    autres: dict[str, float] = {}
    for geste in saison.recoltes:
        e = lecture.evenements.get(geste.id)
        if e is None or not e.quantite:
            continue
        unite = (e.unite or "").strip().lower()
        if unite in svc_suivi._UNITES_POIDS:
            kg += float(e.quantite) * svc_suivi._UNITES_POIDS[unite]
        else:
            autres[unite or "unités"] = autres.get(unite or "unités", 0.0) + float(e.quantite)
    if kg > 0:
        return {"quantite": round(kg, 1), "unite": "kg"}
    if autres:
        unite, quantite = max(autres.items(), key=lambda kv: kv[1])
        return {"quantite": round(quantite, 1), "unite": unite}
    return None
