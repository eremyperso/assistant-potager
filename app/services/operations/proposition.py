"""app/services/operations/proposition.py — [US-394] La proposition d'une fiche, et son écriture après accord (CA12 à CA14).

`preparer` contrôle les opérations et les range : rien n'est écrit au carnet. `confirmer` écrit les opérations prêtes,
chacune dans SA transaction, où sa marque « écrite » est prise en premier : une opération s'écrit une seule fois, l'échec
de l'une laisse passer les autres, et une reprise ne rejoue que ce qui manque.

La phrase du jardinier n'est que rangée, puis posée sur les gestes écrits comme trace : aucun contrôle ni aucune écriture
ne la reçoit (CA9).
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Optional

from sqlalchemy import event, select, text, update
from sqlalchemy.orm import Session

from app.services import carnet_compagnon as svc_carnet
from app.services import evenements as svc_evenements
from app.services import gestes as svc_gestes
from app.services import parcelles as svc_parcelles
from app.services.compagnon import actions_menees as svc_actions
from app.services.compagnon import propositions as svc_propositions
from app.services.compagnon import rappels as svc_rappels
from app.services.context import TenantContext
from app.services.operations import etat
from app.services.operations.verification import A_PRECISER, PRETE, Sort, verifier
from database.db import tenant_scope
from database.models import Evenement, OperationProposee, Proposition

log = logging.getLogger("potager")

EN_ATTENTE, ECRITE, ECHOUEE, ABANDONNEE = "en_attente", "ecrite", "echouee", "abandonnee"
A_ECRIRE = (EN_ATTENTE, ECHOUEE)
#: [US-395 / CA11] Le temps laissé pour répondre : les 60 s des boutons de confirmation de Telegram.
DELAI_ACCORD = timedelta(seconds=60)
#: Les parcelles d'abord, les mises en place ensuite, les fins en dernier : on récolte avant de dire « c'est fini ».
_ORDRE = {"creer_parcelle": 0, "modifier_parcelle": 1, "semis": 2, "levee": 3, "mise_en_godet": 4, "plantation": 5,
          "cloture_lot": 7, "fin_culture": 8, "annulation": 9}


class EchecEcriture(Exception):
    """Les règles d'écriture ont refusé, avec leur motif."""


@dataclass
class OperationLue:
    """Une opération telle que la proposition la montre, et ce qu'il en est advenu."""
    rang: int
    type: str
    sort: str
    etat: str
    lignes: list[str]
    motifs: list[str]
    choix: list[dict]
    signalements: list[str]
    au_bouton: bool
    deduites: list[str] = field(default_factory=list)
    evenement_ids: list[int] = field(default_factory=list)
    motif_echec: Optional[str] = None


@dataclass
class PropositionOperations:
    id: int
    etat: str
    operations: list[OperationLue]

    @property
    def confirmable(self) -> bool:
        return self.etat == EN_ATTENTE and any(o.sort == PRETE and o.etat in A_ECRIRE for o in self.operations)


@dataclass
class Confirmation:
    """Ce que l'accord a produit, par numéro d'opération. Aucune opération n'en est absente."""
    ecrites: list[int] = field(default_factory=list)
    echecs: dict[int, str] = field(default_factory=dict)
    au_bouton: list[int] = field(default_factory=list)      # [CA12] attend le bouton
    non_pretes: list[int] = field(default_factory=list)
    deja_ecrites: list[int] = field(default_factory=list)
    evenement_ids: list[int] = field(default_factory=list)
    avertissements: list[str] = field(default_factory=list)
    refus: Optional[str] = None                             # la proposition elle-même n'attend plus


