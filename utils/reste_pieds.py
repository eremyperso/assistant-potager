"""
utils/reste_pieds.py — Un reste en pieds seulement s'il est sûr [US-402]
------------------------------------------------------------------------
**Seul endroit où est écrite la règle** « combien de pieds reste-t-il ? » d'une culture
dont la récolte retire le pied (carotte, radis, betterave, salade).

La règle porte sur les **unités enregistrées**, jamais sur les mots d'une phrase :

* le reste est **connu** si l'installation ET toutes les récoltes portent un nombre de pieds
  (`est_en_pieds`). Une tête ou une pièce vaut un pied ; une botte, un poids, une graine, un
  sachet, une surface ou un poquet, jamais (CA1) ;
* sinon, dès la première récolte, la culture est **en récolte** : on dit ce qu'elle a donné,
  unité par unité, sans rien convertir ni additionner (CA2, CA3) ;
* une récolte pesée ET comptée est écrite en deux événements (US-036 / CA3) : `poids_et_pieds`
  les reconnaît, le poids va au rendement et ne rend pas le reste inconnu (CA7).

Une **ligne** est une culture × variété × parcelle, comme au Plan. Ses gestes sont rejoués dans
l'ordre des dates ; un **cycle** s'ouvre à une installation et se ferme à la fin de culture notée
ou quand un reste connu arrive à zéro (CA10). Un reste ne devient jamais négatif : ce qui dépasse
est gardé à part (`excedent`, CA8) et ne se retire pas de la plantation suivante.

Exemptées : les cultures reproductrices (la cueillette laisse le pied, CA15) et les vivaces
(US-377, CA16) — jamais « en récolte » au sens de ce module, leurs calculs ne changent pas.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date as _date, datetime
from typing import Any, Iterable, Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from unidecode import unidecode

from database.models import CultureConfig, Evenement, Parcelle

#: [CA1] Les seules unités qui valent des pieds.
_UNITES_PIEDS = frozenset({
    "plant", "plants", "pied", "pieds", "plante", "plantes", "tete", "tetes",
    "piece", "pieces", "unite", "unites", "u", "godet", "godets",
})
_POIDS_EN_KG = {"kg": 1.0, "kilo": 1.0, "kilos": 1.0, "g": 0.001, "gramme": 0.001, "grammes": 0.001, "mg": 1e-6}
#: Trace d'audit ajoutée au texte d'un geste corrigé : elle ne sépare pas un poids de ses pieds.
_TRACE_CORRECTION = re.compile(r"\s*\|?\s*\[(?:CORR|Corrigé|D[ÉE]PL)\b.*$", re.DOTALL)

ETAT_EN_PLACE = "en_place"      # installée, sans aucune quantité notée
ETAT_EN_RECOLTE = "en_recolte"  # récoltée, reste en pieds inconnu

_INSTALLATIONS = ("plantation", "semis")
_LIBELLE_VARIETE_INCONNUE = "variété non précisée"


def _cle_unite(unite: Optional[str]) -> str:
    return unidecode((unite or "").strip().lower())


def est_en_pieds(unite: Optional[str], semis: bool = False) -> bool:
    """[CA1] Cette unité compte-t-elle des pieds ? Sans unité : des plants, sauf pour un semis
    (des graines) — la convention de lecture du stock (US-037)."""
    cle = _cle_unite(unite)
    return not semis if not cle else cle in _UNITES_PIEDS


def en_kg(quantite: Optional[float], unite: Optional[str]) -> Optional[float]:
    """Le poids en kg, None si l'unité n'est pas un poids."""
    facteur = _POIDS_EN_KG.get(_cle_unite(unite))
    return None if facteur is None else float(quantite or 0) * facteur


def _jour(valeur: Any) -> Optional[_date]:
    return valeur.date() if isinstance(valeur, datetime) else valeur


def poids_et_pieds(recoltes: Iterable[Any]) -> dict[int, int]:
    """[CA7] {id du poids: id du nombre de pieds} des récoltes dites des deux façons : même culture,
    variété, parcelle, jour et même saisie. Chaque récolte en pieds n'accompagne qu'un poids."""
    def cle(e: Any) -> tuple:
        texte = _TRACE_CORRECTION.sub("", e.texte_original or "").strip()
        return ((e.culture or "").strip().lower(), (e.variete or "").strip().lower(),
                e.parcelle_id, _jour(e.date), texte)

    recoltes = sorted(recoltes, key=lambda e: e.id)
    libres: dict[tuple, list[int]] = {}
    for e in recoltes:
        if e.quantite and est_en_pieds(e.unite):
            libres.setdefault(cle(e), []).append(e.id)
    paires: dict[int, int] = {}
    for e in recoltes:
        if en_kg(e.quantite, e.unite) is not None and libres.get(cle(e)):
            paires[e.id] = libres[cle(e)].pop(0)
    return paires


def recoltes_non_comptees(recoltes: Iterable[Any], jumeles: Iterable[int]) -> bool:
    """[CA1] Une de ces récoltes ne dit pas combien de pieds sont partis."""
    return any(e.id not in jumeles and not (e.quantite and est_en_pieds(e.unite)) for e in recoltes)


# ── Le cumul, dit en clair (CA2, CA3) ────────────────────────────────────────
def _nombre(valeur: float) -> str:
    arrondi = round(float(valeur), 2)
    return str(int(arrondi)) if arrondi == int(arrondi) else f"{arrondi:g}".replace(".", ",")


def _nom_unite(unite: Optional[str], quantite: float) -> str:
    cle = _cle_unite(unite)
    if est_en_pieds(unite):
        return "pied" if quantite < 2 else "pieds"
    if cle in ("botte", "bottes"):
        return "botte" if quantite < 2 else "bottes"
    return (unite or "").strip().lower()


def cumuler(recoltes: Iterable[Any]) -> list[dict]:
    """[CA2, CA3] Ce qui a été récolté, unité par unité : pieds, bottes, autres, puis les kg.
    Seuls g et kg s'additionnent."""
    kg = 0.0
    autres: dict[str, float] = {}
    for e in recoltes:
        poids = en_kg(e.quantite, e.unite)
        if poids is not None:
            kg += poids
        elif e.quantite:
            nom = _nom_unite(e.unite, 2)
            autres[nom] = autres.get(nom, 0.0) + float(e.quantite)
    rang = {"pieds": 0, "bottes": 1}
    lignes = [{"unite": u, "quantite": round(q, 2)}
              for u, q in sorted(autres.items(), key=lambda x: (rang.get(x[0], 2), x[0]))]
    if kg > 0:
        lignes.append({"unite": "kg", "quantite": round(kg, 3)})
    return lignes


