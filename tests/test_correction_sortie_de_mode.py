"""Une correction ou une suppression en échec ne laisse pas le bot en mode /corriger (17/12/2026)."""
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import app.bot as bot_module


def _jouer(fonction, service: str, texte: str, user_data: dict):
    update = MagicMock()
    update.message.reply_text = AsyncMock()
    ctx = MagicMock()
    ctx.user_data = user_data
    with patch("app.bot.SessionLocal", MagicMock()), \
         patch("app.bot.current_context", MagicMock()), \
         patch(f"app.services.evenements.{service}", side_effect=ValueError("refus de test")):
        asyncio.run(fonction(update, ctx, texte))
    assert "refus de test" in update.message.reply_text.call_args.args[0]
    return ctx.user_data


def test_correction_refusee_quitte_le_mode():
    apres = _jouer(bot_module._corr_confirm, "corriger_evenement", "✅ Confirmer", {
        "mode": "corr_confirm", "corr_event_id": 1,
        "corr_pending": {"date": "2026-12-12"}, "corr_event_actuel": {"date": "2026-12-05"},
    })
    assert apres == {"mode": None}


def test_suppression_en_echec_quitte_le_mode():
    apres = _jouer(bot_module._corr_confirm_delete, "supprimer_evenement", "oui supprimer", {
        "mode": "corr_confirm_delete", "corr_event_id": 1,
    })
    assert apres == {"mode": None}
