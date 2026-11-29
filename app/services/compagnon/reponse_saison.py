"""
app/services/compagnon/reponse_saison.py — « Je voudrais planter / semer X » : oui ou non [US-342]
==================================================================================================

Quand le jardinier dit vouloir planter ou semer une culture, l'application écrit elle-même la réponse (décision du
porteur, 29/11/2026) : **oui** ou **non**, les informations de la fiche pour sa zone, où en est la culture chez lui,
et la météo. Rien ne vient du modèle : tout est lu dans le résultat de `situation_culture`. Aucune question, aucune
proposition de noter : un geste futur ne se note pas.

Module pur : ni base, ni réseau, ni modèle.
"""
from __future__ import annotations

import re
from typing import Optional

from unidecode import unidecode

_INTENTION = re.compile(
    r"\b(?:je (?:voudrais|veux|souhaite(?:rais)?|vais|peux|pourrais|compte)|j ?'?aimerais?|puis[- ]je|"
    r"(?:je|on) (?:peux|peut)|peut[- ]on|(?:est[- ]ce|c ?'?est) (?:le|encore le) (?:bon )?moment (?:de|pour))\b"
    r"[^.?!]{0,25}?\b(planter|semer)\b")
#: La demande vise une autre date, ou la manière de faire : la réponse « maintenant » serait fausse.
_AUTRE_QUESTION = re.compile(
    r"\bcomment\b|\bdemain\b|\bprochaine?\b|\bprintemps\b|\bete\b|\bautomne\b|\bhiver\b|"
    r"\b(?:janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre)\b")
_PEPINIERE = re.compile(r"\bpepiniere\b|\bgodets?\b|\bsous abri\b|\binterieur\b|\bbarquette")
_PLEINE_TERRE = re.compile(r"\bpleine terre\b|\ben place\b|\ben terre\b|\bdirectement\b")

#: Ces noms ne prennent pas la marque du pluriel dans « planter des … ».
_SANS_PLURIEL = {"ail", "persil", "basilic", "thym", "mache", "oseille", "ciboulette", "coriandre", "cresson"}
_MOIS_DE_FROID = {10, 11, 12, 1, 2, 3, 4}
_NOMS_DES_MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
                  "novembre", "décembre")
_LIEU_DU_SEMIS = {"semis_pepiniere": " (en pépinière)", "semis_pleine_terre": " (en pleine terre)"}
SANS_SERRE_CHAUFFEE = ("Tu n'as pas de serre chauffée déclarée. Si tu en as une : « Plan », la parcelle, "
                       "« Caractéristiques », Pépinière « Chaude ».")
AVEC_SERRE_CHAUFFEE = ("Tu as une pépinière chaude déclarée : le référentiel ne couvre pas la culture sous serre "
                       "chauffée.")


def _simple(texte: str) -> str:
    return unidecode(texte or "").lower().replace("’", "'")


def geste_voulu(phrase: str) -> Optional[tuple[str, ...]]:
    """Les actions du calendrier visées par « je voudrais planter / semer », ou `None` si la phrase demande autre
    chose."""
    texte = _simple(phrase)
    trouve = _INTENTION.search(texte)
    if not trouve or _AUTRE_QUESTION.search(texte):
        return None
    if trouve.group(1) == "planter":
        return ("plantation",)
    if _PEPINIERE.search(texte):
        return ("semis_pepiniere",)
    if _PLEINE_TERRE.search(texte):
        return ("semis_pleine_terre",)
    return ("semis_pepiniere", "semis_pleine_terre")


def culture_dite(phrase: str, culture: str) -> bool:
    """La phrase nomme cette culture (pluriel, accents et casse indifférents) : on ne répond que sur elle."""
    def mots(texte: str) -> str:
        return " " + " ".join(m.rstrip("sx") or m for m in re.findall(r"[a-z]+", _simple(texte))) + " "

    return mots(culture) in mots(phrase)


def _plusieurs(culture: str) -> str:
    premier, *reste = culture.split(" ")
    if _simple(premier) not in _SANS_PLURIEL and not premier.endswith(("s", "x")):
        premier += "x" if premier.endswith(("au", "eu", "ou")) and premier != "chou" else "s"
        premier = "choux" if premier == "chous" else premier
    nom = " ".join([premier, *reste])
    return f"d'{nom}" if _simple(nom)[:1] in "aeiouy" else f"de {nom}"


