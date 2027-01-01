"""Points d'entrée des messages libres : handle_voice et handle_text.

Module extrait de l'ancien bot.py monolithique (découpage 2026-09).
"""
import os
import re
import tempfile
from telegram import Update
from telegram.ext import ContextTypes
from database.db import SessionLocal
from utils.parcelles import create_parcelle
from llm import passerelle
from llm.passerelle import LLMIndisponibleError, MESSAGE_REPLI_IA
from utils.deplacer import extract_culture_deplacer as _extract_culture_deplacer
from app.services.context import current_context
from .noyau import log
from .etat import (
    _CULTURE_PENDING, _CULTURE_TIMEOUT, _GODET_GRAINES_PENDING, _QUANTITE_PENDING,
)
from .liaison import _delier_confirm, _verifier_liaison_ou_onboarding
from .godets import _godet_graines_reponse
from .notes import _note_category_selected, _note_details_received
from .commandes_carnet import phrase_de_carnet
from .interpretation import _INTERP_MODE_COMPLETION, _interp_completion_texte
from .questions import NAV_CORRIGER, NAV_SUPPRIMER, _ask_question
from .saisie import _parse_and_save
from .correction import (
    _corr_annuler_dernier,
    _corr_apply,
    _corr_confirm,
    _corr_confirm_delete,
    _corr_search,
    _corr_select,
    _corr_start,
)
from .deplacement import (
    _depl_confirm,
    _depl_parcelle_select,
    _depl_start,
    _depl_variete_select,
)
from . import lecteur  # [US-396]


async def _repondre_nombre_de_leves(update: Update, pending: dict, brut: str, reply) -> bool:
    """[US-212 / CA11] Réponse texte à « Combien de plants ont levé ? ». True si consommée.

    Un nombre entier, éventuellement entouré de quelques mots (« 40 », « 40 plants ») ; « rien »,
    « aucun » ou « zéro » valent 0. Une phrase plus longue est une nouvelle saisie : la question
    est abandonnée et l'appelant traite le message normalement."""
    import re
    from unidecode import unidecode

    user_id = update.effective_user.id
    mots = brut.split()
    if len(mots) > 4:
        _QUANTITE_PENDING.pop(user_id, None)
        return False
    nombre = re.search(r"(\d+)", brut)
    if nombre:
        valeur = int(nombre.group(1))
    elif any(m in ("rien", "aucun", "aucune", "zero") for m in unidecode(brut.lower()).split()):
        valeur = 0
    else:
        if len(mots) > 2:
            _QUANTITE_PENDING.pop(user_id, None)
            return False
        await reply("❌ Nombre de plants levés non reconnu. Précisez un nombre (ex: _40_, ou _0_ si rien n'a levé).",
                    parse_mode="Markdown")
        return True                       # la question reste posée

    _QUANTITE_PENDING.pop(user_id, None)
    items = pending["items"]
    # [US-212 / CA11] La question portait sur les graines restantes d'un lot déjà en partie
    # repiqué : le comptage enregistré est le total du lot, repiqués compris.
    repiques = int(items[0].get("_leves_deja_repiques") or 0)
    items[0]["quantite"] = valeur + repiques
    items[0]["unite"] = "plants"
    if repiques:
        items[0]["_leves_parmi_restantes"] = valeur
    log.info(f"[US-212 / CA11] Nombre de levés reçu: {valeur} (+{repiques} repiqués) — user_id={user_id}")
    await _parse_and_save(update, pending["texte"], pre_parsed_items=items, geste_file=pending.get("geste_file"))
    return True


