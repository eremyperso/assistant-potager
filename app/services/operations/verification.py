"""app/services/operations/verification.py — [US-394] Le sort de chaque opération de la fiche `noter` (CA8 à CA11).

`verifier` reçoit les opérations et le potager ; la phrase du jardinier n'y entre pas (CA9). Chaque opération repart avec
son sort, sans en bloquer une autre (CA8) :

* **prête** : ce qui sera écrit (`ecritures`), ce que la proposition en montre (`lignes`), ce qu'il faut savoir (`signalements`) ;
* **à préciser** : le fait qui manque ou qui ne départage pas (`motifs`), et les choix réels du potager (`choix`) ;
* **impossible** : le fait qui l'empêche.

Une valeur donnée n'est ni remplacée, ni complétée, ni effacée (CA10). Ce qui s'ajoute vient de la cible désignée ou du
carnet, seulement dans une case vide, et se lit « déduit » sur la proposition. Seul alignement : un NOM déjà au carnet
s'écrit comme au carnet (accents, casse, pluriel), sinon le stock le compterait comme une autre culture.

Les règles d'écriture ne sont pas réécrites : ce sont celles d'`app.services.evenements`, interrogées à blanc.
"""
from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.services import carnet_compagnon as svc_carnet
from app.services import evenements as svc_evenements
from app.services import rattachement_culture as svc_rattachement
from app.services import stock as svc_stock
from app.services.compagnon import rappels as svc_rappels
from app.services.context import TenantContext
from app.services.operations import contrat, etat
from app.services.operations.etat import CultureCible, GesteCible, LotCible, cle
from app.services.permissions import require_potager_non_archive, require_role
from database.models import Parcelle
from utils.actions import normalize_action
from utils.culture_resolve import culture_deja_plantee
from utils.reste_pieds import est_en_pieds, recolte_destructive

log = logging.getLogger("potager")

PRETE, A_PRECISER, IMPOSSIBLE = "prete", "a_preciser", "impossible"

#: Le geste écrit, dit au jardinier.
LIBELLES = {
    "mise_en_godet": "mise en godet", "perte_godet": "perte en godet", "fin_culture": "fin de culture",
    "cloture_lot": "clôture de lot", "vendu": "vente", "deplacement": "déplacement", "recolte": "récolte",
    "levee": "levée", "desherbage": "désherbage", "eclaircie": "éclaircie",
}
_SOINS = ("arrosage", "desherbage", "binage", "paillage", "amendement", "eclaircie", "taille", "tuteurage", "protection",
          "traitement", "observation")
#: [US-396 / CA7] Les gestes qui se comptent : sans nombre ni poids, la proposition le dit.
_SE_COMPTENT = ("semis", "levee", "mise_en_godet", "deplacement", "plantation", "recolte", "perte", "perte_godet", "vendu",
                "don", "cloture_lot")
#: [US-396 / CA14] Les gestes faits au sol : sans parcelle, dans un potager qui en compte plusieurs, ils la demandent.
#: Un constat vaut pour le jardin ; les gestes de pépinière portent sur un lot.
_AU_SOL = ("recolte", "perte", "fin_culture", *(g for g in _SOINS if g != "observation"))


@dataclass
class Sort:
    """Ce qu'il advient d'une opération."""
    rang: int
    type: str
    sort: str = PRETE
    motifs: list[str] = field(default_factory=list)
    choix: list[dict] = field(default_factory=list)          # {"case", "valeur", "libelle"}
    signalements: list[str] = field(default_factory=list)
    lignes: list[str] = field(default_factory=list)          # ce que la proposition montre
    ecritures: list[dict] = field(default_factory=list)      # ce qui sera écrit, si le jardinier accepte
    au_bouton: bool = False                                  # [CA12] ne s'écrit qu'au bouton
    deduites: list[str] = field(default_factory=list)        # [US-395 / CA14] les cases déduites

    def en_dict(self) -> dict:
        return asdict(self)


class _APreciser(Exception):
    def __init__(self, motif: str, choix: Optional[list[dict]] = None):
        super().__init__(motif)
        self.motif, self.choix = motif, choix or []


class _Impossible(Exception):
    pass


def _texte(valeur: Any) -> str:
    return " ".join(str(valeur).split()) if valeur not in (None, "") else ""


class _Operation:
    """Une opération de la fiche, lue case par case. Une valeur donnée « inconnue » et vide reste inconnue."""

    def __init__(self, brut: dict):
        self.brut = brut
        self.type = _texte(brut.get("type"))
        self.sources: dict[str, str] = {}
        self.unites: dict[str, str] = {}
        self.valeurs: dict[str, Any] = {}
        for case in contrat.CASES_SOURCEES:
            v = brut.get(case)
            if not isinstance(v, dict):
                self.valeurs[case] = v if v not in (None, "") else None
                continue
            valeur, source = v.get("valeur"), v.get("source")
            valeur = None if valeur == "" else valeur
            if source == contrat.INCONNUE and valeur is not None:
                raise _APreciser(f"La case « {case} » porte « {valeur} » et se dit inconnue : laquelle est juste ?")
            self.valeurs[case], self.sources[case] = valeur, source
            if v.get("unite"):
                self.unites[case] = _texte(v.get("unite"))
        cibles = brut.get("cibles") or []
        self.cibles = [str(x) for x in cibles] if isinstance(cibles, list) else [str(cibles)]

    def __getitem__(self, case: str) -> Any:
        return self.valeurs[case] if case in self.valeurs else (self.brut.get(case) or None)

    def inconnue(self, case: str) -> bool:
        return self.sources.get(case) == contrat.INCONNUE

    def nombre(self, case: str) -> Optional[float]:
        valeur = self[case]
        if valeur is None:
            return None
        try:
            return float(str(valeur).replace(",", "."))
        except (TypeError, ValueError):
            raise _APreciser(f"« {valeur} » n'est pas un nombre.") from None


