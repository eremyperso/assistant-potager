"""
[US-366] Le bilan de saison : chaque culture de saison, de son origine à sa fin, avec ses chiffres
=============================================================================================
**Seul endroit où le bilan est calculé.** Lecture seule : aucune écriture, aucun appel modèle.

Une **culture de saison** (D1) est une série (US-070, US-320) sur UNE parcelle : le couple
(id du geste d'origine, id de la parcelle), écrit `"<serie_id>-<parcelle_id>"`. Un lot planté
sur deux parcelles fait deux cultures de saison, regroupables par lot à l'affichage.

La **saison** (D2) est l'année civile. Une culture appartient à toutes les saisons où elle a été
en terre (de sa plantation ou de son semis en place jusqu'à sa fin ; sans fin, jusqu'à la date
lue). Les quantités se comptent à la date des gestes : les kg de juillet 2027 sont dans 2027.

Le **rattachement** (D3) suit le lien écrit au geste d'abord (US-364), les règles d'avant ensuite :
c'est la lecture de `culture_de_saison.lire_saisons`, étendue à toute l'histoire du potager. Un
geste rattaché par une règle le dit (« récolte rattachée par la parcelle »).

Le **statut** (D7), à la date lue :

* **terminée** : une fin de culture notée, ou une ligne soldée (pieds perdus, et pour une culture
  végétative pieds récoltés en pièces, autant que de pieds en terre) ;
* **à clore** : sans fin, 30 jours après la dernière récolte d'une culture végétative, 60 jours
  sans geste sinon, et jamais tant que la récolte attendue par le calendrier recalé est à venir ;
* **vivace** [US-377] : le référentiel porte la mention « vivace » pour la culture (durée de
  récolte, entrée sans variété = toutes les variétés) et aucune fin n'est notée ; jamais « à
  clore », quelle que soit l'ancienneté de son dernier geste. Une fin notée la rend « terminée » ;
  l'année de plantation est une information (`plantee_en`), pas un statut ;
* **en cours** : le reste.

Dans une saison passée, une culture qui a continué au-delà (geste ou fin plus tard) est « en
cours ». Les seuils sont à mesurer (D7) : ils vivent ici et nulle part ailleurs.

Une donnée manquante est nommée, jamais estimée (CA4) : un rendement sans dénominateur connu
n'est pas calculé.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date as _date, datetime
from typing import Optional, Union

from sqlalchemy import func
from sqlalchemy.orm import Session
from unidecode import unidecode

from app.services import calendrier_cultural as svc_calendrier
from app.services import culture_de_saison as svc_saison
from app.services import etapes_culture as svc_etapes
from app.services import familles as svc_familles
from app.services import recalage_calendrier as svc_recalage
from app.services import rotation as svc_rotation
from app.services import suivi_culture as svc_suivi
from app.services.context import TenantContext
from database.models import Evenement, Parcelle
from utils.culture_resolve import normaliser_culture
from utils.reste_pieds import est_en_pieds, poids_et_pieds, recoltes_non_comptees
from utils.stock import calcul_lots_pepiniere

log = logging.getLogger("potager")

# ── Vocabulaire ──────────────────────────────────────────────────────────────
STATUT_EN_COURS = "en_cours"
STATUT_A_CLORE = "a_clore"
STATUT_TERMINEE = "terminee"
#: [US-377] Culture que le référentiel dit vivace : jamais « à clore » tant qu'aucune fin n'est notée.
STATUT_VIVACE = "vivace"
STATUTS: tuple[str, ...] = (STATUT_EN_COURS, STATUT_A_CLORE, STATUT_TERMINEE, STATUT_VIVACE)
#: [US-377] Mention libre du référentiel (`durees.recolte`) qui désigne une vivace.
MENTION_VIVACE = "vivace"

#: [D7] Seuils « à clore », à mesurer sur les potagers réels.
SEUIL_A_CLORE_VEGETATIF_JOURS = 30
SEUIL_A_CLORE_JOURS = 60

ORIGINE_LOT = "lot"
ORIGINE_SEMIS_DIRECT = "semis_direct"
ORIGINE_PLANT_ACHETE = "plant_achete"

#: Gestes de la chaîne écrite (semis → godet → plantation) et du lot : leur lien est enregistré.
RATTACHE_CHAINE = svc_recalage.RATTACHE_ECRIT

_POIDS_KG = {"kg": 1.0, "kilo": 1.0, "kilos": 1.0, "g": 0.001, "gramme": 0.001, "grammes": 0.001, "mg": 1e-6}
_PIECES = {"piece", "pieces", "unite", "unites", "u", "fruit", "fruits"}
_BOTTES = {"botte", "bottes"}
_SURFACES = {"m2", "m²", "metrecarre", "metrescarres"}
_LONGUEURS = {"m", "metre", "metres", "ml"}
_RANGS = {"rang", "rangs"}
_PIEDS = {"", "plant", "plants", "pied", "pieds", "plante", "plantes", "godet", "godets"}

_NOMS_GESTE = {
    svc_recalage.ACTION_RECOLTE: "récolte",
    svc_recalage.ACTION_PERTE: "perte",
    svc_recalage.ACTION_FIN_CULTURE: "fin de culture",
}
#: [CA4] Ce qu'un bilan dit d'un geste rattaché par une règle (le lien écrit ne se dit pas).
_LIBELLES_REGLE = {
    svc_recalage.RATTACHE_PARCELLE: "rattachée par la parcelle",
    svc_recalage.RATTACHE_SEULE_PARCELLE: "rattachée car la culture n'était en place que sur cette parcelle",
    svc_recalage.RATTACHE_DATE: "rattachée par la date",
}
RATTACHE_LIGNE = "ligne"   # soin ou note sans lien : la ligne et la date


def _est_vivace(itineraire) -> bool:
    """[US-377 / CA1, CA5] Le référentiel porte la mention « vivace » pour la durée de récolte.

    L'itinéraire lu d'une variété hérite des durées de la culture : la mention posée sur l'entrée
    sans variété vaut pour toutes les variétés. Sans itinéraire (culture inconnue), rien n'est déduit."""
    duree = itineraire.duree(svc_calendrier.ETAPE_RECOLTE) if itineraire is not None else None
    mention = (duree.mention or "") if duree is not None else ""
    return unidecode(mention).strip().lower() == MENTION_VIVACE