async def _repondre_quantite_en_attente(update: Update, texte_raw: str) -> bool:
    """[US-021 / CA9, US-224] Traite la réponse à une question de quantité en attente.

    Retourne True si le message a été consommé (réponse, annulation, nombre à
    redemander), False s'il n'était PAS une réponse : question périmée
    (`_QUANTITE_TIMEOUT`) ou vraie nouvelle saisie (« récolté 2 kg de tomates »),
    que l'appelant traite alors normalement. Avant, la dictée suivante était avalée
    comme quantité (le « 2 » de « 2 kg de tomates » devenait un nombre de plants).

    Même chemin pour le texte et pour la voix (`handle_voice`).
    """
    import re
    import time as _t
    from .etat import _QUANTITE_TIMEOUT

    user_id = update.effective_user.id
    pending = _QUANTITE_PENDING.get(user_id)
    if pending is None:
        return False
    if _t.time() - pending.get("ts", 0) > _QUANTITE_TIMEOUT:
        _QUANTITE_PENDING.pop(user_id, None)
        log.info(f"[US-021 CA9] Question de quantité périmée — user_id={user_id}")
        return False

    items = pending["items"]
    geste_file = pending.get("geste_file")
    brut = (texte_raw or "").strip()
    async def reply(*args, **kwargs):
        return await update.message.reply_text(*args, **kwargs)

    if brut.lower().rstrip(" .!") in ("annuler", "abandonner", "stop"):
        _QUANTITE_PENDING.pop(user_id, None)
        await reply(
            "👌 Le geste reste dans votre file — reprenez-le avec /gestes."
            if geste_file else "❌ Saisie annulée."
        )
        return True

    # [US-212 / CA11] Le nombre de levés d'un lot : zéro est un vrai comptage (« rien n'a encore
    # levé »), à la différence d'une quantité de plants. Le geste reprend `_parse_and_save`,
    # qui pose ensuite « la levée est-elle terminée ? ».
    if pending.get("levee"):
        return await _repondre_nombre_de_leves(update, pending, brut, reply)

    # Un nombre, éventuellement entouré de quelques mots (« 30 plants », « environ 20 ») :
    # une phrase plus longue est une nouvelle saisie, pas une réponse.
    mots = brut.split()
    nombre = re.search(r"(\d+(?:[.,]\d+)?)", brut)
    if len(mots) > 4:
        _QUANTITE_PENDING.pop(user_id, None)
        return False
    est_pepiniere = bool(pending.get("godet_plants")) or items[0].get("action") == "mise_en_godet"
    if not nombre or (est_pepiniere and float(nombre.group(1).replace(",", ".")) <= 0):
        if len(mots) > 2:
            _QUANTITE_PENDING.pop(user_id, None)
            return False
        await reply(
            "❌ Nombre de plants non reconnu. Précisez un nombre (ex: _30_)."
            if est_pepiniere else
            "❌ Quantité non reconnue. Précisez un nombre (ex: _2 kg_, _15 plants_)",
            parse_mode="Markdown",
        )
        return True                       # la question reste posée

    _QUANTITE_PENDING.pop(user_id, None)
    valeur = nombre.group(1).replace(",", ".")
    if est_pepiniere:
        n = int(float(valeur))
        if items[0].get("action") == "mise_en_godet":
            items[0]["nb_plants_godets"] = n
        else:
            items[0]["quantite"] = n
            items[0]["unite"] = "plants"
        log.info(f"[US-224] Nombre de plants reçu: {n} — user_id={user_id}")
    else:
        items[0]["quantite"] = valeur
        reste = brut[nombre.end():].strip()
        unite = reste.split()[0] if reste else ""
        if unite:
            items[0]["unite"] = unite
        log.info(f"[US-021 CA9] Quantité détectée: {valeur} {unite} — user_id={user_id}")

    # [INC-003] `geste_file` reprend ici la valeur mise de côté par la question —
    # sans quoi le geste de la file est enregistré sans jamais être retiré.
    await _parse_and_save(update, pending["texte"], pre_parsed_items=items, geste_file=geste_file)
    return True


