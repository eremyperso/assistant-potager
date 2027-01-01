"""[US-269] Enregistrer un geste confirmé, quel que soit le canal.

Le chemin d'écriture des gestes vivait dans `app/bot/enregistrement.py`
(`_do_save_items`) et prenait un `Update` Telegram. Il est ici, sans objet
Telegram : des items structurés entrent (les dictionnaires produits par le
parseur et normalisés par le bot), un `ResultatEnregistrement` sort. Le canal
(bot aujourd'hui, PWA demain — levée d'A16, cadrage §4.6) n'a plus qu'à dire
ce résultat au jardinier.

Contrat repris tel quel du bot (aucun changement visible, CA2) :

* les avertissements de rotation/association sont évalués AVANT toute écriture
  (US-167 : sinon l'événement créé se compte comme son propre antécédent) ;
* une `mise_en_godet` passe toujours par `creer_evenement_godet` (bug id=351) ;
* le premier item refusé arrête la boucle : les précédents restent écrits (chaque
  événement est validé à part) et sont rendus dans `enregistres`, pour que le
  canal puisse le dire et éviter un doublon à la reprise ;
* l'item est enrichi de ce qui a RÉELLEMENT été enregistré (`contexte_semis`,
  `_lot_numero`) : le récapitulatif l'affiche (US-069, US-209).

La session est fournie par l'appelant, qui l'ouvre et la ferme. Une erreur
inattendue (base indisponible…) est remontée après un `rollback`.
"""
import logging
from dataclasses import dataclass, field
from typing import Callable, Optional

from sqlalchemy.orm import Session

from app.services import avertissements_plantation as svc_avertissements
from app.services import evenements as svc_evenements
from app.services.context import TenantContext
from utils.actions import normalize_action
from utils.date_utils import parse_date
from utils.reste_pieds import recolte_destructive
from utils.unites_implantation import libelle_unite
from utils.stock import godets_disponibles
from utils import parcelles as _parcelles

log = logging.getLogger("potager")

#: Résolution d'un nom de parcelle libre vers la `Parcelle` en base (ou None).
ResolveurParcelle = Callable[..., object]


def _resolveur_par_defaut(db: Session, nom: str, potager_id: Optional[int] = None):
    """La résolution de `utils.parcelles`, lue à l'appel (et non à l'import)."""
    return _parcelles.resolve_parcelle(db, nom, potager_id=potager_id)


@dataclass
class ResultatEnregistrement:
    """Ce que l'enregistrement a produit, à dire au jardinier par le canal.

    `enregistres` : (item enrichi, id de l'événement) dans l'ordre d'écriture.
    `erreur` : le refus du premier item non écrit (None si tout est écrit).
    `parcelle_inconnue` : le nom de la parcelle introuvable quand c'est la cause du refus.
    """
    enregistres: list[tuple[dict, int]] = field(default_factory=list)
    avertissements: list[str] = field(default_factory=list)
    erreur: Optional[str] = None
    parcelle_inconnue: Optional[str] = None
    #: [US-402] Rien n'a échoué : la culture était déjà terminée, `erreur` porte la réponse à donner.
    deja_fait: bool = False

    @property
    def signe(self) -> str:
        """Ce qui précède `erreur` : une croix pour un refus, une information quand c'était déjà fait."""
        return "ℹ️" if self.deja_fait else "❌"

    @property
    def complet(self) -> bool:
        """Vrai quand chaque item a été écrit (un geste de la file peut alors en sortir, US-224 / CA7)."""
        return self.erreur is None


def privilegier_le_nombre(db: Session, potager_id: Optional[int], items: list[dict]) -> None:
    """[US-402 / CA7] Comptée ET pesée, sur une culture dont la récolte arrache le pied : seul le nombre est
    gardé, le poids est laissé (le texte dit reste au carnet). Tomates, haricots et vivaces gardent les deux."""
    for item in items:
        if (item.get("poids_recolte") and item.get("culture")
                and recolte_destructive(db, item["culture"], potager_id)):
            item.pop("poids_recolte")
            item.pop("unite_poids", None)