def culture_vivace(db: Session, culture: str, potager_id: Optional[int]) -> bool:
    """[US-377, US-402 / CA16] La culture (toutes variétés) est-elle vivace pour ce potager ?"""
    itineraires = svc_calendrier.lire_calendrier(db, culture, potager_id).itineraires
    return _est_vivace(itineraires[0] if itineraires else None)


def _unite(valeur: Optional[str]) -> str:
    return unidecode((valeur or "").strip().lower()).replace(" ", "")


def _unite_recolte(valeur: Optional[str]) -> str:
    """Pièces et bottes à part, jamais converties (CA3) ; une autre unité reste telle quelle."""
    u = _unite(valeur)
    if u in _PIECES:
        return "pièces"
    if u in _BOTTES:
        return "bottes"
    return (valeur or "").strip().lower() or "pièces"


def _kg(e: Evenement) -> Optional[float]:
    """Le poids d'une récolte en kg, None si elle n'est pas pesée."""
    facteur = _POIDS_KG.get(_unite(e.unite))
    if facteur is None or not e.quantite:
        return None
    return float(e.quantite) * facteur


def _jour(e: Evenement) -> _date:
    return e.date.date() if isinstance(e.date, datetime) else e.date


def _arrondi(valeur: Optional[float], chiffres: int = 2) -> Optional[float]:
    return round(valeur, chiffres) if valeur is not None else None


def _iso(jour: Optional[_date]) -> Optional[str]:
    return jour.isoformat() if jour else None


# ── Modèle ───────────────────────────────────────────────────────────────────
@dataclass
class CultureDeSaison:
    """[CA2, CA3] Une culture de saison et ses chiffres, sur toute sa vie (jusqu'à la date lue)."""
    serie_id: int
    parcelle_id: int
    parcelle: Optional[str]
    culture: str
    cle_culture: str
    variete: Optional[str]
    famille: Optional[str]
    origine: dict
    debut: _date
    en_terre_le: _date
    fin: Optional[_date]
    fin_notee: bool
    statut: str
    #: [US-377 / CA4] Le référentiel dit la culture vivace (même une fois terminée).
    vivace: bool
    dernier_geste: _date
    etapes: dict
    pepiniere: Optional[dict]
    en_terre: dict
    recolte: dict
    rendement: dict
    durees: dict
    manquants: list[dict]
    #: id d'événement → comment il a été rattaché à cette culture
    rattachements: dict[int, str] = field(default_factory=dict)
    #: (jour, kg ou None, unité, quantité) de chaque récolte, pour compter à la date des gestes
    _recoltes: list[tuple] = field(default_factory=list, repr=False)
    #: (jour, quantité) de chaque perte en terre
    _pertes: list[tuple] = field(default_factory=list, repr=False)
    _gestes: list[Evenement] = field(default_factory=list, repr=False)
    numero_lot: Optional[int] = None
    semis_lot_id: Optional[int] = None
    #: [US-373] Ce qui cloche ou ressort, calculé sans modèle (`bilan_signaux`)
    signaux: list[dict] = field(default_factory=list)
    #: [US-374] La fin notée (pour corriger sa date)
    fin_id: Optional[int] = None

    @property
    def id(self) -> str:
        return f"{self.serie_id}-{self.parcelle_id}"

    def appartient_a(self, annee: int, jour: _date) -> bool:
        """[D2] En terre pendant l'année : de la mise en terre à la fin (ou à la date lue)."""
        derniere = (self.fin or jour).year
        return self.en_terre_le.year <= annee <= derniere

    def statut_en(self, annee: int, jour: _date) -> str:
        """[CA6] Le statut dans une saison : une culture qui a continué au-delà y est « en cours »."""
        if self.statut == STATUT_VIVACE:
            return STATUT_VIVACE    # [US-377 / CA4] elle le reste d'une saison à l'autre
        fin_saison = _date(annee, 12, 31)
        if self.fin is not None:
            return STATUT_TERMINEE if self.fin <= fin_saison else STATUT_EN_COURS
        if fin_saison >= jour or self.dernier_geste <= fin_saison:
            return self.statut
        return STATUT_EN_COURS

    def recolte_de(self, annee: int) -> dict:
        """[D2] Ce qui a été récolté sur cette culture pendant l'année, à la date des gestes."""
        kg = 0.0
        autres: dict[str, float] = {}
        for jour, poids, unite, quantite in self._recoltes:
            if jour.year != annee:
                continue
            if poids is not None:
                kg += poids
            elif quantite:
                autres[unite] = autres.get(unite, 0.0) + quantite
        return {"kg": round(kg, 2), "autres": _autres(autres)}

    def en_dict(self, annee: Optional[int] = None, jour: Optional[_date] = None) -> dict:
        resultat = {
            "id": self.id,
            "serie_id": self.serie_id,
            "parcelle_id": self.parcelle_id,
            "parcelle": self.parcelle,
            "culture": self.culture,
            "variete": self.variete,
            "famille": self.famille,
            "origine": self.origine,
            "debut": _iso(self.debut),
            "en_terre_le": _iso(self.en_terre_le),
            "fin": _iso(self.fin),
            "fin_notee": self.fin_notee,
            "statut": self.statut,
            "vivace": self.vivace,
            "plantee_en": self.en_terre_le.year,
            "dernier_geste": _iso(self.dernier_geste),
            "etapes": self.etapes,
            "pepiniere": self.pepiniere,
            "en_terre": self.en_terre,
            "recolte": self.recolte,
            "rendement": self.rendement,
            "durees": self.durees,
            "manquants": self.manquants,
            "signaux": self.signaux,
            "fin_id": self.fin_id,
        }
        if annee is not None and jour is not None:
            resultat["saison"] = annee
            resultat["statut"] = self.statut_en(annee, jour)
            resultat["recolte_saison"] = self.recolte_de(annee)
            # [US-373] « à clore » est un signal de la saison affichée : une culture qui a continué n'y est pas.
            if resultat["statut"] != STATUT_A_CLORE:
                resultat["signaux"] = [s for s in self.signaux if s["code"] != STATUT_A_CLORE]
        return resultat


