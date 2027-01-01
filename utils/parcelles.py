"""
utils/parcelles.py — Gestion des parcelles du potager
-------------------------------------------------------
[US_Plan_occupation_parcelles]

Fonctions :
- normalize_parcelle_name  : forme canonique (CA11)
- levenshtein_distance     : distance pure Python (CA12)
- find_doublon             : détection doublons exact / proche (CA10, CA12)
- create_parcelle          : création avec vérification doublon (CA13)
- get_all_parcelles        : liste triée par ordre (CA4)
- calcul_occupation_parcelles : structure d'occupation par parcelle (CA1-CA7)
"""
from __future__ import annotations

import logging
import re
from datetime import date as _date, datetime
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session
from sqlalchemy import func
from unidecode import unidecode

from database.models import Evenement, Parcelle
from utils import reste_pieds as _reste
from utils.stock import (
    calcul_stock_cultures, get_type_organe, _cutoff_dt, _cond_semis_pleine_terre,
    _norm_variete, LABEL_VARIETE_NON_PRECISEE,
)

log = logging.getLogger("potager")


# ──────────────────────────────────────────────────────────────────────────────
# [US_Plan_occupation_parcelles / CA11] Normalisation du nom de parcelle
# ──────────────────────────────────────────────────────────────────────────────

def normalize_parcelle_name(nom: str) -> str:
    """
    [CA11] Normalise un nom de parcelle : strip + lower + suppression accents
    + suppression tirets et espaces.

    Exemples :
      "Nord"    → "nord"
      "Côté Est" → "cotéest" → "coteest"
      "nord-est"→ "nordest"
    """
    s = nom.strip().lower()
    s = unidecode(s)               # suppression accents
    s = re.sub(r"[\s\-]+", "", s)  # suppression tirets et espaces
    return s


# ──────────────────────────────────────────────────────────────────────────────
# [US_Plan_occupation_parcelles / CA12] Distance de Levenshtein (pure Python)
# ──────────────────────────────────────────────────────────────────────────────