def mesures(item: dict) -> list[dict]:
    """[US-402 / CA7] Sur les autres cultures, une récolte dite en poids ET en nombre s'écrit en deux événements (US-036 / CA3) : le
    poids pour le rendement, les pieds pour le reste. Le poids d'abord : la culture est encore en place."""
    if not item.get("poids_recolte"):
        return [item]
    pieds = {k: v for k, v in item.items() if k not in ("poids_recolte", "unite_poids")}
    return [{**pieds, "quantite": item["poids_recolte"], "unite": item.get("unite_poids") or "kg"}, pieds]


def texte_quantite(item: dict) -> str:
    """Ce qui est dit de la quantité d'un geste : « 6 pieds et 1.5 kg », « 3 bottes »."""
    morceaux = [f"{item['quantite']} {libelle_unite(item.get('unite'), _nombre(item['quantite']))}".strip()] \
        if item.get("quantite") is not None else []
    if item.get("poids_recolte"):
        morceaux.append(f"{item['poids_recolte']} {item.get('unite_poids') or 'kg'}")
    return " et ".join(morceaux)


def _nombre(valeur) -> Optional[float]:
    try:
        return float(valeur)
    except (TypeError, ValueError):
        return None


def _godets_manquants(db: Session, ctx: TenantContext, items: list[dict]) -> list[str]:
    """Une plantation qui dépasse les godets disponibles à sa date est enregistrée telle quelle,
    mais le jardinier est prévenu : l'excédent n'est rattaché à aucun lot. Rien à dire d'une
    variété qui n'a jamais été en godet (plants achetés ou donnés)."""
    messages: list[str] = []
    demandes: dict = {}
    for parsed in items:
        culture, variete = parsed.get("culture"), (parsed.get("variete") or "").strip()
        if normalize_action(parsed.get("action")) != "plantation" or not culture or not variete:
            continue
        try:
            quantite = int(float(parsed.get("quantite") or 0))
        except (TypeError, ValueError):
            continue
        jour = parse_date(parsed.get("date")).date()
        disponibles, existe = godets_disponibles(db, culture, variete, ctx.potager_id, jour)
        cle = (culture.lower(), variete.lower())
        reste = max(0, sum(plants for _, plants, _n in disponibles) - demandes.get(cle, 0))
        demandes[cle] = demandes.get(cle, 0) + quantite
        manque = quantite - reste
        if not existe or manque <= 0:
            continue
        lots = ", ".join(f"lot n° {n} : {plants}" for _, plants, n in disponibles if n is not None)
        messages.append(
            f"⚠️ Pépinière : {quantite} {culture} {variete} à planter, "
            f"{reste} en godet au {jour.strftime('%d/%m')}{f' ({lots})' if lots else ''}. "
            f"{manque} sans lot : vérifiez vos godets."
        )
    return messages


def evaluer_avertissements(
    db: Session,
    ctx: TenantContext,
    items: list[dict],
    resoudre: ResolveurParcelle = _resolveur_par_defaut,
) -> list[str]:
    """[US-167 / CA1, CA10] Avertissements de rotation/association des plantations et semis d'un lot.

    À appeler AVANT toute écriture, sur l'historique tel qu'il était avant cette
    sauvegarde : appelé après, l'événement tout juste créé apparaîtrait comme son
    propre antécédent dans `rotation.evaluer_rotation` (faux conflit auto-référentiel,
    constaté en production le 02/09/2026).
    """
    messages: list[str] = _godets_manquants(db, ctx, items)
    for parsed in items:
        if normalize_action(parsed.get("action")) not in svc_avertissements.ACTIONS_DECLENCHANT_AVERTISSEMENT:
            continue
        nom_parcelle = parsed.get("parcelle")
        if not nom_parcelle:
            continue
        parcelle = resoudre(db, nom_parcelle, potager_id=ctx.potager_id)
        if parcelle is None:
            continue
        messages.extend(
            svc_avertissements.evaluer_avertissements_plantation(db, ctx, parcelle.id, parsed.get("culture"))
        )
    return messages