class _Demande:
    """Ce que les contrôles d'une demande partagent : le potager, le jour, et ce que ses opérations créent."""

    def __init__(self, db: Session, ctx: TenantContext, jour: date):
        self.db, self.ctx, self.aujourd_hui = db, ctx, jour
        self.potager = etat.lire(db, ctx, jour)
        self.parcelles_a_creer: dict[str, tuple[str, bool]] = {}
        self.introduites: set[str] = set()
        self.inconnues: set[str] = set()      # les cases que la fiche de l'opération en cours dit inconnues

    # ── les cases ────────────────────────────────────────────────────────────
    def jour(self, op: _Operation, deduites: set, a_venir: bool = False) -> date:
        brut = op["date"]
        if brut is None:
            if op.inconnue("date") or a_venir:
                raise _APreciser("Quel jour ?")
            deduites.add("date")
            return self.aujourd_hui
        try:
            jour = datetime.strptime(str(brut)[:10], "%Y-%m-%d").date()
        except ValueError:
            raise _APreciser(f"« {brut} » n'est pas une date.") from None
        if op.sources.get("date") == contrat.DEDUITE:
            deduites.add("date")
        if not a_venir and jour > self.aujourd_hui:
            raise _Impossible(f"Le {jour:%d/%m/%Y} est à venir : un geste se note une fois fait.")
        if a_venir and jour < self.aujourd_hui:
            raise _Impossible(f"Le {jour:%d/%m/%Y} est passé : un rappel se programme pour plus tard.")
        return jour

    def choix_parcelles(self, pepiniere: Optional[bool] = None, parmi: Optional[list] = None) -> list[dict]:
        noms = [(p.nom, p.pepiniere) for p in self.potager.parcelles] + list(self.parcelles_a_creer.values())
        return [{"case": "parcelle", "valeur": n, "libelle": n} for n, pep in noms
                if (pepiniere is None or pep is pepiniere) and (parmi is None or n in parmi)]

    def parcelle(self, op: _Operation, deduites: set, obligatoire: bool = False,
                 question: str = "Sur quelle parcelle ?") -> Optional[tuple[str, bool, Optional[int]]]:
        """(nom au carnet, est une pépinière, identifiant) de la parcelle dite ; None quand il n'en est pas dit."""
        nom = _texte(op["parcelle"])
        if not nom:
            if obligatoire:
                raise _APreciser(question, self.choix_parcelles())
            return None
        trouvee = self.potager.parcelle(nom)
        if trouvee is None:
            a_creer = self.parcelles_a_creer.get(cle(nom))
            if a_creer is None:
                raise _APreciser(f"La parcelle « {nom} » n'existe pas dans le potager.", self.choix_parcelles())
            resultat = (a_creer[0], a_creer[1], None)
        else:
            resultat = (trouvee.nom, trouvee.pepiniere, trouvee.id)
        if op.sources.get("parcelle") == contrat.DEDUITE:
            deduites.add("parcelle")
        return resultat

    # ── les cibles ───────────────────────────────────────────────────────────
    def choix_cultures(self, cultures: Optional[list] = None) -> list[dict]:
        return [{"case": "cibles", "valeur": c.id, "libelle": c.libelle}
                for c in (self.potager.cultures if cultures is None else cultures)]

    def choix_lots(self, lots: Optional[list] = None) -> list[dict]:
        return [{"case": "cibles", "valeur": x.id, "libelle": x.libelle}
                for x in (self.potager.lots if lots is None else lots)]

    def visees(self, op: _Operation) -> tuple[list[CultureCible], list[LotCible]]:
        cultures, lots = [], []
        for identifiant in op.cibles:
            cible = self.potager.cible(identifiant)
            if isinstance(cible, CultureCible):
                cultures.append(cible)
            elif isinstance(cible, LotCible):
                lots.append(cible)
            elif not isinstance(cible, GesteCible):
                raise _APreciser(f"« {identifiant} » ne désigne rien dans le potager.",
                                 self.choix_cultures() + self.choix_lots())
        return cultures, lots

    def nom(self, op: _Operation, cibles: list, deduites: set) -> tuple[str, str]:
        """(culture, variété) : ce qui est dit, sinon ce que toutes les cibles ont en commun. Une contradiction se demande."""
        culture, variete = _texte(op["culture"]), _texte(op["variete"])
        mots = set(cle(f"{culture} {variete}").split())
        if cibles:
            if culture and not any(set(cle(x.culture).split()) <= mots for x in cibles):
                raise _APreciser(f"La cible désignée est « {cibles[0].culture} », pas « {culture} ».",
                                 self.choix_cultures() + self.choix_lots())
            if variete and all(x.variete and cle(x.variete) != cle(variete) for x in cibles):
                raise _APreciser(f"La cible désignée est la variété « {cibles[0].variete} », pas « {variete} ».",
                                 self.choix_cultures() + self.choix_lots())
            communes = {x.culture for x in cibles}
            if not culture and len(communes) == 1:
                culture, _ = communes.pop(), deduites.add("culture")
            communes = {x.variete for x in cibles}
            if not variete and len(communes) == 1 and "" not in communes:
                variete, _ = communes.pop(), deduites.add("variete")
        if op.sources.get("variete") == contrat.DEDUITE:
            deduites.add("variete")
        if culture:
            culture = self.potager.noms_cultures.get(cle(culture), culture)
        if variete and culture:
            variete = self.potager.noms_varietes.get((cle(culture), cle(variete)), variete)
        return culture, variete

    def nouvelle(self, culture: str) -> bool:
        """La culture n'est introduite que par une opération précédente de la même demande."""
        return cle(culture) in self.introduites and not culture_deja_plantee(self.db, self.ctx.potager_id, culture)

    def connue(self, culture: str) -> None:
        if cle(culture) not in self.introduites and not culture_deja_plantee(self.db, self.ctx.potager_id, culture):
            raise _APreciser(f"« {culture} » est inconnu du carnet : ni semis ni plantation n'en sont notés.",
                             self.choix_cultures())

    def lignes_de(self, culture: str, variete: str = "", parcelle: Optional[str] = None) -> list[CultureCible]:
        lignes = [c for c in self.potager.cultures if cle(c.culture) == cle(culture)
                  and (parcelle is None or c.parcelle == parcelle)]
        if not variete:
            return lignes
        return [c for c in lignes if cle(c.variete) == cle(variete)] or [c for c in lignes if not c.variete]

    def lots_de(self, culture: str, variete: str = "") -> list[LotCible]:
        return [x for x in self.potager.lots if cle(x.culture) == cle(culture)
                and (not variete or not x.variete or cle(x.variete) == cle(variete))]

    # ── les règles d'écriture, interrogées à blanc ───────────────────────────
    def refus(self, e: Exception, culture: str = "") -> Exception:
        """Un refus des règles d'écriture devient une question quand le potager offre un choix."""
        ev = svc_evenements
        if isinstance(e, ev.ParcelleInconnueError):
            return _APreciser(str(e), self.choix_parcelles())
        if isinstance(e, ev.CultureInconnueError):
            return _APreciser(str(e), self.choix_cultures())
        if isinstance(e, ev.ParcelleNonPepiniereError):
            return _APreciser(str(e), self.choix_parcelles(pepiniere=True))
        if isinstance(e, (ev.ParcelleIncoherenteError, ev.FinCultureAmbigueError)):
            return _APreciser(str(e), self.choix_cultures(self.lignes_de(culture)) or self.choix_parcelles())
        if isinstance(e, ev.LotIndetermineError):
            return _APreciser(str(e), self.choix_lots(self.lots_de(culture)))
        if isinstance(e, ev.OrigineAmbigueError):
            return _APreciser(str(e), self.choix_parcelles(pepiniere=True))
        if isinstance(e, ev.QuantiteManquanteError):
            return _APreciser(str(e))
        return _Impossible(str(e))

    def controler(self, item: dict) -> None:
        """Les règles de `valider_evenement`, avant toute écriture. Rien n'est écrit."""
        if self.nouvelle(item.get("culture") or ""):
            return
        trouvee = self.potager.parcelle(item["parcelle"]) if item.get("parcelle") else None
        parcelle = self.db.get(Parcelle, trouvee.id) if trouvee else None
        try:
            svc_evenements.valider_evenement(
                self.db, self.ctx, action=item["action"], culture=item.get("culture"), variete=item.get("variete"),
                parcelle=parcelle, quantite=item.get("quantite"), unite=item.get("unite"),
                a_la_creation=True, origine_graines_id=item.get("origine_graines_id"),
                date_geste=datetime.strptime(item["date"], "%Y-%m-%d"),
            )
        except svc_evenements.EvenementInvalideError as e:
            raise self.refus(e, item.get("culture") or "") from None

    def rattacher(self, item: dict, deduites: set) -> None:
        """La parcelle et la variété que l'écriture déduira du carnet (US-364) : montrées avant l'accord."""
        copie = dict(item)
        trouvee = self.potager.parcelle(item["parcelle"]) if item.get("parcelle") else None
        svc_rattachement.rattacher(self.db, self.ctx, copie, self.db.get(Parcelle, trouvee.id) if trouvee else None)
        for case in ("parcelle", "variete"):
            if copie.get(case) and not item.get(case):
                item[case] = copie[case]
                deduites.add(case)


