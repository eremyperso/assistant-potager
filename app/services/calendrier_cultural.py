"""
app/services/calendrier_cultural.py — Référentiel de calendrier cultural [US-068]
--------------------------------------------------------------------------------
Quand semer, dans combien de temps la culture lèvera, quand récolter : une
DONNÉE DE RÉFÉRENCE, lue sans aucun appel à un modèle de langage, et corrigeable
depuis le bot. Ce module ne crée aucun écran et ne modifie aucun calcul existant
— ses consommatrices sont US-070 (recalage sur les événements réels), l'écran
Plan (US-060) et la vue Cultures du Lot E.

Le modèle — celui des calendriers de semis, pas celui de la maquette
--------------------------------------------------------------------
    culture_config ── itinéraire cultural (« standard », « culture d'hiver »…)
                        ├── fenêtres, PAR ZONE climatique
                        │     semis en pépinière · semis en pleine terre · plantation · récolte
                        └── durées, COMMUNES à toutes les zones
                              semis → levée · semis → première récolte
                              semis → repiquage (itinéraire pépinière seulement)
                              plantation → première récolte [US-177]
                                           (itinéraire qui se plante seulement)

    potager ── zone climatique : choisie > déduite de la localisation > défaut

Trois décisions, et où elles vivent
-----------------------------------
1. **La zone se déduit à la lecture, elle ne se stocke pas (CA7, CA8).**
   `Potager.zone_climatique` ne porte que le CHOIX du jardinier. Sans choix, la
   zone est déduite de la localisation par `zone_depuis_localisation` — une
   seule règle, pas une seconde écrite en SQL dans une migration — puis retombe
   sur `CALENDRIER_ZONE_DEFAUT`. `zone_effective` dit toujours laquelle des
   trois origines a parlé : un jardinier doit savoir si « méditerranéen » est
   son choix ou une supposition.
2. **Une correction est locale au potager (CA11).** La première correction
   copie l'itinéraire partagé en un itinéraire personnalisé (`potager_id` non
   nul), qui le REMPLACE ensuite pour ce potager seulement. L'import n'écrit que
   du partagé : il ne peut donc, par construction, jamais écraser une valeur
   saisie par un jardinier (CA9).
3. **Rien n'est inventé (CA13).** Pas de fenêtre de repli empruntée à une zone
   voisine, pas de durée moyenne : une fenêtre absente n'est pas affichée, une
   durée absente se lit « — ». Une fourchette reste une fourchette (CA4).

Ce qui n'entre PAS ici
----------------------
L'écartement (CA5) : `culture_config.espacement` et `surface_m2` font foi. Les
attributs de conduite (US-161) et les relations (US-162, US-163) non plus.
"""
from __future__ import annotations

import hashlib
import logging
import re
import statistics
from dataclasses import dataclass, field
from typing import Iterable, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session
from unidecode import unidecode

from app.services import referentiel_sources as svc_sources
from app.services.context import TenantContext
from app.services.permissions import require_potager_non_archive, require_role
from database.models import (
    Evenement,
    CultureConfig,
    DureeCulturale,
    FenetreCulturale,
    ItineraireCultural,
    Potager,
    ReferentielSource,
)
from utils.culture_resolve import normaliser_culture

log = logging.getLogger("potager")


class ValeurCalendrierInvalideError(ValueError):
    """Valeur refusée — rien n'est écrit. Le message est lu par le jardinier."""


class CultureInconnueError(LookupError):
    """La culture n'a aucune fiche `culture_config` : le calendrier enrichit une
    culture déjà dictée, il n'en crée aucune (même invariant qu'US-161/CA7)."""


# ── [CA6] Zones climatiques ──────────────────────────────────────────────────
#: Valeurs stockées, sans accent — comme `Potager.etat`. Les libellés accentués
#: ne vivent qu'à l'affichage.
ZONES_CLIMATIQUES: tuple[str, ...] = ("oceanique", "continental", "mediterraneen", "montagnard")

LIBELLES_ZONES: dict[str, str] = {
    "oceanique": "océanique",
    "continental": "continental",
    "mediterraneen": "méditerranéen",
    "montagnard": "montagnard",
}

#: Ce que la saisie tolère — le jardinier tape « méditerranée » ou « montagne ».
_ALIAS_ZONES: dict[str, str] = {
    "oceanique": "oceanique", "ocean": "oceanique", "atlantique": "oceanique",
    "continental": "continental", "continentale": "continental",
    "mediterraneen": "mediterraneen", "mediterraneenne": "mediterraneen",
    "mediterranee": "mediterraneen",
    "montagnard": "montagnard", "montagnarde": "montagnard", "montagne": "montagnard",
}

#: [CA7] Les trois origines possibles de la zone lue par un potager.
ORIGINE_ZONE_JARDINIER = "jardinier"
ORIGINE_ZONE_LOCALISATION = "localisation"
ORIGINE_ZONE_DEFAUT = "defaut"

_ZONE_DEFAUT_SECOURS = "oceanique"

# ── [CA2] Phases des fenêtres ────────────────────────────────────────────────
PHASE_SEMIS_PEPINIERE = "semis_pepiniere"
PHASE_SEMIS_PLEINE_TERRE = "semis_pleine_terre"
#: [CA17, amendement du 15/09/2026] Mise en place DÉFINITIVE d'un plant — issu
#: de la pépinière, acheté, ou organe de multiplication (caïeu, tubercule…).
#: Fenêtre autonome : elle n'est jamais déduite du semis en pépinière et du
#: délai de repiquage (CA18), et ne fait pas d'un itinéraire un itinéraire
#: « pépinière » (CA19, `_a_pepiniere`).
PHASE_PLANTATION = "plantation"
PHASE_RECOLTE = "recolte"

#: Dans l'ordre où un calendrier se lit — l'ordre du geste (CA20).
PHASES: tuple[str, ...] = (
    PHASE_SEMIS_PEPINIERE, PHASE_SEMIS_PLEINE_TERRE, PHASE_PLANTATION, PHASE_RECOLTE,
)

LIBELLES_PHASES: dict[str, str] = {
    PHASE_SEMIS_PEPINIERE: "Semis en pépinière",
    PHASE_SEMIS_PLEINE_TERRE: "Semis en pleine terre",
    PHASE_PLANTATION: "Plantation",
    PHASE_RECOLTE: "Récolte",
}

#: ⚠️ « plantation » est AUSSI un alias de la durée `repiquage` (`_ALIAS_ETAPES`) :
#: les deux tables ne sont jamais consultées ensemble — `fenetre` et `duree` sont
#: deux sous-commandes. L'alias d'étape est GARDÉ (CA29) : au bot, la
#: sous-commande tranche ; à la dictée, c'est la nature de la valeur — des mois
#: pour la fenêtre, des jours pour la durée (`interpreteur_commandes`).
#: « terre » seul n'est volontairement PAS un alias : « pomme de terre » se
#: lirait alors comme une culture suivie d'une phase.
_ALIAS_PHASES: dict[str, str] = {
    "pepiniere": PHASE_SEMIS_PEPINIERE, "semis_pepiniere": PHASE_SEMIS_PEPINIERE,
    "godet": PHASE_SEMIS_PEPINIERE, "abri": PHASE_SEMIS_PEPINIERE,
    "pleine_terre": PHASE_SEMIS_PLEINE_TERRE, "semis_pleine_terre": PHASE_SEMIS_PLEINE_TERRE,
    "pleineterre": PHASE_SEMIS_PLEINE_TERRE, "place": PHASE_SEMIS_PLEINE_TERRE,
    "plantation": PHASE_PLANTATION, "plantations": PHASE_PLANTATION,
    "recolte": PHASE_RECOLTE, "recoltes": PHASE_RECOLTE,
}

# ── [CA3] Étapes des durées ──────────────────────────────────────────────────
ETAPE_LEVEE = "levee"
ETAPE_RECOLTE = "recolte"
ETAPE_REPIQUAGE = "repiquage"
#: [US-177 / CA1] Quatrième étape : mise en place d'un PLANT → première récolte.
#: Les trois autres comptent depuis le semis ; celle-ci depuis la plantation, et
#: c'est toute sa raison d'être — un plant acheté en jardinerie n'a pas de semis,
#: donc pas d'origine, donc aucune récolte attendue (US-070 / CA11). Elle n'est
#: JAMAIS obtenue en retranchant `repiquage` à `recolte` (CA2) : ces deux durées
#: ne sont pas comptées sur la même convention, et leur différence serait un
#: chiffre que personne n'a mesuré.
ETAPE_PLANTATION_RECOLTE = "plantation_recolte"
#: [US-213 / CA1] Cinquième étape : semis → repiquage EN GODET, le moment où l'on
#: passe de la barquette au godet — pas celui où l'on met en terre, qui reste
#: `repiquage`. Jamais déduite de la levée, du délai avant plantation ni d'une
#: moyenne (CA5) : une valeur absente reste absente, et la Pépinière (US-214) se
#: tait plutôt que d'annoncer une échéance inventée.
ETAPE_SEMIS_GODET = "semis_godet"

ETAPES: tuple[str, ...] = (
    ETAPE_LEVEE, ETAPE_RECOLTE, ETAPE_REPIQUAGE, ETAPE_PLANTATION_RECOLTE,
    ETAPE_SEMIS_GODET,
)

LIBELLES_ETAPES: dict[str, str] = {
    ETAPE_LEVEE: "Semis → levée",
    ETAPE_RECOLTE: "Semis → première récolte",
    ETAPE_REPIQUAGE: "Semis → repiquage",
    ETAPE_PLANTATION_RECOLTE: "Plantation → première récolte",
    ETAPE_SEMIS_GODET: "Semis → repiquage en godet",
}

