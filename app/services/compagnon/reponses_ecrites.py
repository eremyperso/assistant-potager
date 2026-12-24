"""
app/services/compagnon/reponses_ecrites.py — Les autres réponses que l'application écrit [US-342]
===================================================================================================

Relecture du porteur du 29/11/2026, même principe que l'arrosage et la saison :

- une demande **trop vague** (« ajouter parcelle ») : on demande ce qu'il veut, sans appeler le modèle ;
- une **carte qui en remplace une autre** : la réponse dit qu'elle corrige, et que l'ancienne est annulée ;
- une culture **sans fiche de conseils** : ce que le référentiel sait ; la boucle ajoute l'offre de complément ;
- une **carte** : la phrase qui l'accompagne vient du récapitulatif, jamais du modèle (« J'ai noté » avant l'accord) ;
- « **comment ajouter une parcelle ?** » : la marche à suivre, sans lien ni modèle ;
- le texte du modèle perd ses **conseils généraux** et ses chiffres de culture qu'aucune source ne porte.

Module pur : ni base, ni réseau, ni modèle.
"""
from __future__ import annotations

import re
from typing import Optional

from unidecode import unidecode

from app.services.compagnon.reponse_saison import culture_dite

# ── Demande trop vague ───────────────────────────────────────────────────────
_PARCELLE_VAGUE = re.compile(
    r"^\s*(?:ajout|ajouter|ajoute|creer|cree|nouvelle)(?: une?| d'une)?(?: nouvelle)? parcelle\s*[.!?]*\s*$")
QUESTION_PARCELLE = "Tu veux ajouter une nouvelle parcelle à ton potager, ou savoir comment on en crée une ?"


def demande_vague(phrase: str) -> Optional[str]:
    """La question à poser quand la phrase nomme une fonction sans dire si l'on veut l'utiliser ou la comprendre."""
    texte = unidecode(phrase or "").lower().replace("’", "'")
    return QUESTION_PARCELLE if _PARCELLE_VAGUE.match(texte) else None


# ── Une carte en remplace une autre ──────────────────────────────────────────
def _nombre(valeur) -> str:
    return str(int(valeur)) if isinstance(valeur, float) and valeur.is_integer() else str(valeur)


def _quantite(carte: dict) -> str:
    return " ".join(_nombre(v) for v in (carte.get("quantite"), carte.get("unite")) if v not in (None, ""))


def annonce_de_remplacement(ancienne: dict, nouvelle: dict) -> Optional[str]:
    """`None` si rien ne change. Même geste sur la même culture : on dit ce qui est corrigé ; sinon on dit quelle
    carte tombe."""
    champs = ("geste", "culture", "variete", "parcelle", "quantite", "unite", "date")
    if all(ancienne.get(c) == nouvelle.get(c) for c in champs):
        return None
    if (ancienne.get("geste"), ancienne.get("culture")) != (nouvelle.get("geste"), nouvelle.get("culture")):
        resume = ancienne.get("resume") or " · ".join(str(ancienne[c]) for c in ("geste", "culture") if ancienne.get(c))
        return (f"Cette carte remplace la précédente ({resume}), qui est annulée : rien n'est noté pour elle. "
                "Confirme la nouvelle carte.")
    changements = []
    if _quantite(ancienne) != _quantite(nouvelle):
        changements.append(f"{_quantite(nouvelle) or 'sans quantité'} au lieu de {_quantite(ancienne) or 'rien'}")
    for champ, nom in (("parcelle", "parcelle"), ("variete", "variété"), ("date", "date")):
        if ancienne.get(champ) != nouvelle.get(champ):
            avant = f" au lieu de {ancienne[champ]}" if ancienne.get(champ) else ""
            changements.append(f"{nom} {nouvelle.get(champ) or 'non précisée'}{avant}")
    return f"Je corrige : {', '.join(changements)}. La première carte est annulée. Confirme la nouvelle."


# ── Culture sans fiche de conseils ───────────────────────────────────────────
_VEUT_CULTIVER = re.compile(r"\bcultiv|\bconseils?\b|\bfaire pousser\b|\bcomment\b.{0,30}\b(?:plant|sem)")
_PHASES = {"semis_pepiniere": ("Semer en pépinière", "pepiniere"), "semis_pleine_terre": ("Semer en place", "pleine_terre"),
           "plantation": ("Planter", "plantation"), "recolte": ("Récolter", "recolte")}
_ETAPES = {"levee": "Levée", "recolte": "Du semis à la récolte", "repiquage": "Du semis au repiquage",
           "plantation_recolte": "De la plantation à la récolte"}


