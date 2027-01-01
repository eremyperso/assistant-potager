"""
app/services/lots_pepiniere.py — Référence à un lot de pépinière par son numéro [US-209]
----------------------------------------------------------------------------------------
Le jardinier écrit un numéro court au crayon sur l'étiquette de la barquette et le
dit : « repiqué 40 plants du lot 128 en godet », « #128 », « où en est le lot 128 ».
Ce module est le seul endroit qui sait :

  - LIRE cette référence dans une phrase (`extraire_reference_lot`) — grammaire
    déterministe, aucun appel au modèle (CA5) ;
  - la RÉSOUDRE sur le potager courant et la confronter à ce que le jardinier dit
    (`resoudre_references`) — numéro inconnu ou contradictoire signalé, jamais
    corrigé en silence (CA6) ;
  - RENDRE la fiche d'un lot (`formater_lot_telegram`, CA7).

« lot » suivi d'un nombre n'est une référence que dans une phrase de geste de
pépinière : « 12 lots de godets » est une quantité, et « lots » (pluriel) n'est
jamais lu comme une référence.
"""
from __future__ import annotations

import logging
import re
from typing import Optional

from sqlalchemy.orm import Session

from app.services import stock as svc_stock
from app.services.context import TenantContext
from utils.actions import normalize_action
from utils.stock import graines_restantes   # [US-212]
from utils.culture_resolve import normaliser_culture
from utils.parcelles import get_all_parcelles, resolve_parcelle

log = logging.getLogger("potager")

#: Gestes de pépinière qui reconnaissent un lot cité (CA5).
ACTIONS_AVEC_LOT: frozenset[str] = frozenset({
    "mise_en_godet", "perte_godet", "perte", "vendu", "plantation",
    "deplacement",   # [US-211]
    "cloture_lot",   # [US-216]
    "levee",         # [US-212]
})

# « lot 128 », « le lot 128 », « lot n° 128 », « lot numéro 128 », « #128 ».
_MOTIF_REFERENCE = re.compile(
    r"(?:\blot\s*(?:(?:n|no|num[eé]ro)\s*[°º.]?\s*)?#?|(?<!\w)#)\s*(\d{1,6})(?!\d)",
    re.IGNORECASE,
)
_ARTICLE_AVANT = re.compile(r"\b(?:du|de|le|au|ce|cet)\s*$", re.IGNORECASE)


def extraire_reference_lot(texte: str) -> tuple[str, Optional[int]]:
    """[US-209 / CA5] Détache « lot N » / « #N » d'une phrase.

    Retourne (phrase sans la référence, numéro) — ou (phrase intacte, None). Une
    seule référence est lue : deux numéros dans une phrase sont ambigus et la
    phrase est laissée telle quelle (None), le geste suivra son chemin habituel.
    """
    if not texte:
        return texte, None
    correspondances = list(_MOTIF_REFERENCE.finditer(texte))
    if len(correspondances) != 1:
        return texte, None
    m = correspondances[0]
    # L'article qui introduisait la référence part avec elle (« du lot 128 »).
    avant = _ARTICLE_AVANT.sub("", texte[:m.start()])
    return re.sub(r"\s+", " ", f"{avant} {texte[m.end():]}").strip(), int(m.group(1))