#: [US-213 / CA4] Ce que dit l'écran d'une étape de pépinière sans valeur : les
#: autres durées gardent le tiret, celle-ci le dit en toutes lettres — c'est
#: elle qui conditionne l'échéance d'une barquette, et un tiret se lirait comme
#: « aucun délai » plutôt que « pas encore renseigné ».
NON_RENSEIGNE = "non renseigné"

#: ⚠️ « plantation » seul reste l'alias de `repiquage` (semis → plantation en
#: place) : c'est le mot qu'un jardinier emploie pour « dans combien de temps
#: est-ce que je plante ». L'étape d'US-177 exige les DEUX bornes — la
#: désambiguïsation est portée par le libellé saisi, jamais par un défaut.
_ALIAS_ETAPES: dict[str, str] = {
    "levee": ETAPE_LEVEE, "germination": ETAPE_LEVEE,
    "recolte": ETAPE_RECOLTE, "maturite": ETAPE_RECOLTE,
    "repiquage": ETAPE_REPIQUAGE, "plantation": ETAPE_REPIQUAGE,
    "plantation_recolte": ETAPE_PLANTATION_RECOLTE,
    "plantation_premiere_recolte": ETAPE_PLANTATION_RECOLTE,
    "plantation_maturite": ETAPE_PLANTATION_RECOLTE,
    "plant_recolte": ETAPE_PLANTATION_RECOLTE,
    # [US-213 / CA2] Le mot « godet » est ce qui sépare cette étape de
    # `repiquage` : « repiquage » ou « plantation » SEULS gardent leur sens.
    "semis_godet": ETAPE_SEMIS_GODET, "godet": ETAPE_SEMIS_GODET,
    "semis_repiquage_godet": ETAPE_SEMIS_GODET, "repiquage_godet": ETAPE_SEMIS_GODET,
    "repiquage_en_godet": ETAPE_SEMIS_GODET, "mise_en_godet": ETAPE_SEMIS_GODET,
}

#: [CA1] Nom de l'itinéraire implicite — celui d'une culture sans itinéraire
#: nommé, et celui que vise une correction qui n'en nomme aucun.
ITINERAIRE_PAR_DEFAUT = "standard"

#: [CA4] Bornes de vraisemblance d'une durée. Elles écartent la faute de frappe
#: (« 9000 » jours), pas l'absence de source : l'ail d'automne dépasse 250 jours.
DUREE_MIN_JOURS = 1
DUREE_MAX_JOURS = 730
LONGUEUR_MAX_MENTION = 60

#: [CA13] Ce qu'affiche une durée absente — un tiret, jamais une estimation.
TIRET = "—"

#: Mots qui effacent une fenêtre ou une durée au bot.
_MOTS_EFFACEMENT = frozenset({"aucune", "aucun", "rien", "vide", "effacer", "-", TIRET})

MOIS: tuple[str, ...] = (
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
)

_ALIAS_MOIS: dict[str, int] = {}
for _numero, _nom in enumerate(MOIS, start=1):
    _ALIAS_MOIS[unidecode(_nom)] = _numero
    _ALIAS_MOIS[str(_numero)] = _numero
    _ALIAS_MOIS[f"{_numero:02d}"] = _numero
#: Abréviations usuelles. « jui » est volontairement absent : juin ou juillet,
#: une abréviation ambiguë se refuse plutôt qu'elle ne se devine.
_ALIAS_MOIS.update({
    "janv": 1, "jan": 1, "fev": 2, "fevr": 2, "avr": 4, "juil": 7, "juill": 7,
    "aou": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
})


# ═════════════════════════════════════════════════════════════════════════════
# Normalisation — casse, accents et séparateurs indifférents (CA12)
# ═════════════════════════════════════════════════════════════════════════════
def _cle(texte: str) -> str:
    """Casse, accents, apostrophes typographiques et espaces multiples indifférents."""
    brut = unidecode((texte or "").replace("’", "'")).strip().lower()
    return " ".join(brut.split())


def normaliser_itineraire(nom: Optional[str]) -> str:
    """Clé de comparaison d'un nom d'itinéraire — « Culture d’Hiver » = « culture d'hiver »."""
    return _cle(nom or ITINERAIRE_PAR_DEFAUT) or ITINERAIRE_PAR_DEFAUT


def _resoudre(valeur: str, alias: dict[str, str], libelle: str, admis: Iterable[str]) -> str:
    cle = _cle(valeur).replace(" ", "_").replace("-", "_")
    trouve = alias.get(cle) or alias.get(cle.replace("_", ""))
    if trouve is None:
        raise ValeurCalendrierInvalideError(
            f"« {valeur} » n'est pas {libelle} connu(e). Valeurs possibles : {', '.join(admis)}."
        )
    return trouve


def normaliser_zone(valeur: str) -> str:
    """[CA6] Valeur canonique d'une zone climatique, ou refus."""
    return _resoudre(valeur, _ALIAS_ZONES, "une zone climatique", LIBELLES_ZONES.values())


def normaliser_phase(valeur: str) -> str:
    """[CA2] Phase canonique d'une fenêtre, ou refus."""
    return _resoudre(
        valeur, _ALIAS_PHASES, "une phase", ("pepiniere", "pleine_terre", "plantation", "recolte")
    )


def normaliser_etape(valeur: str) -> str:
    """[CA3] Étape canonique d'une durée, ou refus."""
    return _resoudre(valeur, _ALIAS_ETAPES, "une étape", ETAPES)


def est_phase(valeur: str) -> bool:
    try:
        normaliser_phase(valeur)
    except ValeurCalendrierInvalideError:
        return False
    return True


def est_etape(valeur: str) -> bool:
    try:
        normaliser_etape(valeur)
    except ValeurCalendrierInvalideError:
        return False
    return True


# ═════════════════════════════════════════════════════════════════════════════
# Zone climatique d'un potager (CA6, CA7, CA8)
# ═════════════════════════════════════════════════════════════════════════════
def zone_par_defaut() -> str:
    """[CA8] Zone lue par un potager sans choix ni localisation exploitable."""
    from app.config import CALENDRIER_ZONE_DEFAUT

    zone = _ALIAS_ZONES.get(_cle(CALENDRIER_ZONE_DEFAUT))
    if zone is None:
        log.warning(
            "[US-068] CALENDRIER_ZONE_DEFAUT=%r hors vocabulaire — repli sur %s",
            CALENDRIER_ZONE_DEFAUT, _ZONE_DEFAUT_SECOURS,
        )
        return _ZONE_DEFAUT_SECOURS
    return zone


def seuil_montagnard() -> float:
    """[US-193 / CA4] Altitude (m) à partir de laquelle la zone déduite est montagnarde."""
    from app.config import CALENDRIER_SEUIL_MONTAGNARD_M

    return CALENDRIER_SEUIL_MONTAGNARD_M


def zone_depuis_localisation(
    latitude: Optional[float], longitude: Optional[float], altitude: Optional[float] = None
) -> Optional[str]:
    """
    [US-068 / CA7, US-193 / CA4, CA5, CA9] Pré-positionne une zone à partir de
    la localisation d'un potager.

    Une règle volontairement GROSSIÈRE et déclarée comme telle : elle donne un
    point de départ, le jardinier corrige — c'est lui qui connaît son
    microclimat, et un fond de vallée n'a pas le calendrier du plateau voisin.

    - hors de la France métropolitaine (Corse comprise) → None, altitude connue
      ou non : aucune supposition, le potager lit la zone par défaut (CA9) ;
    - au-delà de `CALENDRIER_SEUIL_MONTAGNARD_M` (700 m par défaut) →
      montagnard, quelles que soient la latitude et la longitude (CA4) ;
    - arc méditerranéen et Corse : sud du 44,7ᵉ parallèle, à l'est du méridien
      2,8° E (Roussillon, Languedoc, Provence, Côte d'Azur, basse vallée du
      Rhône jusqu'à Montélimar) ;
    - est : à l'est du méridien 3,8° E (Champagne, Lorraine, Alsace, Bourgogne,
      Franche-Comté, Rhône-Alpes) — gelées tardives ;
    - océanique partout ailleurs.

    Les méridiens et parallèles sont calés sur le tableau des villes de
    référence d'US-193 / CA5 (tests/test_us193_zone_altitude.py). Face à un
    doute, la règle penche vers le plus froid : lire une ville de plaine en
    continental retarde des semis, lire une ville froide en océanique fait
    geler des plants.

    Sans altitude connue, `montagnard` n'est JAMAIS déduit (CA3) : la position
    seule placerait Grenoble et Chamonix dans la même case.
    """
    if latitude is None or longitude is None:
        return None
    if not (41.0 <= latitude <= 51.5 and -5.5 <= longitude <= 10.0):
        return None
    if altitude is not None and altitude >= seuil_montagnard():
        return "montagnard"
    if latitude < 44.7 and longitude >= 2.8:
        return "mediterraneen"
    if longitude >= 3.8:
        return "continental"
    return "oceanique"


def zone_effective(potager: Optional[Potager]) -> tuple[str, str]:
    """
    [CA7, CA8] La zone qu'un potager lit, et d'où elle vient.

    Retourne (zone, origine) — origine ∈ {jardinier, localisation, defaut}. Ne
    lève jamais : un potager sans zone reste pleinement fonctionnel (CA8).
    """
    if potager is not None:
        choisie = _ALIAS_ZONES.get(_cle(potager.zone_climatique or ""))
        if choisie is not None:
            return choisie, ORIGINE_ZONE_JARDINIER
        deduite = zone_depuis_localisation(potager.latitude, potager.longitude, potager.altitude)
        if deduite is not None:
            return deduite, ORIGINE_ZONE_LOCALISATION
    return zone_par_defaut(), ORIGINE_ZONE_DEFAUT


def zone_du_potager(db: Session, potager_id: Optional[int]) -> tuple[str, str]:
    """[CA8] `zone_effective` à partir d'un identifiant — potager absent compris."""
    return zone_et_altitude_du_potager(db, potager_id)[:2]


