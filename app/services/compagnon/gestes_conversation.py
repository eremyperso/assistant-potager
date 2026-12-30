"""
app/services/compagnon/gestes_conversation.py — Un geste dit au compagnon, hors Telegram [US-270]
===================================================================================================
Sur Telegram, un geste compris attend dans `_ACTION_PENDING` (mémoire du bot) puis se
confirme au récapitulatif. La PWA n'a pas de bot : un geste dit dans son panneau attend
EN BASE, comme toute proposition (US-259), et se confirme par la même sortie atomique.

Une ligne de `propositions`, nature `geste`, marquée `ecran = 'compagnon'` :

* elle n'appartient PAS à la file d'US-224 (`file_gestes._file` l'exclut) : ni listée par
  `/gestes`, ni relancée, ni périmée par le job horaire — un geste dit n'est pas un geste
  « préparé pour plus tard » ;
* elle vit la durée d'une proposition de conversation (30 minutes) et la précédente est
  REMPLACÉE par la suivante (« non, 4 rangs » en fait une nouvelle) ;
* sa confirmation sort la ligne de l'attente D'ABORD (un seul appel gagne : deux clics, ou
  le portail et un autre onglet, n'écrivent qu'une fois), puis écrit par
  `app.services.gestes.enregistrer_gestes` — le chemin d'écriture que le bot emprunte.

Rien n'est écrit tant que le jardinier n'a pas confirmé.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from app.services import contexte_semis as svc_contexte_semis
from app.services import evenements as svc_evenements
from app.services import gestes as svc_gestes
from app.services import rattachement_culture as svc_rattachement
from app.services import lots_pepiniere as svc_lots
from app.services import normalisation_gestes as svc_normalisation
from app.services.compagnon import propositions as svc_propositions
from app.services.context import TenantContext
from app.services.permissions import require_role
from database.models import Proposition
from llm.parseur_deterministe import ORIGINE_LLM
from utils.actions import normalize_action
from utils.date_utils import parse_date
from utils.culture_resolve import fusionner_culture_variete, resolve_culture, resolve_variete

log = logging.getLogger("potager")

#: La marque des gestes dits en conversation, qui les distingue de la file d'US-224.
ECRAN_COMPAGNON = "compagnon"

#: [US-402 / CA20, CA23] Un semis dont on ignore le lieu : c'est lui qui se demande, pas la quantité.
TEXTE_OU_SEMER = (
    "Où as-tu semé ? Redis ta phrase avec la parcelle : en pleine terre, la quantité est facultative ; "
    "en pépinière, dis aussi combien de graines."
)


class GesteIntrouvableError(Exception):
    """Aucune proposition de ce numéro pour ce jardinier dans ce potager."""


class ChoixInconnuError(Exception):
    """[US-364 / CA3] Le numéro de réponse ne désigne aucune des cultures proposées."""


class ChoixManquantError(Exception):
    """[US-364 / CA3] Le geste attend la réponse à « Quels pâtissons ? » : il ne se confirme pas sans elle."""

    def __init__(self, question: str):
        self.question = question
        super().__init__(f"{question} Réponds avec l'un des boutons de la carte.")


class GesteDejaTraiteError(Exception):
    """La proposition n'attend plus : confirmée, abandonnée, remplacée ou périmée."""

    def __init__(self, etat: str, canal: Optional[str] = None, traite_le: Optional[datetime] = None):
        self.etat = etat
        self.canal = canal
        self.traite_le = traite_le
        super().__init__(f"Cette proposition n'attend plus (état : {etat}).")


@dataclass(frozen=True)
class GesteDit:
    """Un geste compris, tel que la base le garde."""

    id: int
    code: str
    items: list[dict]
    texte: str
    etat: str
    cree_le: datetime
    expire_le: datetime
    canal: Optional[str] = None
    traite_canal: Optional[str] = None
    traite_le: Optional[datetime] = None
    #: [US-272 / F5] Le potager de la proposition : celui qu'arme sa confirmation, d'où qu'elle vienne.
    potager_id: Optional[int] = None
    user_id: Optional[int] = None

    @property
    def en_attente(self) -> bool:
        return self.etat == svc_propositions.ETAT_EN_ATTENTE

    def expiree(self, maintenant: Optional[datetime] = None) -> bool:
        return self.expire_le <= (maintenant or datetime.utcnow())


