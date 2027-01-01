"""
utils/stock.py — Calcul du stock réel des cultures
---------------------------------------------------
[US-002] Adapte le calcul selon le type d'organe récolté :

- "végétatif"    : récolte DESTRUCTIVE
                   stock_plants = plantations - pertes - récoltes
                   Ex : salade, carotte, radis — 1 récolte = 1 plant en moins

  [US-402] Ce reste n'est donné que s'il est SÛR (installation et récoltes comptées
                   en pieds) ; sinon la culture est « en récolte » (utils/reste_pieds.py).

- "reproducteur" : récolte CONTINUE
                   stock_plants = plantations - pertes  (récoltes n'affectent PAS le stock)
                   rendement_kg = SUM(récoltes en kg/g)
                   Ex : tomate, courgette — la plante reste vivante

Cette logique est centralisée ici pour être partagée entre bot.py et main.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date as _date, datetime, timedelta
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from database.models import Evenement, CultureConfig, Parcelle
from utils import reste_pieds as _reste


# ─────────────────────────────────────────────────────────────────────────────
# [US-096 / CA4] Référentiel de conversion et d'arrondi des poids récoltés.
# Extrait tel quel des corps de calcul_stock_cultures() / calcul_rendement_mensuel(),
# où il était dupliqué à l'identique, pour qu'un gabarit de réponse chiffrée
# (app/services/reponses_chiffrees.py) affiche EXACTEMENT le même chiffre que
# /stats Telegram et que l'écran web — le bot et la PWA ne doivent jamais
# annoncer deux valeurs différentes pour la même réalité.
# ─────────────────────────────────────────────────────────────────────────────
UNITES_POIDS_EN_G: Dict[str, float] = {"kg": 1000.0, "g": 1.0, "mg": 0.001}

# [fix bug EN PLACE non déduit] Libellé humain substitué à `variete=None` pour
# l'affichage. Centralisé ici pour que bot.py puisse détecter cette substitution
# et la ramener à None avant toute réutilisation comme donnée (callback_data,
# pré-remplissage) — sans quoi le libellé finit stocké tel quel dans Evenement.variete.
LABEL_VARIETE_NON_PRECISEE = "Variété non précisée"


#: [US-320] Gestes qui retirent des pieds du jardin : la perte, et la fin de culture,
#: dont la quantité est le reste de la ligne au moment où elle est dite.
#: [US-363] Les deux retirent des pieds, mais ne se comptent pas ensemble : la perte
#: alimente `plants_perdus`, la fin de culture `plants_termines`.
ACTIONS_RETRAIT_PIEDS: tuple[str, ...] = ("perte", "fin_culture")


def poids_lisible(total_g: float) -> tuple:
    """[US-002 / US-096 / CA4] Convertit un total en grammes vers le couple
    (valeur arrondie, unité) affiché partout ailleurs : kg à 2 décimales
    au-delà de 1 kg, g à 1 décimale en deçà."""
    if total_g >= 1000:
        return round(total_g / 1000, 2), "kg"
    return round(total_g, 1), "g"


def _cutoff_dt(date_ref: Optional[_date]) -> Optional[datetime]:
    """[US-030] Borne haute inclusive (23:59:59) pour filtrage temporel par date de référence."""
    if date_ref is None:
        return None
    return datetime(date_ref.year, date_ref.month, date_ref.day, 23, 59, 59)


def _norm_variete(variete: Optional[str]) -> Optional[str]:
    """[fix bug EN PLACE non déduit] Ramène à None une valeur de `Evenement.variete`
    déjà lue en base sous la forme du libellé humain LABEL_VARIETE_NON_PRECISEE (ou
    une chaîne vide) — un écrivain en amont (bug déjà corrigé côté bot.py, ou donnée
    historique) a pu stocker ce libellé au lieu de NULL. Sans cette normalisation à la
    lecture, une clé "None" (plantation) et une clé "Variété non précisée" (perte) pour
    la même variété non précisée ne matchent jamais dans les dicts d'agrégation."""
    if not variete or variete == LABEL_VARIETE_NON_PRECISEE:
        return None
    return variete


import logging as _logging
_log_stock = _logging.getLogger("potager")

# [migration_v15] parcelles.est_pepiniere classe explicitement une parcelle comme
# serre/pépinière (y compris la parcelle synthétique "Non localisé", migration_v12,
# marquée est_pepiniere=true par migration_v15). Un semis rattaché à une telle
# parcelle reste un semis pépinière tant qu'aucune plantation réelle n'a eu lieu —
# même si son parcelle_id est renseigné. isnot(None) seul ne suffit donc pas pour
# détecter "pleine terre".
def _cond_semis_pleine_terre(evenement_cls, parcelle_cls):
    """[US-037 CA4/CA5] Condition SQL : semis rattaché à une VRAIE parcelle de
    pleine terre (parcelle_id non null ET parcelle non marquée pépinière)."""
    return (
        (evenement_cls.parcelle_id.isnot(None))
        & (parcelle_cls.est_pepiniere.is_(False))
    )


def _resoudre_unite_dominante(
    par_unite: "Dict[str, Dict[str, float]]", contexte: str = "",
) -> "Dict[str, tuple]":
    """
    [US-037 / CA2] Une même culture ne doit JAMAIS voir ses quantités additionnées
    entre unités incompatibles (ex : 100 graines + 2 m² ≠ 102 de quoi que ce soit).

    Reçoit { culture: { unite: total } } et retourne { culture: (total, unite) } en
    ne conservant QUE l'unité dominante (celle au plus grand total cumulé) par
    culture. Les quantités des autres unités sont exclues du total affiché — pas
    additionnées, pas converties — et un warning est loggé pour rester traçable.
    """
    result: Dict[str, tuple] = {}
    for culture, totaux in par_unite.items():
        if not totaux:
            continue
        unite_dominante, total_dominant = max(totaux.items(), key=lambda kv: kv[1])
        if len(totaux) > 1:
            _log_stock.warning(
                "[US-037 CA2] Unités incompatibles pour '%s'%s : %s — seule '%s' (%.2f) est comptée, "
                "les autres unités sont exclues du total (pas additionnées, pas converties)",
                culture, f" ({contexte})" if contexte else "", totaux, unite_dominante, total_dominant,
            )
        result[culture] = (total_dominant, unite_dominante)
    return result


def _corrections(cycles: list, cle) -> dict:
    """[US-402] Les cycles regroupés par `cle` (culture, variété), en corrections de stock."""
    groupes: Dict[Any, list] = {}
    for cycle in cycles:
        groupes.setdefault(cle(cycle), []).append(cycle)
    return {c: _reste.corriger_stock(g) for c, g in groupes.items()}


def _unites_sures(par_unite: Dict[str, float], correction) -> Dict[str, float]:
    """[US-402] Les quantités installées dont le reste est sûr ; toutes, s'il n'en reste aucune."""
    if correction is None or not correction.installations:
        return par_unite
    sures = {u: q - correction.installations.get(u, 0.0) for u, q in par_unite.items()}
    return {u: q for u, q in sures.items() if q > 1e-9} or par_unite


def _reste_sur(correction, par_unite: Dict[str, float], unite: str, perdus: float, termines: float,
               pieces: float, pieds: float, reproducteur: bool) -> Optional[float]:
    """[US-402 / CA1, CA8] Le stock sans les lignes au reste inconnu ni les récoltes en trop. None :
    rien à corriger, le calcul habituel vaut."""
    if (correction is None or correction.neutre) and (reproducteur or pieces == pieds):
        return None
    c = correction or _reste.Correction()
    reste = (par_unite.get(unite, 0.0) - c.installations.get(unite, 0.0)
             - (perdus - c.pertes) - (termines - c.termines) + c.excedent)
    if not (reproducteur or c.sans_retrait):
        reste -= pieds - c.recoltes
    return max(0.0, reste)


@dataclass
class StockCulture:
    """[US-002] Données de stock agronomique pour une culture donnée.

    [US-036] Les récoltes sont désormais agrégées dans DEUX pools distincts,
    quel que soit le type d'organe :
      - "pièces"  (recoltes_total/unite_recolte/nb_recoltes) : nombre de plants
        récoltés — sert UNIQUEMENT à la déduction de stock (végétatif/inconnu).
      - "poids"   (rendement_total/unite_rendement/nb_recoltes_poids) : kg/g/mg
        récoltés — sert UNIQUEMENT au rendement, pour toute culture (végétatif
        OU reproducteur). Ne doit JAMAIS être mélangé avec le pool "pièces".
    """
    culture:             str
    unite:               str
    type_organe:         Optional[str]   # "végétatif" | "reproducteur" | None

    # Plantations
    plants_plantes:      float = 0.0

    # Pertes (gestes `perte` seulement)
    plants_perdus:       float = 0.0

    # [US-363] Pieds menés au bout de leur cycle (gestes `fin_culture`)
    plants_termines:     float = 0.0

    # Récoltes en pièces (nombre de plants) — déduction de stock
    nb_recoltes:         int   = 0
    recoltes_total:      float = 0.0
    unite_recolte:       str   = ""

    # Récoltes en poids (kg/g) — rendement, indépendant du type d'organe
    nb_recoltes_poids:   int   = 0
    rendement_total:     float = 0.0
    unite_rendement:     str   = ""

    #: [US-402] Pieds sûrs, quand une ligne au reste inconnu (ou une récolte en trop) fausse le calcul global
    reste_sur:           Optional[float] = None
    correction:          Optional[_reste.Correction] = None

    @property
    def nb_en_recolte(self) -> int:
        """[US-402 / CA4] Lignes en récolte dont le reste en pieds n'est pas connu."""
        return len(self.correction.en_recolte) if self.correction else 0

    @property
    def recolte_sans_retrait(self) -> bool:
        """[US-402 / CA15, CA16] La cueillette laisse le pied : reproductrice ou vivace."""
        return self.is_reproducteur or bool(self.correction and self.correction.sans_retrait)

    @property
    def est_en_place(self) -> bool:
        """[US-402 / CA5, CA21] Des pieds, une ligne en récolte ou un semis sans quantité."""
        return self.stock_plants > 0 or bool(
            self.correction and (self.correction.en_recolte or self.correction.en_place))

    @property
    def reste_dit(self) -> Optional[str]:
        """[US-402] `texte_reste` quand un nombre seul mentirait (ligne en récolte, ou semée sans
        quantité) ; None quand le nombre se suffit."""
        c = self.correction
        return self.texte_reste if c and (c.en_recolte or c.en_place) else None

    @property
    def texte_reste(self) -> str:
        """[US-402 / CA4] « 12 plants, et une planche en récolte » : la même phrase partout."""
        return _reste.texte_reste(self.stock_plants, self.unite, self.correction,
                                  str(_fmt_qte_unite(self.stock_plants, self.unite)))

    @property
    def stock_plants(self) -> float:
        """
        [US-002 / CA1 & CA2] [US-036 / CA6]
        - végétatif    : stock = plantations - pertes - terminés - récoltes (pièces uniquement)
        - reproducteur : stock = plantations - pertes - terminés  (récoltes indépendantes)
        - inconnu      : même logique que végétatif (conservateur)

        Le pool "poids" (rendement) n'intervient JAMAIS dans ce calcul, pour
        éviter une double déduction quand une récolte végétative est aussi
        pesée (US-036).
        """
        if self.reste_sur is not None:
            return max(0.0, self.reste_sur)
        if self.type_organe == "reproducteur":
            return max(0.0, self.plants_plantes - self.plants_perdus - self.plants_termines)
        # végétatif ou inconnu
        return max(0.0, self.plants_plantes - self.plants_perdus - self.plants_termines
                   - self.recoltes_total)

    @property
    def is_reproducteur(self) -> bool:
        return self.type_organe == "reproducteur"


def get_type_organe(db: Session, culture: str, potager_id: Optional[int] = None) -> Optional[str]:
    """Retourne le type d'organe pour une culture depuis culture_config.
    [US-042] potager_id=None (défaut) = comportement historique non scopé, réservé
    aux tests unitaires directs de utils/. Les appelants applicatifs (app/services/)
    passent toujours potager_id=ctx.potager_id — une fiche globale (potager_id NULL)
    reste visible dans tous les cas."""
    q = db.query(CultureConfig).filter(CultureConfig.nom == culture)
    if potager_id is not None:
        q = q.filter(or_(CultureConfig.potager_id == potager_id, CultureConfig.potager_id.is_(None)))
    cfg = q.first()
    return cfg.type_organe_recolte if cfg else None


def calcul_stock_cultures(
    db: Session, date_ref: Optional[_date] = None, potager_id: Optional[int] = None
) -> Dict[str, StockCulture]:
    """
    [US-002] Calcule le stock réel de toutes les cultures plantées.
    [US-030] date_ref optionnel : limite les événements pris en compte à date <= date_ref.

    Retourne un dict { culture: StockCulture } trié par culture.

    Algorithme :
    1. Agréger plantations par (culture, unite) avec rang
    1b. [US-037 / CA4, CA5] Agréger les semis pleine terre (parcelle_id non null)
        comme des plantations à part entière — pas de conversion d'unité (m²
        reste m², pieds reste pieds), pas de multiplication par un rang.
    2. Agréger pertes par culture
    3. Agréger récoltes par (culture, unite)
    4. Récupérer le type_organe depuis culture_config
    5. Appliquer la règle végétatif / reproducteur
    """
    cutoff = _cutoff_dt(date_ref)

    # ── 1. Plantations : total = quantite × rang ────────────────────────────
    _q_plant = (
        db.query(
            Evenement.culture,
            Evenement.unite,
            Evenement.quantite,
            Evenement.rang
        )
        .filter(Evenement.type_action == "plantation")
        .filter(Evenement.culture.isnot(None))
    )
    if potager_id is not None:
        _q_plant = _q_plant.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_plant = _q_plant.filter(Evenement.date <= cutoff)
    plantations_raw = _q_plant.all()

    # [US-037 / CA2] Accumulation PAR unité — jamais directement en un seul total,
    # pour ne jamais additionner des graines avec des m² ou des pieds.
    plantes_par_unite: Dict[str, Dict[str, float]] = {}

    def _accumuler(culture: str, unite: str, total: float) -> None:
        sous_dict = plantes_par_unite.setdefault(culture, {})
        sous_dict[unite] = sous_dict.get(unite, 0.0) + total

    for culture, unite, qte, rang in plantations_raw:
        total = (qte or 0) * (rang or 1)
        _accumuler(culture, unite or "plants", total)

    # ── 1b. [US-037 / CA4, CA5] Semis pleine terre (parcelle_id non null) ───
    # Un semis directement lié à une VRAIE parcelle de pleine terre est un semis à
    # la volée / en terre, pas un semis en barquette destiné à la pépinière (celui-ci
    # n'a pas de parcelle_id, ou est rattaché à une parcelle marquée
    # est_pepiniere=true — serre, pépinière, ou la parcelle factice "Non localisé").
    # Il alimente donc directement le stock, comme une plantation : aucune
    # conversion d'unité (m² reste m², pieds/graines restent tels quels).
    _q_semis_pt = (
        db.query(
            Evenement.culture,
            Evenement.unite,
            Evenement.quantite,
        )
        .join(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.type_action == "semis")
        .filter(Evenement.culture.isnot(None))
        .filter(_cond_semis_pleine_terre(Evenement, Parcelle))
    )
    if potager_id is not None:
        _q_semis_pt = _q_semis_pt.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_semis_pt = _q_semis_pt.filter(Evenement.date <= cutoff)
    semis_pt_raw = _q_semis_pt.all()

    for culture, unite, qte in semis_pt_raw:
        _accumuler(culture, unite or "graines", qte or 0.0)

    if not plantes_par_unite:
        return {}

    # [US-402] Ce que les lignes au reste inconnu retirent du calcul, culture par culture.
    corrections = _corrections(_reste.lire_cycles(db, potager_id, cutoff), lambda c: c.culture)

    # [US-037 / CA2] Résolution : une seule unité "dominante" par culture, jamais
    # de somme entre unités différentes (voir _resoudre_unite_dominante).
    plantes = _resoudre_unite_dominante(
        {c: _unites_sures(u, corrections.get(c)) for c, u in plantes_par_unite.items()},
        contexte="plantations+semis pleine terre",
    )
    plantes = {c: (plantes_par_unite[c][u], u) for c, (_t, u) in plantes.items()}

    # ── 2. Pertes par culture ───────────────────────────────────────────────
    # [US-320] Une fin de culture porte le reste de sa ligne : elle sort du stock
    # exactement comme une perte (ACTIONS_RETRAIT_PIEDS).
    _q_pertes = (
        db.query(Evenement.culture, Evenement.type_action, func.sum(Evenement.quantite))
        .filter(Evenement.type_action.in_(ACTIONS_RETRAIT_PIEDS))
        .filter(Evenement.culture.isnot(None))
        .group_by(Evenement.culture, Evenement.type_action)
    )
    if potager_id is not None:
        _q_pertes = _q_pertes.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_pertes = _q_pertes.filter(Evenement.date <= cutoff)
    pertes_raw = _q_pertes.all()
    pertes: Dict[str, float] = {}
    termines: Dict[str, float] = {}   # [US-363]
    for c, action, q in pertes_raw:
        (termines if action == "fin_culture" else pertes)[c] = q or 0

    # ── 3. Récoltes par (culture, unite) — séparées en 2 pools ──────────────
    # [US-036] pool "pièces" (déduction de stock) vs pool "poids" (rendement) :
    # un même couple (culture, unite="g") ne doit JAMAIS alimenter le stock,
    # et un couple (culture, unite="plants") ne doit JAMAIS alimenter le rendement.
    _UNITE_TO_G = UNITES_POIDS_EN_G
    _best_unite = poids_lisible

    _q_recoltes = (
        db.query(
            Evenement.culture,
            Evenement.unite,
            func.count(Evenement.id),
            func.sum(Evenement.quantite)
        )
        .filter(Evenement.type_action == "recolte")
        .filter(Evenement.culture.isnot(None))
        .group_by(Evenement.culture, Evenement.unite)
    )
    if potager_id is not None:
        _q_recoltes = _q_recoltes.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_recoltes = _q_recoltes.filter(Evenement.date <= cutoff)
    recoltes_raw = _q_recoltes.all()

    recoltes_pieces: Dict[str, tuple] = {}   # culture → (nb, total_pieces)
    recoltes_poids_g: Dict[str, tuple] = {}  # culture → (nb, total_g)
    recoltes_pieds: Dict[str, float] = {}    # [US-402] culture → pieds réellement comptés
    for culture, unite, nb, total in recoltes_raw:
        unite_l = (unite or "").lower()
        if unite_l in _UNITE_TO_G:
            val_g = (total or 0.0) * _UNITE_TO_G[unite_l]
            prev_nb, prev_g = recoltes_poids_g.get(culture, (0, 0.0))
            recoltes_poids_g[culture] = (prev_nb + nb, prev_g + val_g)
        else:
            prev_nb, prev_total = recoltes_pieces.get(culture, (0, 0.0))
            recoltes_pieces[culture] = (prev_nb + nb, prev_total + (total or 0.0))
            if _reste.est_en_pieds(unite):   # [US-402 / CA1] une botte n'est jamais un pied
                recoltes_pieds[culture] = recoltes_pieds.get(culture, 0.0) + (total or 0.0)

    recoltes: Dict[str, tuple] = {  # culture → (nb, valeur_lisible, unite)
        c: (nb, round(total, 1), "plants") for c, (nb, total) in recoltes_pieces.items()
    }
    rendements: Dict[str, tuple] = {}  # culture → (nb, valeur_lisible, unite)
    for culture, (nb, total_g) in recoltes_poids_g.items():
        val, unite_out = _best_unite(total_g)
        rendements[culture] = (nb, val, unite_out)

    # ── 4. Construction des objets StockCulture ─────────────────────────────
    result: Dict[str, StockCulture] = {}
    for culture, (total_plants, unite) in sorted(plantes.items()):
        type_organe = get_type_organe(db, culture, potager_id=potager_id)
        rec = recoltes.get(culture, (0, 0.0, ""))
        rdt = rendements.get(culture, (0, 0.0, ""))

        stock = StockCulture(
            culture           = culture,
            unite             = unite or "plants",
            type_organe       = type_organe,
            plants_plantes    = total_plants,
            plants_perdus     = pertes.get(culture, 0.0),
            plants_termines   = termines.get(culture, 0.0),
            nb_recoltes       = rec[0],
            recoltes_total    = rec[1],
            unite_recolte     = rec[2],
            nb_recoltes_poids = rdt[0],
            rendement_total   = rdt[1],
            unite_rendement   = rdt[2],
        )
        stock.correction = corrections.get(culture)
        stock.reste_sur = _reste_sur(
            stock.correction, plantes_par_unite[culture], stock.unite, stock.plants_perdus,
            stock.plants_termines, stock.recoltes_total, recoltes_pieds.get(culture, 0.0), stock.is_reproducteur,
        )
        result[culture] = stock

    return result