def zone_et_altitude_du_potager(
    db: Session, potager_id: Optional[int]
) -> tuple[str, str, Optional[float]]:
    """[US-193 / CA7] (zone, origine, altitude du potager) — l'altitude sert au libellé."""
    potager = (
        db.query(Potager).filter(Potager.id == potager_id).first()
        if potager_id is not None else None
    )
    zone, origine = zone_effective(potager)
    return zone, origine, potager.altitude if potager is not None else None


def definir_zone(
    db: Session, ctx: TenantContext, valeur: Optional[str]
) -> tuple[tuple[str, str], tuple[str, str]]:
    """
    [CA7] Le jardinier choisit la zone de son potager — ou rend la main à la
    localisation avec une valeur vide (`None`, « auto »).

    Réservé au propriétaire : c'est un réglage du lieu, au même titre que sa
    localisation (US-074/CA4). Refusé sur un potager archivé (US-083).

    Retourne ((zone, origine) avant, (zone, origine) après).
    """
    canonique: Optional[str] = None
    if valeur is not None and _cle(valeur) not in ("", "auto", "automatique"):
        canonique = normaliser_zone(valeur)

    require_role(ctx, "owner", "changer la zone climatique du potager")
    require_potager_non_archive(db, ctx, "changer la zone climatique du potager")

    potager = db.query(Potager).filter(Potager.id == ctx.potager_id).first()
    if potager is None:
        raise LookupError(ctx.potager_id)
    avant = zone_effective(potager)
    potager.zone_climatique = canonique
    db.commit()
    apres = zone_effective(potager)
    log.info(
        "[US-068] Zone climatique : potager_id=%s %s (%s) → %s (%s) par user_id=%s",
        ctx.potager_id, avant[0], avant[1], apres[0], apres[1], ctx.user_id,
    )
    return avant, apres


def formater_altitude(altitude: float) -> str:
    """[US-193 / CA7] « 1 326 m » — arrondi au mètre, milliers séparés par une espace."""
    return f"{round(altitude):,} m".replace(",", " ")


def libelle_zone(zone: str, origine: Optional[str] = None, altitude: Optional[float] = None) -> str:
    """
    Libellé affichable d'une zone, avec son origine.

    [US-193 / CA7] Une zone déduite de la localisation dit l'altitude retenue ;
    sans altitude connue, elle rappelle qu'en montagne la zone se choisit.
    """
    libelle = LIBELLES_ZONES.get(zone, zone)
    if origine == ORIGINE_ZONE_LOCALISATION:
        if altitude is not None:
            return f"{libelle} (déduite de la localisation, {formater_altitude(altitude)})"
        return (
            f"{libelle} (déduite de la localisation, altitude inconnue — en montagne, "
            "choisissez votre zone : /calendrier zone montagnard)"
        )
    if origine == ORIGINE_ZONE_DEFAUT:
        return f"{libelle} (zone par défaut)"
    if origine == ORIGINE_ZONE_JARDINIER:
        return f"{libelle} (choix du jardinier)"
    return libelle


# ═════════════════════════════════════════════════════════════════════════════
# Fenêtres (CA2) et durées (CA3, CA4) : lecture et écriture des valeurs
# ═════════════════════════════════════════════════════════════════════════════
def _mois(jeton: str) -> int:
    numero = _ALIAS_MOIS.get(_cle(jeton).rstrip("."))
    if numero is None:
        raise ValeurCalendrierInvalideError(
            f"« {jeton} » n'est pas un mois (janvier…décembre, ou 1…12)."
        )
    return numero


def parser_fenetre(valeur) -> Optional[tuple[int, int]]:
    """
    [CA2] « mars-mai », « mars à mai », « novembre → février », « juin », [3, 5]
    → (mois_debut, mois_fin). « aucune » → None (fenêtre vide).

    Une fenêtre peut chevaucher la fin d'année : (11, 2) est légitime.
    """
    if valeur is None:
        return None
    if isinstance(valeur, (list, tuple)):
        if len(valeur) != 2:
            raise ValeurCalendrierInvalideError("Une fenêtre se donne par deux mois : début et fin.")
        return _mois(str(valeur[0])), _mois(str(valeur[1]))
    texte = _cle(str(valeur))
    if not texte or texte in _MOTS_EFFACEMENT:
        return None
    # L'espace sépare aussi : c'est la forme que produit une phrase dictée
    # (« février avril »), les deux mois y arrivant en deux arguments.
    morceaux = [m for m in re.split(r"\s*(?:->|→|-|/|\ba\b|\bau\b|\bjusqu'?a\b)\s*|\s+", texte) if m]
    if len(morceaux) == 1:
        mois = _mois(morceaux[0])
        return mois, mois
    if len(morceaux) != 2:
        raise ValeurCalendrierInvalideError(
            f"« {valeur} » : une fenêtre s'écrit « mars-mai » (ou « aucune » pour la vider)."
        )
    return _mois(morceaux[0]), _mois(morceaux[1])


def mois_couverts(mois_debut: int, mois_fin: int) -> list[int]:
    """Mois d'une fenêtre, bornes incluses, fin d'année chevauchée comprise."""
    if mois_debut <= mois_fin:
        return list(range(mois_debut, mois_fin + 1))
    return list(range(mois_debut, 13)) + list(range(1, mois_fin + 1))


def formater_fenetre(mois_debut: Optional[int], mois_fin: Optional[int]) -> str:
    """« mars → mai », « juin », ou « aucune » pour une fenêtre vide."""
    if mois_debut is None or mois_fin is None:
        return "aucune"
    if mois_debut == mois_fin:
        return MOIS[mois_debut - 1]
    return f"{MOIS[mois_debut - 1]} → {MOIS[mois_fin - 1]}"


def parser_duree(valeur) -> Optional[tuple[Optional[int], Optional[int], Optional[str]]]:
    """
    [CA4] « 10 », « 70-90 », « 70 à 90 jours », [70, 90] → (70, 90, None) ;
    « vivace » → (None, None, "vivace") ; « aucune », None → None (effacement).

    Refuse une fourchette inversée ou hors du vraisemblable : `ValeurCalendrierInvalideError`.
    """
    if valeur is None:
        return None
    if isinstance(valeur, bool):
        raise ValeurCalendrierInvalideError("Une durée attend un nombre de jours.")
    if isinstance(valeur, (int, float)):
        bornes = [int(valeur)]
    elif isinstance(valeur, (list, tuple)):
        bornes = [int(v) for v in valeur]
    else:
        texte = _cle(str(valeur))
        if not texte or texte in _MOTS_EFFACEMENT:
            return None
        nombres = re.findall(r"\d+", texte)
        reste = re.sub(r"\d+|jours?|j\b|environ|[-→>/]|\ba\b|\bau\b|\s", "", texte)
        if not nombres:
            mention = str(valeur).strip()
            # « trois semaines » n'est pas une mention : c'est une durée mal
            # écrite, qu'accepter en texte rendrait illisible pour US-070.
            if re.search(r"\b(?:jours?|semaines?|mois|ans?|annees?)\b", texte):
                raise ValeurCalendrierInvalideError(
                    f"« {valeur} » : une durée s'écrit en nombre de jours (« 21 », « 14-21 »)."
                )
            if len(mention) > LONGUEUR_MAX_MENTION:
                raise ValeurCalendrierInvalideError(
                    f"Mention trop longue ({len(mention)} caractères, {LONGUEUR_MAX_MENTION} au plus)."
                )
            return None, None, mention
        if reste or len(nombres) > 2:
            raise ValeurCalendrierInvalideError(
                f"« {valeur} » : une durée s'écrit « 10 », « 70-90 », ou une mention comme « vivace »."
            )
        bornes = [int(n) for n in nombres]

    if len(bornes) not in (1, 2):
        raise ValeurCalendrierInvalideError("Une durée est un nombre de jours ou une fourchette.")
    jours_min, jours_max = bornes[0], bornes[-1]
    if jours_min > jours_max:
        raise ValeurCalendrierInvalideError(
            f"Fourchette inversée : {jours_min} à {jours_max} jours."
        )
    if jours_min < DUREE_MIN_JOURS or jours_max > DUREE_MAX_JOURS:
        raise ValeurCalendrierInvalideError(
            f"Durée hors du vraisemblable (entre {DUREE_MIN_JOURS} et {DUREE_MAX_JOURS} jours)."
        )
    return jours_min, jours_max, None


def formater_duree(
    jours_min: Optional[int], jours_max: Optional[int], mention: Optional[str] = None
) -> str:
    """
    [CA4, CA13] « 70 à 90 jours », « 10 jours », « vivace », ou « — ».

    Jamais une date : une durée conseillée est un ordre de grandeur, et
    l'afficher comme « récolte le 16 juillet » serait promettre ce que la
    plante ne tiendra pas.
    """
    if mention:
        return mention
    if jours_min is None:
        return TIRET
    if jours_max is None or jours_max == jours_min:
        return f"{jours_min} jour{'s' if jours_min > 1 else ''}"
    return f"{jours_min} à {jours_max} jours"


# ═════════════════════════════════════════════════════════════════════════════
# Lecture (CA1, CA2, CA3, CA6, CA8, CA12, CA13)
# ═════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class FenetreLue:
    phase: str
    libelle: str
    mois_debut: int
    mois_fin: int
    affichage: str
    attribution: Optional[str]

    @property
    def mois(self) -> list[int]:
        return mois_couverts(self.mois_debut, self.mois_fin)


@dataclass(frozen=True)
class DureeLue:
    etape: str
    libelle: str
    jours_min: Optional[int]
    jours_max: Optional[int]
    mention: Optional[str]
    affichage: str
    attribution: Optional[str]

    @property
    def renseignee(self) -> bool:
        return self.jours_min is not None or bool(self.mention)