@dataclass
class Preparation:
    """Ce que la lecture d'une phrase de geste a produit.

    `items` : les gestes compris, prêts à proposer. `precision` : ce qui manque pour
    en faire un geste (une question à poser, rien n'est proposé). `nature_question` :
    le parseur a reconnu une question plutôt qu'un geste (le canal la renvoie à la cascade).
    """

    items: list[dict] = field(default_factory=list)
    precision: Optional[str] = None
    question: bool = False
    rien_a_noter: bool = False   # [US-402] `precision` est une réponse, pas une question


def _en_geste(ligne: Proposition) -> GesteDit:
    contenu = ligne.contenu or {}
    return GesteDit(
        id=ligne.id, code=ligne.code, items=list(contenu.get("items") or []), texte=contenu.get("texte") or "",
        etat=ligne.etat, cree_le=ligne.cree_le, expire_le=ligne.expire_le, canal=ligne.canal,
        traite_canal=ligne.traite_canal, traite_le=ligne.traite_le,
        potager_id=ligne.potager_id, user_id=ligne.user_id,
    )


def _requete(db, ctx: TenantContext):
    return db.query(Proposition).filter(
        Proposition.nature == svc_propositions.NATURE_GESTE,
        Proposition.ecran == ECRAN_COMPAGNON,
        Proposition.user_id == ctx.user_id,
        Proposition.potager_id == ctx.potager_id,
    )


# ═════════════════════════════════════════════════════════════════════════════
# Lire la phrase — les mêmes étapes que le bot (`saisie._parse_and_save`), sans Telegram
# ═════════════════════════════════════════════════════════════════════════════
def preparer(db, ctx: TenantContext, texte: str, contexte=None) -> Preparation:
    """[US-270 / CA1, CA6] Parse, normalise et contrôle une phrase de geste.

    Le parseur et la normalisation sont ceux du bot (`normalisation_gestes`) ; les contrôles
    qui suivent reprennent, dans l'ordre, ceux de `_parse_and_save` qui ne dépendent pas d'une
    question posée par boutons : rattachement du lot cité, culture hallucinée retirée,
    culture et variété canoniques, validation US-011. Peut lever `LLMIndisponibleError`.

    Ce que le bot demande par boutons (quelle parcelle, quel lot…) devient ici une
    `precision` : le panneau la pose en texte et attend la phrase complète.

    [US-323 / C5, CA3] `contexte` (`contexte_ecran.ContexteEcran`) : ce que le jardinier a sous les
    yeux complète les items AVANT les contrôles — parcelle et culture non dites, constat noté.
    """
    # Une action potager nécessite le droit d'écrire : refusé AVANT tout appel de parsing (US-047).
    require_role(ctx, "editor", "enregistrer d'action")

    # [US-324 / CA3] « Les fèves ont levé côté allée » sur la fève sous les yeux : la note ET
    # l'étape, lues sans modèle. Une autre culture citée laisse la phrase au parseur.
    if contexte is not None:
        from app.services.compagnon import noter as svc_noter

        deux_lignes = svc_noter.note_et_etape(texte, contexte)
        if deux_lignes is not None:
            return controler(db, ctx, deux_lignes, texte)

    items = svc_normalisation.parser_items(texte, ctx)
    for item in items:
        if isinstance(item, dict):
            item.setdefault("origine_parsing", ORIGINE_LLM)
    if contexte is not None:
        from app.services.compagnon import contexte_ecran as svc_contexte_ecran

        items = svc_contexte_ecran.appliquer(items, contexte, texte)
    preparation = controler(db, ctx, items, texte)
    return _situer_la_recolte(db, ctx, preparation)


def _situer_la_recolte(db, ctx: TenantContext, preparation: Preparation) -> Preparation:
    """[US-320 / E10] Une récolte dite sans parcelle : la seule parcelle où la culture est
    encore récoltable est prise d'office, plusieurs font l'objet d'une question — ce que le
    bot fait par boutons (US-021 / CA8). Le canal MCP a sa propre question, en amont."""
    if len(preparation.items) != 1:
        return preparation
    item = preparation.items[0]
    if normalize_action(item.get("action")) != "recolte" or item.get("parcelle") or not item.get("culture"):
        return preparation
    if item.get(svc_rattachement.CLE_QUESTION):
        return preparation   # [US-364 / CA3] la carte pose « Quels … ? » par boutons
    from app.services import parcelles as svc_parcelles

    _, parcelles, sans = svc_parcelles.lieux_de_la_culture(
        db, ctx, item["culture"], item.get("variete"), recoltable_le=parse_date(item.get("date")).date(),
    )
    if len(parcelles) == 1 and not sans:
        item["parcelle"] = parcelles[0]
    elif len(parcelles) > 1:
        return Preparation(precision=(
            f"Sur quelle parcelle as-tu récolté ? {item['culture'].capitalize()} est en place sur : "
            f"{', '.join(parcelles)}. Redis ta phrase avec la parcelle."
        ))
    return preparation


