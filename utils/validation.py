"""
[US-011] validation.py — Validation post-parsing pour bloquer les hallucinations Groq.

Règles appliquées en Python pur (zéro appel Groq) :
  1. Action doit être dans la whitelist canonique
  2. Observation → culture + date obligatoires
  3. Texte source avec 3+ marqueurs de question → rejet
  4. Quantité et rang doivent être numériques si présents
  5. Culture extraite mais absente du texte source → retirée (hallucination Groq)
"""
import re
from unidecode import unidecode

from utils.actions import ACTION_MAP

# [US-168 CA1] Vocabulaire d'ENTRÉE : les mots que Groq peut renvoyer bruts dans
# le champ `action` (prompt llm/groq_client.py) et que `validate_parsed_action`
# accepte AVANT toute normalisation (utils.actions.normalize_action, appelé
# séparément à l'écriture — app/services/evenements.py). Dérivé PAR CONSTRUCTION
# du vocabulaire de SORTIE (ACTION_MAP, les `type_action` canoniques stockés en
# base) : un `type_action` canonique ne peut plus devenir inatteignable faute
# d'être repris ici (CA2, CA3) — c'était le défaut qui laissait passer
# "amendement"/"protection" sans jamais pouvoir être écrits, et qui aurait
# laissé "binage"/"eclaircie" hors d'atteinte si on les avait ajoutés d'un seul
# côté.
#
# Les deux vocabulaires n'ont pourtant aucune raison d'être identiques : un mot
# d'entrée peut légitimement normaliser vers un canonique différent de
# lui-même ("fertilisation" → "amendement", "repiquage" → "plantation"). Ces
# synonymes d'entrée-seule sont la SEULE liste encore tenue à la main — tout le
# reste dérive de ACTION_MAP.
_SYNONYMES_ENTREE_SEULE = {
    "fertilisation",  # normalise vers "amendement"
    "repiquage",       # normalise vers "plantation"
}

ACTIONS_VALIDES = set(ACTION_MAP.keys()) | _SYNONYMES_ENTREE_SEULE

QUESTION_MARKERS = {
    "combien", "quand", "quel", "quelle", "quels", "quelles",
    "affiche", "afficher", "montre", "montrer", "voir", "liste", "consulter", "historique",
    "detail", "détail", "date", "derniere", "dernier", "depuis", "nombre", "total",
}


def _count_question_markers(texte: str) -> int:
    words = texte.lower().split()
    return sum(1 for w in words if w.rstrip("?.,!") in QUESTION_MARKERS)


def _normalise_mot(mot: str) -> str:
    """Minuscule + sans accent, pour une comparaison texte robuste."""
    return unidecode(mot).lower().strip()


def _variantes_pluriel(mot: str) -> set[str]:
    """Variantes plurielles/singulières simples (français) d'un mot, pour ne
    pas rater une culture citée au pluriel dans le texte alors qu'elle a été
    extraite au singulier (ou l'inverse)."""
    candidats = {mot, mot + "s", mot + "es"}
    if mot.endswith("es"):
        candidats.add(mot[:-2])
    elif mot.endswith("s"):
        candidats.add(mot[:-1])
    # Pluriel en « x » : chou / choux, haricot vert… (« choux » n'est pas « chous »).
    if mot.endswith("x") and len(mot) > 3:
        candidats.add(mot[:-1])
    else:
        candidats.add(mot + "x")
    return candidats


def culture_grounded_dans_texte(culture: str, texte_original: str) -> bool:
    """
    [US-011 bis] Vrai si chaque mot de `culture` apparaît comme un MOT du
    texte_original (insensible à la casse, aux accents, et au pluriel simple
    en 's'/'es') — une culture composée ("petit pois", "pomme de terre") doit
    donc y retrouver TOUS ses mots, pas nécessairement contigus.

    Comparaison mot-à-mot (pas une sous-chaîne brute) pour éviter les faux
    positifs — ex : "ail" est une sous-chaîne de "paillage" mais n'y est pas
    mentionné comme culture.

    Sert à détecter une culture inventée par Groq alors qu'aucun légume/plante
    n'est mentionné dans le message dicté/tapé par l'utilisateur.
    """
    if not culture:
        return True  # rien à vérifier

    mots_culture = _normalise_mot(str(culture)).split()
    if not mots_culture:
        return True

    mots_texte = {_normalise_mot(m) for m in re.findall(r"[^\W\d_]+", texte_original, flags=re.UNICODE)}

    return all(
        any(c and c in mots_texte for c in _variantes_pluriel(mot))
        for mot in mots_culture
    )


# [fix unité semis hallucinée] Mots qui ancrent RÉELLEMENT une unité de semis dans
# le texte dicté. "graines" en est absent : c'est l'unité par défaut d'un semis, elle
# n'a rien à prouver.
_ANCRES_UNITE_SEMIS: dict[str, tuple[str, ...]] = {
    "pieds": (
        "pied", "pieds", "plant", "plants", "plante", "plantes",
        "plantule", "plantules", "poquet", "poquets",
    ),
    # [US-199 / CA3] « mètre » seul n'ancre plus une surface : c'est un mètre de rang.
    "m²": ("carre", "carres"),
    "poquets": ("poquet", "poquets", "trou", "trous", "touffe", "touffes"),
    "sachets": ("sachet", "sachets"),   # [US-402 / CA22]
    "ml": ("ml", "metre", "metres", "m", "lineaire", "lineaires"),
}


