"""app/services/operations/moteur.py — [US-395] Le moteur court : une seule conversation suivie.

Un message entre, un seul modèle le lit avec l'état du potager, les derniers échanges et la demande en préparation, et
dit par ses outils ce qu'il est : des gestes, une correction, un accord, un abandon, une question. Le moteur applique,
contrôle (US-394), garde la demande en base et rend un `Resultat` que chaque canal met en forme.

* Il ne lit pas le message : ni expression régulière, ni routeur, ni liste de mots (CA19). Il le recopie au modèle,
  puis le range comme trace ; aucun contrôle ni aucune écriture ne le reçoit (CA3).
* Il ne complète ni ne remplace aucune valeur lue (CA3) : une correction remplace l'opération entière par la fiche rendue.
* On n'écrit que ce que le jardinier a déjà vu tel quel : une correction dans le même message suspend l'accord (CA6).
* Rien de propre à un canal (CA18). `canal` n'est qu'une étiquette rangée avec la demande et l'échange.
"""
from __future__ import annotations

import json
import logging
import threading
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Optional

from app import config
from app.services.compagnon import conversations as svc_conversations
from app.services.compagnon import fil as svc_fil
from app.services.compagnon import propositions as svc_propositions
from app.services.context import TenantContext
from app.services.operations import contrat, etat, message_modele, proposition
from app.services.operations.proposition import A_ECRIRE, EN_ATTENTE, OperationLue
from app.services.operations.verification import A_PRECISER, PRETE, verifier
from database.models import OperationProposee, Proposition
from llm import passerelle

log = logging.getLogger("potager")

#: Ce qu'a été le message — `Resultat.nature`.
DEMANDE = "demande"              # la demande en préparation est créée, complétée, corrigée ou montrée de nouveau
ACCORD = "accord"                # un accord a été appliqué : voir `ecrites`
ABANDON = "abandon"              # la demande est vidée
QUESTION = "question"            # le modèle demande quelque chose au jardinier
HORS_GESTE = "hors_geste"        # [CA16] question ou bavardage : au canal d'y répondre
PERIMEE = "perimee"              # [CA11] l'accord est arrivé trop tard
SANS_DEMANDE = "sans_demande"    # un accord ou un abandon, et rien n'attend
INDISPONIBLE = "indisponible"    # [CA17] modèle absent ou fiche illisible

#: Réflexion comprise : en dessous, Large 4 rend des réponses vides (essai de lecture, 30/12/2026).
MAX_JETONS = 6000
_CHOIX_CITES = 20
#: Passé ce délai, une demande périmée n'est plus rappelée au modèle : un « oui » ne peut plus la viser.
_PERIMEE_RAPPELEE = timedelta(days=1)

AVIS_INDISPONIBLE = "Je n'arrive pas à lire votre message pour le moment : rien n'est noté. Réessayez dans un instant."
AVIS_CONSERVEE = "Ce qui attendait reste en préparation."
_SANS_REPONSE = f"restée plus de {int(proposition.DELAI_ACCORD.total_seconds())} secondes sans réponse"
AVIS_PERIMEE = f"Cette demande est périmée, {_SANS_REPONSE} : rien n'est noté. Redites-moi le geste."
AVIS_OUBLIEE = f"La demande précédente, {_SANS_REPONSE}, n'a pas été notée."
AVIS_DEJA_NOTE = "C'est déjà noté : rien de nouveau n'est écrit."
AVIS_RIEN_ATTEND = "Rien n'est en préparation : rien n'est noté."
AVIS_ABANDON = "Abandonné : rien de cela n'est noté."
AVIS_CHANGEE = "La demande a changé : rien n'est écrit, revoyez-la avant de confirmer."
AVIS_PAS_PRETE = "Rien n'est écrit : il manque encore des précisions."
AVIS_RESTE = "Le reste n'est pas noté et attend."
AVIS_BOUTON = "Effacer un geste se confirme au bouton."
AVIS_POTAGER_CHANGE = "Le potager a changé depuis la proposition : revoyez avant de confirmer."
AVIS_PLUS_ACTUELLE = "Cette demande n'est plus d'actualité : rien n'est écrit."