def _autres(autres: dict[str, float]) -> list[dict]:
    return [{"unite": u, "quantite": round(q, 2)} for u, q in sorted(autres.items())]


# ── Calcul d'une culture de saison ───────────────────────────────────────────
def _quantite(e: Optional[Evenement]) -> Optional[float]:
    return float(e.quantite) if e is not None and e.quantite else None


def _mode(geste: Evenement, saison: svc_saison._Saison, par_semis: set[int]) -> str:
    """[CA2] Comment un geste a été rattaché : lien écrit (ou chaîne du lot), sinon la règle."""
    action = geste.type_action
    if action in (svc_recalage.ACTION_SEMIS, svc_recalage.ACTION_PLANTATION, svc_recalage.ACTION_GODET,
                  svc_recalage.ACTION_LEVEE) or geste.origine_graines_id in par_semis:
        return RATTACHE_CHAINE
    if geste.id in saison.tuile.rattachements:
        return saison.tuile.rattachements[geste.id]
    liens = {int(i) for i in (geste.source_evenement_ids or "").split(";") if i.strip().isdigit()}
    return svc_recalage.RATTACHE_ECRIT if saison.serie.origine.id in liens else RATTACHE_LIGNE


def _soldee_le(
    pieds: Optional[float], pertes: list[Evenement], recoltes_pieces: list[Evenement],
) -> Optional[_date]:
    """[E5, E8] Le jour où la ligne a été soldée : autant de pieds sortis que de pieds en terre."""
    if not pieds:
        return None
    sortis = 0.0
    for e in sorted((*pertes, *recoltes_pieces), key=lambda x: (x.date, x.id)):
        sortis += float(e.quantite or 0)
        if sortis >= pieds:
            return _jour(e)
    return None


def _installe_en_pieds(serie, installations: list[Evenement]) -> bool:
    return bool(installations) and all(
        e is not None and e.quantite and est_en_pieds(e.unite, semis=serie.plantation is None) for e in installations)


def _pieds_inconnus(saison: svc_saison._Saison, installations: list[Evenement], recoltes: list[Evenement]) -> bool:
    """[US-402 / CA1, CA10, CA13] Une culture récoltée dont on ne sait pas combien de pieds sont partis :
    aucune récolte ne la termine. Jamais une reproductrice ni une vivace (CA15, CA16)."""
    tuile = saison.tuile
    if not recoltes or tuile.organe == "reproducteur" or _est_vivace(tuile.itineraire):
        return False
    return (not _installe_en_pieds(saison.serie, installations)
            or recoltes_non_comptees(recoltes, poids_et_pieds(recoltes)))


def _metres_de_rang(installation: Evenement, parcelle: Optional[Parcelle]) -> Optional[float]:
    """Mètres de rang occupés, s'ils sont dits : longueur sur un rang partagé, quantité en mètres,
    ou rangs entiers d'une planche dont la longueur est connue."""
    if installation.rang_longueur_m:
        return float(installation.rang_longueur_m)
    unite = _unite(installation.unite)
    if installation.quantite and unite in _LONGUEURS:
        return float(installation.quantite)
    if installation.quantite and unite in _RANGS and parcelle is not None and parcelle.longueur_m:
        return float(installation.quantite) * float(parcelle.longueur_m)
    return None


def _ecart(premiere: Optional[_date], attendue: Optional[tuple[_date, _date]]) -> Optional[int]:
    """Jours d'écart de la 1re récolte à la fourchette attendue : négatif en avance, 0 dedans."""
    if premiere is None or attendue is None:
        return None
    if premiere < attendue[0]:
        return (premiere - attendue[0]).days
    if premiere > attendue[1]:
        return (premiere - attendue[1]).days
    return 0


@dataclass
class _Contexte:
    jour: _date
    lecture: svc_saison._Lecture
    lots: dict[int, dict]
    familles: dict[str, str]
    parcelles: dict[int, Parcelle]
    sources: dict[int, str]
    par_semis: set[int]


def _plantes_ailleurs(cle: svc_saison.Cle, ctx: "_Contexte") -> list[dict]:
    """[US-369 / CA3] Où le même lot a été planté ailleurs : parcelle et nombre de pieds, quand ils sont notés."""
    lecture = ctx.lecture
    resultat = []
    for autre in sorted(c for c in lecture.saisons if c[0] == cle[0] and c[1] != cle[1]):
        pieds = sum(
            float(e.quantite or 0) for i, e in lecture.evenements.items()
            if autre in lecture.appartenance.get(i, ()) and e.type_action == svc_recalage.ACTION_PLANTATION
            and e.parcelle_id == autre[1]
        )
        parcelle = ctx.parcelles.get(autre[1])
        resultat.append({"parcelle_id": autre[1], "parcelle": parcelle.nom if parcelle is not None else None,
                         "pieds": int(pieds) if pieds else None})
    return resultat