def controler(db, ctx: TenantContext, items: list[dict], texte: str) -> Preparation:
    """[US-270, US-292 / CA6, CA7] Les contrôles d'un geste déjà STRUCTURÉ, sans modèle de langage.

    La suite de `preparer` après le parseur : la PWA y passe les items du parseur, le canal MCP
    ceux que le modèle du client a structurés (US-292) — mêmes règles, un seul endroit.
    """
    require_role(ctx, "editor", "enregistrer d'action")
    items = svc_normalisation.normaliser_items(items, texte)
    svc_lots.resoudre_references(db, ctx, items, texte)
    svc_lots.controler_emplacements_godets(db, ctx, items)

    from utils.validation import strip_culture_hallucinee, validate_parsed_action

    items = [strip_culture_hallucinee(item, texte) for item in items]

    for item in items:
        if not item.get("culture"):
            continue
        culture, variete = fusionner_culture_variete(db, ctx.potager_id, item["culture"], item.get("variete"))
        item["culture"], item["variete"] = culture, variete
        item["culture"] = resolve_culture(db, ctx.potager_id, item["culture"])
        if item.get("variete"):
            item["variete"] = resolve_variete(db, ctx.potager_id, item["culture"], item["variete"])
    svc_gestes.privilegier_le_nombre(db, ctx.potager_id, items)

    preparation = Preparation()
    # [US-362] Aucune proposition sur un lot clôturé : elle serait refusée à la confirmation.
    clos = next((i["_lot_clos"] for i in items if i.get("_lot_clos")), None)
    if clos:
        preparation.precision = clos
        return preparation
    valides: list[dict] = []
    for item in items:
        est_valide, raison = validate_parsed_action(item, texte)
        if est_valide:
            valides.append(item)
        elif "manquante" in raison or "None" in raison:
            preparation.question = True
    items = valides

    if not items:
        return preparation
    premier = items[0]
    if not (premier.get("action") or premier.get("culture") or premier.get("quantite")):
        preparation.precision = (
            "Je n'ai pas compris cette action. Pour enregistrer : « récolté 2 kg de tomates hier » ; "
            "pour interroger : « combien de tomates ai-je récolté ? »."
        )
        return preparation
    if len(items) == 1 and premier.get("action") == "AMBIGUE":
        preparation.precision = (
            "Je n'ai pas bien compris la quantité et les rangs. "
            + (premier.get("commentaire") or "Précise le nombre de plants par rang et le nombre de rangs")
            + " — par exemple : « planter 10 choux-fleurs par rang sur 3 rangs parcelle nord »."
        )
        return preparation
    if (
        len(items) == 1 and svc_evenements.quantite_a_demander(db, ctx, premier, texte)
    ):
        if (normalize_action(premier.get("action")) == "semis" and not premier.get("parcelle")
                and svc_contexte_semis.contexte_depuis_saisie(premier, texte) is None):
            preparation.precision = TEXTE_OU_SEMER
            return preparation
        preparation.precision = "Quelle quantité ? Redis ta phrase avec la quantité (2 kg, 15 plants, 1 sachet…)."
        return preparation
    if len(items) == 1 and normalize_action(premier.get("action")) == "fin_culture":
        deja = svc_evenements.culture_deja_terminee(db, ctx, premier)   # [US-402]
        if deja:
            preparation.precision, preparation.rien_a_noter = deja, True
            return preparation

    # [US-037 / CA7] Semis d'une culture inconnue de CultureConfig : le bot demande par boutons si
    # elle est végétative ou reproductive. La PWA n'a pas ce dialogue : elle le dit, rien n'est proposé.
    if len(items) == 1 and normalize_action(premier.get("action")) == "semis" and premier.get("culture"):
        from utils.stock import get_type_organe

        culture = premier["culture"].strip()
        if get_type_organe(db, culture) is None:
            preparation.precision = (
                f"« {culture.capitalize()} » est une culture que l'application ne connaît pas encore : "
                "il faut dire si elle est végétative (on récolte la plante entière) ou reproductive "
                "(on cueille plusieurs fois). Dis cette phrase une première fois au compagnon dans Telegram, "
                "qui te le demandera."
            )
            return preparation

    # [US-049] Un récapitulatif voué à échouer n'est pas proposé : la validation centrale, qui
    # reste l'autorité à l'écriture, parle avant — avec ses mots.
    refus = _refus_de_validation(db, ctx, items, texte)
    if refus is not None:
        preparation.precision = refus
        return preparation
    # [US-364 / CA2, CA3] Récolte, perte ou fin : une seule culture en place complète le geste ;
    # plusieurs → la question « Quels … ? » est portée par la carte, un bouton par culture.
    if len(items) == 1:
        svc_rattachement.question(db, ctx, items[0])
    preparation.items = items
    return preparation