def _fmt_qte_unite(valeur: float, unite: str) -> float | int:
    """[US-037 / CA9] Une surface m² est fractionnable (1.5 m²) — ne jamais tronquer
    en entier comme pour un nombre de plants/graines/pieds. Un m² entier (2.0) s'affiche
    "2", pas "2.0"."""
    if unite in ("m²", "ml"):   # [US-199] un mètre de rang se fractionne aussi (2,5 m)
        arrondi = round(valeur, 2)
        return int(arrondi) if arrondi == int(arrondi) else arrondi
    return int(valeur)


# [US-096 / CA4] Alias public du formateur de quantité : les gabarits de réponses
# chiffrées arrondissent comme /stats et comme l'API web, sans importer un nom privé.
quantite_lisible = _fmt_qte_unite


def _total_pese(correction, stock: float, rendement: float, unite: str, gras: str = "") -> str:
    """[US-402 / CA18] Le poids total récolté, quand la phrase du reste ne le dit pas déjà en entier
    (une autre planche encore comptée, ou une culture terminée avant celle-ci)."""
    if not rendement:
        return ""
    dit = next((x["quantite"] for x in _reste.cumul_des_cycles(correction.en_recolte) if x["unite"] == "kg"), 0.0)
    total_kg = rendement * UNITES_POIDS_EN_G.get(unite, 1000.0) / 1000
    if stock <= 0 and abs(total_kg - dit) < 0.01:
        return ""
    return f" · {gras}{round(rendement, 2)} {unite}{gras} récoltés en tout"


def _details_sorties(perdus: float, termines: float, unite: str) -> list[str]:
    """[US-363 / CA4] « perdu N » ne compte que les pertes. Dès qu'il y a des pieds
    terminés, « perdu 0 » est dit aussi : la culture finie n'est pas une culture ratée."""
    details: list[str] = []
    if perdus > 0 or termines > 0:
        details.append(f"perdu {_fmt_qte_unite(perdus, unite)}")
    if termines > 0:
        details.append(f"terminé {_fmt_qte_unite(termines, unite)}")
    return details


def format_stock_ligne_telegram(s: StockCulture) -> str:
    """
    [US-002 / CA3] [US-036] [US-037 / CA9] Formate une ligne de stock pour /stats Telegram.

    Exemples attendus :
    - végétatif  : "salade : *19 plants* (planté 25, perdu 4, récolté 2)"
    - végétatif pesé : "betterave : *18 plants* (planté 20, récolté 2) · *0.25 kg* récoltés"
    - reproducteur: "tomate : *5 plants actifs* · 8.5 kg récoltés (3 fois)"
    - reproducteur semé en m² : "haricot : *2 m² actifs* · 1.4 kg récoltés (2 fois)"
    - inconnu    : "carotte : *50 plants* (planté 50)"
    """
    unite = s.unite
    stock = _fmt_qte_unite(s.stock_plants, unite)

    if s.is_reproducteur:
        # Stock = plantes vivantes ; rendement = poids cumulé (pool "poids")
        base = f"• {s.culture} : *{stock} {unite} actifs*"
        if s.stock_plants <= 0 and s.est_en_place:   # [US-402 / CA21] semis en pleine terre sans quantité
            fois = f" · *{round(s.rendement_total, 2)} {s.unite_rendement}* récoltés ({s.nb_recoltes_poids} fois)"
            return f"• {s.culture} : *en place*" + (fois if s.rendement_total > 0 else "")
        details = [f"planté {_fmt_qte_unite(s.plants_plantes, unite)}"]
        details += _details_sorties(s.plants_perdus, s.plants_termines, unite)

        if s.rendement_total > 0:
            r_val  = round(s.rendement_total, 2)
            r_u    = s.unite_rendement or "unités"
            r_nb   = s.nb_recoltes_poids
            base  += f" · *{r_val} {r_u}* récoltés ({r_nb} fois)"

        return base + f" ({', '.join(details)})"

    else:
        if s.correction and (s.correction.en_recolte or s.correction.en_place):
            # [US-402 / CA2, CA4] Pas de détail « planté, récolté » : il referait un reste faux.
            return f"• {s.culture} : *{s.texte_reste}*" + _total_pese(
                s.correction, s.stock_plants, s.rendement_total, s.unite_rendement, gras="*")
        # Végétatif : récolte en pièces réduit le stock ; le poids (s'il existe) est un rendement à part
        base = f"• {s.culture} : *{stock} {unite}*"
        details = [f"planté {_fmt_qte_unite(s.plants_plantes, unite)}"]
        details += _details_sorties(s.plants_perdus, s.plants_termines, unite)
        if s.recoltes_total > 0:
            details.append(f"récolté {_fmt_qte_unite(s.recoltes_total, unite)}")
        base += f" ({', '.join(details)})"

        if s.rendement_total > 0:
            r_val = round(s.rendement_total, 2)
            r_u   = s.unite_rendement or "unités"
            base += f" · *{r_val} {r_u}* récoltés"

        return base


def calcul_semis(
    db: Session, date_ref: Optional[_date] = None, potager_id: Optional[int] = None
) -> Dict[str, dict]:
    """
    [US-014 / CA1] Agrège les semis par culture.
    [US-030] date_ref optionnel : limite les événements pris en compte à date <= date_ref.

    Un semis est un stade agronomique (germination/godet) indépendant des plantations.
    Les récoltes sont toujours liées aux plantations, jamais aux semis — on ne les
    croise donc plus ici pour éviter une double attribution incorrecte.

    Retourne un dict { culture: { nb_semis, total_seme, unite, type_organe } }
    """
    cutoff = _cutoff_dt(date_ref)

    # [US-037 / CA2] Lecture brute par (culture, unite) — jamais un SUM SQL global
    # par culture, qui additionnerait à tort des graines et des m² entre eux.
    _q_semis = (
        db.query(Evenement.culture, Evenement.unite, Evenement.quantite)
        .filter(Evenement.type_action == "semis")
        .filter(Evenement.culture.isnot(None))
    )
    if potager_id is not None:
        _q_semis = _q_semis.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_semis = _q_semis.filter(Evenement.date <= cutoff)
    semis_rows = _q_semis.all()
    if not semis_rows:
        return {}

    semis_par_unite: Dict[str, Dict[str, float]] = {}
    nb_par_culture_unite: Dict[str, Dict[str, int]] = {}
    for culture, unite, qte in semis_rows:
        u = unite or "graines"
        sous_total = semis_par_unite.setdefault(culture, {})
        sous_total[u] = sous_total.get(u, 0.0) + (qte or 0.0)
        sous_nb = nb_par_culture_unite.setdefault(culture, {})
        sous_nb[u] = sous_nb.get(u, 0) + 1

    # Résolution : une seule unité dominante par culture (voir _resoudre_unite_dominante).
    semis_resolus = _resoudre_unite_dominante(semis_par_unite, contexte="calcul_semis")
    unites: Dict[str, str] = {c: u for c, (_, u) in semis_resolus.items()}

    # Graines consommées par culture : nb_graines_semees si fourni, sinon nb_plants_godets.
    # Règle métier : "5 plants sur 10 graines" → 10 graines consommées (toute la barquette),
    # pas 5. Les graines non germées sont perdues, elles quittent quand même le stock.
    _q_godets = (
        db.query(
            Evenement.culture,
            Evenement.nb_graines_semees,
            Evenement.nb_plants_godets,
        )
        .filter(Evenement.type_action == "mise_en_godet")
        .filter(Evenement.culture.isnot(None))
    )
    if potager_id is not None:
        _q_godets = _q_godets.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_godets = _q_godets.filter(Evenement.date <= cutoff)
    godets_brut = _q_godets.all()
    graines_consommees: Dict[str, int] = {}
    plants_en_godet: Dict[str, int] = {}
    for culture, nb_g, nb_p in godets_brut:
        consommees = int(nb_g) if nb_g else (int(nb_p) if nb_p else 0)
        plants     = int(nb_p) if nb_p else 0
        graines_consommees[culture] = graines_consommees.get(culture, 0) + consommees
        plants_en_godet[culture]    = plants_en_godet.get(culture, 0) + plants

    # Cultures avec godets : perte_godet y est déjà décomptée dans calcul_godets
    _q_cultures_g = (
        db.query(Evenement.culture)
        .filter(Evenement.type_action == "mise_en_godet")
        .filter(Evenement.culture.isnot(None))
        .distinct()
    )
    if potager_id is not None:
        _q_cultures_g = _q_cultures_g.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_cultures_g = _q_cultures_g.filter(Evenement.date <= cutoff)
    cultures_avec_godets = {row[0].lower() for row in _q_cultures_g.all()}

    # perte_godet pour cultures SANS godet = perte de semences en barquette
    _q_pertes_s = (
        db.query(Evenement.culture, func.sum(Evenement.quantite))
        .filter(Evenement.type_action == "perte_godet")
        .filter(Evenement.culture.isnot(None))
        .group_by(Evenement.culture)
    )
    if potager_id is not None:
        _q_pertes_s = _q_pertes_s.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_pertes_s = _q_pertes_s.filter(Evenement.date <= cutoff)
    pertes_semis_raw = _q_pertes_s.all()
    pertes_semis_dict: Dict[str, int] = {
        c: int(q or 0) for c, q in pertes_semis_raw
        if c.lower() not in cultures_avec_godets
    }

    # Parcelles de semis pleine terre par culture, "Non localisé" inclus.
    # [fix visibilité semis sans parcelle] Un semis sans parcelle_id (aucune
    # parcelle précisée à la dictée) n'est ni une vraie localisation pleine
    # terre, ni rattaché à une parcelle pépinière/serre — il ne doit pas pour
    # autant disparaître de l'affichage : il rejoint le groupe "Non localisé",
    # au même titre que les plantations sans parcelle (CA7, utils/parcelles.py).
    from sqlalchemy import or_ as _sa_or, and_ as _sa_and
    _q_parcelles_pt = (
        db.query(Evenement.culture, Evenement.parcelle_id, Parcelle.nom)
        .outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.type_action == "semis")
        .filter(_sa_or(
            Evenement.parcelle_id.is_(None),
            _sa_and(Parcelle.est_pepiniere.is_(False), Parcelle.actif.is_(True)),
        ))
    )
    if potager_id is not None:
        _q_parcelles_pt = _q_parcelles_pt.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_parcelles_pt = _q_parcelles_pt.filter(Evenement.date <= cutoff)
    parcelles_pt_raw = _q_parcelles_pt.all()
    parcelles_pt: Dict[str, list] = {}
    for culture_pt, parcelle_id_pt, nom_p in parcelles_pt_raw:
        nom_affiche = nom_p if parcelle_id_pt is not None else "Non localisé"
        if culture_pt not in parcelles_pt:
            parcelles_pt[culture_pt] = []
        if nom_affiche not in parcelles_pt[culture_pt]:
            parcelles_pt[culture_pt].append(nom_affiche)

    result: Dict[str, dict] = {}
    for culture, (total_seme, unite_dominante) in semis_resolus.items():
        nb          = nb_par_culture_unite.get(culture, {}).get(unite_dominante, 0)
        consommees  = graines_consommees.get(culture, 0)
        perte_semis = pertes_semis_dict.get(culture, 0)
        result[culture] = {
            "nb_semis":               nb,
            "total_seme":             total_seme,
            "unite":                  unites.get(culture, "graines"),
            "type_organe":            get_type_organe(db, culture, potager_id=potager_id),
            "plants_en_godet":        plants_en_godet.get(culture, 0),
            "stock_residuel":         max(0, int(total_seme) - consommees - perte_semis),
            "parcelles_pleine_terre": parcelles_pt.get(culture, []),
        }
    return dict(sorted(result.items()))


def calcul_semis_par_culture(
    db: Session, culture: str, date_ref: Optional[_date] = None, potager_id: Optional[int] = None
) -> List[dict]:
    """
    [US-014 / CA3, CA4, CA5 | US-017 / CA2] Retourne les semis par variété pour une culture donnée.
    [US-030] date_ref optionnel : limite les événements pris en compte à date <= date_ref.

    Champs de chaque dict : variete, nb_semis, total_seme, unite, date_premier_semis,
                            plants_en_godet, stock_residuel
    Retourne [] si aucun semis trouvé pour cette culture.
    """
    cutoff = _cutoff_dt(date_ref)
    culture_lower = culture.lower()

    _q_semis = (
        db.query(
            Evenement.variete,
            Evenement.unite,
            Evenement.quantite,
            Evenement.date,
        )
        .filter(func.lower(Evenement.culture) == culture_lower)
        .filter(Evenement.type_action == "semis")
    )
    if potager_id is not None:
        _q_semis = _q_semis.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_semis = _q_semis.filter(Evenement.date <= cutoff)
    semis_raw = _q_semis.all()
    if not semis_raw:
        return []

    # Graines consommées par variété : nb_graines_semees si fourni, sinon nb_plants_godets.
    # "5 plants sur 10 graines" → 10 graines déduites du stock (toute la barquette consommée).
    _q_godets_var = (
        db.query(
            Evenement.variete,
            Evenement.nb_graines_semees,
            Evenement.nb_plants_godets,
        )
        .filter(func.lower(Evenement.culture) == culture_lower)
        .filter(Evenement.type_action == "mise_en_godet")
    )
    if potager_id is not None:
        _q_godets_var = _q_godets_var.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_godets_var = _q_godets_var.filter(Evenement.date <= cutoff)
    godets_brut_var = _q_godets_var.all()
    graines_consommees_var: Dict[Optional[str], int] = {}
    plants_en_godet_var: Dict[Optional[str], int] = {}
    for variete, nb_g, nb_p in godets_brut_var:
        consommees = int(nb_g) if nb_g else (int(nb_p) if nb_p else 0)
        plants     = int(nb_p) if nb_p else 0
        graines_consommees_var[variete] = graines_consommees_var.get(variete, 0) + consommees
        plants_en_godet_var[variete]    = plants_en_godet_var.get(variete, 0) + plants

    # [US-037 / CA2] Accumulation par (variete, unite) — jamais un total qui mélange
    # graines/pieds/m² pour une même variété (voir _resoudre_unite_dominante).
    semis_par_unite_var: Dict[Optional[str], Dict[str, float]] = {}
    nb_par_variete_unite: Dict[Optional[str], Dict[str, int]] = {}
    date_premier_par_variete: Dict[Optional[str], datetime] = {}
    for variete, unite, qte, date_ev in semis_raw:
        u = unite or "graines"
        sous_total = semis_par_unite_var.setdefault(variete, {})
        sous_total[u] = sous_total.get(u, 0.0) + (qte or 0.0)
        sous_nb = nb_par_variete_unite.setdefault(variete, {})
        sous_nb[u] = sous_nb.get(u, 0) + 1
        if date_ev and (
            variete not in date_premier_par_variete
            or date_ev < date_premier_par_variete[variete]
        ):
            date_premier_par_variete[variete] = date_ev

    semis_var_resolus = _resoudre_unite_dominante(semis_par_unite_var, contexte=f"{culture} semis par variété")
    agregat: Dict[Optional[str], dict] = {
        variete: {
            "nb_semis":           nb_par_variete_unite.get(variete, {}).get(unite, 0),
            "total_seme":         total,
            "unite":              unite,
            "date_premier_semis": date_premier_par_variete.get(variete),
        }
        for variete, (total, unite) in semis_var_resolus.items()
    }

    result = []
    for variete, d in sorted(agregat.items(), key=lambda x: ("" if x[0] is None else x[0])):
        en_godet   = plants_en_godet_var.get(variete, 0)
        consommees = graines_consommees_var.get(variete, 0)
        result.append({
            "variete":            variete,
            "nb_semis":           d["nb_semis"],
            "total_seme":         d["total_seme"],
            "unite":              d["unite"],
            "date_premier_semis": d["date_premier_semis"],
            "plants_en_godet":    en_godet,
            "stock_residuel":     max(0, int(d["total_seme"]) - consommees),
        })
    return result