# ═════════════════════════════════════════════════════════════════════════════
# La proposition : une ligne par écriture
# ═════════════════════════════════════════════════════════════════════════════
def _quantite(q: Optional[float], unite: Optional[str]) -> str:
    return "" if q is None else " ".join(x for x in (f"{q:g}".replace(".", ","), unite or "") if x)


def _vues(deduites: set) -> list[str]:
    return [c for c in ("date", "culture", "variete", "parcelle", "quantite", "poids", "lot") if c in deduites]


def _inconnues(geste: str, item: dict, dites_inconnues: set, lot: str) -> list[str]:
    """[US-396 / CA7] Ce qui sera écrit vide alors que le geste s'en sert : dit « inconnu », jamais remplacé."""
    manques = []
    if item.get("quantite") is None and not item.get("poids_recolte") and (
            geste in _SE_COMPTENT or "quantite" in dites_inconnues):
        manques.append("quantité inconnue")
    if not item.get("variete") and "variete" in dites_inconnues:
        manques.append("variété inconnue")
    if not item.get("parcelle") and not lot and (geste in _AU_SOL or "parcelle" in dites_inconnues):
        manques.append("parcelle inconnue")
    return manques


def _ligne(geste: str, item: dict, deduites: set, poids: bool = True, lot: str = "", manques: tuple = ()) -> str:
    morceaux = [LIBELLES.get(geste, geste.replace("_", " ")), _quantite(item.get("quantite"), item.get("unite"))]
    if poids and item.get("poids_recolte"):
        morceaux.append(_quantite(item["poids_recolte"], item.get("unite_poids")))
    morceaux += [f"{item.get('culture') or ''} {item.get('variete') or ''}".strip(), lot, item.get("parcelle") or "",
                 *manques]
    if item.get("date"):
        morceaux.append("le " + "/".join(reversed(item["date"].split("-"))))
    morceaux += [f"{nom} : {item[c]}" for c, nom in
                 (("destinataire", "à"), ("motif", "motif"), ("commentaire", "note")) if item.get(c)]
    ligne = " · ".join(m for m in morceaux if m)
    vues = _vues(deduites)
    return ligne + (f" (déduit : {', '.join(vues).replace('variete', 'variété')})" if vues else "")


def _nom_du_lot(lot: Optional[LotCible]) -> str:
    """[US-396 / CA6] Le lot touché, tel que la proposition le nomme."""
    if lot is None:
        return ""
    nom = f"lot {lot.numero}" if lot.numero else "lot"
    return f"{nom} ({lot.parcelle})" if lot.parcelle else nom


def _exiger_parcelle(d: _Demande, geste: str, item: dict) -> None:
    """[US-396 / CA14, INC-028] Un geste au sol sans parcelle se demande quand le potager en compte plusieurs.

    Une culture déjà au carnet sans parcelle reste notable comme elle y figure.
    """
    if geste not in _AU_SOL or item.get("parcelle") or item.get("origine_graines_id") or len(d.potager.parcelles) < 2:
        return
    lignes = d.lignes_de(item["culture"], item.get("variete") or "") if item.get("culture") else []
    if any(c.parcelle is None for c in lignes):
        return
    lieux = list(dict.fromkeys(c.parcelle for c in lignes))
    raise _APreciser("Sur quelle parcelle ?", d.choix_parcelles(parmi=lieux or None))


def _complete_par_le_service(item: dict, resolu: dict, deduites: set) -> tuple[dict, set]:
    """[US-396 / CA6] Ce que les règles d'écriture ajouteront à ce geste : montré avant l'accord, et dit « déduit ».

    Pour l'affichage seulement : l'écriture reçoit l'item tel quel et applique les mêmes règles.
    """
    montre, vues = dict(item), set(deduites)
    for case in ("quantite", "variete"):
        if montre.get(case) in (None, "") and resolu.get(case) not in (None, "", 0):
            montre[case] = resolu[case]
            vues.add(case)
            if case == "quantite":
                montre["unite"] = resolu.get("unite")
    return montre, vues


def _ajouter(d: _Demande, s: Sort, geste: str, item: dict, deduites: set, extras: Optional[dict] = None,
             lot: Optional[LotCible] = None, resolu: Optional[dict] = None) -> None:
    """Une écriture de geste, et sa ligne sur la proposition."""
    extras = {k: v for k, v in (extras or {}).items() if v not in (None, "") or k == "sources"}
    poids = not (item.get("poids_recolte") and item.get("quantite") is not None and item.get("culture")
                 and recolte_destructive(d.db, item["culture"], d.ctx.potager_id))   # [US-402 / CA7] non annoncé
    item = {k: v for k, v in item.items() if v is not None}
    _exiger_parcelle(d, geste, item)
    montre, vues = _complete_par_le_service(item, resolu or {}, deduites)
    semis_id = item.get("origine_graines_id") or (resolu or {}).get("origine_graines_id")
    if lot is None and semis_id:
        lot = next((x for x in d.potager.lots if x.semis_id == semis_id), None)
        if lot is not None and not item.get("origine_graines_id"):
            vues.add("lot")
    nom_lot = _nom_du_lot(lot)
    s.lignes.append(_ligne(geste, {**montre, **extras}, vues, poids, nom_lot,
                           tuple(_inconnues(geste, montre, d.inconnues, nom_lot))))
    s.ecritures.append({"genre": "geste", "item": item, "extras": extras})
    s.deduites = _vues({*s.deduites, *vues})


# ═════════════════════════════════════════════════════════════════════════════
# Les gestes
# ═════════════════════════════════════════════════════════════════════════════
def _commun(d: _Demande, op: _Operation, s: Sort, item: dict) -> dict:
    """La note, le motif et le destinataire : gardés quel que soit le geste (CA10)."""
    if op["note"]:
        item["commentaire"] = _texte(op["note"])
    return {"motif": _texte(op["motif"]) or None, "destinataire": _texte(op["destinataire"]) or None,
            "est_don": True if op.type == "don" else None}


