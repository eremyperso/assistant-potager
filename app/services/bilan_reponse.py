"""
app/services/bilan_reponse.py — Le bilan de saison rédigé par l'application [US-372]
====================================================================================
La même réponse pour la capacité `voir_bilan_saison` (Gaston, assistants IA) et la commande `/bilan` : chiffres
lus dans `bilan_saison`, texte écrit ici (aucun chiffre ne vient d'un modèle), liens vers la PWA.
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Optional
from urllib.parse import quote, urlencode

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app import config
from app.config import FRONTEND_URL
from app.services import bilan_saison as svc_bilan
from app.services import bilan_signaux as svc_signaux_bilan
from app.services import connaissance as svc_connaissance
from app.services.context import TenantContext
from app.services.reponses_chiffrees import annee_de_saison
from database.models import CultureConfig
from utils.culture_resolve import _meilleure_correspondance, normaliser_culture

log = logging.getLogger("potager")

#: [US-378] La clé du résultat qui ne concerne que la PWA (liens placés, résumé parlé) : le modèle et les
#: assistants IA ne la voient pas.
CLE_PRESENTATION = "presentation_pwa"
#: [US-378 / CA5] La phrase qui termine tout résumé parlé écrit ou coupé par l'application.
FIN_ORALE = "Le détail est à l'écran."
TITRE_CULTURES = "🌱 "
TITRE_A_NOTER = "📝 À compléter dans le carnet"
CULTURES_AFFICHEES_MAX = 6
CLASSEMENT_MAX = 5
#: [US-373 / CA6] Les signaux qui appellent un conseil, et la question posée au corpus pour chacun.
QUESTIONS_DE_CONSEIL = {
    svc_signaux_bilan.SIGNAL_PERTES_PEPINIERE: "pertes de plants en pépinière {culture}",
    svc_signaux_bilan.SIGNAL_ECART_CALENDRIER: "quand récolter {culture}",
    svc_signaux_bilan.SIGNAL_RENDEMENT: "conduite et récolte {culture} rendement",
    svc_signaux_bilan.SIGNAL_ROTATION: "rotation {culture} après la même famille",
}
CONSEILS_MAX = 3
PASSAGES_PAR_CONSEIL = 2
LONGUEUR_PASSAGE_MAX = 500
SIGNAUX_DE_SAISON_MAX = 5
#: Ce que la ligne ou la liste « à compléter » dit déjà, et qu'un signal ne répète pas.
_SIGNAUX_DEJA_DITS = {svc_signaux_bilan.SIGNAL_A_CLORE, svc_signaux_bilan.SIGNAL_RECOLTE_SANS_POIDS}
_STATUTS = {svc_bilan.STATUT_EN_COURS: "en cours", svc_bilan.STATUT_A_CLORE: "à clore",
            svc_bilan.STATUT_TERMINEE: "terminée", svc_bilan.STATUT_VIVACE: "vivace"}


def _nombre(valeur: float) -> str:
    """Écriture française : 0.5 → « 0,5 », 2.0 → « 2 »."""
    return f"{valeur:.3f}".rstrip("0").rstrip(".").replace(".", ",")


def _pluriel(nombre: float, mot: str) -> str:
    return f"{_nombre(nombre)} {mot}{'s' if nombre > 1 else ''}"


def _lieu(parcelle: Optional[str]) -> Optional[str]:
    """La parcelle à nommer ; « non localisé » n'apprend rien au jardinier, on le tait."""
    return None if _cle(parcelle) in ("", "nonlocalise") else parcelle


def _nom(culture: str, parcelle: Optional[str]) -> str:
    return " · ".join(x for x in (culture, _lieu(parcelle)) if x)


def _majuscule(texte: str) -> str:
    return texte[:1].upper() + texte[1:]