def calcul_activite_quotidienne(
    db: Session, annee: int, date_ref: Optional[_date] = None, potager_id: Optional[int] = None
) -> Dict[str, int]:
    """
    [US_Stats_activite_potager] Compte le nombre d'événements par jour pour une année donnée.
    [US-030] date_ref optionnel : plafonne la borne haute à cette date (sinon 31/12 de l'année).

    Retourne { "YYYY-MM-DD": nb_evenements }, uniquement les jours ayant au moins 1 événement.
    """
    debut = datetime(annee, 1, 1)
    fin_annee = datetime(annee, 12, 31, 23, 59, 59)
    cutoff = _cutoff_dt(date_ref)
    fin = min(fin_annee, cutoff) if cutoff else fin_annee

    _q = (
        db.query(func.date(Evenement.date), func.count(Evenement.id))
        .filter(Evenement.date >= debut)
        .filter(Evenement.date <= fin)
    )
    if potager_id is not None:
        _q = _q.filter(Evenement.potager_id == potager_id)
    rows = _q.group_by(func.date(Evenement.date)).all()
    return {str(jour): nb for jour, nb in rows}


def calcul_rendement_mensuel(
    db: Session, annee: int, date_ref: Optional[_date] = None, potager_id: Optional[int] = None
) -> dict:
    """
    [US_Stats_rendement_timeline] Agrège les récoltes par culture et par mois pour une année donnée.
    [US-030] date_ref optionnel : plafonne la borne haute à cette date (sinon 31/12 de l'année).

    Ne retient que les cultures dont la récolte est mesurée en poids (kg/g/mg) — tout est
    normalisé en kg pour permettre une échelle de comparaison commune entre cultures.
    Les cultures récoltées en unités (pièces) ne sont pas incluses dans ce graphique.

    Retourne :
    {
        "cultures": [
            {
                "culture": str,
                "unite": "kg",
                "total": float,
                "mensuel": { "5": 1.2, "6": 2.0, ... },   # clé = mois (str), en kg
            }, ...
        ],  # triées par total décroissant
        "mois_range": [5, 8],         # premier/dernier mois avec au moins une récolte pesée ([] si aucune)
        "total_general_kg": 14.2,
    }
    """
    debut = datetime(annee, 1, 1)
    fin_annee = datetime(annee, 12, 31, 23, 59, 59)
    cutoff = _cutoff_dt(date_ref)
    fin = min(fin_annee, cutoff) if cutoff else fin_annee

    _q_rows = (
        db.query(Evenement.culture, Evenement.unite, Evenement.quantite, Evenement.date)
        .filter(Evenement.type_action == "recolte")
        .filter(Evenement.culture.isnot(None))
        .filter(Evenement.date >= debut)
        .filter(Evenement.date <= fin)
    )
    if potager_id is not None:
        _q_rows = _q_rows.filter(Evenement.potager_id == potager_id)
    rows = _q_rows.all()
    if not rows:
        return {"cultures": [], "mois_range": [], "total_general_kg": 0.0}

    _UNITE_TO_G = UNITES_POIDS_EN_G

    par_culture: Dict[str, dict] = {}
    mois_avec_recolte: set = set()

    for culture, unite, qte, dt in rows:
        if not dt or qte is None:
            continue
        unite_l = (unite or "").lower()
        if unite_l not in _UNITE_TO_G:
            continue  # culture récoltée en pièces : hors périmètre de ce graphique
        mois = dt.month
        mois_avec_recolte.add(mois)
        entry = par_culture.setdefault(culture, {"total_g": 0.0, "mensuel_g": {}})
        val_g = qte * _UNITE_TO_G[unite_l]
        entry["total_g"] += val_g
        entry["mensuel_g"][mois] = entry["mensuel_g"].get(mois, 0.0) + val_g

    cultures_out: List[dict] = []
    total_general_kg = 0.0
    for culture, e in par_culture.items():
        total_kg = round(e["total_g"] / 1000.0, 2)
        mensuel = {str(m): round(g / 1000.0, 2) for m, g in e["mensuel_g"].items()}
        total_general_kg += e["total_g"] / 1000.0
        cultures_out.append({
            "culture": culture,
            "unite":   "kg",
            "total":   total_kg,
            "mensuel": mensuel,
        })

    cultures_out.sort(key=lambda c: c["total"], reverse=True)
    mois_range = [min(mois_avec_recolte), max(mois_avec_recolte)] if mois_avec_recolte else []

    return {
        "cultures":         cultures_out,
        "mois_range":       mois_range,
        "total_general_kg": round(total_general_kg, 2),
    }


def format_stock_stats_json(stocks: Dict[str, StockCulture]) -> dict:
    """
    [US-002 / CA4] [US-036] [US-037 / CA9] Retourne les données de stock sous forme JSON pour l'API /stats.

    Champs distincts selon le type :
    - stock_plants         : plants actuellement en vie (fractionnaire si unite="m²")
    - rendement_total      : total récolté en poids (toujours pour reproducteur ;
                              également pour végétatif si des récoltes pesées existent)
    - unite_rendement      : unité du rendement
    """
    result = []
    for culture, s in stocks.items():
        entry = {
            "culture"            : culture,
            "type_organe"        : s.type_organe or "inconnu",
            "plants_plantes"     : _fmt_qte_unite(s.plants_plantes, s.unite),
            "plants_perdus"      : _fmt_qte_unite(s.plants_perdus, s.unite),
            "plants_termines"    : _fmt_qte_unite(s.plants_termines, s.unite),
            "stock_plants"       : _fmt_qte_unite(s.stock_plants, s.unite),
            # [US-402 / CA4, CA5] Lignes en récolte (reste inconnu), et la phrase commune à toutes les vues.
            "nb_en_recolte"      : s.nb_en_recolte,
            "en_place"           : s.est_en_place,
            "texte_reste"        : s.texte_reste,
            "unite"              : s.unite,
        }
        if s.is_reproducteur or s.rendement_total > 0:
            entry["rendement_total"] = round(s.rendement_total, 3)
            entry["unite_rendement"] = s.unite_rendement or ""
            entry["nb_recoltes"]     = s.nb_recoltes_poids
        result.append(entry)
    return result


# ══════════════════════════════════════════════════════════════════════════════
# [US_Stats_detail_par_variete] Détail par variété
# ══════════════════════════════════════════════════════════════════════════════

def variete_en_place(v: dict) -> bool:
    """[US-402] Une ligne de `calcul_stock_par_variete` encore en place : des pieds, ou un reste
    inconnu (en récolte, semis sans quantité)."""
    return stock_actif_variete(v) > 0 or bool(v.get("en_place"))


def stock_actif_variete(v: dict) -> int:
    """Stock actif au jardin pour une ligne de `calcul_stock_par_variete` : plants
    plantés moins pertes, et moins récoltes déjà prélevées si la culture n'est pas
    reproductrice (une récolte reproductrice ne retire pas le plant du jardin).
    Partagé entre l'affichage bot.py et le garde-fou de quantité de `valider_evenement`."""
    if v.get("reste_sur") is not None:   # [US-402]
        return max(0, int(v["reste_sur"]))
    plants = ((v.get("plants_plantes") or 0) - (v.get("plants_perdus") or 0)
              - (v.get("plants_termines") or 0))
    if v.get("type_organe") != "reproducteur":
        plants -= (v.get("recoltes_total") or 0)
    return max(0, int(plants))


def calcul_stock_par_variete(
    db: Session, culture: str, date_ref: Optional[_date] = None, potager_id: Optional[int] = None
) -> List[dict]:
    """
    [US_Stats_detail_par_variete / CA3, CA4, CA5, CA6, CA7] [US-036]
    Agrège les événements par variété pour une culture donnée.
    [US-030] date_ref optionnel : limite les événements pris en compte à date <= date_ref.

    Filtre insensible à la casse via func.lower().
    Retourne [] si aucune plantation trouvée pour cette culture.

    [US-036] Les récoltes sont séparées en 2 pools indépendants par variété :
    pièces (nb_recoltes/recoltes_total/unite_recolte, sert au stock) et poids
    (nb_recoltes_poids/rendement_total/unite_rendement, sert au rendement).

    Champs de chaque dict :
      variete, plants_plantes, plants_perdus, plants_termines, nb_recoltes, recoltes_total,
      unite_recolte, nb_recoltes_poids, rendement_total, unite_rendement,
      unite_plant, type_organe, date_premiere_plantation, date_derniere_recolte
    """
    cutoff = _cutoff_dt(date_ref)
    culture_lower = culture.lower()

    # ── 1. Plantations brutes (pour recalculer qte × rang en Python) ────────
    _q_plant = (
        db.query(
            Evenement.variete,
            Evenement.unite,
            Evenement.quantite,
            Evenement.rang,
            Evenement.date,
        )
        .filter(func.lower(Evenement.culture) == culture_lower)
        .filter(Evenement.type_action == "plantation")
    )
    if potager_id is not None:
        _q_plant = _q_plant.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_plant = _q_plant.filter(Evenement.date <= cutoff)
    plantations_raw = _q_plant.all()

    # [US-037 / CA4, CA5, CA9] Semis pleine terre (parcelle_id non null, hors "Non
    # localisé") par variété — alimente le stock au même titre qu'une plantation,
    # sans conversion d'unité.
    _q_semis_pt = (
        db.query(
            Evenement.variete,
            Evenement.unite,
            Evenement.quantite,
            Evenement.date,
        )
        .join(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(func.lower(Evenement.culture) == culture_lower)
        .filter(Evenement.type_action == "semis")
        .filter(_cond_semis_pleine_terre(Evenement, Parcelle))
    )
    if potager_id is not None:
        _q_semis_pt = _q_semis_pt.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_semis_pt = _q_semis_pt.filter(Evenement.date <= cutoff)
    semis_pt_raw = _q_semis_pt.all()

    # [CA6] Culture inconnue → liste vide
    if not plantations_raw and not semis_pt_raw:
        return []

    # ── 2. Pertes par variété ────────────────────────────────────────────────
    _q_pertes = (
        db.query(Evenement.variete, Evenement.type_action, func.sum(Evenement.quantite))
        .filter(func.lower(Evenement.culture) == culture_lower)
        .filter(Evenement.type_action.in_(ACTIONS_RETRAIT_PIEDS))   # [US-320]
        .group_by(Evenement.variete, Evenement.type_action)
    )
    if potager_id is not None:
        _q_pertes = _q_pertes.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_pertes = _q_pertes.filter(Evenement.date <= cutoff)
    pertes_raw = _q_pertes.all()
    pertes: Dict[Optional[str], float] = {}
    termines: Dict[Optional[str], float] = {}   # [US-363]
    for v, action, q in pertes_raw:
        vk = _norm_variete(v)
        cible = termines if action == "fin_culture" else pertes
        cible[vk] = cible.get(vk, 0.0) + (q or 0)

    # ── 3. Récoltes brutes par variété (agrégation Python pour gérer multi-unités) ──
    _q_recoltes = (
        db.query(
            Evenement.variete,
            Evenement.unite,
            Evenement.quantite,
            Evenement.date,
        )
        .filter(func.lower(Evenement.culture) == culture_lower)
        .filter(Evenement.type_action == "recolte")
    )
    if potager_id is not None:
        _q_recoltes = _q_recoltes.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_recoltes = _q_recoltes.filter(Evenement.date <= cutoff)
    recoltes_raw = _q_recoltes.all()

    # ── 4. type_organe depuis culture_config ────────────────────────────────
    _q_cfg = db.query(CultureConfig).filter(func.lower(CultureConfig.nom) == culture_lower)
    if potager_id is not None:
        _q_cfg = _q_cfg.filter(or_(CultureConfig.potager_id == potager_id, CultureConfig.potager_id.is_(None)))
    cfg = _q_cfg.first()
    type_organe: Optional[str] = cfg.type_organe_recolte if cfg else None

    # ── 5. Agrégation plantations + semis pleine terre par variété ──────────
    # [US-037 / CA2] Accumulation PAR unité — jamais un total unique mélangeant
    # graines/pieds/m² pour une même variété (voir _resoudre_unite_dominante).
    plantes_par_unite: Dict[Optional[str], Dict[str, float]] = {}
    date_min_par_variete: Dict[Optional[str], datetime] = {}

    def _accumuler_variete(variete, unite: str, total: float, date_ev) -> None:
        sous_dict = plantes_par_unite.setdefault(variete, {})
        sous_dict[unite] = sous_dict.get(unite, 0.0) + total
        if date_ev and (
            variete not in date_min_par_variete
            or date_ev < date_min_par_variete[variete]
        ):
            date_min_par_variete[variete] = date_ev

    for variete, unite, qte, rang, date_ev in plantations_raw:
        total = (qte or 0) * (rang or 1)
        _accumuler_variete(_norm_variete(variete), unite or "plants", total, date_ev)

    # [US-037 / CA4, CA5] Semis pleine terre fusionnés dans le même pool — pas de
    # rang appliqué (un semis à la volée n'a pas de notion de rang), pas de
    # conversion d'unité.
    for variete, unite, qte, date_ev in semis_pt_raw:
        _accumuler_variete(_norm_variete(variete), unite or "graines", qte or 0.0, date_ev)

    # [US-402] Les lignes au reste inconnu, variété par variété.
    corrections = _corrections(
        _reste.lire_cycles(db, potager_id, cutoff, culture), lambda c: _norm_variete(c.variete))
    plantes_resolues = _resoudre_unite_dominante(
        {v: _unites_sures(u, corrections.get(v)) for v, u in plantes_par_unite.items()},
        contexte=f"{culture} par variété")
    plantes: Dict[Optional[str], dict] = {
        variete: {"total": plantes_par_unite[variete][unite], "unite": unite, "date_min": date_min_par_variete.get(variete)}
        for variete, (total, unite) in plantes_resolues.items()
    }

    # ── 6. Agrégation récoltes par variété — 2 pools séparés [US-036] ───────
    # pool "pièces" (nombre de plants, sert au stock) vs pool "poids" (kg/g,
    # sert au rendement) — jamais mélangés, même pour une même variété.
    _UNITE_TO_G_V = {"kg": 1000.0, "g": 1.0, "mg": 0.001}

    def _empty_pool_entry(unite: str = "") -> dict:
        return {"nb": 0, "total": 0.0, "unite": unite, "date_max": None}

    def _accumulate(pool: Dict[Optional[str], dict], variete, val, unite, date_ev):
        if variete in pool:
            pool[variete]["nb"]    += 1
            pool[variete]["total"] += val
            if date_ev and (pool[variete]["date_max"] is None or date_ev > pool[variete]["date_max"]):
                pool[variete]["date_max"] = date_ev
        else:
            pool[variete] = {"nb": 1, "total": val, "unite": unite, "date_max": date_ev}

    pieces_brut: Dict[Optional[str], dict] = {}
    poids_g_brut: Dict[Optional[str], dict] = {}
    hors_pieds: Dict[Optional[str], float] = {}
    for variete, unite, qte, date_ev in recoltes_raw:
        variete = _norm_variete(variete)
        unite_l = (unite or "").lower()
        if unite_l in _UNITE_TO_G_V:
            _accumulate(poids_g_brut, variete, (qte or 0) * _UNITE_TO_G_V[unite_l], unite_l, date_ev)
        else:
            _accumulate(pieces_brut, variete, qte or 0, "plants", date_ev)
            if not _reste.est_en_pieds(unite):   # [US-402 / CA1] compté, jamais déduit
                hors_pieds[variete] = hors_pieds.get(variete, 0.0) + (qte or 0)

    def _best_g(total_g: float) -> tuple:
        if total_g >= 1000:
            return round(total_g / 1000, 2), "kg"
        return round(total_g, 1), "g"

    # [CA5] Fusion des récoltes sans variété (None), AVANT conversion d'unité,
    # avec la variété unique plantée si elle existe (sinon conservées séparément).
    varietes_plantees = list(plantes.keys())

    def _merge_none(pool: Dict[Optional[str], dict]) -> None:
        sans_variete = pool.pop(None, None)
        if not sans_variete:
            return
        if len(varietes_plantees) == 1:
            vk = varietes_plantees[0]
            if vk in pool:
                pool[vk]["nb"]    += sans_variete["nb"]
                pool[vk]["total"] += sans_variete["total"]
                if sans_variete["date_max"] and (
                    pool[vk]["date_max"] is None or sans_variete["date_max"] > pool[vk]["date_max"]
                ):
                    pool[vk]["date_max"] = sans_variete["date_max"]
            else:
                pool[vk] = sans_variete
        else:
            # Plusieurs variétés → garder "Variété non précisée" séparément
            pool[None] = sans_variete

    _merge_none(pieces_brut)
    _merge_none(poids_g_brut)
    if len(varietes_plantees) == 1 and None in hors_pieds and varietes_plantees[0] is not None:
        vk = varietes_plantees[0]
        hors_pieds[vk] = hors_pieds.get(vk, 0.0) + hors_pieds.pop(None)

    recoltes: Dict[Optional[str], dict] = {
        v: {"nb": d["nb"], "total": round(d["total"], 1), "unite": "plants", "date_max": d["date_max"]}
        for v, d in pieces_brut.items()
    }
    rendements: Dict[Optional[str], dict] = {}
    for v, d in poids_g_brut.items():
        val, unite_out = _best_g(d["total"])
        rendements[v] = {"nb": d["nb"], "total": val, "unite": unite_out, "date_max": d["date_max"]}

    # ── 7. Construction de la liste de résultats ─────────────────────────────
    result: List[dict] = []
    all_keys = sorted(
        set(list(plantes.keys()) + [v for v in (None,) if v in recoltes or v in rendements]),
        key=lambda v: ("" if v is None else v)
    )
    for vkey in all_keys:
        p  = plantes.get(vkey, {"total": 0, "unite": "plants", "date_min": None})
        r  = recoltes.get(vkey, _empty_pool_entry())
        rp = rendements.get(vkey, _empty_pool_entry())
        dates_recolte = [d for d in (r["date_max"], rp["date_max"]) if d]
        correction = corrections.get(vkey)
        reste_sur = _reste_sur(
            correction, plantes_par_unite.get(vkey, {}), p["unite"], pertes.get(vkey, 0.0), termines.get(vkey, 0.0),
            r["total"], r["total"] - hors_pieds.get(vkey, 0.0), type_organe == "reproducteur",
        )
        result.append({
            # [US-402] None : le calcul habituel vaut. `texte_reste` se dit tel quel quand il est là.
            "reste_sur":                reste_sur,
            "en_place":                 bool(correction and (correction.en_recolte or correction.en_place)),
            "nb_en_recolte":            len(correction.en_recolte) if correction else 0,
            "correction":               correction,
            "variete":                  vkey if vkey is not None else LABEL_VARIETE_NON_PRECISEE,
            "plants_plantes":           p["total"],
            "plants_perdus":            pertes.get(vkey, 0.0),
            "plants_termines":          termines.get(vkey, 0.0),
            "nb_recoltes":              r["nb"],
            "recoltes_total":           r["total"],
            "unite_recolte":            r["unite"],
            "nb_recoltes_poids":        rp["nb"],
            "rendement_total":          rp["total"],
            "unite_rendement":          rp["unite"],
            "unite_plant":              p["unite"],
            "type_organe":              type_organe,
            "date_premiere_plantation": p["date_min"],
            "date_derniere_recolte":    max(dates_recolte) if dates_recolte else None,
        })

    return result


# ══════════════════════════════════════════════════════════════════════════════
# [US-072] Détail par variété, toutes cultures confondues, avec parcelles
# ══════════════════════════════════════════════════════════════════════════════

def _parcelles_par_variete(
    db: Session, culture: str, date_ref: Optional[_date] = None, potager_id: Optional[int] = None,
) -> Dict[str, List[str]]:
    """
    [US-072 / CA4] Parcelles où chaque variété d'une culture est effectivement présente,
    déduites des événements réels de plantation et de semis pleine terre — jamais un lieu
    unique ni une parcelle par défaut. "Non localisé" quand l'événement n'a pas de
    parcelle_id ou pointe vers une parcelle soft-deletée (actif=False), même convention
    que utils/parcelles.py::calcul_occupation_parcelles et calcul_semis ci-dessus.

    Retourne { variete_ou_"Variété non précisée": [nom_parcelle, ...] }, sans doublon,
    ordre d'apparition.
    """
    from sqlalchemy import case as sa_case

    cutoff = _cutoff_dt(date_ref)
    culture_lower = culture.lower()
    _parcelle_nom = sa_case((Parcelle.actif.is_(True), Parcelle.nom), else_=None)

    _q_plant = (
        db.query(Evenement.variete, _parcelle_nom)
        .outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.type_action == "plantation")
        .filter(func.lower(Evenement.culture) == culture_lower)
    )
    if potager_id is not None:
        _q_plant = _q_plant.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_plant = _q_plant.filter(Evenement.date <= cutoff)

    _cond_semis = (Evenement.parcelle_id.is_(None)) | _cond_semis_pleine_terre(Evenement, Parcelle)
    _q_semis = (
        db.query(Evenement.variete, _parcelle_nom)
        .outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.type_action == "semis")
        .filter(func.lower(Evenement.culture) == culture_lower)
        .filter(_cond_semis)
    )
    if potager_id is not None:
        _q_semis = _q_semis.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_semis = _q_semis.filter(Evenement.date <= cutoff)

    result: Dict[str, List[str]] = {}
    for variete, parcelle_nom in _q_plant.all() + _q_semis.all():
        v_key = variete if variete is not None else LABEL_VARIETE_NON_PRECISEE
        noms = result.setdefault(v_key, [])
        nom = parcelle_nom or "Non localisé"
        if nom not in noms:
            noms.append(nom)
    return result


