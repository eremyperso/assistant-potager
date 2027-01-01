"""
app/services/evenements.py — CRUD et requêtes sur Evenement [US-041 / US-042]
-----------------------------------------------------------------------
Centralise tous les accès directs à la table `evenements` auparavant
dispersés dans bot.py et main.py.

[US-042] Toutes les requêtes de lecture filtrent désormais par
`ctx.potager_id`, et toute création d'événement fixe `potager_id` sur la
ligne créée. Les accès par id (`db.get`) sont suivis d'une vérification
d'appartenance au tenant courant — un id d'un autre potager renvoie
None/False, jamais la donnée.

[US-095 / CA5] Ce module est aussi le **point unique d'invalidation** du cache
de réponses : toute écriture d'événement — création, correction, suppression,
déplacement, libération de parcelle — appelle `_invalider_cache()` avant son
commit. C'est la raison pour laquelle bot.py et main.py n'ont rien à savoir du
cache : quel que soit le chemin emprunté pour enregistrer un geste, les
réponses que ce geste contredit tombent avec lui.
"""
import logging
from datetime import date, datetime, timedelta
from typing import Optional

from sqlalchemy import func, not_, or_, and_, select
from sqlalchemy.orm import Session, selectinload

from app.services.compagnon import actions_menees as svc_actions_menees  # [US-261]
from app.services import contexte_semis as svc_contexte_semis
from app.services.context import TenantContext
from app.services.permissions import require_role, require_potager_non_archive
from database.models import Evenement, Parcelle
from llm.parseur_deterministe import ORIGINE_LLM
from utils.actions import normalize_action
from utils.date_utils import SOURCE_MODELE_INCERTAIN, SOURCE_PRESUMEE, parse_date
from utils.parcelles import resolve_parcelle
from utils.reste_pieds import est_en_pieds
from utils.unites_implantation import (
    UNITE_ML,
    UNITE_POQUETS,
    normaliser_unite_implantation,
    unite_implantation_dans_texte,
)
from utils.stock import (
    get_type_organe,
    _find_plantation_sources,
    lots_candidats_mise_en_godet,
    lots_pepiniere_du_couple,
    lot_pepiniere_par_semis,
    lot_pepiniere_par_numero,   # [US-241]
    calcul_lots_pepiniere,
    calcul_godets_par_culture,
    calcul_stock_par_variete,
    stock_actif_variete,
    graines_restantes,   # [US-212]
)

log = logging.getLogger("potager")


class EvenementInvalideError(Exception):
    """[US-049] Classe de base — levée par `valider_evenement` quand un événement ne
    respecte pas les invariants métier du potager. Les appelants (bot.py, main.py)
    attrapent cette exception et la traduisent en message utilisateur — jamais de
    sauvegarde silencieuse d'un événement invalide, quel que soit le chemin
    d'écriture emprunté. Deux sous-classes distinctes pour permettre à l'appelant
    d'appliquer un traitement différent (blocage dur vs correction assistée) sans
    avoir à réévaluer lui-même la règle qui a échoué."""


class CultureInconnueError(EvenementInvalideError):
    """Culture jamais introduite dans le potager (aucun semis/plantation/mise en
    godet) — aucun scénario légitime, blocage dur systématique."""

    def __init__(self, culture: str):
        self.culture = culture
        super().__init__(
            f"Aucune trace de « {culture} » dans ce potager (aucun semis, aucune "
            f"plantation, aucune mise en godet enregistrée)."
        )


class ParcelleInconnueError(EvenementInvalideError):
    """Un nom de parcelle a été fourni mais ne résout vers aucune parcelle réelle du
    potager — distinct de `ParcelleIncoherenteError` (parcelle réelle, mais culture/
    variété jamais associée à elle)."""

    def __init__(self, nom_parcelle: str):
        self.nom_parcelle = nom_parcelle
        super().__init__(f"La parcelle « {nom_parcelle} » n'existe pas dans votre potager.")


class ParcelleNonPepiniereError(EvenementInvalideError):
    """[US-210 / CA2] Une mise en godet nomme une parcelle qui n'est pas une pépinière :
    seuls les emplacements de pépinière reçoivent des godets."""

    def __init__(self, nom_parcelle: str):
        self.nom_parcelle = nom_parcelle
        super().__init__(
            f"« {nom_parcelle} » n'est pas une pépinière : seule une pépinière peut recevoir des godets."
        )


class DeplacementRefuseError(EvenementInvalideError):
    """[US-211 / CA3, CA4 ; US-241 / CA4, CA5] Un déplacement de lot que le potager ne
    peut pas porter : lot introuvable, destination absente / ordinaire / identique à
    l'origine, quantité nulle, négative ou supérieure aux godets de l'origine, graines
    déplacées en nombre. Le message dit pourquoi."""


class DestinationManquanteError(DeplacementRefuseError):
    """[US-241 / CA12] Déplacement déposé sans destination (« Ranger dans… ») : le bot la
    demande par boutons. Partout ailleurs, c'est un refus comme un autre.

    `pepinieres` : les pépinières proposables (id, nom), hors l'origine."""

    def __init__(self, message: str, pepinieres: list[dict]):
        self.pepinieres = pepinieres
        super().__init__(message)


class OrigineAmbigueError(EvenementInvalideError):
    """[US-241 / CA3, CA9] Le lot est réparti entre plusieurs pépinières et le geste ne dit
    pas d'où viennent les godets. Le bot propose les origines par boutons, avec le nombre
    de godets de chacune ; aucune n'est choisie à la place du jardinier (A41 en suspens).

    `origines` : la répartition du lot (`repartition_godets`)."""

    def __init__(self, ref: str, origines: list[dict]):
        self.origines = origines
        detail = ", ".join(f"{o.get('nom') or 'emplacement non renseigné'} ({o['godets']})" for o in origines)
        super().__init__(f"{ref} est réparti ({detail}) : d'où viennent les godets ?")


class QuantiteManquanteError(EvenementInvalideError):
    """[US-224, US-342] Semis, perte de godet, vente ou mise en terre écrite sans nombre.

    Un tel événement ne fait bouger aucun stock (les sorties se calculent avec
    `int(quantite or 0)`) et ne rafraîchit pas le lot : le godet « perdu » reste en
    stock, le lot reste candidat à l'alerte « oublié ». Constaté le 14/10/2026 sur la
    perte de godet #596 déposée depuis la file. Refusé à la CRÉATION seulement :
    corriger la date d'un ancien événement sans quantité reste possible."""

    def __init__(self, action: str, culture: Optional[str] = None):
        self.action = action
        self.culture = culture
        verbe = {
            "perte_godet": "perdus", "vendu": "vendus", "plantation": "mis en terre",
            "mise_en_godet": "repiqués en godet", "levee": "levés",
        }.get(
            action, "concernés",
        )
        if action == "semis":   # [US-342] graines, sachets, mètres : pas forcément des plants
            super().__init__(
                "Quelle quantité as-tu semée ? Sans nombre, le semis ne peut pas être suivi — "
                "redites la phrase avec la quantité (graines, plants, sachets, mètres)."
            )
            return
        if action == "levee":   # [US-212] un comptage, pas un mouvement de stock
            super().__init__(
                "Combien de plants ont levé ? Une levée sans nombre ne dit rien — "
                "redites la phrase avec le nombre de plants levés."
            )
            return
        super().__init__(
            f"Combien de plants ont été {verbe} ? Sans nombre, le stock ne peut pas être "
            "mis à jour — redites la phrase avec le nombre de plants."
        )


class StockLotInsuffisantError(EvenementInvalideError):
    """[US-224] Une perte, une vente ou une mise en terre réclame plus de godets que ce
    qu'il en reste dans LE lot cité. Le contrôle agrégé par culture
    (`StockInsuffisantError`) ne le voit pas : deux lots de la même culture se
    masquent mutuellement, et l'excédent était alors imputé silencieusement à un
    autre lot (`_allouer` retombe en FIFO)."""

    def __init__(self, action: str, numero_lot: Optional[int], quantite: float, stock: float):
        self.action = action
        self.numero_lot = numero_lot
        self.quantite = quantite
        self.stock = stock
        lot = f"Le lot n° {numero_lot}" if numero_lot is not None else "Ce lot"
        super().__init__(
            f"{lot} n'a plus que {int(stock)} godet(s) : {int(quantite)} est impossible. "
            "Corrigez le nombre."
        )


class ClotureRefuseeError(EvenementInvalideError):
    """[US-216 / CA8] Une clôture de lot que le potager ne peut pas porter : lot
    introuvable ou déjà soldé. Le message dit pourquoi — rien n'est enregistré."""


class LeveeRefuseeError(EvenementInvalideError):
    """[US-212 / CA4] Une levée que le potager ne peut pas porter : lot introuvable,
    clôturé, ou sans semis rattaché. Le message dit pourquoi — rien n'est enregistré."""


class LeveeHorsPepiniereError(LeveeRefuseeError):
    """[US-212 / CA4] « Les carottes ont levé » : aucun lot de pépinière ne correspond,
    c'est un semis en pleine terre. Ce n'est pas une levée de lot — le bot propose de la
    noter en observation (hors périmètre de la levée)."""


class FinCultureRefuseeError(EvenementInvalideError):
    """[US-320] Une fin de culture sans rien à terminer : aucune culture de ce nom n'est
    en place là où elle est dite. Rien n'est enregistré."""


class CultureDejaSoldeeError(FinCultureRefuseeError):
    """[US-402] « C'est fini » sur une culture déjà terminée : ni erreur ni second geste, une réponse qui
    dit depuis quand. `str(e)` est cette réponse."""


class PositionRangRefuseeError(EvenementInvalideError):
    """[US-326 / CA5, P4] « au rang 3 » impossible : rang inexistant, pas de parcelle,
    pépinière, ou rang déjà posé par une autre culture sans longueur de parcelle
    pour le partager. Rien n'est enregistré ; le message dit quoi faire."""


class FinCultureAmbigueError(EvenementInvalideError):
    """[US-320] « Les tomates sont finies » alors que des tomates sont en place dans
    plusieurs parcelles : terminer partout effacerait des cultures sans le dire.
    Le message cite les parcelles ; il suffit de redire le geste avec l'une d'elles."""

    def __init__(self, culture: str, parcelles: list[str]):
        self.culture = culture
        self.parcelles = parcelles
        super().__init__(
            f"Des {culture} sont en place dans plusieurs parcelles ({', '.join(parcelles)}) : "
            f"laquelle terminer ? Par exemple « fin de culture des {culture} sur {parcelles[0]} »."
        )


class ParcelleIncoherenteError(EvenementInvalideError):
    """Culture/variété sans historique sur la parcelle précise citée, alors que la
    culture existe bien ailleurs dans le potager — peut légitimement être corrigée
    (ex: sélection assistée de la bonne parcelle) plutôt que bloquée sèchement."""

    def __init__(self, culture: str, variete: Optional[str], parcelle_nom: str):
        self.culture = culture
        self.variete = variete
        self.parcelle_nom = parcelle_nom
        label = f"{culture} {variete}" if variete else culture
        super().__init__(f"Aucune trace de « {label} » sur « {parcelle_nom} ».")


class CultureManquanteError(EvenementInvalideError):
    """[fix bug id=351] Action qui porte structurellement sur une culture précise
    (semis/plantation/mise_en_godet/recolte/perte/perte_godet/vendu) mais sans
    culture fournie — l'événement n'a aucun sens (ex: une "mise en godet" de rien,
    cas réel où Groq avait renvoyé culture=null malgré variete="gourmand"
    présente). Volontairement PAS étendue aux actions "zone" (observation,
    paillage, arrosage, désherbage, taille, tuteurage, fertilisation, binage...)
    qui s'appliquent légitimement à une parcelle entière sans viser une culture
    précise — une règle globale casserait ces usages."""

    def __init__(self, action: str):
        self.action = action
        super().__init__(
            f"Impossible d'enregistrer une action « {action} » sans préciser de culture."
        )


class LotGrainesEpuiseesError(EvenementInvalideError):
    """[fix garde-fou graines du lot] Une mise en godet solderait plus de graines
    qu'il n'en reste sur son lot de semis parent.

    Complète `TauxGerminationImpossibleError`, qui ne contrôle qu'UN lot de godet
    isolé (`nb_plants_godets > nb_graines_semees` du même événement) et laisse donc
    passer le cumul : un lot de 10 graines dont 6 sont déjà soldées accepte encore
    10 plants de plus, aboutissant à 16 graines soldées sur 10 semées. US-065/CA4
    avait identifié ce cas mais le SIGNALE seulement en lecture (`incoherence_saisie`) ;
    ce garde-fou empêche d'en créer de nouveaux. Blocage dur : aucun scénario
    biologique ne permet de tirer d'un lot plus de graines qu'il n'en contenait.

    Le contrôle ne s'applique qu'aux godets rattachés à un lot dont la quantité
    semée est connue — un semis sans quantité ne permet aucune déduction, et rien
    ne doit être bloqué sur une information absente.
    """

    def __init__(self, semis_id: int, graines_demandees: int, graines_restantes: int, graines_semees: int):
        self.semis_id = semis_id
        self.graines_demandees = graines_demandees
        self.graines_restantes = graines_restantes
        self.graines_semees = graines_semees
        super().__init__(
            f"Ce lot de semis (#{semis_id}, {graines_semees} graines semées) n'a plus que "
            f"{graines_restantes} graine(s) en germination : impossible d'en solder "
            f"{graines_demandees} de plus. Vérifiez le lot choisi ou la quantité saisie."
        )


class AucunLotDisponibleError(EvenementInvalideError):
    """[fix garde-fou graines du lot] Des lots de semis existent pour cette culture,
    mais aucun n'a assez de graines en germination pour porter ce repiquage.

    Sans cette règle, l'épuisement de tous les lots produisait l'effet pervers
    inverse de celui recherché : plus aucun lot candidat → plus aucun rattachement
    → plus rien à contrôler, et la mise en godet passait *orpheline*, sans le
    moindre signalement. Le potager sait pourtant que tous les lots sont soldés.

    Ne s'applique QUE si au moins un lot de pépinière existe pour le couple
    (culture, variété). Aucun semis du tout reste un cas légitime — plants achetés
    en jardinerie, bouture, don — et continue de produire un godet sans parent.
    """

    def __init__(self, culture: str, variete: Optional[str], graines_demandees: int, meilleur_reste: int):
        self.culture = culture
        self.variete = variete
        self.graines_demandees = graines_demandees
        self.meilleur_reste = meilleur_reste
        label = f"{culture} {variete}" if variete else culture
        if meilleur_reste <= 0:
            detail = "tous vos lots de semis sont entièrement soldés"
        else:
            detail = f"le lot le mieux fourni n'a plus que {meilleur_reste} graine(s) en germination"
        super().__init__(
            f"Aucun lot de semis de « {label} » ne peut fournir {graines_demandees} plant(s) : "
            f"{detail}. Enregistrez d'abord le semis correspondant, ou corrigez la quantité."
        )


class LotIndetermineError(EvenementInvalideError):
    """[fix garde-fou graines du lot] Plusieurs lots de semis peuvent porter ce
    repiquage, et aucun n'a été désigné.

    Le jardinier est le seul à savoir de quelle barquette viennent ses plants :
    aucune heuristique ne peut trancher. Enregistrer un godet sans parent « en
    attendant » rouvrirait la porte que `AucunLotDisponibleError` ferme — des lots
    existent et sont capables, seul le choix manque. Le bot pose la question avant
    d'en arriver là (menu inline) ; cette erreur protège les autres canaux et le cas
    où le choix a été escamoté.
    """

    def __init__(self, culture: str, variete: Optional[str], nb_lots: int):
        self.culture = culture
        self.variete = variete
        self.nb_lots = nb_lots
        label = f"{culture} {variete}" if variete else culture
        super().__init__(
            f"{nb_lots} lots de semis de « {label} » peuvent recevoir ce repiquage : "
            f"précisez lequel, il ne peut pas être deviné."
        )


class LotSemisInconnuError(EvenementInvalideError):
    """[fix rattachement lot godet] Un lot de semis a été explicitement désigné pour
    une mise en godet, mais l'identifiant ne correspond à aucun semis du potager
    courant — menu inline expiré, événement supprimé entre-temps, ou identifiant
    d'un autre tenant. Jamais de rattachement silencieux à un autre lot : le lien
    semis → godet porte tout l'avancement de la pépinière (US-065)."""

    def __init__(self, semis_id: int):
        self.semis_id = semis_id
        super().__init__(
            f"Le lot de semis #{semis_id} n'existe pas (ou plus) dans ce potager."
        )


class TauxGerminationImpossibleError(EvenementInvalideError):
    """[fix bug id=355] Une mise en godet ne peut jamais produire plus de plants
    repiqués qu'il n'y avait de graines semées à l'origine (taux de réussite > 100%
    impossible biologiquement) — cas réel : "30 fèves sur 5 graines" enregistré
    tel quel, sans aucun garde-fou, affichant un taux de 600% de réussite. Blocage
    dur : il n'existe aucun scénario légitime où nb_plants_godets > nb_graines_semees."""

    def __init__(self, nb_plants_godets: int, nb_graines_semees: int):
        self.nb_plants_godets = nb_plants_godets
        self.nb_graines_semees = nb_graines_semees
        super().__init__(
            f"{nb_plants_godets} plants en godet pour seulement {nb_graines_semees} "
            f"graines semées : taux de réussite > 100%, impossible."
        )


class UniteImplantationRefuseeError(EvenementInvalideError):
    """[US-199 / CA4] Un poquet ou un mètre de rang pour un geste de pépinière
    (mise en godet, perte de godet, semis en pépinière). Ces gestes se comptent en
    plants : le Plan n'a ni poquet ni rang à dessiner pour un godet, et accepter
    l'unité en silence fausserait le stock de la pépinière. Blocage dur."""

    def __init__(self, action: str, unite: str):
        self.action = action
        self.unite = unite
        refusee = "poquets" if unite == UNITE_POQUETS else "mètres de rang"
        if action == "semis":
            geste, attendu = "semis en pépinière", "des graines (« 30 graines »)"
        elif action == "mise_en_godet":
            geste, attendu = "mise en godet", "des plants (« 4 plants »)"
        else:
            geste, attendu = "perte de godet", "des plants (« 2 plants »)"
        super().__init__(
            f"Un {geste} ne se compte pas en {refusee} : il se compte en {attendu}."
        )


class CultureTermineeError(EvenementInvalideError):
    """[US-320 / E10] Une récolte datée après la fin de culture, là où la culture n'a pas
    été replantée ni ressemée depuis. `parcelle_nom` None : terminée partout."""

    def __init__(self, culture: str, fin, jour, parcelle_nom: Optional[str] = None,
                 ailleurs: Optional[list[str]] = None):
        self.culture = culture
        self.fin = fin
        self.parcelle_nom = parcelle_nom
        self.ailleurs = ailleurs or []
        ou = f"sur « {parcelle_nom} »" if parcelle_nom else "partout où elle était en place,"
        suite = f" Elle est encore en place sur : {', '.join(self.ailleurs)}." if self.ailleurs else ""
        super().__init__(
            f"La culture « {culture} » est terminée {ou} depuis le {fin:%d/%m/%Y} : "
            f"une récolte du {jour:%d/%m/%Y} ne peut pas y être notée.{suite} "
            "Si la récolte a eu lieu avant, précisez sa date ; "
            "si la culture a été replantée, notez d'abord la plantation."
        )