@dataclass(frozen=True)
class ItineraireLu:
    nom: str
    #: [CA11] Calendrier propre à ce potager (une correction y a eu lieu).
    personnalise: bool
    #: [CA1] Itinéraire par défaut, sans aucune ligne en base.
    implicite: bool
    #: [CA2] Fenêtres RENSEIGNÉES pour la zone lue, dans l'ordre des phases.
    fenetres: list[FenetreLue]
    #: [CA3] Levée et récolte toujours présentes (« — » si absentes) ; repiquage
    #: seulement pour un itinéraire passant par la pépinière.
    durees: list[DureeLue]
    #: Zones pour lesquelles au moins une fenêtre existe — pour dire au
    #: jardinier « renseigné pour une autre zone » sans rien lui emprunter.
    zones_renseignees: list[str]

    def fenetre(self, phase: str) -> Optional[FenetreLue]:
        return next((f for f in self.fenetres if f.phase == phase), None)

    def duree(self, etape: str) -> Optional[DureeLue]:
        return next((d for d in self.durees if d.etape == etape), None)

    def frise(self) -> dict[int, list[str]]:
        """[CA13] Mois 1..12 → phases conseillées. Un mois vide reste vide :
        c'est la frise neutre, jamais une période inventée."""
        frise: dict[int, list[str]] = {m: [] for m in range(1, 13)}
        for fenetre in self.fenetres:
            for mois in fenetre.mois:
                frise[mois].append(fenetre.phase)
        return frise


@dataclass(frozen=True)
class Calendrier:
    culture: str
    #: False : aucune fiche `culture_config` — la culture reste utilisable
    #: partout, le calendrier est simplement vide (CA13, CA14).
    culture_connue: bool
    zone: str
    zone_origine: str
    itineraires: list[ItineraireLu] = field(default_factory=list)
    #: [US-193 / CA7] Altitude du potager, rappelée quand la zone est déduite.
    zone_altitude: Optional[float] = None
    #: [US-376] Variété demandée ; `variete_propre` : elle a son calendrier, sinon
    #: les itinéraires ci-dessus sont ceux de la culture (repli).
    variete: str = ""
    variete_propre: bool = False
    #: [US-376] Variétés de la culture qui ont un calendrier visible du potager.
    varietes: list[str] = field(default_factory=list)

    @property
    def renseigne(self) -> bool:
        """Au moins une fenêtre pour la zone lue, ou au moins une durée."""
        return any(
            it.fenetres or any(d.renseignee for d in it.durees)
            for it in self.itineraires
        )

    @property
    def attributions(self) -> list[str]:
        vues: list[str] = []
        for it in self.itineraires:
            for valeur in (*it.fenetres, *it.durees):
                if valeur.attribution and valeur.attribution not in vues:
                    vues.append(valeur.attribution)
        return vues


def fiches_visibles(db: Session, culture: str, potager_id: Optional[int]) -> list[CultureConfig]:
    """[CA12] Fiches `culture_config` de cette culture visibles du potager —
    partagées, ou personnalisées pour lui ; jamais celles d'un autre potager."""
    cible = normaliser_culture(culture)
    requete = db.query(CultureConfig)
    if potager_id is not None:
        requete = requete.filter(
            or_(CultureConfig.potager_id.is_(None), CultureConfig.potager_id == potager_id)
        )
    else:
        requete = requete.filter(CultureConfig.potager_id.is_(None))
    toutes = requete.all()
    fiches = [c for c in toutes if normaliser_culture(c.nom) == cible]
    if not fiches:
        # « les tomates » dicté : le pluriel régulier se ramène au singulier,
        # mot par mot — un rapprochement ÉCRIT, pas une ressemblance devinée.
        singulier = " ".join(re.sub(r"(?<=[a-z])[sx]$", "", mot) for mot in cible.split())
        fiches = [c for c in toutes if normaliser_culture(c.nom) == singulier]
    # Partagée d'abord : c'est à elle qu'un itinéraire personnalisé se rattache.
    return sorted(fiches, key=lambda c: (c.potager_id is not None, c.id))


def normaliser_variete(nom: Optional[str]) -> str:
    """[US-376] Clé d'une variété : casse, accents, espaces et ponctuation indifférents.
    Un rapprochement ÉCRIT : « noire plate d'Égypte » = « Noire plate d egypte », rien d'approchant."""
    return re.sub(r"[^a-z0-9]", "", unidecode(nom or "").lower())


def varietes_avec_calendrier(db: Session, fiches: list[CultureConfig], potager_id: Optional[int]) -> list[str]:
    """[US-376] Variétés qui ont un calendrier propre, visibles du potager, par ordre alphabétique."""
    if not fiches:
        return []
    requete = db.query(ItineraireCultural.variete_normalisee, ItineraireCultural.variete).filter(
        ItineraireCultural.culture_id.in_([f.id for f in fiches]),
        ItineraireCultural.variete_normalisee != "",
    )
    if potager_id is not None:
        requete = requete.filter(
            or_(ItineraireCultural.potager_id.is_(None), ItineraireCultural.potager_id == potager_id)
        )
    else:
        requete = requete.filter(ItineraireCultural.potager_id.is_(None))
    noms: dict[str, str] = {}
    for cle, nom in requete.order_by(ItineraireCultural.id).all():
        noms.setdefault(cle, nom)
    return sorted(noms.values(), key=normaliser_variete)


def itineraires_visibles(
    db: Session, fiches: list[CultureConfig], potager_id: Optional[int], variete: Optional[str] = None
) -> dict[str, ItineraireCultural]:
    """
    [CA11] Itinéraires lus par un potager, par nom normalisé : le personnalisé
    REMPLACE le partagé de même nom, pour ce potager seulement.
    """
    if not fiches:
        return {}
    requete = db.query(ItineraireCultural).filter(
        ItineraireCultural.culture_id.in_([f.id for f in fiches]),
        # [US-376] Un calendrier de variété ne se mêle jamais à celui de la culture.
        ItineraireCultural.variete_normalisee == normaliser_variete(variete),
    )
    if potager_id is not None:
        requete = requete.filter(
            or_(ItineraireCultural.potager_id.is_(None), ItineraireCultural.potager_id == potager_id)
        )
    else:
        requete = requete.filter(ItineraireCultural.potager_id.is_(None))
    retenus: dict[str, ItineraireCultural] = {}
    for itineraire in requete.order_by(ItineraireCultural.id).all():
        deja = retenus.get(itineraire.nom_normalise)
        if deja is None or (deja.potager_id is None and itineraire.potager_id is not None):
            retenus[itineraire.nom_normalise] = itineraire
    return retenus


def _attributions(db: Session, source_ids: Iterable[Optional[int]]) -> dict[int, str]:
    ids = {i for i in source_ids if i is not None}
    if not ids:
        return {}
    return {
        s.id: (svc_sources.attribution_affichee(db, s.code) or s.attribution)
        for s in db.query(ReferentielSource).filter(ReferentielSource.id.in_(ids)).all()
    }


def _passe_par_pepiniere(fenetres: list[FenetreCulturale], durees: list[DureeCulturale]) -> bool:
    """[CA3] Un itinéraire passe par la pépinière s'il a une fenêtre de semis en
    pépinière (dans une zone quelconque) ou une durée de repiquage renseignée."""
    return any(f.phase == PHASE_SEMIS_PEPINIERE for f in fenetres) or any(
        d.etape == ETAPE_REPIQUAGE and (d.jours_min is not None or d.mention) for d in durees
    )


def _renseignee(duree: Optional[DureeCulturale]) -> bool:
    """Une durée porte une valeur : des jours, ou une mention libre."""
    return duree is not None and (duree.jours_min is not None or bool(duree.mention))


def affichage_absent(etape: str) -> str:
    """[US-213 / CA4] Ce que l'écran dit d'une étape sans valeur : « non
    renseigné » pour le délai de godet, le tiret pour toutes les autres."""
    return NON_RENSEIGNE if etape == ETAPE_SEMIS_GODET else TIRET


def _se_plante(fenetres: list[FenetreCulturale], durees: list[DureeCulturale]) -> bool:
    """
    [US-177 / CA3] Un itinéraire se plante s'il a une fenêtre de plantation (dans
    une zone quelconque) ou une durée plantation → récolte renseignée.

    Symétrique de `_passe_par_pepiniere`, et indépendante d'elle : l'ail et la
    fraise se plantent sans jamais passer par la pépinière, la laitue semée en
    place ne se plante pas — l'étape ne leur est donc pas proposée du tout,
    plutôt que proposée vide.
    """
    return any(f.phase == PHASE_PLANTATION for f in fenetres) or any(
        d.etape == ETAPE_PLANTATION_RECOLTE and (d.jours_min is not None or d.mention)
        for d in durees
    )


def _ordre_itineraire(nom_normalise: str) -> tuple[int, str]:
    return (0 if nom_normalise == ITINERAIRE_PAR_DEFAUT else 1, nom_normalise)