@dataclass
class Resultat:
    """[CA14] Ce que le moteur a compris et fait. `operations` : ce qui attend encore, rien n'en est écrit."""
    nature: str
    demande_id: Optional[int] = None
    operations: list[OperationLue] = field(default_factory=list)
    ecrites: list[OperationLue] = field(default_factory=list)       # [CA15] réellement écrites, et elles seules
    retirees: list[int] = field(default_factory=list)               # numéros abandonnés
    question: Optional[str] = None
    aussi_hors_geste: bool = False                                   # le message porte AUSSI une question
    hors_nature: Optional[str] = None                                # [US-396 / CA4] « question » ou « bavardage »
    avis: list[str] = field(default_factory=list)                    # phrases sans mise en forme
    avertissements: list[str] = field(default_factory=list)
    echecs: dict[int, str] = field(default_factory=dict)
    au_bouton: list[int] = field(default_factory=list)

    @property
    def confirmable(self) -> bool:
        return any(o.sort == PRETE for o in self.operations)

    def resume(self) -> str:
        """Le compte rendu neutre gardé dans les échanges, que le modèle relira."""
        blocs: list[str] = []
        if self.ecrites:
            blocs.append("C'est noté : " + " ; ".join(" · ".join(o.lignes) for o in self.ecrites) + ".")
        if self.operations and self.nature not in (HORS_GESTE, QUESTION, INDISPONIBLE):
            attente = []
            for o in self.operations:
                manque = f" (à revoir : {' '.join(o.motifs)})" if o.sort != PRETE else ""
                attente.append(f"{o.rang}. {' · '.join(o.lignes)}{manque}")
            blocs.append("En préparation, rien n'en est noté : " + " ; ".join(attente) + ".")
        blocs += self.avis
        if self.question and not any(self.question in b for b in blocs):
            blocs.append(self.question)
        return "\n".join(blocs) or "Ce n'est pas un geste : rien à noter."


@dataclass
class _Attente:
    """Une opération qui attend : sa fiche telle que lue, sa trace et son sort."""
    rang: int
    fiche: dict
    phrase: str
    sort: dict


@dataclass
class _Ligne:
    fiche: dict
    phrase: str
    index: Optional[int] = None      # sa place dans la fiche du message ; None : elle attendait déjà


@dataclass
class _Plan:
    """La demande telle que le message la laisse, avant tout accord."""
    lignes: list[_Ligne]
    retirees: list[int]
    corrigee: bool                   # le message a voulu remplacer ou retirer quelque chose : l'accord attend

    @property
    def ajouts(self) -> list[_Ligne]:
        return [x for x in self.lignes if x.index is not None]

    @property
    def change(self) -> bool:
        return bool(self.retirees or self.ajouts)


@dataclass
class _Lecture:
    operations: list[tuple[dict, Optional[int]]] = field(default_factory=list)   # (fiche, reprend)
    accord: bool = False
    abandon: Optional[list[int]] = None      # None : pas d'abandon ; [] : toute la demande
    question: Optional[str] = None
    hors_geste: bool = False
    hors_nature: Optional[str] = None
    appels: tuple = ()


class _SansLecture(Exception):
    """[CA17] Modèle indisponible ou fiche illisible : rien n'est appliqué."""


# ═════════════════════════════════════════════════════════════════════════════
# Une demande à la fois par jardinier et par potager
# ═════════════════════════════════════════════════════════════════════════════
_verrous: dict[tuple, threading.Lock] = {}
_garde = threading.Lock()


def _verrou(ctx: TenantContext) -> threading.Lock:
    """Les messages d'un même jardinier se traitent l'un après l'autre : le second « oui » voit ce qu'a fait le premier."""
    with _garde:
        return _verrous.setdefault((ctx.user_id, ctx.potager_id), threading.Lock())


def _requete(db, ctx: TenantContext):
    return db.query(Proposition).filter(
        Proposition.user_id == ctx.user_id, Proposition.potager_id == ctx.potager_id,
        Proposition.nature == svc_propositions.NATURE_OPERATIONS)