def _culture(cle: svc_saison.Cle, saison: svc_saison._Saison, ctx: _Contexte) -> CultureDeSaison:
    lecture, jour = ctx.lecture, ctx.jour
    tuile, serie = saison.tuile, saison.serie
    gestes = sorted(
        (e for i, e in lecture.evenements.items() if cle in lecture.appartenance.get(i, ())),
        key=lambda e: (e.date, e.id),
    )
    par_id = {e.id: e for e in gestes}
    organe_vegetatif = tuile.organe == svc_recalage.ORGANE_VEGETATIF
    parcelle = ctx.parcelles.get(cle[1])

    # ── Installation : plantations de la série sur cette parcelle, ou semis en place ─────
    plantations = [e for e in gestes if e.type_action == svc_recalage.ACTION_PLANTATION and e.parcelle_id == cle[1]]
    installation_geste = serie.plantation or serie.origine
    installation = lecture.evenements.get(installation_geste.id) or par_id.get(installation_geste.id)
    manquants: list[dict] = []
    surface_m2: Optional[float] = None
    semis_en_place: Optional[dict] = None
    if serie.plantation is not None:
        connues = [q for q in (_quantite(e) for e in plantations) if q]
        pieds = sum(connues) if connues else None
        if len(connues) < len(plantations):
            manquants.append({"code": "pieds_non_notes", "libelle": "nombre de pieds non noté"})
        solde_sur = pieds
    else:
        q, u = _quantite(installation), _unite(installation.unite if installation else None)
        semis_en_place = {"quantite": q, "unite": (installation.unite if installation else None)}
        pieds = q if q and u in _PIEDS else None
        surface_m2 = q if q and u in _SURFACES else None
        # Le compte des pieds d'un semis en place suit celui de l'occupation : sa quantité, hors surface.
        solde_sur = q if q and u not in (_SURFACES | _LONGUEURS | _RANGS) else None
        if q is None:
            manquants.append({"code": "semis_non_chiffre", "libelle": "quantité semée non notée"})

    # ── Gestes de la vie en terre ────────────────────────────────────────────
    recoltes = [lecture.evenements[g.id] for g in saison.recoltes if g.id in lecture.evenements]
    pertes = [lecture.evenements[g.id] for g in saison.suivis
              if g.action == svc_recalage.ACTION_PERTE and g.id in lecture.evenements]
    fins = [lecture.evenements[g.id] for g in saison.suivis
            if g.action == svc_recalage.ACTION_FIN_CULTURE and g.id in lecture.evenements]
    pieds_perdus = sum(float(e.quantite or 0) for e in pertes)
    pieds_termines = sum(float(e.quantite or 0) for e in fins)
    recoltes_pieces = [e for e in recoltes if _kg(e) is None and e.quantite] if organe_vegetatif else []
    # [US-402 / CA7] Un poids dit avec son nombre de pieds est UNE récolte, et elle a un poids.
    poids_accompagnes = poids_et_pieds(recoltes)
    comptees_et_pesees = set(poids_accompagnes.values())
    pieds_inconnus = _pieds_inconnus(saison, plantations or [installation], recoltes)
    if pieds_inconnus:
        solde_sur = None
        manquants.append({"code": "pieds_recoltes_inconnus", "libelle": "nombre de pieds récoltés non connu"})

    # ── Récolte ──────────────────────────────────────────────────────────────
    kg = 0.0
    autres: dict[str, float] = {}
    sans_poids = 0
    lignes_recolte = []
    for e in recoltes:
        poids = _kg(e)
        unite = _unite_recolte(e.unite)
        if poids is not None:
            kg += poids
        else:
            sans_poids += e.id not in comptees_et_pesees
            if e.quantite:
                autres[unite] = autres.get(unite, 0.0) + float(e.quantite)
        lignes_recolte.append((_jour(e), poids, unite, float(e.quantite or 0)))
    jours_recolte = sorted(_jour(e) for e in recoltes)
    premiere = jours_recolte[0] if jours_recolte else None
    derniere = jours_recolte[-1] if jours_recolte else None

    # ── Fin et statut (D7) ───────────────────────────────────────────────────
    projection = svc_recalage.projeter_serie(
        parcelle_id=cle[1], culture=tuile.nom_culture, variete=tuile.nom_variete, serie=serie,
        recoltes=list(saison.recoltes), itineraire=tuile.itineraire, organe=tuile.organe, date_ref=jour,
    )
    attendue = projection.recolte_attendue
    # Les gestes du lot en pépinière (godets, clôture du lot) ne disent rien de la culture en terre.
    en_terre_le = (serie.plantation or serie.origine).jour
    suivis_ids = {g.id for g in (*saison.recoltes, *saison.suivis)}
    dernier_geste = max(
        (_jour(e) for e in gestes if e.parcelle_id == cle[1] or e.id in suivis_ids), default=en_terre_le,
    )
    fin_notee = saison.fin is not None
    vivace = _est_vivace(tuile.itineraire)
    # [US-377 / CA3] La récolte d'une vivace ne consomme pas les pieds : seules les pertes la soldent.
    fin: Optional[_date] = (
        saison.fin.jour if fin_notee else _soldee_le(solde_sur, pertes, [] if vivace else recoltes_pieces)
    )  # même règle que `_jour_de_fin` (Journal, US-371)
    if fin is not None:
        statut = STATUT_TERMINEE
    elif vivace:
        statut = STATUT_VIVACE
    else:
        if organe_vegetatif and derniere is not None:
            depuis, seuil = derniere, SEUIL_A_CLORE_VEGETATIF_JOURS
        else:
            depuis, seuil = dernier_geste, SEUIL_A_CLORE_JOURS
            if derniere is None and attendue is not None:
                depuis = max(depuis, attendue[1])   # la récolte attendue n'est pas passée : on attend
        statut = STATUT_A_CLORE if (jour - depuis).days > seuil else STATUT_EN_COURS
    if not fin_notee and statut in (STATUT_A_CLORE, STATUT_TERMINEE):
        manquants.insert(0, {"code": "fin_non_notee", "libelle": "fin non notée"})
    if sans_poids:
        manquants.append({"code": "recolte_sans_poids", "libelle": "récolte sans poids", "nombre": sans_poids})

    # ── Rattachements (CA2, CA4) ─────────────────────────────────────────────
    rattachements = {e.id: _mode(e, saison, ctx.par_semis) for e in gestes}
    par_regle: dict[tuple[str, str], list[int]] = {}
    for e in gestes:
        mode = rattachements[e.id]
        if e.type_action in _NOMS_GESTE and mode in _LIBELLES_REGLE:
            par_regle.setdefault((e.type_action, mode), []).append(e.id)
    for (action, mode), ids in par_regle.items():
        manquants.append({
            "code": f"{action}_rattachee_{mode}",
            "libelle": f"{_NOMS_GESTE[action]} {_LIBELLES_REGLE[mode]}",
            "nombre": len(ids), "gestes": ids,
        })

    # ── Pépinière (si lot) ───────────────────────────────────────────────────
    pepiniere = None
    origine_evt = lecture.evenements.get(serie.origine.id)
    numero_lot = origine_evt.numero_lot if origine_evt is not None else None
    if serie.semis is not None and serie.plantation is not None:
        origine = {"type": ORIGINE_LOT, "numero_lot": numero_lot, "date_semis": _iso(serie.semis.jour),
                   "date_plantation": _iso(serie.plantation.jour)}
        lot = ctx.lots.get(serie.semis.id)
        if lot is not None:
            ici = int(pieds or 0)
            pepiniere = {
                "numero_lot": lot.get("numero_lot"),
                "graines_semees": lot.get("graines_semees"),
                "levees": lot.get("nb_leves"),
                "godets": lot.get("plants_obtenus"),
                "perdus": lot.get("nb_pertes_godet"),
                "plantes_ici": ici,
                "plantes_ailleurs": max(0, int(lot.get("nb_plantes") or 0) - ici),
                "ailleurs": _plantes_ailleurs(cle, ctx),
            }
    elif serie.plantation is not None:
        origine = {"type": ORIGINE_PLANT_ACHETE, "date_plantation": _iso(serie.plantation.jour),
                   "texte": ((installation.commentaire or "").strip() or None) if installation else None}
    else:
        origine = {"type": ORIGINE_SEMIS_DIRECT, "date_semis": _iso(serie.origine.jour)}

    # ── Rendement : seulement si le dénominateur est connu (CA3) ─────────────
    # Au gramme près : à deux décimales, 4,5 kg d'ail sur 60 pieds rendraient 0,07 kg/pied.
    metres = _metres_de_rang(installation, parcelle) if installation is not None and kg else None
    rendement = {
        "kg_par_pied": _arrondi(kg / pieds, 3) if kg and pieds else None,
        "kg_par_m2": _arrondi(kg / surface_m2, 3) if kg and surface_m2 else None,
        "kg_par_metre_rang": _arrondi(kg / metres, 3) if kg and metres else None,
    }

    # ── Durées ───────────────────────────────────────────────────────────────
    en_terre_le = (serie.plantation or serie.origine).jour
    debut = serie.origine.jour
    durees = {
        "origine_premiere_recolte": (premiere - debut).days if premiere else None,
        "en_terre_premiere_recolte": (premiere - en_terre_le).days if premiere else None,
        "origine_fin": (fin - debut).days if fin else None,
        "en_terre_fin": (fin - en_terre_le).days if fin else None,
        "recolte_attendue": ({"debut": attendue[0].isoformat(), "fin": attendue[1].isoformat()}
                             if attendue else None),
        "ecart_calendrier_jours": _ecart(premiere, attendue),
    }

    # ── Étapes (US-320), inchangées ──────────────────────────────────────────
    etapes = svc_etapes.etapes_de_serie(
        serie=serie, recoltes=list(saison.recoltes), suivis=list(saison.suivis),
        soldee_le=fin if (fin is not None and not fin_notee) else None,
        itineraire=tuile.itineraire,
        recolte_attendue=attendue if statut != STATUT_TERMINEE else None,
        sources=ctx.sources, date_ref=jour,
    ).en_dict()

    return CultureDeSaison(
        serie_id=cle[0], parcelle_id=cle[1], parcelle=parcelle.nom if parcelle is not None else None,
        culture=tuile.nom_culture, cle_culture=tuile.culture, variete=tuile.nom_variete or None,
        famille=ctx.familles.get(tuile.culture), origine=origine,
        debut=debut, en_terre_le=en_terre_le, fin=fin, fin_notee=fin_notee, statut=statut, vivace=vivace,
        dernier_geste=dernier_geste, etapes=etapes, pepiniere=pepiniere,
        en_terre={
            "pieds_plantes": int(pieds) if pieds is not None and serie.plantation is not None else None,
            "semis": semis_en_place,
            "pieds_perdus": int(pieds_perdus),
            # [US-402 / CA5] Les pieds sortis à la récolte, quand ils sont tous comptés : le reste est celui du plan.
            "pieds_recoltes": (0 if pieds_inconnus or _est_vivace(saison.tuile.itineraire)
                               else int(sum(float(e.quantite) for e in recoltes_pieces))),
            "pieds_termines": int(pieds_termines),
        },
        recolte={
            "kg": round(kg, 2), "autres": _autres(autres), "nb_recoltes": len(recoltes) - len(poids_accompagnes),
            "premiere": _iso(premiere), "derniere": _iso(derniere),
        },
        rendement=rendement, durees=durees, manquants=manquants, rattachements=rattachements,
        _recoltes=lignes_recolte, _pertes=[(_jour(e), float(e.quantite or 0)) for e in pertes],
        _gestes=gestes, numero_lot=numero_lot, fin_id=saison.fin.id if saison.fin is not None else None,
        semis_lot_id=serie.semis.id if (serie.semis is not None and serie.plantation is not None) else None,
    )


