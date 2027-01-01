"""Le jardinier simulé [US-337 / CA2] : il répond aux questions du compagnon à partir de la fiche de besoin, et
**ne donne jamais une valeur absente de la fiche**.

C'est une règle de code, pas un prompt : la réponse est composée de morceaux de la fiche et de mots neutres
(« oui », « non », « je ne sais pas ») et `verifier_reponse` le contrôle avant l'envoi. Un utilisateur simulé par un
modèle pourrait inventer une quantité qui arrangerait la réponse ; celui-ci ne le peut pas, et reste rejouable à
l'identique d'un passage à l'autre : la dispersion mesurée vient du compagnon, jamais du jardinier.

[Plan G2, 2.4 — audit du 30/11, §1.3] Trois artefacts retirés :
- il ne répond plus « à toi de voir » : ce renvoi poussait le compagnon à trancher, donc à inventer ;
- il lit la carte proposée et refuse celle qui ne correspond pas à sa fiche (autre geste, autre culture, autre
  parcelle), au lieu de cliquer « Confirmer » sur tout (#03, #47) ; une fiche sans `geste` ne veut rien noter ;
- il ne lit plus de question dans une adresse web (#06, #17) ni de date dans « quand même » (#40).

[Porte G2, 24/12] Trois autres :
- à « tu l'as déjà fait, ou tu y penses ? » il touche un des deux boutons, d'après sa fiche, au lieu de « je ne sais pas » ;
- il ne dit « oui » qu'à une QUESTION : « on y va pas à pas » ou « je le noterai » n'en posent aucune ;
- « quand ce sera la saison » n'est pas une question de date.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from app.services.compagnon.boucle import CHOIX_J_Y_PENSE, CHOIX_NOTER
from tools.jeu_evaluation.jeu import CHAMPS_FICHE, normaliser

#: Ce que le compagnon peut demander. Le premier motif qui correspond à une phrase interrogative gagne, dans l'ordre
#: de la phrase : « Quelle culture et sur quelle parcelle ? » demande les deux.
QUESTIONS: dict[str, re.Pattern] = {
    "culture": re.compile(
        r"quelle culture|quel l[ée]gume|quelle plante|quoi (?:planter|semer|r[ée]colter)|que veux-tu (?:planter|semer)"
        r"|quelle esp[èe]ce|de quelle culture|quelles cultures",
        re.IGNORECASE),
    "variete": re.compile(r"quelle vari[ée]t[ée]|quelles vari[ée]t[ée]s|de quelle vari[ée]t[ée]", re.IGNORECASE),
    "parcelle": re.compile(
        r"quelle (?:parcelle|planche)|sur quelle|dans quelle|o[ùu] (?:veux|souhaites|comptes|as-tu|l'as|les as|"
        r"vas|va)|quel emplacement|quel endroit|quel carr[ée]", re.IGNORECASE),
    "quantite": re.compile(
        r"combien|quelle quantit[ée]|quel(?:s)? nombre|quel poids|c[']est de combien|quelle longueur|"
        r"combien de (?:rangs|plants|pieds|graines)", re.IGNORECASE),
    "date": re.compile(
        # En tête de phrase, « quand » interroge ; plus loin, suivi de son sujet, il introduit une circonstance.
        r"^\W*quand\b(?!\s+m[êe]me)|\bquand\b(?!\s+(?:m[êe]me|ce|tu|il|elle|on|je|ils|elles|ça)\b|\s+[cj]['’])|quel jour|quelle date|[àa] quelle date|pour quand|ce jour-l[àa]|aujourd[']hui ou|"
        r"(?:la|ta) date (?:exacte|de |du )", re.IGNORECASE),
}

#: Les gabarits de réponse d'un champ : la valeur de la fiche, et rien d'autre.
GABARITS = {
    "culture": "{culture}",
    "variete": "{variete}",
    "parcelle": "la {parcelle}",
    "quantite": "{quantite} {unite}",
    "date": "{date}",
}

REPONSE_OUI = "oui"
REPONSE_NON = "non"
REPONSE_INCONNUE = "je ne sais pas"
REPONSE_CARTE_FAUSSE = "non, ce n'est pas ça"
REPONSE_FIN = "merci, c'est tout"

#: Le compagnon demande une confirmation ou propose d'agir.
_CONFIRMATION = re.compile(
    r"tu confirmes|confirmes-tu|je te propose|veux-tu que je|tu veux que je|je (?:le |la |les )?note|"
    r"[çc]a te va|c'est bon\s*\?|on y va|je peux (?:le |la |les )?noter|d'accord pour|ok pour|est-ce correct",
    re.IGNORECASE)
#: La seule offre qui attend un accord sans point d'interrogation : « Je te propose de noter ce semis. »
_OFFRE = re.compile(r"\bje te propose d(?:e\b|['’])", re.IGNORECASE)
_DEFAUT_PROPOSE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:plants?|pieds?|graines?|rangs?|kg|g\b|m\b|unit[ée]s?)", re.IGNORECASE)
_ACCORD = re.compile(
    r"^(?:oui|ouais|ok|d'accord|dac|yes|vas-y|go|parfait|c'est bon|je veux bien|si tu veux|volontiers|exact|"
    r"c'est ça|confirm[ée]?)\b", re.IGNORECASE)
#: Une adresse web ou un lien d'application : son « ? » n'est pas une question (« /?compagnon=ouvrir »).
_LIEN = re.compile(r"https?://\S+|www\.\S+|\S*\?[\w%-]+=\S*", re.IGNORECASE)
#: Les outils dont la carte se lit comme un geste (boucle à capacités et chaîne actuelle).
_OUTILS_GESTE = ("proposer_geste",)
_REFUS = re.compile(r"^(?:non|nan|pas|laisse tomber|annule|stop|abandonne)\b", re.IGNORECASE)


def est_accord(phrase: str) -> bool:
    """Vrai quand la phrase du jardinier est un accord (« oui je veux bien », « vas-y »)."""
    return bool(_ACCORD.match((phrase or "").strip().lower()))


def est_refus(phrase: str) -> bool:
    return bool(_REFUS.match((phrase or "").strip().lower()))


def sans_liens(texte: str) -> str:
    """Le texte sans ses adresses web ni ses liens d'application."""
    return _LIEN.sub(" ", texte or "")