class StockInsuffisantError(EvenementInvalideError):
    """[fix contrôle quantité perte][INC-009] Une perte (jardin ou godet) ou une
    récolte DESTRUCTIVE (culture végétative, en pièces) réclame plus de plants
    que ce qu'il reste réellement en stock pour cette culture/variété dans ce
    potager. Sans ce garde-fou, le geste pouvait être enregistré pour une
    quantité qui dépasse ce qui existe (ex: perte de 5 navets « jaune » alors que
    seuls 2 plants « jaune » sont encore actifs au jardin, ou récolte de 50
    salades alors qu'il n'en reste que 23 en place), ou même pour une variété
    totalement absente du potager. Blocage dur, même logique que les autres
    garde-fous de quantité de ce module (LotGrainesEpuiseesError,
    TauxGerminationImpossibleError) : aucun scénario légitime ne permet de
    retirer plus de plants qu'il n'en reste.

    [INC-009] Une récolte REPRODUCTRICE (tomate, courgette...) ne consomme pas
    le pied — elle n'est jamais soumise à ce contrôle — et une récolte PESÉE
    (kg/g/mg) n'est pas un décompte de pieds : voir l'appel dans
    `valider_evenement`."""

    def __init__(self, action: str, culture: str, variete: Optional[str], quantite: float, stock_disponible: float):
        self.action = action
        self.culture = culture
        self.variete = variete
        self.quantite = quantite
        self.stock_disponible = stock_disponible
        label = f"{culture} {variete}" if variete else culture
        lieu = "en godet" if action == "perte_godet" else "au jardin"
        verbe = "Récolte" if action == "recolte" else "Perte"
        super().__init__(
            f"{verbe} de {quantite:g} « {label} » impossible : il n'y a que "
            f"{stock_disponible:g} plant(s) {lieu} actuellement dans ce potager."
        )


def _stock_disponible_perte(
    db: Session, ctx: TenantContext, action_norm: str, culture: str, variete: Optional[str]
) -> float:
    """[fix contrôle quantité perte]Stock actif utilisable pour valider
    une perte : godets en pépinière pour `perte_godet`, plants actifs au jardin
    pour `perte`. Somme sur toutes les
    variétés si `variete` n'est pas précisé — un geste non qualifié porte sur
    l'ensemble du stock de la culture, pas sur une seule variété."""
    if action_norm == "perte_godet":
        rows = calcul_godets_par_culture(db, culture, potager_id=ctx.potager_id)
        stock_ligne = lambda r: r.get("stock_residuel_godet") or 0
    else:
        rows = calcul_stock_par_variete(db, culture, potager_id=ctx.potager_id)
        stock_ligne = stock_actif_variete
    if variete:
        variete_lower = variete.strip().lower()
        rows = [r for r in rows if (r.get("variete") or "").strip().lower() == variete_lower]
    return sum(stock_ligne(r) for r in rows)


# [US-049] Actions qui introduisent légitimement une nouvelle culture dans le potager
# (identique à _ACTIONS_SOURCE historique de bot.py) — exemptées de la validation,
# c'est justement leur rôle de faire exister la culture pour la première fois.
_ACTIONS_SOURCE_CULTURE = {"semis", "plantation", "mise_en_godet", "vendu", "perte_godet", "deplacement", "cloture_lot", "levee"}

# [fix bug id=351] Actions pour lesquelles une culture est structurellement
# obligatoire — sans elle l'événement ne décrit rien d'exploitable. Sur-ensemble
# de _ACTIONS_SOURCE_CULTURE (+ recolte, perte) : ces deux-là présupposent aussi
# une culture déjà en place, donc passent par la suite de valider_evenement au
# lieu d'un simple retour anticipé, mais doivent tout autant être rejetées si
# culture est vide plutôt que silencieusement laissées passer.
_ACTIONS_CULTURE_OBLIGATOIRE = _ACTIONS_SOURCE_CULTURE | {"recolte", "perte", "fin_culture"}   # [US-320]

# [US-224] Gestes dont le nombre est obligatoire à la création (règle 9 de
# `valider_evenement`) : sorties de pépinière et mise en terre, sans quoi le stock ne
# bouge pas ; [US-342] semis, sans quoi le lot naît vide et se lit « en retard »
# (#720 et #721, relecture du 28/11). `mise_en_godet` a le
# sien (`nb_plants_godets`, contrôlé dans `creer_evenement_godet`) ; `deplacement` et
# `cloture_lot` portent sur le lot entier, sans quantité par construction.
_ACTIONS_QUANTITE_OBLIGATOIRE = {"perte_godet", "vendu", "plantation", "semis"}


def semis_en_pleine_terre(contexte_semis: Optional[str], parcelle: Optional[Parcelle]) -> bool:
    """[US-402 / CA20, CA23] Ce semis est-il fait en place ? Dit « pleine terre », ou sur une parcelle
    qui n'est pas une pépinière. Sans lieu ni contexte : on ne le sait pas, la réponse est non."""
    if contexte_semis is not None:
        return contexte_semis == svc_contexte_semis.CONTEXTE_PLEINE_TERRE
    return parcelle is not None and not parcelle.est_pepiniere


def quantite_a_demander(db: Session, ctx: TenantContext, item: dict, texte: str = "") -> bool:
    """[US-021 / CA9 ; US-402 / CA6, CA20, CA23] La quantité manque-t-elle à ce geste, avant de le
    proposer ? Une récolte, une plantation ou un semis en pépinière la demandent ; un semis en pleine
    terre, jamais : on sème à la volée sans compter. Une seule règle pour le bot, la PWA et Gaston."""
    action = normalize_action(item.get("action"))
    if action not in ("recolte", "semis", "plantation") or item.get("quantite"):
        return False
    if action != "semis":
        return True
    parcelle = resolve_parcelle(db, item["parcelle"], potager_id=ctx.potager_id) if item.get("parcelle") else None
    return not semis_en_pleine_terre(svc_contexte_semis.contexte_depuis_saisie(item, texte), parcelle)


def refuser_unite_implantation_en_pepiniere(
    action_norm: Optional[str],
    unite: Optional[str],
    texte: Optional[str],
    contexte_semis: Optional[str],
    parcelle: Optional[Parcelle],
) -> None:
    """[US-199 / CA4] Règle 6 de `valider_evenement`. Pure : aucun accès à la base."""
    if action_norm in ("mise_en_godet", "perte_godet"):
        en_pepiniere = True
    elif action_norm == "semis":
        en_pepiniere = (
            contexte_semis == svc_contexte_semis.CONTEXTE_PEPINIERE
            or bool(parcelle is not None and parcelle.est_pepiniere)
        )
    else:
        return
    if not en_pepiniere:
        return
    detectee = normaliser_unite_implantation(unite, action_norm) or unite_implantation_dans_texte(
        texte, action_norm
    )
    if detectee in (UNITE_POQUETS, UNITE_ML):
        raise UniteImplantationRefuseeError(action_norm, detectee)


def _lot_deplacement_epuise(lot: dict) -> bool:
    return lot.get("stock_residuel_godet", 0) <= 0 and graines_restantes(lot) <= 0   # [US-212] des levés à repiquer restent un lot


def evenements_pepiniere_sans_quantite(db: Session, ctx: TenantContext) -> list[Evenement]:
    """[US-224, US-342] Semis et événements de pépinière écrits sans nombre, du plus récent au
    plus ancien — LECTURE SEULE, pour qu'ils soient corrigés à la main (`/corriger`).

    Ce sont les événements d'avant la règle 9 : une perte de godet, une vente ou une
    mise en terre sans `quantite`, une mise en godet sans `nb_plants_godets`. Rien
    n'est corrigé automatiquement : le nombre réel n'est connu que du jardinier, et
    aucune valeur n'est inventée. [US-402 / CA20] Un semis en pleine terre sans quantité est
    complet : il n'y figure pas.
    """
    en_place = and_(
        Evenement.type_action == "semis",
        or_(func.coalesce(Evenement.contexte_semis, "") == svc_contexte_semis.CONTEXTE_PLEINE_TERRE,
            and_(Evenement.contexte_semis.is_(None), Evenement.parcelle_id.isnot(None),
                 Parcelle.est_pepiniere.isnot(True))),
    )
    sans_nombre = or_(
        and_(
            Evenement.type_action.in_(sorted(_ACTIONS_QUANTITE_OBLIGATOIRE)),
            Evenement.quantite.is_(None), not_(en_place),
        ),
        and_(Evenement.type_action == "mise_en_godet", Evenement.nb_plants_godets.is_(None)),
    )
    return (
        db.query(Evenement).outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.potager_id == ctx.potager_id, sans_nombre)
        .order_by(Evenement.date.desc(), Evenement.id.desc())
        .all()
    )


def lots_deplacables(db: Session, ctx: TenantContext, culture: str, variete: Optional[str] = None) -> list[dict]:
    """[US-211 / CA3] Lots de pépinière EN COURS d'une culture (et variété si dite) —
    ceux qu'un déplacement peut viser. Un lot dont tous les plants sont sortis (plantés,
    vendus, perdus) n'a plus rien à déplacer."""
    from utils.culture_resolve import normaliser_culture
    cible = normaliser_culture(culture or "")
    retenus = []
    for lot in calcul_lots_pepiniere(db, None, potager_id=ctx.potager_id):
        if normaliser_culture(lot.get("culture") or "") != cible:
            continue
        if variete and (lot.get("variete") or "").strip().lower() != variete.strip().lower():
            continue
        if _lot_deplacement_epuise(lot):
            continue
        retenus.append(lot)
    return retenus


def designer_lot(
    db: Session, ctx: TenantContext, parsed: dict, refus: type,
    *, quel_lot: str, rien_a_faire: str, refus_sans_lot: Optional[type] = None,
) -> dict:
    """[US-211 / CA3 ; US-212 / CA2] Désigne LE lot qu'un geste de pépinière vise — une
    seule règle, partagée par le déplacement, la clôture et la levée.

    Dans l'ordre : le numéro cité (déjà résolu en `origine_graines_id` par
    `lots_pepiniere.resoudre_references`), sinon la culture (et la variété si dite) quand
    UN SEUL lot en cours correspond. Plusieurs lots lèvent `LotIndetermineError` : le bot
    pose la question par boutons avant de revenir ici. Un numéro inconnu ou contredit
    (`_alerte_lot`) est un refus, jamais un rattachement deviné.

    `refus` est la classe d'erreur du geste ; `quel_lot` la question quand ni lot ni
    culture ne sont dits ; `rien_a_faire` la fin de « Aucun lot de X en cours… : » ;
    `refus_sans_lot`, si fournie, remplace `refus` quand AUCUN lot de la culture n'est en
    pépinière (la levée y distingue le semis en pleine terre).
    """
    if parsed.get("_alerte_lot"):
        raise refus(
            parsed["_alerte_lot"].replace(
                "Confirmez pour enregistrer sans lot, ou annulez.",
                "Rien n'est enregistré : redites la phrase avec le bon numéro.",
            ).replace("*", "")
        )

    semis_id = _to_int(parsed.get("origine_graines_id"))
    culture = (parsed.get("culture") or "").strip()
    variete = (parsed.get("variete") or "").strip() or None
    if semis_id is not None:
        lot = lot_pepiniere_par_semis(db, semis_id, potager_id=ctx.potager_id)
        if lot is None:
            raise LotSemisInconnuError(semis_id)
        return lot
    if not culture:
        raise refus(quel_lot)
    candidats = lots_deplacables(db, ctx, culture, variete)
    if not candidats:
        label = f"{culture} {variete}" if variete else culture
        raise (refus_sans_lot or refus)(f"Aucun lot de « {label} » en cours en pépinière : {rien_a_faire}.")
    if len(candidats) > 1:
        raise LotIndetermineError(culture, variete, len(candidats))
    return candidats[0]


def resoudre_lot_deplacement(db: Session, ctx: TenantContext, parsed: dict, parcelle: Optional[Parcelle] = None) -> dict:
    """[US-211 / CA3, CA4] Désigne le lot d'un déplacement et contrôle sa destination.

    Mute `parsed` : `origine_graines_id` (semis du lot), culture, variété et
    `_lot_numero` sont posés d'après le lot retenu. Retourne le lot.

    Le lot est désigné par son numéro (déjà résolu en `origine_graines_id` par
    `lots_pepiniere.resoudre_references`) ou par sa culture et sa variété ; plusieurs
    lots possibles lèvent `LotIndetermineError` (le bot pose la question avant), aucun
    lève `DeplacementRefuseError`. La destination doit être une pépinière différente
    de l'emplacement courant du lot.

    [US-241] Avec une `quantite`, seule une partie des godets part (CA1) : depuis
    l'origine dite (`parcelle_origine_id`, ou `parcelle_origine` par son nom), sinon
    depuis l'unique pépinière où le lot a des godets ; un lot déjà réparti sans origine
    dite lève `OrigineAmbigueError` (CA3). La quantité ne dépasse pas les godets de
    l'origine (CA4) et ne porte jamais sur des graines (CA5). Tous les godets d'un lot
    d'un seul tenant : c'est un déplacement entier, la quantité est retirée (CA1). Sans
    destination, `DestinationManquanteError` porte les pépinières proposables (CA12).
    Mute aussi `parcelle_origine_id`, `quantite`, `unite`, `_emplacement_origine` et
    `_origine_non_renseignee` (CA13).
    """
    lot = designer_lot(
        db, ctx, parsed, DeplacementRefuseError,
        quel_lot="Quel lot déplacer ? Citez son numéro (« le lot 119 ») ou sa culture.",
        rien_a_faire="rien à déplacer",
    )

    numero = lot.get("numero_lot")
    nom_lot = f"{lot['culture']} {lot['variete']}" if lot.get("variete") else lot["culture"]
    ref = f"Le lot {numero} ({nom_lot})" if numero is not None else f"Le lot de {nom_lot}"
    if _lot_deplacement_epuise(lot):
        raise DeplacementRefuseError(f"{ref} n'a plus de plants en pépinière : rien à déplacer.")

    courant = lot.get("emplacement") or {}
    origine = courant   # le lot entier part de son emplacement courant (US-210)
    quantite = _to_float(parsed.get("quantite"))
    if quantite is not None:
        if quantite <= 0 or quantite != int(quantite):
            raise DeplacementRefuseError(
                f"{ref} : un déplacement chiffré compte des godets, au moins 1. Rien n'est enregistré."
            )
        if not lot.get("repartition_godets"):
            raise DeplacementRefuseError(
                f"{ref} n'a encore aucun godet : un déplacement chiffré ne porte que sur des godets. "
                "Les graines suivent le lot entier — redites la phrase sans nombre."
            )
        origine = origine_des_godets(db, ctx, parsed, lot, ref)
        dispo = int(origine["godets"])
        if int(quantite) > dispo:
            raise DeplacementRefuseError(
                f"{ref} n'a que {dispo} godet{'s' if dispo > 1 else ''} {_a_l_emplacement(origine)} : "
                "rien n'est enregistré."
            )
        if not lot.get("reparti") and int(quantite) == dispo:
            # [CA1] Tous les godets d'un lot d'un seul tenant : c'est le lot entier.
            log.info("[US-241 / CA1] %s : %d godets = tout le lot, déplacement entier", ref, dispo)
            parsed["quantite"] = None
            parsed["unite"] = None
            quantite = None
            origine = courant
        else:
            parsed["quantite"] = int(quantite)
            parsed["unite"] = "godets"

    nom_destination = parsed.get("parcelle")
    if parcelle is None and nom_destination:
        parcelle = resolve_parcelle(db, nom_destination, potager_id=ctx.potager_id)
        if parcelle is None:
            from utils.parcelles import resolve_pepiniere_par_type
            parcelle = resolve_pepiniere_par_type(db, nom_destination, ctx.potager_id)
        if parcelle is None:
            from utils.parcelles import get_all_parcelles
            pepinieres = [p.nom for p in get_all_parcelles(db, potager_id=ctx.potager_id) if p.est_pepiniere]
            suite = (
                "Pépinières de votre potager : " + ", ".join(f"« {n} »" for n in pepinieres) + "."
                if pepinieres else
                "Ce potager n'a encore déclaré aucune pépinière : une parcelle doit être marquée "
                "pépinière pour recevoir un lot."
            )
            raise DeplacementRefuseError(
                f"La parcelle « {nom_destination} » n'existe pas dans votre potager. {suite}"
            )
    parsed["origine_graines_id"] = lot["semis_id"]
    parsed["culture"] = lot["culture"]
    parsed["variete"] = lot.get("variete")
    if numero is not None:
        parsed["_lot_numero"] = numero
    parsed["_emplacement_origine"] = origine.get("nom")
    # [US-241 / CA13] Un lot dont l'emplacement n'a jamais été dit se déplace quand même ;
    # le récapitulatif le dit, sans deviner d'où il vient.
    parsed["_origine_non_renseignee"] = origine.get("parcelle_id") is None and not origine.get("nom")
    if quantite is not None:
        parsed["parcelle_origine_id"] = origine.get("parcelle_id")

    if parcelle is None:
        from utils.parcelles import get_all_parcelles
        exclue = origine.get("parcelle_id") if (quantite is not None or not lot.get("reparti")) else None
        proposables = [
            {"id": p.id, "nom": p.nom}
            for p in get_all_parcelles(db, potager_id=ctx.potager_id)
            if p.est_pepiniere and p.id != exclue
        ]
        raise DestinationManquanteError(
            f"{ref} va où ? Nommez la pépinière de destination (« au châssis froid »).", proposables,
        )
    if not parcelle.est_pepiniere:
        raise DeplacementRefuseError(
            f"« {parcelle.nom} » n'est pas une pépinière : un déplacement ne va que vers une "
            "pépinière. Mettre des plants en terre s'enregistre comme une plantation."
        )
    if quantite is not None:
        if origine.get("parcelle_id") is not None and origine["parcelle_id"] == parcelle.id:
            raise DeplacementRefuseError(
                f"Ces godets du {ref[3:]} sont déjà dans « {parcelle.nom} » : rien n'est enregistré."
            )
    elif (
        not lot.get("reparti")
        and courant.get("parcelle_id") is not None and courant["parcelle_id"] == parcelle.id
    ):
        # Un lot réparti peut, lui, être regroupé entier là où est déjà une partie.
        raise DeplacementRefuseError(
            f"{ref} est déjà dans « {parcelle.nom} » : rien n'est enregistré."
        )

    parsed["parcelle"] = parcelle.nom
    log.info(
        "[US-211 / US-241] Déplacement du lot %s (%s) : %s %s → %s",
        numero if numero is not None else lot.get("lot_id"), nom_lot,
        f"{int(quantite)} godets de" if quantite is not None else "lot entier,",
        origine.get("nom"), parcelle.nom,
    )
    return lot


def _a_l_emplacement(origine: dict) -> str:
    """« en « Serre » », ou « sans emplacement renseigné » — pour les messages de refus."""
    return f"en « {origine['nom']} »" if origine.get("nom") else "sans emplacement renseigné"


def _resoudre_pepiniere_dite(db: Session, ctx: TenantContext, nom: str) -> Optional[Parcelle]:
    """Une pépinière dite par son nom ou par son type (« le châssis »), comme la destination."""
    parcelle = resolve_parcelle(db, nom, potager_id=ctx.potager_id)
    if parcelle is None:
        from utils.parcelles import resolve_pepiniere_par_type
        parcelle = resolve_pepiniere_par_type(db, nom, ctx.potager_id)
    return parcelle


def origine_des_godets(db: Session, ctx: TenantContext, parsed: dict, lot: dict, ref: str) -> dict:
    """[US-241 / CA3, CA9] L'entrée de `lot["repartition_godets"]` d'où partent les godets
    d'un geste : déplacement chiffré, plantation, perte ou vente.

    Dans l'ordre : l'origine choisie ou déposée (`parcelle_origine_id` présent dans
    `parsed`, None valant « emplacement non renseigné »), sinon l'origine dite par son nom
    (`parcelle_origine`), sinon l'unique pépinière où le lot a des godets. Un lot réparti
    sans origine dite lève `OrigineAmbigueError` : le jardinier choisit, rien n'est deviné
    (A41 en suspens). Une origine où le lot n'a aucun godet est un refus motivé.
    """
    repartition = lot.get("repartition_godets") or []
    if "parcelle_origine_id" in parsed:
        voulu = _to_int(parsed.get("parcelle_origine_id"))
    elif parsed.get("parcelle_origine"):
        dite = _resoudre_pepiniere_dite(db, ctx, parsed["parcelle_origine"])
        if dite is None:
            raise DeplacementRefuseError(
                f"La pépinière « {parsed['parcelle_origine']} » n'existe pas dans votre potager."
            )
        voulu = dite.id
    elif len(repartition) == 1:
        return repartition[0]
    else:
        log.info("[US-241 / CA3] %s réparti : origine demandée (%d pépinières)", ref, len(repartition))
        raise OrigineAmbigueError(ref, repartition)

    for entree in repartition:
        if entree.get("parcelle_id") == voulu:
            return entree
    ou = " ; ".join(
        f"{e['godets']} {_a_l_emplacement(e)}" for e in repartition
    ) or "aucun godet"
    raise DeplacementRefuseError(
        f"{ref} n'a aucun godet à cet endroit : ses godets sont {ou}. Rien n'est enregistré."
    )