def fiche_absente(phrase: str, donnees: dict) -> Optional[str]:
    """La réponse à « comment cultiver X ? » quand X n'a pas de fiche : ce que le référentiel en sait. La façon de
    renseigner une culture dans l'application ne se dit qu'à qui la demande (`chercher_connaissance`)."""
    referentiel = donnees.get("referentiel") or {}
    culture = str(referentiel.get("culture") or donnees.get("culture") or "")
    texte = unidecode(phrase or "").lower()
    if not (donnees.get("fiche_absente") and culture and _VEUT_CULTIVER.search(texte) and culture_dite(phrase, culture)):
        return None
    lignes = [f"- Famille : {referentiel['famille']}"] if referentiel.get("famille") else []
    lignes += [f"- {_PHASES[f['phase']][0]} : {f['fenetre']}" for f in referentiel.get("fenetres") or []
               if f.get("phase") in _PHASES and f.get("fenetre") not in (None, "", "—")]
    lignes += [f"- {_ETAPES[d['etape']]} : {d['duree']}" for d in referentiel.get("durees") or []
               if d.get("etape") in _ETAPES and d.get("duree") and d["duree"] not in ("non renseigné", "—")]
    blocs = [f"L'application n'a pas de fiche de conseils pour cette culture : {culture}."]
    blocs.append("Voici ce que son référentiel en sait pour ta zone :\n" + "\n".join(lignes) if lignes
                 else "Son référentiel n'a ni période ni durée pour ta zone.")
    return "\n\n".join(blocs)


# ── Compléter hors de l'application (porteur, 23/12/2026) ────────────────────
OFFRE_COMPLEMENT = ("Veux-tu que je complète avec mes connaissances générales ? Elles ne sont pas validées par "
                    "l'application.")
AVERTISSEMENT_COMPLEMENT = ("⚠️ Non validé par l'application : ce qui suit vient de mes connaissances générales, à "
                            "vérifier avant d'agir.")


def rien_sur_la_culture(donnees) -> bool:
    """La lecture dit que la culture n'a pas de fiche, ou n'est pas dans le référentiel : un fait lu, pas la phrase."""
    return isinstance(donnees, dict) and bool(donnees.get("fiche_absente") or donnees.get("culture_connue") is False
                                              or donnees.get("verdict") == "culture_inconnue")


# ── La carte ─────────────────────────────────────────────────────────────────
_DATE_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")


def phrase_de_carte(recapitulatif: list) -> Optional[str]:
    """Ce qui est préparé, tel que la carte le porte, et que rien n'est noté avant la confirmation."""
    lignes = [_DATE_ISO.sub(r"le \3/\2/\1", str(l["resume"]))
              for l in recapitulatif or [] if isinstance(l, dict) and l.get("resume")]
    if not lignes:
        return None
    prepare = f"J'ai préparé : {lignes[0]}." if len(lignes) == 1 else "J'ai préparé :\n" + "\n".join(f"- {l}" for l in lignes)
    return f"{prepare}\nRien n'est noté avant ta confirmation."


# ── « Comment ajouter une parcelle ? » ───────────────────────────────────────
_COMMENT_AJOUTER_UNE_PARCELLE = re.compile(
    r"\b(?:comment|comen|coment)\b[^.?!]{0,30}\b(?:ajout\w*|cre\w*)\b[^.?!]{0,20}\b(?:parcelle|planche)s?\b")
#: Suit l'écran « Plan » de la PWA (US-333) ; la fiche `parcelles-et-plan.md` dit la même chose.
EXPLICATION_PARCELLE = (
    "Pour ajouter une parcelle :\n"
    "- sur ordinateur ou tablette : ouvre « Plan », puis « Modifier le plan » ; sous « Nouvelle parcelle », choisis "
    "planche, bac, pépinière ou serre, et touche « Confirmer » sur la carte de Gaston ;\n"
    "- ou dis-le au compagnon dans Telegram : « crée une parcelle planche 9 » (elle sera à placer sur le plan).\n"
    "L'éditeur du plan n'existe pas sur téléphone, ni pour un membre en lecture seule.")


def explication_de_fonction(phrase: str) -> Optional[str]:
    texte = unidecode(phrase or "").lower().replace("’", "'")
    return EXPLICATION_PARCELLE if _COMMENT_AJOUTER_UNE_PARCELLE.search(texte) else None


# ── Conseils et chiffres sans source ─────────────────────────────────────────
_CONSEIL_GENERAL = re.compile(
    r"conseils?\s+g[ée]n[ée]ra(?:l|ux)\b|\(?hors application\)?|ce que je peux (?:te )?dire en g[ée]n[ée]ral",
    re.IGNORECASE)
#: Un chiffre porteur d'une unité : la même définition que le contrôle de la mesure.
_CHIFFRE_UNITE = re.compile(
    r"(\d+(?:[.,]\d+)?)(?:\s*(?:à|a|-|–)\s*(\d+(?:[.,]\d+)?))?\s*"
    r"(°\s*c|°|degr[ée]s?|cm|mm|m²|m2|%|jours?|semaines?|mois|heures?|h\b|litres?|kg)(?![a-zà-ÿ0-9])", re.IGNORECASE)
RIEN_DE_SOURCE = "L'application n'a rien de sourcé à te donner là-dessus."


