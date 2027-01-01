"""app/bot/lecteur.py — [US-396] Telegram parle au moteur court (US-395) : la carte, les boutons, les suites.

Un message libre, écrit ou dicté, est remis tel quel à `app.services.operations.moteur` ; ce module met son `Resultat`
en forme. Il ne lit pas la phrase et ne porte aucune règle de geste (CA1, CA5). Ce qui n'est pas un geste reçoit la
réponse actuelle du bot (CA4), sans que l'ancien lecteur de gestes soit jamais appelé.
"""
from __future__ import annotations

import asyncio
from typing import Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from app.services import interpreteur_commandes as svc_interpreteur
from app.services.compagnon import corrections as svc_corrections
from app.services.compagnon import orchestrateur as svc_orchestrateur
from app.services.compagnon import propositions as svc_propositions
from app.services.context import current_context
from app.services.operations import moteur
from app.services.operations.verification import IMPOSSIBLE, PRETE
from utils.tts import send_voice_reply

from .bilan import proposer_bilan
from .commandes_profil import phrase_de_profil
from .commandes_rappels import proposer_rappel
from .derniere_recolte import proposer_derniere
from .interpretation import _armer, _contexte_sur, _jardinier_au_clic, _traiter_commande_interpretee, contexte_court_de
from .messages_spontanes import reprendre_reponse
from .noyau import _decouper_en_blocs, log
from .questions import _ask_question, _consulter_godets, _is_requete_godets

#: Préfixe des boutons de la carte : `lec:<geste>:<potager>:<demande>[:<opération>:<choix>]`.
PREFIXE = "lec"
_CHOIX_MAX = 12
_LIBELLE_MAX = 60

MSG_LECTURE = "⏳ Je lis votre message..."
MSG_CARTE_PERIMEE = "Cette carte n'est plus valable : rien n'est écrit."
MSG_INCIDENT = "❌ Un incident m'a empêché de traiter votre message. Vérifiez /historique avant de le redire."
MSG_PAS_UN_GESTE = "Je n'ai pas lu de geste dans ce message : rien n'est noté."


# ═════════════════════════════════════════════════════════════════════════════
# La carte
# ═════════════════════════════════════════════════════════════════════════════
def _attente(operations: list) -> list[str]:
    """[CA6, CA8] Tout ce qui attend : ce qui sera écrit, puis ce qui manque ou ce qui bloque."""
    lignes: list[str] = []
    for o in operations:
        numero = f"{o.rang}. " if len(operations) > 1 else ""
        if o.sort == PRETE:
            lignes += [f"{numero}{ligne}" for ligne in o.lignes]
            lignes += [f"   ⚠️ {s}" for s in o.signalements]
            if o.au_bouton:
                lignes.append("   (effacement : au bouton seulement)")
        else:
            marque = "⛔" if o.sort == IMPOSSIBLE else "❓"
            lignes.append(f"{marque} {numero}{' · '.join(o.lignes)} : {' '.join(o.motifs)}")
        if o.motif_echec:
            lignes.append(f"   ❌ non écrit : {o.motif_echec}")
    return lignes


def rendre(resultat: moteur.Resultat, dit: Optional[str] = None) -> str:
    """Le message montré au jardinier, en texte brut. `dit` : la transcription d'un vocal (CA2)."""
    blocs: list[str] = [f"🗣 « {dit} »"] if dit else []
    if resultat.ecrites:
        notees = [f"• {ligne}" for o in resultat.ecrites for ligne in o.lignes]
        blocs.append("\n".join(["✅ C'est noté :", *notees]))
    if resultat.avertissements:
        blocs.append("\n".join(resultat.avertissements))
    if resultat.operations:
        titre = "📋 Pas encore noté :" if resultat.ecrites else "📋 À confirmer, rien n'est encore noté :"
        blocs.append("\n".join([titre, *_attente(resultat.operations)]))
    blocs += resultat.avis
    if resultat.question and not any(resultat.question in bloc for bloc in blocs):
        blocs.append(f"❓ {resultat.question}")
    if resultat.operations:
        suite = "Confirmez, ou corrigez en texte ou en vocal" if resultat.confirmable else "Répondez en texte ou en vocal"
        blocs.append(f"{suite} (60 secondes).")
    return "\n\n".join(blocs) or resultat.resume()


