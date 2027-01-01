"""Récapitulatif, confirmation et écriture des événements (_do_save_items).

Module extrait de l'ancien bot.py monolithique (découpage 2026-09).
"""
import time
from typing import Optional

from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from database.db import SessionLocal
from utils.actions import normalize_action
from utils.parcelles import resolve_parcelle
from llm.passerelle import LLMIndisponibleError, MESSAGE_REPLI_IA
from utils.tts import send_voice_reply
from app.services.context import current_context
from app.services import evenements as svc_evenements
from app.services import parcelles as svc_parcelles
from app.services import avertissements_plantation as svc_avertissements  # noqa: F401 — exposé par la façade (tests US-167)
from app.services import gestes as svc_gestes
from app.services import contexte_semis as svc_contexte_semis
from app.services import rattachement_culture as svc_rattachement  # [US-364]
from app.services.permissions import require_role, PermissionInsuffisanteError
from datetime import date
from .noyau import (
    AFTER_RECORD_KEYBOARD,
    MENU_KEYBOARD,
    _md,
    log,
)
from .etat import _ACTION_PENDING, _ACTION_TIMEOUT, _QUANTITE_PENDING
from .normalisation import _normalize_items, _parser_items
from .commandes_rappels import proposer_rappel
from .bilan import proposer_bilan  # [US-371]
from .derniere_recolte import proposer_derniere  # [US-402]


# ── PARSING MULTI-LIGNES ─────────────────────────────────────────────────────────
async def _parse_multi(update, lignes: list, msg=None):
    """Traite chaque ligne séparément → chaque événement a son propre texte_original et sa propre date."""
    # [US-047 CA1, CA4] Garde de rôle AVANT tout appel de parsing LLM (parse_commande
    # par ligne ci-dessous).
    try:
        require_role(current_context(), "editor", "enregistrer d'action")
    except PermissionInsuffisanteError as e:
        txt = f"⛔ {e}"
        if msg: await msg.edit_text(txt)
        else:   await update.message.reply_text(txt)
        return

    log.info(f"📋 MULTI-LIGNES    : {len(lignes)} phrases à traiter séparément")
    total_saved = []
    avertissements: list[str] = []  # [US-167]
    refus: list[str] = []  # [US-320 / E10] dits au jardinier, jamais avalés

    for i, ligne in enumerate(lignes, 1):
        log.info(f"  [{i}/{len(lignes)}] Traitement : {ligne}")
        try:
            items = _parser_items(ligne)
            items = _normalize_items(items, ligne)
            from utils.validation import strip_culture_hallucinee
            for j, item in enumerate(items):
                culture_avant = item.get("culture")
                items[j] = strip_culture_hallucinee(item, ligne)
                if culture_avant and items[j].get("culture") is None:
                    log.warning(f"  [{i}] ⚠️ CULTURE HALLUCINÉE : '{culture_avant}' absente du texte → retirée | ligne={ligne!r}")
        except LLMIndisponibleError:
            # [US-092 / CA9] Inutile de tenter les lignes suivantes : le
            # fournisseur est saturé, chacune consommerait une nouvelle
            # tentative pour le même échec. On arrête et on le dit.
            log.warning(f"  [{i}] ⏳ IA indisponible → arrêt du traitement multi-lignes")
            txt = (
                f"⏳ {MESSAGE_REPLI_IA}.\n\n"
                f"{len(total_saved)} action(s) enregistrée(s) avant l'interruption — "
                "redis les suivantes dans quelques minutes."
            )
            if msg: await msg.edit_text(txt)
            else:   await update.message.reply_text(txt)
            return
        except Exception as e:
            log.error(f"  [{i}] Erreur parsing : {e}")
            continue

        first = items[0] if items else {}
        if not (first.get("action") or first.get("culture") or first.get("quantite")):
            log.warning(f"  [{i}] JSON sans action ni culture — ignoré : {ligne}")
            continue

        db = SessionLocal()
        try:
            # [US-167] Évalué AVANT l'écriture ci-dessous, sur l'historique de
            # cette ligne — sinon l'événement qu'on est en train de créer se
            # compterait comme son propre antécédent de rotation.
            avertissements.extend(_evaluer_avertissements_avant_ecriture(db, current_context(), items))

            for parsed in items:
                nom = parsed.get("parcelle")
                ecart = svc_evenements.ecart_de_recolte(   # [US-402 / CA8]
                    db, current_context(), parsed,
                    resolve_parcelle(db, nom, potager_id=current_context().potager_id) if nom else None)
                for mesure in svc_gestes.mesures(parsed):   # [US-402 / CA7]
                    event = svc_evenements.creer_evenement_ligne(db, current_context(), mesure, ligne)
                    log.info(f"  💾 DB SAVE : id={event.id} | action={event.type_action} | culture={event.culture} | parcelle_id={event.parcelle_id} | date={event.date}")
                total_saved.append((parsed, event.id))
                if ecart:
                    avertissements.append(ecart)
                fin = svc_evenements.annonce_fin_de_recolte(db, current_context(), event)   # [US-402]
                if fin:
                    avertissements.append(fin)
        except svc_evenements.CultureTermineeError as e:
            db.rollback()
            log.warning(f"  [{i}] Récolte après fin de culture : {e}")
            refus.append(f"❌ {e}")
        except Exception as e:
            db.rollback()
            log.error(f"  [{i}] Erreur DB : {e}")
        finally:
            db.close()

    # Récapitulatif global
    if not total_saved:
        txt = "\n\n".join(refus) or "❌ Aucune action reconnue."
        if msg: await msg.edit_text(txt)
        elif refus: await update.message.reply_text(txt)
        return

    lines_out = [f"✅ *{len(total_saved)} action(s) enregistrée(s)*\n"]
    for parsed, eid in total_saved:
        cult  = parsed.get("culture") or "—"
        act   = parsed.get("action")  or "?"
        d     = parsed.get("date")    or "aujourd'hui"
        lines_out.append(f"• #{eid} *{act}* — {cult} _{d}_")

    recap = "\n".join(lines_out)
    if msg:   await msg.edit_text(recap, parse_mode="Markdown")
    else:     await update.message.reply_text(recap, parse_mode="Markdown")

    if refus:
        await update.message.reply_text("\n\n".join(refus))

    # [US-167 / CA1-CA3] Avertissement de rotation/association (calculé plus
    # haut, avant l'écriture) — après la confirmation d'enregistrement
    # ci-dessus, jamais à sa place.
    if avertissements:
        await update.message.reply_text("\n".join(avertissements))

    await update.message.reply_text(
        "_Que voulez-vous faire ensuite ?_",
        parse_mode="Markdown",
        reply_markup=AFTER_RECORD_KEYBOARD
    )
    refreshed = SessionLocal()
    try:
        nb = svc_evenements.compter_evenements(refreshed, current_context())
        # pas de reply ici, juste log
        log.info(f"📦 TOTAL BASE     : {nb} événements")
    finally:
        refreshed.close()


    # [US-037] La condition de "localisation" d'une culture (_cond_localisation_culture)
    # vit désormais dans app/services/evenements.py, seul module qui construit encore
    # des requêtes sur Evenement/Parcelle pour cette logique.