def levenshtein_distance(a: str, b: str) -> int:
    """
    [CA12] Calcule la distance de Levenshtein entre deux chaînes.
    Implémentation pure Python — pas de dépendance externe.
    """
    if a == b:
        return 0
    len_a, len_b = len(a), len(b)
    if len_a == 0:
        return len_b
    if len_b == 0:
        return len_a

    # Optimisation : n'utiliser que deux lignes
    prev = list(range(len_b + 1))
    curr = [0] * (len_b + 1)

    for i in range(1, len_a + 1):
        curr[0] = i
        for j in range(1, len_b + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            curr[j] = min(
                prev[j] + 1,        # suppression
                curr[j - 1] + 1,    # insertion
                prev[j - 1] + cost, # substitution
            )
        prev, curr = curr, [0] * (len_b + 1)

    return prev[len_b]


# ──────────────────────────────────────────────────────────────────────────────
# [US_Plan_occupation_parcelles / CA10, CA12] Détection doublons
# ──────────────────────────────────────────────────────────────────────────────

def find_doublon(
    db: Session, nom_normalise: str, potager_id: Optional[int] = None
) -> Tuple[Optional[Parcelle], Optional[Parcelle]]:
    """
    [CA10, CA12] Recherche un doublon exact ou une variante proche (Levenshtein ≤ 2).
    [US-042] potager_id=None (défaut) = comportement historique non scopé, réservé
    aux tests unitaires directs de utils/. Les appelants applicatifs passent toujours
    potager_id=ctx.potager_id.

    Retourne (exact_match, proche_match) :
    - exact_match  : Parcelle dont nom_normalise == nom_normalise fourni
    - proche_match : Parcelle dont la distance Levenshtein ≤ 2 (si pas d'exact)
    """
    # Doublon exact
    _q_exact = db.query(Parcelle).filter(Parcelle.nom_normalise == nom_normalise)
    if potager_id is not None:
        _q_exact = _q_exact.filter(Parcelle.potager_id == potager_id)
    exact = _q_exact.first()
    if exact:
        return exact, None

    # Variante proche (Levenshtein ≤ 2)
    _q_toutes = db.query(Parcelle).filter(Parcelle.actif.is_(True))
    if potager_id is not None:
        _q_toutes = _q_toutes.filter(Parcelle.potager_id == potager_id)
    toutes = _q_toutes.all()
    for p in toutes:
        if levenshtein_distance(nom_normalise, p.nom_normalise) <= 2:
            return None, p

    return None, None


# ──────────────────────────────────────────────────────────────────────────────
# [US_Plan_occupation_parcelles / CA13] Création d'une parcelle
# ──────────────────────────────────────────────────────────────────────────────

def resolve_parcelle(
    db: Session, nom: str, potager_id: Optional[int] = None, inclure_inactives: bool = False,
) -> Optional[Parcelle]:
    """
    Résout un nom de parcelle libre (issu du LLM) vers l'objet Parcelle en base.

    Stratégie :
    1. Correspondance exacte sur nom_normalise → retourne immédiatement
    2. Correspondance proche (Levenshtein ≤ 2) → retourne la variante (log warning)
    3. Aucune correspondance → retourne None

    Args:
        db  : session SQLAlchemy
        nom : nom brut extrait par le LLM (ex : "Ouest", "NORD", "cote est")
        potager_id : [US-042] tenant courant — None (défaut) = non scopé (tests directs).

    Returns:
        Parcelle correspondante ou None
    """
    if not nom or not nom.strip():
        return None
    nom_normalise = normalize_parcelle_name(nom)
    exact, proche = find_doublon(db, nom_normalise, potager_id=potager_id)
    # [US-332 / CA4] Une parcelle inactive n'est pas un choix pour un nouveau geste : seul un appelant qui
    # la gère elle-même (renommer, retirer) la demande par `inclure_inactives`.
    if exact and (exact.actif or inclure_inactives):
        return exact
    if proche:
        log.warning(
            f"[resolve_parcelle] Correspondance approchée : "
            f"{nom!r} → {proche.nom!r} (distance Levenshtein ≤ 2)"
        )
        return proche

    # Correspondance par sous-chaîne : "planchecentrale" contient "centrale"
    # Couvre les cas où l'utilisateur préfixe le nom ("planche-centrale" → "CENTRALE")
    _q_pa = db.query(Parcelle).filter(Parcelle.actif == True)
    if potager_id is not None:
        _q_pa = _q_pa.filter(Parcelle.potager_id == potager_id)
    parcelles_actives = _q_pa.all()
    candidats = [
        p for p in parcelles_actives
        if p.nom_normalise and (p.nom_normalise in nom_normalise or nom_normalise in p.nom_normalise)
    ]
    if not candidats:
        return None
    if len(candidats) > 1:
        # Ambiguïté : plusieurs parcelles matchent par sous-chaîne (ex: "est" dans
        # "planche-est" et "planche-nord-est"). Retenir la correspondance la plus
        # proche en longueur (la plus spécifique) plutôt que l'ordre SQL arbitraire,
        # et tracer les alternatives écartées pour pouvoir diagnostiquer un mauvais choix.
        candidats.sort(key=lambda p: abs(len(p.nom_normalise) - len(nom_normalise)))
        log.warning(
            f"[resolve_parcelle] Correspondance sous-chaîne AMBIGUË pour {nom!r} : "
            f"candidats={[c.nom for c in candidats]} → retenu {candidats[0].nom!r}"
        )
        return candidats[0]

    log.warning(
        f"[resolve_parcelle] Correspondance sous-chaîne : "
        f"{nom!r} → {candidats[0].nom!r}"
    )
    return candidats[0]


def create_parcelle(
    db: Session,
    nom: str,
    exposition: Optional[str] = None,
    superficie_m2: Optional[float] = None,
    potager_id: Optional[int] = None,
    est_pepiniere: bool = False,
    type_sol: Optional[str] = None,
) -> Parcelle:
    """
    [CA13] Crée une nouvelle parcelle avec nom_normalise calculé.
    ordre = nombre de parcelles existantes + 1.
    Lève ValueError si un doublon exact existe déjà.
    [US-042] potager_id=None (défaut) = comportement historique non scopé (tests
    directs) ; les appelants applicatifs passent toujours potager_id=ctx.potager_id
    et la parcelle créée est rattachée à ce potager.
    [US-058] est_pepiniere/type_sol : renseignables dès la création (jusqu'ici
    réservés à update_parcelle) — utilisés par l'assistant de premier potager.
    """
    nom_normalise = normalize_parcelle_name(nom)
    exact, _ = find_doublon(db, nom_normalise, potager_id=potager_id)
    if exact and exact.actif:
        raise ValueError(f"La parcelle « {exact.nom.upper()} » existe déjà.")
    if exact:
        # [US-172] Une parcelle SUPPRIMÉE porte toujours son nom en base : la
        # suppression d'US-009 est logique (`actif=False`), pour que les gestes
        # passés gardent une trace de l'endroit où ils ont eu lieu. Mais
        # `find_doublon` la retrouvait comme doublon exact — il ne filtre pas
        # `actif`, et c'est voulu, c'est lui qui garantit l'unicité du nom —, de
        # sorte que la recréer était refusée pendant que `/plan` et
        # `/parcelle lister`, qui filtrent `actif`, ne la montraient plus.
        # La planche devenait invisible ET incréable, sans aucun message
        # expliquant pourquoi.
        #
        # Recréer une parcelle du même nom la remet donc en service. Les gestes
        # qu'elle portait ne reviennent pas : ils ont été délibérément détachés
        # à la suppression (US-009 / CA3), et les faire réapparaître ici serait
        # une surprise bien pire que leur absence.
        exact.actif = True
        exact.nom = nom  # le nom tel qu'il vient d'être dicté, casse comprise
        if exposition is not None:
            exact.exposition = exposition
        if superficie_m2 is not None:
            exact.superficie_m2 = superficie_m2
        if est_pepiniere:
            exact.est_pepiniere = True
        if type_sol is not None:
            exact.type_sol = type_sol
        db.commit()
        db.refresh(exact)
        log.info(
            f"[US-172] Parcelle remise en service : {nom!r} "
            f"(elle avait été supprimée, ses gestes restent « non localisés »)"
        )
        return exact

    _q_nb = db.query(Parcelle)
    if potager_id is not None:
        _q_nb = _q_nb.filter(Parcelle.potager_id == potager_id)
    nb_existantes = _q_nb.count()
    parcelle_kwargs = dict(
        nom=nom,
        nom_normalise=nom_normalise,
        exposition=exposition,
        superficie_m2=superficie_m2,
        ordre=nb_existantes + 1,
        actif=True,
        est_pepiniere=est_pepiniere,
        type_sol=type_sol,
    )
    # [US-042] potager_id omis si None : laisse le default=1 de la colonne
    # (database/models.py) s'appliquer, plutôt que d'écraser explicitement avec None.
    if potager_id is not None:
        parcelle_kwargs["potager_id"] = potager_id
    parcelle = Parcelle(**parcelle_kwargs)
    db.add(parcelle)
    db.commit()
    db.refresh(parcelle)
    log.info(f"[US_Plan_occupation_parcelles] Parcelle créée : {nom!r} (ordre={parcelle.ordre})")
    return parcelle


# ──────────────────────────────────────────────────────────────────────────────
# [US_Plan_occupation_parcelles] Mise à jour des métadonnées d'une parcelle
# ──────────────────────────────────────────────────────────────────────────────

_CHAMPS_MODIFIER = {
    "exposition", "superficie", "ordre", "pepiniere", "abri", "paillage",
    "rangs", "longueur",
    # [US-230 / CA2] Les deux champs que la fiche web sait corriger et
    # qu'aucune fonction ne couvrait encore. Ils rejoignent le point d'écriture
    # existant plutôt que de vivre dans un handler : les bornes du domaine
    # n'ont qu'un seul endroit où se tenir.
    "type_sol", "actif",
    # [US-239 / CA1] L'ensoleillement, distinct de l'orientation (`exposition`).
    "ensoleillement",
}

#: [US-239 / CA1 bis] Ce que chaque valeur d'ensoleillement VEUT DIRE, en heures
#: de soleil direct par jour. Dite partout où l'on choisit (PWA, bot, /help,
#: corpus) : c'est ce que reçoit la parcelle qu'on déclare, pas où elle regarde.
DEFINITIONS_ENSOLEILLEMENT: dict[str, str] = {
    "plein soleil": "6 h et plus de soleil direct",
    "mi-ombre": "3 à 6 h",
    "ombre": "moins de 3 h",
}


def liste_ensoleillements() -> str:
    """[US-239 / CA1 bis] « plein soleil (6 h et plus de soleil direct), mi-ombre
    (3 à 6 h), ombre (moins de 3 h) » — la liste dite au refus et dans l'aide."""
    return ", ".join(f"{v} ({d})" for v, d in DEFINITIONS_ENSOLEILLEMENT.items())


def normaliser_ensoleillement(valeur: str) -> str:
    """[US-239 / CA1] Ramène « Plein Soleil », « mi ombre » … au vocabulaire
    d'US-161 — le MÊME que l'exposition des cultures, mêmes règles de
    normalisation (casse, accents, tirets). `None` ne passe pas par ici : il veut
    dire « non renseigné » (CA2).

    Lève ValueError, en listant les valeurs admises et leur définition. Une
    orientation (« sud ») est refusée : elle n'est pas un ensoleillement.
    """
    from app.services import attributs_culture as svc_attributs  # import tardif : évite un cycle

    try:
        canonique = svc_attributs.normaliser_valeur("exposition", valeur)
    except svc_attributs.ValeurHorsVocabulaireError:
        canonique = None
    if canonique is None:
        raise ValueError(
            f"« {str(valeur or '').strip()} » n'est pas un ensoleillement. "
            f"Valeurs possibles : {liste_ensoleillements()}."
        )
    return canonique

#: [US-197 / CA1, CA2] Le nombre de rangs DÉCLARÉS d'une planche. Bornes du
#: domaine, doublées du CHECK `ck_parcelles_nb_rangs` (migration_v52) : la base
#: les garantit, ce point d'écriture les explique au jardinier.
NB_RANGS_MIN, NB_RANGS_MAX = 1, 99
#: Ce qui remet le nombre de rangs à « non renseigné » — distinct de « zéro rang »,
#: qui n'existe pas : une planche sans rangs déclarés n'est pas une planche pleine.
_RANGS_AUCUN: frozenset[str] = frozenset({"aucun", "aucune", "non renseigne", "non", "vide", ""})

#: [US-181 / CA1] Vocabulaire fermé de l'abri, validé ICI au point d'écriture (pas de
#: CHECK SQL). « aucun » = déclaré sans abri ; NULL en base = jamais renseigné.
ABRI_AUCUN = "aucun"
ABRIS: tuple[str, ...] = (ABRI_AUCUN, "voile", "chassis", "tunnel", "serre")
_ALIAS_ABRI: dict[str, str] = {"sans": ABRI_AUCUN, "non": ABRI_AUCUN, "sans abri": ABRI_AUCUN}
LIBELLES_ABRI: dict[str, str] = {
    ABRI_AUCUN: "aucun", "voile": "voile", "chassis": "châssis",
    "tunnel": "tunnel", "serre": "serre",
}


def normaliser_abri(valeur: str) -> str:
    """[US-181 / CA1] Ramène « Châssis », « sans » … au vocabulaire fermé.
    Lève ValueError si la valeur en est hors."""
    cle = unidecode(str(valeur or "")).strip().lower()
    cle = _ALIAS_ABRI.get(cle, cle)
    if cle not in ABRIS:
        raise ValueError(
            "abri doit être : aucun, voile, châssis, tunnel ou serre"
        )
    return cle


#: [US-230 / CA2] Vocabulaire fermé du type de sol, validé ICI au point
#: d'écriture — même principe que l'abri (US-181), sans CHECK SQL et sans
#: migration : la colonne `parcelles.type_sol` existe depuis migration_v28 et
#: ne change pas. Les libellés stockés gardent leur capitale, comme les valeurs
#: déjà écrites par US-058 (« Argileux », « Limoneux »).
TYPES_SOL: dict[str, str] = {
    "argileux": "Argileux",
    "limoneux": "Limoneux",
    "sableux": "Sableux",
    "humifere": "Humifère",
    "calcaire": "Calcaire",
}
#: Ce qu'un jardinier dit pour la même chose.
_ALIAS_TYPE_SOL: dict[str, str] = {
    "argile": "argileux", "limon": "limoneux", "sable": "sableux",
    "sablonneux": "sableux", "humus": "humifere", "humifere": "humifere",
}


def normaliser_type_sol(valeur: str) -> str:
    """[US-230 / CA2] Ramène « argile », « Sablonneux » … au vocabulaire fermé.

    Lève ValueError si la valeur en est hors. `None` ne passe pas par ici : il
    veut dire « non renseigné » et remet la colonne à `NULL` (CA6), ce que
    `update_parcelle` traite avant d'appeler cette fonction.
    """
    cle = unidecode(str(valeur or "")).strip().lower()
    cle = _ALIAS_TYPE_SOL.get(cle, cle)
    if cle not in TYPES_SOL:
        raise ValueError(
            "type de sol doit être : "
            + ", ".join(TYPES_SOL[c].lower() for c in TYPES_SOL)
        )
    return TYPES_SOL[cle]


def _nb_rangs(valeur: str) -> Optional[int]:
    """[US-197 / CA1, CA2] Lit un nombre de rangs déclaré, ou None pour « non renseigné ».

    Refuse tout ce qui n'est pas un entier de 1 à 99 — « 0 rang » compris, qui
    dirait « cette planche n'a aucune place » là où le jardinier voulait dire
    « je ne l'ai pas mesurée » (`rangs=aucun`). La valeur précédente est
    conservée : la ValueError remonte avant toute affectation.
    """
    brut = unidecode(str(valeur or "")).strip().lower()
    if brut in _RANGS_AUCUN:
        return None
    try:
        nombre = int(brut)
    except (ValueError, TypeError):
        raise ValueError(
            f"rangs doit être un entier de {NB_RANGS_MIN} à {NB_RANGS_MAX} "
            f"(ex : rangs=5), ou « rangs=aucun » pour ne plus le renseigner"
        )
    if not NB_RANGS_MIN <= nombre <= NB_RANGS_MAX:
        raise ValueError(
            f"un nombre de rangs va de {NB_RANGS_MIN} à {NB_RANGS_MAX} "
            f"(ex : rangs=5), ou « rangs=aucun » pour ne plus le renseigner"
        )
    return nombre


#: [US-225 / CA1] La longueur UTILE d'une planche, celle où l'on plante — allées
#: et bordures exclues. Bornes du domaine, doublées du CHECK
#: `ck_parcelles_longueur_m` (migration_v53) : la base les garantit, ce point
#: d'écriture les explique au jardinier.
LONGUEUR_MIN, LONGUEUR_MAX = 0.5, 200.0
#: Ce qui remet la longueur à « non renseignée » — distinct de « zéro mètre »,
#: qui n'existe pas : une planche non mesurée n'est pas une planche sans place.
_LONGUEUR_AUCUNE: frozenset[str] = frozenset(
    {"aucun", "aucune", "non renseigne", "non renseignee", "non", "vide", ""}
)
#: L'unité dictée ne doit pas faire échouer la saisie : « longueur=12m » et
#: « longueur=12 mètres » disent la même chose que « longueur=12 ».
_UNITE_LONGUEUR = re.compile(r"\s*(?:metres?|m)\s*$")

#: [US-225 / CA7] En deçà, la largeur déduite n'est plus une planche : c'est le
#: signe que la longueur ou la superficie est fausse. Non bloquant — la valeur
#: dite par le jardinier est enregistrée telle quelle, et c'est l'écran qui le
#: dit (RT2). On ne corrige jamais une donnée à sa place.
LARGEUR_MIN_PLAUSIBLE = 0.2


def format_longueur(valeur: Optional[float]) -> str:
    """[US-225 / CA5] « 12 m », « 12,5 m », ou « non renseignée ».

    Une décimale au plus, et jamais un « .0 » inutile : le jardinier a dit
    « douze mètres », il doit relire douze mètres.
    """
    if valeur is None:
        return "non renseignée"
    arrondie = round(float(valeur), 1)
    if arrondie == int(arrondie):
        return f"{int(arrondie)} m"
    return f"{arrondie:.1f} m".replace(".", ",")


def format_largeur(valeur: Optional[float]) -> str:
    """[US-225 / CA7] « 5 cm », « 75 cm », « 1,2 m » — l'unité qui se lit.

    Une largeur incohérente se compte en centimètres : écrire « 0,05 m de
    large » laisserait passer le zéro qui fait toute l'anomalie.
    """
    if valeur is None:
        return "non déduite"
    if valeur < 0.01:
        return "moins de 1 cm"
    if valeur < 1:
        return f"{valeur * 100:.0f} cm"
    return f"{round(valeur, 2):g} m".replace(".", ",")


def largeur_deduite(
    superficie_m2: Optional[float], longueur_m: Optional[float]
) -> Tuple[Optional[float], bool]:
    """[US-225 / CA6, CA7] Largeur DÉDUITE d'une parcelle et sa cohérence.

    La largeur ne se déclare pas et ne se stocke pas : elle vaut
    `superficie_m2 ÷ longueur_m`, arrondie à 2 décimales, et ne sert que de
    repère d'affichage. Elle est `None` dès que l'une des deux valeurs manque —
    jamais supposée, jamais moyennée.

    Retourne `(largeur, incoherente)`. `incoherente` signale une largeur trop
    faible pour être une planche (CA7) : la valeur reste rendue telle quelle,
    c'est l'écran qui le dira.
    """
    if not superficie_m2 or not longueur_m:
        return None, False
    largeur = round(float(superficie_m2) / float(longueur_m), 2)
    return largeur, largeur < LARGEUR_MIN_PLAUSIBLE


def _longueur_m(valeur: str) -> Optional[float]:
    """[US-225 / CA1, CA2] Lit une longueur déclarée, ou None pour « non renseignée ».

    Accepte « 12 », « 12.5 », « 12,5 » et l'unité dictée (« 12 m », « 12 mètres »).
    Refuse tout le reste — « 0 m » compris, qui dirait « cette planche n'a aucune
    place » là où le jardinier voulait dire « je ne l'ai pas mesurée »
    (`longueur=aucune`). La valeur précédente est conservée : la ValueError
    remonte avant toute affectation.
    """
    brut = unidecode(str(valeur or "")).strip().lower()
    if brut in _LONGUEUR_AUCUNE:
        return None
    brut = _UNITE_LONGUEUR.sub("", brut).replace(",", ".").strip()
    attendu = (
        f"une longueur va de {LONGUEUR_MIN} à {LONGUEUR_MAX:.0f} mètres "
        f"(ex : longueur=12 ou longueur=12,5), ou « longueur=aucune » pour ne "
        f"plus la renseigner"
    )
    try:
        nombre = round(float(brut), 1)
    except (ValueError, TypeError):
        raise ValueError(attendu)
    if not LONGUEUR_MIN <= nombre <= LONGUEUR_MAX:
        raise ValueError(attendu)
    return nombre


#: [US-208 / CA1] Les deux types d'une pépinière. « chaude » veut dire chauffée
#: ou à l'intérieur — pas « exposée au soleil » : une serre non chauffée plein
#: sud reste froide la nuit. Doublé du CHECK `ck_parcelles_type_pepiniere`.
TYPES_PEPINIERE: tuple[str, ...] = ("chaude", "froide")
_ALIAS_TYPE_PEPINIERE: dict[str, str] = {
    "chauffee": "chaude", "chauffe": "chaude", "chaud": "chaude",
    "non chauffee": "froide", "froid": "froide",
}


def libelle_pepiniere(est_pepiniere: bool, type_pepiniere: Optional[str]) -> Optional[str]:
    """[US-208 / CA4] « pépinière chaude », « pépinière froide »,
    « pépinière (type non renseigné) » — ou None hors pépinière. Le type absent
    est écrit, jamais supposé (RT2)."""
    if not est_pepiniere:
        return None
    if type_pepiniere in TYPES_PEPINIERE:
        return f"pépinière {type_pepiniere}"
    return "pépinière (type non renseigné)"


def _pepiniere(valeur: str) -> Tuple[bool, Optional[str], bool]:
    """[US-208 / CA2] Lit la valeur de `pepiniere=` : `(est_pepiniere, type, garder_type)`.

    - « chaude » / « froide » (et alias « chauffée ») → pépinière typée ;
    - « oui » → pépinière SANS type (comportement d'avant US-208) ;
    - « non » / « false » → plus pépinière, type retiré ;
    - « true » (forme machine de la fiche web, US-230) → pépinière, type
      conservé : la fiche ne sait pas dire le type et ne doit pas l'effacer.
    """
    v = unidecode(str(valeur or "")).strip().lower()
    v = _ALIAS_TYPE_PEPINIERE.get(v, v)
    if v in TYPES_PEPINIERE:
        return True, v, False
    if v == "true":
        return True, None, True
    if v in ("oui", "1"):
        return True, None, False
    if v in ("false", "non", "0"):
        return False, None, False
    raise ValueError("pepiniere doit être : chaude, froide, oui ou non")


def _booleen(valeur: str, champ: str) -> bool:
    """oui/non/true/false → bool ; ValueError sinon."""
    v = unidecode(str(valeur or "")).strip().lower()
    if v in ("true", "oui", "1"):
        return True
    if v in ("false", "non", "0"):
        return False
    raise ValueError(f"{champ} doit être true ou false")


class ChampInvalide(ValueError):
    """[US-230 / E5] Un refus du domaine qui sait QUEL champ il refuse.

    Le message reste celui du domaine, mot pour mot — c'est celui que le
    compagnon donne (CA11). Ce qui s'y ajoute, c'est le nom du champ, pour que
    l'écran puisse poser le message **sous le champ fautif** plutôt qu'en haut
    de la carte, et y laisser les autres modifications intactes.
    """

    def __init__(self, champ: str, message: str) -> None:
        super().__init__(message)
        self.champ = champ


def valider_champs(**kwargs) -> None:
    """[US-230 / CA2, CA5, CA13] Rejoue les contrôles d'`update_parcelle` SANS
    écrire, pour que rien ne soit écrit à moitié quand plusieurs champs partent
    ensemble.

    C'est le **même** code de validation, appelé sur les mêmes valeurs : un
    refus porte donc mot pour mot le message que le compagnon aurait donné
    (CA11). Lève ValueError au premier champ fautif, en le nommant.
    """
    inconnus = set(kwargs) - _CHAMPS_MODIFIER
    if inconnus:
        raise ValueError(f"Paramètre(s) inconnu(s) : {', '.join(sorted(inconnus))}")
    controles = [
        ("rangs", _nb_rangs), ("longueur", _longueur_m),
        ("abri", normaliser_abri), ("type_sol", normaliser_type_sol),
        ("ensoleillement", normaliser_ensoleillement),
        ("paillage", lambda v: _booleen(v, "paillage")),
        ("pepiniere", _pepiniere),
        ("actif", lambda v: _booleen(v, "actif")),
        ("superficie", float),
    ]
    for champ, parseur in controles:
        if kwargs.get(champ) is None:
            continue
        try:
            parseur(kwargs[champ])
        except (ValueError, TypeError) as e:
            message = (
                "superficie doit être un nombre décimal (ex : 8.5)"
                if champ == "superficie" and not isinstance(e, ChampInvalide)
                else str(e)
            )
            raise ChampInvalide(champ, message) from None


def update_parcelle(
    db: Session, nom: str, potager_id: Optional[int] = None, **kwargs
) -> Tuple[Parcelle, List[str]]:
    """
    Met à jour les métadonnées d'une parcelle existante.

    Paramètres acceptés via kwargs : exposition, superficie (float m²), ordre (int),
    rangs ([US-197] entier 1-99 ou "aucun" pour revenir à « non renseigné »),
    longueur ([US-225] décimale 0,5-200 m ou "aucune" — base de calcul des
    places de TOUS les rangs de la planche ; la largeur, elle, ne se déclare
    pas : elle se déduit, voir `largeur_deduite`),
    pepiniere ([US-208] chaude/froide/oui/non, voir `_pepiniere` — [migration_v15] exclut la parcelle du calcul
    "semis pleine terre", voir utils.stock._cond_semis_pleine_terre),
    type_sol ([US-230] vocabulaire fermé, voir `normaliser_type_sol`),
    actif ([US-230 / CA2] bool "true"/"false" — [US-332] passer à false rend la parcelle inactive :
    elle reste sur le plan, grisée, et garde ses gestes).

    [US-230 / CA6] Une valeur `None` (et non une chaîne) remet à `NULL` les
    champs qui acceptent « non renseigné » : exposition, superficie, abri,
    paillage, type_sol, rangs, longueur. Ce n'est ni une chaîne vide, ni un
    `false` : le silence ne devient jamais une déclaration.
    Lève ValueError  si un paramètre est inconnu ou mal typé.
    Lève LookupError si la parcelle est introuvable.

    Retourne (parcelle_mise_a_jour, liste_des_modifs_texte).
    """
    inconnus = set(kwargs) - _CHAMPS_MODIFIER
    if inconnus:
        raise ValueError(
            f"Paramètre(s) inconnu(s) : {', '.join(sorted(inconnus))}. "
            f"Acceptés : exposition, superficie, ordre, pepiniere, abri, "
            f"paillage, rangs, longueur, type_sol, ensoleillement, actif"
        )

    nom_normalise = normalize_parcelle_name(nom)
    _q_parcelle = db.query(Parcelle).filter(Parcelle.nom_normalise == nom_normalise)
    if potager_id is not None:
        _q_parcelle = _q_parcelle.filter(Parcelle.potager_id == potager_id)
    parcelle = _q_parcelle.first()
    if parcelle is None:
        raise LookupError(nom)

    modifs: List[str] = []
    if "exposition" in kwargs:
        parcelle.exposition = kwargs["exposition"]
        modifs.append(
            f"Exposition : {kwargs['exposition']}"
            if kwargs["exposition"] is not None else "Exposition : non renseignée"
        )
    if "superficie" in kwargs:
        # [US-230 / CA6] `None` veut dire « non renseigné » et remet la colonne
        # à NULL — ce qui n'est ni zéro mètre carré, ni une chaîne vide.
        if kwargs["superficie"] is None:
            parcelle.superficie_m2 = None
            modifs.append("Superficie : non renseignée")
        else:
            try:
                val = float(kwargs["superficie"])
            except (ValueError, TypeError):
                raise ValueError("superficie doit être un nombre décimal (ex : 8.5)")
            parcelle.superficie_m2 = val
            modifs.append(f"Superficie : {val} m²")
    if "ordre" in kwargs:
        try:
            val_ord = int(kwargs["ordre"])
        except (ValueError, TypeError):
            raise ValueError("ordre doit être un entier (ex : 1)")
        parcelle.ordre = val_ord
        modifs.append(f"Ordre : {val_ord}")
    if "pepiniere" in kwargs:
        # [US-208 / CA1, CA2] Le type suit le statut : « non » retire les deux,
        # et aucun type ne survit hors pépinière (CHECK en base).
        est, type_p, garder = _pepiniere(kwargs["pepiniere"])
        if garder and parcelle.est_pepiniere:
            type_p = parcelle.type_pepiniere
        parcelle.est_pepiniere = est
        parcelle.type_pepiniere = type_p
        modifs.append(
            f"Pépinière : {libelle_pepiniere(est, type_p)}" if est else "Pépinière : non"
        )
    if "abri" in kwargs:
        # [US-230 / CA6, US-181] Trois états distincts, jamais confondus :
        # « serre », « aucun » (= le jardinier déclare le plein air) et NULL
        # (= la question n'a jamais été posée). `None` est le seul chemin vers
        # le troisième — une chaîne vide reste refusée par le vocabulaire.
        if kwargs["abri"] is None:
            parcelle.abri = None
            modifs.append("Abri : non renseigné")
        else:
            parcelle.abri = normaliser_abri(kwargs["abri"])
            modifs.append(f"Abri : {LIBELLES_ABRI[parcelle.abri]}")
    if "paillage" in kwargs:
        if kwargs["paillage"] is None:
            parcelle.paillage = None
            modifs.append("Paillage : non renseigné")
        else:
            parcelle.paillage = _booleen(kwargs["paillage"], "paillage")
            modifs.append(f"Paillage : {'oui' if parcelle.paillage else 'non'}")
    if "type_sol" in kwargs:
        if kwargs["type_sol"] is None:
            parcelle.type_sol = None
            modifs.append("Type de sol : non renseigné")
        else:
            parcelle.type_sol = normaliser_type_sol(kwargs["type_sol"])
            modifs.append(f"Type de sol : {parcelle.type_sol.lower()}")
    if "ensoleillement" in kwargs:
        # [US-239 / CA1, CA2] N'écrit que l'ensoleillement : l'orientation
        # (`exposition`) n'est ni lue ni convertie ici.
        if kwargs["ensoleillement"] is None:
            parcelle.ensoleillement = None
            modifs.append("Ensoleillement : non renseigné")
        else:
            parcelle.ensoleillement = normaliser_ensoleillement(kwargs["ensoleillement"])
            modifs.append(
                f"Ensoleillement : {parcelle.ensoleillement} "
                f"({DEFINITIONS_ENSOLEILLEMENT[parcelle.ensoleillement]})"
            )
    if "rangs" in kwargs:
        # [US-197 / CA2] Validé AVANT affectation : une valeur refusée laisse la
        # parcelle exactement dans l'état où le jardinier l'avait laissée.
        parcelle.nb_rangs = _nb_rangs(kwargs["rangs"])
        modifs.append(
            f"Rangs : {parcelle.nb_rangs}" if parcelle.nb_rangs is not None
            else "Rangs : non renseigné"
        )
    if "longueur" in kwargs:
        # [US-225 / CA2] Validée AVANT affectation, comme les rangs : une valeur
        # refusée laisse la planche exactement dans l'état où elle était.
        parcelle.longueur_m = _longueur_m(kwargs["longueur"])
        modifs.append(
            f"Longueur : {format_longueur(parcelle.longueur_m)} de long"
            if parcelle.longueur_m is not None else "Longueur : non renseignée"
        )

    if "actif" in kwargs:
        # [US-332 / R5, CA4] Rendre une parcelle inactive la garde sur le plan, grisée, AVEC son
        # historique : ses gestes restent rattachés (la rotation et le journal les lisent encore).
        # Ce n'est plus le retrait d'US-009, qui les détachait en « Non localisé » ; la
        # suppression réelle, elle, n'existe que pour une parcelle vide (`retrait_parcelle`).
        val_actif = _booleen(kwargs["actif"], "actif")
        if val_actif is False and parcelle.actif is not False:
            modifs.append("Statut : inactive — historique et rotation conservés, grisée sur le plan")
        elif val_actif is True and parcelle.actif is False:
            modifs.append("Statut : active")
        parcelle.actif = val_actif

    # [US-225 / CA7] Cohérence longueur × superficie : signalée, jamais corrigée,
    # jamais bloquante. Le CA7 confie cette phrase à l'écran (US-228), mais la
    # confirmation du compagnon est le SEUL moment où le jardinier a la valeur
    # sous les yeux à l'instant où il la dit — relevé de terrain du 23/09/2026 :
    # une planche de 5 m² déclarée longue de 100 m ferait 5 cm de large, et la
    # faute de frappe partait sans un mot dans le compte des places (US-227).
    # Le contrôle porte sur l'état APRÈS écriture : corriger la superficie d'une
    # planche déjà mesurée doit alerter autant que corriger sa longueur.
    if {"longueur", "superficie"} & set(kwargs):
        largeur, incoherente = largeur_deduite(parcelle.superficie_m2, parcelle.longueur_m)
        if incoherente:
            modifs.append(
                f"⚠️ {format_longueur(parcelle.longueur_m)} sur "
                f"{parcelle.superficie_m2:g} m², cela ferait une parcelle de "
                f"{format_largeur(largeur)} de large. Rien n'a été corrigé — "
                f"vérifiez la longueur ou la superficie."
            )

    db.commit()
    db.refresh(parcelle)
    log.info(
        f"[US_Plan_occupation_parcelles] Parcelle mise à jour : {parcelle.nom!r} — {modifs}"
    )
    return parcelle, modifs


# ──────────────────────────────────────────────────────────────────────────────
# [US-006] Renommage d'une parcelle avec propagation sur les événements
# ──────────────────────────────────────────────────────────────────────────────

def rename_parcelle(
    db: Session,
    ancien_nom: str,
    nouveau_nom: str,
    potager_id: Optional[int] = None,
) -> Tuple[Parcelle, int]:
    """
    [US-006] Renomme une parcelle et propage le nouveau nom sur tous les événements liés.
    La mise à jour est atomique (un seul commit).

    Args:
        db         : session SQLAlchemy
        ancien_nom : nom actuel (résolution via nom_normalise, insensible casse/accents)
        nouveau_nom: nouveau nom souhaité

    Returns:
        (parcelle_mise_a_jour, nb_evenements_modifies)

    Raises:
        LookupError : si ancien_nom ne correspond à aucune parcelle connue
        ValueError  : si nouveau_nom est déjà utilisé par une autre parcelle
    """
    # Résolution de l'ancienne parcelle via nom_normalise
    parcelle = resolve_parcelle(db, ancien_nom, potager_id=potager_id, inclure_inactives=True)
    if parcelle is None:
        raise LookupError(ancien_nom)

    # Vérification que le nouveau nom n'est pas déjà utilisé par une autre parcelle
    nouveau_normalise = normalize_parcelle_name(nouveau_nom)
    _q_conflit = db.query(Parcelle).filter(
        Parcelle.nom_normalise == nouveau_normalise,
        Parcelle.id != parcelle.id,
    )
    if potager_id is not None:
        _q_conflit = _q_conflit.filter(Parcelle.potager_id == potager_id)
    conflit = _q_conflit.first()
    if conflit is not None:
        raise ValueError(f"Ce nom est déjà utilisé par une autre parcelle : {conflit.nom!r}")

    ancien_nom = parcelle.nom

    # [migration_v12] la colonne evenements.parcelle n'existe plus :
    # les événements sont liés via parcelle_id — compter suffit, pas besoin de propager
    _q_nb_evt = db.query(Evenement).filter(Evenement.parcelle_id == parcelle.id)
    if potager_id is not None:
        _q_nb_evt = _q_nb_evt.filter(Evenement.potager_id == potager_id)
    nb_evenements = _q_nb_evt.count()

    # Mise à jour de la parcelle elle-même
    parcelle.nom = nouveau_nom
    parcelle.nom_normalise = nouveau_normalise

    # [US-141] Le nom de la parcelle est DANS le titre indexé des notes qui s'y
    # rattachent — c'est lui qui fait retrouver « la parcelle nord ». Un
    # renommage le périme donc des deux côtés à la fois : la note devient
    # introuvable sous le nom que le jardinier emploie désormais, et elle
    # s'affiche sous un nom qui n'existe plus. Réindexer part dans le même
    # commit ; un échec ne peut pas coûter le renommage lui-même, qui est
    # l'opération demandée.
    if potager_id is not None:
        try:
            from app.services import memoire_potager

            memoire_potager.reindexer_parcelle(db, potager_id, parcelle.id)
        except Exception as e:
            log.warning(
                "⚠️ [US-141] Réindexation de la mémoire après renommage impossible (%s)",
                type(e).__name__,
            )

    db.commit()
    db.refresh(parcelle)

    log.info(
        f"[US-006] Parcelle renommée : {ancien_nom!r} → {nouveau_nom!r} "
        f"({nb_evenements} événements liés)"
    )
    return parcelle, nb_evenements


# ──────────────────────────────────────────────────────────────────────────────
# [US-009] Suppression (soft-delete) d'une parcelle
# ──────────────────────────────────────────────────────────────────────────────

def supprimer_parcelle(db: Session, nom: str, potager_id: Optional[int] = None) -> Tuple[Parcelle, int]:
    """
    [US-009] Soft-delete d'une parcelle : actif=False + réaffectation atomique
    des événements liés (parcelle_id → NULL).

    Returns:
        (parcelle, nb_evenements_reaffectes)

    Raises:
        LookupError : si la parcelle est introuvable ou déjà supprimée
    """
    parcelle = resolve_parcelle(db, nom, potager_id=potager_id, inclure_inactives=True)
    if parcelle is None:
        raise LookupError(nom)

    _q_evt = db.query(Evenement).filter(Evenement.parcelle_id == parcelle.id)
    if potager_id is not None:
        _q_evt = _q_evt.filter(Evenement.potager_id == potager_id)
    nb = _q_evt.count()
    _q_evt.update({"parcelle_id": None}, synchronize_session="fetch")
    parcelle.actif = False
    db.commit()

    log.info(f"[US-009] Parcelle supprimée : {parcelle.nom!r} — {nb} événements réaffectés en Non localisé")
    return parcelle, nb


# ──────────────────────────────────────────────────────────────────────────────
# [US_Plan_occupation_parcelles / CA4] Liste des parcelles
# ──────────────────────────────────────────────────────────────────────────────

def resolve_pepiniere_par_type(db, libelle: str, potager_id: Optional[int] = None):
    """[US-211] « la pépinière froide », « le châssis froid » : une destination dite par
    son TYPE (US-208) quand aucune parcelle ne porte ce nom. Retourne la pépinière
    unique de ce type dans le potager, sinon None — jamais un choix parmi plusieurs."""
    import re
    from unidecode import unidecode
    t = re.sub(r"[^a-z ]", " ", unidecode((libelle or "").lower()))
    t = re.sub(r"\s+", " ", t).strip()
    m = re.fullmatch(r"(?:pepiniere (chaude|froide)|chassis (froid))", t)
    if not m:
        return None
    type_pep = "chaude" if m.group(1) == "chaude" else "froide"
    q = db.query(Parcelle).filter(Parcelle.est_pepiniere.is_(True), Parcelle.type_pepiniere == type_pep)
    if potager_id is not None:
        q = q.filter(Parcelle.potager_id == potager_id)
    trouvees = q.all()
    return trouvees[0] if len(trouvees) == 1 else None


def caracteristiques_declarees(parcelle: Parcelle) -> dict:
    """[US-244] Les caractéristiques déclarées d'une parcelle, telles qu'enregistrées
    (`None` = non renseigné), pour les réponses en langage naturel. Lecture seule :
    aucune n'entre dans un calcul de stock, d'occupation ou de confiance — c'est
    pourquoi elle vit ici, avec la déclaration, et non dans le service de réponse
    (les gardes d'US-197, US-208 et US-225 interdisent d'y lire `nb_rangs`,
    `longueur_m` ou `type_pepiniere`)."""
    return {
        "type_sol": parcelle.type_sol, "rangs": parcelle.nb_rangs, "longueur": parcelle.longueur_m,
        "superficie": parcelle.superficie_m2, "exposition": parcelle.exposition,
        "ensoleillement": parcelle.ensoleillement, "paillage": parcelle.paillage,
        "abri": parcelle.abri, "est_pepiniere": bool(parcelle.est_pepiniere),
        "genre_pepiniere": parcelle.type_pepiniere,
    }


def get_all_parcelles(db: Session, potager_id: Optional[int] = None) -> List[Parcelle]:
    """
    [CA4] Retourne toutes les parcelles actives triées par ordre croissant.
    [US-042] potager_id=None (défaut) = non scopé (tests directs).
    """
    q = db.query(Parcelle).filter(Parcelle.actif.is_(True))
    if potager_id is not None:
        q = q.filter(Parcelle.potager_id == potager_id)
    return q.order_by(Parcelle.ordre).all()


# ──────────────────────────────────────────────────────────────────────────────
# [US_Plan_occupation_parcelles / CA1-CA7] Structure d'occupation
# ──────────────────────────────────────────────────────────────────────────────

def calcul_occupation_parcelles(
    db: Session, date_ref: Optional[_date] = None, potager_id: Optional[int] = None
) -> Dict[Optional[str], list]:
    """
    [CA1-CA7] Calcule la structure d'occupation du potager par parcelle.
    [US-030] date_ref optionnel : limite les événements pris en compte à date <= date_ref.

    Retourne un dict :
    {
        "NORD": [
            {
                "culture": "tomate",
                "variete": "Cœur de Bœuf",
                "nb_plants": 3.0,
                "unite": "plants",
                "type_organe": "reproducteur",
                "date_plantation": datetime,
                "age_jours": 27,
            },
            ...
        ],
        None: [...]   # [CA7] cultures sans parcelle renseignée
    }

    Seules les cultures avec stock > 0 sont incluses.
    Groupées par (culture, variete, parcelle) depuis les événements de plantation.
    """
    cutoff = _cutoff_dt(date_ref)
    ref_day = date_ref if date_ref is not None else datetime.now().date()

    # ── 1. Cultures actives (stock > 0) ──────────────────────────────────────
    stocks = calcul_stock_cultures(db, date_ref, potager_id=potager_id)
    # [US-402] Une culture en récolte, au reste inconnu, occupe toujours sa place.
    cultures_actives = {c for c, s in stocks.items() if s.est_en_place}
    # Chaque ligne (culture × variété × parcelle) a ses cycles rejoués : seul le cycle ouvert est au
    # plan, et les gestes qu'il s'est vu attribuer se retirent de LUI, sans prorata.
    cycle_ouvert: Dict[int, _reste.Cycle] = {}   # id d'une installation → son cycle encore ouvert
    installations_closes: set[int] = set()
    gestes_attribues: set[int] = set()
    for cycle in _reste.lire_cycles(db, potager_id, cutoff):
        gestes_attribues.update(e.id for e in (*cycle.recoltes, *cycle.pertes))
        for e in cycle.installations:
            if cycle.clos_le is None:
                cycle_ouvert[e.id] = cycle
            else:
                installations_closes.add(e.id)

    # ── 2. Événements de plantation pour cultures actives ────────────────────
    # [US-332 / CA4] Le nom d'une parcelle inactive reste lu : ses gestes lui sont encore rattachés.
    # Seuls les événements sans parcelle_id (ou d'une ancienne suppression) tombent dans « Non localisé ».
    _q_rows = (
        db.query(
            Evenement.culture,
            Evenement.variete,
            Parcelle.nom.label("parcelle_nom"),
            Evenement.quantite,
            Evenement.rang,
            Evenement.unite,
            Evenement.date,
            Evenement.id,
        )
        .outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.type_action == "plantation")
        .filter(Evenement.culture.in_(list(cultures_actives)))
        .order_by(Evenement.date)
    )
    if potager_id is not None:
        _q_rows = _q_rows.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_rows = _q_rows.filter(Evenement.date <= cutoff)
    rows = _q_rows.all()

    # ── 2b. [US-320] Fins de culture : (culture, variété, parcelle) → dernière date ──
    # Une fin de culture termine une ligne dans SA parcelle : tout ce qui y a été
    # planté ou semé jusqu'à ce jour en sort, ainsi que les pertes et récoltes qui y
    # ont été notées. Ce qui est planté APRÈS (la saison suivante) reste en place.
    # Les fins ne passent jamais par la répartition au prorata des pertes : elles
    # ont une parcelle, elles ne sont pas « à répartir ».
    _q_fins = (
        db.query(
            Evenement.culture,
            Evenement.variete,
            Parcelle.nom.label("parcelle_nom"),
            Evenement.date,
        )
        .outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.type_action == "fin_culture")
        .filter(Evenement.culture.isnot(None))
    )
    if potager_id is not None:
        _q_fins = _q_fins.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_fins = _q_fins.filter(Evenement.date <= cutoff)
    fins_ligne: Dict[tuple, datetime] = {}
    for c, v, p_nom, d in _q_fins.all():
        cle = (c, v or "", p_nom)
        if d is not None and (cle not in fins_ligne or d > fins_ligne[cle]):
            fins_ligne[cle] = d

    def _terminee(culture: str, variete_norm: str, parcelle_nom, date_evt) -> bool:
        """[US-320] Le geste appartient-il à une ligne terminée depuis ?"""
        fin = fins_ligne.get((culture, variete_norm, parcelle_nom))
        return fin is not None and date_evt is not None and date_evt <= fin

    # ── 3. Agrégation par (culture, variete, parcelle, unite) — plantations ──
    # [US-037 / CA2] L'unité fait partie de la clé de regroupement — jamais de
    # somme entre deux unités différentes (ex: "plants" et "pieds") pour un même
    # (culture, variété, parcelle).
    groupes: Dict[tuple, dict] = {}

    for culture, variete, parcelle, quantite, rang, unite, date_evt, ident in rows:
        variete_norm = variete or ""
        if ident in installations_closes or _terminee(culture, variete_norm, parcelle, date_evt):   # [US-320]
            continue
        unite_norm = unite or "plants"
        key = (culture, variete_norm, parcelle, unite_norm)
        total = (quantite or 0) * (rang or 1)

        if key not in groupes:
            groupes[key] = {
                "culture": culture,
                "variete": variete_norm,
                "nb_plants": 0.0,
                "unite": unite_norm,
                "date_premiere": date_evt,
                "cycle": cycle_ouvert.get(ident),
            }

        groupes[key]["nb_plants"] += total

        if date_evt and (
            groupes[key]["date_premiere"] is None
            or date_evt < groupes[key]["date_premiere"]
        ):
            groupes[key]["date_premiere"] = date_evt

    # ── 3b. Semis pleine terre + non localisés (hors parcelles pépinière) ──────
    # Un semis avec une VRAIE parcelle_id de pleine terre = semé directement en
    # terre (pas pépinière). Un semis rattaché à une parcelle est_pepiniere=true
    # (serre, pépinière, ou la parcelle factice "Non localisé") reste un semis
    # pépinière sans localisation.
    # [fix visibilité semis sans parcelle] Un semis SANS parcelle_id du tout
    # (aucune parcelle précisée à la dictée) n'était auparavant inclus dans
    # aucune vue — il rejoint ici le groupe "Non localisé" (parcelle=None),
    # au même titre que les plantations sans parcelle (CA7 plus bas).
    # Traité séparément des plantations — pas de filtre cultures_actives.
    _q_semis_pt = (
        db.query(
            Evenement.culture,
            Evenement.variete,
            Parcelle.nom.label("parcelle_nom"),
            Evenement.quantite,
            Evenement.unite,
            Evenement.date,
            Evenement.id,
        )
        .outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.type_action == "semis")
        .filter(
            (Evenement.parcelle_id.is_(None))
            | _cond_semis_pleine_terre(Evenement, Parcelle)
        )
        .order_by(Evenement.date)
    )
    if potager_id is not None:
        _q_semis_pt = _q_semis_pt.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_semis_pt = _q_semis_pt.filter(Evenement.date <= cutoff)
    semis_pt_rows = _q_semis_pt.all()

    groupes_semis: Dict[tuple, dict] = {}
    for culture, variete, parcelle, quantite, unite, date_evt, ident in semis_pt_rows:
        variete_norm = variete or ""
        if ident in installations_closes or _terminee(culture, variete_norm, parcelle, date_evt):   # [US-320]
            continue
        unite_norm = unite or "graines"
        # [US-037 / CA2] L'unité fait partie de la clé de regroupement — jamais de
        # somme entre graines/pieds/m² pour une même culture+variété+parcelle.
        key = (culture, variete_norm, parcelle, unite_norm)
        total = quantite or 0

        if key not in groupes_semis:
            groupes_semis[key] = {
                "culture": culture,
                "variete": variete_norm,
                "nb_plants": 0.0,
                "unite": unite_norm,
                "date_premiere": date_evt,
                "cycle": cycle_ouvert.get(ident),
            }

        groupes_semis[key]["nb_plants"] += total

        if date_evt and (
            groupes_semis[key]["date_premiere"] is None
            or date_evt < groupes_semis[key]["date_premiere"]
        ):
            groupes_semis[key]["date_premiere"] = date_evt

    # ── 4. Construction du résultat final ─────────────────────────────────────
    today = ref_day  # [US-030] calcul d'âge relatif à la date de référence

    # [fix bug EN PLACE non déduit sur le Plan] Cultures pour lesquelles il existe
    # un groupe de plantation "sans variété" (variete_norm == "") — une perte ou
    # récolte SANS variété doit être imputée à CE groupe précis (même logique que
    # calcul_stock_par_variete côté écran Stocks), pas diluée sur toutes les
    # variétés nommées : ces deux idées sont différentes (perte identifiée sur les
    # plants non précisés vs perte réellement non attribuable, cf. spread ci-dessous).
    cultures_avec_groupe_non_precise = {c for (c, v, _p, _u) in groupes if v == ""}

    # Pertes par (culture, variete_norm) pour corriger les nb_plants affichés dans le plan.
    # Les pertes sans variete sont attribuées au groupe "sans variété" de la culture
    # s'il existe, sinon réparties sur toutes les varietes nommées proportionnellement
    # à leur poids dans le total planté (seul cas où l'attribution est réellement inconnue).
    _q_pertes = (
        db.query(
            Evenement.culture, Evenement.variete, Evenement.quantite,
            Parcelle.nom.label("parcelle_nom"),
            Evenement.date,
            Evenement.id,
        )
        .outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.type_action == "perte")
        .filter(Evenement.culture.isnot(None))
    )
    if potager_id is not None:
        _q_pertes = _q_pertes.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_pertes = _q_pertes.filter(Evenement.date <= cutoff)
    # [US-320] Une perte notée sur une ligne terminée depuis appartient à cette ligne :
    # elle ne se répartit pas sur les parcelles encore en place.
    # [US-364 / CA6 ; US-402] Un geste attribué à une ligne (sa parcelle, sa variété, ou la seule
    # ligne possible) se retire d'elle seule : ne se répartit ici que ce qui peut venir de plusieurs.
    pertes_raw = [
        (c, v, q) for c, v, q, p_nom, d, ident in _q_pertes.all()
        if ident not in gestes_attribues and not _terminee(c, v or "", p_nom, d)
    ]
    pertes_var: Dict[tuple, float] = {}
    pertes_sans_variete: Dict[str, float] = {}
    for c, v, q in pertes_raw:
        v_norm = _norm_variete(v)
        if v_norm:
            pertes_var[(c, v_norm)] = pertes_var.get((c, v_norm), 0) + (q or 0)
        elif c in cultures_avec_groupe_non_precise:
            pertes_var[(c, "")] = pertes_var.get((c, ""), 0) + (q or 0)
        else:
            pertes_sans_variete[c] = pertes_sans_variete.get(c, 0) + (q or 0)

    # Récoltes par (culture, variete_norm) — uniquement pour cultures végétatives.
    # Pour végétatif : récolter = arracher → diminue le nombre de pieds en terre.
    # Pour reproducteur : la plante reste, les récoltes n'affectent pas l'occupation.
    # [US-036 / CA6] Ne compter QUE les récoltes en nombre de pièces (unité hors
    # kg/g/mg) — une récolte pesée (rendement) ne doit jamais réduire le nombre
    # de pieds en terre, sous peine de double déduction avec l'événement "pièces".
    # [US-402 / CA1] Ni une botte, ni une surface : seules les unités de `est_en_pieds`.
    _q_recoltes = (
        db.query(
            Evenement.culture, Evenement.variete, Evenement.quantite,
            Parcelle.nom.label("parcelle_nom"),
            Evenement.date,
            Evenement.id,
            Evenement.unite,
        )
        .outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.type_action == "recolte")
        .filter(Evenement.culture.isnot(None))
    )
    if potager_id is not None:
        _q_recoltes = _q_recoltes.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_recoltes = _q_recoltes.filter(Evenement.date <= cutoff)
    recoltes_raw = [   # [US-320, US-364] mêmes règles que les pertes
        (c, v, q) for c, v, q, p_nom, d, ident, unite in _q_recoltes.all()
        if _reste.est_en_pieds(unite) and ident not in gestes_attribues and not _terminee(c, v or "", p_nom, d)
        and not (c in stocks and stocks[c].recolte_sans_retrait)
    ]
    recoltes_var: Dict[tuple, float] = {}
    recoltes_sans_variete: Dict[str, float] = {}
    for c, v, q in recoltes_raw:
        v_norm = _norm_variete(v)
        if v_norm:
            recoltes_var[(c, v_norm)] = recoltes_var.get((c, v_norm), 0) + (q or 0)
        elif c in cultures_avec_groupe_non_precise:
            recoltes_var[(c, "")] = recoltes_var.get((c, ""), 0) + (q or 0)
        else:
            recoltes_sans_variete[c] = recoltes_sans_variete.get(c, 0) + (q or 0)

    # Totaux plantés par culture (toutes varietes) pour distribution proportionnelle
    # des pertes/récoltes "sans variété", et par (culture, variete) — toutes parcelles
    # confondues — pour distribuer les pertes/récoltes "avec variété" au prorata de
    # chaque parcelle (une variété peut être répartie sur plusieurs parcelles : la
    # perte ne doit être imputée qu'à hauteur de la part plantée sur CETTE parcelle,
    # jamais appliquée intégralement à chaque parcelle qui porte cette variété).
    total_plante_par_culture: Dict[str, float] = {}
    total_plante_par_variete: Dict[tuple, float] = {}
    for (c, v, _p, _u), d in groupes.items():
        total_plante_par_culture[c] = total_plante_par_culture.get(c, 0) + d["nb_plants"]
        total_plante_par_variete[(c, v)] = total_plante_par_variete.get((c, v), 0) + d["nb_plants"]

    def _perte_pour_groupe(culture: str, variete: str, nb_plants: float) -> float:
        """Retourne la part de perte + récolte à déduire pour ce groupe."""
        total_c = total_plante_par_culture.get(culture, 0)
        total_v = total_plante_par_variete.get((culture, variete), 0)

        perte = 0.0
        perte_variete = pertes_var.get((culture, variete), 0)
        if perte_variete > 0 and total_v > 0:
            perte += perte_variete * (nb_plants / total_v)
        perte_globale = pertes_sans_variete.get(culture, 0)
        if perte_globale > 0 and total_c > 0:
            perte += perte_globale * (nb_plants / total_c)

        recolte_variete = recoltes_var.get((culture, variete), 0)
        if recolte_variete > 0 and total_v > 0:
            perte += recolte_variete * (nb_plants / total_v)
        recolte_globale = recoltes_sans_variete.get(culture, 0)
        if recolte_globale > 0 and total_c > 0:
            perte += recolte_globale * (nb_plants / total_c)

        return perte

    result: Dict[Optional[str], list] = {}

    # Ce que les gestes attribués à un cycle retirent encore de ses groupes (un par unité installée).
    a_retirer: Dict[int, float] = {}

    def _retirer_du_groupe(data: dict, semis: bool) -> float:
        """Les pieds sortis de ce groupe ; un semis en graines ou en surface n'en compte pas."""
        cycle = data["cycle"]
        if cycle is None or (semis and not _reste.est_en_pieds(data["unite"], semis=True)):
            return 0.0
        if id(cycle) not in a_retirer:
            sorties = [*cycle.pertes, *(e for e in cycle.recoltes if cycle.destructive and _reste.est_en_pieds(e.unite))]
            a_retirer[id(cycle)] = sum(float(e.quantite or 0) for e in sorties)
        pris = min(a_retirer[id(cycle)], data["nb_plants"])
        a_retirer[id(cycle)] -= pris
        return pris

    lignes_dites: set[int] = set()   # un cycle au reste inconnu fait UNE ligne, quelles que soient ses unités

    def _reste_de_l_entree(data: dict, nb: Optional[float]) -> dict:
        """[US-402 / CA2, CA5, CA21] Ce que l'entrée dit de sa quantité. `nb_plants` vaut None quand
        elle ne se dit pas ; `emprise` garde ce qui a été installé, pour la place sur le plan."""
        cycle = data["cycle"]
        inconnu = cycle is not None and cycle.reste_inconnu
        etat = _reste.ETAT_EN_RECOLTE if inconnu else (None if nb or data["nb_plants"] else _reste.ETAT_EN_PLACE)
        pesee = inconnu or (cycle is not None and cycle.destructive)
        cumul = cycle.cumul if pesee else []
        if not inconnu:
            cumul = [x for x in cumul if x["unite"] == "kg"]   # « 14 pieds · 1,5 kg récolté »
        return {
            "nb_plants": None if etat else nb,
            "emprise": data["nb_plants"] if etat else nb,
            "etat_reste": etat,
            "recolte_cumul": cumul,
            "recolte_texte": _reste.texte_cumul(cumul) or None,
        }

    for (culture, variete, parcelle, _unite_cle), data in groupes.items():
        stock = stocks.get(culture)
        # [CA1] Ne garder que les cultures avec stock actif
        cycle = data["cycle"]
        inconnu = cycle is not None and cycle.reste_inconnu   # [US-402 / CA5] garde sa place
        if inconnu and id(cycle) in lignes_dites:
            continue
        if not stock or (stock.stock_plants <= 0 and not inconnu):
            continue

        nb_plantes_brut = data["nb_plants"]
        nb_plants = round(max(0.0, nb_plantes_brut - _perte_pour_groupe(culture, variete, nb_plantes_brut)
                                   - _retirer_du_groupe(data, semis=False)))
        if nb_plants <= 0 and not inconnu:
            continue
        if inconnu:
            lignes_dites.add(id(cycle))

        date_plantation = data["date_premiere"]
        if date_plantation and hasattr(date_plantation, "date"):
            age_jours = (today - date_plantation.date()).days
        elif date_plantation:
            age_jours = (today - date_plantation).days
        else:
            age_jours = 0

        entree = {
            "culture": culture,
            "variete": variete,
            **_reste_de_l_entree(data, nb_plants),
            "unite": data["unite"],
            "type_organe": stock.type_organe,           # [CA3] pour seuil alerte
            "date_plantation": date_plantation,
            "age_jours": max(0, age_jours),
        }

        if parcelle not in result:
            result[parcelle] = []
        result[parcelle].append(entree)

    # ── 4b. Semis pleine terre dans le résultat ───────────────────────────────
    for (culture, variete, parcelle, _unite_cle), data in groupes_semis.items():
        cycle = data["cycle"]
        inconnu = cycle is not None and cycle.reste_inconnu
        if inconnu and id(cycle) in lignes_dites:
            continue
        if inconnu:
            lignes_dites.add(id(cycle))
        retire = _retirer_du_groupe(data, semis=True)   # [US-402 / CA22] des pieds semés sont un stock
        nb_semes = data["nb_plants"] - retire
        if retire and nb_semes <= 0 and not inconnu:
            continue
        date_semis = data["date_premiere"]
        if date_semis and hasattr(date_semis, "date"):
            age_jours = (today - date_semis.date()).days
        elif date_semis:
            age_jours = (today - date_semis).days
        else:
            age_jours = 0

        entree_semis = {
            "culture": culture,
            "variete": variete,
            **_reste_de_l_entree(data, nb_semes),
            "unite": data["unite"],
            "type_organe": get_type_organe(db, culture, potager_id=potager_id),
            "date_plantation": date_semis,
            "age_jours": max(0, age_jours),
            "type_action": "semis",     # distingue des plantations dans l'affichage
        }

        if parcelle not in result:
            result[parcelle] = []
        result[parcelle].append(entree_semis)

    log.info(
        f"[US_Plan_occupation_parcelles] calcul_occupation_parcelles : "
        f"{sum(len(v) for v in result.values())} cultures actives, "
        f"{len(result)} parcelles"
    )
    return result