# ── Le bilan d'un potager, en une lecture ────────────────────────────────────
@dataclass
class Bilan:
    """Toutes les cultures de saison d'un potager à une date, et ce qui en sort par saison."""
    jour: _date
    cultures: list[CultureDeSaison]
    #: (jour, culture normalisée, nom de culture, kg ou None, unité, quantité, rattachée)
    recoltes: list[tuple]
    lots: dict[int, dict]
    #: [US-370] variété de chaque ligne de `recoltes` : celle de sa culture, sinon celle du geste
    varietes: list[Optional[str]] = field(default_factory=list)

    def cultures_de(self, annee: int) -> list[CultureDeSaison]:
        return [c for c in self.cultures if c.appartient_a(annee, self.jour)]

    def synthese(self, annee: int) -> dict:
        """[CA5] La synthèse d'une saison."""
        cultures = self.cultures_de(annee)
        par_statut = {s: 0 for s in STATUTS}
        for c in cultures:
            par_statut[c.statut_en(annee, self.jour)] += 1

        kg_par_culture: dict[str, float] = {}
        noms: dict[str, str] = {}
        pieces: dict[tuple[str, str], float] = {}
        kg_total = kg_sans_culture = 0.0
        sans_culture = 0
        for jour, cle, nom, poids, unite, quantite, rattachee in self.recoltes:
            if jour.year != annee:
                continue
            noms.setdefault(cle, nom)
            if not rattachee:
                sans_culture += 1
            if poids is not None:
                kg_total += poids
                kg_par_culture[cle] = kg_par_culture.get(cle, 0.0) + poids
                if not rattachee:
                    kg_sans_culture += poids
            elif quantite:
                pieces[(cle, unite)] = pieces.get((cle, unite), 0.0) + quantite

        presentes: dict[str, int] = {}
        for c in cultures:
            presentes[c.cle_culture] = presentes.get(c.cle_culture, 0) + 1
            noms.setdefault(c.cle_culture, c.culture)
        classement = sorted(
            ({"culture": noms[cle], "kg": round(kg_par_culture.get(cle, 0.0), 2),
              "nb_cultures": presentes.get(cle, 0)}
             for cle in set(kg_par_culture) | set(presentes)),
            key=lambda x: (-x["kg"], x["culture"]),
        )

        lots_vus = {c.semis_lot_id for c in cultures if c.semis_lot_id is not None}
        pertes_pepiniere = sum(int(self.lots[i].get("nb_pertes_godet") or 0) for i in lots_vus if i in self.lots)
        pertes_en_terre = sum(q for c in cultures for jour, q in c._pertes if jour.year == annee)

        precedente = None
        avant = self.cultures_de(annee - 1)
        kg_avant = sum(p for j, _c, _n, p, _u, _q, _r in self.recoltes if j.year == annee - 1 and p is not None)
        if avant or kg_avant:
            precedente = {"saison": annee - 1, "kg": round(kg_avant, 2), "nb_cultures": len(avant),
                          "ecart_kg": round(kg_total - kg_avant, 2)}

        a_clore = [
            {"id": c.id, "culture": c.culture, "variete": c.variete, "parcelle": c.parcelle,
             "dernier_geste": _iso(c.dernier_geste)}
            for c in cultures if c.statut_en(annee, self.jour) == STATUT_A_CLORE
        ]
        vivaces = [
            {"id": c.id, "culture": c.culture, "variete": c.variete, "parcelle": c.parcelle,
             "plantee_en": c.en_terre_le.year, "dernier_geste": _iso(c.dernier_geste)}
            for c in cultures if c.statut_en(annee, self.jour) == STATUT_VIVACE
        ]
        return {
            "saison": annee,
            "date_ref": self.jour.isoformat(),
            "nb_cultures": len(cultures),
            "par_statut": par_statut,
            "kg_recoltes": round(kg_total, 2),
            "recoltes_en_pieces": [
                {"culture": noms[cle], "unite": unite, "quantite": round(q, 2)}
                for (cle, unite), q in sorted(pieces.items())
            ],
            "classement": classement,
            "pertes": {"pepiniere": pertes_pepiniere, "en_terre": int(pertes_en_terre)},
            "saison_precedente": precedente,
            "a_clore": a_clore,
            "vivaces": vivaces,
            "comparaison": self.comparaison(annee),
            "manquants": (
                [{"code": "recolte_sans_culture", "libelle": "récolte rattachée à aucune culture",
                  "nombre": sans_culture, "kg": round(kg_sans_culture, 2)}]
                if sans_culture else []
            ),
        }


    def comparaison(self, annee: int) -> list[dict]:
        """[US-370 / CA3-CA5] Une ligne par culture et variété cultivée ou récoltée dans l'année.

        Les kilos sont ceux de toutes les récoltes de l'année, rattachées ou non : leur somme est le
        total de la saison (D2). Pièces et bottes restent à part. Le rendement n'est donné que si le
        dénominateur de TOUTES les cultures de la ligne est connu."""
        lignes: dict[tuple[str, str], dict] = {}

        def ligne(cle: str, nom: str, variete: Optional[str]) -> dict:
            return lignes.setdefault((cle, normaliser_culture(variete or "")), {
                "cle": f"{cle}|{normaliser_culture(variete or '')}", "culture": nom, "variete": variete or None,
                "kg": 0.0, "autres": {}, "_cultures": [],
            })

        for c in self.cultures_de(annee):
            ligne(c.cle_culture, c.culture, c.variete)["_cultures"].append(c)
        for (jour, cle, nom, poids, unite, quantite, _r), variete in zip(self.recoltes, self.varietes):
            if jour.year != annee:
                continue
            x = ligne(cle, nom, variete)
            if poids is not None:
                x["kg"] += poids
            elif quantite:
                x["autres"][unite] = x["autres"].get(unite, 0.0) + quantite

        resultat = []
        for x in lignes.values():
            cultures = x.pop("_cultures")
            pieds = [c.en_terre.get("pieds_plantes") for c in cultures]
            total_pieds = sum(pieds) if pieds and all(pieds) else None
            kg_cultures = sum(c.recolte_de(annee)["kg"] for c in cultures)
            metre = cultures[0].rendement.get("kg_par_metre_rang") if len(cultures) == 1 else None
            resultat.append({
                **x,
                "kg": round(x["kg"], 2),
                "autres": _autres(x["autres"]),
                "cultivee": bool(cultures),
                "pieds": total_pieds,
                "kg_par_pied": _arrondi(kg_cultures / total_pieds, 3) if total_pieds and kg_cultures else None,
                "kg_par_metre_rang": metre,
                "culture_id": cultures[0].id if cultures else None,
            })
        return sorted(resultat, key=lambda x: (-x["kg"], x["culture"], x["variete"] or ""))


