"""
app/services/capacites/bilan.py — La capacité `voir_bilan_saison` [US-372]
=========================================================================

« Le bilan de mes pâtissons », « ce qui a le mieux marché cette année » : une seule capacité pour Gaston, les
assistants IA (MCP) et la commande `/bilan` du bot. La réponse est celle de
`app/services/bilan_reponse.py`, qui lit le service de la vue Saison (R3) : aucun chiffre ne vient d'un modèle (CA6).
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.services import bilan_reponse as svc_reponse
from app.services.capacites.lectures import _enveloppe, _texte
from app.services.capacites.registre import AppelCapacite, Capacite, RefusCapacite, enregistrer_capacite


def _voir_bilan_saison(db: Session, appel: AppelCapacite) -> dict:
    try:
        reponse = svc_reponse.repondre(db, appel.ctx, saison=_texte(appel.arguments, "saison"),
                                       culture=_texte(appel.arguments, "culture"),
                                       parcelle=_texte(appel.arguments, "parcelle"))
    except ValueError as exc:
        raise RefusCapacite(str(exc), "arguments")
    texte = reponse.pop("a_afficher")
    conseil = ""
    if reponse.get("conseils"):
        conseil = (" Après ta phrase, ajoute un court conseil tiré des seuls passages de `conseils`, sans aucun "
                   "chiffre ; n'ajoute rien qui n'y soit pas.")
    return _enveloppe({
        # En tête : un résultat trop long est coupé par la fin.
        "a_afficher": texte,
        "a_dire": ("`a_afficher` est le bilan calculé : le compagnon de l'application l'affiche lui-même, n'écris "
                   "alors qu'une courte phrase sans aucun chiffre ; ailleurs, recopie ses chiffres tels quels et "
                   "n'en calcule aucun." + conseil),
        **reponse,
    })


enregistrer_capacite(Capacite(
    nom="voir_bilan_saison", titre="Voir le bilan de saison",
    description=(
        "Lit le bilan d'une saison de culture : ce qui a été récolté, ce qui a le mieux marché, les pertes, les cultures "
        "à clore, et le bilan d'une culture (rendement, statut, manques) avec le lien vers sa carte. C'est l'outil "
        "de « le bilan de mes tomates » ou « qu'est-ce qui a le mieux marché » ; voir_statistiques mélange toutes "
        "les saisons. Lecture seule."
    ),
    proprietes={
        "saison": {"type": ["string", "integer"],
                   "description": ("La saison telle que le jardinier la dit (« cette année », « l'an dernier », "
                                   "« 2025 ») ; absente : l'année en cours. Ne calcule pas l'année toi-même.")},
        "culture": {"type": "string", "description": ("Une culture, seulement si le message en cours la désigne (par son nom ou en y renvoyant) ; "
                                   "une culture d'un échange précédent ne se reprend pas. Absente : la saison entière.")},
        "parcelle": {"type": "string", "description": "Nom d'une parcelle, pour ne garder qu'elle."},
    },
    executer=_voir_bilan_saison,
))