#: [US-241 / CA9] Gestes qui RETIRENT des godets d'un lot.
_SORTIES_DE_GODETS = ("plantation", "perte_godet", "vendu")


def controler_origine_sortie(db: Session, ctx: TenantContext, parsed: dict) -> Optional[dict]:
    """[US-241 / CA9] Une plantation, une perte ou une vente qui puise dans un lot RÉPARTI
    entre plusieurs pépinières doit dire d'où viennent ses godets. Arbitrage A41 en
    suspens : aucune règle d'attribution n'est appliquée à la place du jardinier.

    Le lot est celui que le geste cite (numéro, ou semis pour une perte ou une vente),
    sinon l'unique lot de la culture (et variété) qui a des godets. Lève
    `OrigineAmbigueError` (le bot propose les origines par boutons) quand ce lot est
    réparti et que `parcelle_origine_id` manque — un geste déposé depuis une étiquette
    de l'écran Parcours la porte déjà. Retourne le lot réparti, ou None si rien n'est à
    demander. Lecture seule.
    """
    if normalize_action(parsed.get("action")) not in _SORTIES_DE_GODETS or "parcelle_origine_id" in parsed:
        return None
    lot = None
    numero = _to_int(parsed.get("_lot_numero"))
    semis_id = _to_int(parsed.get("origine_graines_id"))
    if numero is not None:
        lot = lot_pepiniere_par_numero(db, numero, potager_id=ctx.potager_id)
    elif semis_id is not None:
        lot = lot_pepiniere_par_semis(db, semis_id, potager_id=ctx.potager_id)
    elif parsed.get("culture"):
        candidats = [
            l for l in lots_deplacables(db, ctx, parsed["culture"], parsed.get("variete"))
            if (l.get("stock_residuel_godet") or 0) > 0
        ]
        lot = candidats[0] if len(candidats) == 1 else None
    if lot is None or not lot.get("reparti"):
        return None
    numero = lot.get("numero_lot")
    nom_lot = f"{lot['culture']} {lot['variete']}" if lot.get("variete") else lot["culture"]
    ref = f"Le lot {numero} ({nom_lot})" if numero is not None else f"Le lot de {nom_lot}"
    origine_des_godets(db, ctx, parsed, lot, ref)   # lève OrigineAmbigueError
    return lot


def resoudre_lot_cloture(db: Session, ctx: TenantContext, parsed: dict) -> dict:
    """[US-216 / CA8] Désigne le lot d'une clôture et fige ce qu'elle solde.

    Mute `parsed` : `origine_graines_id` (semis du lot), culture, variété, `quantite`
    (godets restants), `nb_graines_semees` (graines non levées) et `_lot_numero`.
    Retourne le lot.

    Clôturer, c'est solder DÉFINITIVEMENT le lot entier — godets et graines, levées
    ou non. Les nombres sont relus ICI, à la confirmation : le lot a pu bouger depuis
    le dépôt du geste, et c'est ce qu'il reste à cet instant qui est soldé. Un lot
    déjà soldé est refusé : une clôture qui ne solde rien n'a pas de sens.
    """
    lot = designer_lot(
        db, ctx, parsed, ClotureRefuseeError,
        quel_lot="Quel lot clôturer ? Citez son numéro (« le lot 119 »).",
        rien_a_faire="rien à clôturer",
    )

    numero = lot.get("numero_lot")
    nom_lot = f"{lot['culture']} {lot['variete']}" if lot.get("variete") else lot["culture"]
    ref = f"Le lot {numero} ({nom_lot})" if numero is not None else f"Le lot de {nom_lot}"
    if lot.get("cloture"):
        raise ClotureRefuseeError(f"{ref} est déjà clôturé : rien n'est enregistré.")
    if _lot_deplacement_epuise(lot):
        raise ClotureRefuseeError(f"{ref} n'a plus rien en pépinière : rien à clôturer.")
    # [US-362] Une clôture datée du passé solde ce qui reste : elle ne peut pas précéder
    # un geste déjà noté sur le lot.
    quand = str(parsed.get("date") or "")[:10]
    dernier = str(lot.get("date_dernier_geste") or "")[:10]
    if quand and dernier and quand < dernier:
        en_clair = "/".join(reversed(dernier.split("-")))
        raise ClotureRefuseeError(
            f"{ref} a un geste noté le {en_clair} : la clôture ne peut pas être datée d'avant. Rien n'est enregistré."
        )

    parsed["origine_graines_id"] = lot["semis_id"]
    parsed["culture"] = lot["culture"]
    parsed["variete"] = lot.get("variete")
    parsed["quantite"] = lot["stock_residuel_godet"]
    parsed["unite"] = "plants"
    parsed["nb_graines_semees"] = graines_restantes(lot)
    if numero is not None:
        parsed["_lot_numero"] = numero
    log.info(
        "[US-216] Clôture du lot %s (%s) : %s godet(s) et %s graine(s) soldés",
        numero if numero is not None else lot.get("lot_id"), nom_lot,
        lot["stock_residuel_godet"], graines_restantes(lot),
    )
    return lot


def resoudre_lot_levee(db: Session, ctx: TenantContext, parsed: dict) -> dict:
    """[US-212 / CA2, CA3, CA4] Désigne le lot d'une levée et relit ce qu'elle dit de lui.

    Mute `parsed` : `origine_graines_id` (semis du lot), culture, variété, unité
    (« plants »), `_lot_numero`, `_alertes_levee` (liste de phrases pour le
    récapitulatif) et `_lot_levee` (graines semées, comptage précédent, taux, moyenne de
    la culture). Retourne le lot.

    Un « sur 48 » qui ne correspond pas aux graines semées du lot est SIGNALÉ, jamais
    corrigé (comme l'incohérence de lot d'US-065). Plus de levés que de graines semées est
    en revanche REFUSÉ : le taux de levée et les ratios en aval n'ont plus de sens.

    Lève `LeveeHorsPepiniereError` quand aucun lot de pépinière ne correspond à la
    culture dite (semis en pleine terre), `LeveeRefuseeError` pour un lot clôturé ou sans
    semis rattaché, `LotIndetermineError` quand plusieurs lots correspondent.
    """
    # [US-320 / E4] Une levée dite sur une parcelle de pleine terre (« les fèves ont levé
    # sur la planche centrale ») valide l'étape « Levé » d'un semis direct : elle ne vise
    # aucun lot de pépinière.
    parcelle_dite = (
        resolve_parcelle(db, parsed["parcelle"], potager_id=ctx.potager_id)
        if parsed.get("parcelle") else None
    )
    if parcelle_dite is not None and not parcelle_dite.est_pepiniere:
        semis = semis_pleine_terre_pour_levee(db, ctx, parsed)
        if semis is None:
            raise LeveeRefuseeError(
                f"Je ne trouve aucun semis de {parsed.get('culture') or 'cette culture'} "
                f"sur « {parcelle_dite.nom} » : rien n'a pu lever."
            )
        return _levee_pleine_terre(db, parsed, semis)
    try:
        lot = designer_lot(
            db, ctx, parsed, LeveeRefuseeError,
            quel_lot="Quel lot compter ? Citez son numéro (« levée du lot 128 : 40 ») ou sa culture.",
            rien_a_faire="rien à compter",
            refus_sans_lot=LeveeHorsPepiniereError,
        )
    except LeveeHorsPepiniereError:
        # [US-320 / E4] « Les carottes ont levé » : aucun lot de pépinière, mais un
        # semis en pleine terre — c'est sa levée. Sans semis direct non plus, le refus
        # d'US-212 reste (le bot propose une observation).
        semis = semis_pleine_terre_pour_levee(db, ctx, parsed)
        if semis is None:
            raise
        return _levee_pleine_terre(db, parsed, semis)

    numero = lot.get("numero_lot")
    nom_lot = f"{lot['culture']} {lot['variete']}" if lot.get("variete") else lot["culture"]
    ref = f"Le lot {numero} ({nom_lot})" if numero is not None else f"Le lot de {nom_lot}"
    if lot.get("sans_semis_rattache") or lot.get("semis_id") is None:
        raise LeveeRefuseeError(
            f"{ref} n'a pas de semis rattaché : une levée se note sur un lot issu d'un semis."
        )
    if lot.get("cloture"):
        raise LeveeRefuseeError(f"{ref} est clôturé : on ne compte plus sa levée.")

    leves = _to_int(parsed.get("quantite"))
    graines = int(lot.get("graines_semees") or 0)
    sur = _to_int(parsed.get("nb_graines_semees"))
    alertes: list[str] = []
    if sur is not None and graines > 0 and sur != graines:
        alertes.append(
            f"⚠️ Vous dites « sur {sur} », mais ce lot compte {graines} graines semées. "
            "Je garde votre nombre de levés tel quel : vérifiez."
        )
    if leves is not None and graines > 0 and leves > graines:
        raise LeveeRefuseeError(
            f"{leves} levés pour {graines} graines semées : c'est impossible. "
            f"Comptez au plus {graines}."
        )

    parsed["origine_graines_id"] = lot["semis_id"]
    parsed["culture"] = lot["culture"]
    parsed["variete"] = lot.get("variete")
    parsed["unite"] = "plants"
    parsed["_alertes_levee"] = alertes
    parsed["_lot_levee"] = {
        "graines_semees": graines,
        "nb_leves_avant": lot.get("nb_leves"),
        "taux": round(leves / graines * 100) if leves is not None and graines > 0 else None,
        "moyenne": lot.get("moyenne_levee_culture"),
        "culture": lot["culture"],
    }
    if numero is not None:
        parsed["_lot_numero"] = numero
    log.info(
        "[US-212] Levée du lot %s (%s) : %s levé(s) sur %s semée(s)%s",
        numero if numero is not None else lot.get("lot_id"), nom_lot, leves, graines,
        " — terminée" if parsed.get("levee_terminee") else "",
    )
    return lot


def semis_pleine_terre_pour_levee(db: Session, ctx: TenantContext, parsed: dict) -> Optional[Evenement]:
    """[US-320 / E4] Le semis en pleine terre dont une levée est dite : même culture (et
    variété si dite), parcelle de pleine terre (celle dite si elle l'est), le plus récent
    à la date du geste. None s'il n'y en a aucun."""
    culture = (parsed.get("culture") or "").strip().lower()
    if not culture:
        return None
    q = (
        db.query(Evenement)
        .join(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.type_action == "semis")
        .filter(func.lower(Evenement.culture) == culture)
        .filter(Parcelle.est_pepiniere.isnot(True))
        .filter(Evenement.potager_id == ctx.potager_id)
    )
    variete = (parsed.get("variete") or "").strip().lower()
    if variete:
        q = q.filter(func.lower(Evenement.variete) == variete)
    if parsed.get("parcelle"):
        parcelle = resolve_parcelle(db, parsed["parcelle"], potager_id=ctx.potager_id)
        if parcelle is None:
            return None
        q = q.filter(Evenement.parcelle_id == parcelle.id)
    # parse_date rend minuit du jour dit (aujourd'hui sans date) : tout le jour compte.
    q = q.filter(Evenement.date < parse_date(parsed.get("date")) + timedelta(days=1))
    return q.order_by(Evenement.date.desc(), Evenement.id.desc()).first()


def _levee_pleine_terre(db: Session, parsed: dict, semis: Evenement) -> dict:
    """[US-320 / E4] Relie la levée à son semis direct. Mute `parsed` comme une levée de
    lot (`origine_graines_id`, culture, variété) et y pose la parcelle du semis. Le nombre
    de levés reste facultatif : en pleine terre, constater la levée EST le geste."""
    parsed["origine_graines_id"] = semis.id
    parsed["culture"] = semis.culture
    parsed["variete"] = semis.variete
    if not parsed.get("parcelle"):
        parcelle = db.get(Parcelle, semis.parcelle_id)
        parsed["parcelle"] = parcelle.nom if parcelle is not None else None
    if parsed.get("quantite") is not None:
        parsed["unite"] = "plants"
    parsed["_levee_pleine_terre"] = True
    parsed["_alertes_levee"] = []
    log.info("[US-320] Levée d'un semis en pleine terre : semis id=%s (%s)", semis.id, semis.culture)
    return {
        "pleine_terre": True, "semis_id": semis.id, "culture": semis.culture,
        "variete": semis.variete, "parcelle_id": semis.parcelle_id, "numero_lot": None,
    }


def lignes_en_place(
    db: Session, ctx: TenantContext, culture: str, variete: Optional[str] = None,
    parcelle: Optional[Parcelle] = None, date_ref=None,
) -> list[dict]:
    """[US-320] Les lignes d'occupation en place d'une culture (variété et parcelle si
    dites), chacune avec son `parcelle` (nom, None si non localisée) — lues dans
    `calcul_occupation_parcelles`, la lecture du Plan : une fin de culture ne retire
    jamais autre chose que ce que le Plan montre. [US-402] Une ligne au reste inconnu y est,
    avec son `etat_reste` et sans nombre de pieds."""
    from utils.parcelles import calcul_occupation_parcelles

    occupation = calcul_occupation_parcelles(db, date_ref=date_ref, potager_id=ctx.potager_id)
    culture_l = culture.strip().lower()
    variete_l = (variete or "").strip().lower()
    lignes = []
    for nom_parcelle, cultures in occupation.items():
        if parcelle is not None and nom_parcelle != parcelle.nom:
            continue
        for ligne in cultures:
            if (ligne.get("culture") or "").strip().lower() != culture_l:
                continue
            if variete_l and (ligne.get("variete") or "").strip().lower() != variete_l:
                continue
            if (ligne.get("nb_plants") or 0) <= 0 and not ligne.get("etat_reste"):
                continue
            lignes.append({**ligne, "parcelle": nom_parcelle})
    return lignes


def _lignes_visees(
    db: Session, ctx: TenantContext, culture: str, variete: Optional[str], parcelle: Optional[Parcelle], jour=None,
) -> list[dict]:
    """[US-402] Les lignes en place dont une récolte ou une perte peut venir : celles de sa variété,
    sinon celles qui n'en portent pas."""
    lignes = lignes_en_place(db, ctx, culture, None, parcelle, date_ref=jour)
    voulue = (variete or "").strip().lower()
    if not voulue:
        return lignes
    return ([l for l in lignes if (l.get("variete") or "").strip().lower() == voulue]
            or [l for l in lignes if not (l.get("variete") or "").strip()])


def _reste_inconnu(
    db: Session, ctx: TenantContext, culture: str, variete: Optional[str], parcelle: Optional[Parcelle],
) -> bool:
    """[US-402 / CA9] Le nombre de pieds en terre n'est pas connu : rien ne plafonne une perte. Un semis
    en graines garde son plafond (on ne perd pas plus de pieds que de graines semées)."""
    return any(
        l.get("etat_reste") or not (est_en_pieds(l["unite"]) or l["unite"] == "graines")
        for l in _lignes_visees(db, ctx, culture, variete, parcelle)
    )


def ecart_de_recolte(db: Session, ctx: TenantContext, item: dict, parcelle: Optional[Parcelle]) -> Optional[str]:
    """[US-402 / CA8] À lire AVANT l'écriture d'une récolte comptée en pieds : ce que le carnet disait qu'il
    restait, quand elle en sort davantage. La récolte est notée quand même ; None sans écart, ou si le
    reste n'était pas connu."""
    from utils import reste_pieds

    culture, quantite = (item.get("culture") or "").strip(), _to_float(item.get("quantite"))
    if normalize_action(item.get("action")) != "recolte" or not culture or not quantite:
        return None
    if not est_en_pieds(item.get("unite")) or not reste_pieds.recolte_destructive(db, culture, ctx.potager_id):
        return None
    jour = parse_date(item.get("date"))
    lignes = _lignes_visees(db, ctx, culture, item.get("variete"), parcelle, jour.date())
    if lignes:
        if any(l.get("etat_reste") or not est_en_pieds(l["unite"]) for l in lignes):
            return None
        reste = sum(float(l["nb_plants"]) for l in lignes)
    else:
        voulue = (item.get("variete") or "").strip().lower()
        closes = [
            c for c in reste_pieds.lire_cycles(db, ctx.potager_id, datetime.combine(jour.date(), datetime.max.time()), culture)
            if (parcelle is None or c.parcelle_id == parcelle.id) and (not voulue or c.variete.lower() in (voulue, ""))
        ]
        if not closes or closes[-1].fins or closes[-1].reste_inconnu:
            return None
        reste = 0.0
    if quantite <= reste:
        return None
    restait = (f"il restait {reste:g} pied{'s' if reste >= 2 else ''} au carnet" if reste
               else "il ne restait plus de pied au carnet")
    return f"⚠️ {culture.capitalize()} : {restait}, {quantite:g} récolté{'s' if quantite >= 2 else ''} : c'est noté."


def annonce_fin_de_recolte(db: Session, ctx: TenantContext, event: Evenement) -> Optional[str]:
    """[US-402] À lire APRÈS l'écriture : « culture terminée » quand cette récolte a vidé le stock compté.
    La fin se déduit alors du carnet, sans geste de fin : rien d'autre ne le dirait au jardinier.
    Ne lève jamais : le geste est déjà écrit, une annonce manquée ne doit pas passer pour un échec."""
    from utils import reste_pieds

    try:
        if normalize_action(event.type_action) != "recolte" or not event.culture:
            return None
        for cycle in reste_pieds.lire_cycles(db, ctx.potager_id, None, event.culture):
            if (cycle.clos_le == event.date and not cycle.fins
                    and any(r.id == event.id for r in cycle.recoltes)):
                nom = " ".join(x for x in (cycle.culture, cycle.variete) if x).capitalize()
                ou = f" sur « {cycle.parcelle} »" if cycle.parcelle else ""
                return f"✅ {nom} : culture terminée{ou}."
    except Exception:
        log.exception("[US-402] Annonce de fin de culture impossible")
    return None


def _fins_sans_quantite(
    db: Session, ctx: TenantContext, culture: str, parsed: dict, parcelle_obj: Optional[Parcelle],
) -> Optional[tuple[Optional[Parcelle], list[dict]]]:
    """[US-374] Les cultures de saison de `culture` non terminées et sans aucune quantité (semis « à la volée ») :
    la même sortie que `preparer_fin_culture`, avec le lien à chaque semis. None s'il n'y en a pas."""
    from app.services import bilan_saison as svc_bilan
    from utils.culture_resolve import normaliser_culture

    jour = parse_date(parsed.get("date")).date()
    variete = (parsed.get("variete") or "").strip().lower()
    trouvees = [
        c for c in svc_bilan.lire_bilan(db, ctx, jour).cultures
        if c.cle_culture == normaliser_culture(culture) and c.fin is None and c.en_terre_le <= jour
        and (not variete or (c.variete or "").strip().lower() == variete)
        and (parcelle_obj is None or c.parcelle_id == parcelle_obj.id)
        and not c.en_terre.get("pieds_plantes") and not (c.en_terre.get("semis") or {}).get("quantite")
    ]
    if not trouvees:
        return None
    lieux = sorted({c.parcelle or "Non localisé" for c in trouvees})
    if len(lieux) > 1:
        raise FinCultureAmbigueError(culture, lieux)
    parsed["culture"] = trouvees[0].culture
    if parcelle_obj is None:
        parcelle_obj = db.get(Parcelle, trouvees[0].parcelle_id)
    series: dict[Optional[str], list[str]] = {}
    for c in trouvees:
        series.setdefault(c.variete or None, []).append(str(c.serie_id))
    return parcelle_obj, [
        {"variete": v, "quantite": None, "unite": None, "connues": ";".join(ids)} for v, ids in series.items()
    ]