def resoudre_references(db: Session, ctx: TenantContext, items: list[dict], texte: str = "") -> None:
    """[US-209 / CA5, CA6] Rattache chaque geste de pépinière au lot qu'il cite.

    Mute les items en place. Pour un item qui cite un lot (`numero_lot_cite`, posé
    par le parseur déterministe, ou lu dans `texte` pour un item venu du modèle) :

      - lot connu et cohérent → `origine_graines_id` (mise en godet, perte, vente)
        ou `source_evenement_ids` (plantation) pointent sur ce lot ; culture et
        variété manquantes sont reprises du lot ; `_lot_numero` porte le numéro
        pour les récapitulatifs ;
      - lot inconnu, ou d'une autre culture que celle dite → AUCUN rattachement,
        et `_alerte_lot` dit pourquoi au récapitulatif. Le jardinier confirme
        l'enregistrement sans lot, ou annule : rien n'est corrigé en silence.
    """
    cite_dans_texte: Optional[int] = None
    if texte and sum(1 for i in items if isinstance(i, dict)) == 1:
        _, cite_dans_texte = extraire_reference_lot(texte)

    for item in items:
        if not isinstance(item, dict):
            continue
        action = normalize_action(item.get("action"))
        if action not in ACTIONS_AVEC_LOT:
            item.pop("numero_lot_cite", None)
            continue
        numero = item.get("numero_lot_cite")
        if numero is None:
            numero = cite_dans_texte
        if numero is None:
            continue
        numero = int(numero)
        item["numero_lot_cite"] = numero

        lot = svc_stock.lot_pepiniere_par_numero(db, ctx, numero)
        if lot is None:
            item["_alerte_lot"] = (
                f"⚠️ Aucun lot n° {numero} dans ce potager — rien n'est rattaché. "
                "Confirmez pour enregistrer sans lot, ou annulez."
            )
            log.info("[US-209 / CA6] Lot n° %s inconnu (potager %s)", numero, ctx.potager_id)
            continue

        culture_dite = item.get("culture")
        if culture_dite and normaliser_culture(culture_dite) != normaliser_culture(lot["culture"] or ""):
            nom_lot = f"{lot['culture']} {lot['variete']}" if lot.get("variete") else lot["culture"]
            item["_alerte_lot"] = (
                f"⚠️ Le lot n° {numero} est un lot de *{nom_lot}*, pas de *{culture_dite}* — "
                "rien n'est rattaché. Confirmez pour enregistrer sans lot, ou annulez."
            )
            log.info("[US-209 / CA6] Lot n° %s contredit la culture dite (%s ≠ %s)", numero, culture_dite, lot["culture"])
            continue

        if lot.get("cloture"):
            item["_lot_clos"] = f"Le lot {numero} est déjà clôturé : il n'y a plus rien à noter dessus."

        item["_lot_numero"] = numero
        if not item.get("culture"):
            item["culture"] = lot["culture"]
        if not item.get("variete") and lot.get("variete"):
            item["variete"] = lot["variete"]
        if action == "plantation":
            ids = svc_stock.ids_godets_du_lot(db, ctx, lot["semis_id"])
            if ids:
                item["source_evenement_ids"] = ";".join(str(i) for i in ids)
        else:
            if action == "perte":
                item["action"] = "perte_godet"   # un lot ne vit qu'en pépinière
            item["origine_graines_id"] = lot["semis_id"]
            if action == "cloture_lot":
                # [US-216] Ce que la clôture solde, lu au récapitulatif : le jardinier
                # confirme en connaissant les nombres. La confirmation les relit (elle
                # fait foi : le lot a pu bouger entre-temps).
                item["quantite"] = lot["stock_residuel_godet"]
                item["unite"] = "plants"
                item["nb_graines_semees"] = graines_restantes(lot)
                item["_lot_cloture"] = {
                    "godets": lot["stock_residuel_godet"],
                    "graines": graines_restantes(lot),
                }
        log.info("[US-209 / CA5] Geste %s rattaché au lot n° %s (semis %s)", action, numero, lot["semis_id"])


def controler_emplacements_godets(db: Session, ctx: TenantContext, items: list[dict]) -> None:
    """[US-210 / CA1, CA2] Une mise en godet ne se pose que dans une pépinière.

    Mute les items en place. Pour une mise en godet qui nomme une parcelle :

      - pépinière du potager → le nom canonique est retenu ;
      - parcelle ordinaire → la parcelle est RETIRÉE et `_alerte_emplacement` propose
        les pépinières du potager ou « sans emplacement » : le jardinier confirme sans
        emplacement, ou annule et redicte. Jamais enregistrée sur une parcelle ordinaire ;
      - parcelle inconnue → laissée telle quelle, c'est le contrôle d'existence habituel.

    Une mise en godet qui ne nomme rien reste sans parcelle : rien n'est déduit.
    """
    for item in items:
        if not isinstance(item, dict) or normalize_action(item.get("action")) != "mise_en_godet":
            continue
        nom = item.get("parcelle")
        if not nom:
            continue
        parcelle = resolve_parcelle(db, nom, potager_id=ctx.potager_id)
        if parcelle is None:
            continue
        if parcelle.est_pepiniere:
            item["parcelle"] = parcelle.nom
            continue
        pepinieres = [p.nom for p in get_all_parcelles(db, potager_id=ctx.potager_id) if p.est_pepiniere]
        item.pop("parcelle", None)
        propositions = (
            "Pépinières du potager : " + ", ".join(f"*{n}*" for n in pepinieres) + ". "
            if pepinieres else "Ce potager n'a pas encore de pépinière. "
        )
        item["_alerte_emplacement"] = (
            f"⚠️ *{parcelle.nom}* n'est pas une pépinière : on n'y pose pas de godets. "
            f"{propositions}Confirmez pour enregistrer sans emplacement, ou annulez et redites-le."
        )
        log.info("[US-210 / CA2] Mise en godet sur %r refusée : parcelle ordinaire", parcelle.nom)


