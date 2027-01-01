"""
app/bot/derniere_recolte.py — Le bouton « C'était la dernière » après une récolte [US-402 / CA11, CA12]
=======================================================================================================
Aucune logique ici : `app.services.derniere_recolte` dit quand le proposer et ce qu'il écrit.
Le bouton est facultatif : ignoré, il n'écrit rien et n'est jamais relancé.
"""
from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from app.services import derniere_recolte as svc_derniere
from app.services.context import current_context
from app.services.permissions import PermissionInsuffisanteError
from database.db import SessionLocal
from .bilan import proposer_bilan
from .noyau import log

PREFIXE = "derniere:"


def _nom(d: dict) -> str:
    nom = " ".join(x for x in (d["culture"], d.get("variete")) if x)
    return f"{nom.capitalize()} · {d['parcelle']}" if d.get("parcelle") else nom.capitalize()


async def proposer_derniere(message, contexte, evenement_ids: list[int]) -> None:
    """Un message et un bouton par culture en récolte ; jamais d'erreur vers le jardinier."""
    try:
        db = SessionLocal()
        try:
            propositions = svc_derniere.a_proposer(db, contexte, evenement_ids)
        finally:
            db.close()
        for d in propositions:
            # Le potager voyage dans le bouton : une carte du portail peut viser un autre potager que l'actif.
            await message.reply_text(
                f"🧺 {_nom(d)} reste en récolte.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
                    d["libelle"], callback_data=f"{PREFIXE}{contexte.potager_id}:{d['evenement_id']}")]]),
            )
    except Exception:
        log.exception("[US-402] Proposition de « C'était la dernière » impossible")


async def derniere_recolte_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """[CA12] Note la fin de cette seule culture. Un second appui n'écrit rien."""
    query = update.callback_query
    await query.answer()
    potager, _, numero = (query.data or "")[len(PREFIXE):].partition(":")
    contexte = current_context()
    if str(contexte.potager_id) != potager or not numero.isdigit():
        await query.message.reply_text("Cette récolte est dans un autre potager : revenez-y pour terminer la culture.")
        return
    db = SessionLocal()
    try:
        fin = svc_derniere.noter(db, contexte, int(numero))
    except svc_derniere.RecolteIntrouvableError:
        await query.edit_message_text("Cette récolte n'est plus au carnet : rien n'a été noté.", reply_markup=None)
        return
    except PermissionInsuffisanteError as e:
        await query.message.reply_text(f"⛔ {e}")
        return
    except Exception as e:
        db.rollback()
        log.exception("[US-402] « C'était la dernière » impossible")
        await query.message.reply_text(f"❌ {e}")
        return
    finally:
        db.close()
    if fin["deja"]:
        await query.edit_message_text(f"{_nom(fin)} : déjà terminée, rien n'a été ajouté.", reply_markup=None)
        return
    jour = "/".join(reversed(fin["date"].split("-")))
    await query.edit_message_text(f"✅ {_nom(fin)} : culture terminée le {jour}.", reply_markup=None)
    await proposer_bilan(query.message, contexte, [fin["evenement_id"]])