def lire_calendrier(
    db: Session, culture: str, potager_id: Optional[int], variete: Optional[str] = None
) -> Calendrier:
    """
    [CA1-CA4, CA6, CA8, CA12, CA13] Calendrier d'une culture tel que le lit un
    potager — zéro jeton, zéro écriture, ne lève jamais pour une donnée absente.

    - la zone est celle du potager, ou la zone par défaut (CA8) ;
    - un itinéraire personnalisé remplace le partagé de même nom (CA11) ;
    - seules les fenêtres RENSEIGNÉES pour cette zone sont restituées : aucune
      n'est empruntée à une autre zone (CA13) ;
    - une culture sans itinéraire en porte un implicite, « standard », vide (CA1) ;
    - [US-376] `variete` : si elle a son calendrier, ses itinéraires sont lus, avec
      SES fenêtres en bloc (jamais mêlées à celles de la culture) et les durées de
      la culture pour les étapes qu'elle ne renseigne pas ; sinon, calendrier de la culture.
    """
    zone, origine, altitude = zone_et_altitude_du_potager(db, potager_id)
    fiches = fiches_visibles(db, culture, potager_id)
    if not fiches:
        return Calendrier(
            culture=culture, culture_connue=False, zone=zone, zone_origine=origine, zone_altitude=altitude,
        )

    de_la_culture = itineraires_visibles(db, fiches, potager_id)
    de_la_variete = (
        itineraires_visibles(db, fiches, potager_id, variete) if normaliser_variete(variete) else {}
    )
    retenus = de_la_variete or de_la_culture
    ids = [it.id for it in (*de_la_culture.values(), *de_la_variete.values())]
    fenetres_par_it: dict[int, list[FenetreCulturale]] = {i: [] for i in ids}
    durees_par_it: dict[int, list[DureeCulturale]] = {i: [] for i in ids}
    if ids:
        for f in db.query(FenetreCulturale).filter(FenetreCulturale.itineraire_id.in_(ids)).all():
            fenetres_par_it[f.itineraire_id].append(f)
        for d in db.query(DureeCulturale).filter(DureeCulturale.itineraire_id.in_(ids)).all():
            durees_par_it[d.itineraire_id].append(d)
    attributions = _attributions(
        db,
        [f.source_id for lst in fenetres_par_it.values() for f in lst]
        + [d.source_id for lst in durees_par_it.values() for d in lst],
    )

    lus: list[ItineraireLu] = []
    for nom_normalise in sorted(retenus, key=_ordre_itineraire):
        it = retenus[nom_normalise]
        fenetres = fenetres_par_it[it.id]
        durees = {d.etape: d for d in durees_par_it[it.id]}
        if de_la_variete:
            base = de_la_culture.get(nom_normalise) or de_la_culture.get(ITINERAIRE_PAR_DEFAUT)
            if base is not None:
                durees = {**{d.etape: d for d in durees_par_it[base.id]}, **durees}
                if not any(f.zone_climatique == zone for f in fenetres):
                    fenetres = fenetres_par_it[base.id]
        fenetres_zone = {f.phase: f for f in fenetres if f.zone_climatique == zone}
        etapes = [ETAPE_LEVEE, ETAPE_RECOLTE]
        if _passe_par_pepiniere(fenetres, list(durees.values())):
            etapes.append(ETAPE_REPIQUAGE)
        # [US-177 / CA3, CA6] Servie seulement pour ce qui se plante — omise,
        # jamais affichée vide, pour une culture semée en place.
        if _se_plante(fenetres, list(durees.values())):
            etapes.append(ETAPE_PLANTATION_RECOLTE)
        # [US-213 / CA4] Servie pour ce qui passe par la pépinière — même
        # condition que `repiquage`, plus sa propre valeur si elle existe : une
        # correction déjà posée ne disparaît jamais de l'écran.
        if _passe_par_pepiniere(fenetres, list(durees.values())) or _renseignee(durees.get(ETAPE_SEMIS_GODET)):
            etapes.append(ETAPE_SEMIS_GODET)
        lus.append(ItineraireLu(
            nom=it.nom,
            personnalise=it.potager_id is not None,
            implicite=False,
            fenetres=[
                FenetreLue(
                    phase=phase,
                    libelle=LIBELLES_PHASES[phase],
                    mois_debut=fenetres_zone[phase].mois_debut,
                    mois_fin=fenetres_zone[phase].mois_fin,
                    affichage=formater_fenetre(fenetres_zone[phase].mois_debut, fenetres_zone[phase].mois_fin),
                    attribution=attributions.get(fenetres_zone[phase].source_id),
                )
                for phase in PHASES if phase in fenetres_zone
            ],
            durees=[
                DureeLue(
                    etape=etape,
                    libelle=LIBELLES_ETAPES[etape],
                    jours_min=durees[etape].jours_min if etape in durees else None,
                    jours_max=durees[etape].jours_max if etape in durees else None,
                    mention=durees[etape].mention if etape in durees else None,
                    affichage=(
                        formater_duree(durees[etape].jours_min, durees[etape].jours_max, durees[etape].mention)
                        if etape in durees else affichage_absent(etape)
                    ),
                    attribution=attributions.get(durees[etape].source_id) if etape in durees else None,
                )
                for etape in etapes
            ],
            zones_renseignees=[z for z in ZONES_CLIMATIQUES if any(f.zone_climatique == z for f in fenetres)],
        ))

    if not lus:
        lus.append(_itineraire_implicite())
    return Calendrier(
        culture=culture, culture_connue=True, zone=zone, zone_origine=origine, itineraires=lus,
        zone_altitude=altitude, variete=(variete or "").strip(), variete_propre=bool(de_la_variete),
        varietes=varietes_avec_calendrier(db, fiches, potager_id),
    )


def _itineraire_implicite() -> ItineraireLu:
    """[CA1, CA13] L'itinéraire par défaut d'une culture sans référentiel : frise
    neutre, durées en tiret — aucune saisie exigée du jardinier."""
    return ItineraireLu(
        nom=ITINERAIRE_PAR_DEFAUT,
        personnalise=False,
        implicite=True,
        fenetres=[],
        durees=[
            DureeLue(etape, LIBELLES_ETAPES[etape], None, None, None, TIRET, None)
            for etape in (ETAPE_LEVEE, ETAPE_RECOLTE)
        ],
        zones_renseignees=[],
    )


def calendrier_en_dict(calendrier: Calendrier) -> dict:
    """Forme sérialisable — celle que servent l'API et que liront US-060/US-070."""
    return {
        "culture": calendrier.culture,
        "culture_connue": calendrier.culture_connue,
        "zone_climatique": calendrier.zone,
        "zone_climatique_origine": calendrier.zone_origine,
        "zone_altitude": calendrier.zone_altitude,
        "renseigne": calendrier.renseigne,
        "variete": calendrier.variete,
        "variete_propre": calendrier.variete_propre,
        "varietes": calendrier.varietes,
        "itineraires": [
            {
                "nom": it.nom,
                "personnalise": it.personnalise,
                "implicite": it.implicite,
                "fenetres": [
                    {"phase": f.phase, "mois_debut": f.mois_debut, "mois_fin": f.mois_fin,
                     "mois": f.mois, "affichage": f.affichage}
                    for f in it.fenetres
                ],
                # [CA4] jours_min/jours_max, jamais une date calculée.
                "durees": [
                    {"etape": d.etape, "jours_min": d.jours_min, "jours_max": d.jours_max,
                     "mention": d.mention, "affichage": d.affichage}
                    for d in it.durees
                ],
                "frise": {str(m): phases for m, phases in it.frise().items()},
                "zones_renseignees": it.zones_renseignees,
            }
            for it in calendrier.itineraires
        ],
        "attributions": calendrier.attributions,
    }


def _duree_en_dict(duree: Optional[DureeLue]) -> Optional[dict]:
    """[US-213 / CA4] Forme de lecture d'une durée : bornes, mention, affichage."""
    if duree is None:
        return None
    return {
        "etape": duree.etape, "jours_min": duree.jours_min, "jours_max": duree.jours_max,
        "mention": duree.mention, "affichage": duree.affichage,
    }


def calendriers_du_plan(
    db: Session, cultures: Iterable[str], potager_id: Optional[int], variete: Optional[str] = None
) -> dict:
    """
    [US-176 / CA1-CA9, CA11] Calendrier conseillé de TOUTES les cultures d'un
    écran Plan, en une seule lecture groupée — jamais une requête par tuile.

    Pour chaque culture, une seule frise : celle de l'itinéraire par défaut du
    référentiel (« standard » en tête, cf. `_ordre_itineraire`), jamais une
    fusion de plusieurs itinéraires (CA5). La durée servie est celle de l'étape
    `recolte` — semis → première récolte — dans sa forme de lecture, tiret
    compris (CA4). La plantation est servie comme toute phase du référentiel
    (US-068 / CA20, amendement du 15/09/2026) — LUE, jamais reconstituée ici
    depuis le semis en pépinière et le délai de repiquage (CA3 amendé).

    Zone, origine et attributions sont rendues UNE fois pour l'ensemble (CA8,
    CA9) ; les attributions ne portent que sur les valeurs réellement affichées.
    La clé de `cultures` est le nom tel que demandé : l'écran le retrouve sans
    renormaliser.
    """
    zone, origine, altitude = zone_et_altitude_du_potager(db, potager_id)
    attributions: list[str] = []
    resultat: dict[str, dict] = {}
    for nom in dict.fromkeys(c for c in cultures if c and c.strip()):
        # [US-376] `variete` : la fiche d'UNE culture demande le calendrier d'une de ses variétés.
        calendrier = lire_calendrier(db, nom, potager_id, variete)
        it = calendrier.itineraires[0] if calendrier.itineraires else None
        if it is None:
            resultat[nom] = {
                "culture_connue": calendrier.culture_connue, "renseigne": False,
                "itineraire": None, "itineraire_standard": True,
                "mois": {phase: [] for phase in PHASES}, "duree_recolte": TIRET,
                "duree_semis_godet": None,
            }
            continue
        duree = it.duree(ETAPE_RECOLTE)
        godet = it.duree(ETAPE_SEMIS_GODET)
        for valeur in (*it.fenetres, duree, godet):
            if valeur is not None and valeur.attribution and valeur.attribution not in attributions:
                attributions.append(valeur.attribution)
        resultat[nom] = {
            "culture_connue": calendrier.culture_connue,
            "renseigne": bool(it.fenetres) or bool(duree and duree.renseignee),
            "itineraire": it.nom,
            "itineraire_standard": normaliser_itineraire(it.nom) == ITINERAIRE_PAR_DEFAUT,
            # Mois 1..12 par phase, fenêtre à cheval sur l'année comprise.
            "mois": {phase: (it.fenetre(phase).mois if it.fenetre(phase) else []) for phase in PHASES},
            "duree_recolte": duree.affichage if duree else TIRET,
            # [US-213 / CA4] Champ AJOUTÉ, aucun autre ne bouge. `None` : cette
            # culture ne passe pas par la pépinière, l'étape n'existe pas pour
            # elle. Sinon les bornes en jours — jamais déduites (CA5) — et, sans
            # valeur, « non renseigné » : US-214 n'annonce alors aucune échéance.
            "duree_semis_godet": _duree_en_dict(godet),
        }
    log.info("[US-176] Calendriers du plan : potager_id=%s zone=%s (%s) cultures=%d",
             potager_id, zone, origine, len(resultat))
    return {
        "zone_climatique": zone,
        "zone_climatique_origine": origine,
        "zone_altitude": altitude,
        "zone_libelle": libelle_zone(zone, origine, altitude),
        "attributions": attributions,
        "cultures": resultat,
    }