def _prochaine_fenetre(visees: list[dict], mois: int, planter: bool) -> Optional[str]:
    """Le premier mois à venir où l'un des gestes visés est ouvert."""
    for ecart in range(1, 12):
        suivant = (mois - 1 + ecart) % 12 + 1
        ouvertes = [f for f in visees if suivant in f["mois"]]
        if not ouvertes:
            continue
        lieu = "" if planter else _LIEU_DU_SEMIS.get(ouvertes[0].get("action"), "")
        quoi = "Prochaine plantation possible" if planter else "Prochain semis possible"
        return f"{quoi} : à partir de {_NOMS_DES_MOIS[suivant - 1]}{lieu}."
    return None


def ecrire(situation: dict, actions: tuple[str, ...]) -> Optional[str]:
    """La réponse à « je voudrais planter / semer », ou `None` quand la fiche ne permet pas de trancher (culture
    inconnue, geste sans fenêtre dans la zone)."""
    fenetres = [f for f in situation.get("fenetres") or [] if f.get("mois")]
    visees = [f for f in fenetres if f.get("action") in actions]
    culture, jour = str(situation.get("culture") or ""), str(situation.get("date") or "")
    if not (visees and culture and len(jour) >= 7):
        return None
    mois = int(jour[5:7])
    ouvertes = [f for f in visees if mois in f["mois"]]
    planter = actions == ("plantation",)
    verbe, nom = ("planter" if planter else "semer"), _plusieurs(culture)

    if ouvertes:
        comment = "" if planter else " " + " ou ".join(f["geste"].lower().removeprefix("semer ") for f in ouvertes)
        tete = [f"Oui, tu peux {verbe} {nom} maintenant{comment}."]
    else:
        risque = ("au gel, au froid et à une mauvaise " if mois in _MOIS_DE_FROID else "à une mauvaise ")
        risque += "reprise" if planter else "levée"
        tete = [f"Non, tu ne peux pas {verbe} {nom} maintenant.",
                f"{'Les planter' if planter else 'Les semer'} hors période les expose {risque}."]
        prochaine = _prochaine_fenetre(visees, mois, planter)
        if prochaine:
            tete.append(prochaine)

    zone = str(situation.get("zone_climatique") or "").split(" (")[0]
    fiche = situation.get("fiche") or {}
    lignes = [f"{culture.capitalize()}, zone {zone} :" if zone else f"{culture.capitalize()} :"]
    lignes += [f"- {f['geste']} : {f['fenetre']}" for f in fenetres]
    if fiche.get("recolte"):
        lignes.append(f"- Récolter : {fiche['recolte']}")
    if not planter and fiche.get("levee"):
        lignes.append(f"- Levée : {fiche['levee']}")
    if fiche.get("plantation_recolte") and any(f.get("action") == "plantation" for f in fenetres):
        lignes.append(f"- De la plantation à la récolte : {fiche['plantation_recolte']}")

    serre = []
    if not ouvertes and "serre_chauffee" in situation:
        serre = [AVEC_SERRE_CHAUFFEE if situation["serre_chauffee"] else SANS_SERRE_CHAUFFEE]
    bas = [*_chez_toi(situation, nom), *serre, *_meteo(situation)]
    return "\n\n".join(["\n".join(tete), "\n".join(lignes), "\n".join(bas)]).strip()


def _chez_toi(situation: dict, nom: str) -> list[str]:
    chez_toi = situation.get("chez_toi") or {}
    en_place = sorted({str(e["parcelle"]) for e in chez_toi.get("en_place") or [] if e.get("parcelle")})
    lots = [str(lot["lot"]) for lot in chez_toi.get("lots_pepiniere") or [] if lot.get("lot") is not None]
    lignes = []
    if en_place:
        lignes.append(f"Tu en as déjà au potager : {', '.join(en_place)}.")
    if chez_toi.get("lots_pepiniere"):
        lignes.append(f"Tu en as en pépinière{' : lot ' + ', '.join(lots) if lots else ''}.")
    return lignes or [f"Tu n'as pas {nom} au potager ni en pépinière."]


def _meteo(situation: dict) -> list[str]:
    meteo = situation.get("meteo_a_venir") or {}
    minimales = [j["temp_min"] for j in meteo.get("jours") or [] if isinstance(j.get("temp_min"), (int, float))]
    if minimales:
        ville = f" à {meteo['ville']}" if meteo.get("ville") else ""
        return [f"Météo{ville} : jusqu'à {str(min(minimales)).replace('.', ',')} °C au plus froid des prochains jours."]
    if "pas de localisation" in str(meteo.get("message") or ""):
        return ["Ton potager n'a pas de ville : je ne peux pas lire la météo."]
    return []