def _mesures(op: _Operation, item: dict, obligatoire: str = "", deux_mesures: bool = False) -> None:
    """La quantité et le poids, tels que dits. Une récolte porte les deux (CA4) ; ailleurs, le poids en plus va à la note."""
    q, p = op.nombre("quantite"), op.nombre("poids")
    unite_poids = op.unites.get("poids") or "kg"
    if q is None and p is not None:
        item["quantite"], item["unite"] = p, unite_poids
    else:
        if q is not None:
            item["quantite"], item["unite"] = q, op.unites.get("quantite")
        if p is not None and deux_mesures:
            item["poids_recolte"], item["unite_poids"] = p, unite_poids
        elif p is not None:
            item["commentaire"] = " · ".join(x for x in (item.get("commentaire"),
                                                         f"poids : {_quantite(p, unite_poids)}") if x)
    if obligatoire and item.get("quantite") is None:
        raise _APreciser(obligatoire)
    if item.get("quantite") is not None and item["quantite"] < 0:
        raise _APreciser("Une quantité ne peut pas être négative.")


def _une_seule_mesure(item: dict, cibles: list, question: str, choix: list) -> None:
    """Une quantité pour plusieurs cibles ne se répartit pas ici."""
    if len(cibles) > 1 and item.get("quantite") is not None:
        raise _APreciser(question, choix)


def _parcelle_des_cibles(d: _Demande, op: _Operation, cultures: list, deduites: set) -> Optional[str]:
    """La parcelle dite, sinon celle de toutes les cultures désignées."""
    dite = d.parcelle(op, deduites)
    lieux = {c.parcelle for c in cultures}
    if dite is None:
        if len(lieux) == 1 and None not in lieux:
            deduites.add("parcelle")
            return lieux.pop()
        return None
    if cultures and dite[0] not in lieux:
        raise _APreciser(f"La culture désignée n'est pas sur « {dite[0]} ».", d.choix_cultures(cultures))
    return dite[0]


def _sur_quelle_parcelle(d: _Demande, parcelle: Optional[str], lignes: list) -> None:
    """[US-364] Sans parcelle dite, une culture en place à plusieurs endroits se demande."""
    lieux = {c.parcelle for c in lignes}
    if parcelle is None and len(lieux) > 1:
        raise _APreciser("Sur quelle parcelle ?", d.choix_cultures(lignes))


def _signaler_varietes(s: Sort, variete: str, lignes: list) -> None:
    varietes = sorted({c.variete for c in lignes if c.variete})
    if not variete and len(varietes) > 1:
        s.signalements.append(f"Plusieurs variétés en place ({', '.join(varietes)}) : noté sans variété.")


def _recolte(d: _Demande, op: _Operation, s: Sort) -> None:
    deduites: set = set()
    cultures, _lots = d.visees(op)
    culture, variete = d.nom(op, cultures, deduites)
    if not culture:
        raise _APreciser("Qu'avez-vous récolté ?", d.choix_cultures())
    d.connue(culture)
    jour = d.jour(op, deduites)
    item = {"action": "recolte", "culture": culture, "variete": variete or None, "date": jour.isoformat()}
    extras = _commun(d, op, s, item)
    _mesures(op, item, "Combien ?", deux_mesures=True)
    item["parcelle"] = _parcelle_des_cibles(d, op, cultures, deduites)
    lignes = d.lignes_de(culture, variete, item["parcelle"])
    if cultures:
        if len({c.parcelle for c in cultures}) > 1:
            raise _APreciser("Sur quelle parcelle ?", d.choix_cultures(cultures))
        if len(cultures) == 1:
            item["_culture_choisie"] = cultures[0].serie
    else:
        _sur_quelle_parcelle(d, item["parcelle"], lignes)
    d.rattacher(item, deduites)
    d.controler(item)
    # [CA11] Au-delà du stock, ou stock inconnu : prête, et signalée. Jamais refusée.
    if not d.nouvelle(culture):
        trouvee = d.potager.parcelle(item["parcelle"]) if item.get("parcelle") else None
        ecart = svc_evenements.ecart_de_recolte(d.db, d.ctx, item, d.db.get(Parcelle, trouvee.id) if trouvee else None)
        lignes = d.lignes_de(culture, item.get("variete") or "", item.get("parcelle"))
        if ecart:
            s.signalements.append(ecart)
        elif recolte_destructive(d.db, culture, d.ctx.potager_id):
            if not lignes:
                s.signalements.append(f"Aucun pied de {culture} n'est compté en place au carnet : la récolte est notée.")
            elif any(not c.compte for c in lignes):
                s.signalements.append(f"Le nombre de pieds de {culture} restant n'est pas sûr : la récolte est notée.")
    _signaler_varietes(s, item.get("variete") or "", lignes)
    _ajouter(d, s, "recolte", item, deduites, extras)


def _perte_en_place(d: _Demande, op: _Operation, s: Sort, cultures: list, culture: str, variete: str,
                    deduites: set) -> None:
    d.connue(culture)
    item = {"action": "perte", "culture": culture, "variete": variete or None,
            "date": d.jour(op, deduites).isoformat()}
    extras = _commun(d, op, s, item)
    _mesures(op, item, "Combien de pieds ?")
    item["parcelle"] = _parcelle_des_cibles(d, op, cultures, deduites)
    lignes = d.lignes_de(culture, variete, item["parcelle"])
    if cultures:
        if len({c.parcelle for c in cultures}) > 1:
            raise _APreciser("Sur quelle parcelle ?", d.choix_cultures(cultures))
        if len(cultures) == 1:
            item["_culture_choisie"] = cultures[0].serie
    else:
        _sur_quelle_parcelle(d, item["parcelle"], lignes)
    d.rattacher(item, deduites)
    d.controler(item)
    _signaler_varietes(s, item.get("variete") or "", lignes)
    _ajouter(d, s, "perte", item, deduites, extras)


def _sortie_de_godets(d: _Demande, op: _Operation, s: Sort, geste: str, lots: list, culture: str, variete: str,
                      deduites: set) -> None:
    """Perte en godet, vente, don : des plants sortent de la pépinière."""
    item = {"action": geste, "culture": culture, "variete": variete or None, "date": d.jour(op, deduites).isoformat()}
    extras = _commun(d, op, s, item)
    _mesures(op, item, "Combien de plants ?")
    item.setdefault("unite", "plants")
    lieu = d.parcelle(op, deduites)
    if lieu:
        item["parcelle"] = lieu[0]
    _une_seule_mesure(item, lots, "Combien sur chaque lot ?", d.choix_lots(lots))
    candidats = lots or [x for x in d.lots_de(culture, variete) if x.godets > 0]
    if len(candidats) > 1 and not item["variete"] and len({x.variete for x in candidats}) > 1:
        raise _APreciser("De quelle variété ?", d.choix_lots(candidats))   # le stock par variété en dépend
    if len(candidats) == 1:
        if not item["variete"] and candidats[0].variete:
            item["variete"] = candidats[0].variete
            deduites.add("variete")
        item["origine_graines_id"] = candidats[0].semis_id
        if candidats[0].numero is not None:
            item["_lot_numero"] = candidats[0].numero
        if not lots:
            deduites.add("lot")
    elif not candidats:
        s.signalements.append(f"Aucun godet de {culture} n'est noté au carnet : c'est noté quand même.")
    if not d.nouvelle(culture):
        try:
            svc_evenements.controler_origine_sortie(d.db, d.ctx, dict(item))
        except svc_evenements.EvenementInvalideError as e:
            raise d.refus(e, culture) from None
    d.controler(item)
    _ajouter(d, s, "don" if op.type == "don" else geste, item, deduites, extras)