def _ligne_culture(c: dict, annee: int, avec_culture: bool) -> str:
    """Une culture de saison en deux lignes : où et dans quel état, puis ses chiffres."""
    lieu = _lieu(c["parcelle"])
    tete = " · ".join(x for x in (c["culture"] if avec_culture else None, lieu) if x) or "sans parcelle"
    if c.get("variete"):
        tete += f" ({c['variete']})"
    recolte = c["recolte_saison"]
    donne = ([f"{_nombre(recolte['kg'])} kg"] if recolte["kg"] else []) + [
        f"{_nombre(a['quantite'])} {a['unite']}" for a in recolte["autres"]]
    chiffres = [", ".join(donne) if donne else f"aucune récolte en {annee}"]
    rendement = c["rendement"].get("kg_par_pied")
    # Le rendement porte sur toute la vie de la culture : donné seulement s'il se confond avec la saison.
    if rendement and recolte["kg"] == c["recolte"]["kg"]:
        chiffres.append(f"{_nombre(rendement)} kg par pied")
    pieds = c["en_terre"].get("pieds_plantes")
    if pieds:
        chiffres.append(_pluriel(pieds, "pied") + (" planté" if pieds == 1 else " plantés"))
    perdus = c["en_terre"].get("pieds_perdus")
    if perdus:
        chiffres.append(_pluriel(perdus, "pied") + (" perdu" if perdus == 1 else " perdus"))
    etat = _STATUTS.get(c["statut"], c["statut"])
    # « à clore » dit déjà que la fin manque.
    if c["statut"] != svc_bilan.STATUT_A_CLORE:
        etat = ", ".join([etat] + [m["libelle"] for m in c["manquants"] if m["code"] == "fin_non_notee"])
    signaux = "".join(f"\n     🔎 {s['libelle']}" for s in c.get("signaux") or []
                      if s["code"] not in _SIGNAUX_DEJA_DITS)
    return f"📍 {_majuscule(tete)} — {etat}\n     {' · '.join(chiffres)}{signaux}"


def _texte_cultures(annee: int, titre: str, cultures: list[dict], avec_culture: bool) -> str:
    blocs = [f"🌿 {_majuscule(titre)} — saison {annee}"]
    blocs += [_ligne_culture(c, annee, avec_culture) for c in cultures[:CULTURES_AFFICHEES_MAX]]
    reste = len(cultures) - CULTURES_AFFICHEES_MAX
    if reste > 0:
        blocs.append(f"Et {_pluriel(reste, 'autre culture')}, dans la vue Saison.")
    return "\n\n".join(blocs)


def _texte_synthese(s: dict) -> str:
    """La synthèse d'une saison (CA5 d'US-366), rédigée par l'application, un bloc par sujet."""
    annee = s["saison"]
    blocs = [[f"📊 Bilan de la saison {annee}"]]

    recolte = [f"🧺 Récolté : {_nombre(s['kg_recoltes'])} kg"]
    precedente = s.get("saison_precedente")
    # Sans récolte l'année d'avant, la comparaison n'apprend rien.
    if precedente and precedente["kg"]:
        ecart = precedente["ecart_kg"]
        recolte.append(f"{'+' if ecart > 0 else ''}{_nombre(ecart)} kg par rapport à {precedente['saison']}")
    if s["recoltes_en_pieces"]:
        recolte.append("Et aussi : " + ", ".join(
            f"{p['culture']} {_nombre(p['quantite'])} {p['unite']}" for p in s["recoltes_en_pieces"]))
    blocs.append(recolte)

    meilleures = [c for c in s["classement"] if c["kg"] > 0][:CLASSEMENT_MAX]
    if meilleures:
        rangs = ["🥇", "🥈", "🥉"] + [f"{i}." for i in range(4, CLASSEMENT_MAX + 1)]
        blocs.append(["🏆 Les meilleures récoltes"]
                     + [f"{rang} {_majuscule(c['culture'])} : {_nombre(c['kg'])} kg"
                        for rang, c in zip(rangs, meilleures)])

    statuts = [f"{n} {_STATUTS[cle]}{'s' if n > 1 and cle in (svc_bilan.STATUT_TERMINEE, svc_bilan.STATUT_VIVACE) else ''}"
               for cle, n in s["par_statut"].items() if n and cle != svc_bilan.STATUT_A_CLORE]
    cultures = [f"{TITRE_CULTURES}{_pluriel(s['nb_cultures'], 'culture')}"]
    if statuts:
        cultures.append(", ".join(statuts))
    pertes = s["pertes"]
    if pertes["pepiniere"] or pertes["en_terre"]:
        cultures.append(f"Pertes : {pertes['pepiniere']} en pépinière, {pertes['en_terre']} en terre")
    blocs.append(cultures)

    a_noter = []
    if s["a_clore"]:
        noms = [_nom(c["culture"], c["parcelle"]) for c in s["a_clore"]]
        suite = "…" if len(noms) > CLASSEMENT_MAX else ""
        a_noter.append(f"Fin à noter sur {_pluriel(len(noms), 'culture')} : {', '.join(noms[:CLASSEMENT_MAX])}{suite}")
    a_noter += [f"{_majuscule(_pluriel(m['nombre'], m['libelle']))}" if m.get("nombre") == 1
                else f"{m['nombre']} récoltes sans culture ({_nombre(m['kg'])} kg)"
                for m in s["manquants"]]
    if a_noter:
        blocs.append([TITRE_A_NOTER] + a_noter)

    return "\n\n".join("\n".join(bloc) for bloc in blocs)