def calcul_stock_varietes(
    db: Session, date_ref: Optional[_date] = None, potager_id: Optional[int] = None,
) -> List[dict]:
    """
    [US-072] Détail par variété, toutes cultures confondues, avec leurs parcelles
    d'origine réelles. Généralise calcul_stock_par_variete (une seule culture à la
    fois) à l'ensemble d'un potager en un seul appel, pour alimenter GET /stats/varietes
    (US-073 — écran Stocks transverse).

    [CA2] Trois états, mêmes règles déjà en vigueur pour distinguer stock_par_culture /
    semis_pleine_terre / en_attente dans GET /stats et GET /godets aujourd'hui, mais
    portées à la granularité variété (CA7) :
      - "potager" : la variété a au moins un événement de "plantation" propre.
      - "semis"   : la variété n'a AUCUNE plantation, mais contribue au stock de sa
        culture via un semis pleine terre localisé (parcelle réelle, non pépinière) —
        c'est exactement ce sous-ensemble de calcul_stock_par_variete qui, aujourd'hui,
        n'a pas de section dédiée alors que la culture entière apparaît dans
        stock_par_culture (1b de calcul_stock_cultures fusionne déjà plantation et
        semis pleine terre localisé dans le même total).
        Un semis SANS parcelle n'entre jamais ici : calcul_godets le traite déjà comme
        un stade "en germination" (état "pep") — un semis rattaché à une parcelle ou
        sans parcelle du tout n'est jamais un doublon entre "semis" et "pep" (CA7).
      - "pep"     : variétés encore en godet ou en germination, non plantées —
        calcul_godets (mêmes lignes que GET /godets → en_attente), parcelles
        toujours vides [CA4] : le lieu "pépinière" est déjà porté par l'état.

    Aucune règle métier nouvelle [CA9] : recombine des fonctions de calcul existantes.
    """
    stocks_cultures = calcul_stock_cultures(db, date_ref, potager_id=potager_id)
    cultures_potager = sorted(stocks_cultures.keys())

    semis_data = calcul_semis(db, date_ref, potager_id=potager_id)
    cultures_semis_pt_lower = {
        c.lower() for c, s in semis_data.items() if s.get("parcelles_pleine_terre")
    }

    _q_godet_cultures = (
        db.query(Evenement.culture)
        .filter(Evenement.type_action == "mise_en_godet")
        .filter(Evenement.culture.isnot(None))
        .distinct()
    )
    if potager_id is not None:
        _q_godet_cultures = _q_godet_cultures.filter(Evenement.potager_id == potager_id)
    cultures_avec_godet = {row[0].lower() for row in _q_godet_cultures.all()}

    cutoff = _cutoff_dt(date_ref)
    result: List[dict] = []

    # ── États "potager" / "semis" ────────────────────────────────────────────
    for culture in cultures_potager:
        nom_l = culture.lower()
        if nom_l in cultures_avec_godet:
            origine_culture = "pépinière"
        elif nom_l in cultures_semis_pt_lower:
            origine_culture = "semis_pleine_terre"
        else:
            origine_culture = "pied_acheté"

        _q_plant_var = (
            db.query(Evenement.variete)
            .filter(Evenement.type_action == "plantation")
            .filter(func.lower(Evenement.culture) == nom_l)
            .distinct()
        )
        if potager_id is not None:
            _q_plant_var = _q_plant_var.filter(Evenement.potager_id == potager_id)
        if cutoff is not None:
            _q_plant_var = _q_plant_var.filter(Evenement.date <= cutoff)
        varietes_avec_plantation = {
            (row[0] if row[0] is not None else LABEL_VARIETE_NON_PRECISEE) for row in _q_plant_var.all()
        }

        parcelles_var = _parcelles_par_variete(db, culture, date_ref, potager_id)
        for v in calcul_stock_par_variete(db, culture, date_ref, potager_id=potager_id):
            if v["reste_sur"] is not None:   # [US-402]
                stock_actuel = v["reste_sur"]
            elif v["type_organe"] == "reproducteur":
                stock_actuel = max(0.0, v["plants_plantes"] - v["plants_perdus"] - v["plants_termines"])
            else:
                stock_actuel = max(0.0, v["plants_plantes"] - v["plants_perdus"]
                                   - v["plants_termines"] - v["recoltes_total"])
            unite_v = v["unite_plant"] or "plants"
            etat = "potager" if v["variete"] in varietes_avec_plantation else "semis"

            parcelles = parcelles_var.get(v["variete"], [])
            if origine_culture == "pied_acheté" and (not parcelles or all(p == "Non localisé" for p in parcelles)):
                origine = "non_localisé"
            else:
                origine = origine_culture

            result.append({
                "culture":           culture,
                "variete":           v["variete"],
                "etat":              etat,
                "origine":           origine,
                "parcelles":         parcelles,
                "total_entre":       _fmt_qte_unite(v["plants_plantes"], unite_v),
                "unite":             unite_v,
                "stock_actuel":      _fmt_qte_unite(stock_actuel, unite_v),
                # [US-402 / CA4, CA5] Encore en place sans nombre sûr : la phrase à afficher.
                "en_place":          v["en_place"],
                "nb_en_recolte":     v["nb_en_recolte"],
                "texte_reste":       (_reste.texte_reste(stock_actuel, unite_v, v["correction"],
                                                         str(_fmt_qte_unite(stock_actuel, unite_v)))
                                      if v["en_place"] else None),
                "plants_perdus":     _fmt_qte_unite(v["plants_perdus"], unite_v),
                "plants_termines":   _fmt_qte_unite(v["plants_termines"], unite_v),
                "vendu":             None,
                "rendement_total":   round(v["rendement_total"], 3) if v["rendement_total"] else 0.0,
                "unite_rendement":   v["unite_rendement"],
                "nb_recoltes_poids": v["nb_recoltes_poids"],
                # [INC-008] Récoltes en PIÈCES (nombre de plants/pieds récoltés,
                # pool distinct du poids — cf. StockCulture.stock_plants) : sans
                # ces trois champs, une culture récoltée uniquement en pièces
                # (jamais pesée) n'a aucune trace de ses récoltes côté API, alors
                # que `stock_actuel` ci-dessus les a bien déduites.
                "nb_recoltes":       v["nb_recoltes"],
                "recoltes_total":    _fmt_qte_unite(v["recoltes_total"], unite_v),
                "unite_recolte":     v["unite_recolte"] or unite_v,
            })

    # ── État "pep" ───────────────────────────────────────────────────────────
    godets_tous = calcul_godets(db, include_epuises=True, date_ref=date_ref, potager_id=potager_id)
    # Les graines encore en germination se lisent comme la Pépinière (par lot : un lot dont la
    # levée est terminée ou clôturé n'en a plus). calcul_godets, lui, tient tout le semis pour
    # consommé dès qu'un godet s'y rattache : il ne voyait pas les 20 graines restantes d'un
    # lot de 100 dont 80 ont été repiqués.
    germination: Dict[tuple, dict] = {}
    for lot in calcul_lots_pepiniere(db, date_ref, potager_id=potager_id):
        reste = int(lot.get("graines_en_germination") or 0)
        if reste <= 0:
            continue
        cle = (lot["culture"], lot["variete"])
        entree = germination.setdefault(cle, {"n": 0, "unite": lot.get("unite") or "graines"})
        entree["n"] += reste
    en_attente = {
        (v["culture"], v["variete"]): v for v in godets_tous.values() if v["stock_residuel_godet"] > 0
    }
    for cle in germination:
        en_attente.setdefault(cle, {
            "culture": cle[0], "variete": cle[1], "nb_plants_godets": 0, "stock_residuel_godet": 0,
        })
    # Un lot peut avoir À LA FOIS des godets restants et des graines encore en germination
    # (poireau : 80 repiqués puis plantés, 20 graines non levées) : deux lignes distinctes,
    # chacune dans son unité. Un lot tout planté n'a plus de ligne « godets » (stock 0).
    lignes_pep = []
    for cle, g in sorted(en_attente.items(), key=lambda kv: (kv[0][0], kv[0][1] or "")):
        if g["stock_residuel_godet"] > 0:
            lignes_pep.append((g, g["nb_plants_godets"], g["stock_residuel_godet"], "plants"))
        if cle in germination:
            germ = germination[cle]
            lignes_pep.append((g, germ["n"], germ["n"], germ["unite"]))
    for g, total_entre, stock_actuel, unite_v in lignes_pep:
        result.append({
            "culture":           g["culture"],
            "variete":           g["variete"] if g["variete"] is not None else LABEL_VARIETE_NON_PRECISEE,
            "etat":              "pep",
            "origine":           "pépinière",
            "parcelles":         [],
            "total_entre":       total_entre,
            "unite":             unite_v,
            "stock_actuel":      stock_actuel,
            "plants_perdus":     g.get("nb_pertes_godet", 0),
            "plants_termines":   0,
            "vendu":             g.get("nb_vendus", 0),
            "rendement_total":   0.0,
            "unite_rendement":   "",
            "nb_recoltes_poids": 0,
            # [INC-008] Un lot en pépinière n'a pas encore été récolté (R8, US-198) :
            # champs à zéro par cohérence de forme avec la branche "potager"/"semis".
            "nb_recoltes":       0,
            "recoltes_total":    0,
            "unite_recolte":     "",
        })

    return result


def _plantations_sortant_des_godets(
    db: Session, potager_id: Optional[int], cutoff, culture_lower: Optional[str] = None,
) -> Dict[tuple, int]:
    """
    Plants plantés qui sortent des godets, par (culture, variété du GODET).

    Règle PO du 07/10/2026, précisée : une plantation ne sort des godets que si le lien
    est CERTAIN.
      1. Lien explicite (`source_evenement_ids`, US-029 : « Lots : #595 » côté lot) — la
         plantation cite ses godets, qu'elle ait une variété ou non. Aucune supposition :
         c'est le jardinier (ou le lot cité) qui a dit d'où viennent les plants. Un godet
         ne peut pas fournir plus de plants qu'il n'en contient.
      2. Sans lien (ou pour le reliquat), repli STRICT : même culture ET même variété,
         variété renseignée. Une plantation sans variété et sans lien reste un évènement
         à part : on ne devine pas qu'elle vient d'un godet.
    Même lecture que `calcul_lots_pepiniere` (étape 3a) : les deux vues ne se contredisent plus.
    """
    q_g = (
        db.query(Evenement.id, Evenement.culture, Evenement.variete, Evenement.nb_plants_godets)
        .filter(Evenement.type_action == "mise_en_godet")
        .filter(Evenement.culture.isnot(None))
    )
    q_p = (
        db.query(Evenement.culture, Evenement.variete, Evenement.quantite, Evenement.source_evenement_ids)
        .filter(Evenement.type_action == "plantation")
        .filter(Evenement.culture.isnot(None))
    )
    if culture_lower is not None:
        q_g = q_g.filter(func.lower(Evenement.culture) == culture_lower)
        q_p = q_p.filter(func.lower(Evenement.culture) == culture_lower)
    if potager_id is not None:
        q_g = q_g.filter(Evenement.potager_id == potager_id)
        q_p = q_p.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        q_g = q_g.filter(Evenement.date <= cutoff)
        q_p = q_p.filter(Evenement.date <= cutoff)

    cle_du_godet: Dict[int, tuple] = {}
    reste_du_godet: Dict[int, int] = {}
    for gid, c, v, nb in q_g.all():
        cle_du_godet[gid] = (c, v)
        reste_du_godet[gid] = int(nb or 0)

    sortis: Dict[tuple, int] = {}
    for culture, variete, quantite, sources in q_p.order_by(Evenement.date.asc(), Evenement.id.asc()).all():
        restant = int(quantite or 0)
        for part in (sources or "").split(";"):
            if restant <= 0:
                break
            if not part.strip().isdigit():
                continue
            gid = int(part.strip())
            pris = min(restant, reste_du_godet.get(gid, 0))
            if pris <= 0:
                continue
            cle = cle_du_godet[gid]
            sortis[cle] = sortis.get(cle, 0) + pris
            reste_du_godet[gid] -= pris
            restant -= pris
        if restant > 0 and (variete or "").strip():
            cle = (culture, variete)
            sortis[cle] = sortis.get(cle, 0) + restant
    return sortis


