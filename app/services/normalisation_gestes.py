"""[US-270] Lire une phrase de geste : parseur puis normalisation, sans Telegram.

Extrait de `app/bot/normalisation.py` : le bot et l'API du compagnon (PWA) lisent
une phrase de geste par CE code, pas par deux copies — c'est ce qui rend le test de
parité entre canaux (R3, R5) possible. Le bot garde des enveloppes (`_parser_items`,
`_normalize_items`) qui passent LEURS parseurs : les tests qui remplacent
`app.bot.parser_saisie` ou `app.bot.parse_commande` continuent d'agir.
"""
import logging
from datetime import date, timedelta
from typing import Callable, Optional

from app.services.context import TenantContext
from app.services.evenements import _normalize_unite_semis
from llm.groq_client import parse_commande
from llm.parseur_deterministe import ORIGINE_LLM, parser_saisie
from utils.actions import normalize_action
from utils.reste_pieds import en_kg, est_en_pieds
from utils.unites_implantation import UNITES_IMPLANTATION, normaliser_unite_implantation

log = logging.getLogger("potager")


# ── Dictionnaire mots-clés → action ─────────────────────────────────────────
ACTION_KEYWORDS = {
    "arrosage"     : "arrosage",
    "arroser"      : "arrosage",
    "arrosé"       : "arrosage",
    "semis"        : "semis",
    "semé"         : "semis",
    "semer"        : "semis",
    "planté"       : "plantation",
    "planter"      : "plantation",
    "plantation"   : "plantation",
    "récolté"      : "recolte",
    "récolter"     : "recolte",
    "récolte"      : "recolte",
    "cueilli"      : "recolte",
    "ramassé"      : "recolte",
    "repiqué"      : "repiquage",
    "repiquer"     : "repiquage",
    "repiquage"    : "repiquage",
    "traité"       : "traitement",
    "traiter"      : "traitement",
    "traitement"   : "traitement",
    "désherbé"     : "desherbage",
    "désherber"    : "desherbage",
    "desherbage"   : "desherbage",
    "paillé"       : "paillage",
    "pailler"      : "paillage",
    "paillage"     : "paillage",
    "taillé"       : "taille",
    "tailler"      : "taille",
    "taille"       : "taille",
    "tuteuré"      : "tuteurage",
    "tuteurer"     : "tuteurage",
    "tuteurage"    : "tuteurage",
    "fertilisé"    : "fertilisation",
    "fertiliser"   : "fertilisation",
    "fertilisation": "fertilisation",
    "observé"      : "observation",
    "observer"     : "observation",
    "observation"  : "observation",
    "constaté"     : "observation",
    "perdu"        : "perte",
    "perte"        : "perte",
    "mort"         : "perte",
    "arraché"      : "fin_culture",   # [US-320] arracher = terminer la culture
    "crevé"        : "perte",
}


# ── Légumes connus ────────────────────────────────────────────────────────────
CULTURES_CONNUES = {
    "tomate","tomates","carotte","carottes","courgette","courgettes",
    "salade","salades","laitue","laitues","radis","poireau","poireaux",
    "oignon","oignons","ail","ails","poivron","poivrons","aubergine",
    "aubergines","concombre","concombres","haricot","haricots","petits pois",
    "pois","épinard","épinards","chou","choux","chou-fleur","choux-fleurs",
    "brocoli","brocolis","celeri","céleri","panais","navet","navets",
    "betterave","betteraves","potiron","potirons","courge","courges",
    "mûre","mûres","fraise","fraises","framboise","framboises",
    "patate","patates","pomme de terre","pommes de terre","patate douce",
    "patates douces","maïs","persil","basilic","thym","romarin",
    "poireau","poireaux","échalote","échalotes","melon","melons",
    "pastèque","tomate cerise","tomates cerises",
}


TEMPORAL_MAP = {
    "hier"        : lambda: (date.today() - timedelta(days=1)).isoformat(),
    "avant-hier"  : lambda: (date.today() - timedelta(days=2)).isoformat(),
    "aujourd'hui" : lambda: date.today().isoformat(),
    "aujourd hui" : lambda: date.today().isoformat(),
    "lundi"       : lambda: _last_weekday(0),
    "mardi"       : lambda: _last_weekday(1),
    "mercredi"    : lambda: _last_weekday(2),
    "jeudi"       : lambda: _last_weekday(3),
    "vendredi"    : lambda: _last_weekday(4),
    "samedi"      : lambda: _last_weekday(5),
    "dimanche"    : lambda: _last_weekday(6),
}


def _last_weekday(weekday: int) -> str:
    today = date.today()
    days_ago = (today.weekday() - weekday) % 7 or 7
    return (today - timedelta(days=days_ago)).isoformat()


def _infer_action(texte: str) -> str | None:
    """Déduit l'action depuis le texte si Groq a retourné action=null."""
    words = texte.lower().replace(",", " ").replace(".", " ").split()
    for word in words:
        if word in ACTION_KEYWORDS:
            return ACTION_KEYWORDS[word]
    return None


def _infer_culture(texte: str) -> str | None:
    """Extrait le légume depuis le texte si Groq a retourné culture=null."""
    t = texte.lower()
    # Chercher d'abord les expressions multi-mots (plus spécifiques)
    for cult in sorted(CULTURES_CONNUES, key=len, reverse=True):
        if cult in t:
            # Retourner au singulier
            return cult.rstrip("s") if cult.endswith("s") and len(cult) > 4 else cult
    return None