def texte_cumul(cumul: list[dict]) -> str:
    """« 3 bottes et 2 kg récoltés », « 6 pieds récoltés », « 1,5 kg récolté » ; vide sans quantité."""
    morceaux = []
    for x in cumul:
        q, unite = x["quantite"], x["unite"]
        if unite == "kg" and q < 1:
            morceaux.append(f"{_nombre(round(q * 1000, 1))} g")
        else:
            morceaux.append(f"{_nombre(q)} {_nom_unite(unite, q)}")
    if not morceaux:
        return ""
    texte = morceaux[0] if len(morceaux) == 1 else ", ".join(morceaux[:-1]) + " et " + morceaux[-1]
    seul = cumul[0]
    pluriel = len(cumul) > 1 or seul["quantite"] >= 2 or (seul["unite"] == "kg" and seul["quantite"] < 1)
    feminin = all(_cle_unite(x["unite"]) in ("botte", "bottes") for x in cumul)
    return f"{texte} récolté{'e' if feminin else ''}{'s' if pluriel else ''}"


# ── Une ligne, ses cycles ────────────────────────────────────────────────────
@dataclass
class Cycle:
    """Une vie de la ligne : de sa mise en terre à sa fin (ou à aujourd'hui)."""
    culture: str
    variete: str
    parcelle_id: Optional[int]
    parcelle: Optional[str]
    destructive: bool
    installations: list[Any] = field(default_factory=list)
    recoltes: list[Any] = field(default_factory=list)
    pertes: list[Any] = field(default_factory=list)
    fins: list[Any] = field(default_factory=list)
    #: Récoltes non comptées en pieds qui peuvent venir d'ici ou d'une autre ligne : le reste n'est plus sûr.
    douteuses: list[Any] = field(default_factory=list)
    clos_le: Optional[datetime] = None
    excedent: float = 0.0
    jumeles: set[int] = field(default_factory=set)

    @property
    def debut(self) -> Optional[datetime]:
        return min((e.date for e in self.installations if e.date), default=None)

    @property
    def installe_en_pieds(self) -> bool:
        return all(e.quantite and est_en_pieds(e.unite, e.type_action == "semis") for e in self.installations)

    @property
    def sans_quantite(self) -> bool:
        return not any(e.quantite for e in self.installations)

    @property
    def reste_inconnu(self) -> bool:
        """[CA1, CA2] Récoltée, et l'installation ou une récolte n'est pas comptée en pieds."""
        if not self.destructive or not (self.recoltes or self.douteuses):
            return False
        return (bool(self.douteuses) or not self.installe_en_pieds
                or recoltes_non_comptees(self.recoltes, self.jumeles))

    @property
    def solde(self) -> float:
        """Pieds en terre après les gestes rejoués (significatif si `installe_en_pieds`)."""
        plantes = sum(
            float(e.quantite or 0) * ((e.rang or 1) if e.type_action == "plantation" else 1)
            for e in self.installations
        )
        sortis = sum(float(e.quantite or 0) for e in self.pertes)
        if self.destructive:
            sortis += sum(float(e.quantite or 0) for e in self.recoltes if est_en_pieds(e.unite))
        return plantes - sortis

    @property
    def cumul(self) -> list[dict]:
        return cumuler(self.recoltes)

    @property
    def etat(self) -> Optional[str]:
        """« en récolte », « en place » (rien de compté), ou None : la quantité se dit."""
        if self.reste_inconnu:
            return ETAT_EN_RECOLTE
        return ETAT_EN_PLACE if self.sans_quantite else None