def _courante(ctx: TenantContext, instant: datetime, canal: Optional[str]) -> tuple[Optional[int], list[_Attente], bool]:
    """[CA4, CA11] (identifiant, opérations qui attendent, vient-elle de périmer) — lus en base à chaque fois."""
    with svc_propositions.session_sur(ctx.potager_id) as db:
        en_attente = _requete(db, ctx).filter(Proposition.etat == EN_ATTENTE).order_by(Proposition.id.desc()).all()
        if not en_attente:
            return None, [], False
        derniere = en_attente[0]
        if derniere.expire_le <= instant:
            for ligne in [x.id for x in en_attente]:
                svc_propositions.sortir(db, ligne, svc_propositions.ETAT_PERIMEE, maintenant=instant, canal=canal)
            return None, [], True
        lignes = (db.query(OperationProposee)
                  .filter(OperationProposee.proposition_id == derniere.id, OperationProposee.etat.in_(A_ECRIRE))
                  .order_by(OperationProposee.rang).all())
        attente = [_Attente(o.rang, o.contenu["operation"], o.contenu.get("phrase") or "", o.contenu["sort"])
                   for o in lignes]
        return (derniere.id if attente else None), attente, False


def _derniere(ctx: TenantContext) -> tuple[Optional[str], Optional[datetime]]:
    """(état, échéance) de la dernière demande de ce jardinier dans ce potager."""
    with svc_propositions.session_sur(ctx.potager_id) as db:
        ligne = _requete(db, ctx).order_by(Proposition.id.desc()).first()
        return (ligne.etat, ligne.expire_le) if ligne else (None, None)


def _ranger(ctx: TenantContext, lignes: list, canal: Optional[str], jour: date, instant: datetime) -> None:
    """La demande est rangée à neuf : la précédente ne vaut plus (un accord sur elle n'écrit rien)."""
    proposition.preparer(ctx, [x.fiche for x in lignes], lignes[-1].phrase, canal=canal, aujourd_hui=jour,
                         maintenant=instant, phrases=[x.phrase for x in lignes])


# ═════════════════════════════════════════════════════════════════════════════
# Lire
# ═════════════════════════════════════════════════════════════════════════════
def _numero(valeur) -> Optional[int]:
    if isinstance(valeur, bool):
        return None
    try:
        nombre = float(valeur)
    except (TypeError, ValueError):
        return None
    return int(nombre) if nombre.is_integer() else None


def _decoder(reponse) -> _Lecture:
    """La réponse du modèle, ou `_SansLecture`. Un seul appel illisible rejette le tout : rien à moitié."""
    if not reponse.ok or not reponse.appels:
        raise _SansLecture(f"aucun outil lisible ({reponse.statut})")
    lu = _Lecture(appels=tuple(reponse.appels))
    for appel in reponse.appels:
        if not appel.arguments_valides:
            raise _SansLecture(f"arguments de « {appel.nom} » illisibles")
        arguments = appel.arguments
        if appel.nom == contrat.NOTER:
            operations = arguments.get("operations")
            if not isinstance(operations, list) or not operations or not all(
                    isinstance(o, dict) and isinstance(o.get("type"), str) for o in operations):
                raise _SansLecture("fiche sans opérations")
            lu.operations += [({k: v for k, v in o.items() if k != contrat.REPREND}, _numero(o.get(contrat.REPREND)))
                              for o in operations]
        elif appel.nom == contrat.ACCORDER:
            lu.accord = True
        elif appel.nom == contrat.ABANDONNER:
            numeros = arguments.get("operations") or []
            if not isinstance(numeros, list) or any(_numero(n) is None for n in numeros):
                raise _SansLecture("abandon illisible")
            lu.abandon = [_numero(n) for n in numeros]
        elif appel.nom == contrat.DEMANDER:
            lu.question = " ".join(str(arguments.get("question") or "").split())
            if not lu.question:
                raise _SansLecture("question vide")
        elif appel.nom == contrat.HORS_CARNET:
            lu.hors_geste = True
            lu.hors_nature = arguments.get("nature")
        else:
            raise _SansLecture(f"outil inconnu « {appel.nom} »")
    return lu


