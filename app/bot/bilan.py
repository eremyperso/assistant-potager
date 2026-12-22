"""
app/bot/bilan.py — Après une fin de culture, proposer sa carte bilan [US-371 / CA6]
===================================================================================
Un bouton qui ouvre la PWA sur la carte. Aucune logique ici : le service dit quelles
cultures viennent de se terminer, le lien profond est celui des autres écrans.

Telegram refuse un bouton vers une adresse locale : sans PWA publique, rien n'est proposé.
"""
from __future__ import annotations

from urllib.parse import quote, urlencode, urlparse

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from app.config import FRONTEND_URL
from app.services import bilan_saison as svc_bilan_saison
from database.db import SessionLocal
from .noyau import log

_HOTES_LOCAUX = {"localhost", "127.0.0.1", "0.0.0.0", ""}


def _lien(contexte, bilan: dict) -> str:
    """Le lien profond de la PWA sur la carte, potager compris."""
    parametres = {"vue": "saison", "bilan": bilan["id"], "annee": str(bilan["annee"]),
                  "potager": str(contexte.potager_id)}
    return f"{FRONTEND_URL.rstrip('/')}/?{urlencode(parametres, quote_via=quote)}"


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
            nom = " · ".join(x for x in (b["culture"], b["parcelle"]) if x)
            boutons.append([InlineKeyboardButton(f"📊 Voir le bilan : {nom}", url=url)])
        if boutons:
            await message.reply_text("Culture terminée.", reply_markup=InlineKeyboardMarkup(boutons))
    except Exception:
        log.exception("[US-371] Proposition du bilan après la fin de culture impossible")