def calcul_godets(
    db: Session, include_epuises: bool = False, date_ref: Optional[_date] = None,
    potager_id: Optional[int] = None,
) -> Dict[str, dict]:
    """
    [US_mise_en_godet | US-022 | US-026] Agrège les mise_en_godet par culture/variété.
    Déduit les plantations du stock godet.
    [US-030] date_ref optionnel : limite les événements pris en compte à date <= date_ref.

    Args:
        include_epuises: si True, inclut aussi les entrées avec stock = 0 (tout planté).

    Champs : culture, variete, nb_godets, nb_graines_semees, nb_plants_godets,
             nb_plantes, stock_residuel_godet, taux_reussite
    """
    import logging as _log
    _logger = _log.getLogger("potager")

    cutoff = _cutoff_dt(date_ref)

    _q_rows = (
        db.query(
            Evenement.culture,
            Evenement.variete,
            func.sum(Evenement.nb_graines_semees),
            func.sum(Evenement.nb_plants_godets),
            func.count(Evenement.id),
        )
        .filter(Evenement.type_action == "mise_en_godet")
        .filter(Evenement.culture.isnot(None))
        .group_by(Evenement.culture, Evenement.variete)
    )
    if potager_id is not None:
        _q_rows = _q_rows.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_rows = _q_rows.filter(Evenement.date <= cutoff)
    rows = _q_rows.all()
    # [fix visibilité semis pépinière] Pas de retour anticipé même si aucun
    # mise_en_godet n'existe : des semis "en germination" peuvent quand même
    # être présents plus bas (voir bloc semis_par_cv en fin de fonction).

    # [US-029] Taux de germination : calculer depuis les semis parents (origine_graines_id)
    # nb_graines_semees sur une mise_en_godet est un champ contextuel par lot, pas le total réel
    _q_links = (
        db.query(Evenement.culture, Evenement.variete, Evenement.origine_graines_id)
        .filter(Evenement.type_action == "mise_en_godet")
        .filter(Evenement.culture.isnot(None))
    )
    if potager_id is not None:
        _q_links = _q_links.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_links = _q_links.filter(Evenement.date <= cutoff)
    _godet_links = _q_links.all()
    _semis_ids_all = {r.origine_graines_id for r in _godet_links if r.origine_graines_id}
    _semis_qtites_all: Dict[int, int] = {}
    if _semis_ids_all:
        _q_semis_qte = db.query(Evenement.id, Evenement.quantite).filter(Evenement.id.in_(_semis_ids_all))
        if potager_id is not None:
            _q_semis_qte = _q_semis_qte.filter(Evenement.potager_id == potager_id)
        for sid, sqte in _q_semis_qte.all():
            _semis_qtites_all[sid] = int(sqte or 0)
    graines_par_cv: Dict[tuple, int] = {}
    _seen_cv: Dict[tuple, set] = {}
    for r in _godet_links:
        key = (r.culture, r.variete)
        if r.origine_graines_id and r.origine_graines_id not in _seen_cv.get(key, set()):
            _seen_cv.setdefault(key, set()).add(r.origine_graines_id)
            graines_par_cv[key] = graines_par_cv.get(key, 0) + _semis_qtites_all.get(r.origine_graines_id, 0)

    # [US-216] Un lot clôturé n'a plus de graines à lever : le semis est consommé,
    # sans entrer dans le dénominateur du taux (aucune graine n'a donné de plant).
    graines_cloturees: Dict[tuple, int] = {}
    _q_clot = (
        db.query(Evenement.culture, Evenement.variete, Evenement.origine_graines_id)
        .filter(Evenement.type_action == "cloture_lot")
        .filter(Evenement.culture.isnot(None))
        .filter(Evenement.origine_graines_id.isnot(None))
    )
    if potager_id is not None:
        _q_clot = _q_clot.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_clot = _q_clot.filter(Evenement.date <= cutoff)
    _clot_vues: set = set()
    for c_cl, v_cl, sid_cl in _q_clot.all():
        if sid_cl in _clot_vues or sid_cl in _seen_cv.get((c_cl, v_cl), set()):
            continue   # déjà compté : lot clôturé deux fois, ou semis déjà consommé par un godet
        _clot_vues.add(sid_cl)
        q_sem = db.query(Evenement.quantite).filter(Evenement.id == sid_cl)
        if potager_id is not None:
            q_sem = q_sem.filter(Evenement.potager_id == potager_id)
        ligne_sem = q_sem.first()
        graines_cloturees[(c_cl, v_cl)] = (
            graines_cloturees.get((c_cl, v_cl), 0) + int((ligne_sem[0] if ligne_sem else 0) or 0)
        )

    # [US-022] Plantations par (culture, variété du godet). Lien explicite d'abord,
    # repli strict ensuite (décision PO du 07/10/2026, précisée) : voir le helper.
    plantations: Dict[tuple, int] = _plantations_sortant_des_godets(db, potager_id, cutoff)

    # [vendu + perte_godet] Sorties de la pépinière hors plantation
    _q_sorties = (
        db.query(Evenement.culture, Evenement.variete, func.sum(Evenement.quantite))
        .filter(Evenement.type_action.in_(["vendu", "perte_godet", "cloture_lot"]))   # [US-216]
        .filter(Evenement.culture.isnot(None))
        .group_by(Evenement.culture, Evenement.variete)
    )
    if potager_id is not None:
        _q_sorties = _q_sorties.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_sorties = _q_sorties.filter(Evenement.date <= cutoff)
    sorties_rows = _q_sorties.all()
    sorties: Dict[tuple, int] = {(c, v): int(q or 0) for c, v, q in sorties_rows}

    # CA6-reverse pour sorties aussi (godet sans variété + sortie avec variété unique)
    for culture in {c for c, v, *_ in rows if v is None}:
        varietes_sorties = [(c, v) for (c, v) in list(sorties) if c == culture and v is not None]
        if len(varietes_sorties) == 1:
            c_key, v_key = varietes_sorties[0]
            nb = sorties.pop((c_key, v_key), 0)
            if nb > 0:
                sorties[(culture, None)] = sorties.get((culture, None), 0) + nb

    # [vendu/perte_godet détail] par (culture, variete) pour exposition dans le résultat
    _q_vendus = (
        db.query(Evenement.culture, Evenement.variete, func.sum(Evenement.quantite))
        .filter(Evenement.type_action == "vendu")
        .filter(Evenement.culture.isnot(None))
        .group_by(Evenement.culture, Evenement.variete)
    )
    if potager_id is not None:
        _q_vendus = _q_vendus.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_vendus = _q_vendus.filter(Evenement.date <= cutoff)
    vendus_rows = _q_vendus.all()
    vendus: Dict[tuple, int] = {(c, v): int(q or 0) for c, v, q in vendus_rows}
    # [US-394 / CA7] Les dons sortent du stock comme les ventes, sans être comptés comme des ventes.
    dons: Dict[tuple, int] = {(c, v): int(q or 0) for c, v, q in _q_vendus.filter(Evenement.est_don.is_(True)).all()}

    _q_pertes_g = (
        db.query(Evenement.culture, Evenement.variete, func.sum(Evenement.quantite))
        # [US-216] Les godets soldés par une clôture sortent du stock comme une perte.
        .filter(Evenement.type_action.in_(["perte_godet", "cloture_lot"]))
        .filter(Evenement.culture.isnot(None))
        .group_by(Evenement.culture, Evenement.variete)
    )
    if potager_id is not None:
        _q_pertes_g = _q_pertes_g.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_pertes_g = _q_pertes_g.filter(Evenement.date <= cutoff)
    pertes_godet_rows = _q_pertes_g.all()
    pertes_godet: Dict[tuple, int] = {(c, v): int(q or 0) for c, v, q in pertes_godet_rows}

    result: Dict[str, dict] = {}
    for culture, variete, tot_g, tot_p, nb in rows:
        nb_p = int(tot_p) if tot_p else 0
        nb_g = int(tot_g) if tot_g else 0
        nb_g_semis = graines_par_cv.get((culture, variete), 0)
        taux = round(nb_p / nb_g_semis * 100) if (nb_g_semis and nb_p) else None
        nb_plantes     = plantations.get((culture, variete), 0)
        nb_vendus_val  = vendus.get((culture, variete), 0)
        nb_pertes_val  = pertes_godet.get((culture, variete), 0)
        stock_residuel = max(0, nb_p - nb_plantes - nb_vendus_val - nb_pertes_val)

        if stock_residuel == 0 and not include_epuises:
            continue

        key = culture + (f" ({variete})" if variete else "")
        result[key] = {
            "culture":              culture,
            "variete":              variete,
            "nb_godets":            nb,
            "nb_graines_semees":    nb_g,
            "nb_plants_godets":     nb_p,
            "nb_plantes":           nb_plantes,
            "nb_vendus":            nb_vendus_val - dons.get((culture, variete), 0),
            "nb_donnes":            dons.get((culture, variete), 0),        # [US-394]
            "nb_pertes_godet":      nb_pertes_val,
            "stock_residuel_godet": stock_residuel,
            "taux_reussite":        taux,
        }

    # [fix visibilité semis pépinière] Un semis rattaché à une parcelle pépinière
    # (serre, "Non localisé"...) ou sans parcelle du tout est un stade "en
    # germination" — pas encore repiqué en godet (mise_en_godet). Sans ce bloc,
    # ces graines ne remontent dans AUCUNE vue : ni "pleine terre" (exclues par
    # _cond_semis_pleine_terre), ni "pépinière" (calculée uniquement depuis
    # mise_en_godet). On les fusionne donc ici dans le même dict que les godets,
    # avec un statut dédié quand aucune mise_en_godet n'existe encore pour ce
    # couple (culture, variete).
    from sqlalchemy import or_ as _sa_or
    _q_semis_pep = (
        db.query(Evenement.culture, Evenement.variete, Evenement.quantite, Evenement.unite)
        .outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.type_action == "semis")
        .filter(Evenement.culture.isnot(None))
        .filter(_sa_or(Evenement.parcelle_id.is_(None), Parcelle.est_pepiniere.is_(True)))
    )
    if potager_id is not None:
        _q_semis_pep = _q_semis_pep.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_semis_pep = _q_semis_pep.filter(Evenement.date <= cutoff)
    semis_par_cv: Dict[tuple, Dict[str, float]] = {}
    for culture, variete, qte, unite in _q_semis_pep.all():
        u = unite or "graines"
        sous_total = semis_par_cv.setdefault((culture, variete), {})
        sous_total[u] = sous_total.get(u, 0.0) + (qte or 0.0)

    for (culture, variete), par_unite in semis_par_cv.items():
        unite_dom = max(par_unite, key=par_unite.get)
        total_seme = par_unite[unite_dom]
        consommees = graines_par_cv.get((culture, variete), 0) + graines_cloturees.get((culture, variete), 0)
        reste = max(0, total_seme - consommees)
        if reste <= 0:
            continue

        key = culture + (f" ({variete})" if variete else "")
        if key in result:
            result[key]["graines_en_germination"] = int(reste)
            result[key]["unite_germination"]      = unite_dom
        else:
            result[key] = {
                "culture":               culture,
                "variete":               variete,
                "nb_godets":             0,
                "nb_graines_semees":     0,
                "nb_plants_godets":      0,
                "nb_plantes":            0,
                "nb_vendus":             0,
                "nb_pertes_godet":       0,
                "stock_residuel_godet":  0,
                "taux_reussite":         None,
                "graines_en_germination": int(reste),
                "unite_germination":      unite_dom,
                "statut":                 "en_germination",
            }

    return dict(sorted(result.items()))


def calcul_godets_par_culture(
    db: Session, culture: str, date_ref: Optional[_date] = None, potager_id: Optional[int] = None
) -> List[dict]:
    """
    [US-018 / CA1, CA2, CA6 | US-022 / CA1-CA6] Retourne les godets actifs par variété.
    [US-030] date_ref optionnel : limite les événements pris en compte à date <= date_ref.

    stock_residuel_godet = Σ nb_plants_godets (mise_en_godet) − Σ quantite (plantation)
    par couple (culture, variété). Seules les variétés avec stock > 0 sont retournées (CA4).

    Champs : variete, nb_plants_godets, nb_plantes, stock_residuel_godet,
             nb_graines_semees, taux_reussite, nb_godets, date_derniere_mise_en_godet
    """
    import logging as _log
    _logger = _log.getLogger("potager")

    cutoff = _cutoff_dt(date_ref)
    culture_lower = culture.lower()

    _q_rows = (
        db.query(
            Evenement.variete,
            func.sum(Evenement.nb_plants_godets),
            func.sum(Evenement.nb_graines_semees),
            func.count(Evenement.id),
            func.max(Evenement.date),
        )
        .filter(Evenement.type_action == "mise_en_godet")
        .filter(func.lower(Evenement.culture) == culture_lower)
        .filter(Evenement.culture.isnot(None))
        .group_by(Evenement.variete)
    )
    if potager_id is not None:
        _q_rows = _q_rows.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_rows = _q_rows.filter(Evenement.date <= cutoff)
    rows = _q_rows.all()

    if not rows:
        return []

    # [US-029] Taux de germination depuis les semis parents (origine_graines_id)
    _q_links_var = (
        db.query(Evenement.variete, Evenement.origine_graines_id)
        .filter(Evenement.type_action == "mise_en_godet")
        .filter(func.lower(Evenement.culture) == culture_lower)
        .filter(Evenement.culture.isnot(None))
    )
    if potager_id is not None:
        _q_links_var = _q_links_var.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_links_var = _q_links_var.filter(Evenement.date <= cutoff)
    _godet_links_var = _q_links_var.all()
    _semis_ids_var = {r.origine_graines_id for r in _godet_links_var if r.origine_graines_id}
    _semis_qtites_var: Dict[int, int] = {}
    if _semis_ids_var:
        _q_semis_qte_var = db.query(Evenement.id, Evenement.quantite).filter(Evenement.id.in_(_semis_ids_var))
        if potager_id is not None:
            _q_semis_qte_var = _q_semis_qte_var.filter(Evenement.potager_id == potager_id)
        for sid, sqte in _q_semis_qte_var.all():
            _semis_qtites_var[sid] = int(sqte or 0)
    graines_par_variete: Dict[Optional[str], int] = {}
    _seen_var: Dict[Optional[str], set] = {}
    for r in _godet_links_var:
        if r.origine_graines_id and r.origine_graines_id not in _seen_var.get(r.variete, set()):
            _seen_var.setdefault(r.variete, set()).add(r.origine_graines_id)
            graines_par_variete[r.variete] = graines_par_variete.get(r.variete, 0) + _semis_qtites_var.get(r.origine_graines_id, 0)

    # [US-022 / CA1] Plantations par variété — à déduire du stock godet
    # Décision PO du 07/10/2026, précisée : lien explicite (`source_evenement_ids`) d'abord,
    # puis repli strict même variété renseignée — voir `_plantations_sortant_des_godets`.
    plantations: Dict[Optional[str], int] = {}
    for (_c, v), q in _plantations_sortant_des_godets(db, potager_id, cutoff, culture_lower).items():
        plantations[v] = plantations.get(v, 0) + q

    # [vendu + perte_godet] Sorties hors plantation
    _q_sorties_var = (
        db.query(Evenement.variete, Evenement.type_action, func.sum(Evenement.quantite))
        .filter(Evenement.type_action.in_(["vendu", "perte_godet", "cloture_lot"]))   # [US-216]
        .filter(func.lower(Evenement.culture) == culture_lower)
        .filter(Evenement.culture.isnot(None))
        .group_by(Evenement.variete, Evenement.type_action)
    )
    if potager_id is not None:
        _q_sorties_var = _q_sorties_var.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_sorties_var = _q_sorties_var.filter(Evenement.date <= cutoff)
    sorties_par_variete_rows = _q_sorties_var.all()
    # [US-394 / CA7] Part des sorties qui sont des dons, et non des ventes.
    dons_var: Dict[Optional[str], int] = {}
    for variete, _action, qte in _q_sorties_var.filter(Evenement.est_don.is_(True)).all():
        dons_var[variete] = dons_var.get(variete, 0) + int(qte or 0)
    vendus_var: Dict[Optional[str], int]      = {}
    pertes_godet_var: Dict[Optional[str], int] = {}
    for variete, action, qte in sorties_par_variete_rows:
        if action == "vendu":
            vendus_var[variete] = vendus_var.get(variete, 0) + int(qte or 0)
        else:
            pertes_godet_var[variete] = pertes_godet_var.get(variete, 0) + int(qte or 0)

    # CA6-reverse pour vendu/perte_godet (godet sans variété + sortie avec variété unique)
    if any(r[0] is None for r in rows):
        for d in (vendus_var, pertes_godet_var, dons_var):
            varietes_non_none = [v for v in d if v is not None]
            if len(varietes_non_none) == 1:
                v_unique = varietes_non_none[0]
                nb = d.pop(v_unique, 0)
                if nb > 0:
                    d[None] = d.get(None, 0) + nb

    result: List[dict] = []
    for variete, tot_p, tot_g, nb, date_max in rows:
        nb_p          = int(tot_p) if tot_p else 0
        nb_g          = int(tot_g) if tot_g else 0
        nb_g_semis    = graines_par_variete.get(variete, 0)
        taux          = round(nb_p / nb_g_semis * 100) if (nb_g_semis and nb_p) else None
        nb_plantes    = plantations.get(variete, 0)
        nb_v          = vendus_var.get(variete, 0)
        nb_pg         = pertes_godet_var.get(variete, 0)
        stock_residuel = max(0, nb_p - nb_plantes - nb_v - nb_pg)

        # [US-022 / CA4] On n'expose que les godets non entièrement plantés
        if stock_residuel == 0:
            continue

        result.append({
            "variete":                    variete,
            "nb_plants_godets":           nb_p,
            "nb_plantes":                 nb_plantes,
            "nb_vendus":                  nb_v - dons_var.get(variete, 0),
            "nb_donnes":                  dons_var.get(variete, 0),        # [US-394]
            "nb_pertes_godet":            nb_pg,
            "stock_residuel_godet":       stock_residuel,
            "nb_graines_semees":          nb_g,
            "taux_reussite":              taux,
            "nb_godets":                  nb,
            "date_derniere_mise_en_godet": date_max,
        })
    return sorted(result, key=lambda x: ("" if x["variete"] is None else x["variete"]))


def godets_disponibles(
    db: Session, culture: str, variete: Optional[str], potager_id: Optional[int] = None,
    jour: Optional[_date] = None,
) -> tuple[list[tuple[int, int, Optional[int]]], bool]:
    """Les godets de cette culture ET variété encore disponibles au `jour` (aujourd'hui par défaut),
    lus sur le même calcul que la Pépinière (plantations, ventes, pertes, clôtures, dates).

    Retourne ([(id de mise en godet, plants disponibles de son lot, n° de lot)], du plus ancien au
    plus récent, chaque lot compté une fois ; et s'il existe des godets de cette variété à la date)."""
    jour = jour or _date.today()
    cv = _cle_cv(culture, variete)
    lots = {}
    for lot in calcul_lots_pepiniere(db, date_ref=jour, potager_id=potager_id):
        if _cle_cv(lot["culture"], lot["variete"]) == cv:
            lots[lot["semis_id"]] = lot
    q = (
        db.query(Evenement.id, Evenement.culture, Evenement.variete, Evenement.origine_graines_id,
                 Evenement.nb_plants_godets)
        .filter(Evenement.type_action == "mise_en_godet")
        .filter(Evenement.nb_plants_godets > 0)
        .filter(Evenement.date < datetime.combine(jour + timedelta(days=1), datetime.min.time()))
    )
    if potager_id is not None:
        q = q.filter(Evenement.potager_id == potager_id)
    godets: dict = {}
    for g in q.order_by(Evenement.date.asc(), Evenement.id.asc()).all():
        if _cle_cv(g.culture, g.variete) == cv:
            godets.setdefault(g.origine_graines_id if g.origine_graines_id in lots else None, []).append(g)
    # Le reste d'un lot est dans ses godets les plus récents : les plus anciens sont sortis d'abord.
    disponibles = []
    for semis_id, liste in godets.items():
        lot = lots.get(semis_id)
        if lot is None:
            continue
        sortis = sum(int(g.nb_plants_godets) for g in liste) - lot["stock_residuel_godet"]
        for g in liste:
            reste = int(g.nb_plants_godets) - max(0, sortis)
            sortis -= int(g.nb_plants_godets)
            if reste > 0:
                disponibles.append((g.id, reste, lot["numero_lot"]))
    return disponibles, bool(godets)


def _find_plantation_sources(
    db: Session,
    culture: str,
    variete: str | None,
    quantite: float,
    potager_id: Optional[int] = None,
    jour: Optional[_date] = None,
) -> tuple[str | None, str | None]:
    """
    [US-029 CA7/CA8] Les godets d'où vient une plantation, à la date du geste.

    - Allocation FIFO : consomme les lots les plus anciens en premier (CA8)
    - Si plusieurs lots nécessaires → IDs séparés par ";" dans source_evenement_ids (CA7)
    - Seuls comptent les godets qui existent au `jour` du geste et qui ne sont ni plantés,
      ni vendus, ni perdus, ni clôturés.

    Retourne (variete, source_evenement_ids_str) ; (None, None) sans variété : une plantation
    sans variété est un évènement à part, jamais rattaché aux godets (décision PO du 07/10/2026).
    """
    if not (variete or "").strip():
        return (None, None)
    disponibles, _ = godets_disponibles(db, culture, variete, potager_id, jour)
    restant = float(quantite)
    source_ids: list[str] = []
    for godet_id, plants, _numero in disponibles:
        if restant <= 0:
            break
        source_ids.append(str(godet_id))
        restant -= plants
    return (variete, ";".join(source_ids) if source_ids else None)


# ══════════════════════════════════════════════════════════════════════════════
# [US-065] Lecture de la pépinière PAR LOT DE SEMIS
#
# Cette lecture s'AJOUTE à calcul_godets() (agrégée par culture + variété), elle
# ne la remplace pas : calcul_godets(), GET /godets, /stats et les statistiques du
# bot conservent exactement leur contrat actuel (CA5).
#
# Deux différences de fond avec la lecture agrégée :
#   1. La maille est l'ÉVÉNEMENT DE SEMIS (un semis = un lot = une carte), et non
#      le couple culture + variété — deux semis échelonnés d'une même variété n'en
#      sont pas au même point (CA1).
#   2. Les graines sont soldées LOT DE GODET PAR LOT DE GODET (nb_graines_semees de
#      chaque mise en godet), au lieu de solder d'un coup la quantité du semis
#      parent dès le premier repiquage comme le fait calcul_godets() (CA2).
# ══════════════════════════════════════════════════════════════════════════════