def _appeler(ctx: TenantContext, envoi: str, bruts: list, historique: Optional[list] = None) -> _Lecture:
    """[CA1, CA21] Un appel au modèle de lecture ; sa réponse brute est gardée, lisible ou non."""
    try:
        reponse = passerelle.appeler_chat_outils(
            ctx=ctx, appel_type=passerelle.TYPE_LECTURE, outils=contrat.outils_lecture(),
            prompt_fixe=contrat.CONSIGNE_LECTURE, message_utilisateur=envoi, historique=historique,
            tool_choice="required", max_tokens=MAX_JETONS, temperature=0.0, reasoning=False,
            reflexion=config.IA_REFLEXION_LECTURE,
        )
    except passerelle.ContexteAppelManquantError:
        raise
    except Exception as e:  # noqa: BLE001 — quota, délai, panne : aucun autre lecteur ne prend le relais (CA17)
        bruts.append({"erreur": f"{type(e).__name__}: {e}"[:500]})
        raise _SansLecture("modèle indisponible") from None
    bruts.append({
        "modele": reponse.modele, "statut": reponse.statut, "texte": reponse.texte,
        "appels": [{"nom": a.nom, "id": a.id, "valides": a.arguments_valides, "arguments": a.brut or a.arguments}
                   for a in reponse.appels],
    })
    return _decoder(reponse)


def _planifier(lu: _Lecture, attente: list[_Attente], message: str) -> _Plan:
    """La demande après ce message : retraits, remplacements par la fiche entière (CA6, CA9), puis ajouts (CA8)."""
    retirees: list[int] = []
    if lu.abandon is not None:
        retirees = [a.rang for a in attente if not lu.abandon or a.rang in lu.abandon]
    base = [a for a in attente if a.rang not in retirees]
    # Un numéro qui ne désigne rien : le message voulait changer quelque chose, on ne sait pas quoi.
    hors_liste = bool(attente and lu.abandon and set(lu.abandon) - {a.rang for a in attente})
    par_rang = {a.rang: a for a in base}
    remplacements: dict[int, list[_Ligne]] = {}
    ajouts: list[_Ligne] = []
    for index, (fiche, reprend) in enumerate(lu.operations):
        vise = par_rang.get(reprend)
        if vise is None:
            hors_liste = hors_liste or bool(attente and reprend is not None)
            ajouts.append(_Ligne(fiche, message, index))
            continue
        if json.dumps(fiche, sort_keys=True) == json.dumps(vise.fiche, sort_keys=True):
            continue                        # recopiée sans changement
        remplacements.setdefault(vise.rang, []).append(_Ligne(fiche, f"{vise.phrase} | {message}", index))
    lignes: list[_Ligne] = []
    for a in base:
        lignes += remplacements.get(a.rang) or [_Ligne(a.fiche, a.phrase)]
    return _Plan(lignes + ajouts, retirees, bool(retirees or remplacements or hors_liste))


def _historique(lu: _Lecture, faits: str) -> list[dict]:
    """La réponse du modèle et, sur sa fiche, ce que les contrôles en disent."""
    ids = [a.id or f"appel{n:04d}" for n, a in enumerate(lu.appels)]
    demandes = [{"id": i, "type": "function", "function": {
        "name": a.nom, "arguments": a.brut or json.dumps(a.arguments, ensure_ascii=False)}} for i, a in zip(ids, lu.appels)]
    retours, dits = [], False
    for i, a in zip(ids, lu.appels):
        contenu = "Bien reçu."
        if a.nom == contrat.NOTER and not dits:
            contenu, dits = contrat.RETOUR_CONTROLE.format(faits=faits), True
        retours.append({"role": "tool", "tool_call_id": i, "name": a.nom, "content": contenu})
    return [{"role": "assistant", "content": "", "tool_calls": demandes}, *retours]