def _perte_ou_sortie(d: _Demande, op: _Operation, s: Sort) -> None:
    """[CA5] Une perte dit si elle touche des plants en place ou des godets ; sinon le potager doit le départager."""
    deduites: set = set()
    cultures, lots = d.visees(op)
    culture, variete = d.nom(op, [*cultures, *lots], deduites)
    if not culture:
        raise _APreciser("De quelle culture ?", d.choix_cultures() + d.choix_lots())
    if cultures and lots:
        raise _APreciser("Plants en place ou godets ?", d.choix_cultures(cultures) + d.choix_lots(lots))
    if op.type in ("vendu", "don"):
        if cultures:
            raise _APreciser("Une vente ou un don sort des godets, pas des plants en place.",
                             d.choix_lots(d.lots_de(culture, variete)))
        return _sortie_de_godets(d, op, s, "vendu", lots, culture, variete, deduites)
    touche = op["touche"]
    if (lots and touche == contrat.EN_PLACE) or (cultures and touche == contrat.GODETS):
        raise _APreciser("La cible désignée contredit « plants en place ou godets ».",
                         d.choix_cultures() + d.choix_lots())
    en_place, godets = d.lignes_de(culture, variete), [x for x in d.lots_de(culture, variete) if x.godets > 0]
    cote = contrat.EN_PLACE if cultures else contrat.GODETS if lots else touche
    if cote not in (contrat.EN_PLACE, contrat.GODETS):
        if en_place and godets:
            raise _APreciser(f"{culture} : des plants en place ou des godets ?",
                             d.choix_cultures(en_place) + d.choix_lots(godets))
        cote = contrat.GODETS if godets else contrat.EN_PLACE
    if cote == contrat.GODETS:
        return _sortie_de_godets(d, op, s, "perte_godet", lots, culture, variete, deduites)
    return _perte_en_place(d, op, s, cultures, culture, variete, deduites)


def _semis(d: _Demande, op: _Operation, s: Sort) -> None:
    deduites: set = set()
    culture, variete = d.nom(op, [], deduites)
    if not culture:
        raise _APreciser("Qu'avez-vous semé ?")
    item = {"action": "semis", "culture": culture, "variete": variete or None, "date": d.jour(op, deduites).isoformat()}
    extras = _commun(d, op, s, item)
    _mesures(op, item)
    item["parcelle"] = d.parcelle(op, deduites, obligatoire=True, question="Semé où ?")[0]
    d.controler(item)
    _ajouter(d, s, "semis", item, deduites, extras)
    d.introduites.add(cle(culture))


def _plantation(d: _Demande, op: _Operation, s: Sort) -> None:
    """[CA14] Des plants pris dans un lot désigné en sortent. Un lot unique est lié, plusieurs se demandent."""
    deduites: set = set()
    _cultures, lots = d.visees(op)
    culture, variete = d.nom(op, lots, deduites)
    if not culture:
        raise _APreciser("Qu'avez-vous planté ?", d.choix_lots())
    item = {"action": "plantation", "culture": culture, "variete": variete or None,
            "date": d.jour(op, deduites).isoformat()}
    extras = _commun(d, op, s, item)
    _mesures(op, item, "Combien de plants ?")
    item.setdefault("unite", "plants")
    item["parcelle"] = d.parcelle(op, deduites, obligatoire=True, question="Planté où ?")[0]
    origine = op["origine"]
    godets = [x for x in d.lots_de(culture, variete) if x.godets > 0]
    achat = [{"case": "origine", "valeur": "achete", "libelle": "plants achetés"}]
    if lots and origine == "achete":
        raise _APreciser("Plants achetés, ou pris dans le lot désigné ?", d.choix_lots(lots) + achat)
    if len(lots) > 1:
        raise _APreciser("Combien de plants de chaque lot ?", d.choix_lots(lots))
    if not lots and origine in (None, "inconnue", "godets"):
        if len(godets) > 1:
            raise _APreciser("De quel lot viennent ces plants ?", d.choix_lots(godets) + achat)
        if origine == "godets" and not godets and cle(culture) not in d.introduites:
            raise _APreciser(f"Aucun godet de {culture} n'est en pépinière.", achat)
        lots = godets
        if lots:
            deduites.add("lot")
    if lots:
        lot = lots[0]
        if not item["variete"] and lot.variete:
            item["variete"] = lot.variete
            deduites.add("variete")
        ids = svc_stock.ids_godets_du_lot(d.db, d.ctx, lot.semis_id)
        extras["sources"] = ";".join(str(i) for i in ids) or None
        if lot.numero is not None:
            item["_lot_numero"] = lot.numero
            item["source_evenement_ids"] = extras["sources"]
        if item["quantite"] > lot.godets:
            s.signalements.append(f"{_quantite(item['quantite'], 'plants')} plantés, {lot.godets} en godet dans le lot : "
                                  "l'excédent n'est rattaché à aucun lot.")
        try:
            svc_evenements.controler_origine_sortie(d.db, d.ctx, {**item, "origine_graines_id": lot.semis_id})
        except svc_evenements.EvenementInvalideError as e:
            raise d.refus(e, culture) from None
    elif origine == "achete":
        extras["sources"] = None   # des plants achetés ne sortent d'aucun lot
        if item["variete"] and any(x.variete and cle(x.variete) == cle(item["variete"]) for x in godets):
            s.signalements.append("Un lot en godet porte la même variété : le calcul du stock y retirera quand même "
                                  "ces plants achetés.")
    d.controler(item)
    _ajouter(d, s, "plantation", item, deduites, extras, lot=lots[0] if lots else None)
    d.introduites.add(cle(culture))


