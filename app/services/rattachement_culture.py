"""
[US-364] Rattacher un geste à SA culture de saison, à l'écriture
================================================================
Jusqu'ici, seule la chaîne semis → godet → plantation était écrite. Tout ce qui suit
la plantation (récolte, perte, fin de culture, soins, notes) était rapproché APRÈS
COUP par parcelle, nom, variété et date (audit ÉPIC 22, § 3.4) : juste en moyenne,
faux au cas par cas. Décision D3 (13/12/2026) : le lien s'écrit au geste (option B),
le calcul actuel reste pour le passé et les gestes sans lien (option A).

Le lien
-------
La colonne existante `evenements.source_evenement_ids` reçoit l'identifiant de la
**culture de saison** : l'id du geste d'origine de sa série (le semis chaîné, à défaut
la plantation ou le semis direct) — la même valeur que `serie_id` (US-320). Une
série issue d'un lot planté sur deux parcelles a la même origine des deux côtés :
c'est pourquoi le geste rattaché porte aussi la parcelle de sa culture. Une fin de
culture qui termine plusieurs séries d'une même ligne les cite toutes (« 12;15 »).
Pour la plantation, la colonne garde son sens (les godets d'origine, US-029) : rien
n'y est touché, et aucun lien existant n'est réécrit (CA7).

Les règles
----------
* **Récolte, perte, fin de culture** : une seule culture en place correspond →
  rattachement sans question (CA2) ; plusieurs → une question par boutons, « Quelle
  parcelle ? » ou, sur une même parcelle, « Quels pâtissons ? » (CA3), posée par le canal AVANT la confirmation. Le service ne fait
  que la formuler (`question`) ; la réponse est portée par le geste (`appliquer_choix`).
* **Soins et observations** : rattachés quand ils nomment une culture sans ambiguïté,
  **jamais de question** (CA4) ; ambigus, ils restent sans lien.
* À l'écriture (`rattacher`), rien n'est jamais refusé : un geste ambigu resté sans
  réponse s'écrit sans lien, et le calcul actuel s'applique.

« En place » est lu comme le Plan le montre : une ligne de l'occupation
(`calcul_occupation_parcelles`) et une série ouverte (`recalage_calendrier`) —
pas de seconde définition.

**Seul endroit où ces règles sont écrites** : bot, PWA, Gaston et propositions MCP
passent tous par `evenements.creer_evenement_confirme` et par `question` ; aucun
handler ne rattache quoi que ce soit lui-même (CA1).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date as _date
from typing import Iterable, Optional

from sqlalchemy.orm import Session

from app.services import recalage_calendrier as svc_recalage
from app.services.context import TenantContext
from database.models import Evenement, Parcelle
from utils.actions import normalize_action
from utils.culture_resolve import normaliser_culture
from utils.date_utils import parse_date
from utils.reste_pieds import est_en_pieds

log = logging.getLogger("potager")

# ── Vocabulaire ──────────────────────────────────────────────────────────────
#: [CA1, CA3] Les gestes rattachés à l'écriture, avec une question quand c'est ambigu.
ACTIONS_AVEC_QUESTION: tuple[str, ...] = ("recolte", "perte", "fin_culture")
#: [CA4] Soins et observations : rattachés quand c'est sûr, jamais de question.
ACTIONS_SANS_QUESTION: tuple[str, ...] = (
    "arrosage", "desherbage", "paillage", "amendement", "fertilisation", "taille", "tuteurage",
    "traitement", "protection", "binage", "eclaircie", "observation",
)
ACTIONS_RATTACHEES: tuple[str, ...] = ACTIONS_AVEC_QUESTION + ACTIONS_SANS_QUESTION

#: Clé, dans un geste en attente, de la question posée (portée par la carte et le bot).
CLE_QUESTION = "_rattachement"
#: Clé, dans un geste, de la culture choisie ou retenue (ids de séries, « 12 » ou « 12;15 »).
CLE_CHOIX = "_culture_choisie"
#: [CA3] La culture mise en place sans parcelle : un choix comme un autre, jamais rattaché.
SANS_PARCELLE = "sans"
LIBELLE_SANS_PARCELLE = "Sans parcelle"

#: Masculins en « -e » : « Quels concombres ? » et non « Quelles ».
_MASCULINS_EN_E = ("concombre", "gingembre", "artichaut")


@dataclass(frozen=True)
class CultureEnPlace:
    """[CA2, CA3] Une culture de saison en place : une série sur une parcelle.

    `series` : les ids des origines (« 12 », ou « 12;15 » pour une fin de culture qui
    termine plusieurs séries d'une même parcelle). `pieds` : ce qui est en terre, lu
    comme le Plan le montre (None si inconnu).
    """
    series: str
    parcelle_id: Optional[int]
    parcelle: str
    culture: str
    variete: str
    pieds: Optional[float]
    unite: str
    seme_le: Optional[_date] = None
    plante_le: Optional[_date] = None


# ── Lecture : les cultures en place ──────────────────────────────────────────
def _quantites(db: Session, ids: set[int]) -> dict[int, tuple[float, str]]:
    """Quantité (× rangs pour une plantation, comme l'occupation) et unité des gestes `ids`."""
    if not ids:
        return {}
    lignes = (
        db.query(Evenement.id, Evenement.type_action, Evenement.quantite, Evenement.rang, Evenement.unite)
        .filter(Evenement.id.in_(ids)).all()
    )
    return {
        i: ((q or 0.0) * ((r or 1) if a == svc_recalage.ACTION_PLANTATION else 1), (u or "").strip().lower())
        for i, a, q, r, u in lignes
    }


def _restants(
    series: list[svc_recalage.Serie], tuile: svc_recalage.TuileLue,
    index: dict[int, svc_recalage.Geste], quantites: dict[int, tuple[float, str]],
) -> list[float]:
    """[CA3] Ce qui reste de chaque série d'une ligne qui en porte plusieurs (salades échelonnées).

    Plantés : les plantations de la série (toutes celles d'un même semis), ou le semis
    direct. Retirés : les pertes, et pour une culture végétative les récoltes en pièces —
    celles qui sont rattachées à une série lui sont imputées, les autres à la plus
    ancienne série encore garnie à leur date (la règle actuelle)."""
    rang_de = {s.origine.id: i for i, s in enumerate(series)}
    plantes = [0.0] * len(series)
    for i, serie in enumerate(series):
        if serie.plantation is None and serie.semis is not None:
            plantes[i] = quantites.get(serie.semis.id, (0.0, ""))[0]
    for origine in tuile.origines:
        if origine.action != svc_recalage.ACTION_PLANTATION:
            continue
        semis = svc_recalage.semis_chaine(origine, index)
        i = rang_de.get(semis.id if semis else origine.id)
        if i is not None:
            plantes[i] += quantites.get(origine.id, (0.0, ""))[0]

    retraits = [g for g in tuile.suivis if g.action == svc_recalage.ACTION_PERTE]
    if tuile.organe == svc_recalage.ORGANE_VEGETATIF:
        retraits += [g for g in tuile.recoltes if est_en_pieds(quantites.get(g.id, (0.0, ""))[1])]
    restants = list(plantes)
    for geste in sorted(retraits, key=lambda g: (g.jour, g.id)):
        qte = quantites.get(geste.id, (0.0, ""))[0]
        i = next((rang_de[s] for s in geste.source_ids if s in rang_de), None)
        if i is None:
            i = next(
                (j for j, s in enumerate(series) if s.origine.jour <= geste.jour and restants[j] > 0), None,
            )
        if i is not None:
            restants[i] -= qte
    return restants


def _en_place_au_plan(db: Session, ctx: TenantContext, jour: _date) -> dict[tuple[str, str, str], tuple[Optional[float], str]]:
    """(parcelle, culture, variété) normalisées → (pieds, unité) : l'occupation du Plan à `jour`.
    [US-402] Pieds à None : en place sans nombre sûr (en récolte, ou semée sans quantité)."""
    from utils.parcelles import calcul_occupation_parcelles

    en_place: dict[tuple[str, str, str], tuple[Optional[float], str]] = {}
    for nom, lignes in calcul_occupation_parcelles(db, date_ref=jour, potager_id=ctx.potager_id).items():
        if nom is None:
            continue
        for ligne in lignes:
            cle = (nom, normaliser_culture(ligne.get("culture") or ""), svc_recalage._variete(ligne.get("variete")))
            if ligne.get("etat_reste"):
                en_place[cle] = (None, ligne.get("unite") or "plants")
                continue
            nb = float(ligne.get("nb_plants") or 0)
            if nb <= 0 or (cle in en_place and en_place[cle][0] is None):
                continue
            deja = en_place.get(cle)
            en_place[cle] = (nb + (deja[0] if deja else 0.0), deja[1] if deja else (ligne.get("unite") or "plants"))
    return en_place


def _sans_parcelle(
    db: Session, ctx: TenantContext, culture: str, variete: Optional[str], jour: _date,
) -> Optional[CultureEnPlace]:
    """[CA3] La culture aussi mise en place SANS parcelle (plantation, semis en pleine terre) :
    la même règle que la question de parcelle d'avant (`parcelles.lieux_de_la_culture`)."""
    from app.services import parcelles as svc_parcelles

    nom, _, sans = svc_parcelles.lieux_de_la_culture(db, ctx, culture, variete, recoltable_le=jour)
    if not sans and variete:
        nom, _, sans = svc_parcelles.lieux_de_la_culture(db, ctx, culture, None, recoltable_le=jour)
    if not sans:
        return None
    return CultureEnPlace(series=SANS_PARCELLE, parcelle_id=None, parcelle=LIBELLE_SANS_PARCELLE,
                          culture=nom or culture, variete="", pieds=None, unite="")


def cultures_en_place(
    db: Session, ctx: TenantContext, culture: str, variete: Optional[str] = None,
    parcelle_id: Optional[int] = None, jour: Optional[_date] = None, variete_exacte: bool = False,
    avec_sans_parcelle: bool = False,
) -> list[CultureEnPlace]:
    """[CA2, CA3, CA5] Les cultures de saison de `culture` en place à `jour`, une par série.

    `variete` dite : les lignes de cette variété, à défaut celles plantées sans variété
    (`variete_exacte` : seulement la variété dite, vide comprise). `parcelle_id` : sur
    cette parcelle seulement. Une série est en place quand sa ligne est au Plan, qu'aucune
    fin de culture ne l'a close avant `jour` (on ramasse le jour où l'on arrache) et,
    pour une ligne qui en porte plusieurs, qu'il lui reste des pieds. Lecture seule.

    `avec_sans_parcelle` (aucune parcelle dite) : la culture aussi en place sans parcelle
    s'ajoute, en dernier, comme un choix qui ne se rattache à rien.
    """
    if not (culture or "").strip():
        return []
    jour = jour or _date.today()
    candidats = _cultures_localisees(db, ctx, culture, variete, parcelle_id, jour, variete_exacte)
    if avec_sans_parcelle and parcelle_id is None:
        sans = _sans_parcelle(db, ctx, culture, variete, jour)
        if sans is not None:
            candidats.append(sans)
    return candidats


def _cultures_localisees(
    db: Session, ctx: TenantContext, culture: str, variete: Optional[str],
    parcelle_id: Optional[int], jour: _date, variete_exacte: bool,
) -> list[CultureEnPlace]:
    """Les séries en place sur une parcelle (voir `cultures_en_place`)."""
    tuiles, index = svc_recalage.lire_tuiles(db, [culture], ctx.potager_id, jour)
    if parcelle_id is not None:
        tuiles = [t for t in tuiles if t.parcelle_id == parcelle_id]
    voulue = svc_recalage._variete(variete)
    if variete_exacte:
        tuiles = [t for t in tuiles if t.variete == voulue]
    elif voulue:
        tuiles = [t for t in tuiles if t.variete == voulue] or [t for t in tuiles if t.variete == ""]
    if not tuiles:
        return []

    noms = dict(
        db.query(Parcelle.id, Parcelle.nom).filter(Parcelle.id.in_({t.parcelle_id for t in tuiles})).all()
    )
    au_plan = _en_place_au_plan(db, ctx, jour)
    ids = {g.id for t in tuiles for g in (*t.origines, *t.recoltes, *t.suivis)}
    ids |= {s.semis.id for t in tuiles for s in svc_recalage.construire_series(t.origines, index) if s.semis}
    quantites = _quantites(db, ids)

    candidats: list[CultureEnPlace] = []
    for tuile in tuiles:
        ligne = au_plan.get((noms.get(tuile.parcelle_id), tuile.culture, tuile.variete))
        if ligne is None:
            continue
        fins = [g.jour for g in tuile.suivis if g.action == svc_recalage.ACTION_FIN_CULTURE]
        series = [
            s for s in svc_recalage.construire_series(tuile.origines, index)
            if s.origine.jour <= jour and not any(s.origine.jour <= f < jour for f in fins)
        ]
        if not series:
            continue
        pieds: list[Optional[float]] = [ligne[0]]
        if len(series) > 1 and ligne[0] is None:
            pieds = [None] * len(series)   # [US-402] reste inconnu : aucune série n'est écartée
        elif len(series) > 1:
            pieds = list(_restants(series, tuile, index, quantites))
        for serie, reste in zip(series, pieds):
            if reste is not None and reste <= 0:
                continue
            candidats.append(CultureEnPlace(
                series=str(serie.origine.id), parcelle_id=tuile.parcelle_id,
                parcelle=noms.get(tuile.parcelle_id) or "", culture=tuile.nom_culture,
                variete=tuile.nom_variete or "", pieds=reste, unite=ligne[1],
                seme_le=serie.semis.jour if serie.semis else None,
                plante_le=serie.plantation.jour if serie.plantation else None,
            ))
    return sorted(candidats, key=lambda c: (c.parcelle.lower(), c.variete.lower(), c.seme_le or c.plante_le or _date.min))


def _par_parcelle(candidats: Iterable[CultureEnPlace]) -> list[CultureEnPlace]:
    """[US-320] Une fin de culture termine TOUT ce qui reste sur sa parcelle : un choix par parcelle."""
    groupes: dict[int, list[CultureEnPlace]] = {}
    for c in candidats:
        groupes.setdefault(c.parcelle_id, []).append(c)
    regroupes = []
    for membres in groupes.values():
        premier = membres[0]
        varietes = {m.variete for m in membres}
        pieds = [m.pieds for m in membres]
        regroupes.append(CultureEnPlace(
            series=";".join(m.series for m in membres), parcelle_id=premier.parcelle_id,
            parcelle=premier.parcelle, culture=premier.culture,
            variete=premier.variete if len(varietes) == 1 else "",
            pieds=None if any(p is None for p in pieds) else sum(pieds),
            unite=premier.unite,
        ))
    return sorted(regroupes, key=lambda c: c.parcelle.lower())


# ── La question (CA3) ────────────────────────────────────────────────────────
def _pluriel(nom: str) -> str:
    """« pâtisson » → « pâtissons », « chou » → « choux », « pomme de terre » → « pommes de terre »."""
    mots = (nom or "").strip().split(" ")
    tete = mots[0]
    if not tete or tete[-1] in "sxz":
        pluriel = tete
    elif tete.endswith(("au", "eu")) or tete in ("chou", "caillou", "genou"):
        pluriel = tete + "x"
    else:
        pluriel = tete + "s"
    return " ".join([pluriel, *mots[1:]])


def intitule(culture: str) -> str:
    """[CA3] « Quels pâtissons ? », « Quelles tomates ? » — le nom d'une culture, pas une phrase."""
    tete = normaliser_culture(culture).split(" ")[0] if culture else ""
    feminin = tete.endswith("e") and tete not in _MASCULINS_EN_E
    return f"{'Quelles' if feminin else 'Quels'} {_pluriel(culture.strip().lower())} ?"


def titre_question(candidats: list[CultureEnPlace], culture: str) -> str:
    """[CA3] « Quelle parcelle ? » quand chaque choix est une parcelle différente (le cas courant) ;
    sinon — deux variétés ou deux semis sur la même parcelle — « Quelles tomates ? »."""
    parcelles = [c.parcelle_id for c in candidats]
    if len(parcelles) > 1 and len(set(parcelles)) == len(parcelles):
        return "Quelle parcelle ?"
    return intitule(culture)


def _pieds(candidat: CultureEnPlace) -> Optional[str]:
    if candidat.pieds is None:
        return None
    nombre = int(round(candidat.pieds))
    unite = candidat.unite.strip().lower()
    if unite in ("", "plant", "plants", "pied", "pieds"):
        return f"{nombre} pied{'s' if nombre > 1 else ''}"
    return f"{nombre} {unite}"


def _depuis(candidat: CultureEnPlace) -> Optional[str]:
    if candidat.plante_le is not None:
        return f"planté le {candidat.plante_le.strftime('%d/%m')}"
    if candidat.seme_le is not None:
        return f"semé le {candidat.seme_le.strftime('%d/%m')}"
    return None


def libelles(candidats: list[CultureEnPlace]) -> list[str]:
    """[CA3] « Planche centrale · 4 pieds » ; la variété quand elle départage, la date
    quand deux séries se suivent sur la même ligne."""
    varietes = {c.variete.lower() for c in candidats}
    lignes: dict[tuple[int, str], int] = {}
    for c in candidats:
        lignes[(c.parcelle_id, c.variete.lower())] = lignes.get((c.parcelle_id, c.variete.lower()), 0) + 1
    rendus = []
    for c in candidats:
        morceaux = [c.parcelle]
        if len(varietes) > 1:
            morceaux.append(c.variete or "variété non précisée")
        if lignes[(c.parcelle_id, c.variete.lower())] > 1:
            morceaux.append(_depuis(c))
        morceaux.append(_pieds(c))
        rendus.append(" · ".join(m for m in morceaux if m))
    return rendus


def _completer(item: dict, candidat: CultureEnPlace, avec_variete: bool = True) -> None:
    """Le geste porte désormais sa culture : parcelle, variété (si elle n'était pas dite) et séries."""
    item["parcelle"] = candidat.parcelle if candidat.parcelle_id is not None else None
    if avec_variete and not item.get("variete") and candidat.variete:
        item["variete"] = candidat.variete
    item[CLE_CHOIX] = candidat.series


def _candidats_du_geste(db: Session, ctx: TenantContext, item: dict) -> Optional[list[CultureEnPlace]]:
    """Les cultures auxquelles `item` peut se rattacher ; None si la question ne se pose pas."""
    from utils.parcelles import resolve_parcelle

    action = normalize_action(item.get("action"))
    if action not in ACTIONS_RATTACHEES or not (item.get("culture") or "").strip():
        return None
    parcelle_id = None
    if item.get("parcelle"):
        parcelle = resolve_parcelle(db, item["parcelle"], potager_id=ctx.potager_id)
        if parcelle is None:
            return None   # parcelle inconnue : la validation centrale en parle à l'écriture
        parcelle_id = parcelle.id
    jour = parse_date(item.get("date")).date()
    if action == "fin_culture":
        # Une fin sans parcelle est tranchée par `preparer_fin_culture` (« Non localisé ») : pas de choix ici.
        return _par_parcelle(cultures_en_place(db, ctx, item["culture"], item.get("variete"), parcelle_id, jour))
    candidats = cultures_en_place(db, ctx, item["culture"], item.get("variete"), parcelle_id, jour,
                                  avec_sans_parcelle=True)
    if len(candidats) == 1 and candidats[0].series == SANS_PARCELLE:
        return []   # en place seulement sans parcelle : rien à désigner
    return candidats


def question(db: Session, ctx: TenantContext, item: dict) -> Optional[dict]:
    """[CA2, CA3] Avant la confirmation : la question à poser pour rattacher `item`, ou None.

    Une seule culture en place correspond : `item` est complété (parcelle, variété, séries)
    et rien n'est demandé. Plusieurs : la question, à poser par boutons —
    `{"question": "Quelle parcelle ?", "options": [{"numero", "libelle", "parcelle",
    "variete", "series"}]}` — aussi rangée dans `item[CLE_QUESTION]` pour la carte.
    Soins et observations ne posent jamais de question (CA4). Lecture seule.
    """
    action = normalize_action(item.get("action"))
    if action not in ACTIONS_AVEC_QUESTION or item.get(CLE_CHOIX):
        return None
    if action == "fin_culture" and item.get("parcelle"):
        return None   # [US-320] tout ce qui reste sur la parcelle dite est terminé
    candidats = _candidats_du_geste(db, ctx, item)
    if not candidats:
        return None
    if len(candidats) == 1:
        _completer(item, candidats[0], avec_variete=action != "fin_culture")
        log.info("[US-364 / CA2] %s de %s rattaché sans question : %s (séries %s)",
                 action, item.get("culture"), candidats[0].parcelle, candidats[0].series)
        return None
    options = [
        {"numero": n, "libelle": libelle, "parcelle": c.parcelle if c.parcelle_id is not None else None,
         "variete": c.variete or None, "series": c.series}
        for n, (c, libelle) in enumerate(zip(candidats, libelles(candidats)), start=1)
    ]
    posee = {"question": titre_question(candidats, candidats[0].culture or item["culture"]), "options": options}
    item[CLE_QUESTION] = posee
    log.info("[US-364 / CA3] %s de %s : %d cultures en place → « %s »",
             action, item.get("culture"), len(options), posee["question"])
    return posee


def appliquer_choix(item: dict, numero) -> bool:
    """[CA3] La réponse au bouton : `item` reçoit la culture choisie (parcelle, variété,
    séries) et quitte la question. Faux si `numero` ne désigne aucune option."""
    posee = item.get(CLE_QUESTION) or {}
    try:
        numero = int(numero)
    except (TypeError, ValueError):
        return False
    option = next((o for o in posee.get("options") or [] if o.get("numero") == numero), None)
    if option is None:
        return False
    item["parcelle"] = option["parcelle"]
    if option.get("variete") and not item.get("variete") and normalize_action(item.get("action")) != "fin_culture":
        item["variete"] = option["variete"]
    item[CLE_CHOIX] = option["series"]
    item.pop(CLE_QUESTION, None)
    log.info("[US-364 / CA3] Choix %s : %s (séries %s)", numero, option["libelle"], option["series"])
    return True


def question_en_attente(items: list[dict]) -> Optional[dict]:
    """La question que porte encore un geste à un seul item (carte, bot), ou None."""
    if len(items) != 1:
        return None
    return items[0].get(CLE_QUESTION)


# ── L'écriture (CA1, CA2, CA4) ───────────────────────────────────────────────
def rattacher(
    db: Session, ctx: TenantContext, parsed: dict, parcelle_obj: Optional[Parcelle],
) -> tuple[Optional[Parcelle], Optional[str]]:
    """[CA1, CA2, CA4] À l'écriture : la culture de saison du geste, et sa parcelle.

    Rend (parcelle, séries à écrire dans `source_evenement_ids`) ; mute la variété de
    `parsed` quand elle n'était pas dite. La culture choisie (`CLE_CHOIX`) est retenue si
    elle est toujours en place ; sinon une seule culture correspond, ou aucune n'est
    retenue — le geste s'écrit alors sans lien (calcul actuel), jamais refusé.
    """
    action = normalize_action(parsed.get("action"))
    if action not in ACTIONS_RATTACHEES or action == "fin_culture" or not (parsed.get("culture") or "").strip():
        return parcelle_obj, None
    if parsed.get("parcelle") and parcelle_obj is None:
        return parcelle_obj, None   # parcelle inconnue : la validation centrale la refuse
    jour = parse_date(parsed.get("date")).date()
    candidats = cultures_en_place(
        db, ctx, parsed["culture"], parsed.get("variete"),
        parcelle_obj.id if parcelle_obj is not None else None, jour, avec_sans_parcelle=True,
    )
    choisie = parsed.get(CLE_CHOIX)
    if choisie:
        retenu = next((c for c in candidats if c.series == str(choisie)), None)
    else:
        retenu = candidats[0] if len(candidats) == 1 else None
    if retenu is not None and retenu.series == SANS_PARCELLE:
        log.info("[US-364] %s de %s : culture sans parcelle, écrit sans lien", action, parsed.get("culture"))
        return parcelle_obj, None
    if retenu is None:
        log.info("[US-364] %s de %s écrit sans lien : %d culture(s) en place%s",
                 action, parsed.get("culture"), len(candidats), " (choix introuvable)" if choisie else "")
        return parcelle_obj, None
    if parcelle_obj is None:
        parcelle_obj = db.get(Parcelle, retenu.parcelle_id)
        parsed["parcelle"] = retenu.parcelle
    if not parsed.get("variete") and retenu.variete:
        parsed["variete"] = retenu.variete
    log.info("[US-364 / CA1] %s de %s rattaché à la série %s (%s)",
             action, parsed.get("culture"), retenu.series, retenu.parcelle)
    return parcelle_obj, retenu.series


def series_de_fin(
    db: Session, ctx: TenantContext, culture: str, variete: Optional[str], parcelle: Optional[Parcelle], jour: _date,
) -> Optional[str]:
    """[CA1, CA5] Les séries qu'une fin de culture termine sur SA parcelle et pour SA variété
    (« 12;15 » quand deux séries se suivent sur la ligne) ; None sans parcelle ou sans série."""
    if parcelle is None:
        return None
    candidats = cultures_en_place(db, ctx, culture, variete, parcelle.id, jour, variete_exacte=True)
    return ";".join(c.series for c in candidats) or None