def pepinieres_du_potager(db: Session, ctx: TenantContext) -> list[dict]:
    """[US-216 / CA8] Les pépinières du potager : `{id, nom, superficie_m2, type_pepiniere}`.

    La fiche d'un lot ne propose « Déplacer » que si le potager en compte au moins
    deux — il n'y a sinon nulle part où aller. [US-215 / CA2] Avec une seule
    pépinière, l'onglet « Aujourd'hui » affiche sa pastille « Serre · 2,5 m² ·
    pépinière chaude » : superficie et type sont **copiés** pour l'affichage, aucun
    calcul ne les lit ici (US-208 / CA7).
    """
    return [
        {"id": p.id, "nom": p.nom, "superficie_m2": p.superficie_m2, "type_pepiniere": p.type_pepiniere}
        for p in get_all_parcelles(db, potager_id=ctx.potager_id)
        if p.est_pepiniere
    ]


#: Nombre de lots listés par `/lot` : les plus récents, le filtre par culture fait le reste.
LIMITE_LISTE_LOTS = 15


def _lot_epuise(lot: dict) -> bool:
    return lot.get("stock_residuel_godet", 0) <= 0 and graines_restantes(lot) <= 0


def formater_liste_lots_telegram(lots: list[dict], culture: Optional[str] = None) -> str:
    """[US-209] Liste des lots numérotés du potager — de quoi retrouver un numéro oublié.

    Tous les lots y figurent, les épuisés marqués ⚪ (les autres 🟢). Les plus récents
    d'abord, `LIMITE_LISTE_LOTS` au plus ; `culture` filtre. Le lot « godets sans semis
    rattaché » n'a pas de numéro et n'est pas listé.
    """
    numerotes = [l for l in lots if l.get("numero_lot") is not None]
    if culture:
        voulue = normaliser_culture(culture)
        numerotes = [l for l in numerotes if normaliser_culture(l.get("culture") or "") == voulue]
    if not numerotes:
        return f"Aucun lot de {culture} dans ce potager." if culture else "Aucun lot de pépinière dans ce potager."
    numerotes.sort(key=lambda l: (str(l.get("date_semis") or ""), l["numero_lot"]), reverse=True)
    affiches = numerotes[:LIMITE_LISTE_LOTS]
    titre = f"🌱 *Lots de {culture}*" if culture else "🌱 *Lots de pépinière*"
    lignes = [f"{titre} — {len(affiches)} sur {len(numerotes)}, du plus récent au plus ancien"]
    for lot in affiches:
        nom = lot["culture"] + (f" {lot['variete']}" if lot.get("variete") else "")
        morceaux = [f"*n° {lot['numero_lot']}* {nom}"]
        if lot.get("date_semis"):
            jour = str(lot["date_semis"])[:10]
            morceaux.append(f"semé le {jour[8:10]}/{jour[5:7]}")
        nom_emp = (lot.get("emplacement") or {}).get("nom")
        if nom_emp:
            morceaux.append(nom_emp)
        if _lot_epuise(lot):
            morceaux.append("épuisé")
        else:
            restes = f"{lot['stock_residuel_godet']} plants"
            if lot.get("graines_en_germination"):
                restes += f" + {lot['graines_en_germination']} graines à lever"
            morceaux.append(restes)
        lignes.append(f"{'⚪' if _lot_epuise(lot) else '🟢'} " + " · ".join(morceaux))
    if len(numerotes) > len(affiches):
        lignes.append(f"… et {len(numerotes) - len(affiches)} plus anciens : /lot <culture> pour filtrer.")
    lignes.append("Détail d'un lot : /lot <numéro>")
    return "\n".join(lignes)