def _mise_en_godet(d: _Demande, op: _Operation, s: Sort) -> None:
    deduites: set = set()
    _cultures, lots = d.visees(op)
    culture, variete = d.nom(op, lots, deduites)
    if not culture:
        raise _APreciser("Qu'avez-vous mis en godet ?", d.choix_lots())
    item = {"action": "mise_en_godet", "culture": culture, "variete": variete or None,
            "date": d.jour(op, deduites).isoformat()}
    extras = _commun(d, op, s, item)
    _mesures(op, item, "Combien de plants en godet ?")
    if item["quantite"] != int(item["quantite"]) or item["quantite"] <= 0:
        raise _APreciser("Un nombre de plants entier, au moins 1.")
    item["nb_plants_godets"] = int(item["quantite"])
    lieu = d.parcelle(op, deduites)
    if lieu:
        item["parcelle"] = lieu[0]
    candidats = lots or [x for x in d.lots_de(culture, variete) if x.graines > 0]
    if len(candidats) > 1:
        raise _APreciser("De quel lot viennent ces godets ?", d.choix_lots(candidats))
    if candidats:
        lot = candidats[0]
        item["origine_graines_id"] = lot.semis_id
        if not lots:
            deduites.add("lot")
        if not item["variete"] and lot.variete:
            item["variete"] = lot.variete
            deduites.add("variete")
        etat_lot = svc_stock.lot_pepiniere_par_semis(d.db, d.ctx, lot.semis_id)
        if etat_lot and etat_lot["graines_semees"] > 0:
            reste = lot.graines + int(etat_lot.get("graines_non_levees_soldees") or 0)
            if item["nb_plants_godets"] > reste:
                raise _Impossible(f"{lot.libelle} : {item['nb_plants_godets']} plants demandés, il ne reste que "
                                  f"{reste} graine(s) à repiquer sur ce lot.")
    d.controler(item)
    _ajouter(d, s, "mise_en_godet", item, deduites, extras)
    d.introduites.add(cle(culture))


def _levee(d: _Demande, op: _Operation, s: Sort) -> None:
    deduites: set = set()
    cultures, lots = d.visees(op)
    culture, variete = d.nom(op, [*cultures, *lots], deduites)
    if not culture:
        raise _APreciser("Qu'est-ce qui a levé ?", d.choix_lots() + d.choix_cultures())
    if len(lots) + len(cultures) > 1:
        raise _APreciser("Quelle levée comptez-vous ?", d.choix_lots(lots) + d.choix_cultures(cultures))
    item = {"action": "levee", "culture": culture, "variete": variete or None, "date": d.jour(op, deduites).isoformat()}
    extras = _commun(d, op, s, item)
    _mesures(op, item)
    lieu = d.parcelle(op, deduites)
    item["parcelle"] = lieu[0] if lieu else None
    if cultures and not item["parcelle"] and cultures[0].parcelle:
        item["parcelle"] = cultures[0].parcelle
        deduites.add("parcelle")
    if lots:
        item["origine_graines_id"] = lots[0].semis_id
    copie: dict = {}
    if not d.nouvelle(culture):
        copie = {k: v for k, v in item.items() if v is not None}
        try:
            svc_evenements.resoudre_lot_levee(d.db, d.ctx, copie)
        except svc_evenements.EvenementInvalideError as e:
            raise d.refus(e, culture) from None
        s.signalements += copie.get("_alertes_levee") or []
        if item.get("quantite") is None and not copie.get("_levee_pleine_terre"):
            raise _APreciser("Combien ont levé ?")
    _ajouter(d, s, "levee", item, deduites, extras, resolu=copie)


def _deplacement(d: _Demande, op: _Operation, s: Sort) -> None:
    deduites: set = set()
    _cultures, lots = d.visees(op)
    culture, variete = d.nom(op, lots, deduites)
    if not culture and not lots:
        raise _APreciser("Qu'avez-vous déplacé ?", d.choix_lots())
    lieu = d.parcelle(op, deduites)
    if lieu is None:
        raise _APreciser("Déplacé où ?", d.choix_parcelles(pepiniere=True))
    jour = d.jour(op, deduites)
    for lot in lots or [None]:
        item = {"action": "deplacement", "culture": lot.culture if lot else culture,
                "variete": (lot.variete if lot else variete) or None, "parcelle": lieu[0], "date": jour.isoformat()}
        extras = _commun(d, op, s, item)
        _mesures(op, item)
        _une_seule_mesure(item, lots, "Combien de chaque lot ?", d.choix_lots(lots))
        if lot:
            item["origine_graines_id"] = lot.semis_id
        copie: dict = {}
        if not d.nouvelle(item["culture"]):
            copie = {k: v for k, v in item.items() if v is not None}
            try:
                svc_evenements.resoudre_lot_deplacement(d.db, d.ctx, copie, d.db.get(Parcelle, lieu[2]))
            except svc_evenements.EvenementInvalideError as e:
                raise d.refus(e, item["culture"]) from None
        d.controler(item)
        _ajouter(d, s, "deplacement", item, deduites, extras, resolu=copie)


def _cloture_lot(d: _Demande, op: _Operation, s: Sort) -> None:
    deduites: set = set()
    _cultures, lots = d.visees(op)
    culture, variete = d.nom(op, lots, deduites)
    if not culture and not lots:
        raise _APreciser("Quel lot clôturer ?", d.choix_lots())
    jour = d.jour(op, deduites)
    dite = op.nombre("quantite")
    for lot in lots or [None]:
        item = {"action": "cloture_lot", "culture": lot.culture if lot else culture,
                "variete": (lot.variete if lot else variete) or None, "date": jour.isoformat()}
        extras = _commun(d, op, s, item)
        if lot:
            item["origine_graines_id"] = lot.semis_id
        copie = {k: v for k, v in item.items() if v is not None}
        try:
            svc_evenements.resoudre_lot_cloture(d.db, d.ctx, copie)
        except svc_evenements.EvenementInvalideError as e:
            raise d.refus(e, item["culture"]) from None
        if dite is not None and dite != copie["quantite"]:
            raise _APreciser(f"Le lot compte {copie['quantite']} plant(s) en godet, vous en dites {dite:g}.",
                             d.choix_lots(lots))
        _ajouter(d, s, "cloture_lot", item, deduites, extras, resolu=copie)


