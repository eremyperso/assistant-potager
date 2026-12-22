"""
app/services/bilan_signaux.py — Les signaux du bilan de saison, calculés sans modèle [US-373]
=============================================================================================
Ce qui cloche ou ressort d'une culture de saison (`bilan_saison`), chacun avec ses chiffres. Aucun modèle,
aucune lecture de phrase : des comparaisons de dates et de quantités, dont les seuils se règlent dans `.env`.

Un signal est un dict : `code`, `libelle` (rédigé ici), `chiffres`, `couvre` (les codes de « données
manquantes » qu'il dit déjà, pour ne pas les répéter à l'écran).
"""
from __future__ import annotations

from datetime import date
from typing import Iterable, Optional

from app import config
from app.services import bilan_saison as svc_bilan
from app.services import recalage_calendrier as svc_recalage
from utils.culture_resolve import normaliser_culture

SIGNAL_A_CLORE = "a_clore"
SIGNAL_FIN_TARDIVE = "fin_tardive"
SIGNAL_PERTES_PEPINIERE = "pertes_pepiniere"
SIGNAL_RECOLTE_SANS_POIDS = "recolte_sans_poids"
SIGNAL_RECOLTE_SANS_PARCELLE = "recolte_sans_parcelle"
SIGNAL_RECOLTE_SANS_VARIETE = "recolte_sans_variete"
SIGNAL_ECART_CALENDRIER = "ecart_calendrier"
SIGNAL_RENDEMENT = "rendement"
SIGNAL_ROTATION = "rotation"

_JOURS_PAR_MOIS = 30.44


def _jj_mm(jour: date, reference: date) -> str:
    return jour.strftime("%d/%m" if jour.year == reference.year else "%d/%m/%Y")


def _nombre(valeur: float) -> str:
    return f"{valeur:.3f}".rstrip("0").rstrip(".").replace(".", ",")


def _s(nombre: float) -> str:
    return "s" if nombre > 1 else ""


def _signal(code: str, libelle: str, chiffres: dict, couvre: tuple[str, ...] = ()) -> dict:
    return {"code": code, "libelle": libelle, "chiffres": chiffres, "couvre": list(couvre)}


def _a_clore(c, jour: date) -> Optional[dict]:
    if c.statut != svc_bilan.STATUT_A_CLORE:
        return None
    jours = (jour - c.dernier_geste).days
    return _signal(
        SIGNAL_A_CLORE,
        f"Fin non notée : aucun geste depuis le {_jj_mm(c.dernier_geste, jour)} ({jours} jour{_s(jours)}).",
        {"dernier_geste": c.dernier_geste.isoformat(), "jours": jours},
        ("fin_non_notee",),
    )


def _fin_tardive(c) -> Optional[dict]:
    derniere = c.recolte.get("derniere")
    if not c.fin_notee or c.fin is None or not derniere or c.vivace:
        return None
    jours = (c.fin - date.fromisoformat(derniere)).days
    if jours <= config.SIGNAL_ECART_FIN_JOURS:
        return None
    mois = round(jours / _JOURS_PAR_MOIS)
    ecart = f"{mois} mois" if jours >= 60 else f"{jours} jours"
    return _signal(
        SIGNAL_FIN_TARDIVE, f"Fin notée {ecart} après la dernière récolte. Corriger la date ?",
        {"derniere_recolte": derniere, "fin": c.fin.isoformat(), "jours": jours},
    )


def _pertes_pepiniere(c) -> Optional[dict]:
    lot = c.pepiniere or {}
    perdus, godets = int(lot.get("perdus") or 0), int(lot.get("godets") or 0)
    if not perdus or not godets or perdus * 100 < config.SIGNAL_PART_PERTES_PCT * godets:
        return None
    numero = lot.get("numero_lot")
    precision = f" (lot {numero})" if numero is not None else ""
    return _signal(
        SIGNAL_PERTES_PEPINIERE,
        f"{perdus} godet{_s(perdus)} perdu{_s(perdus)} sur {godets} en pépinière{precision}.",
        {"perdus": perdus, "godets": godets, "numero_lot": numero},
    )