def _get_parcelles_avec_culture(db, culture: str, variete: str | None, recoltable_le=None) -> list:
    """Retourne les parcelles distinctes où cette culture a été plantée ou semée en pleine terre.
    [US-320 / E10] `recoltable_le` : sans celles où la culture est terminée ce jour-là."""
    return svc_parcelles.parcelles_avec_culture(db, current_context(), culture, variete, recoltable_le)


def quantite_manquante(item: dict, texte: str) -> bool:
    """[US-021 / CA9 ; US-402] La règle du service, sur sa propre session."""
    if item.get("quantite"):
        return False
    db = SessionLocal()
    try:
        return svc_evenements.quantite_a_demander(db, current_context(), item, texte)
    finally:
        db.close()


def lieu_de_semis_inconnu(item: dict, texte: str) -> bool:
    """[US-402 / CA20] Un semis dont ni la parcelle ni la filière ne sont dites."""
    return (normalize_action(item.get("action")) == svc_contexte_semis.ACTION_SEMIS and not item.get("parcelle")
            and svc_contexte_semis.contexte_depuis_saisie(item, texte) is None)


def _ligne_contexte_semis(p: dict) -> "str | None":
    """[US-069 / CA2, CA3] Ligne « Filière » du récapitulatif d'un semis : le
    contexte dit, ou celui qui est PROPOSÉ (et pourquoi), ou « non précisée »."""
    if normalize_action(p.get("action")) != svc_contexte_semis.ACTION_SEMIS:
        return None
    if p.get("contexte_semis"):
        return f"🧭 Filière : *{svc_contexte_semis.libelle_contexte(p['contexte_semis'])}*"
    if p.get("_contexte_propose"):
        motif = p.get("_contexte_motif")
        suffixe = f" _(proposée : {_md(motif)})_" if motif else " _(proposée)_"
        return f"🧭 Filière : *{svc_contexte_semis.libelle_contexte(p['_contexte_propose'])}*{suffixe}"
    return "🧭 Filière : _non précisée_"


def _preparer_contexte_semis(items: list[dict], texte: str) -> None:
    """[US-069 / CA2, CA3] Contexte des semis d'une saisie, AVANT confirmation.

    - dit dans la phrase (ou lu par la grammaire) → retenu tel quel ;
    - sinon, pour une saisie d'UN seul geste, une proposition est calculée
      (`_contexte_propose`), que le bouton « Confirmer » adopte en un geste ;
    - sinon rien : le semis s'enregistrera sans contexte.
    Aucune question n'est posée ici — pas d'interrogatoire sur une dictée
    multi-gestes (point de vigilance de l'US), et une proposition impossible ne
    bloque rien (CA9). Rejouable : ne touche jamais un contexte déjà tranché.
    """
    semis = [i for i in items if normalize_action(i.get("action")) == svc_contexte_semis.ACTION_SEMIS]
    if not semis:
        return
    dit = svc_contexte_semis.detecter_contexte(texte)
    db = SessionLocal()
    try:
        for item in semis:
            if item.get("contexte_semis"):
                item.pop("_contexte_propose", None)
                item.pop("_contexte_motif", None)
                continue
            if dit:
                item["contexte_semis"] = dit
                item.pop("_contexte_propose", None)
                item.pop("_contexte_motif", None)
                continue
            item.pop("contexte_semis", None)
            proposition = None
            if len(items) == 1:
                parcelle = (
                    resolve_parcelle(db, item["parcelle"], potager_id=current_context().potager_id)
                    if item.get("parcelle") else None
                )
                proposition = svc_contexte_semis.proposer_contexte(
                    db, item.get("culture"), current_context().potager_id, parcelle,
                    variete=item.get("variete"),
                )
            if proposition is None:
                item.pop("_contexte_propose", None)
                item.pop("_contexte_motif", None)
            else:
                item["_contexte_propose"] = proposition.contexte
                item["_contexte_motif"] = proposition.motif
                log.info("[US-069 / CA3] Contexte proposé : %s (%s)", proposition.contexte, proposition.motif)
    finally:
        db.close()