def unite_semis_ancree_dans_texte(unite_canonique: str, texte_original: str) -> bool:
    """
    [fix unité semis hallucinée] Vrai si l'unité retenue pour un semis est bien
    mentionnée dans le texte source.

    Semer, par définition, met des graines en terre. Les unités "pieds" et "m²"
    sont des exceptions légitimes (semis en poquets, semis à la volée sur une
    surface — US-037), mais elles ne valent que si le jardinier les a
    effectivement prononcées. Quand la phrase ne porte aucune unité ("semis de 50
    choux"), Groq en invente une — le plus souvent "plants" — qui se normalise en
    "pieds" et fait basculer le semis dans une unité qu'il n'a jamais eue.

    Même esprit que `culture_grounded_dans_texte` : ce qui n'est pas dans le texte
    source ne peut pas être tenu pour dit.
    """
    if unite_canonique == "graines":
        return True  # unité par défaut d'un semis : rien à ancrer

    texte_norm = _normalise_mot(texte_original or "")
    # "m²" devient "m2" après unidecode et ne survit pas à un découpage en mots
    # alphabétiques — on le cherche donc directement dans le texte compacté.
    if unite_canonique == "m²" and "m2" in texte_norm.replace(" ", ""):
        return True

    mots_texte = {_normalise_mot(m) for m in re.findall(r"[^\W\d_]+", texte_norm, flags=re.UNICODE)}
    # [US-199 / CA3] « 2 mètres carrés » est une surface, jamais un mètre de rang.
    if unite_canonique == "ml" and mots_texte & {"carre", "carres"}:
        return False
    return bool(set(_ANCRES_UNITE_SEMIS.get(unite_canonique, ())) & mots_texte)


#: [US-323] Marque d'un item dont la culture vient du contexte d'écran (`contexte_ecran.appliquer`).
CLE_CULTURE_DU_CONTEXTE = "_culture_du_contexte"


def strip_culture_hallucinee(parsed: dict, texte_original: str) -> dict:
    """
    [US-011 bis] Retire `culture` (et `variete`) d'un item parsé si la culture
    n'apparaît nulle part dans le texte source — évite d'enregistrer une culture
    inventée par Groq (ex : "paillage parcelle X" → culture="ail" halluciné).

    Ne bloque jamais l'action entière : seule la culture non fondée est retirée.
    """
    culture = parsed.get("culture")
    # [US-209] Culture reprise du lot cité ("repiqué 5 plants du lot 4") : elle vient
    # de la base, pas du modèle, et n'a pas à figurer dans la phrase.
    if parsed.get("_lot_numero") is not None:
        return parsed
    # [US-323 / C5] Culture reprise de l'écran (« Noter » sur le suivi du chou) : elle vient
    # de la base, vérifiée contre le potager actif, pas du modèle.
    if parsed.get(CLE_CULTURE_DU_CONTEXTE):
        return parsed
    if culture and not culture_grounded_dans_texte(culture, texte_original):
        # Culture déduite d'une variété dite dans la phrase (« butternut » → courge) :
        # le jardinier l'a bien nommée, la déduction est légitime — la retirer
        # laissait un semis sans culture, rejeté à l'écriture.
        variete = parsed.get("variete")
        if variete and culture_grounded_dans_texte(variete, texte_original):
            return parsed
        parsed = dict(parsed)
        parsed["culture"] = None
        parsed["variete"] = None
        return parsed
    return parsed


def validate_parsed_action(parsed: dict, texte_original: str) -> tuple[bool, str]:
    """
    [US-011] Valide qu'un JSON parsé par Groq représente réellement une action.

    Retourne (is_valid, raison).
    """
    action = parsed.get("action")
    culture = parsed.get("culture")
    quantite = parsed.get("quantite")
    date = parsed.get("date")

    # Règle 0 — action obligatoire (None = Groq a parsé une question/hallucination)
    if not action:
        return False, "Action manquante (None) — Groq a parsé une interrogation comme une action"

    # Règle 1 — action dans la whitelist
    if action.lower() not in ACTIONS_VALIDES:
        return False, f"Action inconnue ou hallucination Groq : '{action}'"

    # Règle 2 — observation exige culture + date
    if action and action.lower() == "observation":
        if not culture or not date:
            return False, "Observation sans culture ou date → hallucination Groq"

    # Règle 3 — texte qui ressemble à une question
    if _count_question_markers(texte_original) >= 3:
        return False, f"Texte ressemble à une question ({_count_question_markers(texte_original)} marqueurs)"

    # Règle 4 — quantité numérique
    if quantite is not None:
        try:
            float(quantite)
        except (ValueError, TypeError):
            return False, f"Quantité non numérique : '{quantite}'"

    rang = parsed.get("rang")
    if rang is not None:
        try:
            int(rang)
        except (ValueError, TypeError):
            return False, f"Rang non numérique : '{rang}'"

    return True, "Validation OK"