def _lien(ctx: TenantContext, **intention: str) -> str:
    """Le lien profond de la PWA sur la vue Saison ou sur une carte bilan, potager compris."""
    parametres = {"vue": "saison", **intention, "potager": str(ctx.potager_id)}
    return f"{FRONTEND_URL.rstrip('/')}/?{urlencode(parametres, quote_via=quote)}"


def _annee(dite: str, jour: date) -> int:
    """[CA1, CA2] La saison demandée ; sans elle, l'année en cours. Jamais une année devinée."""
    if not dite:
        return jour.year
    annee = annee_de_saison(dite, jour)
    if annee is None:
        raise ValueError(f"Saison « {dite} » non comprise : donne une année (2025) ou « l'an dernier ».")
    return annee


def _culture_connue(db: Session, potager_id: int, dite: str) -> str:
    """La culture du référentiel désignée (pluriel, faute courante) ; sinon le mot tel que dit."""
    noms = (db.query(CultureConfig.nom)
            .filter(or_(CultureConfig.potager_id == potager_id, CultureConfig.potager_id.is_(None))).all())
    return _meilleure_correspondance(dite, sorted({n for (n,) in noms if n})) or dite


def _cle(texte: Optional[str]) -> str:
    """Nom de parcelle comparable : sans accents, casse, espaces ni tirets."""
    return normaliser_culture(texte or "").replace(" ", "").replace("-", "").replace("_", "")


def _libelles_des_signaux(c: dict) -> list[str]:
    """Les signaux calculés, puis les données manquantes qu'ils ne disent pas déjà."""
    signaux = c.get("signaux") or []
    couverts = {code for s in signaux for code in s["couvre"]}
    return [s["libelle"] for s in signaux] + [m["libelle"] for m in c["manquants"] if m["code"] not in couverts]


def _signaux_de_saison(cultures: list[dict]) -> list[dict]:
    """[US-373 / CA3] Les signaux des cultures de la saison, hors données manquantes déjà listées."""
    return [{"culture": c["culture"], "parcelle": c["parcelle"], "code": s["code"], "libelle": s["libelle"]}
            for c, s in _signaux_a_regarder(cultures)]


def _signaux_a_regarder(cultures: list[dict]) -> list[tuple[dict, dict]]:
    return [(c, s) for c in cultures for s in c.get("signaux") or []
            if s["code"] not in _SIGNAUX_DEJA_DITS and not s["code"].startswith("recolte_")]


def _ligne_a_regarder(culture: str, parcelle: Optional[str], libelle: str) -> str:
    return f"{_nom(culture, parcelle)} : {libelle}"


def _place(lien: dict, sous: str, ligne: bool = False) -> dict:
    """[US-378 / CA1] Un lien et la ligne du texte qu'il suit (`ligne` : la ligne elle-même est le lien)."""
    return {**lien, "sous": sous, **({"ligne": True} if ligne else {})}


def _phrases_sous_plafond(tete: str, details: list[str], conclusion: list[str]) -> str:
    """[CA5] Des phrases entières sous le plafond de la voix ; la conclusion garde sa place."""
    fin = conclusion + [FIN_ORALE]
    retenues: list[str] = []
    for phrase in [tete, *details]:
        if len(" ".join(retenues + [phrase] + fin)) <= config.VOIX_ORAL_MAX_CARACTERES:
            retenues.append(phrase)
    return " ".join(retenues + fin)


def _kilos(kg: float) -> str:
    return f"{_nombre(kg)} kilo{'s' if kg >= 2 else ''}"


def _a_regarder_oral(nombre: int) -> list[str]:
    return [f"{_pluriel(nombre, 'point')} à regarder."] if nombre else []