def _boutons_confirmation(items: list[dict], geste_file: Optional[dict] = None) -> InlineKeyboardMarkup:
    """[US-021] Confirmer / Annuler — et [US-069 / CA3] pour un semis unique sans
    contexte dit, une seconde rangée qui corrige la proposition ET enregistre,
    dans le même geste. « Confirmer » adopte la proposition affichée.

    [US-224 / CA7] Un geste venu de la file offre TROIS issues nommées sans
    ambiguïté — *Confirmer* (enregistre et retire de la file), *Plus tard*
    (repose le geste dans la file, et le dit), *Abandonner ce geste* (le retire
    définitivement, et le dit). Le libellé « Annuler » disparaît de ce flux : il
    ne permettait pas de distinguer « j'annule la confirmation » de « j'annule
    le geste », et c'est cette confusion qui faisait perdre des gestes préparés.
    """
    if geste_file:
        rangees = [
            [InlineKeyboardButton("✅ Confirmer", callback_data="action_confirm")],
        ]
        # [US-224 / CA25] Un geste confirmé trois jours après son dépôt porte la
        # date de son DÉPÔT : c'est le jour où le jardinier était au potager. Le
        # récapitulatif l'affiche (ligne « 📅 Date ») et permet de la corriger —
        # d'un bouton, parce qu'un geste rattrapé de la veille se corrige d'un
        # doigt, pas en redictant la phrase. Le bouton n'apparaît que s'il
        # change quelque chose.
        if len(items) == 1 and items[0].get("date") != date.today().isoformat():
            rangees.append([InlineKeyboardButton(
                "📅 Plutôt aujourd'hui", callback_data="action_dater_aujourdhui",
            )])
        rangees.append([
            InlineKeyboardButton("⏳ Plus tard", callback_data="action_plus_tard"),
            InlineKeyboardButton("🗑 Abandonner ce geste", callback_data="action_abandonner"),
        ])
    else:
        rangees = [[
            InlineKeyboardButton("✅ Confirmer", callback_data="action_confirm"),
            InlineKeyboardButton("❌ Annuler",   callback_data="action_cancel"),
        ]]
    if len(items) == 1:
        item = items[0]
        if (
            normalize_action(item.get("action")) == svc_contexte_semis.ACTION_SEMIS
            and not item.get("contexte_semis")
        ):
            propose = item.get("_contexte_propose")
            if propose == svc_contexte_semis.CONTEXTE_PEPINIERE:
                rangees.append([
                    InlineKeyboardButton("🌿 Plutôt en pleine terre", callback_data="action_contexte:pleine_terre"),
                    InlineKeyboardButton("❔ Sans préciser", callback_data="action_contexte:aucun"),
                ])
            elif propose == svc_contexte_semis.CONTEXTE_PLEINE_TERRE:
                rangees.append([
                    InlineKeyboardButton("🪴 Plutôt en pépinière", callback_data="action_contexte:pepiniere"),
                    InlineKeyboardButton("❔ Sans préciser", callback_data="action_contexte:aucun"),
                ])
            else:
                rangees.append([
                    InlineKeyboardButton("🪴 En pépinière", callback_data="action_contexte:pepiniere"),
                    InlineKeyboardButton("🌿 En pleine terre", callback_data="action_contexte:pleine_terre"),
                ])
    return InlineKeyboardMarkup(rangees)


_NOMS_FEMININS_PEPINIERE = ("serre", "pepiniere", "planche", "parcelle", "veranda", "terrasse")
_NOMS_MASCULINS_PEPINIERE = ("chassis", "tunnel", "carre", "abri", "balcon", "garage")


def _preposer(nom: str) -> tuple[str, str]:
    """[US-211] (« de la serre », « à la serre ») — (« du châssis », « au châssis ») —
    selon le genre du premier mot du nom ; (« de X », « vers X ») quand il est inconnu.
    Jamais de supposition sur un nom que la grammaire ne reconnaît pas."""
    from unidecode import unidecode
    bas = nom.strip().lower()
    premier = unidecode(bas).split(" ")[0] if bas else ""
    if premier in _NOMS_FEMININS_PEPINIERE:
        return f"de la {bas}", f"à la {bas}"
    if premier in _NOMS_MASCULINS_PEPINIERE:
        return f"du {bas}", f"au {bas}"
    return f"de {bas}", f"vers {bas}"


def _phrase_deplacement(p: dict) -> str:
    """[US-211 / CA5] « déplacement du lot 119 (poireau) de la serre au châssis froid ».

    Le lot cité par son numéro, sa culture entre parenthèses, l'origine si elle est
    connue puis la destination.

    [US-241 / CA6] Un déplacement chiffré se lit « déplacement de 6 godets du lot 21
    (poivron) · serre chaude → châssis froid ». [CA13] Une origine jamais renseignée est
    dite « emplacement non renseigné », jamais devinée."""
    lot = f"du lot {p['_lot_numero']}" if p.get("_lot_numero") else "du lot"
    culture = p.get("culture") or ""
    if culture and p.get("variete"):
        culture = f"{culture} {p['variete']}"
    nom = f"{lot} ({culture})" if culture else lot
    origine = p.get("_emplacement_origine")
    inconnue = "emplacement non renseigné"
    if p.get("quantite"):
        n = int(p["quantite"])
        de = (origine or inconnue).lower() if (origine or p.get("_origine_non_renseignee")) else None
        vers = (p.get("parcelle") or "?").lower()
        trajet = f" · {de} → {vers}" if de else f" → {vers}"
        return f"déplacement de {n} godet{'s' if n > 1 else ''} {nom}{trajet}"
    morceaux = [f"déplacement {nom}"]
    if origine:
        morceaux.append(_preposer(origine)[0])
    elif p.get("_origine_non_renseignee"):
        morceaux[0] += f", {inconnue},"
    if p.get("parcelle"):
        morceaux.append(_preposer(p["parcelle"])[1])
    return " ".join(morceaux)


def _phrase_cloture(p: dict) -> str:
    """[US-216] « clôture du lot 128 (chou) — 12 godets et 36 graines soldés ».

    Ce que la clôture solde est dit AVANT la confirmation : elle est définitive, le
    jardinier doit savoir ce qu'il clôt. Les nombres viennent du lot (jamais devinés) ;
    sans nombre connu, la phrase ne les invente pas."""
    lot = f"du lot {p['_lot_numero']}" if p.get("_lot_numero") else "du lot"
    culture = p.get("culture") or ""
    if culture and p.get("variete"):
        culture = f"{culture} {p['variete']}"
    nom = f"{lot} ({culture})" if culture else lot
    reste = p.get("_lot_cloture") or {}
    godets = int(reste.get("godets", p.get("quantite")) or 0)
    graines = int(reste.get("graines", p.get("nb_graines_semees")) or 0)
    morceaux = []
    if godets:
        morceaux.append(f"{godets} godet{'s' if godets > 1 else ''}")
    if graines:
        morceaux.append(f"{graines} graine{'s' if graines > 1 else ''}")
    if not morceaux:
        return f"clôture {nom}"
    pluriel = len(morceaux) > 1 or godets > 1 or graines > 1
    return f"clôture {nom} — {' et '.join(morceaux)} soldé{'s' if pluriel else ''}"