def _faits(plan: _Plan, sorts: list) -> str:
    """Ce qui bloque les opérations de ce message, numérotées comme dans la fiche du modèle."""
    lignes = []
    for ligne, sort in zip(plan.lignes, sorts):
        if ligne.index is None or sort.sort == PRETE:
            continue
        culture = ligne.fiche.get("culture")
        texte = (f"- opération {ligne.index + 1} ({sort.type}{f' · {culture}' if culture else ''}) : "
                 f"{'à préciser' if sort.sort == A_PRECISER else 'impossible'} — {' '.join(sort.motifs)}")
        if sort.choix:
            texte += " Choix possibles : " + " ; ".join(
                f"{c['valeur']} ({c['libelle']})" if c["valeur"] != c["libelle"] else c["valeur"]
                for c in sort.choix[:_CHOIX_CITES])
        lignes.append(texte)
    return "\n".join(lignes)


def _controler_et_rendre(
    ctx: TenantContext, lu: _Lecture, plan: _Plan, attente: list[_Attente], message: str, envoi: str, jour: date,
    bruts: list,
) -> _Plan:
    """[CA2] Une opération de ce message impossible ou à préciser : le fait est rendu au modèle, une seule fois."""
    if not plan.ajouts:
        return plan
    with svc_propositions.session_sur(ctx.potager_id) as db:
        faits = _faits(plan, verifier(db, ctx, [x.fiche for x in plan.lignes], jour))
    if not faits:
        return plan
    try:
        reprise = _appeler(ctx, envoi, bruts, _historique(lu, faits))
    except _SansLecture as e:
        log.warning("[US-395 / CA2] Retour du contrôle sans réponse lisible (%s) : la première fiche est gardée", e)
        return plan
    lu.question = reprise.question or lu.question
    # Une fiche corrigée qui a moins d'opérations ferait disparaître un geste dit : la première est alors gardée (CA15).
    if len(reprise.operations) < len(lu.operations):
        return plan
    lu.operations = reprise.operations
    return _planifier(lu, attente, message)


# ═════════════════════════════════════════════════════════════════════════════
# Appliquer
# ═════════════════════════════════════════════════════════════════════════════
def _accorder(
    ctx: TenantContext, demande_id: int, resultat: Resultat, au_bouton: bool, canal: Optional[str], jour: date,
    instant: datetime, ajouts: list, montre: Optional[datetime] = None,
) -> None:
    """[CA5, CA10, CA12, CA13] Écrit ce qui est prêt ; le reste, et les gestes nouveaux, forment la demande suivante.

    `instant` : quand l'accord est arrivé ; `montre` : quand la demande suivante sera montrée (son délai part de là).
    """
    montre = montre or instant
    touchees = proposition.reverifier(ctx, demande_id)
    accord = proposition.confirmer(ctx, demande_id, au_bouton=au_bouton, canal=canal, maintenant=instant)
    apres = proposition.lire(ctx, demande_id)
    if accord.refus:
        perimee = apres is not None and apres.etat == svc_propositions.ETAT_PERIMEE
        resultat.nature = PERIMEE if perimee else SANS_DEMANDE
        resultat.avis.append(AVIS_PERIMEE if perimee else accord.refus)
        if ajouts:
            _ranger(ctx, ajouts, canal, jour, montre)
        return
    resultat.nature = ACCORD
    resultat.ecrites = [o for o in apres.operations if o.rang in accord.ecrites]
    resultat.avertissements, resultat.echecs = accord.avertissements, accord.echecs
    with svc_propositions.session_sur(ctx.potager_id) as db:
        reste = [_Ligne(o.contenu["operation"], o.contenu.get("phrase") or "") for o in
                 db.query(OperationProposee).filter(
                     OperationProposee.proposition_id == demande_id, OperationProposee.etat.in_(A_ECRIRE))
                 .order_by(OperationProposee.rang)]
    if ajouts or (reste and (accord.ecrites or touchees)):
        _ranger(ctx, reste + ajouts, canal, jour, montre)
    resultat.au_bouton = accord.au_bouton
    if touchees:
        resultat.avis.append(AVIS_POTAGER_CHANGE)
    resultat.avis += [f"Une opération n'a pas pu être écrite : {motif}" for motif in accord.echecs.values()]
    if accord.au_bouton:
        resultat.avis.append(AVIS_BOUTON)
    if reste:
        if accord.ecrites:
            resultat.avis.append(AVIS_RESTE)
        elif not (accord.au_bouton or accord.echecs or touchees):
            resultat.avis.append(AVIS_PAS_PRETE)
    elif not accord.ecrites and accord.deja_ecrites:
        resultat.avis.append(AVIS_DEJA_NOTE)