def _jour_lu(date_ref: Optional[_date]) -> _date:
    today = _date.today()
    return min(date_ref, today) if date_ref else today


def lire_bilan(db: Session, ctx: TenantContext, date_ref: Optional[_date] = None) -> Bilan:
    """[CA1] Toutes les cultures de saison du potager, en une lecture de son histoire."""
    jour = _jour_lu(date_ref)
    plafond = datetime.combine(jour, datetime.max.time())
    cultures_dictees = {
        c for (c,) in db.query(Evenement.culture).distinct()
        .filter(Evenement.potager_id == ctx.potager_id, Evenement.culture.isnot(None),
                Evenement.date <= plafond)
        .all() if c and c.strip()
    }
    lecture = svc_saison.lire_saisons(db, ctx, cultures_dictees, jour, toute_histoire=True)
    lots = {
        lot["semis_id"]: lot
        for lot in calcul_lots_pepiniere(db, date_ref=jour, potager_id=ctx.potager_id)
        if lot.get("semis_id") is not None
    }
    parcelles = {p.id: p for p in db.query(Parcelle).filter(Parcelle.potager_id == ctx.potager_id).all()}
    ids_sources: set[int] = set()
    for saison in lecture.saisons.values():
        ids_sources.add(saison.serie.origine.id)
        if saison.serie.plantation is not None:
            ids_sources.add(saison.serie.plantation.id)
        ids_sources.update(g.id for g in (*saison.recoltes, *saison.suivis))
    contexte = _Contexte(
        jour=jour, lecture=lecture, lots=lots,
        familles=svc_familles.familles_par_culture(db, ctx), parcelles=parcelles,
        sources=svc_etapes._sources(db, ids_sources),
        par_semis={s.serie.semis.id for s in lecture.saisons.values() if s.serie.semis is not None},
    )
    cultures = [_culture(cle, saison, contexte) for cle, saison in sorted(lecture.saisons.items())]
    from app.services import bilan_signaux   # [US-373] il importe ce module
    bilan_signaux.calculer(
        cultures, jour, svc_rotation.antecedents_par_parcelle(db, ctx), svc_rotation.familles_id_par_culture(db, ctx))


    rattachees = {g.id for s in lecture.saisons.values() for g in s.recoltes}
    variete_de = {g.id: s.tuile.nom_variete for s in lecture.saisons.values() for g in s.recoltes}
    lignes_recoltes = [e for e in lecture.evenements.values() if e.type_action == svc_recalage.ACTION_RECOLTE]
    recoltes = [
        (_jour(e), normaliser_culture(e.culture), e.culture, _kg(e), _unite_recolte(e.unite),
         float(e.quantite or 0), e.id in rattachees)
        for e in lignes_recoltes
    ]
    log.info(
        "[US-366] Bilan de saison : potager_id=%s date_ref=%s cultures=%d recoltes=%d",
        ctx.potager_id, jour.isoformat(), len(cultures), len(recoltes),
    )
    varietes = [variete_de.get(e.id) or (e.variete or "").strip() or None for e in lignes_recoltes]
    return Bilan(jour=jour, cultures=cultures, recoltes=recoltes, lots=lots, varietes=varietes)