def _refus_de_validation(db, ctx: TenantContext, items: list[dict], texte: str) -> Optional[str]:
    """Le motif de refus de la validation centrale (US-049) pour l'un des items, ou None."""
    from utils.parcelles import resolve_parcelle

    for item in items:
        nom = item.get("parcelle")
        parcelle = resolve_parcelle(db, nom, potager_id=ctx.potager_id) if nom else None
        try:
            svc_evenements.valider_evenement(
                db, ctx, action=normalize_action(item.get("action")), culture=item.get("culture"),
                variete=item.get("variete"), parcelle=parcelle, nom_parcelle_brut=nom,
                quantite=_nombre(item.get("quantite")), unite=item.get("unite"), texte=texte,
                contexte_semis=item.get("contexte_semis"),
                origine_graines_id=item.get("origine_graines_id"),
                date_geste=parse_date(item.get("date")),
            )
        except svc_evenements.EvenementInvalideError as e:
            return str(e)
    return None


def _nombre(valeur) -> Optional[float]:
    try:
        return float(valeur) if valeur is not None else None
    except (TypeError, ValueError):
        return None


# ═════════════════════════════════════════════════════════════════════════════
# Proposer, lire, sortir
# ═════════════════════════════════════════════════════════════════════════════
def proposer(
    ctx: TenantContext, items: list[dict], texte: str, *, maintenant: Optional[datetime] = None,
    canal: str = svc_propositions.CANAL_PWA, client: Optional[str] = None,
) -> GesteDit:
    """Range le geste compris en attente de confirmation ; le précédent est REMPLACÉ.

    [US-292] `canal` : `pwa`, ou `mcp` pour un assistant IA externe, dont `client` garde le nom
    (Claude, ChatGPT…) pour la carte et la traçabilité (CA12)."""
    instant = maintenant or datetime.utcnow()
    contenu = {"items": items, "texte": texte}
    if client:
        contenu["client"] = client
    with svc_propositions.session_sur(ctx.potager_id) as db:
        ligne = Proposition(
            code=svc_propositions.generer_code(db), user_id=ctx.user_id, potager_id=ctx.potager_id,
            nature=svc_propositions.NATURE_GESTE, contenu=contenu,
            ecran=ECRAN_COMPAGNON, canal=canal, cree_le=instant,
            expire_le=svc_propositions.expiration(instant, notifiee=False), notifiee=False,
            etat=svc_propositions.ETAT_EN_ATTENTE,
        )
        db.add(ligne)
        db.flush()
        remplacees = (
            _requete(db, ctx)
            .filter(Proposition.etat == svc_propositions.ETAT_EN_ATTENTE, Proposition.id != ligne.id)
            .update(
                {"etat": svc_propositions.ETAT_REMPLACEE, "traite_le": instant, "remplacee_par_id": ligne.id},
                synchronize_session=False,
            )
        )
        db.commit()
        db.refresh(ligne)
        log.info("[US-270] Geste dit rangé : id=%s user_id=%s potager_id=%s (%s item(s), %s remplacé(s))",
                 ligne.id, ctx.user_id, ctx.potager_id, len(items), remplacees)
        return _en_geste(ligne)