def _dire_deja_terminee(
    db: Session, ctx: TenantContext, culture: str, parsed: dict, parcelle_obj: Optional[Parcelle],
) -> None:
    """[US-402] Lève `CultureDejaSoldeeError` si la culture visée a bien été cultivée et est terminée."""
    from utils import reste_pieds

    voulue = (parsed.get("variete") or "").strip().lower()
    closes = [
        c for c in reste_pieds.lire_cycles(db, ctx.potager_id, None, culture)
        if c.clos_le is not None and (parcelle_obj is None or c.parcelle_id == parcelle_obj.id)
        and (not voulue or c.variete.lower() == voulue)
    ]
    if not closes:
        return
    dernier = max(closes, key=lambda c: c.clos_le)
    ou = f" sur « {dernier.parcelle} »" if dernier.parcelle else ""
    raise CultureDejaSoldeeError(
        f"{culture.capitalize()} : cette culture est déjà terminée{ou} depuis le {dernier.clos_le:%d/%m/%Y}. "
        "Il n'y a rien à ajouter."
    )


def culture_deja_terminee(db: Session, ctx: TenantContext, item: dict) -> Optional[str]:
    """[US-402] La réponse à « c'est fini » quand la culture l'est déjà ; None sinon. Rien n'est écrit."""
    parcelle = resolve_parcelle(db, item["parcelle"], potager_id=ctx.potager_id) if item.get("parcelle") else None
    try:
        preparer_fin_culture(db, ctx, dict(item), parcelle)
    except CultureDejaSoldeeError as e:
        return str(e)
    except EvenementInvalideError:
        return None   # dit plus loin, par le contrôle de tout geste
    return None


def preparer_fin_culture(
    db: Session, ctx: TenantContext, parsed: dict, parcelle_obj: Optional[Parcelle],
) -> tuple[Optional[Parcelle], list[dict]]:
    """
    [US-320 / E5, E6, E8] Une fin de culture (arrachée, finie, planche libérée) relue à
    l'instant de la confirmation. Elle retire de la parcelle **tout ce qui reste** de la
    culture : chaque ligne en place devient un événement `fin_culture` dont la quantité
    est ce reste. Le stock la compte donc comme une perte (aucun calcul nouveau) et
    l'occupation du Plan sort la ligne de SA parcelle seulement.

    Retourne (parcelle, lignes) — une ligne par variété en place. Mute `parsed` :
    l'action devient `perte` quand une quantité dite est inférieure au reste d'une
    ligne unique (« arraché 3 pieds de tomates malades » : 3 pieds perdus, la
    culture continue). Lève `FinCultureRefuseeError` sans rien à terminer,
    `FinCultureAmbigueError` quand la culture est en place dans plusieurs parcelles et
    qu'aucune n'est dite.
    """
    culture = (parsed.get("culture") or "").strip()
    if not culture:
        raise CultureManquanteError("fin_culture")
    lignes = lignes_en_place(
        db, ctx, culture, parsed.get("variete"), parcelle_obj,
        date_ref=parse_date(parsed.get("date")).date(),
    )
    if parsed.get("_ligne_exacte"):
        # [US-374] La clôture de saison vise UNE ligne : sa variété (vide comprise) et sa parcelle.
        variete_voulue = (parsed.get("variete") or "").strip().lower()
        nom = parcelle_obj.nom if parcelle_obj is not None else None
        lignes = [l for l in lignes
                  if (l.get("variete") or "").strip().lower() == variete_voulue and l["parcelle"] == nom]
    if not lignes and parsed.get("_ligne_exacte"):
        # [US-374] Le bilan attend cette fin mais le plan ne compte aucun pied (semis sans
        # quantité, pieds déjà tous sortis) : la fin est écrite sans quantité.
        return parcelle_obj, [{"variete": parsed.get("variete") or None, "quantite": None, "unite": None,
                               "connues": parsed.get("_series")}]
    if not lignes:
        # [US-374] Fin dictée d'une culture semée sans quantité : en terre, sans rien à compter au plan.
        sans_compte = _fins_sans_quantite(db, ctx, culture, parsed, parcelle_obj)
        if sans_compte is not None:
            return sans_compte
    if not lignes:
        _dire_deja_terminee(db, ctx, culture, parsed, parcelle_obj)   # [US-402]
        ou = f" sur « {parcelle_obj.nom} »" if parcelle_obj is not None else ""
        raise FinCultureRefuseeError(
            f"Aucune culture de {culture} n'est en place{ou} : rien à terminer."
        )
    parcelles = sorted({l["parcelle"] or "Non localisé" for l in lignes})
    if len(parcelles) > 1:
        raise FinCultureAmbigueError(culture, parcelles)
    # Même graphie que les plantations : le stock regroupe par culture telle qu'écrite.
    parsed["culture"] = lignes[0]["culture"]
    if parcelle_obj is None and lignes[0]["parcelle"]:
        parcelle_obj = resolve_parcelle(db, lignes[0]["parcelle"], potager_id=ctx.potager_id)

    dite = _to_float(parsed.get("quantite"))
    # [US-402 / CA9] Des pieds arrachés sur un reste inconnu sont une perte : la culture continue.
    if dite is not None and len(lignes) == 1 and 0 < dite and (
            lignes[0].get("etat_reste") or dite < float(lignes[0]["nb_plants"])):
        parsed["action"] = "perte"
        parsed["variete"] = parsed.get("variete") or lignes[0]["variete"] or None
        parsed["unite"] = parsed.get("unite") or ("plants" if lignes[0].get("etat_reste") else lignes[0]["unite"])
        log.info(
            "[US-320] « %s » : %s sur %s en place — perte partielle, la culture continue",
            culture, dite, lignes[0]["nb_plants"] or "un nombre inconnu",
        )
        return parcelle_obj, []
    return parcelle_obj, [
        # [US-402 / CA13] Reste inconnu : la fin ne porte aucun nombre de pieds inventé.
        {"variete": l["variete"] or None,
         "quantite": None if l.get("etat_reste") else float(l["nb_plants"]),
         "unite": None if l.get("etat_reste") else l["unite"]}
        for l in lignes
    ]


#: [US-241 / CA3, CA9] Gestes qui portent la pépinière d'où partent leurs godets.
_ACTIONS_AVEC_ORIGINE = ("deplacement", "plantation", "perte_godet", "vendu")


def _parcelle_origine(parsed: dict, action_norm: Optional[str]) -> Optional[int]:
    """[US-241] `parcelle_origine_id` à écrire : la pépinière d'où partent les godets d'un
    déplacement chiffré, ou d'où une sortie retire ceux d'un lot réparti. None sinon —
    un déplacement du lot entier n'en a pas besoin, il emmène tout."""
    if action_norm not in _ACTIONS_AVEC_ORIGINE:
        return None
    if action_norm == "deplacement" and _to_float(parsed.get("quantite")) is None:
        return None
    return _to_int(parsed.get("parcelle_origine_id"))


def _levee_terminee(parsed: dict, action_norm: Optional[str]) -> Optional[bool]:
    """[US-212] L'indication « levée terminée » d'un geste de levée ; None pour tout autre geste."""
    if action_norm != "levee":
        return None
    return bool(parsed.get("levee_terminee"))


def fins_de_culture_opposables(
    db: Session, potager_id: int, culture: str, variete: Optional[str], jour: date,
) -> dict:
    """[US-320 / E10] Pour chaque lieu (`parcelle_id`, None = sans parcelle) où `culture`
    avait été mise en place au `jour` dit : None si elle y est encore récoltable ce
    jour-là, sinon la date de la fin de culture qui l'interdit. Un lieu absent du
    résultat n'a jamais porté la culture : ce n'est pas l'affaire de cette règle.

    Une fin ne vaut qu'à partir du LENDEMAIN (on ramasse en arrachant), et une
    plantation ou un semis en pleine terre postérieur à la fin ouvre un nouveau cycle
    (le même jour : départagé par l'ordre de saisie). Suivi par variété : un lieu reste
    récoltable tant qu'une de ses variétés l'est.
    """
    commun = [Evenement.potager_id == potager_id, Evenement.culture == culture]
    lendemain = datetime.combine(jour, datetime.min.time()) + timedelta(days=1)
    pepinieres = select(Parcelle.id).where(
        Parcelle.est_pepiniere.is_(True), Parcelle.potager_id == potager_id
    )
    en_place = or_(
        Evenement.type_action == "plantation",
        and_(
            Evenement.type_action == "semis",
            or_(
                and_(Evenement.parcelle_id.isnot(None), Evenement.parcelle_id.notin_(pepinieres)),
                and_(Evenement.parcelle_id.is_(None), Evenement.contexte_semis == "pleine_terre"),
            ),
        ),
    )

    def rang(quand, evenement_id) -> tuple:
        return (quand.date() if quand is not None else date.min, evenement_id)

    def cle_variete(valeur) -> str:
        return (valeur or "").strip().lower()

    colonnes = (Evenement.parcelle_id, Evenement.variete, Evenement.date, Evenement.id)
    lignes: dict[tuple, tuple] = {}   # (lieu, variété) → dernière mise en place
    for lieu, var, quand, ident in (
        db.query(*colonnes)
        .filter(*commun, en_place, or_(Evenement.date.is_(None), Evenement.date < lendemain))
        .all()
    ):
        cle = (lieu, cle_variete(var))
        lignes[cle] = max(lignes.get(cle, (date.min, 0)), rang(quand, ident))
    if not lignes:
        return {}

    if variete:
        dites = {c: r for c, r in lignes.items() if c[1] == cle_variete(variete)}
        lignes = dites or {c: r for c, r in lignes.items() if not c[1]}

    fins: dict[tuple, tuple] = {}
    for lieu, var, quand, ident in (
        db.query(*colonnes)
        .filter(*commun, Evenement.type_action == "fin_culture",
                Evenement.date < datetime.combine(jour, datetime.min.time()))
        .all()
    ):
        cle = (lieu, cle_variete(var))
        fins[cle] = max(fins.get(cle, (date.min, 0)), rang(quand, ident))

    resultat: dict = {}
    for (lieu, var), mise_en_place in lignes.items():
        fin = fins.get((lieu, var))
        if fin is None or mise_en_place > fin:
            resultat[lieu] = None
        elif lieu not in resultat:
            resultat[lieu] = fin[0]
        elif resultat[lieu] is not None:
            resultat[lieu] = max(resultat[lieu], fin[0])
    return resultat


def _refuser_recolte_apres_fin(
    db: Session, ctx: TenantContext, culture: str, variete: Optional[str],
    parcelle: Optional[Parcelle], jour: date,
) -> None:
    """[US-320 / E10, CA13] Lève `CultureTermineeError` si la récolte est datée après la
    fin de culture de sa parcelle — ou, sans parcelle, de tous les lieux de la culture."""
    lieux = fins_de_culture_opposables(db, ctx.potager_id, culture, variete, jour)
    if parcelle is not None:
        fin = lieux.get(parcelle.id)
        if fin is None:
            return
    else:
        if not lieux or not all(lieux.values()):
            return
        fin = max(lieux.values())
    ouverts = [lieu for lieu, f in lieux.items() if f is None and lieu is not None]
    ailleurs = sorted(
        nom for (nom,) in db.query(Parcelle.nom)
        .filter(Parcelle.id.in_(ouverts), Parcelle.actif.is_(True), Parcelle.potager_id == ctx.potager_id)
        .all()
    ) if ouverts else []
    raise CultureTermineeError(culture, fin, jour, parcelle.nom if parcelle is not None else None, ailleurs)


def valider_evenement(
    db: Session,
    ctx: TenantContext,
    *,
    action: Optional[str],
    culture: Optional[str],
    variete: Optional[str] = None,
    parcelle: Optional[Parcelle] = None,
    nom_parcelle_brut: Optional[str] = None,
    quantite: Optional[float] = None,
    unite: Optional[str] = None,
    texte: Optional[str] = None,
    contexte_semis: Optional[str] = None,
    a_la_creation: bool = False,
    origine_graines_id: Optional[int] = None,
    date_geste: Optional[datetime] = None,
) -> None:
    """
    [US-049] Garde-fou unique et non contournable — appelé par TOUTE fonction de ce
    module qui crée ou modifie un Evenement, indépendamment du canal (Telegram,
    corrections, notes, API) et du nombre d'items traités dans un même appel.

    Cinq règles :
    0. Si `nom_parcelle_brut` est fourni (un nom de parcelle a été cité) mais que
       `parcelle` est None (la résolution a échoué), la parcelle citée n'existe pas
       dans le potager — `ParcelleInconnueError`. Appliquée quel que soit l'action/
       culture : contrairement aux règles 1-3, ce n'est pas affaire de cohérence
       agronomique mais d'existence pure de la ligne référencée.
    1. [fix bug id=351] Si `culture` est vide ET que l'action fait partie de
       `_ACTIONS_CULTURE_OBLIGATOIRE` (semis, plantation, mise_en_godet, recolte,
       perte, perte_godet, vendu) — `CultureManquanteError`. Ne s'applique PAS aux
       actions "zone" (observation, paillage, arrosage, désherbage...) qui restent
       légitimement culture-optionnelles (comportement inchangé pour elles).
    2-3. Applicables uniquement aux actions qui supposent une culture déjà en place
       (récolte, perte... — cf. `_ACTIONS_SOURCE_CULTURE` pour les actions
       exemptées) :
       2. La culture doit avoir été introduite au moins une fois via un semis, une
          plantation ou une mise en godet — sinon `CultureInconnueError`.
       3. Si une parcelle réelle est fournie, la culture/variété doit avoir un
          historique sur CETTE parcelle précise — sinon `ParcelleIncoherenteError`.
          En pratique, bot.py corrige déjà ce cas en amont via une sélection
          assistée (US-021 CA8) avant d'atteindre ce point ; cette règle est le
          filet de sécurité qui garantit qu'aucun appelant, présent ou futur, ne
          peut persister une incohérence en contournant cette correction.
    4. [fix contrôle quantité perte] Pour `perte`/`perte_godet`, si `quantite` est
       fournie, elle ne peut pas dépasser le stock réellement disponible (plants
       actifs au jardin, ou godets en pépinière) pour cette culture/variété dans
       CE potager — sinon `StockInsuffisantError`. S'applique aussi à `perte_godet`
       bien qu'il fasse partie de `_ACTIONS_SOURCE_CULTURE` : cette exemption ne
       porte que sur l'historique de plantation, pas sur le stock de godets.
       [US-402 / CA9] Sans plafond quand le nombre de pieds en terre n'est pas connu.
    5. [US-402 / CA8] (remplace INC-009) Aucune récolte n'est refusée à cause du stock :
       ce que le jardinier a récolté est un fait. L'écart se signale (`ecart_de_recolte`).
    6. [US-199 / CA4] Un poquet ou un mètre de rang n'est jamais accepté pour un
       geste de pépinière (mise en godet, perte de godet, semis en pépinière) —
       `UniteImplantationRefuseeError`. `texte` sert quand le geste efface son
       unité (la mise en godet range sa quantité dans `nb_plants_godets`).
    7. [US-210 / CA2] Une mise en godet ne peut porter qu'une parcelle pépinière —
       `ParcelleNonPepiniereError`.
    8. [US-211 / CA4] Un déplacement ne vise qu'une pépinière et porte sur le lot
       entier — `DeplacementRefuseError`.
    10. [US-320 / E10] Une récolte datée après la fin de culture, là où la culture n'a pas
       été remise en place depuis — `CultureTermineeError`. Contrôlée seulement quand
       l'appelant fournit `date_geste` : sans la date du geste, on ne peut pas conclure.
    """
    if nom_parcelle_brut and parcelle is None:
        raise ParcelleInconnueError(nom_parcelle_brut)

    from utils.culture_resolve import culture_deja_plantee

    action_norm = normalize_action(action)
    refuser_unite_implantation_en_pepiniere(action_norm, unite, texte, contexte_semis, parcelle)
    # [US-210 / CA2, CA3] Règle 7 : une mise en godet n'est jamais enregistrée sur une
    # parcelle ordinaire — à la création comme à la correction du Journal.
    if action_norm == "mise_en_godet" and parcelle is not None and not parcelle.est_pepiniere:
        raise ParcelleNonPepiniereError(parcelle.nom)
    # [US-211 / CA4] Règle 8 : un déplacement ne va que vers une pépinière — pas en
    # terre, qui est une plantation. [US-241 / CA1, CA4] Il peut porter une quantité de
    # godets : un nombre entier strictement positif (le plafond par origine est contrôlé
    # par `resoudre_lot_deplacement`, qui connaît la répartition du lot).
    if action_norm == "deplacement":
        if parcelle is not None and not parcelle.est_pepiniere:
            raise DeplacementRefuseError(
                f"« {parcelle.nom} » n'est pas une pépinière : un déplacement ne va que vers une "
                "pépinière. Mettre des plants en terre s'enregistre comme une plantation."
            )
        if quantite is not None and (quantite <= 0 or quantite != int(quantite)):
            raise DeplacementRefuseError(
                "Un déplacement chiffré compte des godets : un nombre entier, au moins 1. "
                "Rien n'est enregistré."
            )
    if not culture:
        if action_norm in _ACTIONS_CULTURE_OBLIGATOIRE:
            raise CultureManquanteError(action_norm)
        return

    # [US-224] Règle 9 : le nombre de plants est obligatoire à la création d'une perte
    # de godet, d'une vente ou d'une mise en terre. Sans lui l'événement ne fait bouger
    # aucun stock. Jamais à la correction (`a_la_creation` faux) : renommer la date
    # d'un ancien événement sans quantité doit rester possible.
    if a_la_creation and action_norm in _ACTIONS_QUANTITE_OBLIGATOIRE:
        # [US-402 / CA20] On sème en pleine terre sans compter ; un semis en pépinière se compte.
        a_la_volee = (action_norm == "semis" and quantite is None
                      and semis_en_pleine_terre(contexte_semis, parcelle))
        if (quantite is None or quantite <= 0) and not a_la_volee:
            raise QuantiteManquanteError(action_norm, culture)

    # [US-212] Une levée sans nombre ne dit rien : le comptage EST le geste. Zéro est un
    # vrai résultat (« rien n'a levé »), à la différence d'une perte ou d'une vente.
    # [US-320 / E4] Sauf en pleine terre : constater qu'un semis direct a levé suffit.
    if (
        a_la_creation and action_norm == "levee" and quantite is None
        and not (parcelle is not None and not parcelle.est_pepiniere)
    ):
        raise QuantiteManquanteError(action_norm, culture)

    # [fix contrôle quantité perte] perte_godet quitte la fonction juste après
    # (via _ACTIONS_SOURCE_CULTURE, il n'est jamais soumis à culture_deja_plantee)
    # mais reste soumis au contrôle de stock godet, fait ici avant ce départ.
    if action_norm == "perte_godet" and quantite is not None:
        stock_disponible = _stock_disponible_perte(db, ctx, action_norm, culture, variete)
        if quantite > stock_disponible:
            raise StockInsuffisantError(action_norm, culture, variete, quantite, stock_disponible)

    # [US-224] Plafond PAR LOT : quand le lot est cité, c'est SON stock qui borne la
    # sortie, pas celui de la culture entière (qui laissait un lot en sur-sortie
    # compensé par le voisin, puis imputé en FIFO sur un autre lot).
    if (
        a_la_creation and origine_graines_id is not None and quantite is not None
        and action_norm in ("perte_godet", "vendu")
    ):
        lot_source = lot_pepiniere_par_semis(db, int(origine_graines_id), potager_id=ctx.potager_id)
        if lot_source is not None:
            stock_lot = lot_source.get("stock_residuel_godet") or 0
            if quantite > stock_lot:
                raise StockLotInsuffisantError(
                    action_norm, lot_source.get("numero_lot"), quantite, stock_lot,
                )

    if action_norm in _ACTIONS_SOURCE_CULTURE:
        return

    if not culture_deja_plantee(db, ctx.potager_id, culture):
        raise CultureInconnueError(culture)

    # [US-320 / E10] Avant les contrôles de stock : « terminée depuis le 10/06 » est la
    # vraie raison, « 0 pied disponible » n'en serait que la conséquence.
    if action_norm == "recolte" and date_geste is not None:
        _refuser_recolte_apres_fin(db, ctx, culture, variete, parcelle, date_geste.date())

    # `perte` : la culture est confirmée introduite (ligne ci-dessus) avant de
    # contrôler le stock — une culture jamais plantée doit lever
    # CultureInconnueError, pas StockInsuffisantError.
    if action_norm == "perte" and quantite is not None:
        stock_disponible = _stock_disponible_perte(db, ctx, action_norm, culture, variete)
        if quantite > stock_disponible and not _reste_inconnu(db, ctx, culture, variete, parcelle):
            raise StockInsuffisantError(action_norm, culture, variete, quantite, stock_disponible)

    if parcelle is not None:
        from app.services.parcelles import parcelles_avec_culture
        parcelles_ok = parcelles_avec_culture(db, ctx, culture, variete)
        if parcelle.id not in {p.id for p in parcelles_ok}:
            raise ParcelleIncoherenteError(culture, variete, parcelle.nom)