def repartition_lot(lot: dict) -> list[str]:
    """[US-211] Lignes « graines à X » / « N godets à Y » — seulement quand le lot n'est
    pas tout entier au même endroit. Un emplacement non dit est écrit « non précisé »,
    jamais supposé."""
    graines = lot.get("graines_emplacement")
    godets = lot.get("godets_par_emplacement") or []
    noms = {g["nom"] for g in godets} | ({graines} if graines and lot.get("graines_en_germination") else set())
    if len(noms) < 2:
        return []
    lignes = []
    if graines and lot.get("graines_en_germination"):
        lignes.append(f"🫘 Graines pas encore levées : à *{graines}*")
    for g in godets:
        lignes.append(f"🪴 {g['plants']} godet(s) : à *{g['nom'] or 'non précisé'}*")
    return lignes


#: Écart (en points) sous lequel un taux est dit « dans la moyenne » : la moyenne d'un petit
#: nombre de lots bouge, deux points ne font pas une différence (même seuil que la fiche du lot).
TOLERANCE_MOYENNE_LEVEE = 2


def phrase_taux_levee(taux: Optional[int], moyenne: Optional[int], culture: Optional[str] = None) -> Optional[str]:
    """[US-212 / CA6, CA8] « 83 % — au-dessus de la moyenne des lots de chou ici (75 %) ».

    Sans taux, rien (le taux n'existe que si les graines semées sont connues). Sans
    moyenne — moins de deux autres lots de la culture —, la phrase se réduit au taux : une
    comparaison à un seul point n'en est pas une."""
    if taux is None:
        return None
    if moyenne is None:
        return f"{taux} %"
    if taux > moyenne + TOLERANCE_MOYENNE_LEVEE:
        position = "au-dessus de"
    elif taux < moyenne - TOLERANCE_MOYENNE_LEVEE:
        position = "en dessous de"
    else:
        position = "dans"
    cible = f"des lots de {culture} ici" if culture else "des lots de cette culture ici"
    return f"{taux} % — {position} la moyenne {cible} ({moyenne} %)"


def lignes_levee(lot: dict) -> list[str]:
    """[US-212 / CA6, CA8] Ce que le lot sait de sa levée : levés, taux, moyenne, état.

    Le taux de levée (levés ÷ graines semées) n'est PAS le taux de germination (plants
    obtenus au repiquage ÷ graines semées) : les deux sont nommés différemment. Sans
    levée notée, aucune ligne : le lot se lit comme avant."""
    if lot.get("nb_leves") is None:
        return []
    jour = str(lot["date_derniere_levee"])[:10] if lot.get("date_derniere_levee") else None
    quand = f" (compté le {jour[8:10]}/{jour[5:7]})" if jour else ""
    lignes = [f"🌱 Levés : *{lot['nb_leves']}*{quand}"]
    if lot.get("taux_levee") is not None:
        lignes.append(
            "📈 Taux de levée : "
            + phrase_taux_levee(lot["taux_levee"], lot.get("moyenne_levee_culture"), lot.get("culture"))
        )
    if lot.get("levee_terminee"):
        soldees = lot.get("graines_non_levees_soldees") or 0
        pluriel = "s" if soldees > 1 else ""
        lignes.append(
            "✅ Levée terminée"
            + (f" — {soldees} graine{pluriel} non levée{pluriel} soldée{pluriel}" if soldees else "")
        )
    if lot.get("incoherence_levee"):
        lignes.append("⚠️ Plus de levés que de graines semées : à vérifier.")
    if lot.get("incoherence_repiquage_levee"):
        lignes.append("⚠️ Plus de plants repiqués que de levés : à vérifier.")
    return lignes


def formater_lot_telegram(lot: dict) -> str:
    """[US-209 / CA7] Fiche d'un lot en Markdown Telegram — zéro jeton."""
    nom = lot["culture"] + (f" {lot['variete']}" if lot.get("variete") else "")
    lignes = [f"🌱 *Lot n° {lot['numero_lot']} — {nom}*"]
    if lot.get("date_semis"):
        lignes.append(f"📅 Semé le *{str(lot['date_semis'])[:10]}*")
    emplacement = lot.get("emplacement") or {}
    if emplacement.get("nom"):   # [US-210 / CA5] emplacement COURANT du lot
        lignes.append(f"📍 Emplacement : *{emplacement['nom']}*")
    elif lot.get("parcelle"):
        lignes.append(f"📍 Emplacement : *{lot['parcelle']}*")
    else:
        lignes.append("📍 Emplacement : non précisé")
    repartition = repartition_lot(lot)   # [US-211] graines ici, godets là
    if repartition:
        lignes.extend(repartition)
    lignes.append(f"🫘 Graines semées : *{lot['graines_semees']}*")
    lignes.append(f"🪴 Plants obtenus : *{lot['plants_obtenus']}*")
    lignes.append(f"📦 Plants restants : *{lot['stock_residuel_godet']}*")
    if lot.get("graines_en_germination"):
        lignes.append(f"⏳ Graines pas encore levées : *{lot['graines_en_germination']}*")
    lignes.extend(lignes_levee(lot))   # [US-212]
    if lot.get("incoherence_saisie"):
        lignes.append("⚠️ Plus de plants que de graines semées : à vérifier.")
    return "\n".join(lignes)