def clavier(resultat: moteur.Resultat, potager_id: int) -> Optional[InlineKeyboardMarkup]:
    """[CA10] « Confirmer » et « Annuler » ; et, quand un choix manque, les choix réels du potager."""
    if resultat.demande_id is None or not resultat.operations:
        return None

    def bouton(libelle: str, geste: str, *suite: int) -> InlineKeyboardButton:
        donnees = ":".join(str(x) for x in (PREFIXE, geste, potager_id, resultat.demande_id, *suite))
        return InlineKeyboardButton(libelle[:_LIBELLE_MAX], callback_data=donnees)

    rangees: list[list[InlineKeyboardButton]] = []
    a_choisir = next((o for o in resultat.operations if o.sort != PRETE and o.choix), None)
    if a_choisir is not None:
        numero = f"{a_choisir.rang} · " if len(resultat.operations) > 1 else ""
        rangees += [[bouton(f"{numero}{c['libelle']}", "ch", a_choisir.rang, i)]
                    for i, c in enumerate(a_choisir.choix[:_CHOIX_MAX])]
    fin = [bouton("✅ Confirmer", "ok")] if resultat.confirmable else []
    rangees.append([*fin, bouton("✖️ Annuler", "non")])
    return InlineKeyboardMarkup(rangees)


async def _envoyer(message, texte: str, boutons: Optional[InlineKeyboardMarkup] = None, a_remplacer=None) -> None:
    """Un message, découpé s'il dépasse la limite de Telegram ; les boutons suivent le dernier bloc."""
    blocs = _decouper_en_blocs(texte)
    for i, bloc in enumerate(blocs):
        sous = boutons if i == len(blocs) - 1 else None
        if i == 0 and a_remplacer is not None:
            await a_remplacer.edit_text(bloc, reply_markup=sous)
        else:
            await message.reply_text(bloc, reply_markup=sous)


async def _apres_ecriture(update: Update, message, contexte, resultat: moteur.Resultat) -> None:
    """[CA3] Ce qui suivait déjà un geste noté : rappel, carte bilan, « C'était la dernière », retour vocal."""
    ids = [i for o in resultat.ecrites for i in o.evenement_ids]
    if ids:
        await proposer_rappel(update, [({}, i) for i in ids])
        if any(o.type == "fin_culture" for o in resultat.ecrites):
            await proposer_bilan(message, contexte, ids)
        if any(o.type == "recolte" for o in resultat.ecrites):
            await proposer_derniere(message, contexte, ids)
    if update.message is not None:
        await send_voice_reply(update, "C'est noté. " + " ; ".join(x for o in resultat.ecrites for x in o.lignes))


# ═════════════════════════════════════════════════════════════════════════════
# Ce qui n'est pas un geste
# ═════════════════════════════════════════════════════════════════════════════
def _touche_un_geste(resultat) -> bool:
    """[CA5] L'ancien interpréteur propose-t-il de corriger ou d'effacer un geste ? Alors il n'a pas la parole."""
    proposition = getattr(resultat, "proposition", resultat)
    return any(
        getattr(etape, "commande", None) == svc_corrections.COMMANDE
        and getattr(etape, "sous_commande", None) in (svc_corrections.SOUS_CORRIGER, svc_corrections.SOUS_ANNULER)
        for etape in getattr(proposition, "etapes", (proposition,))
    )


async def _repondre_hors_geste(update: Update, ctx: ContextTypes.DEFAULT_TYPE, texte: str,
                               nature: Optional[str], repli: Optional[str] = None) -> None:
    """[CA4] La réponse actuelle du bot : profil, commandes dites en français, questions. Aucun geste n'y est lu.

    `repli` : la phrase n'est pas une question pour le moteur ; si l'ancien chemin ne la prend pas, dire cela."""
    if await phrase_de_profil(update, ctx, texte):
        return
    if nature == "question" and _is_requete_godets(texte):
        await _consulter_godets(update)
        return
    canal = svc_orchestrateur.Canal(
        nom=svc_propositions.CANAL_TELEGRAM, contexte_court=lambda: contexte_court_de(update),
    )
    lu = (await svc_orchestrateur.distribuer(texte, current_context(), canal)).resultat
    if not _touche_un_geste(lu) and await _traiter_commande_interpretee(update, ctx, lu):
        return
    if repli:
        await update.message.reply_text(repli)
        return
    aiguillage = lu if isinstance(lu, svc_interpreteur.Aiguillage) else None
    if aiguillage is not None and aiguillage.vers == svc_interpreteur.VERS_QUESTION:
        await _ask_question(update, texte, nature=aiguillage.nature_question)
    elif nature == "bavardage" or (aiguillage is not None and aiguillage.vers == svc_interpreteur.VERS_GESTE):
        await update.message.reply_text(MSG_PAS_UN_GESTE)
    else:
        await _ask_question(update, texte)