#: [US-065 / CA3] États de germination — trois valeurs, jamais deux.
ETAT_GERMINATION_EN_COURS     = "en_cours"      # il reste des graines non soldées
ETAT_GERMINATION_CLOSE        = "close"         # toutes les graines semées sont soldées
ETAT_GERMINATION_INDETERMINEE = "indeterminee"  # information manquante, PAS un stade


def _cle_cv(culture: Optional[str], variete: Optional[str]) -> tuple:
    """Clé de regroupement (culture, variété) insensible à la casse."""
    return ((culture or "").lower(), ((variete or "").lower() or None))


def graines_restantes(lot: dict) -> int:
    """[US-212] Graines qu'un lot peut encore fournir à un repiquage : celles que ni une mise
    en godet ni une clôture n'a soldées (`graines_non_soldees`).

    À ne pas confondre avec `graines_en_germination`, qui dit ce qui est encore « en train de
    lever » et tombe à 0 quand la levée est déclarée terminée — alors que les plants levés
    restent à repiquer. Tout garde-fou de repiquage, tout test « le lot a-t-il encore quelque
    chose » passe par ici. Un lot construit avant US-212 (sans `graines_non_soldees`) retombe
    sur `graines_en_germination`, qui valait alors exactement la même chose."""
    valeur = lot.get("graines_non_soldees")
    return int(valeur if valeur is not None else (lot.get("graines_en_germination") or 0))


def _rejouer_mouvements(mouvements: list, depart: Optional[int]) -> tuple:
    """[US-241 / CA7] Rejoue, dans l'ordre des dates, les gestes qui placent les godets d'un
    lot coupé par un déplacement chiffré. Retourne (répartition {pépinière: godets},
    arrivées {pépinière: date}, rang d'arrivée {pépinière: n}, emplacement courant,
    à vérifier).

    Tant que le lot est d'un seul tenant, il suit la règle d'US-210 / US-211 : le dernier
    déplacement, sinon la dernière mise en godet localisée, sinon la parcelle du semis
    (`depart`). Le premier déplacement chiffré le coupe ; un retour qui réunit tous les
    godets au même endroit le rend d'un seul tenant. Un déplacement sans quantité porte
    sur le lot entier, graines comprises. Une mise en godet faite après la coupe pose ses
    godets où elle le dit, sinon où sont les graines.

    Une sortie qui dit sa pépinière (`parcelle_origine_id`) y retire ses godets. Celle qui
    ne la dit pas (historique, imputation FIFO, correction au Journal) les retire d'abord
    de l'emplacement courant (destination du dernier déplacement), puis des autres dans
    l'ordre d'arrivée, et le lot est marqué « à vérifier ». C'est un REPLI DU CALCUL, pas
    une règle proposée au jardinier : l'arbitrage A41 reste en suspens et le bot demande
    l'origine (CA9). Décision du PO du 19/10/2026.
    """
    loc = loc_graines = courant = depart
    deplace = False
    rep: Optional[Dict[Optional[int], int]] = None
    total = 0
    arrivees: Dict[Optional[int], Any] = {}
    ordre: Dict[Optional[int], int] = {depart: 0}
    a_verifier = False

    def _arrive(pid: Optional[int]) -> None:
        ordre.setdefault(pid, len(ordre))

    def _replier() -> None:
        nonlocal rep, loc
        vivants = {k: v for k, v in (rep or {}).items() if v > 0}
        if len(vivants) <= 1:
            if vivants:
                loc = next(iter(vivants))
            rep = None
        else:
            rep = vivants

    def _ordre_de_repli(pid: Optional[int]) -> tuple:
        return (pid != courant, ordre.get(pid, 10**6))

    def _retirer(n: int, origine: Optional[int], dite: bool) -> int:
        nonlocal a_verifier
        reste = n
        if dite and origine in rep:
            pris = min(reste, rep[origine])
            rep[origine] -= pris
            reste -= pris
        if reste > 0:
            a_verifier = True
            for pid in sorted(rep, key=_ordre_de_repli):
                pris = min(reste, rep[pid])
                rep[pid] -= pris
                reste -= pris
                if reste <= 0:
                    break
        return n - reste

    def _cle(m: tuple) -> tuple:
        return (m[0] or datetime.min, m[1] if m[1] is not None else 10**12)

    for quand, _id, nature, n, info in sorted(mouvements, key=_cle):
        if nature == "godet":
            total += n
            if rep is None:
                if info is not None and not deplace:
                    loc = info
            else:
                cible = info if info is not None else loc_graines
                rep[cible] = rep.get(cible, 0) + n
                _arrive(cible)
        elif nature == "sortie":
            if rep is None:
                total = max(0, total - n)
            else:
                total -= _retirer(n, info, info is not None)
                _replier()
        elif nature == "cloture":
            rep, total = None, 0
        elif nature == "deplacement":
            origine, dest = info
            deplace = True
            if n is None:
                rep = None
                loc = loc_graines = courant = dest
                arrivees = {dest: quand}
                _arrive(dest)
                continue
            if rep is None:
                if total <= 0:
                    continue
                rep = {loc: total}
            if origine not in rep and len(rep) == 1:
                # Lot d'un seul tenant : ses godets ne partent que d'un endroit (un
                # déplacement entier rendu chiffré au Journal n'a pas d'origine écrite).
                origine = next(iter(rep))
            pris = min(n, rep.get(origine, 0))
            if pris < n:
                a_verifier = True   # corrigé au Journal au-delà de ce que l'origine avait
            if pris:
                rep[origine] -= pris
                rep[dest] = rep.get(dest, 0) + pris
                arrivees[dest] = quand
                _arrive(dest)
            courant = dest
            _replier()

    final = dict(rep) if rep is not None else ({loc: total} if total > 0 else {})
    return final, arrivees, ordre, courant, a_verifier


def _repartir_godets(lot: dict, parcelles: Dict[int, Any]) -> None:
    """[US-241 / CA7, CA8] Godets DISPONIBLES d'un lot, pépinière par pépinière, à la date
    de référence : `repartition_godets` = [{parcelle_id, nom, type_pepiniere, godets,
    depuis}], `reparti` (plus d'une pépinière), `repartition_a_verifier` (une sortie sans
    origine a dû être retirée par le repli, voir `_rejouer_mouvements`).

    `depuis` : date de la dernière arrivée de godets à cet endroit par un déplacement —
    c'est d'elle que part l'endurcissement de la partie posée au froid (CA8). Un lot qui
    n'a jamais été coupé a tous ses godets à son emplacement courant (US-210), comme
    avant US-241. Informatif : n'entre dans aucun stock (CA10)."""
    stock = int(lot.get("stock_residuel_godet") or 0)
    lot["reparti"] = False
    lot["repartition_a_verifier"] = False
    if not lot.get("_partiel"):
        emp = lot.get("emplacement") or {}
        depuis = lot.get("date_deplacement") if emp.get("origine") == "deplacement" else None
        lot["repartition_godets"] = [{
            "parcelle_id": emp.get("parcelle_id"), "nom": emp.get("nom"),
            "type_pepiniere": emp.get("type_pepiniere"), "godets": stock, "depuis": depuis,
        }] if stock > 0 else []
        return

    rep, arrivees, ordre, courant, a_verifier = _rejouer_mouvements(
        lot["_mouvements"], lot.get("_parcelle_semis_id"),
    )
    ecart = sum(rep.values()) - stock
    if ecart:
        # Le rejeu et le stock du lot divergent (imputation hors date, correction) : le
        # stock fait foi, l'écart est porté par l'emplacement courant puis les autres.
        a_verifier = True
        _log_stock.warning(
            "[US-241] Répartition du lot %s ajustée au stock : écart de %d godet(s)", lot["lot_id"], ecart,
        )
        if ecart < 0:
            cible = courant if courant in rep or not rep else next(iter(rep))
            rep[cible] = rep.get(cible, 0) - ecart
        else:
            for pid in sorted(rep, key=lambda p: (p != courant, ordre.get(p, 10**6))):
                pris = min(ecart, rep[pid])
                rep[pid] -= pris
                ecart -= pris
                if ecart <= 0:
                    break

    def _lieu(pid: Optional[int]) -> dict:
        p = parcelles.get(pid) if pid is not None else None
        return {
            "parcelle_id": pid, "nom": p.nom if p is not None else None,
            "type_pepiniere": p.type_pepiniere if p is not None else None,
        }

    lot["repartition_godets"] = [
        {**_lieu(pid), "godets": godets, "depuis": arrivees.get(pid)}
        for pid, godets in sorted(rep.items(), key=lambda kv: ordre.get(kv[0], 10**6))
        if godets > 0
    ]
    lot["reparti"] = len(lot["repartition_godets"]) > 1
    lot["repartition_a_verifier"] = a_verifier and lot["reparti"]


