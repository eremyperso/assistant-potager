"""
app/services/compagnon/reponse_saison.py — Le jardinier envisage de planter / semer X [US-342]
==================================================================================================
Quand le jardinier envisage de planter ou de semer une culture, l'application écrit elle-même la réponse : la saison
ou le risque, la bonne fenêtre, son libre choix (le geste se note une fois fait, porteur 23/12/2026), puis la fiche de
sa zone, où en est la culture chez lui et la météo. C'est le MODÈLE qui déclare l'intention, par l'argument `envisage`
de son appel : la phrase n'est lue par aucune règle [Plan G2]. Tout le texte vient de `situation_culture`.

Module pur : ni base, ni réseau, ni modèle.
"""
from __future__ import annotations

import re
from typing import Optional

from unidecode import unidecode

from utils.date_utils import jour_dit

#: Ce que le modèle peut déclarer, et les actions du calendrier correspondantes.
ENVIES: dict[str, tuple[str, ...]] = {
    "planter": ("plantation",),
    "semer": ("semis_pepiniere", "semis_pleine_terre"),
    "semer_en_pepiniere": ("semis_pepiniere",),
    "semer_en_pleine_terre": ("semis_pleine_terre",),
}

#: Ces noms ne prennent pas la marque du pluriel dans « planter des … ».
_SANS_PLURIEL = {"ail", "persil", "basilic", "thym", "mache", "oseille", "ciboulette", "coriandre", "cresson"}
_PARTITIF = {"ail": "de l'ail", "oseille": "de l'oseille", "persil": "du persil", "basilic": "du basilic",
             "thym": "du thym", "cresson": "du cresson", "mache": "de la mâche", "ciboulette": "de la ciboulette",
             "coriandre": "de la coriandre"}
_MOIS_DE_FROID = {10, 11, 12, 1, 2, 3, 4}
SANS_SERRE_CHAUFFEE = ("Tu n'as pas de serre chauffée déclarée. Si tu en as une : « Plan », la parcelle, "
                       "« Caractéristiques », Pépinière « Chaude ».")
AVEC_SERRE_CHAUFFEE = ("Tu as une pépinière chaude déclarée : le référentiel ne couvre pas la culture sous serre "
                       "chauffée.")


def _simple(texte: str) -> str:
    return unidecode(texte or "").lower().replace("’", "'")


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


def _des(culture: str) -> str:
    """« des tomates », « de l'ail » : la forme qui suit « planter » ou « semer »."""
    partitif = _PARTITIF.get(_simple(culture.split(" ")[0]))
    if partitif:
        return partitif
    return "des " + _plusieurs(culture).removeprefix("de ").removeprefix("d'")


def _bonne_fenetre(visees: list[dict], planter: bool) -> str:
    """Toutes les fenêtres du geste envisagé : « plantation de mars à septembre »."""
    morceaux = []
    for f in visees:
        quoi = "plantation" if planter else f["geste"].lower().replace("semer", "semis")
        quand = str(f["fenetre"])
        if "," not in quand:
            if " à " not in quand:
                quand = f"en {quand}"
            else:
                quand = f"d'{quand}" if _simple(quand)[:1] in "ao" else f"de {quand}"
        else:
            quoi += " :"
        morceaux.append(f"{quoi} {quand}")
    return f"La bonne fenêtre : {' ; '.join(morceaux)}."


def risque(situation: dict, actions: tuple[str, ...]) -> Optional[str]:
    """Une ligne d'alerte quand le geste tombe hors de ses fenêtres ; `None` en saison ou sans fenêtre connue."""
    visees = [f for f in situation.get("fenetres") or [] if f.get("mois") and f.get("action") in actions]
    culture, jour = str(situation.get("culture") or ""), str(situation.get("date") or "")
    if not (visees and culture and len(jour) >= 7) or any(int(jour[5:7]) in f["mois"] for f in visees):
        return None
    planter = actions == ("plantation",)
    perte = "une mauvaise " + ("reprise" if planter else "levée")
    if int(jour[5:7]) in _MOIS_DE_FROID:
        perte = f"le gel et {perte}"
    return (f"Attention : ce n'est pas la saison pour {'planter' if planter else 'semer'} {_des(culture)}, "
            f"tu risques {perte}. {_bonne_fenetre(visees, planter)}")


def ecrire(situation: dict, actions: tuple[str, ...]) -> Optional[str]:
    """La réponse à un jardinier qui envisage de planter / semer, ou `None` quand la fiche ne permet pas de trancher (culture
    inconnue, geste sans fenêtre dans la zone)."""
    fenetres = [f for f in situation.get("fenetres") or [] if f.get("mois")]
    visees = [f for f in fenetres if f.get("action") in actions]
    culture, jour = str(situation.get("culture") or ""), str(situation.get("date") or "")
    if not (visees and culture and len(jour) >= 7):
        return None
    mois = int(jour[5:7])
    ouvertes = [f for f in visees if mois in f["mois"]]
    planter = actions == ("plantation",)
    verbe, nom, des = ("planter" if planter else "semer"), _plusieurs(culture), _des(culture)

    if ouvertes:
        comment = "" if planter else " " + " ou ".join(f["geste"].lower().removeprefix("semer ") for f in ouvertes)
        tete = [f"Oui, tu peux {verbe} {des} maintenant{comment}."]
    else:
        risque = "le gel et " if mois in _MOIS_DE_FROID else ""
        risque += f"une mauvaise {'reprise' if planter else 'levée'}"
        participe = "plantant" if planter else "semant"
        en = f"en les {participe}" if des.startswith("des ") else f"en {participe}"
        tete = [f"Ce n'est pas la saison pour {verbe} {des} : {en} maintenant, tu risques {risque}.",
                _bonne_fenetre(visees, planter),
                "Si tu le fais quand même, c'est ton choix. Je ne note rien tant que ce n'est pas fait."]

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


def en_bref(texte: str) -> str:
    """La réponse courte d'une fiche déjà écrite par `ecrire` : son premier bloc (le verdict, la fenêtre, le choix)."""
    return texte.split("\n\n")[0]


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
    jours = [j for j in meteo.get("jours") or [] if isinstance(j.get("temp_min"), (int, float))]
    if jours:
        ville = f" à {meteo['ville']}" if meteo.get("ville") else ""
        froid = min(jours, key=lambda j: j["temp_min"])
        # Le jour est dit : sans lui, le modèle relisait cette ligne dans le fil et donnait ce froid à demain.
        jour = f" {jour_dit(froid)}," if jour_dit(froid) else ""
        return [f"Météo{ville} : jusqu'à {str(froid['temp_min']).replace('.', ',')} °C{jour} au plus froid des "
                "prochains jours."]
    if "pas de localisation" in str(meteo.get("message") or ""):
        return ["Ton potager n'a pas de ville : je ne peux pas lire la météo."]
    return []