def _lue(ligne: OperationProposee) -> OperationLue:
    c = ligne.contenu or {}
    sort: dict = c.get("sort") or {}
    return OperationLue(
        rang=ligne.rang, type=ligne.type, sort=ligne.sort, etat=ligne.etat, lignes=sort.get("lignes") or [],
        motifs=sort.get("motifs") or [], choix=sort.get("choix") or [], signalements=sort.get("signalements") or [],
        au_bouton=bool(sort.get("au_bouton")), deduites=sort.get("deduites") or [], motif_echec=ligne.motif_echec,
        evenement_ids=[int(x) for x in (ligne.evenement_ids or "").split(";") if x],
    )


def _proposition(db: Session, ctx: TenantContext, proposition_id: int) -> Optional[Proposition]:
    return db.query(Proposition).filter(
        Proposition.id == int(proposition_id), Proposition.user_id == ctx.user_id,
        Proposition.potager_id == ctx.potager_id, Proposition.nature == svc_propositions.NATURE_OPERATIONS,
    ).first()


def _operations(db: Session, proposition_id: int) -> list[OperationProposee]:
    return (db.query(OperationProposee).filter(OperationProposee.proposition_id == proposition_id)
            .order_by(OperationProposee.rang).all())


def lire(ctx: TenantContext, proposition_id: int) -> Optional[PropositionOperations]:
    """La proposition de CE jardinier dans CE potager, ou None."""
    with svc_propositions.session_sur(ctx.potager_id) as db:
        ligne = _proposition(db, ctx, proposition_id)
        if ligne is None:
            return None
        return PropositionOperations(ligne.id, ligne.etat, [_lue(o) for o in _operations(db, ligne.id)])


def preparer(
    ctx: TenantContext, operations: list, phrase: str = "", canal: Optional[str] = None,
    aujourd_hui: Optional[date] = None, maintenant: Optional[datetime] = None, phrases: Optional[list[str]] = None,
) -> PropositionOperations:
    """[CA8, CA12] Contrôle les opérations de la fiche et les range avec leur sort. Rien n'est écrit au carnet.

    [US-395 / CA4] Une seule demande attend par jardinier et par potager : celle-ci remplace la précédente dans la même
    transaction. `phrases` : la trace de chaque opération, quand elles viennent de messages différents.
    """
    jour = aujourd_hui or date.today()
    instant = maintenant or datetime.utcnow()
    with svc_propositions.session_sur(ctx.potager_id) as db:
        sorts: list[Sort] = verifier(db, ctx, operations, jour)
        ligne = Proposition(
            code=svc_propositions.generer_code(db), user_id=ctx.user_id, potager_id=ctx.potager_id,
            nature=svc_propositions.NATURE_OPERATIONS, contenu={"phrase": phrase, "jour": jour.isoformat()},
            canal=canal, cree_le=instant, expire_le=instant + DELAI_ACCORD,
            notifiee=False, etat=EN_ATTENTE,
        )
        db.add(ligne)
        db.flush()
        db.query(Proposition).filter(
            Proposition.user_id == ctx.user_id, Proposition.potager_id == ctx.potager_id,
            Proposition.nature == svc_propositions.NATURE_OPERATIONS, Proposition.etat == EN_ATTENTE,
            Proposition.id != ligne.id,
        ).update({"etat": svc_propositions.ETAT_REMPLACEE, "traite_le": instant, "remplacee_par_id": ligne.id},
                 synchronize_session=False)
        for i, (operation, sort) in enumerate(zip(operations, sorts)):
            db.add(OperationProposee(
                proposition_id=ligne.id, potager_id=ctx.potager_id, rang=sort.rang, type=sort.type[:32], sort=sort.sort,
                etat=EN_ATTENTE, contenu={"operation": operation, "sort": sort.en_dict(),
                                          "phrase": phrases[i] if phrases else phrase},
            ))
        db.commit()
        proposition_id = ligne.id
    log.info("[US-394] Proposition %s : %d opération(s), %d prête(s) (potager %s)", proposition_id, len(sorts),
             sum(s.sort == PRETE for s in sorts), ctx.potager_id)
    return lire(ctx, proposition_id)