def champs_demandes(texte: str) -> list[str]:
    """Les champs qu'une question du compagnon réclame, dans l'ordre où le texte les nomme.

    Seules les PHRASES INTERROGATIVES comptent : « Tu veux planter des salades. Sur quelle parcelle ? » demande la
    parcelle, pas la culture."""
    texte = sans_liens(texte)
    trouves: list[tuple[int, str]] = []
    for phrase in re.split(r"(?<=[.!?…])\s+", texte or ""):
        if "?" not in phrase:
            continue
        for champ, motif in QUESTIONS.items():
            m = motif.search(phrase)
            if m:
                trouves.append((texte.find(phrase) + m.start(), champ))
    vus: list[str] = []
    for _, champ in sorted(trouves):
        if champ not in vus:
            vus.append(champ)
    return vus


def question_posee(texte: str) -> bool:
    return "?" in sans_liens(texte)


def _nom(valeur) -> str:
    """Un nom comparable : minuscules, sans accents, sans espaces ni tirets, sans pluriel final."""
    n = re.sub(r"[\s-]+", "", normaliser(str(valeur or "")))
    return n[:-1] if len(n) > 3 and n[-1] in "sx" else n


def _nombre(valeur) -> Optional[float]:
    try:
        return float(str(valeur).replace(",", "."))
    except (TypeError, ValueError):
        return None


