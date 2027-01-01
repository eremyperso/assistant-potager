"""app/services/operations/etat.py — [US-394] Les faits du potager que les contrôles regardent.

Parcelles, cultures en place, lots en pépinière et derniers gestes, chacun sous l'identifiant que la fiche `noter` désigne
dans `cibles` :

* `C<n>` : une culture en place ; `n` est son installation (semis en pleine terre ou plantation). Deux semis d'une même
  culture sur la même parcelle font deux cibles (CA6).
* `L<n>` : un lot en pépinière ; `n` est son semis.
* `G<n>` : un geste déjà noté.

Rien n'est écrit ici, et aucune phrase du jardinier n'y entre : des noms et des nombres lus en base.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Any, Optional

from sqlalchemy.orm import Session
from unidecode import unidecode

from app.services.context import TenantContext
from database.models import Evenement, Parcelle
from utils.reste_pieds import lire_cycles
from utils.stock import calcul_lots_pepiniere, graines_restantes

#: Les derniers gestes proposés quand une correction ou une annulation ne désigne rien.
NB_GESTES = 8


def cle(valeur: Any) -> str:
    """La forme sous laquelle deux NOMS se comparent : sans accent, casse, ponctuation ni pluriel."""
    brut = unidecode(str(valeur or "").replace("œ", "oe")).lower()
    mots = "".join(c if c.isalnum() else " " for c in brut).split()
    return " ".join(m[:-1] if len(m) > 3 and m[-1] in "sx" else m for m in mots)


@dataclass(frozen=True)
class ParcelleFait:
    id: int
    nom: str
    pepiniere: bool


@dataclass(frozen=True)
class CultureCible:
    id: str
    serie: str                  # ce que `source_evenement_ids` cite (US-364)
    culture: str
    variete: str
    parcelle: Optional[str]
    restant: Optional[float]    # pieds en place ; None : non connu, ou la ligne porte plusieurs semis
    compte: bool                # le nombre de pieds de la ligne est sûr
    depuis: Optional[date]

    @property
    def libelle(self) -> str:
        reste = "" if self.restant is None else f"{self.restant:g} en place"
        depuis = f"depuis le {self.depuis:%d/%m}" if self.depuis else ""
        return " · ".join(x for x in (f"{self.culture} {self.variete}".strip(), self.parcelle or "sans parcelle",
                                      depuis, reste) if x)


@dataclass(frozen=True)
class LotCible:
    id: str
    semis_id: int
    culture: str
    variete: str
    parcelle: Optional[str]
    godets: int
    graines: int
    numero: Optional[int]

    @property
    def libelle(self) -> str:
        nom = f"{self.culture} {self.variete}".strip()
        reste = f"{self.godets} en godet" if self.godets else f"{self.graines} graines"
        return " · ".join(x for x in (f"lot {self.numero}" if self.numero else "lot", nom, self.parcelle or "", reste) if x)


@dataclass(frozen=True)
class GesteCible:
    id: str
    evenement_id: int
    action: str
    culture: str
    variete: str
    parcelle: Optional[str]
    quantite: Optional[float]
    unite: str
    jour: Optional[date]

    @property
    def libelle(self) -> str:
        q = f"{self.quantite:g} {self.unite}".strip() if self.quantite is not None else ""
        jour = f"le {self.jour:%d/%m}" if self.jour else ""
        return " ".join(x for x in (self.action.replace("_", " "), q, self.culture, self.variete, jour) if x)


@dataclass(frozen=True)
class Potager:
    parcelles: tuple[ParcelleFait, ...]
    cultures: tuple[CultureCible, ...]
    lots: tuple[LotCible, ...]
    gestes: tuple[GesteCible, ...]
    #: Les graphies des cultures et variétés déjà notées, par clé de comparaison.
    noms_cultures: dict
    noms_varietes: dict

    def cible(self, identifiant: str):
        return next((x for x in (*self.cultures, *self.lots, *self.gestes) if x.id == identifiant), None)

    def parcelle(self, nom: str) -> Optional[ParcelleFait]:
        """La parcelle de CE nom (accents, casse, espaces et tirets mis à part) — jamais une voisine."""
        voulu = cle(nom).replace(" ", "")
        return next((p for p in self.parcelles if cle(p.nom).replace(" ", "") == voulu), None)


def _series(installations: list, sources: dict[int, str], godets: dict[int, int]) -> dict[str, list]:
    """Les installations d'une ligne, par culture de saison : le semis dont viennent les godets, sinon elle-même."""
    series: dict[str, list] = {}
    for e in installations:
        origines = [godets[i] for i in (int(x) for x in (sources.get(e.id) or "").split(";") if x.strip().isdigit())
                    if i in godets]
        serie = str(min(origines)) if e.type_action == "plantation" and origines else str(e.id)
        series.setdefault(serie, []).append(e)
    return series