# ═════════════════════════════════════════════════════════════════════════════
# L'écriture
# ═════════════════════════════════════════════════════════════════════════════
def _ecrire_un(db: Session, ctx: TenantContext, ecriture: dict, trace: str) -> list[str]:
    """Une écriture, par le service de son domaine. Rend les avertissements ; lève sur tout refus."""
    genre = ecriture["genre"]
    if genre == "geste":
        resultat = svc_gestes.enregistrer_gestes(db, ctx, [dict(ecriture["item"])], None)
        if resultat.erreur:
            raise EchecEcriture(resultat.erreur)
        return resultat.avertissements
    if genre == "observation":
        item = ecriture["item"]
        champs = {c: item.get(c) for c in ("culture", "variete", "parcelle", "date")}
        svc_evenements.creer_evenement_observation(
            db, ctx, {**champs, "constat": item["commentaire"]}, None, "Observation")
    elif genre == "parcelle_creer":
        parcelle = svc_parcelles.creer_parcelle(db, ctx, ecriture["nom"], superficie_m2=ecriture.get("superficie_m2"))
        if ecriture.get("pepiniere"):
            svc_parcelles.modifier_parcelle(
                db, ctx, parcelle.id, {"est_pepiniere": True, "type_pepiniere": ecriture["pepiniere"]})
    elif genre == "parcelle_modifier":
        parcelle = etat.lire(db, ctx, date.today()).parcelle(ecriture["nom"])
        if parcelle is None:
            raise EchecEcriture(f"La parcelle « {ecriture['nom']} » n'existe plus.")
        svc_parcelles.modifier_parcelle(db, ctx, parcelle.id, dict(ecriture["champs"]))
    elif genre == "correction":
        if svc_evenements.corriger_evenement(db, ctx, ecriture["evenement_id"], dict(ecriture["champs"]),
                                             f" [corrigé : {trace}]") is None:
            raise EchecEcriture("Le geste à corriger n'existe plus.")
    elif genre == "annulation":
        if not svc_evenements.supprimer_evenement(db, ctx, ecriture["evenement_id"]):
            raise EchecEcriture("Le geste à effacer n'existe plus.")
    elif genre == "note":
        svc_carnet.retenir(db, ctx, ecriture["texte"])
    elif genre == "rappel":
        svc_rappels.programmer(db, ctx, ecriture["objet"], date.fromisoformat(ecriture["date"]))
    else:
        raise EchecEcriture(f"Écriture inconnue : {genre}")
    return []


def _completer(db: Session, ids: list[int], extras: dict, trace: str) -> None:
    """La trace, la raison, le destinataire, le don et le lot : posés sur les gestes que l'opération vient d'écrire."""
    for evenement in db.query(Evenement).filter(Evenement.id.in_(ids)).all():
        evenement.texte_original = trace
        for champ in ("motif", "destinataire", "est_don"):
            if extras.get(champ):
                setattr(evenement, champ, extras[champ])
        if "sources" in extras and evenement.type_action == "plantation":
            evenement.source_evenement_ids = extras["sources"]