def _non_leves(lot: dict, leves) -> int:
    """Les graines semées sans levée comptée ; seulement quand le semis se compte (pas en m² ni en sachets)."""
    if (lot.get("unite") or "graines") not in ("graines", "plants"):
        return 0
    return max(int(lot.get("graines_semees") or 0) - int(leves or 0), 0)


def ou_en_est(lot: dict) -> str:
    """[US-342] Où en est un lot, en une phrase calculée (relecture du 28/11) : non levé, levé non repiqué, repiqué
    en partie ou en totalité. Un semis sans levée notée est « non levé » ; des graines semées ne sont jamais
    présentées comme des graines restantes."""
    plants = int(lot.get("plants_obtenus") or 0)
    leves = lot.get("nb_leves")
    if lot.get("cloture"):
        return f"lot clôturé ({plants} plant(s) obtenu(s))"
    if plants <= 0:
        if (lot.get("graines_semees") or 0) <= 0 and not leves:
            return "quantité semée non notée, pas repiqué"
        if leves is None:
            return "non levé (aucune levée notée), pas repiqué"
        if leves <= 0:
            return "levée notée à zéro, pas repiqué"
        reste = _non_leves(lot, leves)
        return f"levé ({leves}), pas encore repiqué" + (f" ; {reste} non levé(s)" if reste else "")
    godets = int(lot.get("stock_residuel_godet") or 0)
    suite = f"{godets} godet(s) encore en pépinière" if godets > 0 else "plus aucun godet en pépinière"
    restantes = int(lot.get("graines_non_soldees") or 0)
    if restantes > 0 and leves is not None:
        attente = max(int(leves) - int(lot.get("graines_soldees") or plants), 0)
        detail = [f"{attente} levé(s) pas encore repiqué(s)"] if attente else []
        if _non_leves(lot, leves):
            detail.append(f"{_non_leves(lot, leves)} non levé(s)")
        if detail:
            return f"repiqué en partie : {', '.join(detail)} ; {plants} plant(s) mis en godet, {suite}"
    if restantes > 0:
        return (f"repiqué en partie : {plants} plant(s) mis en godet, {suite} ; {restantes} graine(s) semée(s) de ce "
                "lot ne sont pas repiquées")
    return f"repiqué : {plants} plant(s) mis en godet, {suite}"


def semis_en_pleine_terre(db: Session, ctx: TenantContext, aujourd_hui: Optional[date] = None) -> list[dict]:
    """[US-342] Les semis faits en pleine terre et pas terminés, avec leur levée : la liste des lots ne les porte pas.
    La levée est celle qui cite le semis, sinon celle de la même culture et parcelle notée depuis."""
    from datetime import date, datetime, timedelta

    from app.services.recalage_calendrier import HORIZON_SERIE_JOURS
    from database.models import Evenement, Parcelle

    depuis = datetime.combine((aujourd_hui or date.today()) - timedelta(days=HORIZON_SERIE_JOURS), datetime.min.time())
    gestes = (
        db.query(Evenement, Parcelle)
        .outerjoin(Parcelle, Evenement.parcelle_id == Parcelle.id)
        .filter(Evenement.potager_id == ctx.potager_id, Evenement.culture.isnot(None), Evenement.date >= depuis,
                Evenement.type_action.in_(("semis", "levee", "recolte", "fin_culture")))
        .order_by(Evenement.date, Evenement.id)
        .all()
    )

    def meme_ligne(semis, suite) -> bool:
        return (suite.culture == semis.culture and suite.parcelle_id == semis.parcelle_id
                and suite.date.date() >= semis.date.date())

    sortie = []
    for semis, parcelle in gestes:
        if semis.type_action != "semis":
            continue
        if parcelle is None:
            if semis.contexte_semis != "pleine_terre":
                continue
        elif parcelle.est_pepiniere:
            continue
        suites = [e for e, _ in gestes if e.type_action != "semis"
                  and (e.origine_graines_id == semis.id or (e.origine_graines_id is None and meme_ligne(semis, e)))]
        if any(e.type_action == "fin_culture" for e in suites):
            continue
        levee = next((e for e in suites if e.type_action == "levee"), None)
        comptes = [e.quantite for e in suites if e.type_action == "levee" and e.quantite is not None]
        if levee is not None:
            etat = f"levé le {levee.date.date().isoformat()}"
        elif any(e.type_action == "recolte" for e in suites):
            etat = "récolte déjà notée"
        else:
            etat = "non levé (aucune levée notée)"
        sortie.append({
            "culture": semis.culture, "variete": semis.variete, "date_semis": semis.date.date().isoformat(),
            "quantite": semis.quantite, "unite": semis.unite,
            "parcelle": parcelle.nom if parcelle is not None else None, "ou_en_est": etat,
            "levee_notee": levee is not None, "leves": sum(comptes) if comptes else None,
        })
    return sortie