def _phrase_levee(p: dict) -> str:
    """[US-212 / CA5] « levée du lot 128 (chou frisé) : 40 plants » — une phrase, comme le
    jardinier la dicterait. Une levée déclarée terminée le dit."""
    lot = f"du lot {p['_lot_numero']}" if p.get("_lot_numero") else "du lot"
    culture = p.get("culture") or ""
    if culture and p.get("variete"):
        culture = f"{culture} {p['variete']}"
    nom = f"{lot} ({culture})" if culture else lot
    debut = "levée terminée" if p.get("levee_terminee") else "levée"
    nb = p.get("quantite")
    if nb is None:
        return f"{debut} {nom}"
    nb = int(float(nb))
    return f"{debut} {nom} : {nb} plant{'s' if nb > 1 else ''}"


def _lignes_levee_recap(p: dict) -> list[str]:
    """[US-212 / CA3, CA6, CA7] Ce que le récapitulatif d'une levée ajoute à sa phrase : le
    taux (et la moyenne de la culture quand elle existe), ce qu'une levée terminée solde,
    et les incohérences — signalées, jamais corrigées en silence."""
    from app.services.lots_pepiniere import phrase_taux_levee

    lignes: list[str] = []
    lot = p.get("_lot_levee") or {}
    if p.get("_leves_deja_repiques"):
        # [US-212 / CA11] D'où vient le total : les repiqués, plus la réponse du jardinier.
        rep, dits = int(p["_leves_deja_repiques"]), int(p.get("_leves_parmi_restantes") or 0)
        lignes.append(
            f"\U0001F331 Dont {rep} déjà repiqué{'s' if rep > 1 else ''} en godet "
            f"et {dits} levé{'s' if dits > 1 else ''} parmi les graines restantes."
        )
    taux = phrase_taux_levee(lot.get("taux"), lot.get("moyenne"), lot.get("culture"))
    if taux:
        lignes.append(f"\U0001F4C8 Taux de levée : *{taux}*")
    if p.get("levee_terminee"):
        graines = int(lot.get("graines_semees") or 0)
        leves = int(float(p.get("quantite") or 0))
        soldees = max(0, graines - leves)
        suite = (
            f" : {soldees} graine{'s' if soldees > 1 else ''} non levée{'s' if soldees > 1 else ''} "
            f"{'seront soldées' if soldees > 1 else 'sera soldée'}"
            if soldees else ""
        )
        lignes.append(f"\u2705 La levée est déclarée terminée{suite}.")
    lignes.extend(p.get("_alertes_levee") or [])
    return lignes


def _build_action_summary(items: list[dict]) -> str:
    """Construit le résumé lisible d'une ou plusieurs actions avant confirmation."""
    if len(items) == 1 and normalize_action(items[0].get("action")) == "levee":
        # [US-212 / CA5] Une levée se lit en une phrase, puis son taux et ses alertes.
        p = items[0]
        lines = ["\U0001F4DD *Je vais enregistrer :*\n", f"\U0001F331 *{_phrase_levee(p)}*"]
        if p.get("date"):
            lines.append(f"\U0001F4C5 Date : *{p['date']}*")
        lines.extend(_lignes_levee_recap(p))
        if p.get("_alerte_lot"):
            lines.append(f"\n{p['_alerte_lot']}")
        lines.append("\nC'est correct ?")
        return "\n".join(lines)
    if len(items) == 1 and normalize_action(items[0].get("action")) == "deplacement":
        # [US-211 / CA5] Un déplacement se lit en une phrase : le lot, d'où, vers où.
        p = items[0]
        lines = ["📝 *Je vais enregistrer :*\n", f"🚚 *{_phrase_deplacement(p)}*"]
        if p.get("date"):
            lines.append(f"📅 Date : *{p['date']}*")
        if p.get("_alerte_lot"):
            lines.append(f"\n{p['_alerte_lot']}")
        lines.append("\nC'est correct ?")
        return "\n".join(lines)
    if len(items) == 1 and normalize_action(items[0].get("action")) == "cloture_lot":
        # [US-216] Une clôture se lit en une phrase, et dit qu'elle est définitive.
        p = items[0]
        lines = ["\U0001F4DD *Je vais enregistrer :*\n", f"\U0001F512 *{_phrase_cloture(p)}*"]
        if p.get("date"):
            lines.append(f"\U0001F4C5 Date : *{p['date']}*")
        lines.append("\u26A0\uFE0F Le lot est soldé définitivement : plus rien n'y sera à faire.")
        if p.get("_alerte_lot"):
            lines.append(f"\n{p['_alerte_lot']}")
        lines.append("\nC'est correct ?")
        return "\n".join(lines)
    if len(items) == 1:
        p = items[0]
        lines = ["📝 *Je vais enregistrer :*\n"]
        action = p.get("action") or "action"
        lines.append(f"🌱 Action : *{action}*")
        if p.get("culture"):   lines.append(f"🥬 Culture : *{p['culture']}*")
        if p.get("variete"):   lines.append(f"🏷 Variété : *{p['variete']}*")
        if p.get("quantite") is not None:
            qte   = p["quantite"]
            unite = p.get("unite") or ""
            rang  = p.get("rang")
            if rang:
                lines.append(f"⚖️ Quantité : *{int(qte)} {unite}/rang × {rang} rangs*")
            else:
                lines.append(f"⚖️ Quantité : *{svc_gestes.texte_quantite(p)}*".strip())
        elif normalize_action(action) == svc_contexte_semis.ACTION_SEMIS:
            lines.append("⚖️ Quantité : _non précisée_")   # [US-402 / CA20]
        elif normalize_action(action) in ("perte_godet", "vendu", "plantation"):
            # [US-224] Jamais un récapitulatif muet sur un nombre de plants absent :
            # le stock ne bougerait pas, et le jardinier doit le voir avant de confirmer.
            lines.append("⚠️ Quantité : *non précisée* — le stock ne sera pas mis à jour")
        if p.get("parcelle"):
            lines.append(f"📍 Parcelle : *{p['parcelle']}*")
        elif p.get("_parcelle_demandee") is not True:
            lines.append("📍 Parcelle : ❓ non détectée")
        if p.get("date"):      lines.append(f"📅 Date : *{p['date']}*")
        if p.get("_lot_numero"): lines.append(f"🔖 Lot : *n° {p['_lot_numero']}*")   # [US-209 / CA8]
        ligne_contexte = _ligne_contexte_semis(p)
        if ligne_contexte:     lines.append(ligne_contexte)
        if p.get("commentaire"): lines.append(f"📝 Note : *{p['commentaire']}*")
        if p.get("_alerte_lot"):   # [US-209 / CA6]
            lines.append(f"\n{p['_alerte_lot']}")
        if p.get("_alerte_emplacement"):   # [US-210 / CA2]
            lines.append(f"\n{p['_alerte_emplacement']}")
        if p.get("_avertissement_coherence"):
            lines.append(f"\n{p['_avertissement_coherence']}")
        lines.append("\nC'est correct ?")
        return "\n".join(lines)
    else:
        lines = [f"📝 *Je vais enregistrer {len(items)} actions :*\n"]
        avertissements = []
        for i, p in enumerate(items, 1):
            action  = p.get("action") or "action"
            culture = p.get("culture") or "?"
            qte_str = f" — {svc_gestes.texte_quantite(p)}" if p.get("quantite") is not None else ""
            lines.append(f"{i}. *{action}* {culture}{qte_str}")
            if p.get("_lot_numero"):   # [US-209 / CA8]
                lines[-1] += f" (lot n° {p['_lot_numero']})"
            if p.get("_alerte_lot"):   # [US-209 / CA6]
                avertissements.append(f"{i}. {p['_alerte_lot']}")
            if p.get("_alerte_emplacement"):   # [US-210 / CA2]
                avertissements.append(f"{i}. {p['_alerte_emplacement']}")
            if p.get("_avertissement_coherence"):
                avertissements.append(f"{i}. {p['_avertissement_coherence']}")
        if avertissements:
            lines.append("")
            lines.extend(avertissements)
        lines.append("\nC'est correct ?")
        return "\n".join(lines)