def _ecrire_operation(
    moteur, ctx: TenantContext, operation_id: int, phrase: str, jour: date, maintenant: datetime,
) -> Optional[tuple[list[int], list[str]]]:
    """[CA13] L'opération entière, ou rien. None : un autre accord l'avait déjà écrite, ou la proposition n'attend plus."""
    table = OperationProposee.__table__
    # La mémoire des actions menées a sa propre session : elle n'est écrite qu'une fois l'opération validée.
    with svc_actions.en_differe(), tenant_scope(ctx.potager_id), moteur.connect() as connexion, connexion.begin():
        if connexion.dialect.name == "postgresql":
            connexion.execute(text("SET LOCAL app.potager_id = :pid"), {"pid": ctx.potager_id})
        attend = select(Proposition.id).where(Proposition.etat == EN_ATTENTE)
        prise = connexion.execute(
            update(table).where(table.c.id == operation_id, table.c.etat.in_(A_ECRIRE), table.c.sort == PRETE,
                                table.c.proposition_id.in_(attend))
            .values(etat=ECRITE, ecrite_le=maintenant, motif_echec=None)
        ).rowcount
        if prise != 1:
            return None
        # Les services valident chacun leur écriture : ici, un point de reprise, validé avec la marque ou pas du tout.
        with Session(bind=connexion, join_transaction_mode="create_savepoint", autoflush=False) as db:
            ligne = db.get(OperationProposee, operation_id)
            # Le potager a pu bouger depuis la proposition : les mêmes contrôles, sur l'état d'aujourd'hui.
            frais = verifier(db, ctx, [ligne.contenu["operation"]], jour)[0]
            if frais.sort != PRETE:
                raise EchecEcriture(" ".join(frais.motifs))
            nouveaux: list[Evenement] = []

            def noter(session: Session, _contexte) -> None:
                nouveaux.extend(o for o in session.new if isinstance(o, Evenement))

            event.listen(db, "after_flush", noter)
            avertissements: list[str] = []
            trace = ligne.contenu.get("phrase") or phrase or f"[fiche {operation_id}]"
            ids: list[int] = []
            for ecriture in ligne.contenu["sort"]["ecritures"]:
                debut = len(nouveaux)
                avertissements += _ecrire_un(db, ctx, ecriture, trace)
                ecrits = [e.id for e in nouveaux[debut:]]
                if ecrits:
                    _completer(db, ecrits, ecriture.get("extras") or {}, trace)
                ids += ecrits
            db.execute(update(table).where(table.c.id == operation_id)
                       .values(evenement_ids=";".join(str(i) for i in ids) or None))
            db.commit()
    return ids, avertissements


def confirmer(
    ctx: TenantContext, proposition_id: int, au_bouton: bool = False, canal: Optional[str] = None,
    maintenant: Optional[datetime] = None, aujourd_hui: Optional[date] = None,
) -> Confirmation:
    """[CA12, CA13, CA14] L'accord du jardinier : écrit ce qui est prêt et pas encore écrit.

    `au_bouton` : l'accord vient du bouton. Sans lui, une annulation n'est pas exécutée (CA12).
    """
    instant = maintenant or datetime.utcnow()
    resultat = Confirmation()
    with svc_propositions.session_sur(ctx.potager_id) as db:
        proposition = _proposition(db, ctx, proposition_id)
        if proposition is None:
            resultat.refus = "Je ne retrouve pas cette proposition."
            return resultat
        operations = _operations(db, proposition.id)
        resultat.deja_ecrites = [o.rang for o in operations if o.etat == ECRITE]
        resultat.non_pretes = [o.rang for o in operations if o.sort != PRETE]
        if proposition.etat != EN_ATTENTE:
            resultat.refus = "Cette proposition a déjà été traitée."
            return resultat
        if proposition.expire_le <= instant:
            svc_propositions.sortir(db, proposition.id, svc_propositions.ETAT_PERIMEE, maintenant=instant, canal=canal)
            resultat.refus = "Cette proposition a expiré : redites-le."
            return resultat
        phrase = (proposition.contenu or {}).get("phrase") or ""
        jour = aujourd_hui or date.fromisoformat(proposition.contenu["jour"])
        a_faire = sorted((o for o in operations if o.sort == PRETE and o.etat in A_ECRIRE),
                         key=lambda o: (_ORDRE.get(o.type, 6), o.rang))
        a_faire = [(o.id, o.rang, bool(o.contenu["sort"].get("au_bouton"))) for o in a_faire]
        moteur = db.get_bind()

    for operation_id, rang, bouton in a_faire:
        if bouton and not au_bouton:
            resultat.au_bouton.append(rang)
            continue
        try:
            ecrit = _ecrire_operation(moteur, ctx, operation_id, phrase, jour, instant)
        except Exception as e:  # noqa: BLE001 — l'échec d'une opération n'empêche pas les autres (CA13)
            motif = str(e)[:300] or type(e).__name__
            log.warning("[US-394 / CA13] Proposition %s, opération %s non écrite : %s", proposition_id, rang, motif)
            resultat.echecs[rang] = motif
            with svc_propositions.session_sur(ctx.potager_id) as db:
                db.query(OperationProposee).filter(
                    OperationProposee.id == operation_id, OperationProposee.etat.in_(A_ECRIRE),
                ).update({"etat": ECHOUEE, "motif_echec": motif}, synchronize_session=False)
                db.commit()
            continue
        if ecrit is None:
            resultat.deja_ecrites.append(rang)
            continue
        resultat.ecrites.append(rang)
        resultat.evenement_ids += ecrit[0]
        resultat.avertissements += ecrit[1]

    with svc_propositions.session_sur(ctx.potager_id) as db:
        reste = db.query(OperationProposee.id).filter(
            OperationProposee.proposition_id == proposition_id, OperationProposee.sort == PRETE,
            OperationProposee.etat.in_(A_ECRIRE)).count()
        if not reste and (resultat.ecrites or resultat.deja_ecrites):
            svc_propositions.sortir(db, proposition_id, svc_propositions.ETAT_CONFIRMEE, maintenant=instant, canal=canal)
    resultat.ecrites.sort()
    log.info("[US-394] Proposition %s confirmée : écrites %s, échecs %s", proposition_id, resultat.ecrites,
             sorted(resultat.echecs))
    return resultat