def _origine_parsing(source: dict) -> Optional[str]:
    """[US-094 / CA10] Chemin ayant produit l'item : "deterministe" | "llm" | None.

    Lue telle quelle depuis l'item parsé, jamais devinée ici : c'est le site de
    parsing qui sait par où il est passé. Une valeur absente reste None — avant
    US-094 l'information n'existait pas, et NULL est la seule chose vraie qu'on
    puisse dire de ces lignes."""
    valeur = source.get("origine_parsing")
    return str(valeur) if valeur else None


def _date_source(source: dict) -> Optional[str]:
    """[US-169 / CA5, CA6, CA7] Origine de `date` : "explicite" |
    "relative_resolue" | "presumee" | "modele_incertain" | None.

    Deux façons de la connaître, jamais une troisième :
    * le chemin déterministe l'a DÉJÀ écrite sur l'item (CA5) — sa grammaire
      est la seule source légitime pour "explicite"/"relative_resolue", donc
      on la lit ici telle quelle, jamais recalculée ;
    * le chemin modèle ne l'écrit jamais lui-même (CA6 : aucun nouveau
      détecteur) — ce site de repli la déduit du seul signal déjà
      disponible, la présence ou non d'une date rendue par le modèle, sans
      jamais affirmer "explicite" ou "relative_resolue" à sa place.
    Tout autre chemin (origine_parsing absente : correction, note, callback
    inline sans parsing...) ne sait pas conclure et reste à None (CA7) —
    NULL, jamais "présumée", pour ne pas fausser la mesure dans le sens qui
    arrange."""
    valeur = source.get("date_source")
    if valeur:
        return str(valeur)
    if source.get("origine_parsing") != ORIGINE_LLM:
        return None
    return SOURCE_MODELE_INCERTAIN if source.get("date") else SOURCE_PRESUMEE


def _to_float(v):
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def _to_int(v):
    try:
        return int(float(v)) if v is not None else None
    except (TypeError, ValueError):
        return None


# [US-168 / CA5, CA6] Unité canonique de DÉNOMBREMENT (hors semis, qui a sa
# propre convention "pieds" héritée d'US-037 — voir _UNITES_SEMIS_CANONIQUES /
# _normalize_unite_semis ci-dessous, hors périmètre de cette US par CA7).
# "plants" est l'unité dominante mesurée en production (84 lignes contre 6 en
# pied/pieds pour le même concept) ; pied(s) désigne la même réalité et ne doit
# plus jamais être exclu du total par le garde-fou [US-037 CA2]
# (utils/stock.py::_resoudre_unite_dominante) faute d'avoir été normalisé.
_UNITES_DENOMBREMENT_CANONIQUES: dict[str, str] = {
    "pied": "plants", "pieds": "plants",
}


def _normalize_unite_denombrement(unite_brute: Optional[str], action_norm: Optional[str]) -> Optional[str]:
    """[US-168 / CA6] Normalise pied/pieds → plants à l'écriture, pour toute
    action AUTRE que semis. Un semis garde sa propre normalisation
    (_normalize_unite_semis) — "pieds" y désigne un semis en poquets, une
    convention distincte établie par US-037 et hors périmètre ici (CA7).
    Toute autre unité (g, kg, graines, m², None...) traverse inchangée."""
    if unite_brute is None or action_norm == "semis":
        return unite_brute
    # [US-199 / CA1] poquets / ml : unités d'implantation, jamais converties.
    implantation = normaliser_unite_implantation(unite_brute, action_norm)
    if implantation:
        return implantation
    cle = unite_brute.lower().strip()
    return _UNITES_DENOMBREMENT_CANONIQUES.get(cle, unite_brute)


# [US-037] Unités valides pour un semis, normalisées vers la forme canonique
# stockée en base : "graines" | "pieds" | "m²". Déplacé depuis bot.py (seul
# appelant : creer_evenement_confirme, ex-_do_save_items).
_UNITES_SEMIS_CANONIQUES: dict[str, str] = {
    "graine": "graines", "graines": "graines",
    "pied": "pieds", "pieds": "pieds", "plant": "pieds", "plants": "pieds",
    "m2": "m²", "m²": "m²", "metre carre": "m²", "mètre carré": "m²",
    "metres carres": "m²", "mètres carrés": "m²", "m^2": "m²",
    "sachet": "sachets", "sachets": "sachets",   # [US-402 / CA22] noté, jamais un nombre de graines
}


def _normalize_unite_semis(unite_brute: Optional[str], texte_original: Optional[str] = None) -> str:
    """Normalise l'unité d'un semis vers 'graines'|'pieds'|'m²'|'poquets'|'ml'
    (jamais forcée si m²).

    [fix unité semis hallucinée] Quand `texte_original` est fourni, une unité autre
    que "graines" n'est retenue que si elle est réellement mentionnée dans la
    dictée. Sans unité prononcée ("semis de 50 choux"), Groq renvoie couramment
    "plants" — que la table ci-dessus mappe légitimement sur "pieds" — et le semis
    se retrouve compté en pieds au lieu de graines. Semer, par définition, met des
    graines en terre : c'est le défaut, et il reprend la main dès que l'unité
    inventée n'est pas ancrée dans le texte.

    Sans `texte_original` (appels historiques, tests unitaires d'US-037), le
    comportement d'origine est conservé à l'identique.
    """
    cle = (unite_brute or "").lower().strip()
    # [US-199 / CA1, CA3] poquets / ml d'abord : « mètre » seul est un mètre de rang.
    canonique = normaliser_unite_implantation(unite_brute, "semis") or _UNITES_SEMIS_CANONIQUES.get(cle, "graines")

    if texte_original is not None and canonique != "graines":
        from utils.validation import unite_semis_ancree_dans_texte
        if not unite_semis_ancree_dans_texte(canonique, texte_original):
            # [US-199 / CA3] Le modèle a dit « m² » pour « 3 mètres de carottes » :
            # le texte ancre un mètre de rang, pas une surface.
            if canonique == "m²" and unite_semis_ancree_dans_texte(UNITE_ML, texte_original):
                return UNITE_ML
            log.info(
                "[fix unité semis hallucinée] Unité '%s' (→ '%s') absente du texte → "
                "retour au défaut 'graines' | texte=%r",
                unite_brute, canonique, texte_original,
            )
            return "graines"

    return canonique


def _cond_localisation_culture(potager_id: int):
    """Une culture est "localisée" via une 'plantation' OU un 'semis' directement lié
    à une VRAIE parcelle de pleine terre (semis pleine terre). Voir bot.py historique
    [US-037 / migration_v15] pour le détail du raisonnement agronomique.
    [US-042] pepiniere_ids scopé au potager courant — évite qu'un id de parcelle
    pépinière d'un autre potager n'entre dans le NOT IN."""
    pepiniere_ids = select(Parcelle.id).where(
        Parcelle.est_pepiniere.is_(True), Parcelle.potager_id == potager_id
    )
    return or_(
        Evenement.type_action == "plantation",
        and_(
            Evenement.type_action == "semis",
            Evenement.parcelle_id.isnot(None),
            Evenement.parcelle_id.notin_(pepiniere_ids),
        ),
    )


# ── Compteurs simples ────────────────────────────────────────────────────────
def compter_evenements(db: Session, ctx: TenantContext, jusqua=None) -> int:
    """Nombre total d'événements (cmd_start, /health, /stats avec date_ref optionnelle)."""
    # [US-211 / CA7] Un déplacement dit seulement où est un lot : il ne compte dans
    # aucune statistique, `total_evenements` de /stats compris.
    q = (
        db.query(func.count(Evenement.id))
        .filter(Evenement.potager_id == ctx.potager_id)
        .filter(or_(Evenement.type_action.is_(None), Evenement.type_action != "deplacement"))
    )
    if jusqua is not None:
        from datetime import datetime as _dt
        q = q.filter(Evenement.date <= _dt(jusqua.year, jusqua.month, jusqua.day, 23, 59, 59))
    return q.scalar() or 0


def compter_evenements_parcelle(db: Session, ctx: TenantContext, parcelle_id: int) -> int:
    """Nombre d'événements rattachés à une parcelle (avant suppression)."""
    return (
        db.query(Evenement)
        .filter(Evenement.parcelle_id == parcelle_id, Evenement.potager_id == ctx.potager_id)
        .count()
    )


# ── Lecture ───────────────────────────────────────────────────────────────────
def get_evenement(db: Session, ctx: TenantContext, evenement_id: int) -> Optional[Evenement]:
    event = db.get(Evenement, evenement_id)
    if event is None or event.potager_id != ctx.potager_id:
        return None
    return event


def dernier_evenement(db: Session, ctx: TenantContext) -> Optional[Evenement]:
    return (
        db.query(Evenement)
        .filter(Evenement.potager_id == ctx.potager_id)
        .order_by(Evenement.id.desc())
        .first()
    )


def evenements_recents(db: Session, ctx: TenantContext, limit: int = 10) -> list[Evenement]:
    return (
        db.query(Evenement)
        .filter(Evenement.potager_id == ctx.potager_id)
        .order_by(Evenement.date.desc(), Evenement.id.desc())
        .limit(limit)
        .all()
    )


# ── [US-232] Le sol d'une parcelle ────────────────────────────────────────────
#
# Un paillage, un apport de compost, un binage sont DÉJÀ enregistrés : ce sont
# des événements rattachés à une parcelle. Mais ils se noient dans un journal
# trié par date, toutes parcelles confondues. La question du jardinier n'est pas
# « qu'ai-je fait le 12 septembre », c'est « qu'ai-je apporté à cette planche ».
#
# Rien n'est inventé ici : aucun nouveau type de geste, aucune écriture. On
# filtre et on regroupe ce qui existe, à l'échelle de la parcelle.

#: [CA2] Les gestes qui portent sur le SOL d'une parcelle, et non sur une
#: culture — la liste vit ICI et nulle part ailleurs. La carte « Sol et
#: entretien » de la fiche parcelle et le filtre du Journal (S5) la reçoivent
#: tous les deux de `GET /plan` : ils ne peuvent pas diverger.
#:
#: [S4] Un semis, une plantation, une récolte, un arrosage, une taille portent
#: sur une culture : ils n'en font pas partie. Le désherbage et le binage, si —
#: c'est la planche qu'on désherbe, pas le plant.
GESTES_SOL: tuple[str, ...] = ("paillage", "amendement", "desherbage", "binage")

#: [Livrable annexe] Ce que la maquette montre et que l'application ne sait PAS
#: encore enregistrer : aucun `type_action` ne les porte aujourd'hui, et cette
#: US n'en crée aucun. Chacun relève d'une US à part.
GESTES_SOL_SANS_EQUIVALENT: tuple[str, ...] = (
    "engrais vert",          # un semis dont la finalité est le sol, pas la récolte
    "travail du sol",        # bêchage, grelinette, décompactage
)

#: [S5] Ce que la carte montre avant de renvoyer au Journal.
NB_INTERVENTIONS_SOL = 8


def _intervention_sol(event: Evenement) -> dict:
    """[S3] Une intervention telle que la fiche parcelle la lit — les champs
    bruts, jamais une phrase toute faite : c'est l'écran qui la compose."""
    return {
        "id": event.id,
        "date": str(event.date)[:10] if event.date else None,
        "type_action": event.type_action,
        "quantite": event.quantite,
        "unite": event.unite,
        "rang": event.rang,
        "rang_position": event.rang_position,   # [US-326]
        "culture": event.culture,
        "commentaire": event.commentaire,
        "traitement": event.traitement,
    }


def interventions_sol(
    db: Session,
    ctx: TenantContext,
    *,
    limite: int = NB_INTERVENTIONS_SOL,
    jusqua: Optional[str] = None,
) -> dict[int, dict]:
    """
    [US-232 / CA1, CA3] Les interventions de sol de TOUTES les parcelles, en une
    seule lecture — changer de parcelle dans l'onglet Parcelles ne doit
    déclencher aucune requête de plus (RT6).

    Rend `{parcelle_id: {"interventions": [...], "total": n}}` : les `limite`
    plus récentes en antéchronologique (S2), et le total réel qui dit s'il faut
    proposer « Tout voir » (S5). Une parcelle sans intervention est simplement
    absente — c'est l'appelant qui décide de la phrase à dire (S6).
    """
    q = (
        db.query(Evenement)
        .filter(
            Evenement.potager_id == ctx.potager_id,
            Evenement.parcelle_id.isnot(None),
            Evenement.type_action.in_(GESTES_SOL),
        )
        .order_by(Evenement.date.desc(), Evenement.id.desc())
    )
    if jusqua:
        q = q.filter(Evenement.date <= f"{jusqua} 23:59:59")

    par_parcelle: dict[int, dict] = {}
    for event in q.all():
        entree = par_parcelle.setdefault(
            event.parcelle_id, {"interventions": [], "total": 0}
        )
        entree["total"] += 1
        if len(entree["interventions"]) < limite:
            entree["interventions"].append(_intervention_sol(event))
    return par_parcelle


def filtre_types_lus(types: list[str]):
    """[US-394 / CA7] Filtre sur le geste tel qu'il se LIT : « don » est une sortie `vendu` marquée `est_don`."""
    autres = [t for t in types if t not in ("vendu", "don")]
    conditions = [Evenement.type_action.in_(autres)] if autres else []
    if "vendu" in types:
        conditions.append(and_(Evenement.type_action == "vendu", Evenement.est_don.isnot(True)))
    if "don" in types:
        conditions.append(and_(Evenement.type_action == "vendu", Evenement.est_don.is_(True)))
    return or_(*conditions)


def lister_evenements(
    db: Session,
    ctx: TenantContext,
    *,
    limit: int = 20,
    offset: int = 0,
    action: Optional[str] = None,
    culture: Optional[str] = None,
    parcelle: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
) -> tuple[int, list[Evenement]]:
    """[US-027] Historique paginé avec filtres — utilisé par GET /historique.

    [US-063] `action` accepte plusieurs types séparés par des virgules
    (`perte,perte_godet`). Les catégories de filtre du journal recouvrent en effet
    plusieurs `type_action` réels — « Entretien » à lui seul en couvre six. Filtrer
    côté client sur la page déjà chargée fausserait la pagination, qui est calculée
    côté serveur : le filtre doit donc porter sur la requête. Une valeur unique
    reste traitée exactement comme avant.
    """
    from sqlalchemy.orm import joinedload

    q = (
        db.query(Evenement)
        .options(joinedload(Evenement.parcelle_rel))
        .filter(Evenement.potager_id == ctx.potager_id)
        .order_by(Evenement.date.desc(), Evenement.id.desc())
    )
    if action:
        types = [a.strip() for a in str(action).split(",") if a.strip()]
        if types:
            q = q.filter(filtre_types_lus(types))
    if culture:
        q = q.filter(Evenement.culture.ilike(f"%{culture}%"))
    if parcelle:
        q = q.join(Parcelle, Evenement.parcelle_id == Parcelle.id, isouter=True).filter(
            Parcelle.nom.ilike(f"%{parcelle}%")
        )
    if from_date:
        q = q.filter(Evenement.date >= from_date)
    if to_date:
        q = q.filter(Evenement.date <= to_date + " 23:59:59")

    total = q.count()
    events = q.offset(offset).limit(limit).all()
    return total, events


def find_candidates(db: Session, ctx: TenantContext, criteres: dict, limit: int = 3) -> list[Evenement]:
    """[/corriger] Retrouve les événements correspondant aux critères extraits par Groq."""
    q = (
        db.query(Evenement)
        .options(selectinload(Evenement.parcelle_rel))
        .filter(Evenement.potager_id == ctx.potager_id)
    )
    if criteres.get("action"):
        q = q.filter(Evenement.type_action == criteres["action"])
    if criteres.get("culture"):
        q = q.filter(Evenement.culture.ilike(f"%{criteres['culture'].strip()}%"))
    if criteres.get("variete"):
        q = q.filter(Evenement.variete.ilike(f"%{criteres['variete'].strip()}%"))
    if criteres.get("parcelle"):
        q = q.join(Parcelle, Evenement.parcelle_id == Parcelle.id, isouter=True).filter(
            Parcelle.nom.ilike(f"%{criteres['parcelle']}%")
        )
    if criteres.get("date_debut"):
        q = q.filter(Evenement.date >= criteres["date_debut"])
    if criteres.get("date_fin"):
        q = q.filter(Evenement.date <= criteres["date_fin"] + " 23:59:59")
    return q.order_by(Evenement.date.desc()).limit(limit).all()


def godets_en_attente(db: Session, ctx: TenantContext) -> list[Evenement]:
    """[/godets] Plants en godet sans plantation postérieure de la même culture."""
    godets_all = (
        db.query(Evenement)
        .filter(Evenement.type_action == "mise_en_godet", Evenement.potager_id == ctx.potager_id)
        .order_by(Evenement.date.desc())
        .all()
    )
    en_attente = []
    for g in godets_all:
        plantation = db.query(Evenement).filter(
            Evenement.type_action == "plantation",
            Evenement.culture == g.culture,
            Evenement.potager_id == ctx.potager_id,
        )
        if g.date:
            plantation = plantation.filter(Evenement.date >= g.date)
        if not plantation.first():
            en_attente.append(g)
    return en_attente


def evenements_localises_exact(db: Session, ctx: TenantContext, culture: str) -> list[Evenement]:
    """[US-007] Plantations / semis pleine terre correspondant exactement à `culture`."""
    return (
        db.query(Evenement)
        .filter(
            _cond_localisation_culture(ctx.potager_id),
            func.lower(Evenement.culture) == culture.lower(),
            Evenement.potager_id == ctx.potager_id,
        )
        .all()
    )


def evenements_localises_recherche_partielle(db: Session, ctx: TenantContext, motif: str) -> list[Evenement]:
    """[US-007] Recherche partielle (typos/accents/pluriel) sur culture localisée."""
    return (
        db.query(Evenement)
        .filter(
            _cond_localisation_culture(ctx.potager_id),
            func.lower(Evenement.culture).ilike(f"%{motif}%"),
            Evenement.potager_id == ctx.potager_id,
        )
        .all()
    )


def evenements_localises_pour_maj(
    db: Session, ctx: TenantContext, culture: str, variete: Optional[str]
) -> list[Evenement]:
    """[US-007] Plantations / semis pleine terre d'une culture (+ variété optionnelle),
    utilisé pour compter puis réassocier à une nouvelle parcelle."""
    q = db.query(Evenement).filter(
        _cond_localisation_culture(ctx.potager_id),
        func.lower(Evenement.culture) == culture.lower(),
        Evenement.potager_id == ctx.potager_id,
    )
    if variete is not None:
        q = q.filter(Evenement.variete == variete)
    return q.all()