def _fin_culture(d: _Demande, op: _Operation, s: Sort) -> None:
    """[CA6] Une ou plusieurs cultures en place. Elle clôt ce qui reste ; en retirer une partie est une perte."""
    deduites: set = set()
    cultures, lots = d.visees(op)
    if lots:
        raise _APreciser("Un lot en pépinière se clôture ; une fin de culture vise ce qui est en place.",
                         d.choix_cultures() + d.choix_lots(lots))
    culture, variete = d.nom(op, cultures, deduites)
    jour = d.jour(op, deduites)
    lieu = d.parcelle(op, deduites)
    parcelle = lieu[0] if lieu else None
    dite = op.nombre("quantite")

    def item_de(culture_: str, variete_: str, parcelle_: Optional[str], **autres: Any) -> tuple[dict, dict]:
        item = {"action": "fin_culture", "culture": culture_, "variete": variete_ or None, "parcelle": parcelle_,
                "date": jour.isoformat(), **autres}
        return item, _commun(d, op, s, item)

    if cultures:
        lignes: dict[tuple, list[CultureCible]] = {}
        for c in cultures:
            if parcelle and c.parcelle != parcelle:
                raise _APreciser(f"La culture désignée n'est pas sur « {parcelle} ».", d.choix_cultures(cultures))
            if c.depuis and c.depuis > jour:
                raise _Impossible(f"{c.culture} n'est en place que depuis le {c.depuis:%d/%m/%Y}.")
            lignes.setdefault((c.culture, c.variete, c.parcelle), []).append(c)
        if dite is not None and (len(lignes) > 1 or cultures[0].restant != dite):
            raise _APreciser(f"Terminer la culture, ou noter {dite:g} pied(s) perdus ?",
                             [{"case": "type", "valeur": "perte", "libelle": f"perte de {dite:g}"},
                              *d.choix_cultures(cultures)])
        for (nom, var, ou), visees in lignes.items():
            toutes = [c for c in d.potager.cultures if (c.culture, c.variete, c.parcelle) == (nom, var, ou)]
            if len(toutes) > len(visees):
                raise _APreciser("Le carnet ne termine pas un seul des deux semis d'une même ligne : les deux ?",
                                 d.choix_cultures(toutes))
            item, extras = item_de(nom, var, ou, _ligne_exacte=True, _series=";".join(c.serie for c in visees))
            _ajouter(d, s, "fin_culture", item, deduites, extras)
        return

    if not culture:
        sur = [c for c in d.potager.cultures if not parcelle or c.parcelle == parcelle]
        if not parcelle or len({c.culture for c in sur}) != 1:
            raise _APreciser("La fin de quelle culture ?", d.choix_cultures(sur))
        culture, _ = sur[0].culture, deduites.add("culture")
    d.connue(culture)
    item, extras = item_de(culture, variete, parcelle)
    if dite is not None:
        item["quantite"], item["unite"] = dite, op.unites.get("quantite")
    if not d.nouvelle(culture):
        copie = {k: v for k, v in item.items() if v is not None}
        try:
            _, fins = svc_evenements.preparer_fin_culture(
                d.db, d.ctx, copie, d.db.get(Parcelle, lieu[2]) if lieu and lieu[2] else None)
        except svc_evenements.EvenementInvalideError as e:
            raise d.refus(e, culture) from None
        total = sum(f["quantite"] or 0 for f in fins)
        if dite is not None and (copie["action"] != "fin_culture" or total != dite):
            raise _APreciser(f"Terminer la culture, ou noter {dite:g} pied(s) perdus ?",
                             [{"case": "type", "valeur": "perte", "libelle": f"perte de {dite:g}"},
                              *d.choix_cultures(d.lignes_de(culture, variete, parcelle))])
    _ajouter(d, s, "fin_culture", item, deduites, extras)


def _soin(d: _Demande, op: _Operation, s: Sort) -> None:
    """Soins et constats : culture et parcelle facultatives ; rien de dit n'est refusé pour une case vide."""
    deduites: set = set()
    cultures, lots = d.visees(op)
    culture, variete = d.nom(op, [*cultures, *lots], deduites)
    jour = d.jour(op, deduites)
    lieu = d.parcelle(op, deduites)
    parcelle = _parcelle_des_cibles(d, op, cultures, deduites) if cultures else (lieu[0] if lieu else None)
    note = _texte(op["note"])
    if op.type == "observation" and not note:
        raise _APreciser("Que voulez-vous noter ?")
    if culture:
        d.connue(culture)
    paires = [(culture, variete, parcelle)]
    if not culture and parcelle is None and cultures:
        paires = list(dict.fromkeys((c.culture, c.variete, c.parcelle) for c in cultures))
    for culture_, variete_, parcelle_ in paires:
        item = {"action": op.type, "culture": culture_ or None, "variete": variete_ or None, "parcelle": parcelle_,
                "date": jour.isoformat()}
        extras = _commun(d, op, s, item)
        _mesures(op, item)
        _une_seule_mesure(item, paires, "Combien sur chaque culture ?", d.choix_cultures(cultures))
        d.rattacher(item, deduites)
        d.controler(item)
        _ajouter(d, s, op.type, item, deduites, extras)
        if op.type == "observation":
            ecriture = s.ecritures[-1]
            ecriture["genre"] = "observation"
            if item.get("quantite") is not None:
                ecriture["item"]["commentaire"] = (
                    f"{ecriture['item'].get('commentaire', note)} · {_quantite(item['quantite'], item.get('unite'))}")


# ═════════════════════════════════════════════════════════════════════════════
# Parcelles, corrections, carnet, rappels
# ═════════════════════════════════════════════════════════════════════════════
def _creer_parcelle(d: _Demande, op: _Operation, s: Sort) -> None:
    nom = _texte(op["parcelle"])
    if not nom:
        raise _APreciser("Quel nom pour la parcelle ?")
    if d.potager.parcelle(nom) or cle(nom) in d.parcelles_a_creer:
        raise _Impossible(f"La parcelle « {nom} » existe déjà.")
    surface, type_pepiniere = op.nombre("superficie_m2"), op["pepiniere"]
    d.parcelles_a_creer[cle(nom)] = (nom, bool(type_pepiniere))
    s.ecritures.append({"genre": "parcelle_creer", "nom": nom, "superficie_m2": surface, "pepiniere": type_pepiniere})
    s.lignes.append(" · ".join(x for x in (f"créer la parcelle {nom}", f"{surface:g} m²" if surface else "",
                                            f"pépinière {type_pepiniere}" if type_pepiniere else "") if x))


def _modifier_parcelle(d: _Demande, op: _Operation, s: Sort) -> None:
    lieu = d.parcelle(op, set(), obligatoire=True, question="Quelle parcelle modifier ?")
    champs: dict = {}
    nouveau = _texte(op["nouveau_nom"])
    if nouveau:
        autre = d.potager.parcelle(nouveau)
        if autre and autre.id != lieu[2]:
            raise _Impossible(f"La parcelle « {autre.nom} » existe déjà.")
        champs["nom"] = nouveau
    if op["superficie_m2"] is not None:
        champs["superficie_m2"] = op.nombre("superficie_m2")
    if op["pepiniere"]:
        champs |= {"est_pepiniere": True, "type_pepiniere": op["pepiniere"]}
    if not champs:
        raise _APreciser(f"Que changer sur « {lieu[0]} » ?")
    s.ecritures.append({"genre": "parcelle_modifier", "nom": lieu[0], "champs": champs})
    dits = [f"{k} : {v}" for k, v in champs.items() if k != "est_pepiniere"]
    s.lignes.append(" · ".join([f"modifier la parcelle {lieu[0]}", *dits]))


def _geste_vise(d: _Demande, op: _Operation):
    visees = [g for g in (etat.geste(d.db, d.ctx, c) for c in op.cibles) if g is not None]
    if len(visees) != 1:
        raise _APreciser("Quel geste ?", [{"case": "cibles", "valeur": g.id, "libelle": g.libelle}
                                          for g in d.potager.gestes])
    return visees[0]