# ═════════════════════════════════════════════════════════════════════════════
# Correction depuis le bot — locale au potager (CA10, CA11)
# ═════════════════════════════════════════════════════════════════════════════
def separer_culture_itineraire(
    db: Session, jetons: list[str], potager_id: Optional[int]
) -> tuple[str, str]:
    """
    Sépare « chou-fleur culture d'hiver » en (« chou-fleur », « culture d'hiver »).

    La culture est le PLUS LONG préfixe de jetons qui désigne une fiche connue
    (« petit pois » avant « petit ») ; le reste nomme l'itinéraire, ou
    « standard » s'il est vide. Sans aucune fiche reconnue, tous les jetons
    forment la culture — la correction échouera ensuite sur culture inconnue,
    avec le nom tel que tapé.
    """
    for longueur in range(len(jetons), 0, -1):
        candidat = " ".join(jetons[:longueur])
        if fiches_visibles(db, candidat, potager_id):
            reste = " ".join(jetons[longueur:]).strip()
            return candidat, reste or ITINERAIRE_PAR_DEFAUT
    return " ".join(jetons), ITINERAIRE_PAR_DEFAUT


def _varietes_cultivees(db: Session, culture: str, potager_id: Optional[int]) -> list[str]:
    """[US-376] Variétés notées au moins une fois pour cette culture dans CE potager."""
    if potager_id is None:
        return []
    cle = normaliser_culture(culture)
    lignes = (
        db.query(Evenement.culture, Evenement.variete)
        .filter(Evenement.potager_id == potager_id, Evenement.variete.isnot(None))
        .distinct()
        .all()
    )
    return sorted({v.strip() for c, v in lignes if c and v.strip() and normaliser_culture(c) == cle})


def separer_variete(
    db: Session, culture: str, reste: str, potager_id: Optional[int]
) -> tuple[str, str]:
    """
    [US-376] « batavia culture d'automne » → (« Batavia », « culture d'automne »), sur le plus
    long préfixe de mots. Sont reconnues : les variétés qui ont un calendrier, puis celles que
    le potager cultive — sans quoi la PREMIÈRE correction d'une variété créerait un itinéraire
    à son nom. Un itinéraire existant de ce nom prime sur une variété seulement cultivée.
    """
    fiches = fiches_visibles(db, culture, potager_id)
    connues = {normaliser_variete(v): v for v in varietes_avec_calendrier(db, fiches, potager_id)}
    if normaliser_itineraire(reste) not in itineraires_visibles(db, fiches, potager_id):
        for cultivee in _varietes_cultivees(db, culture, potager_id):
            connues.setdefault(normaliser_variete(cultivee), cultivee)
    jetons = reste.split()
    for longueur in range(len(jetons), 0, -1):
        variete = connues.get(normaliser_variete(" ".join(jetons[:longueur])))
        if variete is not None:
            return variete, " ".join(jetons[longueur:]).strip() or ITINERAIRE_PAR_DEFAUT
    return "", reste


def separer_culture_variete_itineraire(
    db: Session, jetons: list[str], potager_id: Optional[int]
) -> tuple[str, str, str]:
    """
    [US-376] « courge pleine de Naples » → (« courge », « pleine de Naples », « standard »).

    Une culture suivie d'une variété QUI A UN CALENDRIER prime sur une culture portant le
    nom complet : les anciennes cultures-variétés restent en base et masqueraient le
    calendrier. Sinon, découpage habituel.
    """
    for longueur in range(len(jetons) - 1, 0, -1):
        culture = " ".join(jetons[:longueur])
        fiches = fiches_visibles(db, culture, potager_id)
        if not fiches:
            continue
        variete, itineraire = separer_variete(db, culture, " ".join(jetons[longueur:]), potager_id)
        avec_calendrier = {normaliser_variete(v) for v in varietes_avec_calendrier(db, fiches, potager_id)}
        if variete and normaliser_variete(variete) in avec_calendrier:
            return culture, variete, itineraire
    culture, reste = separer_culture_itineraire(db, jetons, potager_id)
    variete, itineraire = separer_variete(db, culture, reste, potager_id)
    return culture, variete, itineraire


def _itineraire_personnalise(
    db: Session, potager_id: int, culture: str, nom_itineraire: str, variete: Optional[str] = None
) -> ItineraireCultural:
    """
    [CA11] L'itinéraire personnalisé du potager, créé à la première correction.

    S'il existe un itinéraire partagé de même nom, il est COPIÉ — fenêtres de
    toutes les zones et durées, chacune avec son origine d'import : le potager
    part du référentiel et n'en modifie que ce qu'il corrige. Sinon, un
    itinéraire vide naît, d'origine `saisie_manuelle`.
    """
    fiches = fiches_visibles(db, culture, potager_id)
    if not fiches:
        raise CultureInconnueError(culture)
    cle = normaliser_itineraire(nom_itineraire)
    cle_variete = normaliser_variete(variete)
    ids = [f.id for f in fiches]

    local = (
        db.query(ItineraireCultural)
        .filter(
            ItineraireCultural.culture_id.in_(ids),
            ItineraireCultural.nom_normalise == cle,
            ItineraireCultural.variete_normalisee == cle_variete,
            ItineraireCultural.potager_id == potager_id,
        )
        .first()
    )
    if local is not None:
        return local

    origine = svc_sources.garantir_source(db, svc_sources.SOURCE_SAISIE_MANUELLE).id
    partage = (
        db.query(ItineraireCultural)
        .filter(
            ItineraireCultural.culture_id.in_(ids),
            ItineraireCultural.nom_normalise == cle,
            ItineraireCultural.variete_normalisee == cle_variete,
            ItineraireCultural.potager_id.is_(None),
        )
        .first()
    )
    # [US-376] Première correction d'une variété qui n'a rien : elle part des FENÊTRES de sa
    # culture (ce que le jardinier voyait) ; les durées continuent d'être héritées.
    modele = partage
    if modele is None and cle_variete:
        modele = itineraires_visibles(db, fiches, potager_id).get(cle)
    local = ItineraireCultural(
        variete=(variete or "").strip() if cle_variete else "",
        variete_normalisee=cle_variete,
        culture_id=partage.culture_id if partage is not None else fiches[0].id,
        nom=partage.nom if partage is not None else (nom_itineraire.strip() or ITINERAIRE_PAR_DEFAUT),
        nom_normalise=cle,
        potager_id=potager_id,
        source_id=origine,
    )
    db.add(local)
    db.flush()
    if modele is not None:
        fenetres = db.query(FenetreCulturale).filter(FenetreCulturale.itineraire_id == modele.id).all()
        durees = (
            db.query(DureeCulturale).filter(DureeCulturale.itineraire_id == modele.id).all()
            if modele is partage else []
        )
        for f in fenetres:
            db.add(FenetreCulturale(
                itineraire_id=local.id, zone_climatique=f.zone_climatique, phase=f.phase,
                mois_debut=f.mois_debut, mois_fin=f.mois_fin, potager_id=potager_id,
                source_id=f.source_id,
            ))
        for d in durees:
            db.add(DureeCulturale(
                itineraire_id=local.id, etape=d.etape, jours_min=d.jours_min,
                jours_max=d.jours_max, mention=d.mention, potager_id=potager_id,
                source_id=d.source_id,
            ))
        # [US-279 / CA2] La copie retient CE qu'elle a copié : c'est la seule
        # façon de dire plus tard « le référentiel a changé » plutôt que « vos
        # corrections diffèrent du référentiel ».
        local.empreinte_reference = _empreinte(fenetres, durees)
        db.flush()
    log.info(
        "[US-068] Calendrier personnalisé créé : '%s' / '%s' potager_id=%s (%s)",
        culture, local.nom, potager_id, "copie du partagé" if partage is not None else "vide",
    )
    return local


def _verifier_ecriture(db: Session, ctx: TenantContext, action: str) -> None:
    require_role(ctx, "editor", action)
    require_potager_non_archive(db, ctx, action)