# ── Les accès au bilan (US-371) ──────────────────────────────────────────────
def _jour_de_fin(cle: svc_saison.Cle, saison: svc_saison._Saison, lecture: svc_saison._Lecture) -> Optional[_date]:
    """[US-371] Le jour où la culture est terminée (fin notée ou ligne soldée), sinon None.

    La règle de `_culture`, sans le calendrier ni le reste du bilan : le Journal la lit à chaque page."""
    if saison.fin is not None:
        return saison.fin.jour
    tuile, serie = saison.tuile, saison.serie
    evenements = lecture.evenements
    recoltes = [evenements[g.id] for g in saison.recoltes if g.id in evenements]
    if serie.plantation is not None:
        installations = [
            e for i, e in evenements.items() if cle in lecture.appartenance.get(i, ())
            and e.type_action == svc_recalage.ACTION_PLANTATION and e.parcelle_id == cle[1]
        ]
        connues = [float(e.quantite) for e in installations if e.quantite]
        solde_sur = sum(connues) if connues else None
    else:
        installation = evenements.get(serie.origine.id)
        installations = [installation]
        q = _quantite(installation)
        u = _unite(installation.unite if installation else None)
        solde_sur = q if q and u not in (_SURFACES | _LONGUEURS | _RANGS) else None
    pertes = [evenements[g.id] for g in saison.suivis
              if g.action == svc_recalage.ACTION_PERTE and g.id in evenements]
    if _pieds_inconnus(saison, installations, recoltes):
        return None   # [US-402 / CA10]
    pieces: list[Evenement] = []
    if tuile.organe == svc_recalage.ORGANE_VEGETATIF and not _est_vivace(tuile.itineraire):
        pieces = [evenements[g.id] for g in saison.recoltes
                  if g.id in evenements and _kg(evenements[g.id]) is None and evenements[g.id].quantite]
    return _soldee_le(solde_sur, pertes, pieces)


def series_et_bilans(
    db: Session, ctx: TenantContext, evenements: list[Evenement], date_ref: Optional[_date] = None,
) -> tuple[dict[int, svc_saison.Cle], dict[int, int]]:
    """[US-371 / CA4] Pour chaque geste : sa culture de saison, et l'année de sa carte bilan si
    cette culture est terminée (absent sinon)."""
    cultures = {e.culture for e in evenements if e.culture}
    if not cultures:
        return {}, {}
    jour = _jour_lu(date_ref)
    lecture = svc_saison.lire_saisons(db, ctx, cultures, jour)
    cles: dict[int, svc_saison.Cle] = {}
    annees: dict[int, int] = {}
    for e in evenements:
        appartient = lecture.appartenance.get(e.id)
        if not appartient:
            continue
        cle = next((c for c in appartient if c[1] == e.parcelle_id), appartient[0])
        cles[e.id] = cle
        fin = _jour_de_fin(cle, lecture.saisons[cle], lecture)
        if fin is not None and fin <= jour:
            annees[e.id] = fin.year
    return cles, annees


def bilans_apres_fin(db: Session, ctx: TenantContext, evenement_ids: list[int]) -> list[dict]:
    """[US-371 / CA6] Les cartes bilan à proposer après l'écriture des gestes `evenement_ids` :
    une par culture dont une fin de culture vient d'être notée. Vide si aucune."""
    if not evenement_ids:
        return []
    fins = (
        db.query(Evenement)
        .filter(Evenement.potager_id == ctx.potager_id, Evenement.id.in_(evenement_ids),
                Evenement.type_action == svc_recalage.ACTION_FIN_CULTURE)
        .order_by(Evenement.id).all()
    )
    if not fins:
        return []
    cles, annees = series_et_bilans(db, ctx, fins)
    resultat: dict[str, dict] = {}
    for e in fins:
        if e.id in cles and e.id in annees:
            ident = f"{cles[e.id][0]}-{cles[e.id][1]}"
            resultat.setdefault(ident, {
                "annee": annees[e.id], "id": ident, "culture": e.culture, "variete": e.variete or None,
                "parcelle": e.parcelle_rel.nom if e.parcelle_rel is not None else None,
            })
    return list(resultat.values())