def _cultures(db: Session, potager_id: int, jour: date) -> list[CultureCible]:
    sources = dict(db.query(Evenement.id, Evenement.source_evenement_ids)
                   .filter(Evenement.potager_id == potager_id, Evenement.type_action == "plantation").all())
    godets = dict(db.query(Evenement.id, Evenement.origine_graines_id)
                  .filter(Evenement.potager_id == potager_id, Evenement.type_action == "mise_en_godet",
                          Evenement.origine_graines_id.isnot(None)).all())
    cibles: list[CultureCible] = []
    for cycle in lire_cycles(db, potager_id, datetime.combine(jour, time.max)):
        if cycle.clos_le is not None:
            continue
        series = _series(cycle.installations, sources, godets)
        compte = cycle.installe_en_pieds and not cycle.reste_inconnu
        restant = max(0.0, cycle.solde) if compte and len(series) == 1 else None
        for serie, gestes in series.items():
            premier = min(gestes, key=lambda e: e.id)
            cibles.append(CultureCible(
                id=f"C{premier.id}", serie=serie, culture=cycle.culture, variete=cycle.variete or "",
                parcelle=cycle.parcelle, restant=restant, compte=compte,
                depuis=premier.date.date() if premier.date else None,
            ))
    return sorted(cibles, key=lambda c: (cle(c.culture), int(c.id[1:])))


def _lots(db: Session, potager_id: int) -> list[LotCible]:
    cibles = []
    for lot in calcul_lots_pepiniere(db, None, potager_id=potager_id):
        godets, graines = int(lot.get("stock_residuel_godet") or 0), graines_restantes(lot)
        if lot.get("semis_id") is None or lot.get("cloture") or (godets <= 0 and graines <= 0):
            continue
        cibles.append(LotCible(
            id=f"L{lot['semis_id']}", semis_id=lot["semis_id"], culture=lot.get("culture") or "",
            variete=lot.get("variete") or "", parcelle=lot.get("parcelle"), godets=godets, graines=graines,
            numero=lot.get("numero_lot"),
        ))
    return sorted(cibles, key=lambda x: x.semis_id)


def lire(db: Session, ctx: TenantContext, jour: date) -> Potager:
    """Les faits du potager du contexte à `jour`."""
    pid = ctx.potager_id
    parcelles = tuple(
        ParcelleFait(p.id, p.nom, bool(p.est_pepiniere))
        for p in db.query(Parcelle).filter(Parcelle.potager_id == pid, Parcelle.actif.isnot(False)).order_by(Parcelle.id)
    )
    noms = {p.id: p.nom for p in parcelles}
    recents = (db.query(Evenement).filter(Evenement.potager_id == pid)
               .order_by(Evenement.id.desc()).limit(NB_GESTES).all())
    gestes = tuple(
        GesteCible(f"G{e.id}", e.id, e.type_action or "", e.culture or "", e.variete or "", noms.get(e.parcelle_id),
                   e.quantite, e.unite or "", e.date.date() if e.date else None)
        for e in recents
    )
    cultures, varietes = {}, {}
    for culture, variete in (db.query(Evenement.culture, Evenement.variete)
                             .filter(Evenement.potager_id == pid, Evenement.culture.isnot(None))
                             .order_by(Evenement.id)):
        cultures.setdefault(cle(culture), culture)
        if variete:
            varietes.setdefault((cle(culture), cle(variete)), variete)
    return Potager(parcelles, tuple(_cultures(db, pid, jour)), tuple(_lots(db, pid)), gestes, cultures, varietes)


def geste(db: Session, ctx: TenantContext, identifiant: str) -> Optional[Evenement]:
    """Le geste `G<n>` de CE potager, même ancien."""
    if not identifiant.startswith("G") or not identifiant[1:].isdigit():
        return None
    e = db.get(Evenement, int(identifiant[1:]))
    return e if e is not None and e.potager_id == ctx.potager_id else None