def liberer_evenements_parcelle(db: Session, ctx: TenantContext, parcelle_id: int) -> int:
    """[US-009] Compte puis détache (parcelle_id=NULL) tous les événements d'une parcelle
    supprimée. Ne commit pas — l'appelant commit avec la désactivation de la parcelle."""
    q = db.query(Evenement).filter(
        Evenement.parcelle_id == parcelle_id, Evenement.potager_id == ctx.potager_id
    )
    nb = q.count()
    # [US-141 / CA11] Les notes portées par cette parcelle sont relevées AVANT
    # le détachement : après, `parcelle_id` est nul et plus rien ne permet de
    # savoir lesquelles réindexer. Leur titre nomme une parcelle qui n'existe
    # plus — le laisser en place rendrait la note introuvable sous le seul nom
    # que le jardinier connaît encore, celui qu'il n'emploie plus.
    notes_liees = [e for e in q.all() if (e.type_action or "").lower() == "observation"]
    q.update({"parcelle_id": None}, synchronize_session="fetch")
    for note in notes_liees:
        _indexer_memoire(db, note)
    # [US-095 / CA5] La parcelle disparaît : toute réponse mémorisée sur
    # l'occupation ou la place disponible est fausse à partir d'ici. Culture
    # non précisée → toutes les entrées du potager tombent, conformément à
    # l'arbitrage « invalider large plutôt que fin ». Pas de commit : cette
    # fonction n'en fait pas, l'invalidation part avec la transaction de
    # l'appelant, qui supprime la parcelle.
    _invalider_cache(db, ctx, None, None)
    return nb


def compter_traitements(db: Session, ctx: TenantContext) -> int:
    """[cmd_stats bot.py] Nombre total d'événements de traitement."""
    return (
        db.query(func.count(Evenement.id))
        .filter(Evenement.type_action == "traitement", Evenement.potager_id == ctx.potager_id)
        .scalar()
    )


def traitements_appliques(db: Session, ctx: TenantContext) -> list[tuple[str, int]]:
    """[/stats] Nombre d'applications par produit de traitement."""
    return (
        db.query(Evenement.traitement, func.count(Evenement.id))
        .filter(Evenement.type_action == "traitement", Evenement.potager_id == ctx.potager_id)
        .group_by(Evenement.traitement)
        .all()
    )


def cultures_avec_mise_en_godet(db: Session, ctx: TenantContext) -> set[str]:
    """[/stats] Cultures ayant au moins une mise en godet (origine "pépinière")."""
    return {
        row[0].lower()
        for row in db.query(Evenement.culture)
        .filter(Evenement.type_action == "mise_en_godet", Evenement.potager_id == ctx.potager_id)
        .filter(Evenement.culture.isnot(None))
        .distinct()
        .all()
    }


# ── Invalidation du cache de réponses [US-095 / CA5, CA7] ────────────────────
def _invalider_cache(db: Session, ctx: TenantContext, culture, type_action) -> None:
    """[US-095 / CA5] Rend caduques les réponses mémorisées que cette écriture
    contredit. **Le seul point de branchement de l'invalidation dans toute
    l'application** : chaque fonction d'écriture de ce module l'appelle, ni
    `bot.py` ni `main.py` ne la connaissent.

    Pourquoi ici et nulle part ailleurs : une invalidation dupliquée dans le
    bot et dans l'API divergerait au premier chemin d'écriture ajouté, et
    l'oubli ne se verrait pas — il se paierait en réponse fausse servie avec
    assurance au jardinier qui vient justement d'enregistrer le contraire.

    Appelée AVANT le `commit()` de la fonction appelante : l'invalidation et
    l'écriture qui la motive partent dans la même transaction. Un
    enregistrement annulé n'invalide donc rien, et un enregistrement réussi ne
    peut pas laisser derrière lui une entrée périmée.
    """
    # Import local : `app.services.cache_questions` importe `llm.routeur`, qui
    # importe lui-même des services — un import de module créerait un cycle.
    from app.services import cache_questions

    cache_questions.invalider_pour_evenement(db, ctx.potager_id, culture, type_action)


# ── Indexation de la mémoire du potager [US-141 / CA2, CA11] ─────────────────
def _indexer_memoire(db: Session, event) -> None:
    """[US-141 / CA2] Met la mémoire du potager en accord avec cette écriture.

    Branchée au MÊME endroit que l'invalidation de cache ci-dessus, et pour la
    même raison : il n'existe qu'un seul lieu dans l'application où « une
    observation vient de changer », et c'est cette couche. Une indexation
    dupliquée dans le bot et dans l'API divergerait au premier chemin
    d'écriture ajouté.

    [Note technique de l'US] **Un échec d'indexation ne fait jamais échouer
    l'enregistrement.** La note prime sur son index : le jardinier a écrit
    quelque chose, cela doit être conservé même si la recherche n'en sait rien
    pour l'instant. L'index se rattrape — `tools/indexer_memoire_potager.py`
    existe exactement pour cela. L'inverse, perdre une note parce que son
    indexation a échoué, serait irréparable.

    Appelée AVANT le `commit()` de l'appelant, comme `_invalider_cache` : une
    écriture annulée n'indexe rien.
    """
    try:
        from app.services import memoire_potager

        memoire_potager.synchroniser_evenement(db, event)
    except Exception as e:
        log.warning(
            "⚠️ [US-141] Indexation de la mémoire impossible (%s) — la note est enregistrée, "
            "l'index se rattrapera à la prochaine reprise", type(e).__name__,
        )


def _oublier_memoire(db: Session, ctx: TenantContext, evenement_id: int) -> None:
    """[US-141 / CA11] Retire de la mémoire la note d'un événement qui disparaît.

    Appelée AVANT la suppression : « aucune mémoire orpheline ne survit à la
    donnée dont elle dérive » ne se vérifie qu'à condition que le retrait parte
    dans la même transaction que la suppression."""
    try:
        from app.services import memoire_potager

        memoire_potager.oublier_evenement(db, ctx.potager_id, evenement_id)
    except Exception as e:
        log.warning("⚠️ [US-141] Oubli de la mémoire impossible (%s)", type(e).__name__)


# ── Écriture ──────────────────────────────────────────────────────────────────
def _verifier_position_rang(db: Session, ctx: TenantContext, parsed: dict, parcelle_obj) -> None:
    """[US-326 / CA5, G4, P4] Une position de rang dite (« au rang 3 ») est contrôlée
    AVANT l'écriture, par `app.services.geometrie` — le seul à connaître la règle
    du rang partagé. Sans position ni longueur dites, rien n'est vérifié : la
    culture prendra le premier rang libre à la lecture du plan (G5)."""
    position = _to_int(parsed.get("rang_position"))
    longueur = _to_float(parsed.get("rang_longueur_m"))
    if position is None and longueur is None:
        return
    from app.services import geometrie as svc_geometrie
    if normalize_action(parsed.get("action")) not in ("plantation", "semis"):
        raise PositionRangRefuseeError("Seuls un semis ou une plantation se posent à un rang.")
    try:
        svc_geometrie.verifier_position_rang(
            db, ctx.potager_id, parcelle=parcelle_obj,
            culture=parsed.get("culture"), variete=parsed.get("variete"),
            rang_position=position, rang_multiplicateur=_to_int(parsed.get("rang")),
            rang_longueur_m=longueur,
        )
    except svc_geometrie.PositionRangRefuseeError as e:
        log.info("[US-326] Position de rang refusée : %s", e)
        raise PositionRangRefuseeError(str(e)) from None


def creer_evenement_depuis_parse(db: Session, ctx: TenantContext, parsed: dict, texte_original: str) -> Evenement:
    """[Enregistrement d'un item parsé ; ex-POST /parse et POST /voice, retirés par US-274] Crée un événement depuis un item parsé par Groq,
    avec héritage automatique de type_organe_recolte depuis culture_config."""
    require_role(ctx, "editor", "enregistrer d'action")
    require_potager_non_archive(db, ctx, "enregistrer d'action")
    from database.models import CultureConfig

    nom_parcelle = parsed.get("parcelle")
    parcelle_obj = resolve_parcelle(db, nom_parcelle, potager_id=ctx.potager_id) if nom_parcelle else None
    if normalize_action(parsed.get("action")) == "deplacement":
        resoudre_lot_deplacement(db, ctx, parsed, parcelle_obj)   # [US-211, US-241]
    if normalize_action(parsed.get("action")) == "cloture_lot":
        resoudre_lot_cloture(db, ctx, parsed)   # [US-216]
    if normalize_action(parsed.get("action")) == "levee":
        resoudre_lot_levee(db, ctx, parsed)   # [US-212]
    valider_evenement(
        db, ctx,
        action=parsed.get("action"), culture=parsed.get("culture"),
        variete=parsed.get("variete"), parcelle=parcelle_obj,
        # [US-224] La quantité est transmise pour toutes les actions : la règle 9
        # (nombre de plants obligatoire) et les plafonds de stock la lisent. Avant,
        # seul `deplacement` la recevait — l'ancien `POST /parse` (retiré par US-274) écrivait donc sans contrôle.
        quantite=_to_float(parsed.get("quantite")),
        unite=parsed.get("unite"), texte=texte_original,
        contexte_semis=svc_contexte_semis.contexte_depuis_saisie(parsed, texte_original),
        a_la_creation=True, date_geste=parse_date(parsed.get("date")),
    )
    _verifier_position_rang(db, ctx, parsed, parcelle_obj)   # [US-326]
    action_norm = normalize_action(parsed.get("action"))
    event = Evenement(
        type_action=action_norm,
        culture=parsed.get("culture"),
        variete=parsed.get("variete"),
        quantite=_to_float(parsed.get("quantite")),
        unite=_normalize_unite_denombrement(parsed.get("unite"), action_norm),
        parcelle_id=parcelle_obj.id if parcelle_obj else None,
        rang=parsed.get("rang"),
        rang_position=_to_int(parsed.get("rang_position")),     # [US-326] la POSITION
        rang_longueur_m=_to_float(parsed.get("rang_longueur_m")),  # [US-326 / P4]
        duree=_to_int(parsed.get("duree_minutes")),
        traitement=parsed.get("traitement"),
        commentaire=parsed.get("commentaire"),
        texte_original=texte_original,
        date=parse_date(parsed.get("date")),
        nb_graines_semees=_to_int(parsed.get("nb_graines_semees")),
        nb_plants_godets=_to_int(parsed.get("nb_plants_godets")),
        origine_graines_id=(   # [US-211] le lot déplacé ; [US-216] le lot clôturé
            _to_int(parsed.get("origine_graines_id"))
            if action_norm in ("perte_godet", "vendu", "deplacement", "cloture_lot", "levee") else None
        ),   # [US-224] perte et vente imputées au lot cité, comme `creer_evenement_confirme`
        origine_parsing=_origine_parsing(parsed),
        date_source=_date_source(parsed),
        contexte_semis=svc_contexte_semis.contexte_depuis_saisie(parsed, texte_original),
        levee_terminee=_levee_terminee(parsed, action_norm),   # [US-212]
        parcelle_origine_id=_parcelle_origine(parsed, action_norm),   # [US-241]
        potager_id=ctx.potager_id,
    )
    if event.culture:
        cfg = (
            db.query(CultureConfig)
            .filter(
                CultureConfig.nom == event.culture,
                or_(CultureConfig.potager_id == ctx.potager_id, CultureConfig.potager_id.is_(None)),
            )
            .first()
        )
        if cfg:
            event.type_organe_recolte = cfg.type_organe_recolte
    _invalider_cache(db, ctx, event.culture, event.type_action)
    db.add(event)
    db.commit()
    db.refresh(event)
    svc_actions_menees.noter_evenement(db, ctx, event)   # [US-261 / CA1] le geste devient une action menée
    return event


def creer_evenement_ligne(db: Session, ctx: TenantContext, parsed: dict, texte_original: str) -> Evenement:
    """[/parse multi-lignes bot.py] Crée un événement pour UNE ligne d'un message multi-actions
    (pas d'héritage type_organe — comportement historique de _parse_multi)."""
    require_role(ctx, "editor", "enregistrer d'action")
    require_potager_non_archive(db, ctx, "enregistrer d'action")
    nom_parcelle = parsed.get("parcelle")
    parcelle_obj = resolve_parcelle(db, nom_parcelle, potager_id=ctx.potager_id) if nom_parcelle else None
    if normalize_action(parsed.get("action")) == "deplacement":
        resoudre_lot_deplacement(db, ctx, parsed, parcelle_obj)   # [US-211, US-241]
    if normalize_action(parsed.get("action")) == "cloture_lot":
        resoudre_lot_cloture(db, ctx, parsed)   # [US-216]
    if normalize_action(parsed.get("action")) == "levee":
        resoudre_lot_levee(db, ctx, parsed)   # [US-212]
    valider_evenement(
        db, ctx,
        action=parsed.get("action"), culture=parsed.get("culture"),
        variete=parsed.get("variete"), parcelle=parcelle_obj,
        quantite=_to_float(parsed.get("quantite")),   # [US-224] toutes actions (cf. depuis_parse)
        unite=parsed.get("unite"), texte=texte_original,
        contexte_semis=svc_contexte_semis.contexte_depuis_saisie(parsed, texte_original),
        a_la_creation=True,
        origine_graines_id=_to_int(parsed.get("origine_graines_id")),
        date_geste=parse_date(parsed.get("date")),
    )
    _verifier_position_rang(db, ctx, parsed, parcelle_obj)   # [US-326]
    action_norm = normalize_action(parsed.get("action"))
    event = Evenement(
        type_action=action_norm,
        culture=parsed.get("culture"),
        variete=parsed.get("variete"),
        quantite=_to_float(parsed.get("quantite")),
        unite=_normalize_unite_denombrement(parsed.get("unite"), action_norm),
        parcelle_id=parcelle_obj.id if parcelle_obj else None,
        rang=_to_int(parsed.get("rang")),
        rang_position=_to_int(parsed.get("rang_position")),     # [US-326] la POSITION
        rang_longueur_m=_to_float(parsed.get("rang_longueur_m")),  # [US-326 / P4]
        duree=_to_int(parsed.get("duree_minutes")),
        traitement=parsed.get("traitement"),
        commentaire=parsed.get("commentaire"),
        texte_original=texte_original,
        date=parse_date(parsed.get("date")),
        nb_graines_semees=_to_int(parsed.get("nb_graines_semees")),
        nb_plants_godets=_to_int(parsed.get("nb_plants_godets")),
        origine_graines_id=(   # [US-211] le lot déplacé ; [US-216] le lot clôturé
            _to_int(parsed.get("origine_graines_id"))
            if action_norm in ("perte_godet", "vendu", "deplacement", "cloture_lot", "levee") else None
        ),   # [US-224] perte et vente imputées au lot cité, comme `creer_evenement_confirme`
        origine_parsing=_origine_parsing(parsed),
        date_source=_date_source(parsed),
        contexte_semis=svc_contexte_semis.contexte_depuis_saisie(parsed, texte_original),
        levee_terminee=_levee_terminee(parsed, action_norm),   # [US-212]
        parcelle_origine_id=_parcelle_origine(parsed, action_norm),   # [US-241]
        potager_id=ctx.potager_id,
    )
    _invalider_cache(db, ctx, event.culture, event.type_action)
    db.add(event)
    db.commit()
    db.refresh(event)
    svc_actions_menees.noter_evenement(db, ctx, event)   # [US-261 / CA1] le geste devient une action menée
    return event


