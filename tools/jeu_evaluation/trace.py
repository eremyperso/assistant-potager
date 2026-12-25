"""La trace complète de chaque tour [US-337 / CA5] : appels d'outils, arguments, résultats, texte montré,
jetons, part en cache, latence. Elle se sérialise telle quelle en JSON : c'est ce que relit le juge, l'humain
qui contrôle l'échantillon, et le rapport."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Optional

#: Un résultat d'outil est tronqué dans la trace : elle sert à relire, pas à rejouer.
LONGUEUR_RESULTAT_MAX = 20000


def tronquer(texte: Any, longueur: int = LONGUEUR_RESULTAT_MAX) -> str:
    texte = texte if isinstance(texte, str) else str(texte)
    return texte if len(texte) <= longueur else texte[:longueur] + f"… [tronqué, {len(texte)} caractères]"


@dataclass
class AppelTrace:
    nom: str
    arguments: dict = field(default_factory=dict)
    resultat: str = ""
    refus: bool = False
    #: Vrai pour une proposition ou une décision d'écriture. Jamais exécutée par la mesure.
    ecriture: bool = False
    #: Vrai quand le résultat a été fabriqué par la mesure (écriture simulée au schéma du registre).
    simule: bool = False
    #: `proposer_geste` : ce que le modèle a déclaré du geste (« fait », « envisage », « incertain »).
    etat_geste: str = ""
    #: Le verbe déclaré avant le type (« planter », « semer », « autre ») : `type` porte la valeur retenue par la boucle.
    verbe_geste: str = ""
    #: `chercher_connaissance` : le modèle a déclaré que le jardinier acceptait un complément.
    complement_accepte: bool = False


@dataclass
class TraceTour:
    rang: int
    #: Ce que dit le jardinier ; `clic` si c'est un bouton (« Confirmer »).
    jardinier: str = ""
    clic: str = ""
    #: Tout ce que le jardinier lit à ce tour (texte du compagnon, récapitulatif, source).
    texte: str = ""
    appels: list[AppelTrace] = field(default_factory=list)
    #: Les propositions d'écriture montrées au jardinier (arguments tels que transmis).
    propositions: list[dict] = field(default_factory=list)
    #: Les écritures que la confirmation aurait exécutées (jamais exécutées par la mesure).
    executions: list[dict] = field(default_factory=list)
    #: Une proposition attend la confirmation du jardinier à la fin du tour.
    proposition_en_attente: bool = False
    etapes: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    tokens_cache: int = 0
    latence_ms: int = 0
    erreur: str = ""
    #: [Porte G2, 24/12] Ce que l'écran montre sous la réponse et que le jardinier voit : réponses à boutons (textes
    #: exacts), sources citées, liens vers un écran. Hors de `texte` : les contrôles du code ne lisent que la réponse.
    choix: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    liens: list[str] = field(default_factory=list)
    #: Les gestes dont parlent les boutons affichés à ce tour, question posée ou non : {"type", "culture"}.
    doutes: list[dict] = field(default_factory=list)
    #: Le texte du bouton de réponse touché à ce tour. Il part comme une phrase (`jardinier`), mais n'en est pas une.
    bouton: str = ""
    #: Les appels que les gardes de la boucle ont arrêtés avant la capacité (`refus` vrai, motif dans `resultat`). À part
    #: d'`appels` : rien n'a été lu ni écrit, ni les contrôles du code ni le juge ne les lisent.
    appels_refuses: list[AppelTrace] = field(default_factory=list)
    #: La boucle a épuisé ses étapes. `erreur` n'est posée que si le jardinier n'a lu que l'aveu d'échec.
    borne: bool = False

    @property
    def phrase(self) -> str:
        return self.jardinier or (f"[clic] {self.clic}" if self.clic else "")

    @property
    def dit(self) -> str:
        """Ce que le jardinier a DIT : toucher « Noter » n'est ni une valeur donnée, ni un accord sur une carte."""
        return "" if self.bouton else self.jardinier


@dataclass
class TraceCas:
    cas: str
    moteur: str
    passage: int
    modele: str = ""
    #: Vrai quand le modèle était simulé : rien de ce passage n'est une mesure (US-337 / CA7).
    modele_simule: bool = False
    tours: list[TraceTour] = field(default_factory=list)
    erreur: str = ""

    def a_dict(self) -> dict:
        return asdict(self)

    @property
    def tokens_in(self) -> int:
        return sum(t.tokens_in for t in self.tours)

    @property
    def tokens_cache(self) -> int:
        return sum(t.tokens_cache for t in self.tours)

    def textes_du_compagnon(self) -> list[str]:
        return [t.texte for t in self.tours]

    def phrases_du_jardinier(self) -> list[str]:
        return [t.jardinier for t in self.tours if t.jardinier]

    @classmethod
    def depuis_dict(cls, d: dict) -> "TraceCas":
        tours = [TraceTour(**{**t, **{cle: [AppelTrace(**a) for a in t.get(cle, [])]
                                      for cle in ("appels", "appels_refuses")}}) for t in d.get("tours", [])]
        return cls(**{**d, "tours": tours})


def dernier_tour_utile(trace: TraceCas) -> Optional[TraceTour]:
    return next((t for t in reversed(trace.tours) if t.texte or t.propositions), None)