async def handle_voice(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Message vocal → transcription → même chemin que le texte."""
    # [US-045 / CA6, CA7] Priorité 0 — aucun appel Groq (Whisper) tant que le
    # chat n'est pas lié à un compte. Pas de code déductible d'un vocal : on
    # ne tente jamais la transcription pour un chat non lié.
    if not await _verifier_liaison_ou_onboarding(update, ctx):
        return

    msg = await update.message.reply_text("🎤 *Transcription en cours...*", parse_mode="Markdown")

    # ── 1. Télécharger le fichier audio ────────────────────────────────────────
    voice_file = await update.message.voice.get_file()

    with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as tmp:
        tmp_path = tmp.name
        await voice_file.download_to_drive(tmp_path)

    # ── 2. Transcrire via la passerelle LLM [US-092 / CA4] ─────────────────────
    try:
        texte = passerelle.transcrire(
            ctx=current_context(),
            chemin_fichier=tmp_path,
            nom_fichier="message.ogg",
        ).texte
        os.unlink(tmp_path)
    except LLMIndisponibleError:
        # [CA9] Pas de repli utile pour un vocal : sans transcription il n'y a
        # rien à enregistrer. Message explicite, et invitation à passer au
        # clavier — le reste du bot (déterministe) fonctionne toujours.
        os.unlink(tmp_path)
        # [US-396 / CA15] Un geste tapé serait lu par le même modèle : ne rien promettre.
        await msg.edit_text(f"⏳ {MESSAGE_REPLI_IA} : rien n'est noté. Réessayez dans un instant.")
        return
    except Exception as e:
        os.unlink(tmp_path)
        await msg.edit_text(f"❌ Erreur transcription : {e}")
        return

    if not texte:
        await msg.edit_text("❌ Je n'ai pas compris. Réessayez en parlant plus distinctement.")
        return

    log.info(f"🎤 TRANSCRIPTION  : {texte}")

    # [US-396 / CA2] Le vocal transcrit suit exactement le chemin du texte.
    await _lecture_unique(update, ctx, texte, msg=msg, vocal=True)


async def _repondre_culture_en_attente(update: Update, texte_raw: str) -> bool:
    """[US-201 / I3] Culture en attente (geste « ajouter une culture » de la Vue plan) ? La réponse EST la culture :
    elle rejoint le texte du geste, pour que la garde anti-hallucination (US-011 bis) la retrouve dans sa source.
    True si le message a été consommé."""
    import time as _t

    user_id = update.effective_user.id
    pending = _CULTURE_PENDING.pop(user_id, None)
    if pending is None or _t.time() - pending.get("ts", 0) > _CULTURE_TIMEOUT:
        return False
    if texte_raw.strip().lower().rstrip(" .!") in ("annuler", "abandonner", "stop"):
        await update.message.reply_text("👌 Le geste reste dans votre file — reprenez-le avec /gestes.")
        return True
    culture = texte_raw.strip()
    items = pending["items"]
    items[0]["culture"] = culture
    log.info(f"[US-201] Culture reçue: {culture!r} — user_id={user_id}")
    await _parse_and_save(
        update, f"{pending['texte']} {culture}", pre_parsed_items=items, geste_file=pending.get("geste_file"),
    )
    return True


async def _repondre_parcelle_en_attente(update: Update, ctx: ContextTypes.DEFAULT_TYPE, texte: str) -> None:
    """[US_Plan_occupation_parcelles / CA12, CA13] La réponse à « créer cette parcelle ? » posée par /parcelle."""
    pending = ctx.user_data.get('parcelle_pending', {})
    ctx.user_data.pop('parcelle_pending', None)
    ctx.user_data['mode'] = None
    if texte.strip().lower() not in {"oui", "o", "yes", "y"}:
        await update.message.reply_text("↩️ Création annulée.", parse_mode="Markdown")
        return
    nom = pending.get("nom", "")
    if not nom:
        return
    try:
        db = SessionLocal()
        try:
            new_p = create_parcelle(
                db, nom,
                exposition=pending.get("exposition"),
                superficie_m2=pending.get("superficie_m2"),
                potager_id=current_context().potager_id,
            )
            log.info(f"[US_Plan_occupation_parcelles] Parcelle confirmée : {new_p.nom!r}")
            details = []
            if new_p.exposition:
                details.append(f"exposition {new_p.exposition}")
            if new_p.superficie_m2 is not None:
                details.append(f"{new_p.superficie_m2} m²")
            detail_str = f" ({', '.join(details)})" if details else ""
            await update.message.reply_text(
                f"✅ Parcelle *{new_p.nom.upper()}* créée{detail_str}.",
                parse_mode="Markdown",
            )
        finally:
            db.close()
    except ValueError as e:
        await update.message.reply_text(f"❌ {e}", parse_mode="Markdown")


#: Les modes armés par une commande ou un bouton : le message est la réponse qu'ils attendent.
_MODES_CORR = {'corr_search', 'corr_select', 'corr_apply', 'corr_confirm', 'corr_confirm_delete'}


async def _attente_d_un_bouton(update: Update, ctx: ContextTypes.DEFAULT_TYPE, texte_raw: str) -> bool:
    """[US-396 / CA3] Une question posée par une commande ou un bouton attend sa réponse : elle la reçoit comme avant.

    Aucune phrase libre n'est lue ici : sans question en cours, et hors libellé exact d'un bouton à emoji, rend False.
    """
    user_id = update.effective_user.id
    texte = texte_raw.lower()
    if user_id in _GODET_GRAINES_PENDING:
        await _godet_graines_reponse(update, texte_raw, ctx)
        return True
    if await _repondre_culture_en_attente(update, texte_raw):
        return True
    if user_id in _QUANTITE_PENDING and await _repondre_quantite_en_attente(update, texte_raw):
        return True
    if await phrase_de_carnet(update, ctx, texte_raw):
        return True

    mode = ctx.user_data.get('mode')
    if mode in _MODES_CORR:
        suite = {'corr_search': _corr_search, 'corr_select': _corr_select, 'corr_apply': _corr_apply,
                 'corr_confirm': _corr_confirm, 'corr_confirm_delete': _corr_confirm_delete}[mode]
        await suite(update, ctx, texte_raw)
    elif mode == 'depl_culture_ask':
        ctx.user_data.pop('mode', None)
        await _depl_start(update, ctx, _extract_culture_deplacer(texte_raw) or texte.strip())
    elif mode == 'depl_variete_select':
        await _depl_variete_select(update, ctx, texte_raw)
    elif mode == 'depl_parcelle_select':
        await _depl_parcelle_select(update, ctx, texte_raw)
    elif mode == 'depl_confirm':
        await _depl_confirm(update, ctx, texte_raw)
    elif mode == 'note_category':
        await _note_category_selected(update, ctx, texte_raw)
    elif mode == 'note_details':
        await _note_details_received(update, ctx, texte_raw)
    elif mode == _INTERP_MODE_COMPLETION:
        await _interp_completion_texte(update, ctx, texte_raw)
    elif mode == 'ask':
        ctx.user_data['mode'] = None
        await _ask_question(update, texte_raw)
    elif mode == 'parcelle_confirm':
        await _repondre_parcelle_en_attente(update, ctx, texte)
    # Le clavier permanent n'existe plus (US-171) : seul un libellé à emoji est encore un bouton. Un mot nu
    # (« annuler », « bilan ») est une phrase, et va au moteur (CA1).
    elif texte[:1] and not texte[:1].isalnum() and texte in NAV_SUPPRIMER:
        await _corr_annuler_dernier(update, ctx)
    elif texte[:1] and not texte[:1].isalnum() and texte in NAV_CORRIGER:
        await _corr_start(update, ctx)
    else:
        return False
    return True


async def _lecture_unique(update: Update, ctx: ContextTypes.DEFAULT_TYPE, texte_raw: str, msg=None,
                          vocal: bool = False) -> None:
    """[US-396 / CA1, CA2, CA5] Le seul chemin d'un message libre, écrit ou dicté."""
    if await _attente_d_un_bouton(update, ctx, texte_raw):
        if msg is not None:
            await msg.delete()
        return
    await lecteur.recevoir(update, ctx, texte_raw, msg=msg, vocal=vocal)


async def handle_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Message texte → réponse à une question en cours, sinon lecture par le moteur court."""
    texte_raw = update.message.text.strip()

    # [US-050 / CA5] Confirmation de dissociation : interceptée AVANT le garde de
    # liaison standard, qui exige un potager actif (_resoudre_et_armer_contexte) —
    # la dissociation doit rester utilisable même sans aucun potager.
    if ctx.user_data.get('mode') == 'delier_confirm':
        await _delier_confirm(update, ctx, texte_raw)
        return

    # [US-045 / CA6, CA7] Priorité 0 — avant tout log ou appel au modèle. Un texte
    # brut ressemblant à un code de liaison est tenté ici (CA2).
    if not await _verifier_liaison_ou_onboarding(update, ctx, texte_raw):
        return

    log.info(f"💬 MESSAGE TEXTE  : {texte_raw}")
    await _lecture_unique(update, ctx, texte_raw)