def _evaluer_avertissements_avant_ecriture(db, tenant_ctx, items: list[dict]) -> list[str]:
    """[US-167 / CA1, CA10] Avertissements de rotation/association pour les
    items plantation/semis d'un lot — évalués AVANT toute écriture, sur
    l'historique tel qu'il était avant cette sauvegarde. Appeler ceci APRÈS
    avoir écrit les événements ferait apparaître l'événement tout juste créé
    comme son propre antécédent dans la requête de `rotation.evaluer_rotation`
    (faux conflit auto-référentiel — bug constaté en production le 02/09/2026 :
    une plantation de tomate sur une parcelle sans aucun autre antécédent se
    voyait citée comme « déjà présente cette année », elle-même). Le message
    reste affiché après la confirmation d'enregistrement chez l'appelant —
    seul le calcul est avancé plus tôt, l'ordre d'affichage ne change pas.

    [US-269] Le calcul vit dans `app.services.gestes` ; le bot lui passe sa
    résolution de parcelle."""
    return svc_gestes.evaluer_avertissements(db, tenant_ctx, items, resolve_parcelle)


async def _do_save_items(update: Update, items: list[dict], texte: str, msg=None) -> bool:
    """[US-021] Sauvegarde effective en base après confirmation utilisateur.

    Retourne False dès qu'un item a été refusé ou n'a pas pu être écrit : un geste
    de la file ne doit alors PAS en sortir (US-224 / CA7, « jamais avant l'écriture »).
    """
    # [US-269 / CA2] L'écriture est faite par `app.services.gestes`, sans objet
    # Telegram ; le bot ne garde que ce qu'il dit au jardinier (mêmes messages).
    db = SessionLocal()
    try:
        resultat = svc_gestes.enregistrer_gestes(db, current_context(), items, texte, resolve_parcelle)
    except Exception as e:
        await update.effective_message.reply_text(f"❌ Erreur base de données : {e}")
        return False
    finally:
        db.close()

    saved_items = resultat.enregistres
    avertissements = resultat.avertissements
    if not resultat.complet:
        if resultat.parcelle_inconnue is not None:
            err_msg = (f"❌ {resultat.erreur}\n\nCréez-la d'abord avec : "
                       f"`/parcelle ajouter {resultat.parcelle_inconnue}`")
        else:
            err_msg = f"{resultat.signe} {resultat.erreur}"
            if saved_items:
                # Chaque événement est validé en base à part : les précédents
                # sont déjà enregistrés, et le dire évite un doublon à la reprise.
                deja = ", ".join(
                    f"{p.get('culture') or '?'} (n° {eid})" for p, eid in saved_items
                )
                err_msg += f"\n\n✅ Déjà enregistré avant l'erreur : {deja}."
        if msg:  await msg.edit_text(err_msg, parse_mode="Markdown")
        else:    await update.effective_message.reply_text(err_msg, parse_mode="Markdown", reply_markup=MENU_KEYBOARD)
        return False

    if len(saved_items) == 1:
        parsed, event_id = saved_items[0]
        recap = _build_recap(parsed, event_id)
        if msg:  await msg.edit_text(recap, parse_mode="Markdown")
        else:    await update.effective_message.reply_text(recap, parse_mode="Markdown")
    else:
        lines_out = [f"✅ *{len(saved_items)} actions enregistrées !*\n"]
        for parsed, event_id in saved_items:
            cult  = parsed.get("culture") or "?"
            qte   = svc_gestes.texte_quantite(parsed) if parsed.get("quantite") else ""
            d     = parsed.get("date") or str(date.today())
            lines_out.append(f"• *{cult}* {qte} — _{d}_ ✔")
        recap_multi = "\n".join(lines_out)
        if msg:  await msg.edit_text(recap_multi, parse_mode="Markdown")
        else:    await update.effective_message.reply_text(recap_multi, parse_mode="Markdown")

    # [US-167 / CA1-CA3] Avertissement de rotation/association (calculé plus haut,
    # avant l'écriture) — TOUJOURS affiché après la confirmation ci-dessus,
    # jamais à sa place. Un simple message, pas une question : aucun état
    # conversationnel n'est ouvert ici.
    if avertissements:
        await update.effective_message.reply_text("\n".join(avertissements))

    # [US-268 / CA1] Au plus un rappel proposé, après le compte rendu ; rien n'est écrit sans le clic.
    await proposer_rappel(update, saved_items)

    # [US-371 / CA6] Après une fin de culture : un bouton vers sa carte bilan.
    if any(normalize_action(p.get("action")) == "fin_culture" for p, _ in saved_items):
        await proposer_bilan(update.effective_message, current_context(), [i for _, i in saved_items])
    # [US-402 / CA11] Après une récolte au reste inconnu : « C'était la dernière », facultatif.
    if any(normalize_action(p.get("action")) == "recolte" for p, _ in saved_items):
        await proposer_derniere(update.effective_message, current_context(), [i for _, i in saved_items])

    await update.effective_message.reply_text(
        "_Que voulez-vous faire ensuite ?_",
        parse_mode="Markdown",
        reply_markup=AFTER_RECORD_KEYBOARD,
    )

    if len(saved_items) == 1:
        parsed, _ = saved_items[0]
        await send_voice_reply(update, _build_recap_tts(parsed))
    return True