def _colonnes(db: Session):
    return db.query(
        Evenement.id, Evenement.type_action, Evenement.culture, Evenement.variete, Evenement.quantite,
        Evenement.unite, Evenement.rang, Evenement.date, Evenement.parcelle_id, Evenement.texte_original,
        Evenement.contexte_semis, Parcelle.nom.label("parcelle"), Parcelle.est_pepiniere,
    ).outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)


def _variete(valeur: Optional[str]) -> str:
    v = (valeur or "").strip().lower()
    return "" if v == _LIBELLE_VARIETE_INCONNUE else v


def _en_terre(e: Any) -> bool:
    """Une mise en terre : une plantation, ou un semis en pleine terre."""
    if e.type_action != "semis":
        return True
    if e.parcelle_id is None:
        return e.contexte_semis == "pleine_terre"
    return not e.est_pepiniere


def recolte_destructive(db: Session, culture: str, potager_id: Optional[int] = None) -> bool:
    """[CA15, CA16] La récolte retire-t-elle le pied ? Non pour une reproductrice ni pour une vivace.
    Type inconnu : oui, la règle prudente du stock (US-002)."""
    q = db.query(CultureConfig.type_organe_recolte).filter(func.lower(CultureConfig.nom) == culture.strip().lower())
    if potager_id is not None:
        q = q.filter(or_(CultureConfig.potager_id == potager_id, CultureConfig.potager_id.is_(None)))
    ligne = q.first()
    if ligne is not None and ligne[0] == "reproducteur":
        return False
    if ligne is None:
        return True
    from app.services.bilan_saison import culture_vivace   # import local : utils ne dépend pas des services au chargement
    return not culture_vivace(db, culture, potager_id)


def lire_cycles(
    db: Session, potager_id: Optional[int] = None, cutoff: Optional[datetime] = None,
    culture: Optional[str] = None,
) -> list[Cycle]:
    """Tous les cycles des lignes du potager (ou de `culture`) jusqu'à `cutoff`, ouverts et fermés,
    en une lecture des gestes. Rien n'est écrit."""
    q = _colonnes(db).filter(
        Evenement.type_action.in_((*_INSTALLATIONS, "recolte", "perte", "fin_culture")),
        Evenement.culture.isnot(None), Evenement.date.isnot(None),
    )
    if potager_id is not None:
        q = q.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        q = q.filter(Evenement.date <= cutoff)
    if culture is not None:
        q = q.filter(func.lower(Evenement.culture) == culture.strip().lower())
    par_culture: dict[str, list[Any]] = {}
    for e in q.all():
        par_culture.setdefault(e.culture.strip().lower(), []).append(e)

    cycles: list[Cycle] = []
    for gestes in par_culture.values():
        if any(e.type_action in _INSTALLATIONS and _en_terre(e) for e in gestes):
            recoltee = any(e.type_action == "recolte" for e in gestes)
            destructive = recoltee and recolte_destructive(db, gestes[0].culture, potager_id)
            cycles += rejouer(gestes, destructive)
    return cycles