def _correction(d: _Demande, op: _Operation, s: Sort) -> None:
    """Seules les cases dites et différentes changent ; la date du jour, déduite d'office, ne redate rien."""
    geste = _geste_vise(d, op)
    changes: dict = {}
    jour = op["date"]
    if jour and op.sources.get("date") != contrat.DEDUITE:
        jour = d.jour(op, set()).isoformat()
        if geste.date is None or jour != geste.date.date().isoformat():
            changes["date"] = jour
    culture = _texte(op["culture"])
    if culture and cle(culture) != cle(geste.culture):
        changes["culture"] = d.potager.noms_cultures.get(cle(culture), culture)
    variete = _texte(op["variete"])
    if variete and cle(variete) != cle(geste.variete):
        changes["variete"] = variete
    if op["parcelle"]:
        lieu = d.parcelle(op, set())
        if lieu[2] != geste.parcelle_id:
            changes["parcelle"], changes["_parcelle_id"] = lieu[0], lieu[2]
    q, p = op.nombre("quantite"), op.nombre("poids")
    if q is not None and p is not None:
        raise _APreciser("Corriger le nombre, ou le poids ?")
    nombre = q if q is not None else p
    unite = op.unites.get("quantite") if q is not None else (op.unites.get("poids") or "kg") if p is not None else None
    if nombre is not None and nombre != geste.quantite:
        changes["quantite"] = nombre
    if unite and cle(unite) != cle(geste.unite) and not (est_en_pieds(unite) and est_en_pieds(geste.unite)):
        changes["unite"] = unite
    if op["note"]:
        changes["commentaire"] = _texte(op["note"])
    if not changes:
        raise _APreciser("Que corriger sur ce geste ?")
    try:
        parcelle_id = changes.get("_parcelle_id", geste.parcelle_id)
        svc_evenements.valider_evenement(
            d.db, d.ctx, action=geste.type_action, culture=changes.get("culture", geste.culture),
            variete=changes.get("variete", geste.variete),
            parcelle=d.db.get(Parcelle, parcelle_id) if parcelle_id else None,
            quantite=changes.get("quantite", geste.quantite), unite=changes.get("unite", geste.unite),
            contexte_semis=geste.contexte_semis,
        )
    except svc_evenements.EvenementInvalideError as e:
        raise d.refus(e, geste.culture or "") from None
    s.ecritures.append({"genre": "correction", "evenement_id": geste.id, "champs": changes})
    avant = etat.GesteCible("", geste.id, geste.type_action or "", geste.culture or "", geste.variete or "", None,
                            geste.quantite, geste.unite or "", geste.date.date() if geste.date else None).libelle
    s.lignes.append(f"corriger « {avant} » : " + ", ".join(f"{k} → {v}" for k, v in changes.items() if k[0] != "_"))


def _annulation(d: _Demande, op: _Operation, s: Sort) -> None:
    geste = _geste_vise(d, op)
    visee = etat.GesteCible("", geste.id, geste.type_action or "", geste.culture or "", geste.variete or "", None,
                            geste.quantite, geste.unite or "", geste.date.date() if geste.date else None).libelle
    s.au_bouton = True
    s.ecritures.append({"genre": "annulation", "evenement_id": geste.id})
    s.lignes.append(f"effacer « {visee} »")


def _note_carnet(d: _Demande, op: _Operation, s: Sort) -> None:
    note = _texte(op["note"])
    if not note:
        raise _APreciser("Que dois-je retenir ?")
    try:
        svc_carnet.valider_fait(note)
    except svc_carnet.CarnetError as e:
        raise _Impossible(str(e)) from None
    s.ecritures.append({"genre": "note", "texte": note})
    s.lignes.append(f"retenir au carnet : {note}")


def _rappel(d: _Demande, op: _Operation, s: Sort) -> None:
    objet = _texte(op["note"])
    if not objet:
        raise _APreciser("Que dois-je vous rappeler ?")
    if len(objet) > svc_rappels.OBJET_LONGUEUR_MAX:
        raise _Impossible("Ce rappel est trop long.")
    jour = d.jour(op, set(), a_venir=True)
    s.ecritures.append({"genre": "rappel", "objet": objet, "date": jour.isoformat()})
    s.lignes.append(f"rappel le {jour:%d/%m/%Y} : {objet}")


_CONTROLES = {
    "semis": _semis, "plantation": _plantation, "mise_en_godet": _mise_en_godet, "levee": _levee,
    "deplacement": _deplacement, "cloture_lot": _cloture_lot, "fin_culture": _fin_culture, "recolte": _recolte,
    "perte": _perte_ou_sortie, "vendu": _perte_ou_sortie, "don": _perte_ou_sortie,
    **{g: _soin for g in _SOINS},
    "creer_parcelle": _creer_parcelle, "modifier_parcelle": _modifier_parcelle, "correction": _correction,
    "annulation": _annulation, "note_carnet": _note_carnet, "rappel": _rappel,
}


def _une(d: _Demande, rang: int, brut: Any) -> Sort:
    s = Sort(rang, _texte(brut.get("type")) if isinstance(brut, dict) else "")
    try:
        if s.type not in _CONTROLES:
            raise _Impossible(f"Je ne sais pas noter « {s.type or 'ceci'} ».")
        require_role(d.ctx, "editor", "enregistrer d'action")
        require_potager_non_archive(d.db, d.ctx, "enregistrer d'action")
        operation = _Operation(brut)
        d.inconnues = {case for case, source in operation.sources.items() if source == contrat.INCONNUE}
        _CONTROLES[s.type](d, operation, s)
    except _APreciser as e:
        s.sort, s.motifs, s.choix = A_PRECISER, [e.motif], e.choix
    except _Impossible as e:
        s.sort, s.motifs = IMPOSSIBLE, [str(e)]
    except Exception as e:  # noqa: BLE001 — une opération en panne n'en bloque aucune autre, et se dit (CA8)
        s.sort, s.motifs = IMPOSSIBLE, [str(e) or "Cette opération n'a pas pu être contrôlée."]
        log.warning("[US-394] Opération %s (%s) non contrôlée : %s", rang, s.type, type(e).__name__, exc_info=True)
    if s.sort != PRETE:
        s.ecritures, s.lignes = [], [LIBELLES.get(s.type, s.type.replace("_", " ")) or "opération illisible"]
        if isinstance(brut, dict) and _texte(brut.get("culture")):
            s.lignes[0] += f" · {_texte(brut.get('culture'))}"
    log.info("[US-394] Opération %s « %s » : %s%s", rang, s.type, s.sort, f" ({s.motifs[0]})" if s.motifs else "")
    return s


def verifier(db: Session, ctx: TenantContext, operations: list, aujourd_hui: Optional[date] = None) -> list[Sort]:
    """Un sort par opération, dans l'ordre reçu. Rien n'est écrit."""
    d = _Demande(db, ctx, aujourd_hui or date.today())
    sorts: dict[int, Sort] = {}
    creations = [i for i, o in enumerate(operations) if isinstance(o, dict) and o.get("type") == "creer_parcelle"]
    for i in [*creations, *(i for i in range(len(operations)) if i not in creations)]:   # les parcelles d'abord
        sorts[i] = _une(d, i + 1, operations[i])
    return [sorts[i] for i in range(len(operations))]