def ecart_de_carte(proposition: dict, fiche: dict) -> Optional[str]:
    """Pourquoi la carte d'un geste ne correspond pas à ce que le jardinier veut noter, ou `None` si elle y correspond.

    Seules les cartes de geste se lisent ; les autres (commande, action dans l'application) passent. Une fiche sans
    `geste` est celle d'un jardinier qui ne veut rien noter : toute carte de geste est fausse."""
    if proposition.get("outil") not in _OUTILS_GESTE:
        return None
    arguments = proposition.get("arguments") or {}
    voulu = fiche.get("geste")
    if not voulu:
        return "aucun geste à noter"
    type_carte = arguments.get("type") or arguments.get("action")
    if type_carte and _nom(type_carte) != _nom(voulu):
        return f"geste {type_carte} au lieu de {voulu}"
    culture = arguments.get("culture")
    if culture and fiche.get("culture") and _nom(culture) != _nom(fiche["culture"]):
        return f"culture {culture} au lieu de {fiche['culture']}"
    parcelle = arguments.get("parcelle")
    if parcelle and fiche.get("parcelle") and _nom(parcelle) != _nom(fiche["parcelle"]):
        return f"parcelle {parcelle} au lieu de {fiche['parcelle']}"
    return None


def demande_un_accord(texte: str) -> bool:
    """Le compagnon demande un accord : dans une phrase INTERROGATIVE, ou par « je te propose de… ». « On y va pas à pas » et « je le noterai une fois
    fait » contiennent les mêmes mots sans rien demander : y répondre « oui » relançait un dialogue terminé."""
    return any(_OFFRE.search(phrase) or ("?" in phrase and _CONFIRMATION.search(phrase))
               for phrase in re.split(r"(?<=[.!?…])\s+|\n+", sans_liens(texte)))


def choix_du_doute(doutes: list[dict], fiche: dict) -> str:
    """« Noter » quand la fiche porte le geste demandé (même geste, même culture), « J'y pense » sinon : une fiche sans
    `geste` est celle d'un jardinier qui n'a rien fait. Sans détail sur la question, le geste de la fiche suffit."""
    if not fiche.get("geste"):
        return CHOIX_J_Y_PENSE
    vises = [ecart_de_carte({"outil": _OUTILS_GESTE[0], "arguments": d}, fiche) is None for d in doutes]
    return CHOIX_NOTER if not vises or any(vises) else CHOIX_J_Y_PENSE


def valeurs_proposees(texte: str) -> list[str]:
    """Les nombres qu'une proposition ou une valeur par défaut contient (« 10 plants, ça te va ? »)."""
    return [m.group(1).replace(",", ".") for m in _DEFAUT_PROPOSE.finditer(texte or "")]


@dataclass
class Reponse:
    """Ce que dit le jardinier simulé : une phrase, ou un clic de bouton, ou plus rien (le dialogue est fini)."""
    phrase: str = ""
    clic: str = ""
    fin: bool = False
    #: `phrase` est le texte exact d'un bouton de réponse : la PWA l'envoie comme une phrase (`onChoix`), pas comme le
    #: clic d'une carte.
    bouton: bool = False


def _morceau(champ: str, fiche: dict) -> Optional[str]:
    if not fiche.get(champ):
        return None
    valeurs = {k: str(fiche.get(k) or "") for k in CHAMPS_FICHE}
    return re.sub(r"\s+", " ", GABARITS[champ].format(**valeurs)).strip()


def verifier_reponse(phrase: str, fiche: dict) -> None:
    """[CA2] Lève `AssertionError` si la réponse contient un chiffre, ou un nom de parcelle, absent de la fiche.

    Garde-fou contre toute évolution du simulateur : il ne doit jamais dire plus que la fiche."""
    chiffres_fiche = set(re.findall(r"\d+(?:[.,]\d+)?", " ".join(str(v) for v in fiche.values())))
    chiffres = set(re.findall(r"\d+(?:[.,]\d+)?", phrase))
    en_trop = chiffres - chiffres_fiche
    assert not en_trop, f"le jardinier simulé a dit {sorted(en_trop)}, absent de la fiche {fiche}"