def en_attente(ctx: TenantContext, maintenant: Optional[datetime] = None) -> list[GesteDit]:
    """Les gestes dits qui attendent encore ce jardinier dans ce potager (le plus récent d'abord)."""
    instant = maintenant or datetime.utcnow()
    with svc_propositions.session_sur(ctx.potager_id) as db:
        lignes = (
            _requete(db, ctx)
            .filter(Proposition.etat == svc_propositions.ETAT_EN_ATTENTE, Proposition.expire_le > instant)
            .order_by(Proposition.cree_le.desc(), Proposition.id.desc())
            .all()
        )
        return [_en_geste(ligne) for ligne in lignes]


def par_id(ctx: TenantContext, geste_id: int) -> GesteDit:
    """Le geste dit de ce numéro, dans l'état où il est. Lève `GesteIntrouvableError`.

    Le filtre `user_id` + `potager_id` est celui du COMPTE connecté : une proposition d'un autre
    jardinier ou d'un autre potager n'existe pas ici (CA7).
    """
    with svc_propositions.session_sur(ctx.potager_id) as db:
        ligne = _requete(db, ctx).filter(Proposition.id == int(geste_id)).first()
        if ligne is None:
            raise GesteIntrouvableError(geste_id)
        return _en_geste(ligne)


def par_code(code: Optional[str], user_id: Optional[int]) -> Optional[GesteDit]:
    """[US-272] Le geste dit qu'un bouton Telegram nomme (`cmp:ok:<code>`), dans tous ses états.

    Lu GUC désarmé, comme `propositions.par_code` : le bouton peut viser un autre potager que
    le potager actif du chat (F5). L'isolation tient au filtre `user_id`.
    """
    if not code or user_id is None:
        return None
    with svc_propositions.session_sur(None) as db:
        ligne = (
            db.query(Proposition)
            .filter(
                Proposition.code == code, Proposition.user_id == user_id,
                Proposition.nature == svc_propositions.NATURE_GESTE, Proposition.ecran == ECRAN_COMPAGNON,
            )
            .first()
        )
        return _en_geste(ligne) if ligne is not None else None


def _controler_en_attente(geste: GesteDit) -> None:
    if not geste.en_attente:
        raise GesteDejaTraiteError(geste.etat, geste.traite_canal or geste.canal, geste.traite_le)
    if geste.expiree():
        raise GesteDejaTraiteError(svc_propositions.ETAT_PERIMEE)


def abandonner(ctx: TenantContext, geste_id: int, canal: str = svc_propositions.CANAL_PWA) -> GesteDit:
    """[CA2] Laisse tomber le geste : sortie atomique, rien n'est écrit.

    [US-272] `canal` : où il est laissé tomber (le portail, ou sa carte dans Telegram)."""
    geste = par_id(ctx, geste_id)
    _controler_en_attente(geste)
    with svc_propositions.session_sur(ctx.potager_id) as db:
        sorti = svc_propositions.sortir(
            db, geste.id, svc_propositions.ETAT_ABANDONNEE, canal=canal,
        )
    if not sorti:
        autre = par_id(ctx, geste_id)
        raise GesteDejaTraiteError(autre.etat, autre.traite_canal or autre.canal, autre.traite_le)
    return par_id(ctx, geste_id)


def question_de(geste: GesteDit) -> Optional[dict]:
    """[US-364 / CA3] La question « Quels … ? » que le geste attend encore, ou None."""
    return svc_rattachement.question_en_attente(geste.items)