def creer_evenement_confirme(db: Session, ctx: TenantContext, parsed: dict, texte: str, parcelle_obj) -> Evenement:
    """[US-021] Sauvegarde effective après confirmation utilisateur (ex-_do_save_items).
    `parcelle_obj` est déjà résolu par l'appelant (qui gère le cas "parcelle inconnue" en
    interrompant le flux Telegram avant d'appeler cette fonction). Mute `parsed` en place
    (unité normalisée, variété héritée) — l'appelant l'utilise ensuite pour le récapitulatif."""
    require_role(ctx, "editor", "enregistrer d'action")
    require_potager_non_archive(db, ctx, "enregistrer d'action")
    type_organe_semis: Optional[str] = None
    if normalize_action(parsed.get("action")) == "semis":
        unite_normalisee = _normalize_unite_semis(parsed.get("unite"), texte)
        if unite_normalisee != (parsed.get("unite") or "").lower().strip():
            log.info(
                "[US-037] Unité semis '%s' normalisée en '%s' (culture=%s)",
                parsed.get("unite"), unite_normalisee, parsed.get("culture"),
            )
        # [US-402 / CA21] Sans quantité, aucune unité : « graines » tout seul se lirait « 0 graine ».
        parsed["unite"] = unite_normalisee if parsed.get("quantite") else None

        culture_semis = (parsed.get("culture") or "").strip()
        if culture_semis:
            type_organe_semis = get_type_organe(db, culture_semis, potager_id=ctx.potager_id)

    source_evenement_ids: Optional[str] = parsed.get("source_evenement_ids")
    if normalize_action(parsed.get("action")) == "plantation" and parsed.get("culture"):
        variete_src, src_ids = _find_plantation_sources(
            db, parsed["culture"], parsed.get("variete"), float(parsed.get("quantite") or 0),
            potager_id=ctx.potager_id,
            jour=parse_date(parsed.get("date")).date(),
        )
        if variete_src and not parsed.get("variete"):
            parsed["variete"] = variete_src
            log.info(f"[US-029 CA5] Variété '{variete_src}' héritée du godet → plantation '{parsed['culture']}'")
        if src_ids and not (parsed.get("_lot_numero") and source_evenement_ids):
            # [US-209 / CA5] Une plantation qui cite son lot garde SON chaînage.
            source_evenement_ids = src_ids
            log.info(f"[US-029 CA7] source_evenement_ids='{src_ids}' pour plantation '{parsed.get('culture')}'")

    if normalize_action(parsed.get("action")) == "deplacement":
        # [US-211] Le lot visé et la destination sont contrôlés avant l'écriture ;
        # `parsed` reçoit le semis du lot (`origine_graines_id`) et sa culture.
        # [US-241] Avec une quantité : l'origine, le plafond et la coupe du lot.
        resoudre_lot_deplacement(db, ctx, parsed, parcelle_obj)

    if normalize_action(parsed.get("action")) == "cloture_lot":
        # [US-216] Le lot et ce qu'il solde sont relus à l'instant de la confirmation.
        resoudre_lot_cloture(db, ctx, parsed)

    if normalize_action(parsed.get("action")) == "levee":
        # [US-212] Le lot est relu à l'instant de la confirmation (il a pu être clôturé).
        resoudre_lot_levee(db, ctx, parsed)
        # [US-320] Une levée en pleine terre porte la parcelle de son semis.
        if parsed.get("_levee_pleine_terre") and parcelle_obj is None and parsed.get("parcelle"):
            parcelle_obj = resolve_parcelle(db, parsed["parcelle"], potager_id=ctx.potager_id)

    fins: list[dict] = []
    if normalize_action(parsed.get("action")) == "fin_culture":
        # [US-320] Ce qui reste de la culture est relu à l'instant de la confirmation.
        parcelle_obj, fins = preparer_fin_culture(db, ctx, parsed, parcelle_obj)
        if fins:
            parsed["variete"] = fins[0]["variete"]
            parsed["quantite"] = fins[0]["quantite"]
            parsed["unite"] = fins[0]["unite"]

    # [US-364 / CA1, CA2, CA4] Récolte, perte, soin : la culture de saison du geste, écrite
    # dans `source_evenement_ids` (la plantation garde ses godets, CA7). Une fin de culture
    # cite les séries qu'elle termine, une ligne par variété. Jamais de refus ici.
    from app.services import rattachement_culture as svc_rattachement

    action_lien = normalize_action(parsed.get("action"))
    if action_lien in svc_rattachement.ACTIONS_RATTACHEES:
        if action_lien == "fin_culture":
            jour_fin = parse_date(parsed.get("date")).date()
            for fin in fins:
                # [US-374] Le plan ignore un semis sans quantité : on garde alors le lien connu d'avance.
                fin["series"] = svc_rattachement.series_de_fin(
                    db, ctx, parsed.get("culture") or "", fin["variete"], parcelle_obj, jour_fin,
                ) or fin.get("connues")
            source_evenement_ids = fins[0]["series"] if fins else None
        else:
            parcelle_obj, source_evenement_ids = svc_rattachement.rattacher(db, ctx, parsed, parcelle_obj)

    valider_evenement(
        db, ctx,
        action=parsed.get("action"), culture=parsed.get("culture"),
        variete=parsed.get("variete"), parcelle=parcelle_obj,
        nom_parcelle_brut=parsed.get("parcelle"),
        quantite=_to_float(parsed.get("quantite")),
        unite=parsed.get("unite"),
        texte=texte,
        contexte_semis=svc_contexte_semis.contexte_depuis_saisie(parsed, texte),
        a_la_creation=True,                                           # [US-224]
        origine_graines_id=_to_int(parsed.get("origine_graines_id")),   # [US-224] plafond par lot
        date_geste=parse_date(parsed.get("date")),                      # [US-320 / E10]
    )

    _verifier_position_rang(db, ctx, parsed, parcelle_obj)   # [US-326]
    action_norm = normalize_action(parsed.get("action"))
    event = Evenement(
        type_action=action_norm,
        culture=parsed.get("culture"),
        variete=parsed.get("variete"),
        quantite=_to_float(parsed.get("quantite")),
        unite=_normalize_unite_denombrement(parsed.get("unite"), action_norm),
        parcelle_id=parcelle_obj.id if parcelle_obj else None,
        rang=_to_int(parsed.get("rang")),
        rang_position=_to_int(parsed.get("rang_position")),     # [US-326] la POSITION
        rang_longueur_m=_to_float(parsed.get("rang_longueur_m")),  # [US-326 / P4]
        duree=_to_int(parsed.get("duree_minutes")),
        traitement=parsed.get("traitement"),
        commentaire=parsed.get("commentaire"),
        texte_original=texte,
        date=parse_date(parsed.get("date")),
        nb_graines_semees=_to_int(parsed.get("nb_graines_semees")),
        nb_plants_godets=_to_int(parsed.get("nb_plants_godets")),
        source_evenement_ids=source_evenement_ids,
        # [US-209 / CA5] Perte ou vente de plants imputée au lot cité.
        origine_graines_id=(
            _to_int(parsed.get("origine_graines_id"))
            if action_norm in ("perte_godet", "vendu", "deplacement", "cloture_lot", "levee") else None   # [US-211] lot déplacé ; [US-216] clôturé
        ),
        type_organe_recolte=type_organe_semis,
        origine_parsing=_origine_parsing(parsed),
        date_source=_date_source(parsed),
        # [US-069 / CA1-CA3] Dit dans la phrase, ou confirmé au bot — jamais
        # une proposition restée sans réponse (`_contexte_propose`).
        contexte_semis=svc_contexte_semis.contexte_depuis_saisie(parsed, texte),
        levee_terminee=_levee_terminee(parsed, action_norm),   # [US-212]
        parcelle_origine_id=_parcelle_origine(parsed, action_norm),   # [US-241]
        potager_id=ctx.potager_id,
    )
    _invalider_cache(db, ctx, event.culture, event.type_action)
    db.add(event)
    # [US-320] Une fin de culture sur une parcelle qui porte plusieurs variétés : un
    # événement par variété, pour que le stock par variété retire chacune de son reste.
    autres: list[Evenement] = []
    for fin in fins[1:]:
        autre = Evenement(
            type_action=event.type_action, culture=event.culture, variete=fin["variete"],
            quantite=fin["quantite"], unite=_normalize_unite_denombrement(fin["unite"], action_norm),
            parcelle_id=event.parcelle_id, commentaire=event.commentaire,
            texte_original=texte, date=event.date, origine_parsing=event.origine_parsing,
            date_source=event.date_source, potager_id=ctx.potager_id,
            source_evenement_ids=fin.get("series"),   # [US-364] les séries de SA variété
        )
        db.add(autre)
        autres.append(autre)
    db.commit()
    db.refresh(event)
    svc_actions_menees.noter_evenement(db, ctx, event)   # [US-261 / CA1] le geste devient une action menée
    for autre in autres:
        db.refresh(autre)
        svc_actions_menees.noter_evenement(db, ctx, autre)
    log.info(
        f"💾 DB SAVE        : id={event.id} | action={event.type_action} | culture={event.culture} "
        f"| qte={event.quantite} {event.unite or ''} | parcelle={event.parcelle_id} | date={event.date}"
        f" | contexte_semis={event.contexte_semis}"
    )
    return event


def creer_evenement_godet(db: Session, ctx: TenantContext, parsed: dict, texte: str) -> Evenement:
    """[US-029] Sauvegarde une mise en godet avec auto-link au semis parent + héritage variété."""
    require_role(ctx, "editor", "enregistrer d'action")
    require_potager_non_archive(db, ctx, "enregistrer d'action")
    culture_str = parsed.get("culture") or ""
    variete_str = parsed.get("variete")

    # [fix garde-fou graines du lot] Nombre de graines que ce repiquage solde sur son
    # lot parent — même repli qu'US-065/CA2 : le « sur N graines » s'il est déclaré,
    # sinon les plants repiqués. Calculé en tête car il conditionne le choix du lot.
    nb_graines_val = _to_int(parsed.get("nb_graines_semees"))
    nb_plants_val = _to_int(parsed.get("nb_plants_godets"))
    graines_demandees = nb_graines_val or nb_plants_val or 0

    # [US-224] Règle 9 pour la mise en godet : sans nombre de plants, le godet n'entre
    # pas en stock et son lot reste « indéterminé » (constaté sur #588, #589, #593).
    # Le seul passe-droit est le choix EXPLICITE du jardinier (« Je ne sais pas »,
    # marqueur `_plants_demandes` posé par le bot) — jamais l'omission.
    if not nb_plants_val and not parsed.get("_plants_demandes"):
        raise QuantiteManquanteError("mise_en_godet", culture_str)

    # [fix rattachement lot godet] Trois chemins, dans cet ordre de priorité :
    #   1. lot explicitement désigné par le jardinier (menu inline du bot) ;
    #   2. déduction automatique s'il n'existe qu'un seul lot capable ;
    #   3. aucun lien (godet orphelin) — mais uniquement si la culture n'a AUCUN
    #      lot de semis, sinon c'est un refus (AucunLotDisponibleError).
    # La déduction (2) ne considère plus TOUS les semis de la culture — elle se
    # limite aux lots de PÉPINIÈRE capables d'absorber le repiquage. Un semis de
    # pleine terre ne produit jamais de godet.
    origine_graines_id: Optional[int] = _to_int(parsed.get("origine_graines_id"))
    semis_parent_variete: Optional[str] = None

    if origine_graines_id is not None:
        semis_parent = db.get(Evenement, origine_graines_id)
        if (
            semis_parent is None
            or semis_parent.potager_id != ctx.potager_id
            or semis_parent.type_action != "semis"
        ):
            raise LotSemisInconnuError(origine_graines_id)
        semis_parent_variete = semis_parent.variete
        parsed["_lot_numero"] = semis_parent.numero_lot   # [US-209 / CA8]
        log.info(
            "[fix rattachement lot godet] Godet rattaché au lot choisi id=%s (%s) pour '%s'",
            origine_graines_id, str(semis_parent.date)[:10], culture_str,
        )
    else:
        candidats = lots_candidats_mise_en_godet(
            db, culture_str, variete_str, potager_id=ctx.potager_id,
            graines_requises=graines_demandees,
        )
        if len(candidats) == 1:
            origine_graines_id   = candidats[0]["semis_id"]
            semis_parent_variete = candidats[0]["variete"]
            parsed["_lot_numero"] = candidats[0].get("numero_lot")   # [US-209 / CA8]
            log.info(f"[US-029 CA3] Godet lié au semis id={origine_graines_id} pour '{culture_str}/{variete_str}'")
        elif len(candidats) > 1:
            # Ambiguïté non levée en amont. Enregistrer un orphelin ici rouvrirait
            # la porte que `AucunLotDisponibleError` vient de fermer : des lots
            # existent et peuvent porter ce repiquage, seul leur choix manque.
            # Aucun lot n'est tiré au hasard — c'est un refus, pas un contournement.
            log.warning(
                "[fix garde-fou graines du lot] Refus : %d lots candidats pour '%s/%s', "
                "aucun désigné — le lot doit être choisi, jamais deviné",
                len(candidats), culture_str, variete_str,
            )
            raise LotIndetermineError(culture_str, variete_str, len(candidats))
        elif graines_demandees > 0:
            # [fix garde-fou graines du lot] Aucun lot capable. Deux situations que
            # la liste vide ne distingue pas — et dont une seule est légitime.
            tous_les_lots = lots_pepiniere_du_couple(
                db, culture_str, variete_str, potager_id=ctx.potager_id
            )
            if tous_les_lots:
                meilleur_reste = max(graines_restantes(lot) for lot in tous_les_lots)
                log.warning(
                    "[fix garde-fou graines du lot] Refus : %d plant(s) de '%s/%s' demandés alors "
                    "qu'aucun des %d lot(s) de semis ne peut les fournir (meilleur reste : %d)",
                    graines_demandees, culture_str, variete_str, len(tous_les_lots), meilleur_reste,
                )
                raise AucunLotDisponibleError(
                    culture_str, variete_str, graines_demandees, meilleur_reste,
                )
            # Aucun semis du tout pour cette culture : godet sans parent légitime
            # (plants achetés, bouture, don) — comportement historique conservé.

    # [US-029 CA4] Héritage de la variété depuis le semis parent, quel que soit le
    # chemin de rattachement emprunté ci-dessus.
    if origine_graines_id is not None and not variete_str and semis_parent_variete:
        parsed["variete"] = semis_parent_variete
        variete_str = semis_parent_variete
        log.info(f"[US-029 CA4] Variété '{variete_str}' héritée du semis id={origine_graines_id} pour '{culture_str}'")

    # [US-049] Appel systématique — "mise_en_godet" est une action source (introduit
    # légitimement une nouvelle culture), donc toujours un no-op ici, mais l'appel
    # reste présent pour que ce point d'écriture ne soit jamais oublié si les règles
    # évoluent (cf. CA5 : parcourir toutes les fonctions d'écriture).
    # [US-210 / CA1, CA2] La pépinière où l'on pose les godets : dite, jamais devinée.
    # Non dite → sans parcelle, comme avant. Nommée mais inconnue ou ordinaire → refus.
    parcelle_godet: Optional[Parcelle] = None
    nom_parcelle_godet = parsed.get("parcelle")
    if nom_parcelle_godet:
        parcelle_godet = resolve_parcelle(db, nom_parcelle_godet, potager_id=ctx.potager_id)
    valider_evenement(
        db, ctx, action="mise_en_godet", culture=culture_str, variete=variete_str,
        parcelle=parcelle_godet, nom_parcelle_brut=nom_parcelle_godet,
        unite=parsed.get("unite"), texte=texte,
    )

    # [fix bug id=355] nb_plants_godets ne peut jamais dépasser nb_graines_semees
    # (taux de réussite > 100% impossible) — bloqué avant écriture, pas seulement
    # affiché tel quel dans le récapitulatif.
    if nb_graines_val and nb_plants_val and nb_plants_val > nb_graines_val:
        raise TauxGerminationImpossibleError(nb_plants_val, nb_graines_val)

    # [fix garde-fou graines du lot] Contrôle du CUMUL sur le lot parent, que le
    # garde-fou ci-dessus ne voit pas : il ne compare qu'un lot de godet à lui-même.
    # Dès lors que le lot est connu et sa quantité semée renseignée, on ne peut pas
    # en solder plus de graines qu'il n'en reste.
    if origine_graines_id is not None:
        lot_parent = lot_pepiniere_par_semis(db, origine_graines_id, potager_id=ctx.potager_id)
        if lot_parent and lot_parent["graines_semees"] > 0 and graines_demandees > 0:
            # [US-212] jamais « en germination » : une levée terminée la ramène à 0. Les non-levées
            # qu'elle a soldées restent comptées : « 40 plants sur 48 » les solde avec les levés.
            restantes = graines_restantes(lot_parent) + int(lot_parent.get("graines_non_levees_soldees") or 0)
            if graines_demandees > restantes:
                log.warning(
                    "[fix garde-fou graines du lot] Refus : %d graines demandées sur le lot #%s "
                    "qui n'en a plus que %d (sur %d semées) — culture='%s'",
                    graines_demandees, origine_graines_id, restantes,
                    lot_parent["graines_semees"], culture_str,
                )
                raise LotGrainesEpuiseesError(
                    origine_graines_id, graines_demandees, restantes, lot_parent["graines_semees"],
                )

    event = Evenement(
        type_action="mise_en_godet",
        culture=culture_str,
        variete=parsed.get("variete"),
        quantite=_to_float(parsed.get("quantite")),
        unite=_normalize_unite_denombrement(parsed.get("unite"), "mise_en_godet"),
        parcelle_id=parcelle_godet.id if parcelle_godet else None,
        rang=None,
        duree=None,
        traitement=None,
        commentaire=parsed.get("commentaire"),
        texte_original=texte,
        date=parse_date(parsed.get("date")),
        nb_graines_semees=_to_int(parsed.get("nb_graines_semees")),
        nb_plants_godets=_to_int(parsed.get("nb_plants_godets")),
        origine_graines_id=origine_graines_id,
        origine_parsing=_origine_parsing(parsed),
        date_source=_date_source(parsed),
        potager_id=ctx.potager_id,
    )
    _invalider_cache(db, ctx, event.culture, event.type_action)
    db.add(event)
    db.commit()
    db.refresh(event)
    svc_actions_menees.noter_evenement(db, ctx, event)   # [US-261 / CA1] le geste devient une action menée
    log.info(f"💾 GODET SAVE : id={event.id} culture={event.culture} variete={event.variete} origine={origine_graines_id}")
    return event


def creer_evenement_observation(db: Session, ctx: TenantContext, fields: dict, texte: str, label: str) -> Evenement:
    """[US-038] Sauvegarde une note/observation comme Evenement(type_action='observation')."""
    require_role(ctx, "editor", "enregistrer d'action")
    require_potager_non_archive(db, ctx, "enregistrer d'action")
    parcelle_obj = None
    nom_parcelle = fields.get("parcelle")
    if nom_parcelle:
        parcelle_obj = resolve_parcelle(db, nom_parcelle, potager_id=ctx.potager_id)
        if parcelle_obj is None:
            log.warning(f"⚠️ [US-038] PARCELLE INCONNUE : {nom_parcelle!r} — note enregistrée sans parcelle")

    # [US-364 / CA4] Une note qui nomme une culture sans ambiguïté lui est rattachée ; jamais de question.
    from app.services import rattachement_culture as svc_rattachement

    note = {"action": "observation", "culture": fields.get("culture"), "variete": fields.get("variete"),
            "date": fields.get("date"), "parcelle": nom_parcelle if parcelle_obj is not None else None}
    parcelle_obj, lien_culture = svc_rattachement.rattacher(db, ctx, note, parcelle_obj)

    valider_evenement(
        db, ctx,
        action="observation", culture=fields.get("culture"),
        variete=note.get("variete"), parcelle=parcelle_obj,
    )

    event = Evenement(
        type_action=normalize_action("observation"),
        culture=fields.get("culture"),
        variete=note.get("variete"),
        parcelle_id=parcelle_obj.id if parcelle_obj else None,
        source_evenement_ids=lien_culture,   # [US-364 / CA4]
        duree=_to_int(fields.get("duree_minutes")),
        traitement=fields.get("traitement"),
        commentaire=f"[{label}] {fields['constat']}",
        texte_original=texte,
        date=parse_date(fields.get("date")),
        potager_id=ctx.potager_id,
    )
    _invalider_cache(db, ctx, event.culture, event.type_action)
    db.add(event)
    # [US-141 / CA2] `flush()` avant l'indexation : la référence du document de
    # mémoire dérive de l'identifiant de l'événement, qui n'existe pas avant.
    # L'ensemble part dans un seul `commit()` — l'indexation est donc
    # automatique à l'enregistrement, sans action du jardinier ni second aller-
    # retour en base perceptible.
    db.flush()
    _indexer_memoire(db, event)
    db.commit()
    db.refresh(event)
    svc_actions_menees.noter_evenement(db, ctx, event)   # [US-261 / CA1] le geste devient une action menée
    log.info(f"💾 DB SAVE [US-038] : id={event.id} | culture={event.culture} | parcelle_id={event.parcelle_id}")
    return event


def creer_evenement_perte(db: Session, ctx: TenantContext, item: dict, texte: str) -> Evenement:
    """[perte / perte_godet] Sauvegarde directe depuis un callback inline (ex-_save_perte_item)."""
    require_role(ctx, "editor", "enregistrer d'action")
    require_potager_non_archive(db, ctx, "enregistrer d'action")
    # [US-364 / CA1] Une perte au potager se rattache à sa culture (choisie au bouton, ou
    # seule en place) : elle prend alors SA parcelle. Sinon, comme avant, ni lien ni parcelle.
    parcelle_obj, lien_culture = None, None
    if normalize_action(item.get("action")) == "perte":
        from app.services import rattachement_culture as svc_rattachement

        dite = resolve_parcelle(db, item["parcelle"], potager_id=ctx.potager_id) if item.get("parcelle") else None
        copie = {k: v for k, v in item.items() if k != "parcelle" or dite is not None}
        parcelle_obj, lien_culture = svc_rattachement.rattacher(db, ctx, copie, dite)
        if lien_culture is not None:
            item["variete"] = copie.get("variete")
            item["parcelle"] = copie.get("parcelle")
        else:
            parcelle_obj = None
    valider_evenement(
        db, ctx,
        action=item.get("action"), culture=item.get("culture"),
        variete=item.get("variete"), parcelle=parcelle_obj,   # [US-364] la parcelle de la culture rattachée, sinon aucune
        quantite=_to_float(item.get("quantite")),
        unite=item.get("unite"), texte=texte,   # [US-224] règle US-199 rejouée comme ailleurs
        a_la_creation=True,
        origine_graines_id=_to_int(item.get("origine_graines_id")),
    )
    event = Evenement(
        type_action=item.get("action"),
        culture=item.get("culture"),
        variete=item.get("variete"),
        quantite=_to_float(item.get("quantite")),
        unite=_normalize_unite_denombrement(item.get("unite"), item.get("action")) or "plants",
        parcelle_id=parcelle_obj.id if parcelle_obj is not None else None,
        source_evenement_ids=lien_culture,   # [US-364]
        commentaire=item.get("commentaire"),
        texte_original=texte,
        # [US-224] La perte citant son lot lui est imputée — comme `creer_evenement_confirme`.
        origine_graines_id=(
            _to_int(item.get("origine_graines_id"))
            if normalize_action(item.get("action")) in ("perte_godet", "vendu") else None
        ),
        date=parse_date(item.get("date")),
        origine_parsing=_origine_parsing(item),
        date_source=_date_source(item),
        potager_id=ctx.potager_id,
    )
    _invalider_cache(db, ctx, event.culture, event.type_action)
    db.add(event)
    db.commit()
    db.refresh(event)
    svc_actions_menees.noter_evenement(db, ctx, event)   # [US-261 / CA1] le geste devient une action menée
    log.info(f"💾 PERTE SAVE : id={event.id} action={event.type_action} culture={event.culture} variete={event.variete} qte={event.quantite}")
    return event


