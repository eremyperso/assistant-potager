"""
app/services/compagnon/reponses_ecrites.py — Les autres réponses que l'application écrit [US-342]
===================================================================================================

Relecture du porteur du 29/11/2026, même principe que l'arrosage et la saison :

- une **carte qui en remplace une autre** : la réponse dit qu'elle corrige, et que l'ancienne est annulée ;
- une culture **inconnue** : l'application le dit, d'après la lecture ; la boucle ajoute l'offre de complément ;
- une **carte** : la phrase qui l'accompagne vient du récapitulatif, jamais du modèle (« J'ai noté » avant l'accord) ;
- le texte du modèle perd ses **conseils généraux** et ses chiffres de culture qu'aucune source ne porte ;
- un **complément** accepté perd toute phrase qui porte un nombre, ou une autre culture, que rien ne source.

Ni base, ni réseau, ni modèle : seuls les noms de cultures viennent d'un fichier du dépôt, lu une fois.
"""
from __future__ import annotations

import json
import logging
import re
from functools import lru_cache
from pathlib import Path
from typing import Optional

from unidecode import unidecode

from app.services.compagnon.reponse_saison import culture_dite

log = logging.getLogger("potager")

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
_PHASES = {"semis_pepiniere": ("Semer en pépinière", "pepiniere"), "semis_pleine_terre": ("Semer en place", "pleine_terre"),
           "plantation": ("Planter", "plantation"), "recolte": ("Récolter", "recolte")}
_ETAPES = {"levee": "Levée", "recolte": "Du semis à la récolte", "repiquage": "Du semis au repiquage",
           "plantation_recolte": "De la plantation à la récolte"}


def savoir_sans_fiche(donnees: dict) -> str:
    """Ce qui est sûr quand la fiche manque : le référentiel si la culture y est, sinon rien."""
    referentiel = donnees.get("referentiel") or {}
    culture = str(referentiel.get("culture") or donnees.get("culture") or donnees.get("culture_dite") or "")
    if culture_inconnue(donnees):
        return f"L'application ne connaît pas encore cette culture{f' : {culture}' if culture else ''}."
    if not donnees.get("fiche_absente") or not culture:
        return f"L'application n'a pas de fiche sur cette culture{f' : {culture}' if culture else ''}."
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
#: Rien n'a passé le filtre : sans avertissement, il n'y a rien à vérifier.
COMPLEMENT_VIDE = "Je n'ai rien de plus à t'apprendre sur cette culture."


def culture_inconnue(donnees) -> bool:
    """La lecture dit que la culture n'est pas dans le référentiel ; `voir_calendrier` le dit dans son bloc `situation`."""
    return isinstance(donnees, dict) and (
        donnees.get("culture_connue") is False or donnees.get("verdict") == "culture_inconnue"
        or culture_inconnue(donnees.get("situation")))


def rien_sur_la_culture(donnees) -> bool:
    """La lecture dit que la culture n'a pas de fiche, ou n'est pas dans le référentiel : un fait lu, pas la phrase."""
    return culture_inconnue(donnees) or isinstance(donnees, dict) and bool(donnees.get("fiche_absente"))


def lecture_utile(nom: str, arguments: dict, donnees) -> bool:
    """Cette lecture peut-elle porter une réponse sur la culture ? Une recherche de jardinage sans culture reconnue rend
    des passages sur d'autres cultures : ils ne sourcent rien."""
    if rien_sur_la_culture(donnees):
        return False
    if nom != "chercher_connaissance":
        return True
    return isinstance(donnees, dict) and bool(donnees.get("passages")) and bool(
        donnees.get("culture") or arguments.get("domaine") in ("application", "carnet"))


#: Contrôle de la SORTIE du modèle : il nomme ses connaissances générales, donc il propose ou commence un complément.
_CONNAISSANCES_GENERALES = re.compile(r"connaissances?\s+g[ée]n[ée]rales?", re.IGNORECASE)
_CONSEILS_GENERAUX = re.compile(r"conseils?\s+g[ée]n[ée]ra(?:l|ux)\b", re.IGNORECASE)
_PROPOSE = re.compile(r"\bsi tu (?:veux|le souhaites)\b|\bdis-(?:le|moi)\b", re.IGNORECASE)


def _offre_du_modele(phrase: str) -> bool:
    return bool((_est_question(phrase) or _PROPOSE.search(phrase))
                and (_CONNAISSANCES_GENERALES.search(phrase) or _CONSEILS_GENERAUX.search(phrase)))