def _nombre_lu(valeur: float) -> str:
    return f"{valeur:g}".replace(".", ",")


def _jour_court(iso: Optional[str]) -> str:
    return f"{iso[8:10]}/{iso[5:7]}" if iso else "date inconnue"


LOTS_A_METTRE_A_JOUR_MAX = 5


def lots_a_mettre_a_jour(lots: list[dict]) -> list[dict]:
    """[US-342] Les lots dormants (règle d'US-240), du plus anciennement oublié au plus récent. Une culture vit :
    passé ce délai, seul le jardinier sait ce que le lot est devenu."""
    dormants = [lot for lot in lots
                if not lot.get("cloture") and ((lot.get("echeances") or {}).get("dormance") or {}).get("est_dormant")]
    return sorted(dormants, key=lambda lot: lot["echeances"]["dormance"].get("jours_sans_geste") or 0, reverse=True)


def rappel_de_mise_a_jour(dormants: list[dict]) -> str:
    """Un seul rappel pour tous les lots oubliés, jamais une question sur l'un d'eux : la liste peut être longue."""
    if not dormants:
        return ""
    lignes = [f"À mettre à jour, rien de noté depuis plus de {dormants[0]['echeances']['dormance'].get('seuil_jours')} jours :"]
    for lot in dormants[:LOTS_A_METTRE_A_JOUR_MAX]:
        nom = " ".join(x for x in (lot.get("culture"), lot.get("variete")) if x)
        numero = f", lot {lot['numero_lot']}" if lot.get("numero_lot") is not None else ""
        depuis = _jour_court(lot["echeances"]["dormance"].get("dernier_geste"))
        lignes.append(f"- {nom[:1].upper()}{nom[1:]}{numero} (dernier geste le {depuis})")
    reste = len(dormants) - LOTS_A_METTRE_A_JOUR_MAX
    if reste > 0:
        lignes.append(f"- et {reste} autre{'s' if reste > 1 else ''}")
    lignes.append("Ouvre la Pépinière pour les mettre à jour ou les clôturer, ou dis-moi ce qu'ils sont devenus.")
    return "\n".join(lignes)