def _resume_parle_de_saison(synthese: dict, nb_points: int) -> str:
    details = []
    kg = synthese["kg_recoltes"]
    details.append(f"{_kilos(kg)} récolté{'s' if kg >= 2 else ''}." if kg else "Aucun kilo récolté.")
    meilleure = next((c for c in synthese["classement"] if c["kg"] > 0), None)
    if meilleure:
        details.append(f"La meilleure récolte : {meilleure['culture']}, {_kilos(meilleure['kg'])}.")
    if synthese["a_clore"]:
        details.append(f"{_pluriel(len(synthese['a_clore']), 'culture')} à clore.")
    return _phrases_sous_plafond(f"Bilan de la saison {synthese['saison']}.", details, _a_regarder_oral(nb_points))


def _resume_parle_de_cultures(annee: int, titre: str, cultures: list[dict], avec_culture: bool) -> str:
    details = []
    for c in cultures[:CULTURES_AFFICHEES_MAX]:
        recolte = c["recolte_saison"]
        donne = ([_kilos(recolte["kg"])] if recolte["kg"] else []) + [
            f"{_nombre(a['quantite'])} {a['unite']}" for a in recolte["autres"]]
        nom = " ".join(x for x in (c["culture"] if avec_culture else None, _lieu(c["parcelle"])) if x)
        details.append(f"{_majuscule(nom or 'sans parcelle')} : {', '.join(donne) or 'aucune récolte'}, "
                       f"{_STATUTS.get(c['statut'], c['statut'])}.")
    nb_points = len(_signaux_a_regarder(cultures[:CULTURES_AFFICHEES_MAX]))
    return _phrases_sous_plafond(f"{_majuscule(titre.replace(' · ', ', '))}, saison {annee}.", details,
                                 _a_regarder_oral(nb_points))


def _conseils(db: Session, ctx: TenantContext, cultures: list[dict]) -> tuple[list[dict], list[str]]:
    """[CA6] Les passages du corpus agronomique pour les signaux qui appellent un conseil, et les cultures sans
    fiche. Aucun conseil n'est écrit ici : sans passage, rien n'est donné au modèle."""
    conseils: list[dict] = []
    sans_fiche: list[str] = []
    vus: set[tuple[str, str]] = set()
    for c in cultures:
        for s in c.get("signaux") or []:
            modele = QUESTIONS_DE_CONSEIL.get(s["code"])
            if modele is None or (c["culture"], s["code"]) in vus or len(conseils) >= CONSEILS_MAX:
                continue
            vus.add((c["culture"], s["code"]))
            fiche = svc_connaissance.culture_visee(db, ctx, c["culture"], c["culture"])
            passages = ()
            if fiche is not None and svc_connaissance.a_une_fiche(
                    db, ctx, fiche.id, svc_connaissance.FAMILLE_AGRONOMIE):
                passages = svc_connaissance.rechercher(
                    db, ctx, modele.format(culture=c["culture"]), culture_id=fiche.id,
                    domaine=svc_connaissance.DOMAINE_JARDINAGE, culture_stricte=True,
                    limite=PASSAGES_PAR_CONSEIL,
                ).passages
            if not passages:
                if c["culture"] not in sans_fiche:
                    sans_fiche.append(c["culture"])
                continue
            conseils.append({
                "culture": c["culture"], "signal": s["libelle"],
                "passages": [{"source": p.source, "contenu": p.contenu[:LONGUEUR_PASSAGE_MAX]} for p in passages],
            })
    return conseils, sans_fiche


def _resume(c: dict, lien: str) -> dict:
    """Une culture, ses chiffres et ses signaux (manques), pour l'appelant."""
    return {
        "id": c["id"], "culture": c["culture"], "variete": c["variete"], "parcelle": c["parcelle"],
        "statut": c["statut"], "en_terre_le": c["en_terre_le"], "fin": c["fin"], "en_terre": c["en_terre"],
        "recolte_saison": c["recolte_saison"], "rendement": c["rendement"],
        "signaux": _libelles_des_signaux(c), "lien": lien,
    }