def _appliquer(
    ctx: TenantContext, lu: _Lecture, plan: _Plan, demande_id: Optional[int], perimee: bool, vient_de_perimer: bool,
    canal: Optional[str], jour: date, instant: datetime, montre: datetime,
) -> Resultat:
    resultat = Resultat(DEMANDE, question=lu.question, retirees=plan.retirees, hors_nature=lu.hors_nature)
    resultat.aussi_hors_geste = lu.hors_geste and bool(lu.operations or lu.accord or lu.abandon is not None)

    if lu.accord and not plan.corrigee:
        if demande_id is not None:
            _accorder(ctx, demande_id, resultat, False, canal, jour, instant, plan.ajouts, montre)
            return resultat
        if perimee:
            resultat.nature = PERIMEE
            resultat.avis.append(AVIS_PERIMEE)
        else:
            resultat.nature = SANS_DEMANDE
            deja = _derniere(ctx)[0] == svc_propositions.ETAT_CONFIRMEE
            resultat.avis.append(AVIS_DEJA_NOTE if deja else AVIS_RIEN_ATTEND)
        if plan.ajouts:
            _ranger(ctx, plan.ajouts, canal, jour, montre)
        return resultat

    if plan.change:
        if plan.lignes:
            _ranger(ctx, plan.lignes, canal, jour, montre)
        else:
            proposition.abandonner(ctx, demande_id, canal=canal)
            resultat.nature = ABANDON
        if plan.retirees:
            resultat.avis.append(AVIS_ABANDON)
        if lu.accord:
            resultat.avis.append(AVIS_CHANGEE)
        if vient_de_perimer:
            resultat.avis.append(AVIS_OUBLIEE)
        return resultat

    if lu.accord and demande_id is not None:
        resultat.avis.append(AVIS_CHANGEE)    # rien n'a changé, mais on ne sait pas à quoi l'accord s'applique
    elif lu.abandon is not None and demande_id is None:
        resultat.nature = SANS_DEMANDE
        resultat.avis.append(AVIS_PERIMEE if perimee else AVIS_RIEN_ATTEND)
    elif lu.operations:
        pass                                  # recopie sans changement : la demande est montrée de nouveau
    elif lu.question:
        resultat.nature = QUESTION
    elif lu.hors_geste:
        resultat.nature = HORS_GESTE
    return resultat


def _completer(ctx: TenantContext, resultat: Resultat, instant: datetime, canal: Optional[str]) -> None:
    """Ce qui attend réellement, relu en base : rien n'est annoncé qui n'y figure (CA15)."""
    demande_id, _attente, _ = _courante(ctx, instant, canal)
    if demande_id is None:
        return
    resultat.demande_id = demande_id
    resultat.operations = [o for o in proposition.lire(ctx, demande_id).operations if o.etat in A_ECRIRE]
    if not resultat.question and resultat.nature in (DEMANDE, ACCORD):
        resultat.question = next((o.motifs[0] for o in resultat.operations if o.sort == A_PRECISER and o.motifs), None)


def _noter_echange(
    ctx: TenantContext, message: str, resultat: Resultat, canal: str, instant: datetime, bruts: list,
) -> None:
    """[CA21] L'échange et la réponse brute du modèle, avec les conversations (gardés 30 jours)."""
    resume = resultat.resume()
    svc_conversations.noter(
        ctx, message, resume, canal=canal, maintenant=instant,
        messages=[{"role": "user", "content": message},
                  {"role": "assistant", "content": resume,
                   "_lecture": {"demande_id": resultat.demande_id, "nature": resultat.nature, "reponses": bruts}}])