def complement_evoque(texte: str) -> bool:
    """Le modèle propose lui-même le complément, ou le commence sans attendre."""
    return bool(_CONNAISSANCES_GENERALES.search(texte or "")) or any(
        _offre_du_modele(p) for l in (texte or "").split("\n") for p in _phrases(l))


def sans_offre_du_modele(texte: str) -> str:
    """Seule l'application propose le complément, avec son texte exact : c'est lui que le tour suivant reconnaît."""
    return _filtrer(texte, lambda p: not (_offre_du_modele(p) or p.strip() == OFFRE_COMPLEMENT.split(" ? ", 1)[1]))


# ── La carte ─────────────────────────────────────────────────────────────────
_DATE_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")


def sans_dates(texte: str) -> str:
    return _DATE_ISO.sub(" ", str(texte))


def _dates_lisibles(texte: str) -> str:
    return _DATE_ISO.sub(r"le \3/\2/\1", str(texte))


def phrase_de_carte(recapitulatif: list) -> Optional[str]:
    """Ce qui est préparé, tel que la carte le porte, et que rien n'est noté avant la confirmation."""
    commande = any(isinstance(l, str) for l in recapitulatif or [])     # [US-344] « Sud : 2 rangs → 3 rangs »
    lignes = [_dates_lisibles(l if isinstance(l, str) else l["resume"])
              for l in recapitulatif or [] if l and (isinstance(l, str) or isinstance(l, dict) and l.get("resume"))]
    if not lignes:
        return None
    prepare = f"J'ai préparé : {lignes[0]}." if len(lignes) == 1 else "J'ai préparé :\n" + "\n".join(f"- {l}" for l in lignes)
    return f"{prepare}\nRien n'est {'fait' if commande else 'noté'} avant ta confirmation."


def commande_remplacee(anciennes: list) -> str:
    """[US-344] La commande qui attendait et que cette carte remplace."""
    return f"Elle remplace la précédente ({' ; '.join(str(a) for a in anciennes)}), qui est annulée."


def phrase_de_decision(donnees: dict) -> str:
    """[US-344 / CA4] Le compte rendu d'une carte confirmée ou abandonnée par une phrase, tel que le bouton le dirait,
    suivi de ce qui a été écrit."""
    texte = str(donnees.get("texte") or "").strip()
    ecrits = [_dates_lisibles(e["resume"]) for e in donnees.get("enregistres") or () if e.get("resume")]
    return f"{texte} : {' ; '.join(ecrits)}." if texte and ecrits and not donnees.get("erreur") else texte


# ── Conseils et chiffres sans source ─────────────────────────────────────────
_CONSEIL_GENERAL = re.compile(
    r"conseils?\s+g[ée]n[ée]ra(?:l|ux)\b|\(?hors application\)?|ce que je peux (?:te )?dire en g[ée]n[ée]ral|"
    r"connaissances?\s+g[ée]n[ée]rales?",
    re.IGNORECASE)
#: Un chiffre porteur d'une unité : la même définition que le contrôle de la mesure.
_CHIFFRE_UNITE = re.compile(
    r"(\d+(?:[.,]\d+)?)(?:\s*(?:à|a|-|–)\s*(\d+(?:[.,]\d+)?))?\s*"
    r"(°\s*c|°|degr[ée]s?|cm|mm|m²|m2|%|jours?|semaines?|mois|heures?|h\b|litres?|kg)(?![a-zà-ÿ0-9])", re.IGNORECASE)
RIEN_DE_SOURCE = "L'application n'a rien de sourcé à te donner là-dessus."