def _recoltes_incompletes(c) -> list[dict]:
    """Sans poids ; sans parcelle ou sans variété quand le rattachement n'a pas été écrit (il est deviné)."""
    recoltes = [e for e in c._gestes if e.type_action == svc_recalage.ACTION_RECOLTE]
    devinees = [e for e in recoltes
                if c.rattachements.get(e.id) not in (svc_bilan.RATTACHE_CHAINE, svc_recalage.RATTACHE_ECRIT)]
    cas = (
        (SIGNAL_RECOLTE_SANS_POIDS, "sans poids", sum(1 for e in recoltes if svc_bilan._kg(e) is None), ""),
        (SIGNAL_RECOLTE_SANS_PARCELLE, "sans parcelle",
         sum(1 for e in devinees if e.parcelle_id is None), " : rattachement deviné"),
        (SIGNAL_RECOLTE_SANS_VARIETE, "sans variété",
         sum(1 for e in devinees if c.variete and not (e.variete or "").strip()), " : rattachement deviné"),
    )
    return [
        _signal(code, f"{n} récolte{_s(n)} {quoi}{suite}.", {"nombre": n},
                ("recolte_sans_poids",) if code == SIGNAL_RECOLTE_SANS_POIDS else ())
        for code, quoi, n, suite in cas if n
    ]


def _ecart_calendrier(c) -> Optional[dict]:
    ecart = c.durees.get("ecart_calendrier_jours")
    if ecart is None or abs(ecart) <= config.SIGNAL_ECART_CALENDRIER_JOURS:
        return None
    jours, sens = abs(ecart), "plus tôt" if ecart < 0 else "plus tard"
    return _signal(SIGNAL_ECART_CALENDRIER, f"1re récolte {jours} jours {sens} que prévu.", {"jours": ecart})


def _cle_rendement(c, annee: int) -> tuple:
    return c.cle_culture, normaliser_culture(c.variete or ""), annee


def _bilans_de_rendement(cultures: Iterable) -> dict[tuple, tuple[float, int]]:
    """(culture, variété, année de mise en terre) → (kg, pieds) des cultures finies dont les deux sont connus."""
    cumul: dict[tuple, tuple[float, int]] = {}
    for c in cultures:
        kg, pieds = c.recolte.get("kg"), c.en_terre.get("pieds_plantes")
        if c.statut not in (svc_bilan.STATUT_TERMINEE, svc_bilan.STATUT_A_CLORE) or not kg or not pieds:
            continue    # une culture encore en récolte ferait croire à une baisse
        cle = _cle_rendement(c, c.en_terre_le.year)
        avant = cumul.get(cle, (0.0, 0))
        cumul[cle] = (avant[0] + kg, avant[1] + pieds)
    return cumul


def _rendement(c, cumul: dict[tuple, tuple[float, int]]) -> Optional[dict]:
    kg, pieds = c.recolte.get("kg"), c.en_terre.get("pieds_plantes")
    avant = cumul.get(_cle_rendement(c, c.en_terre_le.year - 1))
    if c.statut not in (svc_bilan.STATUT_TERMINEE, svc_bilan.STATUT_A_CLORE) or not kg or not pieds or not avant:
        return None
    present, precedent = kg / pieds, avant[0] / avant[1]
    if abs(present - precedent) * 100 < config.SIGNAL_ECART_RENDEMENT_PCT * precedent:
        return None
    sens, annee = "hausse" if present > precedent else "baisse", c.en_terre_le.year - 1
    return _signal(
        SIGNAL_RENDEMENT,
        f"Rendement par pied en {sens} : {_nombre(present)} kg contre {_nombre(precedent)} kg en {annee}.",
        {"kg_par_pied": round(present, 3), "kg_par_pied_precedent": round(precedent, 3), "saison_precedente": annee},
    )


def _rotation(c, antecedents: list, famille_id: Optional[int]) -> Optional[dict]:
    """La règle d'US-231 (mêmes antécédents) : la même famille sur la parcelle la saison d'avant."""
    annee = c.en_terre_le.year
    if famille_id is None or not any(a.famille_id == famille_id and a.campagne == annee - 1 for a in antecedents):
        return None
    famille = f" ({c.famille})" if c.famille else ""
    lieu = f" sur {c.parcelle}" if c.parcelle else ""
    return _signal(
        SIGNAL_ROTATION, f"Même famille{famille}{lieu} deux saisons de suite : {annee - 1} et {annee}.",
        {"saisons": [annee - 1, annee], "famille": c.famille},
    )


def calculer(cultures: list, jour: date, antecedents: dict[int, list], familles_id: dict[str, int]) -> None:
    """[CA1] Pose sur chaque culture de saison ses signaux, dans l'ordre : carnet, puis culture."""
    cumul = _bilans_de_rendement(cultures)
    for c in cultures:
        trouves = [
            _a_clore(c, jour), _fin_tardive(c), _pertes_pepiniere(c), *_recoltes_incompletes(c),
            _ecart_calendrier(c), _rendement(c, cumul),
            _rotation(c, antecedents.get(c.parcelle_id, []), familles_id.get(normaliser_culture(c.culture))),
        ]
        c.signaux = [s for s in trouves if s]