def corriger_evenement(db: Session, ctx: TenantContext, evenement_id: int, corrections: dict, trace: str) -> Optional[Evenement]:
    """[/corriger étape 5] Applique les champs modifiés + trace d'auditabilité."""
    require_role(ctx, "editor", "corriger un événement")
    require_potager_non_archive(db, ctx, "corriger un événement")
    event = db.get(Evenement, evenement_id)
    if event is None or event.potager_id != ctx.potager_id:
        return None

    # [US-049] Calcule l'état final (action/culture/variété/parcelle) qu'aurait
    # l'événement APRÈS application des corrections, et le valide AVANT toute
    # mutation — une correction manuelle reste soumise aux mêmes invariants
    # qu'une création (ex: corriger la parcelle vers un endroit incohérent avec
    # la culture/variété doit être refusé, pas seulement pour les nouveaux events).
    # [US-095 / CA7] État AVANT correction, capturé ici parce qu'il aura
    # disparu après les mutations : corriger « récolte de tomates » en
    # « récolte de courgettes » périme les réponses des DEUX cultures, pas
    # seulement de la nouvelle. Invalider l'une sans l'autre laisserait le
    # stock de tomates figé sur une récolte qui n'existe plus.
    culture_avant = event.culture
    action_avant  = event.type_action
    # [US-262] L'état d'avant, retenu avec la correction parmi les actions menées.
    instantane_avant = svc_actions_menees.instantane_avant_correction(db, event)

    action_final   = corrections.get("action", event.type_action)
    culture_final  = corrections.get("culture", event.culture)
    variete_final  = corrections.get("variete", event.variete)
    quantite_final = corrections.get("quantite", event.quantite)
    unite_final    = corrections.get("unite", event.unite)
    # [US-199 / CA1] Une correction d'unité passe par la même table qu'une création :
    # « 4 m » corrigé sur un semis s'écrit `ml`, jamais « m » brut.
    if "unite" in corrections:
        unite_impl = normaliser_unite_implantation(unite_final, normalize_action(action_final))
        if unite_impl:
            corrections = {**corrections, "unite": unite_impl}
            unite_final = unite_impl
    if "parcelle" in corrections:
        parcelle_id_final = corrections.get("_parcelle_id")
    else:
        parcelle_id_final = event.parcelle_id
    parcelle_final = db.get(Parcelle, parcelle_id_final) if parcelle_id_final else None
    # [US-320 / E10] Rejouée seulement quand la correction touche ce que la règle lit :
    # une récolte déjà en base après une fin reste corrigeable en quantité ou en note.
    date_final = None
    if {"date", "parcelle", "culture", "variete", "action"} & set(corrections):
        date_final = parse_date(corrections["date"]) if "date" in corrections else event.date
    valider_evenement(
        db, ctx, date_geste=date_final,
        action=action_final, culture=culture_final,
        variete=variete_final, parcelle=parcelle_final,
        quantite=_to_float(quantite_final),
        unite=unite_final,
        contexte_semis=corrections.get("contexte_semis", event.contexte_semis),
    )

    # [US-069 / CA1, CA4] Le contexte se corrige comme tout champ — et tombe de
    # lui-même si la correction fait de l'événement autre chose qu'un semis. Une
    # valeur illisible, ou un contexte demandé sur un autre geste, est refusé ici,
    # avant toute mutation : jamais un « aucun » silencieux à la place.
    est_semis_final = normalize_action(action_final) == svc_contexte_semis.ACTION_SEMIS
    if "contexte_semis" in corrections:
        contexte_final = svc_contexte_semis.normaliser_contexte(corrections["contexte_semis"])
        if contexte_final is not None and not est_semis_final:
            raise ValueError("Le contexte pépinière / pleine terre ne s'applique qu'à un semis.")
    else:
        contexte_final = event.contexte_semis if est_semis_final else None

    mapping = {
        "action": "type_action", "culture": "culture", "variete": "variete",
        "quantite": "quantite", "unite": "unite", "parcelle": "parcelle",
        "rang": "rang", "duree_minutes": "duree", "traitement": "traitement",
        "commentaire": "commentaire",
    }
    for champ, valeur in corrections.items():
        if champ == "_parcelle_id":
            continue
        col = mapping.get(champ, champ)
        if champ == "contexte_semis":
            continue   # [US-069 / CA4] traité après la boucle, sur l'action FINALE
        if champ == "date":
            setattr(event, "date", parse_date(valeur))
        elif champ == "quantite":
            setattr(event, col, _to_float(valeur))
        elif champ in ("rang", "duree_minutes"):
            setattr(event, col, _to_int(valeur))
        elif champ == "parcelle":
            event.parcelle_id = corrections.get("_parcelle_id")
        elif hasattr(event, col):
            setattr(event, col, valeur)

    # [US-069 / CA1, CA4] Contexte validé AVANT toute mutation (voir plus haut).
    event.contexte_semis = contexte_final

    event.texte_original = (event.texte_original or "") + trace
    # [US-095 / CA7] Une correction périme au même titre qu'une création — les
    # deux états, l'ancien et le nouveau.
    _invalider_cache(db, ctx, culture_avant, action_avant)
    _invalider_cache(db, ctx, event.culture, event.type_action)
    # [US-141 / CA11] C'est le texte CORRIGÉ qui doit ressortir. `synchroniser_`
    # gère les trois cas d'un même geste : une note corrigée voit ses fragments
    # remplacés, une note qui cesse d'en être une (action corrigée, commentaire
    # vidé) voit son document partir, et un événement structuré corrigé n'écrit
    # toujours rien.
    _indexer_memoire(db, event)
    db.commit()
    db.refresh(event)
    svc_actions_menees.noter_correction(db, ctx, event, instantane_avant)   # [US-262] corrigé, donc mené
    return event


def jumeau_de_recolte(db: Session, ctx: TenantContext, event: Evenement) -> Optional[Evenement]:
    """[US-402 / CA7] L'autre moitié d'une récolte dite en poids ET en pieds, None pour tout autre geste."""
    from utils.reste_pieds import poids_et_pieds

    if event is None or event.type_action != "recolte" or not event.culture:
        return None
    voisines = db.query(Evenement).filter(
        Evenement.potager_id == ctx.potager_id, Evenement.type_action == "recolte",
        Evenement.culture == event.culture,
    ).all()
    paires = poids_et_pieds(voisines)
    autre = paires.get(event.id) or next((p for p, n in paires.items() if n == event.id), None)
    return next((e for e in voisines if e.id == autre), None)


def supprimer_evenement(db: Session, ctx: TenantContext, evenement_id: int) -> bool:
    """[/corriger — suppression] Supprime un événement. Retourne False si introuvable.
    [US-402 / CA7] Une récolte en poids et en pieds est une seule récolte : ses deux moitiés partent."""
    require_role(ctx, "editor", "supprimer un événement")
    require_potager_non_archive(db, ctx, "supprimer un événement")
    event = db.get(Evenement, evenement_id)
    if event is None or event.potager_id != ctx.potager_id:
        return False
    jumeau = jumeau_de_recolte(db, ctx, event)
    for ligne in ([jumeau] if jumeau is not None else []) + [event]:
        event, evenement_id = ligne, ligne.id
        # [US-095 / CA7] Lu AVANT la suppression : après, il n'y a plus rien à lire
        # — et une réponse mémorisée qui survivrait à la disparition de la ligne
        # dont elle dérive est exactement le défaut que l'US interdit.
        _invalider_cache(db, ctx, event.culture, event.type_action)
        # [US-141 / CA11] Même raison, même ordre : lu et retiré AVANT la
        # suppression, dans la même transaction.
        _oublier_memoire(db, ctx, evenement_id)
        # [US-262] Ce qui part, lu avant de partir : l'annulation est retenue parmi les actions menées.
        instantane_avant = svc_actions_menees.instantane_avant_correction(db, event)
        resume = svc_actions_menees.resume_evenement(event, instantane_avant.get("parcelle"))
        db.delete(event)
        db.commit()
        log.info(f"🗑 SUPPRESSION     : id={evenement_id}")
        svc_actions_menees.noter_annulation(ctx, evenement_id, instantane_avant, resume)
    return True


def cycle_vie_culture(
    db: Session,
    ctx: TenantContext,
    culture: str,
    variete: Optional[str],
    semis_id: Optional[int] = None,
    sans_semis_rattache: bool = False,
) -> dict:
    """[GET /godets/detail] Cycle de vie complet semis → godets → plantations → ventes/pertes
    pour une (culture, variété).

    [US-065 / CA6] Le détail peut désormais être demandé pour UN LOT PRÉCIS et non
    plus seulement pour un couple culture + variété, afin que le panneau de détail
    de la pépinière puisse cibler le lot affiché :
      - `semis_id` : le lot issu de ce semis (le semis lui-même, les mises en godet
        qui s'y rattachent, et les plantations issues de ces godets) ;
      - `sans_semis_rattache=True` : le lot des mises en godet sans semis parent.
    Sans aucun des deux, le comportement historique (agrégé culture + variété) est
    conservé à l'identique.
    """
    from sqlalchemy.orm import joinedload

    culture_lower = culture.lower()
    pid = ctx.potager_id

    godet_q = (
        db.query(Evenement)
        .options(joinedload(Evenement.parcelle_rel))   # [US-211] où est posé chaque godet
        .filter(Evenement.type_action == "mise_en_godet", Evenement.potager_id == pid)
        .filter(func.lower(Evenement.culture) == culture_lower)
    )
    godet_q = godet_q.filter(func.lower(Evenement.variete) == variete.lower()) if variete else godet_q.filter(Evenement.variete.is_(None))
    # [US-065 CA6] Restriction au lot demandé
    if semis_id is not None:
        godet_q = godet_q.filter(Evenement.origine_graines_id == semis_id)
    elif sans_semis_rattache:
        godet_q = godet_q.filter(Evenement.origine_graines_id.is_(None))
    godet_events = godet_q.order_by(Evenement.date.asc()).all()

    godet_ids = {str(g.id) for g in godet_events}

    semis_q = (
        db.query(Evenement)
        .options(joinedload(Evenement.parcelle_rel))
        .outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.type_action == "semis", Evenement.potager_id == pid)
        .filter(func.lower(Evenement.culture) == culture_lower)
        .filter(or_(Evenement.parcelle_id.is_(None), Parcelle.est_pepiniere.is_(True)))
    )
    if semis_id is not None:
        # [US-065 CA6] Un lot = un semis : l'identifiant lève toute ambiguïté, le
        # filtre sur la variété n'a plus lieu d'être (celui sur la culture reste,
        # par sécurité, si la paire demandée est incohérente).
        semis_q = semis_q.filter(Evenement.id == semis_id)
    elif sans_semis_rattache:
        # Lot sans semis parent : par construction, aucun semis à afficher.
        semis_q = semis_q.filter(Evenement.id.is_(None))
    else:
        semis_q = semis_q.filter(func.lower(Evenement.variete) == variete.lower()) if variete else semis_q.filter(Evenement.variete.is_(None))
    semis_events = semis_q.order_by(Evenement.date.asc()).all()

    plantation_candidates = (
        db.query(Evenement)
        .options(joinedload(Evenement.parcelle_rel))
        .filter(Evenement.type_action == "plantation", Evenement.potager_id == pid)
        .filter(func.lower(Evenement.culture) == culture_lower)
        .filter(Evenement.source_evenement_ids.isnot(None))
        .order_by(Evenement.date.asc())
        .all()
    )
    linked_plantations = [
        p for p in plantation_candidates if godet_ids & set(p.source_evenement_ids.split(";"))
    ]

    # [INC-013] Depuis US-209, une vente ou une perte en godet porte le lot qu'elle
    # impute dans `origine_graines_id`. Pour un lot précis, seules celles de CE lot
    # remontent — sinon la perte du lot n° 7 s'affichait dans le cycle de vie de tous
    # les lots de la même culture. Sans paramètre de lot : lecture agrégée inchangée.
    def _restreindre_au_lot(q):
        if semis_id is not None:
            return q.filter(Evenement.origine_graines_id == semis_id)
        if sans_semis_rattache:
            return q.filter(Evenement.origine_graines_id.is_(None))
        return q

    vendu_q = (
        db.query(Evenement)
        .filter(Evenement.type_action == "vendu", Evenement.potager_id == pid)
        .filter(func.lower(Evenement.culture) == culture_lower)
    )
    vendu_q = vendu_q.filter(func.lower(Evenement.variete) == variete.lower()) if variete else vendu_q.filter(Evenement.variete.is_(None))
    sorties = _restreindre_au_lot(vendu_q).order_by(Evenement.date.asc()).all()
    # [US-394 / CA7] Même sortie de stock, deux lectures : un don n'est pas une vente.
    vendu_events = [e for e in sorties if e.est_don is not True]
    don_events = [e for e in sorties if e.est_don is True]

    perte_q = (
        db.query(Evenement)
        .filter(Evenement.type_action == "perte_godet", Evenement.potager_id == pid)
        .filter(func.lower(Evenement.culture) == culture_lower)
    )
    perte_q = perte_q.filter(func.lower(Evenement.variete) == variete.lower()) if variete else perte_q.filter(Evenement.variete.is_(None))
    perte_events = _restreindre_au_lot(perte_q).order_by(Evenement.date.asc()).all()

    # [US-216] La clôture du lot prend sa place dans le fil, comme une perte. Elle
    # désigne son lot par `origine_graines_id` : pour un lot précis, c'est lui qui
    # fait foi, la variété ne filtre qu'en lecture agrégée.
    cloture_q = (
        db.query(Evenement)
        .filter(Evenement.type_action == "cloture_lot", Evenement.potager_id == pid)
        .filter(func.lower(Evenement.culture) == culture_lower)
    )
    if semis_id is None and not sans_semis_rattache:
        cloture_q = cloture_q.filter(func.lower(Evenement.variete) == variete.lower()) if variete else cloture_q.filter(Evenement.variete.is_(None))
    cloture_events = _restreindre_au_lot(cloture_q).order_by(Evenement.date.asc()).all()

    # [US-212] Chaque comptage de levée, à sa date : un constat, pas un mouvement de
    # stock. Même règle de lot que la clôture — un lot sans semis n'a pas de levée.
    levee_q = (
        db.query(Evenement)
        .filter(Evenement.type_action == "levee", Evenement.potager_id == pid)
        .filter(func.lower(Evenement.culture) == culture_lower)
    )
    if semis_id is None and not sans_semis_rattache:
        levee_q = levee_q.filter(func.lower(Evenement.variete) == variete.lower()) if variete else levee_q.filter(Evenement.variete.is_(None))
    levee_events = _restreindre_au_lot(levee_q).order_by(Evenement.date.asc()).all()

    total_plants = sum(g.nb_plants_godets or 0 for g in godet_events)
    total_graines = sum(int(s.quantite or 0) for s in semis_events)
    taux = round(total_plants / total_graines * 100) if total_graines and total_plants else None

    return {
        "semis": semis_events,
        "godets": godet_events,
        "plantations": linked_plantations,
        "ventes": vendu_events,
        "dons": don_events,           # [US-394]
        "pertes_godet": perte_events,
        "clotures": cloture_events,   # [US-216]
        "levees": levee_events,       # [US-212]
        "deplacements": _deplacements_du_lot(
            db, pid, culture_lower, variete, semis_id, sans_semis_rattache, semis_events, godet_events,
        ),
        "taux_germination": taux,
    }


def _deplacements_du_lot(
    db: Session, pid: int, culture_lower: str, variete: Optional[str],
    semis_id: Optional[int], sans_semis_rattache: bool,
    semis_events: list, godet_events: list,
) -> list[dict]:
    """[US-211 / CA8 ; US-241 / CA11] Déplacements d'un lot, chronologiques, avec origine,
    destination et quantité (None : le lot entier).

    L'origine d'un déplacement est l'emplacement du lot juste avant lui : la
    destination du déplacement précédent, sinon la dernière mise en godet localisée
    antérieure, sinon la parcelle du semis, sinon None (« emplacement non renseigné »).
    """
    q = (
        db.query(Evenement)
        .filter(Evenement.type_action == "deplacement", Evenement.potager_id == pid)
        .filter(func.lower(Evenement.culture) == culture_lower)
    )
    if semis_id is not None:
        q = q.filter(Evenement.origine_graines_id == semis_id)
    elif sans_semis_rattache:
        q = q.filter(Evenement.origine_graines_id.is_(None))
    q = q.filter(func.lower(Evenement.variete) == variete.lower()) if variete else q.filter(Evenement.variete.is_(None))
    evenements = q.order_by(Evenement.date.asc(), Evenement.id.asc()).all()
    if not evenements:
        return []

    noms: dict[int, str] = {}
    ids = (
        {e.parcelle_id for e in evenements if e.parcelle_id}
        | {e.parcelle_origine_id for e in evenements if e.parcelle_origine_id}   # [US-241]
        | {g.parcelle_id for g in godet_events if g.parcelle_id}
    )
    if ids:
        noms = {
            p.id: p.nom
            for p in db.query(Parcelle).filter(Parcelle.id.in_(ids), Parcelle.potager_id == pid).all()
        }
    nom_semis = next((s.parcelle_rel.nom for s in semis_events if s.parcelle_rel), None)

    resultat: list[dict] = []
    precedent: Optional[str] = None
    for e in evenements:
        if e.quantite is not None:
            # [US-241 / CA11] Un déplacement chiffré dit d'où partent SES godets.
            origine = noms.get(e.parcelle_origine_id)
        elif precedent is None:
            localises = [g for g in godet_events if g.parcelle_id and g.date and e.date and g.date <= e.date]
            origine = noms.get(localises[-1].parcelle_id) if localises else nom_semis
        else:
            origine = precedent
        destination = noms.get(e.parcelle_id)
        resultat.append({
            "id": e.id,
            "date": e.date,
            "origine": origine,
            "destination": destination,
            "quantite": int(e.quantite) if e.quantite is not None else None,   # [US-241] None = lot entier
        })
        precedent = destination
    return resultat


def deplacer_evenements(
    db: Session, ctx: TenantContext, culture: str, variete: Optional[str], parcelle_id_cible: int, nom_affiche: str
) -> int:
    """[US-007 CA8] Réassocie tous les événements localisés d'une culture (+variété) vers
    une nouvelle parcelle, avec trace d'auditabilité. Retourne le nombre mis à jour."""
    require_role(ctx, "editor", "déplacer des événements")
    require_potager_non_archive(db, ctx, "déplacer des événements")
    from datetime import date as _date

    # [US-049] Appel de cohérence (CA5/CA7), délibérément neutralisé ici : cette
    # fonction sert PRÉCISÉMENT à établir qu'une culture est désormais localisée sur
    # une nouvelle parcelle (correction manuelle d'une association erronée, US-007).
    # action="plantation" (action source) rend l'appel un no-op assumé — appliquer
    # la règle d'incohérence culture ↔ parcelle rejetterait systématiquement
    # l'opération qu'elle a justement pour but de réaliser. `events` ne contient de
    # toute façon que des événements déjà localisés : la culture existe forcément.
    valider_evenement(db, ctx, action="plantation", culture=culture, variete=variete, parcelle=None)

    events = evenements_localises_pour_maj(db, ctx, culture, variete)
    today = _date.today().isoformat()
    nb_updated = 0
    for event in events:
        ancienne = event.parcelle_rel.nom if event.parcelle_rel else "Non localisé"
        event.parcelle_id = parcelle_id_cible
        trace = f" | [DÉPL {today}] parcelle: {ancienne} → {nom_affiche}"
        event.texte_original = (event.texte_original or "") + trace
        # [US-141 / CA11] Une note déplacée doit se retrouver sous sa NOUVELLE
        # parcelle. `evenements_localises_pour_maj` ne rend en pratique que des
        # plantations, mais l'appel est posé sur la boucle plutôt que sur une
        # hypothèse : c'est le fait de changer `parcelle_id` qui périme
        # l'index, pas le type de l'événement.
        _indexer_memoire(db, event)
        nb_updated += 1
    # [US-095 / CA5] Les événements changent de parcelle : l'occupation des
    # deux parcelles, l'ancienne comme la nouvelle, est périmée.
    _invalider_cache(db, ctx, culture, None)
    db.commit()
    log.info(f"[US-007 CA8] UPDATE : {nb_updated} plantation(s) de '{culture}' → parcelle_id={parcelle_id_cible}")
    return nb_updated
