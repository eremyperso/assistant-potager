"""
app/bot/bilan.py — La commande /bilan [US-372] et le bouton après une fin de culture [US-371 / CA6]
=================================================================================================
Un bouton ouvre la PWA sur la carte. Aucune logique ici : `bilan_reponse` écrit le bilan,
le service dit quelles cultures viennent de se terminer.

Telegram refuse un bouton vers une adresse locale : sans PWA publique, rien n'est proposé.
"""
from __future__ import annotations

from html import escape
from urllib.parse import quote, urlencode, urlparse

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from app.config import FRONTEND_URL
from app.services import bilan_saison as svc_bilan_saison
from app.services import bilan_reponse as svc_reponse
from app.services.context import current_context
from database.db import SessionLocal
from .noyau import log

_TITRES = ("📊", "🧺", "🏆", "🌱", "📝", "🌿", "📍")
_HOTES_LOCAUX = {"localhost", "127.0.0.1", "0.0.0.0", ""}


def _lien(contexte, bilan: dict) -> str:
    """Le lien profond de la PWA sur la carte, potager compris."""
    parametres = {"vue": "saison", "bilan": bilan["id"], "annee": str(bilan["annee"]),
                  "potager": str(contexte.potager_id)}
    return f"{FRONTEND_URL.rstrip('/')}/?{urlencode(parametres, quote_via=quote)}"


def _clavier(liens: list[dict]) -> InlineKeyboardMarkup | None:
    """Les boutons vers la PWA ; aucun si l'adresse est locale (Telegram la refuse)."""
    boutons = [[InlineKeyboardButton(f"📊 {x['libelle']}", url=x["url"])]
               for x in liens if (urlparse(x["url"]).hostname or "") not in _HOTES_LOCAUX]
    return InlineKeyboardMarkup(boutons) if boutons else None


def _en_html(texte: str) -> str:
    """Les lignes de titre en gras ; tout le reste est échappé."""
    return "\n".join(f"<b>{escape(x, quote=False)}</b>" if x.startswith(_TITRES) else escape(x, quote=False)
                     for x in texte.split("\n"))


async def cmd_bilan(update, ctx) -> None:
    """[CA4] /bilan [culture] [année] : la synthèse de la saison ou le bilan d'une culture."""
    mots = list(getattr(ctx, "args", None) or [])
    saison = ""
    if mots and len(mots[-1]) == 4 and mots[-1].isdigit():     # forme fixe : l'année en dernier
        saison = mots.pop()
    message = update.effective_message
    try:
        db = SessionLocal()
        try:
            donnees = svc_reponse.repondre(db, current_context(), saison=saison, culture=" ".join(mots).lower())
        finally:
            db.close()
    except ValueError as refus:
        await message.reply_text(str(refus))
        return
    except Exception:
        log.exception("[US-372] /bilan impossible")
        await message.reply_text("Je n'arrive pas à lire le bilan pour l'instant.")
        return
    await message.reply_text(_en_html(donnees["a_afficher"]), parse_mode="HTML",
                             reply_markup=_clavier(donnees["liens"]))


async def proposer_bilan(message, contexte, evenement_ids: list[int]) -> None:
    """Un message et un bouton par culture terminée ; jamais d'erreur vers le jardinier."""
    try:
        db = SessionLocal()
        try:
            bilans = svc_bilan_saison.bilans_apres_fin(db, contexte, evenement_ids)
        finally:
            db.close()
        boutons = []
        for b in bilans:
            url = _lien(contexte, b)
            if (urlparse(url).hostname or "") in _HOTES_LOCAUX:
                log.info("[US-371] PWA locale : bouton « Voir le bilan » non proposé")
                return
            nom = svc_reponse._nom(b["culture"], b["parcelle"])
            boutons.append([InlineKeyboardButton(f"📊 Voir le bilan : {nom}", url=url)])
        if boutons:
            await message.reply_text("Culture terminée.", reply_markup=InlineKeyboardMarkup(boutons))
    except Exception:
        log.exception("[US-371] Proposition du bilan après la fin de culture impossible")
