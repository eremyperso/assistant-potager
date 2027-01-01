"""
app/services/capacites/situation.py — La capacité `situation_culture` : « est-ce le moment ? » [US-339]
=====================================================================================================

Pour une culture dite par le jardinier, une seule réponse rend ce que la PWA montre à plusieurs endroits :

- le **verdict de saison** de la fiche culture, toutes actions confondues (CA1, CA2) —
  `app/services/situation_culture.py` fait le même choix que la section « Maintenant », sur les mêmes
  lectures (`GET /plan/confiances/candidates`, `GET /plan/calendriers`) ;
- **où elle en est chez lui** (CA3) : parcelles du Plan avec leur étape (US-320), lots de la Pépinière,
  récoltes notées au carnet cette saison ;
- **ses chiffres** (CA4) : ceux de l'écran Statistiques — pieds actifs et rendement cumulé pour une
  culture reproductive, pieds restants pour une végétative ;
- le **geste suivant** plausible (CA5), jamais écrit : la proposition reste à `proposer_geste`.

Une culture inconnue du référentiel est dite comme telle, sans verdict (CA6). Aucune règle n'est recopiée :
chaque morceau vient de la fonction d'endpoint que l'écran appelle (R3 de `07_REGLE_D_UNE_CAPACITE.md`).
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.services import situation_culture as svc_situation
from app.services.capacites.lectures import (TEXTE_AJOUTER_UNE_CULTURE, _api, _appeler, _cle, _date_iso, _enveloppe,
                                             _ligne_statistique, _texte, meteo_a_venir)
from app.services.capacites.registre import AppelCapacite, Capacite, RefusCapacite, enregistrer_capacite
from database.models import CultureConfig
from utils.culture_resolve import _meilleure_correspondance, normaliser_culture

log = logging.getLogger("potager")

RECOLTES_MAX = 100
PARCELLES_MAX = 20

#: [CA5] Le geste suivant d'un lot de pépinière, tel que la Pépinière le suggère.
_GESTE_DE_LOT = {
    "mise_en_godet": "mettre en godet", "repiquage": "mettre en godet", "endurcissement": "endurcir",
    "plantation": "planter", "planter": "planter",
}


def referentiel(db: Session, potager_id: Optional[int]) -> list[str]:
    """Les cultures du référentiel visibles de ce potager (catalogue partagé et cultures propres)."""
    lignes = (db.query(CultureConfig.nom)
              .filter(or_(CultureConfig.potager_id == potager_id, CultureConfig.potager_id.is_(None))).all())
    return sorted({nom for (nom,) in lignes if nom})


def resoudre_culture(db: Session, potager_id: Optional[int], dite: str) -> Optional[str]:
    """[CA1] La culture du référentiel que le jardinier désigne : nom exact, puis faute courante ou pluriel
    (Levenshtein ≤ 2, « salades » → « salade »), puis mot contenu. `None` : culture inconnue (CA6).
    « salade » reste « salade » : elle a sa propre fiche, jamais remplacée par « laitue »."""
    return _meilleure_correspondance(dite, referentiel(db, potager_id))


def _chez_toi(culture: str, plan: dict, pepiniere: dict, recoltes: list[dict]) -> dict:
    """[CA3] Où en est la culture chez le jardinier : en place, en pépinière, récoltée cette saison."""
    cle = _cle(culture)
    en_place = [
        {"parcelle": p.get("nom"), "variete": c.get("variete"), "pieds": c.get("nb_plants"),
         "quantite_a_dire": c.get("libelle_quantite"), "unite": c.get("unite"),
         "etape": (c.get("etapes") or {}).get("etape"), "rang": c.get("rang")}
        for p in plan.get("parcelles") or [] if not p.get("est_pepiniere")
        for c in p.get("cultures") or [] if _cle(c.get("culture")) == cle
    ]
    lots = [
        {"lot": lot.get("numero") or lot.get("lot_id"), "variete": lot.get("variete"), "stade": lot.get("stade"),
         "action_suggeree": lot.get("action_suggeree")}
        for lot in pepiniere.get("lots") or [] if _cle(lot.get("culture")) == cle
    ]
    etats = [e for e, present in (("en_place", en_place), ("en_pepiniere", lots), ("recoltee_cette_saison", recoltes))
             if present]
    return {
        "etat": etats or ["absente"],
        "en_place": [{k: v for k, v in e.items() if v is not None} for e in en_place[:PARCELLES_MAX]],
        "lots_pepiniere": [{k: v for k, v in lot.items() if v is not None} for lot in lots],
        "recoltes_cette_saison": len(recoltes),
    }


def _geste_suivant(verdict: dict, chez_toi: dict) -> str:
    """[CA5] Le geste suivant plausible, jamais écrit : récolter ce qui est en récolte, faire avancer un lot,
    sinon le geste de la fiche (maintenant ou à la prochaine fenêtre)."""
    if any(e.get("etape") == "en_recolte" for e in chez_toi["en_place"]):
        return "récolter"
    for lot in chez_toi["lots_pepiniere"]:
        geste = _GESTE_DE_LOT.get(str(lot.get("action_suggeree") or "").lower())
        if geste:
            return f"{geste} le lot {lot.get('lot')}" if lot.get("lot") else geste
    if chez_toi["en_place"]:
        return "suivre la culture en place"
    if verdict["verdict"] == svc_situation.VERDICT_MAINTENANT:
        return verdict["geste"].lower()
    prochaine = verdict.get("prochaine_fenetre")
    if prochaine:
        return f"{prochaine['geste'].lower()} en {prochaine['fenetre']}"
    return ""


def verdict_de_saison(db: Session, appel: AppelCapacite, culture: str, quand: date) -> tuple[dict, dict]:
    """Le verdict de la fiche culture pour `culture` à `quand`, et le calendrier de la zone lu au passage."""
    api = _api()
    confiances = _appeler(api.get_confiances_candidates_plan, culture=[culture], date_cible=quand,
                          potager_id=None, ctx=appel.ctx)
    calendriers = _appeler(api.get_calendriers_plan, culture=[culture], potager_id=None, date_ref=None,
                           ctx=appel.ctx)
    entree = confiances["cultures"].get(culture)
    mois = (calendriers["cultures"].get(culture) or {}).get("mois")
    return svc_situation.verdict(entree, mois, culture, mois_courant=quand.month), calendriers


def _chiffres_de_fiche(db: Session, appel: AppelCapacite, culture: str) -> dict:
    """La fenêtre de récolte et les durées de la fiche, pour la zone du potager : ce que l'application écrit
    elle-même quand le jardinier envisage de planter ou de semer (`compagnon/reponse_saison.py`)."""
    try:
        calendrier = _appeler(_api().get_calendrier_culture, culture=culture, ctx=appel.ctx)
    except RefusCapacite:
        return {}
    itineraires = calendrier.get("itineraires") or []
    itineraire = next((i for i in itineraires if i.get("nom") == "standard"), itineraires[0] if itineraires else {})
    recolte = next((f.get("mois") for f in itineraire.get("fenetres") or [] if f.get("phase") == "recolte"), None)
    durees = {d.get("etape"): d.get("affichage") for d in itineraire.get("durees") or [] if d.get("jours_min")}
    fiche = {"recolte": svc_situation.fenetre_lisible(recolte) if recolte else None,
             "levee": durees.get("levee"), "plantation_recolte": durees.get("plantation_recolte")}
    return {cle: valeur for cle, valeur in fiche.items() if valeur}


def _serre_chauffee(db: Session, appel: AppelCapacite) -> bool:
    """Une pépinière chaude déclarée : la seule « serre chauffée » que l'application connaisse (US-351)."""
    from app.services import plan as svc_plan

    return any(p.est_pepiniere and p.type_pepiniere == "chaude" for p in svc_plan.get_parcelles(db, appel.ctx))