def _semis_tries(lots: list[dict], pleine_terre: list[dict]) -> dict[str, list[str]]:
    """Les lignes du récapitulatif, rangées par ce que le jardinier peut en faire. Seuls les semis LEVÉS en pépinière
    se repiquent ; un semis en pleine terre n'est JAMAIS repiqué (règle du porteur, 23/12/2026)."""
    listes: dict[str, list[tuple[str, str]]] = {"a_repiquer": [], "godets": [], "non_leves": [], "pleine_terre": []}

    def nom(semis: dict) -> str:
        texte = " ".join(x for x in (semis.get("culture"), semis.get("variete")) if x)
        return texte[:1].upper() + texte[1:]

    for lot in lots:
        if lot.get("cloture"):
            continue
        jour = str(lot.get("date_semis") or "")
        ligne = f"- {nom(lot)}, lot {lot.get('numero_lot')}, semé le {_jour_court(lot.get('date_semis'))}"
        godets = int(lot.get("stock_residuel_godet") or 0)
        if godets > 0:
            listes["godets"].append((jour, f"- {nom(lot)}, lot {lot.get('numero_lot')}, semis repiqué en godet, pas "
                                           f"encore planté : {godets}"))
        semees = float(lot.get("graines_semees") or 0)
        if semees <= 0:
            continue
        unite = lot.get("unite") or "graines"
        if unite not in ("graines", "plants"):
            if not lot.get("plants_obtenus"):
                listes["non_leves"].append((jour, f"{ligne} : {_nombre_lu(semees)} {unite} (levée non comptée)"))
            continue
        repiques = int(lot.get("plants_obtenus") or 0)
        leves = max(int(lot.get("nb_leves") or 0), repiques)
        attente = leves - int(lot.get("graines_soldees") or repiques)
        if attente > 0:
            leve_le = str(lot.get("date_derniere_levee") or "")
            depuis = f"semis noté levé le {_jour_court(leve_le)}" if leve_le else "semis noté levé"
            listes["a_repiquer"].append((jour, f"- {nom(lot)}, lot {lot.get('numero_lot')}, {depuis} : {attente}"))
        if semees > leves:
            listes["non_leves"].append((jour, f"{ligne}, pas encore noté levé : {_nombre_lu(semees - leves)} {unite}"))

    for semis in pleine_terre:
        quantite = float(semis.get("quantite") or 0)
        if quantite <= 0:
            continue
        unite = semis.get("unite") or "graines"
        leves = semis.get("leves")
        reste = max(quantite - leves, 0) if leves is not None and unite in ("graines", "plants") else None
        if reste:
            detail = f"levés : {_nombre_lu(leves)} · non levés encore : {_nombre_lu(reste)}" if leves else "non levés encore"
        elif reste == 0 or semis.get("levee_notee"):
            detail = "levé"
        elif semis.get("ou_en_est") == "récolte déjà notée":
            detail = semis["ou_en_est"]
        else:
            detail = "non levés encore"
        ou = f" ({semis['parcelle']})" if semis.get("parcelle") else ""
        listes["pleine_terre"].append((str(semis.get("date_semis") or ""),
                                       f"- {nom(semis)}{ou}, semé le {_jour_court(semis.get('date_semis'))} : {detail}"))

    return {cle: [ligne for _, ligne in sorted(v, key=lambda f: f[0], reverse=True)] for cle, v in listes.items()}


def semis_a_repiquer(lots: list[dict]) -> list[str]:
    """Les semis levés en pépinière pas encore en godet : les seuls qui se repiquent."""
    return _semis_tries(lots, [])["a_repiquer"]


def recap_des_semis(lots: list[dict], pleine_terre: list[dict]) -> str:
    """[US-342] Les semis en cours, chiffrés par l'application : levés à repiquer, godets à planter, pas encore
    levés, pleine terre. Pas de total. Texte brut : le panneau ne met pas en forme."""
    listes = _semis_tries(lots, pleine_terre)
    if not any(listes.values()):
        return "Aucun semis en cours."

    def bloc(titre: str, cle: str, vide: str = "") -> str:
        return "\n".join([titre, *listes[cle]]) if listes[cle] else vide

    blocs = [bloc("À repiquer (levés, pas encore en godet) :", "a_repiquer", "Aucun semis levé à repiquer."),
             bloc("Godets pas encore plantés :", "godets", "Aucun godet en attente de plantation."),
             bloc("Pas encore levés, en pépinière :", "non_leves"),
             bloc("En pleine terre (ne se repique pas) :", "pleine_terre")]
    return "\n\n".join(b for b in blocs if b)


def reponse_sur_les_graines(lots: list[dict], pleine_terre: list[dict]) -> str:
    """« Me reste-t-il des graines ? » : aucun stock de graines n'est tenu ; on propose les semis pas encore levés
    (porteur, 23/12/2026)."""
    listes = _semis_tries(lots, pleine_terre)
    non_leves = len(listes["non_leves"]) + sum(1 for x in listes["pleine_terre"] if "non levés encore" in x)
    tete = ("L'application ne tient pas de stock de graines : je ne peux pas te dire ce qu'il reste dans tes sachets, "
            "seulement ce que tu as semé.")
    if not non_leves:
        return f"{tete}\nAucun semis en attente de levée."
    return f"{tete}\nDes semis n'ont pas encore levé ({non_leves}) : veux-tu que je te les liste ?"
