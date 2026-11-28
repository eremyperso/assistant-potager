"""
app/services/compagnon/compaction.py — Ce que le modèle lit d'une grosse lecture [US-343]
======================================================================================
La boucle coupe un résultat d'outil à `fil.RESULTAT_MAX_CARACTERES`. Les lectures rendent ce que rend l'écran
(géométrie, étapes complètes, suggestions) : la mesure du 27/11/2026 montre qu'une pépinière de 6 lots faisait
16 304 caractères, et que le compagnon n'en voyait qu'un et demi.

Ici, et ici seulement, on allège la **vue du modèle** : la capacité, l'écran et les assistants connectés gardent
le résultat complet. Rien n'est calculé ni reformulé : on retire des champs, on garde les noms des autres.
Les lignes ouvertes passent avant les lignes closes, pour que la coupure, si elle survient encore, tombe sur
ce qui compte le moins.
"""
from __future__ import annotations

import json
import logging
from typing import Any

log = logging.getLogger("potager")

_LOT = ("ou_en_est", "numero_lot", "culture", "variete", "date_semis", "graines_semees", "unite", "nb_leves", "plants_obtenus",
        "stock_residuel_godet", "graines_en_germination", "graines_non_soldees", "etat_germination",
        "date_dernier_geste")
_LOT_CLOS = ("ou_en_est", "numero_lot", "culture", "variete", "date_semis", "plants_obtenus", "stock_residuel_godet",
             "date_cloture")
_PARCELLE = ("nom", "superficie_m2", "exposition", "ensoleillement", "abri", "type_sol", "paillage",
             "type_pepiniere", "nb_rangs", "longueur_m", "occupation_pct", "cultures")
_RANG = ("numero", "culture", "variete", "quantite_par_rang", "unite", "places_restantes")


def _garder(source: dict, champs: tuple[str, ...]) -> dict:
    return {c: source[c] for c in champs if c in source}


def _sans_vides(valeur: Any) -> Any:
    """Retire `null`, « », [] et {}. Zéro et faux restent : « 0 godet » est une réponse."""
    if isinstance(valeur, dict):
        propres = {k: _sans_vides(v) for k, v in valeur.items()}
        return {k: v for k, v in propres.items() if v not in (None, "", [], {})}
    if isinstance(valeur, list):
        return [_sans_vides(v) for v in valeur]
    return valeur


def _lot(lot: dict) -> dict:
    if lot.get("cloture"):
        return {**_garder(lot, _LOT_CLOS), "cloture": True}
    court = _garder(lot, _LOT)
    emplacement = lot.get("emplacement") or {}
    court["emplacement"] = _garder(emplacement, ("nom", "type_pepiniere"))
    court["action_suggeree"] = (lot.get("action_suggeree") or {}).get("libelle")
    echeances = lot.get("echeances") or {}
    court["echeances"] = {nom: e.get("libelle") for nom, e in echeances.items() if isinstance(e, dict)}
    court["raisons"] = list(dict.fromkeys(echeances.get("raisons") or []))
    suggestions = (lot.get("ou_mettre") or {}).get("suggestions") or []
    court["parcelles_avec_rangs_libres"] = [s.get("parcelle") for s in suggestions if s.get("rangs_libres")]
    return court


def _pepiniere(donnees: dict) -> dict:
    lots = sorted(donnees.get("lots") or [], key=lambda lot: bool(lot.get("cloture")))
    resume = dict(donnees.get("resume") or {})
    if isinstance(resume.get("prets_pour_le_plan"), dict):
        resume["prets_pour_le_plan"] = {k: v for k, v in resume["prets_pour_le_plan"].items()
                                        if k != "rangs_libres_par_parcelle"}
    pepinieres = [_garder(p, ("nom", "type_pepiniere")) for p in donnees.get("pepinieres") or []]
    return {**donnees, "lots": [_lot(lot) for lot in lots], "resume": resume, "pepinieres": pepinieres}


def _parcelle(parcelle: dict) -> dict:
    court = _garder(parcelle, _PARCELLE)
    disposition = parcelle.get("disposition") or {}
    rangs = disposition.get("rangs") or []
    court["rangs_occupes"] = [_garder(r, _RANG) for r in rangs if not r.get("libre")]
    court["numeros_rangs_libres"] = [r.get("numero") for r in rangs if r.get("libre")]
    return court


def _plan(donnees: dict) -> dict:
    parcelles = donnees.get("parcelles") or []
    return {**donnees,
            "parcelles": [_parcelle(p) for p in parcelles if p.get("actif", True)],
            "parcelles_inactives": [p.get("nom") for p in parcelles if not p.get("actif", True)]}


def _que_faire(donnees: dict) -> dict:
    """`aujourdhui` est la matière brute dont `gestes` est tiré, déjà trié par urgence."""
    return {k: v for k, v in donnees.items() if k != "aujourdhui"}


def _jour_meteo(jour: dict) -> dict:
    return {k: v for k, v in jour.items() if k not in ("wmo_code", "emoji", "horizon_jours")}


def _meteo(donnees: dict) -> dict:
    """`previsions` répète les premiers jours de `previsions_etendues` ; codes et pictos ne se lisent pas."""
    meteo = donnees.get("meteo")
    if not isinstance(meteo, dict):
        return donnees
    court = _jour_meteo(meteo)
    if court.get("previsions_etendues"):
        court.pop("previsions", None)
    for cle in ("previsions", "previsions_etendues"):
        if court.get(cle):
            court[cle] = [_jour_meteo(j) for j in court[cle]]
    return {**donnees, "meteo": court}


_VUES = {"voir_pepiniere": _pepiniere, "voir_plan": _plan, "que_faire_maintenant": _que_faire,
         "voir_meteo": _meteo}


def vue_du_modele(nom: str, contenu: str) -> str:
    """Le contenu à donner au modèle pour l'outil `nom`. Tout ce qui n'est pas une des grosses lectures, ou n'a
    pas la forme attendue (refus, message), est rendu tel quel."""
    vue = _VUES.get(nom)
    if vue is None:
        return contenu
    try:
        donnees = json.loads(contenu)
        if not isinstance(donnees, dict):
            return contenu
        return json.dumps(_sans_vides(vue(donnees)), ensure_ascii=False, separators=(",", ":"))
    except (ValueError, TypeError, AttributeError) as erreur:
        log.warning("[US-343] vue du modèle impossible pour %s : %s", nom, erreur)
        return contenu