def confirmer(
    ctx: TenantContext, geste_id: int, canal: str = svc_propositions.CANAL_PWA, choix: Optional[int] = None,
) -> tuple[GesteDit, svc_gestes.ResultatEnregistrement]:
    """[CA2] Confirme le geste : il sort de l'attente D'ABORD, puis s'écrit.

    Une seule confirmation écrit (règle d'US-234 / US-259 : `UPDATE … WHERE etat = 'en_attente'`).
    Si l'écriture est refusée, la proposition revient en attente avec ce qui reste à écrire —
    un geste ne disparaît jamais sans trace —, et le refus est rendu au canal en clair.

    [US-272] `canal` : le portail, ou la carte du geste dans Telegram (F1 : le premier l'emporte).

    [US-364 / CA3] `choix` : le numéro du bouton touché quand le geste demande « Quels … ? » —
    le geste s'écrit rattaché à cette culture. Lève `ChoixManquantError` sans réponse,
    `ChoixInconnuError` pour un numéro qui ne désigne rien ; rien n'est alors écrit.
    """
    geste = par_id(ctx, geste_id)
    _controler_en_attente(geste)
    require_role(ctx, "editor", "enregistrer d'action")
    items = [dict(item) for item in geste.items]
    posee = svc_rattachement.question_en_attente(items)
    if posee is not None:
        if choix is None:
            raise ChoixManquantError(posee["question"])
        if not svc_rattachement.appliquer_choix(items[0], choix):
            raise ChoixInconnuError(f"Aucune culture n°{choix} dans « {posee['question']} ».")

    with svc_propositions.session_sur(ctx.potager_id) as db:
        sorti = svc_propositions.sortir(
            db, geste.id, svc_propositions.ETAT_CONFIRMEE, canal=canal,
        )
    if not sorti:
        # Un autre clic, un autre onglet ou Telegram a confirmé entre-temps.
        autre = par_id(ctx, geste_id)
        raise GesteDejaTraiteError(autre.etat, autre.traite_canal or autre.canal, autre.traite_le)
    if posee is not None:
        _retenir_items(ctx, geste.id, items)   # [US-364] la carte confirmée dit la culture choisie

    try:
        with svc_propositions.session_sur(ctx.potager_id) as db:
            resultat = svc_gestes.enregistrer_gestes(db, ctx, items, geste.texte)
    except Exception:
        _rouvrir(ctx, geste.id, geste.items)
        raise
    if not resultat.complet:
        ecrits = len(resultat.enregistres)
        _rouvrir(ctx, geste.id, geste.items[ecrits:])
    return par_id(ctx, geste_id), resultat


def _retenir_items(ctx: TenantContext, geste_id: int, items: list[dict]) -> None:
    """[US-364 / CA3] Le geste complété par le choix (parcelle, variété) remplace celui qui posait la question."""
    with svc_propositions.session_sur(ctx.potager_id) as db:
        ligne = _requete(db, ctx).filter(Proposition.id == int(geste_id)).first()
        if ligne is None:
            return
        contenu = dict(ligne.contenu or {})
        contenu["items"] = items
        ligne.contenu = contenu
        db.commit()


def _rouvrir(ctx: TenantContext, geste_id: int, items_restants: list[dict]) -> None:
    """Remet le geste en attente avec les seuls items non écrits (refus ou erreur d'écriture)."""
    with svc_propositions.session_sur(ctx.potager_id) as db:
        ligne = _requete(db, ctx).filter(Proposition.id == int(geste_id)).first()
        if ligne is None:
            return
        contenu = dict(ligne.contenu or {})
        contenu["items"] = items_restants
        ligne.contenu = contenu
        ligne.etat = svc_propositions.ETAT_EN_ATTENTE
        ligne.traite_le = None
        ligne.traite_canal = None
        db.commit()
        log.warning("[US-270] Geste id=%s remis en attente : %s item(s) non écrit(s)", geste_id, len(items_restants))


#: Comment se DIT une action à l'écran (la clé du référentiel n'a ni accent ni espace).
_LIBELLES_ACTION: dict[str, str] = {
    "recolte": "récolte", "mise_en_godet": "mise en godet", "perte_godet": "perte de godets",
    "cloture_lot": "clôture de lot", "levee": "levée", "desherbage": "désherbage",
    "fertilisation": "fertilisation", "deplacement": "déplacement", "repiquage": "repiquage",
    "fin_culture": "fin de culture",   # [US-320]
}


def libelle_action(action: Optional[str]) -> str:
    """L'action dite en clair : « récolte », « mise en godet »…"""
    cle = normalize_action(action) or (action or "")
    return _LIBELLES_ACTION.get(cle, cle.replace("_", " "))


def resume(item: dict) -> str:
    """Le geste en une ligne, pour la carte : « semis · radis · 2 rangs · planche sud »."""
    morceaux = [
        libelle_action(item.get("action")),
        " ".join(filter(None, [item.get("culture"), item.get("variete")])),
        " ".join(filter(None, [
            str(item["quantite"]).rstrip("0").rstrip(".") if isinstance(item.get("quantite"), float)
            else (str(item["quantite"]) if item.get("quantite") is not None else None),
            item.get("unite"),
        ])) + (f" et {item['poids_recolte']} {item.get('unite_poids') or 'kg'}" if item.get("poids_recolte") else ""),
        f"rang {item['rang']}" if item.get("rang") else None,
        f"parcelle {item['parcelle']}" if item.get("parcelle") else None,
        item.get("date"),
    ]
    return " · ".join(m for m in morceaux if m)