def _nombres(texte: str) -> set:
    return {float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", texte or "")}


def sans_conseil_non_source(texte: str, sources: str) -> str:
    """Coupe à partir d'un « conseil général », puis retire chaque phrase dont un chiffre ne figure dans aucune source
    (lectures de la conversation, paroles du jardinier). Le texte intact est rendu tel quel."""
    connus = _nombres(sources)

    def sourcee(phrase: str) -> bool:
        return all({float(v.replace(",", ".")) for v in m.groups()[:2] if v} <= connus
                   for m in _CHIFFRE_UNITE.finditer(phrase))

    gardees, retire = [], False
    for ligne in (texte or "").split("\n"):
        if _CONSEIL_GENERAL.search(ligne):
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
    while gardees and (not gardees[-1].strip(" -") or gardees[-1].rstrip().rstrip("*").rstrip().endswith(":")):
        gardees.pop()
    return re.sub(r"\n{3,}", "\n\n", "\n".join(gardees)).strip() or RIEN_DE_SOURCE


# ── Le complément : aucun nombre, aucune autre culture sans source (porteur, 23/12/2026) ─────────────────────────────
_EN_LETTRES = {"deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10,
               "onze": 11, "douze": 12, "treize": 13, "quatorze": 14, "quinze": 15, "seize": 16, "vingt": 20,
               "trente": 30, "quarante": 40, "cinquante": 50, "soixante": 60, "cent": 100, "mille": 1000,
               "dizaine": 10, "douzaine": 12, "quinzaine": 15, "vingtaine": 20, "trentaine": 30, "centaine": 100,
               "½": .5, "¼": .25, "¾": .75, "⅓": 1 / 3, "⅔": 2 / 3}
_ORDINAUX = {"deuxi": 2, "troisi": 3, "quatri": 4, "cinqui": 5, "sixi": 6, "septi": 7, "huiti": 8, "neuvi": 9, "dixi": 10}
_VALEUR = rf"\d+(?:[.,]\d+)?|(?:{'|'.join(_ORDINAUX)})[èe]me|(?:une\s+)?(?:{'|'.join(_EN_LETTRES)})(?!-?[a-zà-ÿ])|(?<!\w)une?(?=\s)"
#: Une valeur (chiffres, lettres, fraction, rang), parfois un intervalle, puis le mot qu'elle compte.
_NOMBRE = re.compile(
    rf"(?<![^\W_])({_VALEUR})(?:(?:er|[èe]re|[èe]?me|e|nde?)s?(?![a-zà-ÿ]))?"
    rf"(?:\s*(?:à|a|ou|et|x|×|/|-|–|—)\s*({_VALEUR})(?:(?:er|[èe]re|[èe]?me|e|nde?)s?(?![a-zà-ÿ]))?)?"
    r"[^\S\n]*[*_]*[^\S\n]*(?:d['’e]\s*)?(°\s*c?|%|[a-zà-ÿœ]+[²2]?)?", re.IGNORECASE)
_NUMERO_DE_LISTE = re.compile(r"(?m)^\s*\d+[.)]\s+")
#: « un », « une » ne sont des nombres que devant une mesure ; « neuf » est surtout un adjectif.
_MESURES = {"mm", "cm", "m", "millimetre", "centimetre", "metre", "litre", "kilo", "kg", "gramme", "degre", "semaine",
            "moi", "an", "annee", "heure"}
_COMPTES = _MESURES | {"jour", "foi", "feuille", "graine", "plant", "pied", "rang"}
_MOTS_OUTILS = set("et ou est sont se s pour dans en par sur de du des a au aux puis avec sans si qui que ne n le la les "
                   "l y il elle avant apres quand lorsque mais car donc dont des chaque afin".split())


def _valeur(brut: str) -> float:
    brut = brut.lower().split()[-1]
    if brut[0].isdigit():
        return float(brut.replace(",", "."))
    return next((v for debut, v in _ORDINAUX.items() if brut.startswith(debut)), _EN_LETTRES.get(brut, 1))


def nombres_comptes(texte: str) -> dict[tuple[float, str], str]:
    """Chaque nombre avec ce qu'il compte, (4, « feuille »), et l'extrait où il est écrit. « 4 à 8 jours » ne source pas
    « 4 feuilles ». En lettres, seulement devant ce qu'il compte : « coupe en deux », « entre deux pluies » n'en sont pas."""
    texte = _NUMERO_DE_LISTE.sub("", texte or "").lower()
    trouves: dict[tuple[float, str], str] = {}
    for m in _NOMBRE.finditer(texte):
        bruts = [v for v in m.groups()[:2] if v]
        brut = m.group(3) or ""
        mot = "°" if brut.startswith(("°", "degr")) else unidecode(brut)
        suite = texte[m.end():].split(None, 1)[:1]
        if mot == "pour" and suite and suite[0].startswith("cent"):
            mot = "%"
        elif mot not in _MOTS_OUTILS:
            mot = mot.rstrip("sx") or mot
        mesure = mot in _MESURES or mot == "foi" and suite == ["par"]   # « une fois par semaine », pas « une fois levé »
        if not any(v[0].isdigit() or v[0] in "½¼¾⅓⅔" for v in bruts):
            avant = texte[:m.start()].rstrip().rsplit(" ", 1)[-1].strip("('’*_")
            if (not mot or mot in _MOTS_OUTILS
                    or (len(bruts) == 1 and (
                        (bruts[0] in ("un", "une") and not mesure)
                        or (bruts[0] == "neuf" and mot not in _COMPTES)
                        or avant == "entre"
                        or (bruts[0] == "deux" and avant in ("les", "des", "ces", "aux")
                            and not mot.startswith(("premi", "derni")))))):
                continue
        for v in bruts:
            trouves[(_valeur(v), mot)] = m.group(0).strip(" *_-")
    return trouves


_REFERENTIEL = Path(__file__).resolve().parents[3] / "data" / "referentiel" / "cultures_redaction_interne.json"
#: Mots courants, ou absentes du fichier. « souci » se lit dans « pas de souci ».
_CULTURES_AMBIGUES = {"souci", "mesclun"}
_CULTURES_EN_PLUS = ("pois", "piment", "fraisier", "framboisier", "patate")
#: Deux noms d'une même plante, ou le genre et l'espèce : citer l'un pour l'autre n'est pas parler d'une autre culture.
_MEMES_CULTURES = (("salade", "laitue", "mesclun", "chicoree", "endive"), ("pomme de terre", "patate"),
                   ("fraise", "fraisier"), ("framboise", "framboisier"), ("cornichon", "concombre"),
                   ("salsifis", "scorsonere"), ("poivron", "piment"),
                   ("courge", "citrouille", "potiron", "potimarron", "butternut", "giraumon", "hubbard", "patisson"))


@lru_cache(maxsize=1)
def _cultures() -> tuple[str, ...]:
    try:
        contenu = json.loads(_REFERENTIEL.read_text(encoding="utf-8"))
        noms = {str(c["culture"]) for cle in ("cultures_attributs", "cultures_calendriers") for c in contenu[cle]}
    except (OSError, ValueError, KeyError) as erreur:
        log.warning("[G2] Référentiel des cultures illisible, liste courte : %s", erreur)
        noms = {n for groupe in _MEMES_CULTURES for n in groupe} | {"tomate", "haricot", "carotte", "oignon", "chou", "ail"}
    return tuple(sorted((noms | set(_CULTURES_EN_PLUS)) - _CULTURES_AMBIGUES))


def _cultures_dites(texte: str) -> set[str]:
    # « se mange en salade » n'est pas la culture ; « maïs » sans accent est « mais », ou « mai ».
    texte = re.sub(r"\ben salades?\b", " ", texte or "", flags=re.IGNORECASE)
    return {c for c in _cultures() if culture_dite(texte, c)} | ({"maïs"} if re.search(r"\bmaïs\b", texte.lower()) else set())


def autres_cultures(phrase: str, permis: str) -> set[str]:
    """Les cultures que la phrase cite et que `permis` (lectures, paroles, culture demandée) ne nomme pas, ni sous un
    autre nom."""
    admises = _cultures_dites(permis)
    mots = {m for c in admises for m in unidecode(c).lower().replace("-", " ").split() if len(m) > 3} - {"petit", "terre"}
    for groupe in _MEMES_CULTURES:
        if any(culture_dite(c, nom) for c in admises for nom in groupe):
            mots |= set(groupe)
    return {c for c in _cultures_dites(phrase) - admises
            if not any(culture_dite(c, m) or culture_dite(m, c) for m in mots)}


_PUCE = re.compile(r"^(\s*)(?:[-•*]|\d+[.)])\s+")
_PARENTHESE = re.compile(r"[^\S\n]*\([^()]*\)")
_ETIQUETTE = re.compile(r"^\*\*[^*]+\*\*\s*:\s*|^\*\*[^*]+:\*\*\s*")


def _est_un_titre(ligne: str) -> bool:
    nu = _PUCE.sub("", ligne).strip()
    return nu.startswith("#") or nu.rstrip("* ").endswith(":") or bool(re.fullmatch(r"\*\*[^*]+[^*.!?…]\*\*", nu))


def _sans_titre_orphelin(lignes: list[Optional[str]]) -> str:
    """`None` : une ligne retirée. Un titre dont la suite est partie n'annonce plus rien."""
    gardees: list[str] = []
    retiree, suivante = False, None
    for ligne in reversed(lignes):
        if ligne is None:
            retiree = True
        elif not ligne.strip(" -"):
            gardees.append(ligne)
        elif not (retiree and _est_un_titre(ligne) and (suivante is None or _est_un_titre(suivante))):
            gardees.append(ligne)
            retiree, suivante = False, ligne
    return re.sub(r"\n{3,}", "\n\n", "\n".join(reversed(gardees))).strip().rstrip(" -\n")


def complement_sans_invention(texte: str, sources: str, demande: str = "") -> str:
    """Le complément sans les phrases qui portent un nombre, ou une autre culture, absents de `sources` (paroles du
    jardinier, lectures utiles). `demande` : la culture visée, telle que le modèle l'a passée à l'outil. Peut être vide."""
    connus = nombres_comptes(sources).keys()
    permis = f"{sources} {demande}"

    def sourcee(phrase: str) -> bool:
        return nombres_comptes(phrase).keys() <= connus and not autres_cultures(phrase, permis)

    lignes: list[Optional[str]] = []
    for ligne in sans_offre_du_modele((texte or "").replace(AVERTISSEMENT_COMPLEMENT, "")).split("\n"):
        # Une précision entre parenthèses part seule : le reste de la phrase tient sans elle.
        ligne = _PARENTHESE.sub(lambda m: m.group(0) if sourcee(m.group(0)) else "", ligne)
        puce = _PUCE.match(ligne)
        corps = ligne[puce.end():] if puce else ligne
        phrases = _phrases(corps)
        bonnes = [p for p in phrases if sourcee(p)]
        if len(bonnes) != len(phrases):
            etiquette = _ETIQUETTE.match(corps)
            reste = " ".join(bonnes)
            if not reste.strip(" *_-•"):
                lignes.append(None)
                continue
            if etiquette and bonnes[0] != phrases[0]:
                reste = etiquette.group(0) + reste
            if reste.count("**") % 2:
                reste = reste.replace("**", "")
            ligne = (ligne[:puce.end()] if puce else "") + reste
        lignes.append(ligne)
    if None in lignes:      # une liste numérotée trouée se lit mal
        lignes = [l if l is None else re.sub(r"^(\s*)\d+[.)]\s+", r"\1- ", l) for l in lignes]
    return _sans_titre_orphelin(lignes)


def recolte_ou_repiquage(donnees: dict, demandes: set[str]) -> str:
    """« Que dois-je récolter ou repiquer ? » : les récoltes s'il y en a, sinon les semis à repiquer, sinon rien —
    ni plantation ni placement sur le plan (porteur, 23/12/2026)."""
    for cle, demande, titre in (("recoltes", "recolter", "À récolter :"),
                                ("semis_a_repiquer", "repiquer", "À repiquer (levés, pas encore en godet) :")):
        if demande in demandes and donnees.get(cle):
            return "\n".join([titre, *donnees[cle]])
    rien = [mot for demande, mot in (("recolter", "récolter"), ("repiquer", "repiquer")) if demande in demandes]
    return f"Rien à {' ni à '.join(rien)} pour le moment."


# ── Un écran ou un bouton qui n'existe pas ───────────────────────────────────
#: Les écrans, onglets et boutons réels, tels que la PWA les écrit (`frontend/src`) ; un test le vérifie.
NOMS_DE_L_APPLICATION = (
    "Tableau de bord", "Vue d'ensemble", "Statistiques", "Plan", "Modifier le plan", "Nouvelle parcelle", "Cultures",
    "Au potager", "Catalogue", "Ajouter à mon potager", "Suivi", "Référence", "Pépinière", "Parcours", "Semer", "Lots",
    "Saison", "Ma saison", "Journal", "Plus", "Noter", "Noter la levée", "Confirmer", "Corriger", "Abandonner",
    "J'y pense", "Aide de la vue", "Paramètres", "Paramètres du potager", "Identité", "Membres", "Ville", "Localiser", "Gaston")
SANS_CHEMIN = "Je ne trouve pas où cela se ferait dans l'application."
_NOM_MIS_EN_AVANT = re.compile(r"\*\*([^*\n]{2,80})\*\*|«\s*([^»\n]{2,60}?)\s*»|“([^”\n]{2,60})”|\"([^\"\n]{2,60})\"")
_SORTE_D_ECRAN = r"(?:écran|onglet|bouton|menu|tuile)s?"
_AVANT_UN_ECRAN = re.compile(rf"(?:\b{_SORTE_D_ECRAN}|[>›]\s*(?:{_SORTE_D_ECRAN})?)\s*$", re.IGNORECASE)
_APRES_UN_ECRAN = re.compile(r"\s*[>›]")


def _nom_nu(nom: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", unidecode(nom).lower()).strip()


def _noms_mis_en_avant(texte: str) -> set[str]:
    """Dans les lectures (du JSON) : chaque forme à part, un nom en gras est souvent lui-même entre guillemets."""
    formes = (r"\*\*([^*\n]{2,80})\*\*", r"«\s*([^»\n]{2,60}?)\s*»", r"“([^”\n]{2,60})”", r'(?="([^"\n]{2,60})")')
    return {_nom_nu(m) for forme in formes for nom in re.findall(forme, texte or "") for m in re.split(r"[>›]", nom)}


def _ecrans_cites(phrase: str) -> tuple[set[str], set[str]]:
    """Les noms donnés pour des écrans : précédés de « écran », « bouton »… et maillons d'un chemin (« **A** > **B** »)."""
    nommes: set[str] = set()
    chemin: set[str] = set()
    for m in _NOM_MIS_EN_AVANT.finditer(phrase):
        nom = next(g for g in m.groups() if g)
        if nom.startswith("/"):     # une commande Telegram
            continue
        maillons = re.split(r"\s[>›]\s", nom)
        avant = _AVANT_UN_ECRAN.search(phrase[:m.start()])
        if avant and avant.group(0).strip(" >›"):
            nommes |= {_nom_nu(x) for x in maillons}
        elif avant or len(maillons) > 1 or _APRES_UN_ECRAN.match(phrase[m.end():]):
            chemin |= {_nom_nu(x) for x in maillons}
    return nommes - {""}, chemin - {""}


def sans_chemin_invente(texte: str, sources: str) -> str:
    """Retire la phrase qui envoie vers un écran ou un bouton absent de l'application et des lectures, et la fin de sa
    ligne, qui en dépend. Un chemin passe aussi par une parcelle, une culture : là, un mot lu suffit. Un chemin faux
    fait de vrais noms n'est pas vu. Le texte intact est rendu tel quel."""
    connus = {_nom_nu(n) for n in NOMS_DE_L_APPLICATION} | _noms_mis_en_avant(sources)
    lu = f" {_nom_nu(sources)} "
    gardees, retire = [], False
    for ligne in (texte or "").split("\n"):
        phrases = _phrases(ligne)
        for i, phrase in enumerate(phrases):
            nommes, chemin = _ecrans_cites(phrase)
            if nommes - connus or any(f" {nom} " not in lu for nom in chemin - connus):
                retire, phrases = True, phrases[:i]
                break
        else:
            gardees.append(ligne)
            continue
        if any(p.strip(" *_-•") for p in phrases):
            gardees.append(" ".join(phrases))
    if not retire:
        return texte
    while gardees and (not gardees[-1].strip() or gardees[-1].rstrip(" *").endswith(":")):
        gardees.pop()
    return re.sub(r"\n{3,}", "\n\n", "\n".join(gardees)).strip() or SANS_CHEMIN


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
    """L'application ajoute son offre : c'est la seule question de la réponse, un « oui » ne doit répondre qu'à elle.
    La réserve qui suit l'offre, quand le modèle la recopie, part avec la question."""
    reserve = _mots_pleins(_phrases(OFFRE_COMPLEMENT)[-1])

    def garder(phrase: str) -> bool:
        mots = _mots_pleins(phrase)
        return not (_est_question(phrase) or (len(mots) > 1 and mots <= reserve))

    return _filtrer(texte, garder)


def _ligne_nue(ligne: str) -> str:
    return " ".join(re.sub(r"[*_•]", " ", ligne).split()).strip(" -")


def sans_fiche_recopiee(texte: str, fiche: str) -> str:
    """Contrôle de sortie : le texte reprend au moins la moitié des lignes d'une fiche déjà donnée, il les perd. En
    dessous, il cite une période pour répondre : il est rendu tel quel. Peut être vide."""
    donnees = {_ligne_nue(l) for l in fiche.split("\n")} - {""}
    lignes = (texte or "").split("\n")
    if not donnees or 2 * len(donnees & {_ligne_nue(l) for l in lignes}) < len(donnees):
        return texte
    return _sans_titre_orphelin([None if _ligne_nue(l) in donnees else l for l in lignes])


def sans_redite(texte: str, reponses: tuple[str, ...]) -> str:
    """Le texte sans les lignes que le jardinier a déjà lues mot pour mot."""
    lignes = [l for l in texte.split("\n") if not l.strip() or not any(l.strip() in r for r in reponses)]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lignes)).strip()