def corriger_fenetre(
    db: Session,
    ctx: TenantContext,
    culture: str,
    phase: str,
    valeur,
    itineraire: str = ITINERAIRE_PAR_DEFAUT,
    variete: Optional[str] = None,
) -> tuple[str, str, str]:
    """
    [CA10, CA11] Corrige une fenêtre, pour la zone du potager et pour lui seul.

    La valeur est validée AVANT toute écriture : une saisie refusée ne touche à
    rien. « aucune » vide la fenêtre — dans le calendrier personnalisé, cela
    vaut « pas de fenêtre ici », sans retomber sur celle du partagé.

    Retourne (zone lue, affichage avant, affichage après).
    """
    phase = normaliser_phase(phase)
    bornes = parser_fenetre(valeur)
    _verifier_ecriture(db, ctx, "corriger le calendrier d'une culture")

    zone, _ = zone_du_potager(db, ctx.potager_id)
    avant = lire_calendrier(db, culture, ctx.potager_id, variete)
    if not avant.culture_connue:
        raise CultureInconnueError(culture)
    cle = normaliser_itineraire(itineraire)
    it_avant = next((it for it in avant.itineraires if normaliser_itineraire(it.nom) == cle and not it.implicite), None)
    fenetre_avant = it_avant.fenetre(phase) if it_avant is not None else None
    affichage_avant = fenetre_avant.affichage if fenetre_avant is not None else "aucune"

    local = _itineraire_personnalise(db, ctx.potager_id, culture, itineraire, variete)
    ligne = (
        db.query(FenetreCulturale)
        .filter(
            FenetreCulturale.itineraire_id == local.id,
            FenetreCulturale.zone_climatique == zone,
            FenetreCulturale.phase == phase,
        )
        .first()
    )
    if bornes is None:
        if ligne is not None:
            db.delete(ligne)
    else:
        origine = svc_sources.garantir_source(db, svc_sources.SOURCE_SAISIE_MANUELLE).id
        if ligne is None:
            ligne = FenetreCulturale(
                itineraire_id=local.id, zone_climatique=zone, phase=phase,
                potager_id=ctx.potager_id, mois_debut=bornes[0], mois_fin=bornes[1],
                source_id=origine,
            )
            db.add(ligne)
        else:
            ligne.mois_debut, ligne.mois_fin = bornes
            ligne.source_id = origine
    db.commit()

    affichage_apres = formater_fenetre(*bornes) if bornes else "aucune"
    log.info(
        "[US-068] Fenêtre corrigée : '%s' / '%s' %s zone=%s : %s → %s (potager_id=%s)",
        culture, local.nom, phase, zone, affichage_avant, affichage_apres, ctx.potager_id,
    )
    return zone, affichage_avant, affichage_apres


def corriger_duree(
    db: Session,
    ctx: TenantContext,
    culture: str,
    etape: str,
    valeur,
    itineraire: str = ITINERAIRE_PAR_DEFAUT,
    variete: Optional[str] = None,
) -> tuple[str, str]:
    """
    [CA3, CA4, CA10, CA11] Corrige une durée — commune à toutes les zones, mais
    propre au potager.

    [CA3] Le repiquage est refusé sur un itinéraire qui a des fenêtres et aucune
    en pépinière : une culture semée en place ne se repique pas. [US-177 / CA3]
    Même refus, sur la fenêtre de plantation, pour `plantation_recolte`.

    Retourne (affichage avant, affichage après).
    """
    etape = normaliser_etape(etape)
    valeurs = parser_duree(valeur)
    _verifier_ecriture(db, ctx, "corriger le calendrier d'une culture")

    avant = lire_calendrier(db, culture, ctx.potager_id, variete)
    if not avant.culture_connue:
        raise CultureInconnueError(culture)
    cle = normaliser_itineraire(itineraire)
    it_avant = next((it for it in avant.itineraires if normaliser_itineraire(it.nom) == cle and not it.implicite), None)
    duree_avant = it_avant.duree(etape) if it_avant is not None else None
    affichage_avant = duree_avant.affichage if duree_avant is not None else affichage_absent(etape)

    local = _itineraire_personnalise(db, ctx.potager_id, culture, itineraire, variete)
    if etape in (ETAPE_REPIQUAGE, ETAPE_PLANTATION_RECOLTE, ETAPE_SEMIS_GODET) and valeurs is not None:
        fenetres = db.query(FenetreCulturale).filter(FenetreCulturale.itineraire_id == local.id).all()
        # [US-177 / CA3] Même garde que le repiquage, sur l'autre phase : une
        # culture semée en place ne se plante pas, et un itinéraire SANS aucune
        # fenêtre ne préjuge de rien — le jardinier saisit ce qu'il connaît.
        # [US-213 / CA1] Le délai de godet suit la règle du repiquage : une
        # culture semée en place ne passe pas de la barquette au godet.
        phase_requise, message = {
            ETAPE_REPIQUAGE: (
                PHASE_SEMIS_PEPINIERE,
                "Cet itinéraire ne passe pas par la pépinière : il n'a pas de délai de "
                "repiquage. Renseignez d'abord une fenêtre de semis en pépinière."),
            ETAPE_SEMIS_GODET: (
                PHASE_SEMIS_PEPINIERE,
                "Cet itinéraire ne passe pas par la pépinière : il n'a pas de délai de "
                "repiquage en godet. Renseignez d'abord une fenêtre de semis en pépinière."),
            ETAPE_PLANTATION_RECOLTE: (
                PHASE_PLANTATION,
                "Cet itinéraire ne se plante pas : il n'a pas de délai entre la plantation "
                "et la récolte. Renseignez d'abord une fenêtre de plantation."),
        }[etape]
        if fenetres and not any(f.phase == phase_requise for f in fenetres):
            db.rollback()
            raise ValeurCalendrierInvalideError(message)

    ligne = (
        db.query(DureeCulturale)
        .filter(DureeCulturale.itineraire_id == local.id, DureeCulturale.etape == etape)
        .first()
    )
    if valeurs is None:
        if ligne is not None:
            db.delete(ligne)
    else:
        origine = svc_sources.garantir_source(db, svc_sources.SOURCE_SAISIE_MANUELLE).id
        if ligne is None:
            ligne = DureeCulturale(itineraire_id=local.id, etape=etape, potager_id=ctx.potager_id)
            db.add(ligne)
        ligne.jours_min, ligne.jours_max, ligne.mention = valeurs
        ligne.source_id = origine
    db.commit()

    affichage_apres = formater_duree(*valeurs) if valeurs else affichage_absent(etape)
    log.info(
        "[US-068] Durée corrigée : '%s' / '%s' %s : %s → %s (potager_id=%s)",
        culture, local.nom, etape, affichage_avant, affichage_apres, ctx.potager_id,
    )
    return affichage_avant, affichage_apres


# ═════════════════════════════════════════════════════════════════════════════
# [US-279] Remplacer un calendrier personnalisé par la version du référentiel
# ═════════════════════════════════════════════════════════════════════════════
# L'import n'écrit que du partagé (CA9) : une copie personnalisée ne reçoit
# donc plus aucune mise à jour. C'est le JARDINIER qui la tire, jamais l'import
# qui la pousse. Remplacer = supprimer la copie : la lecture retombe sur le
# partagé, et le potager suit de nouveau le référentiel jusqu'à sa prochaine
# correction (qui recopie la version courante). Jamais de fusion.

STATUT_ECART = "ecart"
STATUT_A_JOUR = "a_jour"
STATUT_SANS_COPIE = "sans_copie"
STATUT_CULTURE_INCONNUE = "culture_inconnue"


@dataclass(frozen=True)
class DifferenceCalendrier:
    """Une valeur qui diffère entre la copie et le référentiel, telle que lue."""
    libelle: str
    avant: str      # la copie du potager
    apres: str      # le référentiel


@dataclass(frozen=True)
class EcartReferentiel:
    """[CA1] Une copie personnalisée en retard sur le référentiel."""
    itineraire_id: int          # la COPIE du potager — jamais le partagé
    culture: str
    itineraire: str
    #: [CA3, CA4] Ce qui diffère pour la zone du potager et pour les durées.
    differences: list[DifferenceCalendrier]
    #: Des fenêtres d'autres zones diffèrent aussi : elles seront remplacées
    #: avec le reste (CA5), sans être détaillées.
    autres_zones: bool
    #: [US-376] Variété de la copie ; vide pour le calendrier de la culture.
    variete: str = ""


@dataclass(frozen=True)
class EtatMiseAJour:
    """[CA4] Réponse à « où en est le calendrier de cette culture ? »."""
    statut: str
    ecarts: list[EcartReferentiel] = field(default_factory=list)


def _empreinte(fenetres: Iterable[FenetreCulturale], durees: Iterable[DureeCulturale]) -> str:
    """
    [CA1] Empreinte des VALEURS d'un itinéraire — zone, phase et mois pour les
    fenêtres ; étape, jours et mention pour les durées. L'origine (`source_id`)
    n'y entre pas : une valeur réécrite à l'identique n'est pas une évolution.
    """
    lignes = sorted(
        [f"f|{f.zone_climatique}|{f.phase}|{f.mois_debut}|{f.mois_fin}" for f in fenetres]
        + [f"d|{d.etape}|{d.jours_min}|{d.jours_max}|{d.mention or ''}" for d in durees]
    )
    return hashlib.sha256("\n".join(lignes).encode("utf-8")).hexdigest()


def _lignes(db: Session, itineraire_id: int) -> tuple[list[FenetreCulturale], list[DureeCulturale]]:
    return (
        db.query(FenetreCulturale).filter(FenetreCulturale.itineraire_id == itineraire_id).all(),
        db.query(DureeCulturale).filter(DureeCulturale.itineraire_id == itineraire_id).all(),
    )


def _homologue_partage(db: Session, local: ItineraireCultural) -> Optional[ItineraireCultural]:
    """Itinéraire PARTAGÉ de même nom que la copie, pour la même culture."""
    fiche = db.query(CultureConfig).filter(CultureConfig.id == local.culture_id).first()
    ids = [f.id for f in fiches_visibles(db, fiche.nom, local.potager_id)] if fiche is not None else []
    if local.culture_id not in ids:
        ids.append(local.culture_id)
    return (
        db.query(ItineraireCultural)
        .filter(
            ItineraireCultural.culture_id.in_(ids),
            ItineraireCultural.nom_normalise == local.nom_normalise,
            ItineraireCultural.variete_normalisee == local.variete_normalisee,
            ItineraireCultural.potager_id.is_(None),
        )
        .order_by(ItineraireCultural.id)
        .first()
    )