def calcul_lots_pepiniere(
    db: Session, date_ref: Optional[_date] = None, potager_id: Optional[int] = None
) -> List[dict]:
    """
    [US-065 / CA1, CA2, CA3, CA4, CA7] État de la pépinière lot de semis par lot de semis.

    Un lot = un événement de semis en pépinière (parcelle absente ou marquée
    `est_pepiniere`), identifié par sa date. Aucun regroupement de lots semés à des
    dates proches : la règle est délibérément la plus simple (CA1). Les mises en
    godet sans semis rattaché (`origine_graines_id` absent ou pointant hors
    pépinière) sont regroupées par couple (culture, variété) dans un lot distinct
    marqué `sans_semis_rattache`.

    [CA2] Les graines soldées d'un lot sont la somme, mise en godet par mise en
    godet, de `nb_graines_semees` (à défaut `nb_plants_godets`) — un repiquage
    échelonné ne solde donc plus le semis parent d'un coup.

    [CA3] `etat_germination` vaut :
      - "indeterminee" : au moins une mise en godet n'a pas déclaré son nombre de
        graines d'origine (ou le lot n'a aucune graine semée connue) — information
        manquante, jamais présentée comme un « en cours » ;
      - "close"        : toutes les graines semées sont soldées ;
      - "en_cours"     : déclarations complètes et graines restant à lever.

    [CA4] `incoherence_saisie` signale un cumul de plants supérieur au nombre de
    graines semées — impossible dans la réalité, non couvert par le garde-fou de
    `app/services/evenements.py` qui ne contrôle qu'un lot de godet à la fois. Les
    valeurs brutes (`plants_obtenus`, `graines_semees`, `taux_germination`) sont
    exposées telles quelles, sans bornage qui masquerait le cas : seul
    `graines_en_germination` est ramené à 0, et jamais silencieusement puisque le
    drapeau l'accompagne.

    [CA7] `date_ref` borne tous les calculs, comme la lecture agrégée.

    Retourne une liste de dicts triés par (culture, variété, date de semis) :
      lot_id, semis_id, culture, variete, date_semis, parcelle, graines_semees,
      unite, graines_soldees, graines_en_germination, plants_obtenus,
      nb_mises_en_godet, date_derniere_mise_en_godet, nb_plantes, nb_vendus,
      nb_pertes_godet, stock_residuel_godet, etat_germination, taux_germination,
      incoherence_saisie, sans_semis_rattache, emplacement

    [US-210 / CA5, CA6, CA7] `emplacement` = emplacement COURANT du lot à `date_ref` :
    {parcelle_id, nom, type_pepiniere, origine}, `origine` valant "mise_en_godet"
    (dernière mise en godet localisée), "deplacement" [US-211] (dernier déplacement,
    qui prime), "semis" ou "non_renseigne". Un lot a un seul
    emplacement. N'entre dans aucun total : les stocks restent agrégés par culture.

    [US-214 / CA1, CA4] `date_dernier_geste` (le geste le plus récent imputé au lot)
    et `date_deplacement` (son dernier déplacement) sont les deux dates dont le
    calcul des échéances a besoin ; None quand le lot n'en a pas.

    [US-212 / CA6-CA9] Levée : `nb_leves` / `date_derniere_levee` (le dernier comptage fait
    foi, jamais cumulé ; None tant qu'aucune levée n'est notée), `taux_levee` (levés ÷
    graines semées, None sans graines connues — ≠ `taux_germination`), `levee_terminee`
    (collant : ferme la germination), `graines_non_levees_soldees`, `incoherence_levee`,
    `incoherence_repiquage_levee` (drapeaux, jamais de bornage) et `moyenne_levee_culture`
    (autres lots de la culture, à partir de deux). `graines_en_germination` tombe à 0 quand la
    levée est terminée ; `graines_non_soldees` (lue par `graines_restantes`) dit ce que le lot
    peut encore fournir à un repiquage. Aucun stock n'est touché.
    """
    from sqlalchemy import or_ as _sa_or

    cutoff = _cutoff_dt(date_ref)

    # ── 1. Les lots : un semis en pépinière = un lot (CA1) ──────────────────
    # [US-096 / CA11] `joinedload` plutôt que l'accès paresseux à `parcelle_rel`
    # plus bas : le nom de la parcelle est ramené par CETTE requête, déjà scopée
    # par potager. Sans cela, chaque lot déclenchait un `SELECT … FROM parcelles
    # WHERE id = ?` sans filtre de potager — un N+1 pour l'écran pépinière, et
    # une lecture non isolée que le garde du catalogue refuse à juste titre.
    from sqlalchemy.orm import joinedload as _joinedload

    _q_semis = (
        db.query(Evenement)
        .options(_joinedload(Evenement.parcelle_rel))
        .outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.type_action == "semis")
        .filter(Evenement.culture.isnot(None))
        .filter(_sa_or(Evenement.parcelle_id.is_(None), Parcelle.est_pepiniere.is_(True)))
        # [US-209 / CA4] Un semis dont la filière est corrigée en pleine terre
        # (US-069) quitte la liste des lots — il garde pourtant son numéro.
        .filter(_sa_or(Evenement.contexte_semis.is_(None), Evenement.contexte_semis != "pleine_terre"))
    )
    if potager_id is not None:
        _q_semis = _q_semis.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_semis = _q_semis.filter(Evenement.date <= cutoff)
    semis_events = _q_semis.order_by(Evenement.date.asc(), Evenement.id.asc()).all()

    def _nouveau_lot(**champs) -> dict:
        base = {
            "lot_id":                     "",
            "semis_id":                   None,
            # [US-209 / CA1] Numéro court du lot, unique dans le potager ; None
            # pour le lot « godets sans semis rattaché », qui n'en a pas.
            "numero_lot":                 None,
            "culture":                    None,
            "variete":                    None,
            "date_semis":                 None,
            "parcelle":                   None,
            # [US-208 / CA5] Type de la pépinière du lot : chaude, froide, ou
            # None (type non renseigné, ou lot sans emplacement).
            "type_pepiniere":             None,
            "graines_semees":             0,
            "unite":                      "graines",
            "graines_soldees":            0,
            "plants_obtenus":             0,
            "nb_mises_en_godet":          0,
            "date_derniere_mise_en_godet": None,
            "nb_plantes":                 0,
            "nb_vendus":                  0,
            "nb_donnes":                  0,          # [US-394 / CA7] sorties sans vente
            "nb_pertes_godet":            0,
            # [US-214 / CA1, CA4] Dernier geste du lot (semis, mise en godet,
            # déplacement, plantation, vente, perte) et dernier déplacement :
            # de quoi dire « oublié depuis N jours » et « endurci depuis le… ».
            "date_dernier_geste":         None,
            "date_deplacement":           None,
            "sans_semis_rattache":        False,
            # [US-216] Lot clôturé : tout ce qu'il restait — godets et graines — est
            # soldé, définitivement. `date_cloture` est le jour du geste.
            "cloture":                    False,
            "date_cloture":               None,
            # [US-212] Levée : le dernier comptage fait foi (instantané, jamais cumulé).
            # `nb_leves` vaut None tant qu'aucune levée n'est notée — jamais 0.
            "nb_leves":                   None,
            "date_derniere_levee":        None,
            "levee_terminee":             False,
            # [US-356 / CA4, CA11] La note du jardinier sur le semis (son commentaire), telle qu'il l'a dite :
            # la carte de lot et le « Carnet du lot » la montrent en Kalam. None sans note.
            "note":                       None,
            "_parcelle_godet_id":         None,
            "_parcelle_deplacement_id":   None,
            # [US-241] Destination du dernier déplacement du lot ENTIER (sans quantité) :
            # seul lui emmène les graines ; un déplacement chiffré ne déplace que des godets.
            "_parcelle_deplacement_entier_id": None,
            "_godets_par_parcelle":       None,
            # [US-241] Gestes qui répartissent les godets entre pépinières, rejoués dans
            # l'ordre des dates quand le lot a connu un déplacement chiffré (`_partiel`).
            "_mouvements":                [],
            # [US-242] Chaque sortie imputée au lot, avec sa date : mises en terre (et leur
            # parcelle), ventes, pertes en godet — de quoi dater le journal du lot.
            "sorties_datees":             [],
            "_partiel":                   False,
            "_declaration_incomplete":    False,
            "_sorties":                   0,
        }
        base.update(champs)
        return base

    def _toucher(lot: dict, quand) -> None:
        """[US-214] Retient le geste le plus récent du lot."""
        if quand is not None and (lot["date_dernier_geste"] is None or quand > lot["date_dernier_geste"]):
            lot["date_dernier_geste"] = quand

    lots: Dict[tuple, dict] = {}
    for s in semis_events:
        lots[("semis", s.id)] = _nouveau_lot(
            date_dernier_geste = s.date,
            lot_id         = f"semis-{s.id}",
            semis_id       = s.id,
            numero_lot     = s.numero_lot,
            culture        = s.culture,
            variete        = s.variete,
            date_semis     = s.date,
            parcelle       = s.parcelle_rel.nom if s.parcelle_rel else None,
            type_pepiniere = s.parcelle_rel.type_pepiniere if s.parcelle_rel else None,
            graines_semees = int(s.quantite or 0),
            unite          = s.unite or "graines",
            note           = (s.commentaire or "").strip() or None,
        )

    # ── 2. Mises en godet rattachées à leur lot, graines soldées lot par lot (CA2) ──
    _q_godets = (
        db.query(
            Evenement.id,
            Evenement.culture,
            Evenement.variete,
            Evenement.nb_graines_semees,
            Evenement.nb_plants_godets,
            Evenement.origine_graines_id,
            Evenement.date,
            Evenement.parcelle_id,
        )
        .filter(Evenement.type_action == "mise_en_godet")
        .filter(Evenement.culture.isnot(None))
    )
    if potager_id is not None:
        _q_godets = _q_godets.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_godets = _q_godets.filter(Evenement.date <= cutoff)
    godets = _q_godets.order_by(Evenement.date.asc(), Evenement.id.asc()).all()

    godet_lot: Dict[int, tuple] = {}
    for g in godets:
        cle_semis = ("semis", g.origine_graines_id) if g.origine_graines_id else None
        if cle_semis is not None and cle_semis in lots:
            cle = cle_semis
        else:
            # [CA1] Aucun semis rattaché (ou semis hors pépinière / hors date de
            # référence) → lot distinct, explicitement identifié comme tel.
            cle = ("sans_semis", _cle_cv(g.culture, g.variete))
            if cle not in lots:
                suffixe = f"{(g.culture or '').lower()}-{(g.variete or '').lower()}".rstrip("-")
                lots[cle] = _nouveau_lot(
                    lot_id              = f"sans-semis-{suffixe}",
                    culture             = g.culture,
                    variete             = g.variete,
                    sans_semis_rattache = True,
                )

        lot     = lots[cle]
        plants  = int(g.nb_plants_godets or 0)
        declare = g.nb_graines_semees is not None and int(g.nb_graines_semees) > 0
        # [CA2] Repli assumé sur le nombre de plants quand le « sur N graines »
        # manque — repli qui rend justement l'état indéterminé (CA3).
        soldees = int(g.nb_graines_semees) if declare else plants

        lot["graines_soldees"]   += soldees
        lot["plants_obtenus"]    += plants
        lot["nb_mises_en_godet"] += 1
        _toucher(lot, g.date)
        if not declare:
            lot["_declaration_incomplete"] = True
        if lot["sans_semis_rattache"]:
            # Pas de semis parent : les graines « semées » connues du lot se
            # limitent à ce que les mises en godet ont déclaré.
            lot["graines_semees"] += soldees
        if g.date and (
            lot["date_derniere_mise_en_godet"] is None
            or g.date > lot["date_derniere_mise_en_godet"]
        ):
            lot["date_derniere_mise_en_godet"] = g.date
        # [US-210 / CA5, CA7] Les mises en godet arrivent par ordre chronologique :
        # la dernière LOCALISÉE donne l'emplacement courant du lot (un seul par lot).
        if g.parcelle_id is not None:
            lot["_parcelle_godet_id"] = g.parcelle_id
        # [US-211] Où sont posés les godets du lot, plants par emplacement (None = non dit).
        if lot["_godets_par_parcelle"] is None:
            lot["_godets_par_parcelle"] = {}
        lot["_godets_par_parcelle"][g.parcelle_id] = lot["_godets_par_parcelle"].get(g.parcelle_id, 0) + plants
        lot["_mouvements"].append((g.date, g.id, "godet", plants, g.parcelle_id))   # [US-241]
        godet_lot[g.id] = cle

    if not lots:
        return []

    # ── 3. Sorties de pépinière (plantations, ventes, pertes godet) ─────────
    # Ordre FIFO des lots d'un même couple (culture, variété) : le lot le plus
    # ancien est consommé en premier, comme _find_plantation_sources (US-029 CA8).
    def _cle_tri(cle: tuple) -> tuple:
        lot = lots[cle]
        ref = lot["date_semis"] or lot["date_derniere_mise_en_godet"] or datetime.max
        return (ref, lot["lot_id"])

    lots_par_cv: Dict[tuple, List[tuple]] = {}
    lots_par_culture: Dict[str, List[tuple]] = {}
    for cle, lot in lots.items():
        lots_par_cv.setdefault(_cle_cv(lot["culture"], lot["variete"]), []).append(cle)
        lots_par_culture.setdefault((lot["culture"] or "").lower(), []).append(cle)
    for liste in list(lots_par_cv.values()) + list(lots_par_culture.values()):
        liste.sort(key=_cle_tri)

    def _candidats(culture: Optional[str], variete: Optional[str]) -> List[tuple]:
        """Lots pouvant absorber une sortie. Repli sur la culture entière quand la
        variété ne correspond à aucun lot (sortie sans variété, ou lot sans variété)
        — même esprit que le rattachement CA6/CA6-reverse de calcul_godets()."""
        exacts = lots_par_cv.get(_cle_cv(culture, variete))
        if exacts:
            return exacts
        return lots_par_culture.get((culture or "").lower(), [])

    def _allouer(cle: tuple, quantite: int, champ: str, quand=None, ev_id=None, origine=None, trace=None) -> int:
        """Impute au plus `quantite` sorties au lot, dans la limite de ses plants
        encore disponibles. Retourne le reliquat non imputé. `quand` : date du
        geste, retenue comme dernier geste du lot [US-214] quand il lui est imputé.
        [US-241] `origine` : la pépinière d'où la sortie retire ses godets, si elle
        est dite (`parcelle_origine_id`) — gardée pour la répartition du lot."""
        lot   = lots[cle]
        dispo = lot["plants_obtenus"] - lot["_sorties"]
        pris  = max(0, min(quantite, dispo))
        if pris:
            lot[champ]      += pris
            lot["_sorties"] += pris
            _toucher(lot, quand)
            lot["_mouvements"].append((quand, ev_id, "sortie", pris, origine))
            if trace is not None:
                lot["sorties_datees"].append({**trace, "date": quand, "id": ev_id, "quantite": pris})
        return quantite - pris

    def _dispo_au(cle: tuple, quand) -> int:
        """Plants en godet du lot à la date du geste : un lot ne fournit rien avant d'exister."""
        lot = lots[cle]
        obtenus = sum(n for d, _i, nature, n, _p in lot["_mouvements"]
                      if nature == "godet" and (quand is None or d is None or d.date() <= quand.date()))
        return max(0, obtenus - lot["_sorties"])

    def _allouer_fifo(culture, variete, quantite: int, champ: str, quand=None, ev_id=None, origine=None, trace=None) -> int:
        restant = quantite
        for cle in _candidats(culture, variete):
            if restant <= 0:
                break
            part = min(restant, _dispo_au(cle, quand))
            restant -= part - _allouer(cle, part, champ, quand, ev_id, origine, trace)
        return restant

    # 3a. Plantations — rattachement explicite via source_evenement_ids (US-029),
    #     repli FIFO pour les plantations antérieures à ce chaînage.
    _q_plant = (
        db.query(
            Evenement.culture,
            Evenement.variete,
            Evenement.quantite,
            Evenement.source_evenement_ids,
            Evenement.date,
            Evenement.id,
            Evenement.parcelle_origine_id,
            Evenement.parcelle_id,
        )
        .filter(Evenement.type_action == "plantation")
        .filter(Evenement.culture.isnot(None))
    )
    if potager_id is not None:
        _q_plant = _q_plant.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_plant = _q_plant.filter(Evenement.date <= cutoff)
    plantations = _q_plant.order_by(Evenement.date.asc(), Evenement.id.asc()).all()

    # [US-242] Le nom de la parcelle de chaque mise en terre, lu une fois.
    _ids_parcelles = {pl[7] for pl in plantations if pl[7] is not None}
    _q_noms = db.query(Parcelle.id, Parcelle.nom).filter(Parcelle.id.in_(_ids_parcelles)) if _ids_parcelles else None
    if _q_noms is not None and potager_id is not None:
        _q_noms = _q_noms.filter(Parcelle.potager_id == potager_id)
    _noms_parcelles = {pid_: nom_ for pid_, nom_ in _q_noms.all()} if _q_noms is not None else {}

    def _planter(culture_p, variete_p, qte_p, src_ids, _date_p, id_p, origine_p, parcelle_p) -> None:
        restant   = int(qte_p or 0)
        trace_p   = {"nature": "plantation", "parcelle": _noms_parcelles.get(parcelle_p)}
        cles_vues: List[tuple] = []
        for part in (src_ids or "").split(";"):
            part = part.strip()
            if not part.isdigit():
                continue
            cle = godet_lot.get(int(part))
            if cle is None or cle in cles_vues:
                continue
            cles_vues.append(cle)
            restant = _allouer(cle, restant, "nb_plantes", _date_p, id_p, origine_p, trace_p)
            if restant <= 0:
                break
        # Repli FIFO STRICT : même culture ET même variété, variété renseignée.
        # Une plantation sans variété — ou d'une variété sans lot — est un
        # évènement à part, jamais rattaché à la pépinière (décision PO du
        # 07/10/2026 : un plant de « tomate » n'est pas pris au lot « jaune »).
        if restant > 0 and (variete_p or "").strip():
            _allouer_fifo(culture_p, variete_p, restant, "nb_plantes", _date_p, id_p, origine_p, trace_p)

    # 3b. Ventes et pertes en godet — imputées FIFO, sauf si elles citent leur lot (US-209).
    _q_sorties = (
        db.query(
            Evenement.culture,
            Evenement.variete,
            Evenement.type_action,
            Evenement.quantite,
            Evenement.date,
            Evenement.origine_graines_id,
            Evenement.id,
            Evenement.parcelle_origine_id,
            Evenement.est_don,
        )
        .filter(Evenement.type_action.in_(["vendu", "perte_godet"]))
        .filter(Evenement.culture.isnot(None))
    )
    if potager_id is not None:
        _q_sorties = _q_sorties.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_sorties = _q_sorties.filter(Evenement.date <= cutoff)
    def _sortir(culture_s, variete_s, action_s, qte_s, _date_s, lot_cite_s, id_s, origine_s, don_s) -> None:
        champ = "nb_vendus" if action_s == "vendu" else "nb_pertes_godet"
        nature = "vente" if action_s == "vendu" else "perte"
        if action_s == "vendu" and don_s:            # [US-394 / CA7]
            champ, nature = "nb_donnes", "don"
        trace_s = {"nature": nature, "parcelle": None}   # [US-242]
        restant_s = int(qte_s or 0)
        # [US-209 / CA5] Une sortie qui cite son lot ("perdu 5 plants du lot 128")
        # s'impute D'ABORD sur ce lot ; le reste éventuel retombe sur le FIFO.
        if lot_cite_s is not None and ("semis", lot_cite_s) in lots:
            restant_s = _allouer(("semis", lot_cite_s), restant_s, champ, _date_s, id_s, origine_s, trace_s)
        if restant_s > 0:
            _allouer_fifo(culture_s, variete_s, restant_s, champ, _date_s, id_s, origine_s, trace_s)

    # Plantations, ventes et pertes rejouées ENSEMBLE, dans l'ordre des dates : une
    # vente de juin vide son lot avant la plantation de septembre.
    gestes = [(p[4], p[5], _planter, p) for p in plantations]
    gestes += [(x[4], x[6], _sortir, x) for x in _q_sorties.all()]
    for _quand, _id, appliquer, ligne in sorted(gestes, key=lambda g: (g[0] or datetime.min, g[1])):
        appliquer(*ligne)

    # ── 3b'. Déplacements [US-211 / CA6] ────────────────────────────────────
    # Un déplacement ne touche à aucun stock : il ne fait que dire où est le lot. Il
    # vise un lot par son semis (`origine_graines_id`) ou, pour un lot de godets sans
    # semis rattaché, par sa culture et sa variété. Chronologique : le dernier gagne.
    # [US-241] Un déplacement CHIFFRÉ (`quantite`) ne déplace qu'une partie des godets,
    # depuis `parcelle_origine_id` : il coupe le lot par l'emplacement (`_partiel`).
    _q_depl = (
        db.query(
            Evenement.culture,
            Evenement.variete,
            Evenement.origine_graines_id,
            Evenement.parcelle_id,
            Evenement.date,
            Evenement.id,
            Evenement.quantite,
            Evenement.parcelle_origine_id,
        )
        .filter(Evenement.type_action == "deplacement")
        .filter(Evenement.parcelle_id.isnot(None))
    )
    if potager_id is not None:
        _q_depl = _q_depl.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_depl = _q_depl.filter(Evenement.date <= cutoff)
    for culture_d, variete_d, semis_d, parcelle_d, date_d, id_d, qte_d, origine_d in _q_depl.order_by(
        Evenement.date.asc(), Evenement.id.asc()
    ).all():
        cle_d = ("semis", semis_d) if semis_d is not None else ("sans_semis", _cle_cv(culture_d, variete_d))
        if cle_d in lots:
            lots[cle_d]["_parcelle_deplacement_id"] = parcelle_d
            qte_d = int(qte_d) if qte_d is not None else None
            if qte_d is None:
                lots[cle_d]["_parcelle_deplacement_entier_id"] = parcelle_d
            else:
                lots[cle_d]["_partiel"] = True
            lots[cle_d]["_mouvements"].append((date_d, id_d, "deplacement", qte_d, (origine_d, parcelle_d)))
            # [US-214 / CA4] Le dernier déplacement fait foi : c'est de sa date
            # que part l'endurcissement d'un lot posé en pépinière froide.
            lots[cle_d]["date_deplacement"] = date_d
            _toucher(lots[cle_d], date_d)

    # ── 3b-bis. Clôtures [US-216] ───────────────────────────────────────────
    # Une clôture solde le lot ENTIER, une fois pour toutes : elle ne touche à aucun
    # compteur d'historique (plants obtenus, plantés, vendus), seulement au reste.
    _q_clot_lot = (
        db.query(
            Evenement.culture,
            Evenement.variete,
            Evenement.origine_graines_id,
            Evenement.date,
        )
        .filter(Evenement.type_action == "cloture_lot")
    )
    if potager_id is not None:
        _q_clot_lot = _q_clot_lot.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_clot_lot = _q_clot_lot.filter(Evenement.date <= cutoff)
    for culture_c, variete_c, semis_c, date_c in _q_clot_lot.order_by(
        Evenement.date.asc(), Evenement.id.asc()
    ).all():
        cle_c = ("semis", semis_c) if semis_c is not None else ("sans_semis", _cle_cv(culture_c, variete_c))
        if cle_c in lots and not lots[cle_c]["cloture"]:
            lots[cle_c]["cloture"] = True
            lots[cle_c]["date_cloture"] = date_c
            lots[cle_c]["_mouvements"].append((date_c, None, "cloture", 0, None))   # [US-241]
            _toucher(lots[cle_c], date_c)

    # ── 3b-ter. Levées [US-212 / CA6, CA7] ──────────────────────────────────
    # Un comptage est un INSTANTANÉ : le plus récent à la date de référence fait foi,
    # les comptages ne s'additionnent jamais. « Levée terminée » est en revanche un
    # état du lot : une fois déclarée, un comptage ultérieur met le nombre à jour sans
    # rouvrir une germination que le jardinier a close. Aucun stock n'est touché : un
    # plant levé n'est pas un godet.
    _q_levee = (
        db.query(
            Evenement.origine_graines_id,
            Evenement.quantite,
            Evenement.levee_terminee,
            Evenement.date,
        )
        .filter(Evenement.type_action == "levee")
        .filter(Evenement.origine_graines_id.isnot(None))
    )
    if potager_id is not None:
        _q_levee = _q_levee.filter(Evenement.potager_id == potager_id)
    if cutoff is not None:
        _q_levee = _q_levee.filter(Evenement.date <= cutoff)
    for semis_l, qte_l, terminee_l, date_l in _q_levee.order_by(
        Evenement.date.asc(), Evenement.id.asc()
    ).all():
        cle_l = ("semis", semis_l)
        if cle_l not in lots:
            continue
        lots[cle_l]["nb_leves"] = int(qte_l or 0)
        lots[cle_l]["date_derniere_levee"] = date_l
        if terminee_l:
            lots[cle_l]["levee_terminee"] = True
        _toucher(lots[cle_l], date_l)

    # ── 3c. Emplacement courant [US-210 / CA5, CA6 ; US-211 / CA6] ──────────
    # Règle écrite une seule fois : le dernier déplacement, sinon la dernière mise
    # en godet localisée, sinon la parcelle du semis, sinon « non renseigné ». Un lot
    # sans semis rattaché n'a pas de semis où se replier.
    for s in semis_events:
        if s.parcelle_id is not None:
            lots[("semis", s.id)]["_parcelle_semis_id"] = s.parcelle_id

    ids_pepinieres = {
        pid
        for l in lots.values()
        for pid in (l["_parcelle_godet_id"], l["_parcelle_deplacement_id"], *(l["_godets_par_parcelle"] or {}))
        if pid
    }
    # [US-241] Les pépinières que traverse un lot réparti : origines et destinations.
    for l in lots.values():
        if not l["_partiel"]:
            continue
        ids_pepinieres.update(pid for pid in (l.get("_parcelle_semis_id"),) if pid)
        for _q, _i, nature, _n, info in l["_mouvements"]:
            if nature == "deplacement":
                ids_pepinieres.update(pid for pid in info if pid)
            elif info and nature in ("godet", "sortie"):
                ids_pepinieres.add(info)
    parcelles_godets: Dict[int, Parcelle] = {}
    if ids_pepinieres:
        _q_pg = db.query(Parcelle).filter(Parcelle.id.in_(ids_pepinieres))
        if potager_id is not None:
            _q_pg = _q_pg.filter(Parcelle.potager_id == potager_id)
        parcelles_godets = {p.id: p for p in _q_pg.all()}

    def _emplacement(lot: dict) -> dict:
        p_depl = (
            parcelles_godets.get(lot["_parcelle_deplacement_id"])
            if lot["_parcelle_deplacement_id"] else None
        )
        if p_depl is not None:
            return {
                "parcelle_id": p_depl.id, "nom": p_depl.nom,
                "type_pepiniere": p_depl.type_pepiniere, "origine": "deplacement",
            }
        p_godet = parcelles_godets.get(lot["_parcelle_godet_id"]) if lot["_parcelle_godet_id"] else None
        if p_godet is not None:
            return {
                "parcelle_id": p_godet.id, "nom": p_godet.nom,
                "type_pepiniere": p_godet.type_pepiniere, "origine": "mise_en_godet",
            }
        if lot["parcelle"]:
            return {
                "parcelle_id": lot.get("_parcelle_semis_id"), "nom": lot["parcelle"],
                "type_pepiniere": lot["type_pepiniere"], "origine": "semis",
            }
        return {"parcelle_id": None, "nom": None, "type_pepiniere": None, "origine": "non_renseigne"}

    def _nom_parcelle(pid) -> Optional[str]:
        return parcelles_godets[pid].nom if pid in parcelles_godets else None

    def _repartition(lot: dict) -> None:
        """[US-211] Où sont les graines (semis) et où sont les godets du lot.

        Un déplacement porte sur le lot ENTIER : il ramène graines et godets à sa
        destination. Sans déplacement, les graines restent à la parcelle du semis et
        chaque mise en godet garde l'emplacement dit (ou « non dit »). Informatif :
        n'entre dans aucun total.
        """
        depl = _nom_parcelle(lot["_parcelle_deplacement_entier_id"]) if lot["_parcelle_deplacement_entier_id"] else None
        lot["graines_emplacement"] = depl or (None if lot["sans_semis_rattache"] else lot["parcelle"])
        if lot["_partiel"]:
            # [US-241] Lot coupé par un déplacement chiffré : ses godets sont où la
            # répartition les a rejoués, nets des sorties.
            lot["godets_par_emplacement"] = [
                {"nom": r["nom"], "plants": r["godets"]} for r in lot["repartition_godets"]
            ]
            return
        par = lot["_godets_par_parcelle"] or {}
        if depl:
            total = sum(par.values())
            lot["godets_par_emplacement"] = [{"nom": depl, "plants": total}] if total else []
            return
        groupes: Dict[Optional[str], int] = {}
        for pid, plants in par.items():
            nom = _nom_parcelle(pid) if pid else None
            groupes[nom] = groupes.get(nom, 0) + plants
        lot["godets_par_emplacement"] = [
            {"nom": nom, "plants": plants}
            for nom, plants in sorted(groupes.items(), key=lambda kv: (kv[0] is None, kv[0] or ""))
        ]

    # ── 4. État de germination, incohérences, stock résiduel ────────────────
    resultat: List[dict] = []
    for cle in sorted(
        lots,
        key=lambda c: (
            (lots[c]["culture"] or "").lower(),
            (lots[c]["variete"] or ""),
            lots[c]["date_semis"] or lots[c]["date_derniere_mise_en_godet"] or datetime.max,
        ),
    ):
        lot     = lots[cle]
        graines = lot["graines_semees"]
        soldees = lot["graines_soldees"]
        plants  = lot["plants_obtenus"]

        # [US-065 CA3] L'ordre des tests compte. Une déclaration incomplète ne rend
        # le lot indéterminé que tant qu'elle laisse planer un doute sur sa clôture.
        #
        # `graines_soldees` est un MINORANT du nombre réel de graines consommées :
        # quand le « sur N graines » manque, on retient le nombre de plants du lot,
        # or n plants viennent forcément d'au moins n graines. Si ce minorant
        # atteint déjà le nombre semé, plus aucune graine ne peut rester à lever —
        # la clôture est certaine, et la déclaration manquante ne change rien à
        # cette conclusion. La tester après coup marquait « indéterminés » des lots
        # dont le taux de germination était en réalité définitif.
        if graines <= 0:
            etat = ETAT_GERMINATION_INDETERMINEE
        elif soldees >= graines:
            etat = ETAT_GERMINATION_CLOSE
        elif lot["_declaration_incomplete"]:
            etat = ETAT_GERMINATION_INDETERMINEE
        else:
            etat = ETAT_GERMINATION_EN_COURS

        # [US-216] Une clôture ferme la germination : plus aucune graine à lever.
        if lot["cloture"] and graines > 0:
            etat = ETAT_GERMINATION_CLOSE
        # [US-212 / CA7] Une levée déclarée terminée la ferme aussi : ce qui n'a pas levé
        # ne lèvera plus. Une levée non terminée laisse l'état tel que les mises en godet
        # l'ont fait (CA7) — le comptage est une information, pas une conclusion.
        if lot["levee_terminee"] and graines > 0:
            etat = ETAT_GERMINATION_CLOSE

        incoherence = graines > 0 and plants > graines
        if incoherence:
            _log_stock.warning(
                "[US-065 CA4] Incohérence de saisie sur le lot %s (%s%s) : %d plants obtenus "
                "pour %d graines semées — valeurs exposées telles quelles, sans bornage",
                lot["lot_id"], lot["culture"], f"/{lot['variete']}" if lot["variete"] else "",
                plants, graines,
            )

        # [US-212] `graines_non_soldees` = graines semées que ni un repiquage ni une clôture
        # n'a soldées : ce que le lot peut encore fournir à une mise en godet. C'était
        # le sens de `graines_en_germination` ; celle-ci devient strictement « ce qui
        # est encore en train de lever » et tombe à 0 quand la levée est terminée, alors
        # que les plants levés restent à repiquer. Les garde-fous de repiquage lisent donc
        # `graines_non_soldees`, jamais `graines_en_germination`.
        # Une levée terminée solde aussi les non-levées : seuls les levés restent à repiquer.
        leves = lot["nb_leves"]
        non_levees = (
            max(0, graines - leves) if lot["levee_terminee"] and leves is not None and graines > 0 else 0
        )
        lot["graines_non_soldees"]    = 0 if lot["cloture"] else max(0, graines - non_levees - soldees)
        lot["graines_en_germination"] = 0 if (lot["cloture"] or lot["levee_terminee"]) else max(0, graines - soldees)
        lot["etat_germination"]       = etat

        # [US-212 / CA6, CA7, CA3, CA9] Lecture de la levée. Le taux n'existe que si les
        # graines semées sont connues. Les valeurs saisies sont exposées telles quelles ;
        # une incohérence est un drapeau, jamais un bornage.
        lot["taux_levee"] = (
            round(leves / graines * 100) if leves is not None and graines > 0 else None
        )
        lot["graines_non_levees_soldees"] = non_levees
        lot["incoherence_levee"] = leves is not None and graines > 0 and leves > graines
        lot["incoherence_repiquage_levee"] = leves is not None and plants > leves
        if lot["incoherence_levee"]:
            _log_stock.warning(
                "[US-212 / CA3] Incohérence de saisie sur le lot %s (%s) : %d levés pour %d graines "
                "semées — valeurs exposées telles quelles, sans bornage",
                lot["lot_id"], lot["culture"], leves, graines,
            )
        if lot["incoherence_repiquage_levee"]:
            _log_stock.warning(
                "[US-212 / CA9] Incohérence de saisie sur le lot %s (%s) : %d plants repiqués pour "
                "%d levés — valeurs exposées telles quelles, sans bornage",
                lot["lot_id"], lot["culture"], plants, leves,
            )
        lot["moyenne_levee_culture"] = None
        lot["nb_lots_moyenne_levee"] = 0
        lot["incoherence_saisie"]     = incoherence
        # Barre « Germination » de la maquette : un lot semé mais pas encore levé
        # vaut bien 0 %, pas « inconnu » — seul un lot sans graines connues est None.
        lot["taux_germination"]       = round(plants / graines * 100) if graines else None
        lot["stock_residuel_godet"]   = 0 if lot["cloture"] else max(
            0, plants - lot["nb_plantes"] - lot["nb_vendus"] - lot["nb_donnes"] - lot["nb_pertes_godet"]
        )
        lot["emplacement"] = _emplacement(lot)
        _repartir_godets(lot, parcelles_godets)
        _repartition(lot)
        lot.pop("_godets_par_parcelle", None)
        lot.pop("_mouvements", None)
        lot.pop("_partiel", None)
        lot.pop("_parcelle_deplacement_entier_id", None)
        lot.pop("_declaration_incomplete", None)
        lot.pop("_sorties", None)
        lot.pop("_parcelle_godet_id", None)
        lot.pop("_parcelle_deplacement_id", None)
        lot.pop("_parcelle_semis_id", None)
        resultat.append(lot)

    # ── 5. Moyenne de levée de la culture [US-212 / CA8] ────────────────────
    # Calculée sur les AUTRES lots de la même culture dont la levée est notée, dans CE
    # potager (la requête ci-dessus est déjà scopée), et seulement à partir de deux :
    # une comparaison à un seul point n'en est pas une. Chaque lot pèse autant, quelle
    # que soit sa taille. Un lot sans graines semées connues n'a pas de taux.
    taux_par_culture: Dict[str, List[tuple]] = {}
    for lot in resultat:
        if lot["nb_leves"] is not None and lot["graines_semees"] > 0:
            taux_par_culture.setdefault((lot["culture"] or "").lower(), []).append(
                (lot["lot_id"], lot["nb_leves"] / lot["graines_semees"] * 100)
            )
    for lot in resultat:
        autres = [
            taux for lot_id, taux in taux_par_culture.get((lot["culture"] or "").lower(), [])
            if lot_id != lot["lot_id"]
        ]
        if len(autres) >= 2:
            lot["moyenne_levee_culture"] = round(sum(autres) / len(autres))
            lot["nb_lots_moyenne_levee"] = len(autres)

    return resultat