async def _action_confirm_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """[US-021] Callback inline — sélection parcelle, confirmation ou annulation.

    [US-224 / CA7, CA8] Quand le récapitulatif est le niveau 2 d'un geste de la
    file, trois issues le remplacent — *Confirmer*, *Plus tard*, *Abandonner ce
    geste* — et une seule d'entre elles, avec l'abandon, retire le geste de la
    file. Un délai de confirmation dépassé, lui, ne le retire PAS : c'était la
    troisième façon de perdre un geste préparé sous US-196, et elle disparaît
    ici.
    """
    import time
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id
    data    = query.data

    # Annulation valide à toutes les étapes
    if data == "action_cancel":
        _ACTION_PENDING.pop(user_id, None)
        log.info(f"[US-021] Action annulée — user_id={user_id}")
        await query.edit_message_text("❌ Action annulée.", reply_markup=None)
        return

    pending = _ACTION_PENDING.get(user_id)  # ne pas pop avant confirmation finale

    # [US-224 / CA7, CA8] « Plus tard » et « Abandonner ce geste » : deux
    # issues, deux phrases distinctes, et le geste sait laquelle lui a été
    # appliquée. Traitées AVANT le contrôle de délai : reposer un geste reste
    # possible même si le récapitulatif a vieilli à l'écran.
    if data in ("action_plus_tard", "action_abandonner"):
        _ACTION_PENDING.pop(user_id, None)
        await _issue_geste_file(update, ctx, pending, data)
        return

    if pending is None:
        await query.edit_message_text("⏱ Action expirée. Veuillez re-saisir votre commande.")
        return

    if time.time() - pending["ts"] > _ACTION_TIMEOUT:
        _ACTION_PENDING.pop(user_id, None)
        if pending.get("geste_file"):
            # [US-224 / CA8] Le geste est TOUJOURS là : dépasser le délai de
            # confirmation n'est pas l'abandonner.
            await query.edit_message_text(
                f"⏱ *Confirmation expirée ({_ACTION_TIMEOUT} s).*\n\n"
                "Ce geste est toujours en attente dans votre file — /gestes le rouvre.",
                parse_mode="Markdown",
            )
        else:
            await query.edit_message_text("⏱ *Confirmation expirée (60 s), action annulée.*", parse_mode="Markdown")
        return

    # [CA9/CA10] Sélection de parcelle
    if data.startswith("action_parcelle:") or data == "action_parcelle_none":
        parcelle_nom = None if data == "action_parcelle_none" else data[len("action_parcelle:"):]
        for item in pending["items"]:
            item["parcelle"] = parcelle_nom
            item.pop("_parcelle_demandee", None)
        log.info(f"[US-021 CA9] Parcelle sélectionnée : {parcelle_nom!r} — user_id={user_id}")
        # [US-069 / CA3] Une parcelle pépinière est un indice : proposition recalculée.
        _preparer_contexte_semis(pending["items"], pending["texte"])
        summary = _build_action_summary(pending["items"])
        await query.edit_message_text(
            summary, parse_mode="Markdown",
            reply_markup=_boutons_confirmation(pending["items"], pending.get("geste_file")),
        )
        return

    # [US-364 / CA3] « Quels pâtissons ? » : le bouton touché désigne la culture et ENREGISTRE
    # (la question portait déjà le récapitulatif) — on continue vers la sauvegarde.
    if data.startswith("action_rattacher:"):
        numero = data[len("action_rattacher:"):]
        if not pending["items"] or not svc_rattachement.appliquer_choix(pending["items"][0], numero):
            _ACTION_PENDING.pop(user_id, None)
            await query.edit_message_text("⏱ Ce choix n'est plus valable. Redites le geste.", reply_markup=None)
            return
        log.info("[US-364 / CA3] Culture choisie (%s) — user_id=%s", numero, user_id)

    # [US-224 / CA25] La date du dépôt corrigée d'un bouton — et le récapitulatif
    # se réaffiche plutôt que d'enregistrer : corriger n'est pas confirmer.
    if data == "action_dater_aujourdhui":
        for item in pending["items"]:
            item["date"] = date.today().isoformat()
        log.info("[US-224 / CA25] Date du geste ramenée au jour — user_id=%s", user_id)
        await query.edit_message_text(
            _build_action_summary(pending["items"]), parse_mode="Markdown",
            reply_markup=_boutons_confirmation(pending["items"], pending.get("geste_file")),
        )
        return

    # [US-069 / CA3] Contexte choisi au clavier : corrige la proposition ET
    # enregistre — un seul geste. « aucun » enregistre sans contexte (clé
    # présente et vide : la phrase n'est pas relue derrière ce choix).
    if data.startswith("action_contexte:"):
        choix = data[len("action_contexte:"):]
        contexte = None if choix == "aucun" else svc_contexte_semis.normaliser_contexte(choix)
        for item in pending["items"]:
            if normalize_action(item.get("action")) == svc_contexte_semis.ACTION_SEMIS:
                item["contexte_semis"] = contexte
                item.pop("_contexte_propose", None)
                item.pop("_contexte_motif", None)
        log.info(f"[US-069 / CA3] Contexte choisi : {contexte!r} — user_id={user_id}")
    else:
        # « Confirmer » adopte la proposition affichée, et elle seule.
        for item in pending["items"]:
            if item.get("_contexte_propose") and not item.get("contexte_semis"):
                item["contexte_semis"] = item.pop("_contexte_propose")
                item.pop("_contexte_motif", None)
                log.info(f"[US-069 / CA3] Proposition confirmée : {item['contexte_semis']} — user_id={user_id}")

    # [US-402 / CA23] Un semis en pépinière se compte. Sa filière n'est connue qu'ici quand la phrase ne
    # la disait pas : la quantité se demande alors, avant d'écrire.
    if len(pending["items"]) == 1 and quantite_manquante(pending["items"][0], pending["texte"]):
        _ACTION_PENDING.pop(user_id, None)
        _QUANTITE_PENDING[user_id] = {**pending, "ts": time.time()}
        await query.edit_message_text(
            "Quelle quantité ? (ex: 40 graines, 1 sachet) Elle n'est facultative que pour un semis en pleine terre.",
            reply_markup=None)
        return

    # action_confirm → sauvegarde effective
    _ACTION_PENDING.pop(user_id, None)
    await query.edit_message_text("⏳ Enregistrement en cours...", reply_markup=None)
    log.info(f"[US-021] Confirmation reçue — user_id={user_id}, {len(pending['items'])} item(s)")
    ecrit = await _do_save_items(update, pending["items"], pending["texte"])

    # [US-224 / CA7, CA9] Le geste ne quitte la file qu'APRÈS l'écriture, jamais
    # avant : un enregistrement qui échoue doit laisser le geste en attente
    # plutôt que le faire disparaître sans trace. La confirmation faite, le
    # compagnon annonce ce qui reste et propose le suivant.
    geste_file = pending.get("geste_file")
    if geste_file:
        from .file_gestes import proposer_suivant
        if ecrit is False:
            # Le refus a déjà été dit par `_do_save_items` ; on dit ce que devient
            # le geste. (Avant ce correctif il quittait la file malgré le refus.)
            await update.effective_message.reply_text(
                "⏳ Ce geste n'a pas été enregistré : il reste dans votre file, "
                "/gestes le rouvre quand vous voulez."
            )
            return
        from app.services import file_gestes as svc_file
        svc_file.confirmer(_GesteDeLaFile(geste_file))
        await proposer_suivant(update, ctx, geste_file["user_id"])