def acces_au_bilan(
    db: Session, ctx: TenantContext, culture_id: str, date_ref: Optional[_date] = None,
) -> dict:
    """[US-371 / CA3] Ce qu'il faut à la fiche commune pour proposer « Voir le bilan » : la saison de
    la carte, le statut et le nombre de récoltes. Lève LookupError si la culture est inconnue."""
    try:
        serie_id, parcelle_id = (int(x) for x in culture_id.split("-", 1))
    except ValueError as exc:
        raise LookupError(f"culture de saison {culture_id!r}") from exc
    bilan = lire_bilan(db, ctx, date_ref)
    c = next((c for c in bilan.cultures if c.serie_id == serie_id and c.parcelle_id == parcelle_id), None)
    if c is None:
        raise LookupError(f"culture de saison {culture_id}")
    return {"id": c.id, "annee": (c.fin or bilan.jour).year, "statut": c.statut,
            "nb_recoltes": c.recolte["nb_recoltes"]}


# ── Les quatre lectures (CA1) ────────────────────────────────────────────────
def saisons_disponibles(db: Session, ctx: TenantContext, date_ref: Optional[_date] = None) -> list[int]:
    """Les années où le potager a des gestes, de la plus ancienne à la plus récente."""
    jour = _jour_lu(date_ref)
    annees = (
        db.query(func.extract("year", Evenement.date)).distinct()
        .filter(Evenement.potager_id == ctx.potager_id, Evenement.date.isnot(None),
                Evenement.date <= datetime.combine(jour, datetime.max.time()))
        .all()
    )
    return sorted(int(a) for (a,) in annees if a is not None)


def cultures_de_saison(
    db: Session, ctx: TenantContext, saison: int, date_ref: Optional[_date] = None,
) -> list[dict]:
    """[CA2, CA3] Les cultures de saison d'une année, chacune avec son statut dans cette saison."""
    bilan = lire_bilan(db, ctx, date_ref)
    return [c.en_dict(saison, bilan.jour) for c in bilan.cultures_de(saison)]


def synthese_de_saison(
    db: Session, ctx: TenantContext, saison: int, date_ref: Optional[_date] = None,
) -> dict:
    """[CA5] La synthèse d'une année."""
    return lire_bilan(db, ctx, date_ref).synthese(saison)


def culture_de_saison(
    db: Session, ctx: TenantContext, id: Union[str, tuple[int, int]], date_ref: Optional[_date] = None,
    saison: Optional[int] = None,
) -> dict:
    """[CA1, CA2] Une culture de saison (`"<serie_id>-<parcelle_id>"`) avec ses gestes.

    Lève LookupError si elle n'existe pas dans ce potager à la date, ou pas dans `saison`."""
    if isinstance(id, str):
        try:
            serie_id, parcelle_id = (int(x) for x in id.split("-", 1))
        except ValueError as exc:
            raise LookupError(f"culture de saison {id!r}") from exc
    else:
        serie_id, parcelle_id = id
    bilan = lire_bilan(db, ctx, date_ref)
    culture = next(
        (c for c in bilan.cultures if c.serie_id == serie_id and c.parcelle_id == parcelle_id), None,
    )
    if culture is None or (saison is not None and not culture.appartient_a(saison, bilan.jour)):
        raise LookupError(f"culture de saison {serie_id}-{parcelle_id}")
    resultat = culture.en_dict(saison, bilan.jour) if saison is not None else culture.en_dict()
    resultat["gestes"] = [
        {
            "id": e.id,
            "date": _jour(e).isoformat(),
            "type_action": e.type_action,
            "quantite": e.quantite,
            "unite": e.unite,
            "parcelle_id": e.parcelle_id,
            "commentaire": (e.commentaire or "").strip() or None,
            "rattachement": culture.rattachements.get(e.id),
            "rattachement_libelle": _LIBELLES_REGLE.get(culture.rattachements.get(e.id, "")),
        }
        for e in culture._gestes
    ]
    # [US-369 / CA3] Tous les lots qui ont fourni les plants de cette parcelle, comme la fiche commune.
    plantation = next((e for e in reversed(culture._gestes)
                       if e.type_action == "plantation" and e.parcelle_id == culture.parcelle_id), None)
    resultat["lots_d_origine"] = svc_suivi._lots_d_origine(db, plantation) if plantation is not None else []
    return resultat


# ── Lectures des routes (US-367) ─────────────────────────────────────────────
def resume_des_saisons(db: Session, ctx: TenantContext, date_ref: Optional[_date] = None) -> list[dict]:
    """[US-367 / CA1] Chaque année qui a des gestes, avec son résumé (kg, cultures par statut)."""
    annees = saisons_disponibles(db, ctx, date_ref)
    bilan = lire_bilan(db, ctx, date_ref)
    resumes = []
    for annee in annees:
        synthese = bilan.synthese(annee)
        resumes.append({
            "saison": annee,
            "nb_cultures": synthese["nb_cultures"],
            "par_statut": synthese["par_statut"],
            "kg_recoltes": synthese["kg_recoltes"],
        })
    return resumes


def _meme(a: Optional[str], b: Optional[str]) -> bool:
    return normaliser_culture(a or "") == normaliser_culture(b or "")


def lire_saison(
    db: Session, ctx: TenantContext, annee: int, date_ref: Optional[_date] = None,
    statut: Optional[str] = None, parcelle_id: Optional[int] = None,
    famille: Optional[str] = None, culture: Optional[str] = None,
) -> dict:
    """[US-367 / CA2] La synthèse d'une saison et ses cultures, filtrables.

    La synthèse porte sur toute la saison ; seules les cultures listées sont filtrées.
    Lève ValueError pour un statut inconnu."""
    if statut is not None and statut not in STATUTS:
        raise ValueError(f"statut inconnu : {statut!r}")
    bilan = lire_bilan(db, ctx, date_ref)
    cultures = []
    for c in bilan.cultures_de(annee):
        if statut is not None and c.statut_en(annee, bilan.jour) != statut:
            continue
        if parcelle_id is not None and c.parcelle_id != parcelle_id:
            continue
        if famille is not None and not _meme(c.famille, famille):
            continue
        if culture is not None and not _meme(c.cle_culture, culture):
            continue
        cultures.append(c.en_dict(annee, bilan.jour))
    return {"synthese": bilan.synthese(annee), "cultures": cultures}