def enregistrer_gestes(
    db: Session,
    ctx: TenantContext,
    items: list[dict],
    texte: str,
    resoudre: ResolveurParcelle = _resolveur_par_defaut,
) -> ResultatEnregistrement:
    """[US-269 / CA1] Écrit les gestes confirmés `items` (dictionnaires structurés) pour `texte`.

    Aucun objet Telegram : le canal fournit la session, le contexte du potager et,
    s'il le souhaite, sa résolution de parcelle (`resoudre`). Le blocage d'une
    parcelle introuvable reste décidé par la validation centrale de
    `creer_evenement_confirme` (US-049) ; la résolution ici ne sert qu'à construire
    l'événement avec le bon `parcelle_id`.
    """
    resultat = ResultatEnregistrement()
    try:
        privilegier_le_nombre(db, ctx.potager_id, items)
        resultat.avertissements = evaluer_avertissements(db, ctx, items, resoudre)

        for parsed in items:
            nom_parcelle = parsed.get("parcelle")
            parcelle_obj = resoudre(db, nom_parcelle, potager_id=ctx.potager_id) if nom_parcelle else None
            try:
                if normalize_action(parsed.get("action")) == "mise_en_godet":
                    event = svc_evenements.creer_evenement_godet(db, ctx, parsed, texte)
                else:
                    # [US-402 / CA8] Lu avant l'écriture : ensuite, la récolte serait déjà déduite.
                    ecart = svc_evenements.ecart_de_recolte(db, ctx, parsed, parcelle_obj)
                    event, parcelle_ecrite = None, parcelle_obj
                    for mesure in mesures(parsed):
                        if event is not None:   # la seconde mesure suit la première, même culture
                            mesure.update(variete=event.variete, _culture_choisie=event.source_evenement_ids)
                            parcelle_ecrite = event.parcelle_rel or parcelle_obj
                            parsed["_evenement_poids"] = event.id
                        event = svc_evenements.creer_evenement_confirme(db, ctx, mesure, texte, parcelle_ecrite)
                        for cle in ("action", "culture", "variete", "unite"):
                            if cle in mesure and not (cle == "unite" and parsed.get("poids_recolte")):
                                parsed[cle] = mesure[cle]
                    if ecart:
                        resultat.avertissements.append(ecart)
                    fin = svc_evenements.annonce_fin_de_recolte(db, ctx, event)
                    if fin:
                        resultat.avertissements.append(fin)
            except svc_evenements.ParcelleInconnueError as e:
                db.rollback()
                log.warning(f"⚠️ PARCELLE INCONNUE : {nom_parcelle!r} — sauvegarde bloquée")
                resultat.erreur = str(e)
                resultat.parcelle_inconnue = nom_parcelle
                return resultat
            except svc_evenements.EvenementInvalideError as e:
                # Filet de sécurité final : l'état du potager a pu changer entre la
                # confirmation et l'écriture.
                db.rollback()
                log.warning(f"❌ ÉVÉNEMENT INVALIDE (écriture) : {e} | texte={texte!r}")
                resultat.erreur = str(e)
                resultat.deja_fait = isinstance(e, svc_evenements.CultureDejaSoldeeError)
                return resultat
            parsed["contexte_semis"] = event.contexte_semis
            if event.numero_lot is not None:
                parsed["_lot_numero"] = event.numero_lot
            resultat.enregistres.append((parsed, event.id))
            log.info(f"💾 [US-269] geste enregistré : id={event.id} | action={parsed.get('action')!r} "
                     f"| culture={parsed.get('culture')!r} | potager={ctx.potager_id}")
    except Exception:
        db.rollback()
        raise
    return resultat