class _GesteDeLaFile:
    """[US-224] Le minimum dont `file_gestes` a besoin pour sortir un geste.

    L'état de confirmation (`_ACTION_PENDING`) ne garde qu'un dictionnaire —
    jamais un objet SQLAlchemy, dont la session serait refermée depuis
    longtemps au moment où le jardinier appuie. Ce porteur rend les deux seuls
    attributs que `confirmer` / `abandonner` lisent.
    """

    def __init__(self, geste_file: dict):
        self.id = geste_file["id"]
        self.potager_id = geste_file["potager_id"]


async def _issue_geste_file(
    update: Update, ctx: ContextTypes.DEFAULT_TYPE, pending: Optional[dict], data: str,
) -> None:
    """[US-224 / CA7, CA8] « Plus tard » repose le geste ; « Abandonner » le retire.

    Les deux le DISENT : c'est toute la raison d'avoir séparé ces deux libellés
    de l'« Annuler » d'US-196, qui ne permettait pas de savoir lequel des deux
    venait de se produire.
    """
    from app.services import file_gestes as svc_file
    from .file_gestes import proposer_suivant, reposer_pour_la_session

    query = update.callback_query
    geste_file = (pending or {}).get("geste_file")
    if not geste_file:
        # Un clavier de file survivant à un redémarrage du bot : l'état mémoire
        # est perdu, la file ne l'est pas — c'est justement ce qu'elle apporte.
        await query.edit_message_text(
            "⏱ Ce récapitulatif n'est plus actif, mais vos gestes sont toujours "
            "en attente — /gestes les rouvre."
        )
        return

    if data == "action_abandonner":
        svc_file.abandonner(_GesteDeLaFile(geste_file))
        log.info("[US-224 / CA7] Geste abandonné depuis le récapitulatif : id=%s", geste_file["id"])
        await query.edit_message_text(
            "🗑 *Geste abandonné* — il a été retiré de votre file, et rien n'a été "
            "enregistré.",
            parse_mode="Markdown",
        )
    else:
        reposer_pour_la_session(ctx, geste_file["id"])
        log.info("[US-224 / CA8] Geste reposé dans la file : id=%s", geste_file["id"])
        await query.edit_message_text(
            "⏳ *Geste remis en attente* — il reste dans votre file, /gestes le rouvre.",
            parse_mode="Markdown",
        )
    await proposer_suivant(update, ctx, geste_file["user_id"])