def _infer_date(texte: str) -> str | None:
    """Extrait la date depuis le texte si Groq a retourné date=null."""
    t = texte.lower()
    for mot, fn in TEMPORAL_MAP.items():
        if mot in t:
            return fn()
    return None


def parser_items(
    texte: str,
    ctx: Optional[TenantContext],
    parseur: Optional[Callable] = None,
    modele: Optional[Callable] = None,
) -> list:
    """[US-094 / CA1] Étage 0 de la saisie : grammaire déterministe, puis repli modèle.

    Un seul point de décision pour tous les chemins de saisie (texte, vocal,
    multi-lignes, PWA) — sans quoi la couverture mesurée dépendrait du canal
    emprunté, ce que l'arbitrage « la voix ne change rien » exclut.

    Peut lever `LLMIndisponibleError` — mais seulement quand le repli modèle a dû
    être tenté, jamais pour une forme couverte par la grammaire (CA12).
    """
    resultat = (parseur or parser_saisie)(texte, ctx)
    if resultat.reconnu:
        return resultat.items

    items = (modele or parse_commande)(texte, ctx=ctx)
    for item in items:
        if isinstance(item, dict):
            item.setdefault("origine_parsing", ORIGINE_LLM)
    return items


def reunir_recoltes(items: list[dict]) -> list[dict]:
    """[US-402 / CA7] « 6 betteraves, 1,5 kg » : le nombre (pieds ou bottes) et le poids de la même récolte ne
    font qu'un geste, qui porte les deux (`poids_recolte`, `unite_poids`). Lu sur les unités, jamais sur les mots."""
    def compte(unite) -> bool:
        return est_en_pieds(unite) or str(unite or "").strip().lower() in ("botte", "bottes")

    def cle(i: dict) -> tuple:
        return tuple(str(i.get(c) or "").strip().lower() for c in ("culture", "variete", "parcelle", "date"))

    def mesurable(i: dict) -> bool:
        return (isinstance(i, dict) and normalize_action(i.get("action")) == "recolte" and bool(i.get("culture"))
                and bool(i.get("quantite")) and not i.get("poids_recolte"))

    reunis: list[dict] = []
    for item in items:
        if mesurable(item):
            pese = en_kg(1, item.get("unite")) is not None
            jumeau = next((
                r for r in reunis if mesurable(r) and cle(r) == cle(item)
                and (compte(r.get("unite")) if pese
                     else compte(item.get("unite")) and en_kg(1, r.get("unite")) is not None)
            ), None)
            if jumeau is not None:
                poids, pieds = (item, jumeau) if pese else (jumeau, item)
                jumeau.update(quantite=pieds["quantite"], unite=pieds.get("unite") or "plants",
                              poids_recolte=poids["quantite"], unite_poids=poids["unite"])
                continue
        reunis.append(item)
    return reunis


def normaliser_items(items: list, texte_original: str = "") -> list:
    """
    Normalise la réponse Groq :
    1. Si action=null → inférence depuis le texte original
    2. Si culture/quantite sont des listes → explosion en objets séparés
    """
    normalized = []
    for item in items:
        # ── Inférence des champs null depuis le texte original ───────────────
        item = dict(item)
        if texte_original:
            if item.get("action") is None:
                inferred = _infer_action(texte_original)
                if inferred:
                    item["action"] = inferred
                    log.info(f"🔧 ACTION INFÉRÉE  : '{inferred}'")
            if item.get("culture") is None:
                action = item.get("action","")
                if action not in {"arrosage","desherbage","fertilisation"}:
                    inferred = _infer_culture(texte_original)
                    if inferred:
                        item["culture"] = inferred
                        log.info(f"🔧 CULTURE INFÉRÉE : '{inferred}'")
            if item.get("date") is None:
                # N'inférer la date que si le texte source contient un mot temporel explicite
                if texte_original and any(m in texte_original.lower() for m in TEMPORAL_MAP):
                    inferred = _infer_date(texte_original)
                    if inferred:
                        item["date"] = inferred
                        log.info(f"🔧 DATE INFÉRÉE    : '{inferred}'")

        # [US-199 / CA1, CA2] poquets / ml : l'unité dite par le modèle (« trou »,
        # « mètre ») prend la forme normalisée dès le récapitulatif, la même que
        # celle du chemin déterministe — jamais une forme brute à confirmer puis
        # réécrite à l'enregistrement.
        action_item = normalize_action(item.get("action"))
        if action_item == "semis" and texte_original:
            unite_semis = _normalize_unite_semis(item.get("unite"), texte_original)
            if unite_semis in UNITES_IMPLANTATION:
                item["unite"] = unite_semis
        else:
            unite_impl = normaliser_unite_implantation(item.get("unite"), action_item)
            if unite_impl:
                item["unite"] = unite_impl

        culture  = item.get("culture")
        quantite = item.get("quantite")

        # Cas normal : culture est une string → pas de transformation
        if not isinstance(culture, list):
            normalized.append(item)
            continue

        # Cas Groq défaillant : culture est une liste
        log.warning(f"⚠️  NORMALISATION  : Groq a retourné des listes, explosion en {len(culture)} objets")
        for i, cult in enumerate(culture):
            new_item = dict(item)
            new_item["culture"] = cult
            if isinstance(quantite, list) and i < len(quantite):
                new_item["quantite"] = quantite[i]
            elif isinstance(quantite, list):
                new_item["quantite"] = None
            normalized.append(new_item)

    return reunir_recoltes(normalized)
