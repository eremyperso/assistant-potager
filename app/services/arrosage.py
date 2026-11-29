"""[US-342] Quand arroser : la date du prochain arrosage, calculée par l'application (relecture du 28/11/2026).

Tous les chiffres de ce module ont été donnés par le porteur du produit ; aucun ne vient d'un modèle de langage.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from utils.culture_resolve import normaliser_culture

#: Une pluie, tombée ou prévue, compte comme un arrosage à partir de ce cumul sur la journée.
PLUIE_UTILE_MM = 2.0
#: Jours entre deux arrosages (au plus tôt, au plus tard), hors canicule, en toute saison.
FREQUENCES = {"élevé": (3, 5), "moyen": (7, 10), "faible": (15, 21)}
FREQUENCES_CANICULE = {"élevé": (1, 1), "moyen": (2, 3), "faible": (5, 7)}
CONSEILS_CANICULE = {
    "élevé": ("Priorité absolue : le feuillage fane vite et les salades ou radis montent en graines. Avec un gros "
              "paillage, tous les 2 jours suffisent."),
    "moyen": "Arrosage copieux au pied (évite le cul noir de la tomate et la chute des fleurs).",
    "faible": "Surveillance légère : n'arrosez que si le feuillage montre des signes de faiblesse.",
}
#: Les cultures citées par le porteur : le repli quand la fiche culture ne dit rien du besoin en eau.
BESOINS_PAR_DEFAUT = {
    "élevé": ("salade", "épinard", "radis", "chou", "courge", "céleri", "fraisier"),
    "moyen": ("tomate", "pomme de terre", "carotte", "haricot", "poivron", "courgette"),
    "faible": ("ail", "oignon", "échalote", "thym", "romarin", "pois"),
}
#: Ni la fiche ni la liste : le choix par défaut.
BESOIN_SUPPOSE = "moyen"
#: Canicule : seuils (nuit, jour) par zone climatique, borne basse ; 3 jours et 3 nuits d'affilée.
SEUILS_CANICULE = {"oceanique": (18, 31), "continental": (18, 31), "mediterraneen": (21, 34), "montagnard": (18, 32)}
JOURS_CANICULE = 3
#: Recul nécessaire pour retrouver la dernière eau d'un besoin faible.
JOURS_RECUL = max(hi for _, hi in FREQUENCES.values())

_MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
         "novembre", "décembre")


def cle_culture(nom: Optional[str]) -> str:
    """« Pommes de terre » et « pomme de terre » désignent la même culture."""
    return " ".join(m.rstrip("sx") or m for m in normaliser_culture(nom or "").split())


def besoin_en_eau(db: Session, culture: str) -> tuple[str, str]:
    """(besoin, origine) — origine : « fiche » (elle prime), « liste » ou « supposition »."""
    from app.services import attributs_culture as svc_attributs

    for nom in dict.fromkeys((culture, cle_culture(culture))):
        try:
            lus = svc_attributs.lire_attributs(db, nom)
        except LookupError:
            continue
        valeur = next((a.valeur for a in lus if a.cle == "besoin_eau"), None)
        if valeur in FREQUENCES:
            return valeur, "fiche"
    cle = cle_culture(culture)
    for besoin, cultures in BESOINS_PAR_DEFAUT.items():
        if cle in (cle_culture(c) for c in cultures):
            return besoin, "liste"
    return BESOIN_SUPPOSE, "supposition"


def en_canicule(jours: list[dict], zone: str) -> bool:
    """`jours` : {date, temp_min, temp_max}. Vrai si 3 jours consécutifs atteignent le seuil de nuit ET de jour."""
    nuit, jour = SEUILS_CANICULE.get(zone, SEUILS_CANICULE["oceanique"])
    chauds = sorted({
        date.fromisoformat(str(j["date"])[:10]) for j in jours
        if j.get("date") and j.get("temp_min") is not None and j.get("temp_max") is not None
        and j["temp_min"] >= nuit and j["temp_max"] >= jour
    })
    return any(chauds[i + JOURS_CANICULE - 1] - chauds[i] == timedelta(days=JOURS_CANICULE - 1)
               for i in range(len(chauds) - JOURS_CANICULE + 1))


def _en_clair(jour: date) -> str:
    return f"{'1er' if jour.day == 1 else jour.day} {_MOIS[jour.month - 1]}"


def prochain_arrosage(
    besoin: str, canicule: bool, aujourd_hui: date, *, pluies: dict[date, float], arrosage: Optional[date] = None,
    pluie_passee_lue: bool = True,
) -> dict:
    """La fenêtre du prochain arrosage, à partir de la dernière eau : arrosage, ou pluie utile tombée ou prévue.

    `pluies` : cumul par jour (mm), passé et à venir. Sans aucune eau connue et sans la pluie passée, pas de date.
    """
    utiles = [j for j, mm in pluies.items() if mm is not None and mm >= PLUIE_UTILE_MM]
    derniere = max([*utiles, *([arrosage] if arrosage else [])], default=None)
    if derniere is None and not pluie_passee_lue:
        return {"indisponible": "La pluie des derniers jours n'a pas pu être lue : pas de date."}
    mini, maxi = (FREQUENCES_CANICULE if canicule else FREQUENCES)[besoin]

    if derniere is None:
        debut = fin = aujourd_hui
        depuis = f"aucune eau utile connue depuis {JOURS_RECUL} jours"
    else:
        debut = max(derniere + timedelta(days=mini), aujourd_hui)
        fin = max(derniere + timedelta(days=maxi), aujourd_hui)
        if arrosage == derniere:
            depuis = f"arrosage du {_en_clair(derniere)}"
        else:
            depuis = (f"pluie {'prévue' if derniere >= aujourd_hui else 'tombée'} le {_en_clair(derniere)} "
                      f"({pluies[derniere]:g} mm)".replace(".", ","))

    # La réponse à « j'arrose ? » d'abord, la date ensuite (relecture du 28/11).
    if fin <= aujourd_hui:
        reponse = "Oui, arrose aujourd'hui"
    elif debut <= aujourd_hui:
        reponse = f"Oui, tu peux arroser aujourd'hui, au plus tard le {_en_clair(fin)}"
    else:
        if debut == fin:
            quand = f"le {_en_clair(fin)}"
        else:
            premier = debut.day if debut.month == fin.month and debut.day != 1 else _en_clair(debut)
            quand = f"entre le {premier} et le {_en_clair(fin)}"
        reponse = f"Non, pas nécessaire aujourd'hui. Prochain arrosage {quand}"

    phrase = f"{reponse} (dernière eau : {depuis})."
    if derniere is not None and derniere >= aujourd_hui and derniere != arrosage:
        phrase += " À revoir si cette pluie ne tombe pas."
    sortie = {
        "phrase": phrase, "du": debut.isoformat(), "au": fin.isoformat(), "besoin_en_eau": besoin,
        "frequence_jours": f"{mini} à {maxi}" if mini != maxi else str(mini), "canicule": canicule,
    }
    if canicule:
        sortie["conseil"] = CONSEILS_CANICULE[besoin]
    elif besoin == "faible":
        sortie["conseil"] = "Besoin faible : il n'est parfois pas nécessaire d'arroser du tout."
    return sortie