def _build_recap_tts(p: dict) -> str:
    """
    Version vocale du récapitulatif — phrase naturelle sans Markdown ni émoji.
    Ex : "Récolte enregistrée. 3 kg de tomates cerise, parcelle nord, le 2026-03-11."
    """
    if normalize_action(p.get("action")) == "deplacement":
        return f"{_phrase_deplacement(p).capitalize()} enregistré."   # [US-211]
    if normalize_action(p.get("action")) == "cloture_lot":
        return f"{_phrase_cloture(p).capitalize()} enregistrée."   # [US-216]
    if normalize_action(p.get("action")) == "levee":
        return f"{_phrase_levee(p).capitalize()} enregistrée."   # [US-212]
    parties = []
    action = p.get("action") or "action"
    parties.append(f"{action.capitalize()} enregistrée.")

    if p.get("culture"):
        qte    = p.get("quantite")
        unite  = p.get("unite") or ""
        cult   = p.get("culture")
        variete = p.get("variete")
        label  = f"{cult} {variete}".strip() if variete else cult
        if qte:
            rang = p.get("rang")
            if rang:
                total = int(qte) * int(rang)
                parties.append(f"{total} {unite} de {label} sur {rang} rangs.")
            else:
                parties.append(f"{svc_gestes.texte_quantite(p)} de {label}.".strip())
        else:
            parties.append(f"Culture : {label}.")

    if p.get("parcelle"):
        parties.append(f"Parcelle {p['parcelle']}.")
    if p.get("duree_minutes"):
        parties.append(f"Durée : {p['duree_minutes']} minutes.")
    if p.get("traitement"):
        parties.append(f"Traitement : {p['traitement']}.")
    if p.get("date"):
        parties.append(f"Date : {p['date']}.")
    if p.get("commentaire"):
        parties.append(p["commentaire"])

    return " ".join(parties)


def _build_recap(p: dict, event_id: int) -> str:
    """Construit le message de récapitulatif."""
    lines = ["✅ *C'est noté !* _(ID #%d)_\n" % event_id]

    # Cas spécial mise_en_godet : repiquage de plantules barquette → godet [US-016]
    action_norm = normalize_action(p.get("action")) or p.get("action") or ""
    if action_norm == "mise_en_godet":
        nb_g = p.get("nb_graines_semees")   # graines d'origine dans la barquette (optionnel)
        nb_p = p.get("nb_plants_godets")    # plants repiqués en godet (champ principal)
        taux_str = ""
        if nb_g and nb_p:
            taux = round(nb_p / nb_g * 100)
            taux_str = f" → *{taux}% de réussite*"
        lines.append("🪴 Action : *mise en godet* (repiquage plantules → godet)")
        if p.get("culture"):      lines.append(f"🥬 Culture : *{p['culture']}*")
        if p.get("variete"):      lines.append(f"🏷 Variété : *{p['variete']}*")
        if nb_p:                  lines.append(f"🌱 Plants repiqués en godet : *{nb_p}*{taux_str}")
        if nb_g:                  lines.append(f"🌾 Graines en barquette d'origine : *{nb_g}*")
        if p.get("_lot_numero"):  lines.append(f"🔖 Lot : *n° {p['_lot_numero']}*")   # [US-209 / CA8]
        if p.get("parcelle"):     lines.append(f"📍 Parcelle : *{p['parcelle']}*")
        if p.get("date"):         lines.append(f"📅 Date : *{p['date']}*")
        if p.get("commentaire"):  lines.append(f"📝 Note : *{p['commentaire']}*")
        lines.append("\n_Que voulez-vous faire ensuite ?_")
        return "\n".join(lines)

    # [US-212] Levée de lot : une phrase, son taux, ses alertes.
    if action_norm == "levee":
        lines.append(f"\U0001F331 *{_phrase_levee(p)}*")
        if p.get("date"):         lines.append(f"\U0001F4C5 Date : *{p['date']}*")
        lines.extend(_lignes_levee_recap(p))
        lines.append("\n_Que voulez-vous faire ensuite ?_")
        return "\n".join(lines)

    # [US-216] Clôture de lot : une phrase, pas une fiche de champs.
    if action_norm == "cloture_lot":
        lines.append(f"\U0001F512 *{_phrase_cloture(p)}*")
        if p.get("date"):         lines.append(f"\U0001F4C5 Date : *{p['date']}*")
        lines.append("\n_Que voulez-vous faire ensuite ?_")
        return "\n".join(lines)

    # [US-211 / CA5] Déplacement de lot : une phrase, pas une fiche de champs.
    if action_norm == "deplacement":
        lines.append(f"🚚 *{_phrase_deplacement(p)}*")
        if p.get("date"):         lines.append(f"📅 Date : *{p['date']}*")
        lines.append("\n_Que voulez-vous faire ensuite ?_")
        return "\n".join(lines)

    # Calcul quantité totale si rang présent
    qte_str  = None
    if p.get("quantite") is not None:
        qte_val = p["quantite"]
        unite   = p.get("unite") or ""
        rang    = p.get("rang")
        if rang:
            total   = int(qte_val) * int(rang)
            qte_str = f"{int(qte_val)} {unite}/rang × {rang} rangs = *{total} {unite} total*"
        else:
            qte_str = svc_gestes.texte_quantite(p)

    fields = [
        ("🌱 Action",      p.get("action")),
        ("🥬 Culture",     p.get("culture")),
        ("🏷 Variété",     p.get("variete")),
        ("⚖️ Quantité",   qte_str),
        ("📍 Parcelle",    p.get("parcelle")),
        ("🌾 Rangs",       str(p["rang"]) + " rangs" if p.get("rang") else None),
        ("⏱ Durée",       str(p["duree_minutes"]) + " min" if p.get("duree_minutes") else None),
        ("💊 Traitement",  p.get("traitement")),
        ("📅 Date",        p.get("date")),
        # [US-069] Filière du semis, seulement si elle est connue.
        ("🧭 Filière",     svc_contexte_semis.libelle_contexte(p["contexte_semis"]) if p.get("contexte_semis") else None),
        ("🔖 Lot",         f"n° {p['_lot_numero']}" if p.get("_lot_numero") else None),   # [US-209 / CA8]
        ("📝 Note",        p.get("commentaire")),
    ]

    for label, val in fields:
        if val:
            lines.append(f"{label} : *{val}*")

    lines.append("\n_Que voulez-vous faire ensuite ?_")
    return "\n".join(lines)