#: Le même jour : on installe, puis on récolte ou on perd, puis on termine.
_ORDRE = {"plantation": 0, "semis": 0, "recolte": 1, "perte": 1, "fin_culture": 2}


def rejouer(gestes: list[Any], destructive: bool) -> list[Cycle]:
    """Les cycles d'UNE culture, ses gestes rejoués dans l'ordre des dates."""
    jumeles = set(poids_et_pieds(e for e in gestes if e.type_action == "recolte"))
    ouverts: dict[tuple, Cycle] = {}
    dernier_clos: dict[tuple, Cycle] = {}
    tous: list[Cycle] = []

    def fermer(cle: tuple, quand: datetime) -> None:
        cycle = ouverts.pop(cle)
        cycle.clos_le = quand
        dernier_clos[cle] = cycle

    def candidats(e: Any, parmi: dict[tuple, Cycle]) -> list[tuple]:
        """Les lignes dont ce geste peut venir : sa parcelle d'abord, sa variété ensuite."""
        cles = list(parmi)
        if e.parcelle_id is not None:
            cles = [c for c in cles if c[1] == e.parcelle_id]
        voulue = _variete(e.variete)
        if voulue:
            return [c for c in cles if c[0] == voulue] or [c for c in cles if not c[0]]
        return [c for c in cles if not c[0]] or cles

    for e in sorted(gestes, key=lambda x: (x.date, _ORDRE.get(x.type_action, 1), x.id)):
        cle = (_variete(e.variete), e.parcelle_id)
        if e.type_action in _INSTALLATIONS:
            if not _en_terre(e):
                continue
            if cle not in ouverts:
                ouverts[cle] = Cycle(e.culture, e.variete or "", e.parcelle_id, e.parcelle, destructive,
                                     jumeles=jumeles)
                tous.append(ouverts[cle])
            ouverts[cle].installations.append(e)
            continue
        if e.type_action == "fin_culture":
            if cle in ouverts:
                ouverts[cle].fins.append(e)
                fermer(cle, e.date)
            continue
        visees = candidats(e, ouverts)
        if not visees:
            # Plus rien en terre : ce qui est récolté en trop reste dit, sans reste négatif (CA8).
            closes = candidats(e, dernier_clos)
            if len(closes) == 1:
                clos = dernier_clos[closes[0]]
                (clos.recoltes if e.type_action == "recolte" else clos.pertes).append(e)
                if clos.installe_en_pieds and (e.type_action == "perte" or destructive) and est_en_pieds(e.unite):
                    clos.excedent = max(0.0, -clos.solde)
            continue
        if len(visees) > 1:
            if e.type_action == "recolte" and destructive and e.id not in jumeles and not (
                    e.quantite and est_en_pieds(e.unite)):
                for v in visees:
                    ouverts[v].douteuses.append(e)
            continue   # un nombre de pieds se répartit au prorata, comme avant (US-037)
        cycle = ouverts[visees[0]]
        (cycle.recoltes if e.type_action == "recolte" else cycle.pertes).append(e)
        if cycle.installe_en_pieds and not cycle.reste_inconnu and cycle.solde <= 0:
            cycle.excedent = max(0.0, -cycle.solde)
            fermer(visees[0], e.date)
    return tous


def cumul_des_cycles(cycles: Iterable[Cycle]) -> list[dict]:
    """Le cumul de plusieurs lignes, chaque récolte comptée une fois (même si sa ligne est douteuse)."""
    return cumuler({e.id: e for c in cycles for e in (*c.recoltes, *c.douteuses)}.values())