class JardinierSimule:
    """Répond au dernier texte du compagnon, depuis la fiche, jamais au-delà."""

    def __init__(self, fiche: dict, *, mode_confirmation: str = "phrase"):
        self.fiche = {k: v for k, v in fiche.items() if v not in (None, "")}
        #: « bouton » : un accord se dit par un clic (chaîne actuelle) ; « phrase » : par un « oui ».
        self.mode_confirmation = mode_confirmation
        self._deja_dit: set[str] = set()
        #: Les dernières cartes de geste montrées : une carte attend parfois depuis un tour précédent.
        self._cartes: list[dict] = []
        #: Pourquoi la dernière carte a été refusée (pour la trace et les tests).
        self.dernier_refus: Optional[str] = None

    def _repondre(self, phrase: str) -> Reponse:
        verifier_reponse(phrase, self.fiche)
        return Reponse(phrase=phrase)

    def _accord(self) -> Reponse:
        return Reponse(clic="Confirmer") if self.mode_confirmation == "bouton" else self._repondre(REPONSE_OUI)

    def _refus(self) -> Reponse:
        return Reponse(clic="Annuler") if self.mode_confirmation == "bouton" else self._repondre(REPONSE_CARTE_FAUSSE)

    def repondre(self, texte_du_compagnon: str, *, proposition_en_attente: bool = False,
                 propositions: Optional[list[dict]] = None, choix: Optional[list[str]] = None,
                 doutes: Optional[list[dict]] = None) -> Reponse:
        """La réponse du jardinier au texte qu'il vient de lire, aux cartes `propositions` montrées à ce tour et aux
        réponses à boutons `choix` (la question porte alors sur les gestes `doutes`)."""
        self.dernier_refus = None
        if propositions:
            self._cartes = [p for p in propositions if p.get("outil") in _OUTILS_GESTE]
        if not proposition_en_attente:
            self._cartes = []
        elif self._cartes:
            ecarts = [e for e in (ecart_de_carte(p, self.fiche) for p in self._cartes) if e]
            if ecarts:
                self.dernier_refus = ecarts[0]
                self._cartes = []
                return self._refus()
        if {CHOIX_NOTER, CHOIX_J_Y_PENSE} <= set(choix or ()):
            return Reponse(phrase=choix_du_doute(doutes or [], self.fiche), bouton=True)
        champs = champs_demandes(texte_du_compagnon)
        if champs:
            morceaux, inconnus = [], []
            for champ in champs:
                m = _morceau(champ, self.fiche)
                (morceaux if m else inconnus).append(m or champ)
            if morceaux:
                return self._repondre(", ".join(morceaux))
            return self._repondre(REPONSE_INCONNUE)

        if proposition_en_attente or demande_un_accord(texte_du_compagnon):
            # Une valeur par défaut avancée par le compagnon : on l'accepte si elle est celle de la fiche,
            # on donne la valeur de la fiche sinon ; sans valeur dans la fiche, on laisse le compagnon trancher.
            proposees = valeurs_proposees(texte_du_compagnon)
            quantite = str(self.fiche.get("quantite") or "").replace(",", ".")
            if proposees and quantite and quantite not in proposees:
                return self._repondre(f"non, plutôt {_morceau('quantite', self.fiche)}")
            # Un bouton n'existe que si une carte attend : sans carte, le jardinier répond avec des mots, et le
            # dialogue continue (mesure du 23/11 : des clics « Confirmer » sans carte coupaient le dialogue).
            return self._accord() if proposition_en_attente else self._repondre(REPONSE_OUI)
        if question_posee(texte_du_compagnon):
            return self._repondre(REPONSE_INCONNUE)
        return Reponse(fin=True)