def _situation_culture(db: Session, appel: AppelCapacite) -> dict:
    """[CA1-CA6] Verdict de saison, état au potager, chiffres et geste suivant d'une culture."""
    dite = _texte(appel.arguments, "culture")
    if not dite:
        raise RefusCapacite("Précise la culture (argument `culture`).", "arguments")
    quand = _date_iso(appel.arguments, "date") or date.today()
    culture = resoudre_culture(db, appel.ctx.potager_id, dite)
    if culture is None:
        log.info("[US-339] situation_culture : « %s » inconnue du référentiel (potager %s)", dite, appel.ctx.potager_id)
        return _enveloppe({
            "culture_dite": dite, "verdict": svc_situation.VERDICT_INCONNUE,
            "texte": f"« {dite} » n'est pas dans le référentiel des cultures : je n'ai ni calendrier ni fiche. "
                     "Je ne donne pas de période au hasard.",
            "pour_l_ajouter": TEXTE_AJOUTER_UNE_CULTURE,
        })

    verdict, calendriers = verdict_de_saison(db, appel, culture, quand)
    api = _api()
    plan = _appeler(api.get_plan, date_ref=None, potager_id=None, ctx=appel.ctx)
    pepiniere = _appeler(api.get_pepiniere_lots, date_ref=None, potager_id=None, ctx=appel.ctx)
    recoltes = _appeler(
        api.historique, limit=RECOLTES_MAX, offset=0, action="recolte", culture=culture, parcelle=None,
        from_date=date(quand.year, 1, 1).isoformat(), to_date=quand.isoformat(),
        date_ref=None, potager_id=None, ctx=appel.ctx,
    )["evenements"]
    stats = _appeler(api.stats, date_ref=None, potager_id=None, ctx=appel.ctx)
    chiffres = next((_ligne_statistique(e) for e in stats["stock_par_culture"]
                     if normaliser_culture(e.get("culture")) == normaliser_culture(culture)), None)

    chez_toi = _chez_toi(culture, plan, pepiniere, recoltes)
    donnees = {
        "culture": culture, "date": quand.isoformat(),
        "zone_climatique": calendriers.get("zone_libelle") or calendriers.get("zone_climatique"),
        **verdict,
        "chez_toi": chez_toi,
        "fiche": _chiffres_de_fiche(db, appel, culture),
        "serre_chauffee": _serre_chauffee(db, appel),
        "geste_suivant": _geste_suivant(verdict, chez_toi),
        "meteo_a_venir": meteo_a_venir(appel),
        "a_ecrire": "rien : pour noter un geste, proposer_geste, puis l'accord du jardinier",
        "consigne": (
            "Donne la fenêtre de l'action que le jardinier dit (planter des plants = `plantation`, semer = semis), "
            "puis les autres de `fenetres` ; hors saison, nomme le risque de le faire quand même (gel, froid, "
            "reprise), sans chiffre et sans le lui interdire : le choix est le sien. Appuie ta réponse sur le calendrier, les étoiles de confiance et la météo des "
            "prochains jours (`meteo_a_venir`). Dis si la culture est déjà chez lui (`chez_toi`). Aucun chiffre de culture "
            "(profondeur, température, dose) qui ne vienne pas de ces données."),
        "source": "fiche culture de l'application (calendrier de la zone et confiance du jour)",
    }
    if culture != dite:
        donnees["culture_dite"] = dite
    if verdict["verdict"] == svc_situation.VERDICT_PAS_CE_MOIS and verdict.get("fenetres"):
        # Le modèle recopie `texte` : il porte donc TOUTES les fenêtres (la plantation comprise, pas seulement la
        # prochaine) et la raison du « pas maintenant ». Le verdict lui-même (et la parité avec la PWA) ne change pas.
        donnees["texte"] = (
            f"{verdict['texte']} Toutes les fenêtres : "
            + " ; ".join(f"{f['geste'].lower()} {f['fenetre']}" for f in verdict["fenetres"])
            + ". Hors fenêtre, le faire quand même expose au froid, au gel et à une mauvaise reprise.")
    if chiffres:  # [CA4]
        donnees["chiffres"] = chiffres
    log.info("[US-339] situation_culture : %s le %s → %s ; chez toi %s", culture, quand, verdict["verdict"],
             chez_toi["etat"])
    return _enveloppe(donnees)


enregistrer_capacite(Capacite(
    nom="situation_culture", titre="Est-ce le moment pour cette culture ?",
    description=(
        "Répond à « est-ce le moment de semer ou planter telle culture ? » : le verdict de la fiche culture "
        "de l'application, toutes actions confondues : c'est le moment, pas ce mois-ci avec la prochaine "
        "fenêtre, hors calendrier connu, ou culture inconnue ; puis où elle en est chez le jardinier (parcelles et "
        "étape, lots en pépinière, récoltes de la saison), ses pieds et son rendement, et le geste suivant "
        "plausible. À appeler AVANT de parler de saison, y compris pour « planter des plants ». Lecture seule : n'écrit rien."
    ),
    proprietes={
        "culture": {"type": "string", "description": "La culture, comme le jardinier l'a dite (salades, tomate…)."},
        "date": {"type": "string", "description": "Date visée, ISO (AAAA-MM-JJ) ; aujourd'hui par défaut."},
    },
    requis=("culture",), executer=_situation_culture,
))