def reverifier(ctx: TenantContext, proposition_id: int) -> list[int]:
    """[US-395 / CA13] Avant un accord : les opérations montrées prêtes, contrôlées sur le potager d'aujourd'hui.

    Celle qui ne l'est plus, ou qui écrirait autre chose que ce qui a été montré, quitte le rang des prêtes. Rend ces numéros.
    """
    touchees: list[int] = []
    with svc_propositions.session_sur(ctx.potager_id) as db:
        proposition = _proposition(db, ctx, proposition_id)
        if proposition is None or proposition.etat != EN_ATTENTE:
            return touchees
        lignes = [o for o in _operations(db, proposition.id) if o.etat in A_ECRIRE]
        jour = date.fromisoformat(proposition.contenu["jour"])
        # La demande entière est contrôlée, comme à la proposition ; seules les prêtes peuvent perdre ce rang.
        for ligne, frais in zip(lignes, verifier(db, ctx, [o.contenu["operation"] for o in lignes], jour)):
            if ligne.sort != PRETE:
                continue
            avant = json.dumps(ligne.contenu["sort"]["ecritures"], sort_keys=True, default=str)
            if frais.sort == PRETE and json.dumps(frais.ecritures, sort_keys=True, default=str) == avant:
                continue
            if frais.sort == PRETE:
                frais.sort, frais.motifs = A_PRECISER, ["Le potager a changé depuis la proposition."]
            frais.rang = ligne.rang
            ligne.sort, ligne.contenu = frais.sort, {**ligne.contenu, "sort": frais.en_dict()}
            touchees.append(ligne.rang)
        db.commit()
    if touchees:
        log.info("[US-395 / CA13] Proposition %s : opération(s) %s à revoir avant écriture", proposition_id, touchees)
    return touchees


def abandonner(ctx: TenantContext, proposition_id: int, canal: Optional[str] = None) -> bool:
    """Le jardinier renonce : rien de plus ne s'écrit. Faux si la proposition n'attendait plus."""
    with svc_propositions.session_sur(ctx.potager_id) as db:
        proposition = _proposition(db, ctx, proposition_id)
        if proposition is None:
            return False
        if not svc_propositions.sortir(db, proposition.id, svc_propositions.ETAT_ABANDONNEE, canal=canal):
            return False
        db.query(OperationProposee).filter(
            OperationProposee.proposition_id == proposition.id, OperationProposee.etat.in_(A_ECRIRE),
        ).update({"etat": ABANDONNEE}, synchronize_session=False)
        db.commit()
    return True