def lots_candidats_mise_en_godet(
    db: Session,
    culture: str,
    variete: Optional[str] = None,
    date_ref: Optional[_date] = None,
    potager_id: Optional[int] = None,
    graines_requises: int = 0,
) -> List[dict]:
    """
    [fix rattachement lot godet] Lots de semis en pépinière pouvant encore recevoir
    une mise en godet, du plus ancien au plus récent (FIFO).

    Complète la lecture par lot d'US-065 : celle-ci sait afficher les lots
    séparément, mais rien ne permettait de les ALIMENTER séparément. La déduction
    historique de `creer_evenement_godet` ne rattachait un godet à son semis parent
    que s'il existait exactement UN semis pour la culture — deux semis échelonnés
    d'une même variété laissaient donc `origine_graines_id` à NULL, et aucun des
    deux lots n'avançait.

    Un lot est candidat s'il reste des graines non soldées (`graines_en_germination`),
    ce qui couvre aussi bien l'état « en cours » que l'état « indéterminée » d'un lot
    partiellement repiqué. Les lots sans semis rattaché sont exclus : ils n'ont pas
    de semis parent auquel se lier.

    `graines_requises` restreint aux lots capables d'absorber le repiquage en cours
    — ne rien proposer qui serait refusé à l'écriture par
    `LotGrainesEpuiseesError`. Une mise en godet vient d'UNE barquette, donc d'un
    seul lot : le besoin n'est jamais réparti sur plusieurs lots.
    """
    culture_l = (culture or "").lower()
    variete_l = (variete or "").lower() or None
    seuil = max(1, graines_requises)

    candidats = [
        lot for lot in calcul_lots_pepiniere(db, date_ref, potager_id=potager_id)
        if not lot["sans_semis_rattache"]
        and (lot["culture"] or "").lower() == culture_l
        and graines_restantes(lot) >= seuil   # [US-212] capacité de repiquage, pas « ce qui lève »
        # Filtre STRICT : une variété absente désigne les lots SANS variété, jamais
        # « toutes variétés confondues ». Un lot « bruxelle » n'est pas un lot sans
        # variété — le proposer à un repiquage explicitement déclaré sans variété
        # (US-019, bouton « non précisée ») rattacherait les plants au mauvais lot.
        and ((lot["variete"] or "").lower() or None) == variete_l
    ]
    candidats.sort(key=lambda lot: (lot["date_semis"] or datetime.max, lot["semis_id"]))
    return candidats


def lots_pepiniere_du_couple(
    db: Session,
    culture: str,
    variete: Optional[str] = None,
    date_ref: Optional[_date] = None,
    potager_id: Optional[int] = None,
) -> List[dict]:
    """
    [fix garde-fou graines du lot] Tous les lots de semis EN PÉPINIÈRE d'un couple
    (culture, variété), graines restantes ou non.

    Sert à distinguer deux situations que `lots_candidats_mise_en_godet` confond
    quand elle renvoie une liste vide :
      - il n'existe AUCUN semis pour cette culture → une mise en godet sans parent
        est légitime (plants achetés, bouture, don) ;
      - des lots existent mais sont tous épuisés → une mise en godet supplémentaire
        n'a aucune origine possible et doit être refusée, pas enregistrée orpheline.
    Les semis de PLEINE TERRE restent exclus : ils ne produisent jamais de godet.
    """
    culture_l = (culture or "").lower()
    variete_l = (variete or "").lower() or None

    lots = [
        lot for lot in calcul_lots_pepiniere(db, date_ref, potager_id=potager_id)
        if not lot["sans_semis_rattache"]
        and (lot["culture"] or "").lower() == culture_l
        # Filtre STRICT : une variété absente désigne les lots SANS variété, jamais
        # « toutes variétés confondues ». Un lot « bruxelle » n'est pas un lot sans
        # variété — le proposer à un repiquage explicitement déclaré sans variété
        # (US-019, bouton « non précisée ») rattacherait les plants au mauvais lot.
        and ((lot["variete"] or "").lower() or None) == variete_l
    ]
    lots.sort(key=lambda lot: (lot["date_semis"] or datetime.max, lot["semis_id"]))
    return lots


def lot_pepiniere_par_semis(
    db: Session,
    semis_id: int,
    date_ref: Optional[_date] = None,
    potager_id: Optional[int] = None,
) -> Optional[dict]:
    """
    [fix garde-fou graines du lot] État d'un lot de pépinière désigné par son semis.

    Sert au contrôle de cohérence à l'écriture d'une mise en godet : il faut
    connaître les graines encore non soldées du lot AVANT d'y ajouter un nouveau
    lot de godets. Retourne None si le semis n'est pas un lot de pépinière connu.
    """
    for lot in calcul_lots_pepiniere(db, date_ref, potager_id=potager_id):
        if lot["semis_id"] == semis_id:
            return lot
    return None


def lot_pepiniere_par_numero(
    db: Session,
    numero: int,
    date_ref: Optional[_date] = None,
    potager_id: Optional[int] = None,
) -> Optional[dict]:
    """
    [US-209 / CA7, CA9] Lot de pépinière désigné par son numéro court, dans CE
    potager : le lot 5 d'un autre potager n'est jamais trouvé. None si inconnu.
    """
    for lot in calcul_lots_pepiniere(db, date_ref, potager_id=potager_id):
        if lot.get("numero_lot") is not None and lot["numero_lot"] == numero:
            return lot
    return None


def ids_godets_du_lot(
    db: Session, semis_id: int, potager_id: Optional[int] = None
) -> List[int]:
    """[US-209 / CA5] Identifiants des mises en godet rattachées à un lot (son semis) —
    de quoi chaîner une plantation à CE lot (`source_evenement_ids`, US-029)."""
    q = (
        db.query(Evenement.id)
        .filter(Evenement.type_action == "mise_en_godet")
        .filter(Evenement.origine_graines_id == semis_id)
    )
    if potager_id is not None:
        q = q.filter(Evenement.potager_id == potager_id)
    return [row[0] for row in q.order_by(Evenement.date.asc(), Evenement.id.asc()).all()]


_MOIS_FR = [
    "jan", "fév", "mar", "avr", "mai", "juin",
    "juil", "aoû", "sep", "oct", "nov", "déc",
]


def _fmt_date_variete(dt: Optional[datetime], current_year: int) -> str:
    """Formate une date en 'dd mmm' (même année) ou 'dd mmm YYYY'."""
    if dt is None:
        return "?"
    mois = _MOIS_FR[dt.month - 1]
    if dt.year == current_year:
        return f"{dt.day:02d} {mois}"
    return f"{dt.day:02d} {mois} {dt.year}"


def format_variete_bloc_telegram(v: dict) -> str:
    """
    [US_Stats_detail_par_variete / CA4] [US-036]
    Formate un bloc variété pour /stats [culture] Telegram.

    Respecte la logique reproducteur (récolte continue) vs végétatif (récolte destructive).
    [US-036] Le rendement (poids) est désormais affiché pour les DEUX types dès qu'il existe,
    indépendamment du nombre de pièces récoltées (pool séparé, jamais mélangé au stock).
    Format date : 'dd mmm' si même année, 'dd mmm YYYY' sinon.
    'en cours' si date_derniere_recolte est None.
    """
    nom              = v["variete"]
    unite_plant      = v["unite_plant"] or "plants"
    plants_plantes   = _fmt_qte_unite(v["plants_plantes"], unite_plant)
    plants_perdus    = _fmt_qte_unite(v["plants_perdus"], unite_plant)
    plants_termines  = _fmt_qte_unite(v.get("plants_termines", 0), unite_plant)
    sorties          = _details_sorties(plants_perdus, plants_termines, unite_plant)
    recoltes_total   = v["recoltes_total"]
    nb_recoltes_poids = v.get("nb_recoltes_poids", 0)
    rendement_total  = v.get("rendement_total", 0.0)
    unite_rendement  = v.get("unite_rendement") or "unités"
    type_organe      = v["type_organe"]
    date_plantation  = v["date_premiere_plantation"]
    date_recolte     = v["date_derniere_recolte"]

    is_repr      = (type_organe == "reproducteur")
    current_year = datetime.now().year

    # Calcul de la période pour affichage inline
    date_periode = ""
    if date_plantation:
        date_debut = _fmt_date_variete(date_plantation, current_year)
        date_fin   = _fmt_date_variete(date_recolte, current_year) if date_recolte else "en cours"
        date_periode = f" · 🗓️ {date_debut} → {date_fin}"

    lines = [f"🔸 *{nom}*"]
    correction = v.get("correction")
    if v.get("en_place") and (not is_repr or stock_actif_variete(v) == 0):
        # [US-402 / CA2, CA4, CA21] En récolte ou semée sans quantité : la phrase commune, sans détail.
        texte = _reste.texte_reste(stock_actif_variete(v), unite_plant, correction)
        if is_repr and rendement_total > 0:
            texte += f" · {round(rendement_total, 2)} {unite_rendement} récoltés ({nb_recoltes_poids} fois)"
        elif not is_repr:
            texte += _total_pese(correction, stock_actif_variete(v), rendement_total, unite_rendement)
        return "\n".join([*lines, f"  • {texte}{date_periode}"])

    if is_repr:
        # [CA4] Reproducteur : plants actifs + détails si perte + rendement (pool poids) + date
        stock = max(0, plants_plantes - plants_perdus - plants_termines)
        base  = f"  • {stock} {unite_plant} actifs"
        # Détails entre parenthèses uniquement si le stock diffère du total planté (perte)
        if sorties:
            base += f" ({', '.join([f'planté {plants_plantes}'] + sorties)})"
        if rendement_total > 0:
            r_val  = round(rendement_total, 2)
            base  += f" · {r_val} {unite_rendement} récoltés ({nb_recoltes_poids} fois)"
        base += date_periode
        lines.append(base)
    else:
        # [CA4][US-036] Végétatif : récolte en pièces destructive + rendement (poids) optionnel
        stock = stock_actif_variete(v) if v.get("reste_sur") is not None else max(
            0, plants_plantes - plants_perdus - plants_termines - int(recoltes_total))
        base  = f"  • {stock} {unite_plant}"
        # Détails uniquement si stock != plants_plantes (perte ou récolte destructive)
        if sorties or recoltes_total > 0:
            details = [f"planté {plants_plantes}"] + sorties
            if recoltes_total > 0:
                details.append(f"récolté {int(recoltes_total)}")
            base += f" ({', '.join(details)})"
        if rendement_total > 0:
            r_val = round(rendement_total, 2)
            base += f" · {r_val} {unite_rendement} récoltés"
        lines.append(base + date_periode)

    return "\n".join(lines)