def _nombres(texte: str) -> set:
    return {float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", texte or "")}


def sans_conseil_non_source(texte: str, sources: str, *, garder_conseils: bool = False) -> str:
    """Coupe à partir d'un « conseil général », puis retire chaque phrase dont un chiffre ne figure dans aucune source
    (lectures de la conversation, paroles du jardinier). Le texte intact est rendu tel quel."""
    connus = _nombres(sources)

    def sourcee(phrase: str) -> bool:
        return all({float(v.replace(",", ".")) for v in m.groups()[:2] if v} <= connus
                   for m in _CHIFFRE_UNITE.finditer(phrase))

    gardees, retire = [], False
    for ligne in (texte or "").split("\n"):
        if not garder_conseils and _CONSEIL_GENERAL.search(ligne):
            retire = True
            break
        phrases = re.split(r"(?<=[.!?])\s+", ligne)
        bonnes = [p for p in phrases if sourcee(p)]
        if len(bonnes) != len(phrases):
            retire = True
            if not bonnes:
                continue
            ligne = " ".join(bonnes)
        gardees.append(ligne)
    if not retire:
        return texte
    # Un titre ou une annonce dont la suite est partie n'annonce plus rien.
    while gardees and (not gardees[-1].strip() or gardees[-1].rstrip().rstrip("*").rstrip().endswith(":")):
        gardees.pop()
    return re.sub(r"\n{3,}", "\n\n", "\n".join(gardees)).strip() or RIEN_DE_SOURCE


def recolte_ou_repiquage(donnees: dict, demandes: set[str]) -> str:
    """« Que dois-je récolter ou repiquer ? » : les récoltes s'il y en a, sinon les semis à repiquer, sinon rien —
    ni plantation ni placement sur le plan (porteur, 23/12/2026)."""
    for cle, demande, titre in (("recoltes", "recolter", "À récolter :"),
                                ("semis_a_repiquer", "repiquer", "À repiquer (levés, pas encore en godet) :")):
        if demande in demandes and donnees.get(cle):
            return "\n".join([titre, *donnees[cle]])
    rien = [mot for demande, mot in (("recolter", "récolter"), ("repiquer", "repiquer")) if demande in demandes]
    return f"Rien à {' ni à '.join(rien)} pour le moment."


# ── Ne pas répéter ───────────────────────────────────────────────────────────
SANS_REPONSE_POSSIBLE = "Pas de souci : tu me diras quand tu auras pu regarder."


def _phrases(ligne: str) -> list[str]:
    return re.split(r"(?<=[.!?])\s+", ligne)


def _est_question(phrase: str) -> bool:
    return phrase.rstrip(" *_»").endswith("?")


def _mots_pleins(phrase: str) -> set[str]:
    return {m.rstrip("s") for m in re.findall(r"[a-z]{3,}", unidecode(phrase).lower())} - {
        "est", "que", "qui", "quel", "quelle", "les", "des", "une", "sur", "dan", "ton", "tes", "ta", "elle", "plu", "pour"}


def _filtrer(texte: str, garder) -> str:
    """Le texte sans les phrases écartées ; une annonce (« dis-moi : ») dont la suite est partie part avec elle."""
    gardees: list[str] = []
    retire = False
    for ligne in texte.split("\n"):
        phrases = _phrases(ligne)
        bonnes = [p for p in phrases if garder(p)]
        if len(bonnes) == len(phrases):
            if retire and gardees and ligne.strip() and gardees[-1].rstrip(" *").endswith(":") and not re.match(
                    r"\s*(?:[-•*]|\d+[.)])\s", ligne):
                gardees.pop()
            if ligne.strip():
                retire = False
            gardees.append(ligne)
            continue
        retire = True
        if any(p.strip(" *_-•") for p in bonnes):
            gardees.append(" ".join(bonnes))
    if gardees == texte.split("\n"):
        return texte
    while gardees and (not gardees[-1].strip() or gardees[-1].rstrip(" *").endswith(":")):
        gardees.pop()
    return re.sub(r"\n{3,}", "\n\n", "\n".join(gardees)).strip()


def sans_question_deja_posee(texte: str, reponses: tuple[str, ...]) -> str:
    """Le jardinier vient de dire qu'il ne sait pas : une question déjà posée, même tournée autrement, ne revient pas."""
    posees = [m for r in reponses for l in r.split("\n") for p in _phrases(l) if _est_question(p)
              for m in [_mots_pleins(p)] if m]

    def garder(phrase: str) -> bool:
        mots = _mots_pleins(phrase)
        return not (_est_question(phrase) and mots and any(len(mots & q) >= 0.6 * min(len(mots), len(q)) for q in posees))

    return _filtrer(texte, garder) or SANS_REPONSE_POSSIBLE


def sans_question(texte: str) -> str:
    """L'application ajoute son offre : c'est la seule question de la réponse, un « oui » ne doit répondre qu'à elle."""
    return _filtrer(texte, lambda p: not _est_question(p))


def sans_redite(texte: str, reponses: tuple[str, ...]) -> str:
    """Le texte sans les lignes que le jardinier a déjà lues mot pour mot."""
    lignes = [l for l in texte.split("\n") if not l.strip() or not any(l.strip() in r for r in reponses)]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lignes)).strip()