def _une_commande_attend(contexte) -> bool:
    """Une proposition de commande de l'ancien chemin attend-elle son « oui » ?"""
    return svc_propositions.en_attente(contexte.user_id, contexte.potager_id) is not None


# ═════════════════════════════════════════════════════════════════════════════
# Les portes d'entrée
# ═════════════════════════════════════════════════════════════════════════════
async def recevoir(update: Update, ctx: ContextTypes.DEFAULT_TYPE, texte: str, msg=None, vocal: bool = False) -> None:
    """[CA1, CA2] Un message libre, écrit ou transcrit : le même chemin. `msg` : le message d'attente d'un vocal."""
    contexte = current_context()
    dit = texte if vocal else None
    if msg is None:
        msg = await update.message.reply_text(MSG_LECTURE)
    try:
        # [US-267 / CA8] La réponse à un message spontané se lit avec son signal, sauf si une carte attend :
        # un « oui » vise alors la carte. La carte n'est consultée que dans ce cas : la consulter la périme.
        reprise = reprendre_reponse(update, texte)
        if reprise != texte and await asyncio.to_thread(moteur.demande_en_cours, contexte) is None:
            texte = reprise
        # Hors de la boucle du bot : le moteur tient un verrou pendant l'appel au modèle.
        resultat = await asyncio.to_thread(moteur.traiter, contexte, texte, canal=svc_propositions.CANAL_TELEGRAM)
    except Exception:  # noqa: BLE001 — le jardinier sait toujours où il en est
        log.exception("[US-396] Message non traité (potager %s)", contexte.potager_id)
        await msg.edit_text(MSG_INCIDENT)
        return

    sans_objet = resultat.nature == moteur.SANS_DEMANDE and not resultat.operations
    if resultat.nature == moteur.HORS_GESTE or (sans_objet and _une_commande_attend(contexte)):
        if dit:
            await msg.edit_text(f"🗣 « {dit} »")
        else:
            await msg.delete()
        repli = None if resultat.nature == moteur.HORS_GESTE else rendre(resultat)
        await _repondre_hors_geste(update, ctx, texte, resultat.hors_nature, repli)
        return

    await _envoyer(update.message, rendre(resultat, dit), clavier(resultat, contexte.potager_id), a_remplacer=msg)
    if resultat.ecrites:
        await _apres_ecriture(update, update.message, contexte, resultat)
    if resultat.aussi_hors_geste and resultat.hors_nature == "question":
        await _ask_question(update, texte)


async def lecture_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """[CA10, CA11, CA12] Les boutons d'une carte. La carte dit son potager : l'accord ne change jamais de potager."""
    query = update.callback_query
    await query.answer()
    morceaux = (query.data or "").split(":")
    if len(morceaux) < 4 or not all(x.isdigit() for x in morceaux[2:]):
        return
    geste, potager_id, demande_id = morceaux[1], int(morceaux[2]), int(morceaux[3])
    user_id = _jardinier_au_clic(update)
    contexte = _contexte_sur(user_id, potager_id) if user_id is not None else None
    if contexte is None:
        await query.message.reply_text("Vous n'avez plus accès à ce potager : rien n'est écrit.")
        return
    _armer(contexte)
    canal = svc_propositions.CANAL_TELEGRAM
    try:
        if geste == "ok":
            resultat = await asyncio.to_thread(moteur.accorder_au_bouton, contexte, demande_id, canal=canal)
        elif geste == "non":
            resultat = await asyncio.to_thread(moteur.abandonner_au_bouton, contexte, demande_id, canal=canal)
        elif geste == "ch" and len(morceaux) == 6:
            resultat = await asyncio.to_thread(
                moteur.choisir_au_bouton, contexte, demande_id, int(morceaux[4]), int(morceaux[5]), canal=canal)
        else:
            return
    except Exception:  # noqa: BLE001
        log.exception("[US-396] Bouton de carte non traité (potager %s)", potager_id)
        await query.message.reply_text(MSG_INCIDENT)
        return
    if resultat.nature == moteur.SANS_DEMANDE:
        # [CA12] Carte remplacée ou déjà traitée : elle perd ses boutons, la demande courante garde les siens.
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text(MSG_CARTE_PERIMEE)
        return
    await _envoyer(query.message, rendre(resultat), clavier(resultat, potager_id), a_remplacer=query.message)
    if resultat.ecrites:
        await _apres_ecriture(update, query.message, contexte, resultat)