def _differences(
    copie: tuple[list[FenetreCulturale], list[DureeCulturale]],
    reference: tuple[list[FenetreCulturale], list[DureeCulturale]],
    zone: str,
) -> tuple[list[DifferenceCalendrier], bool]:
    """[CA4] Avant/après pour la zone du potager et les durées ; et le fait que
    d'autres zones diffèrent aussi."""
    differences: list[DifferenceCalendrier] = []
    f_copie = {(f.zone_climatique, f.phase): (f.mois_debut, f.mois_fin) for f in copie[0]}
    f_ref = {(f.zone_climatique, f.phase): (f.mois_debut, f.mois_fin) for f in reference[0]}
    for phase in PHASES:
        avant, apres = f_copie.get((zone, phase)), f_ref.get((zone, phase))
        if avant != apres:
            differences.append(DifferenceCalendrier(
                libelle=LIBELLES_PHASES[phase],
                avant=formater_fenetre(*avant) if avant else "aucune",
                apres=formater_fenetre(*apres) if apres else "aucune",
            ))
    d_copie = {d.etape: (d.jours_min, d.jours_max, d.mention) for d in copie[1]}
    d_ref = {d.etape: (d.jours_min, d.jours_max, d.mention) for d in reference[1]}
    for etape in ETAPES:
        avant, apres = d_copie.get(etape), d_ref.get(etape)
        if avant != apres:
            differences.append(DifferenceCalendrier(
                libelle=LIBELLES_ETAPES[etape],
                avant=formater_duree(*avant) if avant else affichage_absent(etape),
                apres=formater_duree(*apres) if apres else affichage_absent(etape),
            ))
    cles = (set(f_copie) | set(f_ref)) - {(zone, p) for p in PHASES}
    autres_zones = any(f_copie.get(c) != f_ref.get(c) for c in cles)
    return differences, autres_zones


def _ecart(db: Session, local: ItineraireCultural, zone: str) -> Optional[EcartReferentiel]:
    """
    [CA1] L'écart d'UNE copie, ou None.

    Le référentiel a évolué si l'empreinte du partagé ne vaut plus celle que la
    copie a mémorisée. Sans empreinte (copie d'avant US-279), la copie est
    comparée valeur par valeur. Dans les deux cas, une copie identique au
    partagé n'a rien à remplacer.
    """
    partage = _homologue_partage(db, local)
    if partage is None:
        return None     # créée de zéro : rien à quoi se comparer
    copie, reference = _lignes(db, local.id), _lignes(db, partage.id)
    empreinte_ref = _empreinte(*reference)
    if local.empreinte_reference is not None and local.empreinte_reference == empreinte_ref:
        return None
    if _empreinte(*copie) == empreinte_ref:
        return None
    differences, autres_zones = _differences(copie, reference, zone)
    fiche = db.query(CultureConfig).filter(CultureConfig.id == local.culture_id).first()
    return EcartReferentiel(
        itineraire_id=local.id,
        culture=fiche.nom if fiche is not None else local.nom,
        itineraire=local.nom,
        differences=differences,
        autres_zones=autres_zones,
        variete=local.variete,
    )


def _copies_du_potager(db: Session, potager_id: int) -> list[ItineraireCultural]:
    return (
        db.query(ItineraireCultural)
        .filter(ItineraireCultural.potager_id == potager_id)
        .order_by(ItineraireCultural.id)
        .all()
    )


def ecarts_referentiel(db: Session, potager_id: Optional[int]) -> list[EcartReferentiel]:
    """
    [CA1, CA3] Copies personnalisées de CE potager en retard sur le référentiel
    — lecture seule. Une copie d'un autre potager n'est jamais lue (CA10).
    """
    if potager_id is None:
        return []
    zone, _ = zone_du_potager(db, potager_id)
    ecarts = [e for e in (_ecart(db, it, zone) for it in _copies_du_potager(db, potager_id)) if e]
    return sorted(ecarts, key=lambda e: (normaliser_culture(e.culture), _ordre_itineraire(normaliser_itineraire(e.itineraire))))


def etat_mise_a_jour(db: Session, potager_id: Optional[int], culture: str) -> EtatMiseAJour:
    """[CA4, CA8] Où en est le calendrier d'une culture pour ce potager, et pourquoi."""
    fiches = fiches_visibles(db, culture, potager_id)
    if not fiches:
        return EtatMiseAJour(STATUT_CULTURE_INCONNUE)
    ids = {f.id for f in fiches}
    copies = [it for it in _copies_du_potager(db, potager_id) if it.culture_id in ids] if potager_id else []
    if not copies:
        return EtatMiseAJour(STATUT_SANS_COPIE)
    zone, _ = zone_du_potager(db, potager_id)
    ecarts = [e for e in (_ecart(db, it, zone) for it in copies) if e]
    return EtatMiseAJour(STATUT_ECART if ecarts else STATUT_A_JOUR, ecarts)


def _copie_du_contexte(db: Session, ctx: TenantContext, itineraire_id: int) -> ItineraireCultural:
    """[CA10] La copie demandée, À CONDITION qu'elle soit celle du potager courant."""
    local = (
        db.query(ItineraireCultural)
        .filter(ItineraireCultural.id == itineraire_id, ItineraireCultural.potager_id == ctx.potager_id)
        .first()
    )
    if local is None or ctx.potager_id is None:
        raise ValeurCalendrierInvalideError(
            "Ce calendrier personnalisé n'existe plus pour votre potager."
        )
    return local


def remplacer_par_referentiel(
    db: Session, ctx: TenantContext, itineraire_ids: Iterable[int]
) -> list[EcartReferentiel]:
    """
    [CA5, CA6, CA11] Remplace des copies personnalisées par le référentiel :
    chacune est SUPPRIMÉE (fenêtres, durées, itinéraire), et la lecture retombe
    sur le partagé. Tout ou rien : une copie introuvable ou déjà à jour annule
    l'ensemble, rien n'est écrit.

    Retourne les écarts remplacés (pour la réponse au jardinier).
    """
    _verifier_ecriture(db, ctx, "remplacer le calendrier d'une culture")
    zone, _ = zone_du_potager(db, ctx.potager_id)
    remplaces: list[tuple[ItineraireCultural, EcartReferentiel]] = []
    for itineraire_id in dict.fromkeys(itineraire_ids):
        local = _copie_du_contexte(db, ctx, itineraire_id)
        ecart = _ecart(db, local, zone)
        if ecart is None:
            raise ValeurCalendrierInvalideError(
                f"Le calendrier « {local.nom} » suit déjà le référentiel : rien à remplacer."
            )
        remplaces.append((local, ecart))
    if not remplaces:
        return []
    try:
        for local, ecart in remplaces:
            nb_fenetres = db.query(FenetreCulturale).filter(FenetreCulturale.itineraire_id == local.id).delete()
            nb_durees = db.query(DureeCulturale).filter(DureeCulturale.itineraire_id == local.id).delete()
            db.delete(local)
            log.info(
                "[US-279] Calendrier personnalisé remplacé par le référentiel : '%s' / '%s' "
                "potager_id=%s (%d fenêtre(s), %d durée(s) supprimées)",
                ecart.culture, ecart.itineraire, ctx.potager_id, nb_fenetres, nb_durees,
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
    return [ecart for _, ecart in remplaces]


def garder_version_locale(db: Session, ctx: TenantContext, itineraire_id: int) -> EcartReferentiel:
    """
    [CA7] Le jardinier garde sa copie : elle mémorise l'empreinte ACTUELLE du
    référentiel, et ne sera reproposée qu'à sa prochaine évolution. Aucune
    valeur de la copie ne change.
    """
    _verifier_ecriture(db, ctx, "garder le calendrier d'une culture")
    local = _copie_du_contexte(db, ctx, itineraire_id)
    zone, _ = zone_du_potager(db, ctx.potager_id)
    ecart = _ecart(db, local, zone)
    partage = _homologue_partage(db, local)
    if ecart is None or partage is None:
        raise ValeurCalendrierInvalideError(
            f"Le calendrier « {local.nom} » n'a aucune mise à jour en attente."
        )
    local.empreinte_reference = _empreinte(*_lignes(db, partage.id))
    db.commit()
    log.info(
        "[US-279] Calendrier personnalisé gardé : '%s' / '%s' potager_id=%s",
        ecart.culture, ecart.itineraire, ctx.potager_id,
    )
    return ecart


# ═════════════════════════════════════════════════════════════════════════════
# Écriture du PARTAGÉ — réservée à l'import du référentiel (CA9)
# ═════════════════════════════════════════════════════════════════════════════
def itineraire_partage(
    db: Session, fiche: CultureConfig, nom: str, source_id: Optional[int], variete: Optional[str] = None
) -> tuple[ItineraireCultural, bool]:
    """Itinéraire PARTAGÉ d'une fiche, créé s'il manque. Retourne (itinéraire, créé)."""
    cle = normaliser_itineraire(nom)
    cle_variete = normaliser_variete(variete)
    existant = (
        db.query(ItineraireCultural)
        .filter(
            ItineraireCultural.culture_id == fiche.id,
            ItineraireCultural.nom_normalise == cle,
            ItineraireCultural.variete_normalisee == cle_variete,
            ItineraireCultural.potager_id.is_(None),
        )
        .first()
    )
    if existant is not None:
        return existant, False
    itineraire = ItineraireCultural(
        culture_id=fiche.id, nom=(nom or ITINERAIRE_PAR_DEFAUT).strip(),
        nom_normalise=cle, potager_id=None, source_id=source_id,
        variete=(variete or "").strip() if cle_variete else "", variete_normalisee=cle_variete,
    )
    db.add(itineraire)
    db.flush()
    return itineraire, True


def mediane_arrondie(valeurs: list[int]) -> int:
    """Médiane arrondie à l'entier — utilitaire d'agrégation des adaptateurs."""
    return int(round(statistics.median(valeurs)))