# ═════════════════════════════════════════════════════════════════════════════
# Les portes d'entrée d'un canal
# ═════════════════════════════════════════════════════════════════════════════
def traiter(
    ctx: TenantContext, message: str, *, canal: str, maintenant: Optional[datetime] = None,
    aujourd_hui: Optional[date] = None,
) -> Resultat:
    """Un message libre du jardinier. `maintenant` : instant UTC, comme les tables."""
    instant = maintenant or datetime.utcnow()
    depart = time.monotonic()
    local = svc_fil.heure_locale(instant)
    jour = aujourd_hui or local.date()
    with _verrou(ctx):
        demande_id, attente, vient_de_perimer = _courante(ctx, instant, canal)
        perimee = vient_de_perimer
        if demande_id is None and not perimee:
            etat_passe, echeance = _derniere(ctx)
            perimee = etat_passe == svc_propositions.ETAT_PERIMEE and instant - echeance < _PERIMEE_RAPPELEE
        echanges = [(svc_fil.heure_locale(t.cree_le), t.texte_jardinier, t.texte_compagnon)
                    for t in svc_fil.lire_tours(ctx, instant)]
        with svc_propositions.session_sur(ctx.potager_id) as db:
            envoi = message_modele.composer(
                db, ctx, etat.lire(db, ctx, jour), message, local, jour, echanges,
                [(a.rang, a.fiche, a.sort) for a in attente], perimee)
        bruts: list = []
        try:
            lu = _appeler(ctx, envoi, bruts)
        except _SansLecture as e:
            log.warning("[US-395 / CA17] Message non lu (%s) : rien n'est écrit (potager %s)", e, ctx.potager_id)
            resultat = Resultat(INDISPONIBLE, avis=[AVIS_INDISPONIBLE] + ([AVIS_CONSERVEE] if attente else []))
        else:
            plan = _controler_et_rendre(ctx, lu, _planifier(lu, attente, message), attente, message, envoi, jour, bruts)
            # [CA11] Comme sur Telegram, le délai part de l'affichage : le temps de lecture du modèle ne le mange pas.
            montre = instant + timedelta(seconds=time.monotonic() - depart)
            resultat = _appliquer(ctx, lu, plan, demande_id, perimee, vient_de_perimer, canal, jour, instant, montre)
        _completer(ctx, resultat, instant, canal)
        _noter_echange(ctx, message, resultat, canal, instant, bruts)
    log.info("[US-395] Message traité : %s, %d écrite(s), %d en attente (potager %s)", resultat.nature,
             len(resultat.ecrites), len(resultat.operations), ctx.potager_id)
    return resultat


def accorder_au_bouton(
    ctx: TenantContext, demande_id: int, *, canal: str, maintenant: Optional[datetime] = None,
    aujourd_hui: Optional[date] = None,
) -> Resultat:
    """[CA12] L'accord au bouton : le seul qui exécute une annulation. Sur une demande remplacée, il n'écrit rien."""
    instant = maintenant or datetime.utcnow()
    jour = aujourd_hui or svc_fil.heure_locale(instant).date()
    with _verrou(ctx):
        courante, _attente, vient_de_perimer = _courante(ctx, instant, canal)
        resultat = Resultat(SANS_DEMANDE)
        if vient_de_perimer:
            resultat.nature = PERIMEE
            resultat.avis.append(AVIS_PERIMEE)
        elif courante != demande_id:
            resultat.avis.append(AVIS_PLUS_ACTUELLE)
        else:
            _accorder(ctx, demande_id, resultat, True, canal, jour, instant, [])
        _completer(ctx, resultat, instant, canal)
        _noter_echange(ctx, "(accord au bouton)", resultat, canal, instant, [])
    return resultat