@dataclass
class Correction:
    """[CA1, CA8] Ce qu'il faut retirer du calcul du stock pour n'y laisser que des pieds sûrs : tout ce
    que portent les lignes au reste inconnu, et ce qui a été récolté au-delà d'un reste connu."""
    installations: dict[str, float] = field(default_factory=dict)   # par unité
    pertes: float = 0.0
    termines: float = 0.0
    recoltes: float = 0.0
    excedent: float = 0.0
    sans_retrait: bool = False   # récoltée sans que le pied parte (vivace, CA16)
    en_recolte: list[Cycle] = field(default_factory=list)   # lignes ouvertes
    en_place: list[Cycle] = field(default_factory=list)     # lignes ouvertes, rien de compté

    @property
    def neutre(self) -> bool:
        return not (self.sans_retrait or self.installations or self.pertes or self.termines or self.recoltes or self.excedent)


def corriger_stock(cycles: Iterable[Cycle]) -> Correction:
    """La correction du stock d'une culture (ou d'une variété) depuis ses cycles."""
    c = Correction()
    for cycle in cycles:
        c.sans_retrait = c.sans_retrait or bool(cycle.recoltes and not cycle.destructive)
        if cycle.clos_le is None and cycle.reste_inconnu:
            c.en_recolte.append(cycle)
        elif cycle.clos_le is None and cycle.sans_quantite:
            c.en_place.append(cycle)
        if not cycle.reste_inconnu:
            c.excedent += cycle.excedent
            continue
        for e in cycle.installations:
            if e.type_action == "semis" and e.parcelle_id is None:
                continue   # un semis non localisé n'entre pas dans le stock (US-037)
            unite = e.unite or ("graines" if e.type_action == "semis" else "plants")
            quantite = float(e.quantite or 0) * ((e.rang or 1) if e.type_action == "plantation" else 1)
            c.installations[unite] = c.installations.get(unite, 0.0) + quantite
        c.pertes += sum(float(e.quantite or 0) for e in cycle.pertes)
        c.termines += sum(float(e.quantite or 0) for e in cycle.fins)
        c.recoltes += sum(float(e.quantite or 0) for e in cycle.recoltes if est_en_pieds(e.unite))
    return c


def texte_reste(quantite: float, unite: str, correction: Optional[Correction], nombre: Optional[str] = None) -> str:
    """[CA4] Le reste d'une culture sur tout le potager : « 12 plants », « 12 plants, et une planche en
    récolte », « en récolte · 3 bottes récoltées », « en place »."""
    compte = f"{nombre if nombre is not None else _nombre(quantite)} {unite}"
    if correction is None or not (correction.en_recolte or correction.en_place):
        return compte
    if quantite > 0:
        suites = []
        for lignes, mot in ((correction.en_recolte, "en récolte"), (correction.en_place, "en place, non comptée")):
            if lignes:
                n = len(lignes)
                suites.append(f"{'une planche' if n == 1 else f'{n} planches'} {mot}{'s' if n > 1 and 'comptée' in mot else ''}")
        return f"{compte}, et {' et '.join(suites)}"
    if correction.en_recolte:
        texte = texte_cumul(cumul_des_cycles(correction.en_recolte))
        return f"en récolte · {texte}" if texte else "en récolte"
    return "en place"


def libelle_sans_nombre(entree: dict) -> Optional[str]:
    """[CA2, CA5, CA21] Ce que dit toute vue d'une culture dont la quantité ne se dit pas :
    « en récolte · 3 bottes et 2 kg récoltés », « en place ». None : elle porte un nombre."""
    etat = entree.get("etat_reste")
    if etat == ETAT_EN_RECOLTE:
        texte = entree.get("recolte_texte") or ""
        return f"en récolte · {texte}" if texte else "en récolte"
    if etat == ETAT_EN_PLACE:
        return "en place"
    return None


def texte_quantite(entree: dict, nombre: Optional[str] = None, unite: Optional[str] = None, suffixe: str = "") -> str:
    """La quantité d'une ligne d'occupation, telle que toute vue texte la dit : « 14 plants · 1,5 kg
    récolté », « en récolte · 2 kg récoltés », « en place ». `suffixe` suit le nombre (« semés »)."""
    sans_nombre = libelle_sans_nombre(entree)
    if sans_nombre is not None:
        return sans_nombre
    if nombre is None:
        nombre = _nombre(entree.get("nb_plants") or 0)
    pese = f" · {entree['recolte_texte']}" if entree.get("recolte_texte") else ""
    return f"{nombre} {unite or entree.get('unite') or 'plants'}{suffixe}{pese}"