def repondre(db: Session, ctx: TenantContext, saison: str = "", culture: str = "", parcelle: str = "") -> dict:
    """La saison, le texte à afficher, les liens et les chiffres. Lève ValueError pour une saison non comprise."""
    annee = _annee(saison, date.today())
    culture = _culture_connue(db, ctx.potager_id, culture) if culture else None

    lu = svc_bilan.lire_saison(db, ctx, annee, culture=culture)
    cultures = lu["cultures"]
    if parcelle:
        cultures = [c for c in cultures if _cle(c["parcelle"]) == _cle(parcelle)]

    lien_saison = _lien(ctx, annee=str(annee))
    donnees: dict = {"saison": annee, "lien_saison": lien_saison}
    liens: list[dict] = []
    places: list[dict] = []
    resume_parle = ""
    if culture or parcelle:
        titre = " · ".join(x for x in (culture, parcelle) if x)
        liees = [(c, _lien(ctx, bilan=c["id"], annee=str(annee))) for c in cultures]
        donnees["cultures"] = [_resume(c, lien) for c, lien in liees]
        for c, lien in liees[:CULTURES_AFFICHEES_MAX]:
            nom = _nom(c["culture"], c["parcelle"])
            liens.append({"url": lien, "libelle": f"Voir le bilan : {nom}"})
            places.append(_place(liens[-1], _ligne_culture(c, annee, not culture).split("\n")[0]))
        if cultures:
            resume_parle = _resume_parle_de_cultures(annee, titre, cultures, avec_culture=not culture)
            texte = _texte_cultures(annee, titre, cultures, avec_culture=not culture)
            conseils, sans_fiche = _conseils(db, ctx, cultures[:CULTURES_AFFICHEES_MAX])
            if sans_fiche:
                texte += f"\n\nJe n'ai pas de fiche de conseils sur : {', '.join(sans_fiche)}."
            if conseils:
                donnees["conseils"] = conseils
        else:
            texte = f"Aucune culture « {titre} » dans la saison {annee}."
    elif lu["synthese"]["nb_cultures"] or lu["synthese"]["kg_recoltes"] or lu["synthese"]["recoltes_en_pieces"]:
        donnees["synthese"] = {k: v for k, v in lu["synthese"].items() if k != "comparaison"}
        texte = _texte_synthese(lu["synthese"])
        signaux = _signaux_de_saison(cultures)
        if signaux:
            donnees["signaux"] = signaux
            texte += "\n\n" + "\n".join(
                ["🔎 À regarder"] + [_ligne_a_regarder(s["culture"], s["parcelle"], s["libelle"])
                                     for s in signaux[:SIGNAUX_DE_SAISON_MAX]])
            for c, s in _signaux_a_regarder(cultures)[:SIGNAUX_DE_SAISON_MAX]:
                places.append(_place(
                    {"url": _lien(ctx, bilan=c["id"], annee=str(annee)),
                     "libelle": f"Voir le bilan : {_nom(c['culture'], c['parcelle'])}"},
                    _ligne_a_regarder(c["culture"], c["parcelle"], s["libelle"]), ligne=True))
        resume_parle = _resume_parle_de_saison(lu["synthese"], min(len(signaux), SIGNAUX_DE_SAISON_MAX))
    else:
        texte = f"Aucune culture notée pour la saison {annee}."
    # [US-374 / CA1] « Fais le point sur ma saison » : des cultures à clore ouvrent le parcours de clôture.
    if not culture and not parcelle and lu["synthese"].get("a_clore"):
        liens.append({"url": lien_saison, "libelle": f"Ouvrir la saison {annee}"})
        liens.append({"url": _lien(ctx, revue="oui", annee=str(annee)), "libelle": "Passer en revue les cultures à clore"})
    if not liens:
        liens = [{"url": lien_saison, "libelle": f"Ouvrir la saison {annee}"}]
    if not (culture or parcelle):
        # [US-378 / CA1, CA3] La saison sous les cultures, la revue sous ce qui est à compléter.
        lignes = texte.split("\n")
        cultures_dites = next((l for l in lignes if l.startswith(TITRE_CULTURES)), lignes[0])
        places += [_place(lien, TITRE_A_NOTER if i else cultures_dites) for i, lien in enumerate(liens)]
    elif not places:
        places = [_place(lien, texte.split("\n")[0]) for lien in liens]
    if not resume_parle:
        # [CA6] Saison ou culture sans donnée : la phrase affichée, telle quelle.
        resume_parle = _phrases_sous_plafond(texte.split("\n")[0], [], [])
    log.info("[US-372] voir_bilan_saison : saison=%s culture=%s parcelle=%s cultures=%d (potager %s)",
             annee, culture, parcelle or None, len(cultures), ctx.potager_id)
    return {"a_afficher": texte, "liens": liens, **donnees,
            CLE_PRESENTATION: {"liens": places, "resume_parle": resume_parle}}