def abandonner_au_bouton(
    ctx: TenantContext, demande_id: int, *, canal: str, maintenant: Optional[datetime] = None,
) -> Resultat:
    instant = maintenant or datetime.utcnow()
    with _verrou(ctx):
        courante, attente, _ = _courante(ctx, instant, canal)
        resultat = Resultat(SANS_DEMANDE, avis=[AVIS_PLUS_ACTUELLE])
        if courante == demande_id and proposition.abandonner(ctx, demande_id, canal=canal):
            resultat = Resultat(ABANDON, avis=[AVIS_ABANDON], retirees=[a.rang for a in attente])
        _completer(ctx, resultat, instant, canal)
        _noter_echange(ctx, "(abandon au bouton)", resultat, canal, instant, [])
    return resultat


#: Les gestes dont la culture désignée dit le lieu (une correction, elle, peut avoir à changer la parcelle).
_LIEU_DIT_PAR_LA_CIBLE = ("recolte", "perte", "fin_culture", "arrosage", "desherbage", "binage", "paillage", "amendement",
                          "eclaircie", "taille", "tuteurage", "protection", "traitement", "observation")


def _avec_le_choix(fiche: dict, choix: dict) -> dict:
    """La fiche de l'opération, avec la valeur que le jardinier vient de désigner au bouton."""
    nouvelle, case, valeur = dict(fiche), choix["case"], choix["valeur"]
    geste = nouvelle.get("type")
    if case == "parcelle":
        nouvelle[case] = {"valeur": valeur, "source": contrat.DITE}
    elif case == "cibles":
        nouvelle[case] = [valeur]
        if geste in _LIEU_DIT_PAR_LA_CIBLE:
            nouvelle.pop("parcelle", None)
        if geste == "plantation":
            nouvelle["origine"] = "godets"
        elif geste == "perte":                 # la cible dit si la perte touche des plants en place ou des godets
            nouvelle["touche"] = contrat.GODETS if str(valeur).startswith("L") else contrat.EN_PLACE
    else:
        nouvelle[case] = valeur
        if case == "origine":
            nouvelle.pop("cibles", None)
    return nouvelle


def choisir_au_bouton(
    ctx: TenantContext, demande_id: int, rang: int, indice: int, *, canal: str,
    maintenant: Optional[datetime] = None, aujourd_hui: Optional[date] = None,
) -> Resultat:
    """[US-396 / CA10] Un des choix proposés, désigné au bouton : la fiche est complétée sans appel au modèle.

    La demande est rangée à neuf et montrée de nouveau : rien n'est écrit avant l'accord.
    """
    instant = maintenant or datetime.utcnow()
    jour = aujourd_hui or svc_fil.heure_locale(instant).date()
    libelle = ""
    with _verrou(ctx):
        courante, attente, vient_de_perimer = _courante(ctx, instant, canal)
        resultat = Resultat(SANS_DEMANDE, avis=[AVIS_PLUS_ACTUELLE])
        if vient_de_perimer:
            resultat = Resultat(PERIMEE, avis=[AVIS_PERIMEE])
        elif courante == demande_id:
            operation = next((o for o in proposition.lire(ctx, demande_id).operations if o.rang == rang), None)
            if operation is not None and 0 <= indice < len(operation.choix):
                choix = operation.choix[indice]
                libelle = choix["libelle"]
                _ranger(ctx, [_Ligne(_avec_le_choix(a.fiche, choix) if a.rang == rang else a.fiche, a.phrase)
                              for a in attente], canal, jour, instant)
                resultat = Resultat(DEMANDE)
        _completer(ctx, resultat, instant, canal)
        _noter_echange(ctx, f"(choix au bouton : {libelle})", resultat, canal, instant, [])
    return resultat


def demande_en_cours(ctx: TenantContext, maintenant: Optional[datetime] = None) -> Optional[Resultat]:
    """La demande qui attend ce jardinier dans ce potager, sans appel au modèle."""
    instant = maintenant or datetime.utcnow()
    resultat = Resultat(DEMANDE)
    with _verrou(ctx):
        _completer(ctx, resultat, instant, None)
    return resultat if resultat.demande_id is not None else None
