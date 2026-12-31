"""tools/rejouer_saison.py — Rejoue avec Gaston les 135 gestes imposés de la saison 2026, et les fait juger.

    python tools/rejouer_saison.py --verifier                 # l'attendu écrit seul par l'application : 0 appel de modèle
    python tools/rejouer_saison.py --simule                   # fiches sans faute, écrites par l'application (US-394) : 0 appel
    python tools/rejouer_saison.py --simule --ancien          # Gaston d'aujourd'hui, modèle et juge factices : 0 appel
    python tools/rejouer_saison.py --dry-run --passages 1     # le volume et le coût : 0 appel
    python tools/rejouer_saison.py --passages 1 --accord N    # le vrai rejeu, N = volume annoncé
    python tools/rejouer_saison.py --etapes 1-10 --accord N   # une partie (les étapes d'avant sont écrites sans Gaston)

Tout s'écrit dans un potager jetable de la base de TEST, remis à zéro à chaque passage. Sorties : `rapports_evaluation/`.
Code de sortie : 0 seuils atteints, 1 sinon, 2 si le rejeu ne peut pas partir ou s'est interrompu.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
from contextlib import ExitStack, contextmanager
from dataclasses import replace
from datetime import date, datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))
os.environ["APP_ENV"] = "test"   # jamais la base de dev, quel que soit le terminal

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, OSError):
    pass

from tools.jeu_evaluation import conditions, etat_code, saison  # noqa: E402

SIMULATION_FICHE = ("fiches composées d'après les attendus, puis contrôles, accord au bouton et écriture de l'application "
                    "(US-394) : cela prouve que l'application sait écrire, pas que le modèle sait lire")
SIMULATION_GASTON = "Gaston factice « parfait », juge factice toujours content : seul le contrôle du code compte"

NOM_POTAGER = "Démo Gaston (rejeu saison 2026)"
MODELE, MODELE_JUGE = "mistral/mistral-small-2603", "mistral/mistral-large-2512"
JOUR = date(2026, 11, 30)   # tous les gestes sont alors passés, et le bilan se pose le bon jour
#: Estimations, pas des mesures : messages par étape × appels par message, jetons par appel.
MESSAGES_PAR_ETAPE, APPELS_PAR_MESSAGE = 1.6, 2.5
#: Le plafond accepté dépasse l'estimation : un rejeu coupé en route serait payé pour rien.
MARGE_GASTON, MARGE_JUGE = 1.3, 1.1
JETONS_GASTON, JETONS_JUGE = (12000, 150), (2500, 100)
TYPES_DE_TEXTE = ("agent", "compagnon", "parsing", "question", "synthese", "classification", "analyse")


class VolumeDepasseError(RuntimeError):
    """Le volume accepté est atteint : aucun appel de plus."""


class Compteur:
    def __init__(self, plafond: int):
        self.plafond, self.appels, self.jetons = plafond, 0, [0, 0]
        self.outils: list[str] = []

    def suivre(self, appeler):
        """Compte chaque appel payant et s'arrête au volume accepté."""
        def suivi(*a, **k):
            if self.appels >= self.plafond:
                raise VolumeDepasseError(f"volume accepté atteint ({self.plafond} appels)")
            self.appels += 1
            r = appeler(*a, **k)
            self.jetons[0] += int(getattr(r, "tokens_in", 0) or 0)
            self.jetons[1] += int(getattr(r, "tokens_out", 0) or 0)
            self.outils += resultats_d_outils(k.get("historique"))
            self.outils += [f"{x.nom}({x.arguments})" for x in getattr(r, "appels", ()) or ()]
            return r
        return suivi

    def vider_outils(self) -> list[str]:
        outils, self.outils = list(dict.fromkeys(self.outils)), []   # un résultat revient à chaque appel du tour
        return outils


def resultats_d_outils(historique) -> list[str]:
    """Ce que les outils ont rendu depuis la dernière phrase du jardinier : sans eux, ni le juge ni le journal ne
    savent si Gaston a lu, ou inventé."""
    messages = list(historique or ())
    debut = max((i for i, m in enumerate(messages) if m.get("role") == "user"), default=len(messages))
    return [f"rendu : {m.get('content')}" for m in messages[debut:] if m.get("role") == "tool"]


class GastonParfait:
    """Le modèle factice de `--simule` : il demande le bon outil, un geste par message. Ce que l'application refuse
    alors, aucun modèle ne le réussira : c'est le plafond de Gaston aujourd'hui, mesuré sans un appel."""

    #: Les gestes que `proposer_geste` accepte se lisent dans son schéma, jamais ici.
    def __init__(self):
        from app.services.compagnon import boucle

        geste = next(s["function"] for s in boucle.schemas_des_outils() if s["function"]["name"] == "proposer_geste")
        self.types = set(geste["parameters"]["properties"]["type"]["enum"])
        self.etape, self.manquants, self.essais = None, lambda: [], {}
        self.outils: list[str] = []

    def ouvrir(self, etape, manquants) -> None:
        """`manquants()` : les effets de l'étape qui ne sont pas encore écrits."""
        self.etape, self.manquants, self.essais = etape, manquants, {}

    def vider_outils(self) -> list[str]:
        outils, self.outils = list(dict.fromkeys(self.outils)), []
        return outils

    def _appel(self, e: dict, i: int):
        from llm.passerelle import AppelOutil

        if e["action"] == "creer_parcelle":
            arguments = {"nom": e["parcelle"]}
            if e.get("superficie_m2"):
                arguments["superficie_m2"] = e["superficie_m2"]
            if e.get("pepiniere"):
                arguments |= {"est_pepiniere": True, "type_pepiniere": e["pepiniere"]}
            return AppelOutil("proposer_commande", {"commande": "parcelle ajouter", "arguments": arguments,
                                                    "phrase": self.etape.message}, id=f"f{i}")
        if e["action"] not in self.types:
            return None
        arguments = {"verbe_du_jardinier": {"semis": "semer", "plantation": "planter"}.get(e["action"], "autre"),
                     "type": e["action"], "etat_du_geste": "fait", "date": e["date"]}
        arguments |= {c: e[c] for c in ("culture", "variete", "quantite", "unite", "poids_kg", "parcelle") if e.get(c) is not None}
        if e["action"] == "observation":
            arguments["note"] = self.etape.message
            if e.get("culture_appli"):
                arguments["culture"] = e["culture_appli"]
        return AppelOutil("proposer_geste", arguments, id=f"f{i}")

    def __call__(self, *_a, appel_type="compagnon", historique=None, **_k):
        from llm.passerelle import ReponseOutils

        appel = None
        self.outils += resultats_d_outils(historique)
        if self.etape is not None and (historique or [{}])[-1].get("role") == "user":
            for i, e in enumerate(self.manquants()):
                if self.essais.get(str(e), 0) < 2 and (appel := self._appel(e, i)) is not None:
                    self.essais[str(e)] = self.essais.get(str(e), 0) + 1
                    break
        return ReponseOutils(texte="" if appel else "D'accord.", modele="factice", appel_type=appel_type,
                             appels=(appel,) if appel else ())


def volume(n: int, passages: int) -> dict:
    from tools.evaluer_compagnon import TARIFS

    gaston = round(n * passages * MESSAGES_PAR_ETAPE * APPELS_PAR_MESSAGE)
    juge = n * passages
    cout = sum(v * (j[0] * TARIFS[m][0] + j[1] * TARIFS[m][1]) / 1e6
               for v, j, m in ((gaston, JETONS_GASTON, MODELE), (juge, JETONS_JUGE, MODELE_JUGE)))
    return {"gaston": gaston, "juge": juge, "cout": cout,
            "total": math.ceil(gaston * MARGE_GASTON) + math.ceil(juge * MARGE_JUGE)}


def lire_etapes(texte: str) -> tuple[int, int]:
    debut, _, fin = texte.partition("-")
    a, b = int(debut), int(fin or debut)
    if not 1 <= a <= b <= saison.NB_ETAPES:
        raise argparse.ArgumentTypeError(f"étapes entre 1 et {saison.NB_ETAPES}, par exemple 1-10")
    return a, b


def preparer_potager(mode: str):
    """Le potager du rejeu, vide, propre à chaque mode (réel, simulé, vérification) : ils ne se gênent pas. `creer_ou_reinitialiser` refuse toute base dont le nom ne contient pas « test »."""
    from app.services import mode_test
    from app.services.context import TenantContext
    from database.db import SessionLocal, tenant_scope
    from tools.creer_potager_test_neuf import creer_ou_reinitialiser

    db = SessionLocal()
    try:
        p = creer_ou_reinitialiser(db, email=f"saison-2026-{mode}@example.invalid", nom_potager=f"{NOM_POTAGER} {mode}",
                                   ville={"ville": "Pontoise", "latitude": 49.05, "longitude": 2.1, "altitude": 48.0})
        with tenant_scope(p.potager_id):   # la parcelle posée par défaut n'est pas du scénario
            mode_test.remettre_a_zero(db, p.potager_id)
    finally:
        db.close()
    return TenantContext(user_id=p.utilisateur_id, potager_id=p.potager_id, role="owner"), SessionLocal


@contextmanager
def gaston_branche(compteur: Compteur, parfait: "GastonParfait | None" = None):
    """Gaston comme en production (`COMPAGNON_MOTEUR=capacites`), sur un seul modèle, chaque appel compté."""
    from app import config
    from llm import passerelle
    from tools.jeu_evaluation.patience import Patience

    anciens = (config.COMPAGNON_MOTEUR, dict(passerelle.GROQ_MODELE_PAR_TYPE), passerelle.appeler_chat_outils,
               passerelle.appeler_chat)
    config.COMPAGNON_MOTEUR = config.COMPAGNON_MOTEUR_CAPACITES
    if parfait is not None:
        passerelle.appeler_chat_outils = passerelle.appeler_chat = parfait
    else:
        for t in TYPES_DE_TEXTE:
            passerelle.GROQ_MODELE_PAR_TYPE[t] = MODELE
        passerelle.appeler_chat_outils = Patience(compteur.suivre(anciens[2]))
        passerelle.appeler_chat = Patience(compteur.suivre(anciens[3]))
    passerelle.reinitialiser_capacites_outils()
    try:
        yield anciens[3]
    finally:
        config.COMPAGNON_MOTEUR = anciens[0]
        passerelle.GROQ_MODELE_PAR_TYPE.clear()
        passerelle.GROQ_MODELE_PAR_TYPE.update(anciens[1])
        passerelle.appeler_chat_outils, passerelle.appeler_chat = anciens[2], anciens[3]
        passerelle.reinitialiser_capacites_outils()


def juge_reel(ctx, compteur: Compteur, appeler_chat):
    """Le juge du jeu d'évaluation, à la même température, compté à part de Gaston."""
    from llm import passerelle
    from tools.jeu_evaluation.juge import TEMPERATURE_JUGE, jetons_max_juge
    from tools.jeu_evaluation.patience import Patience

    suivi = Patience(compteur.suivre(appeler_chat))

    def appeler(prompt_fixe: str, message: str):
        ancien = passerelle.GROQ_MODELE_PAR_TYPE[passerelle.TYPE_SYNTHESE]
        passerelle.GROQ_MODELE_PAR_TYPE[passerelle.TYPE_SYNTHESE] = MODELE_JUGE
        try:
            r = suivi(appel_type=passerelle.TYPE_SYNTHESE, ctx=ctx, prompt_fixe=prompt_fixe, message_utilisateur=message,
                      max_tokens=jetons_max_juge(MODELE_JUGE), temperature=TEMPERATURE_JUGE, reasoning=False)
        finally:
            passerelle.GROQ_MODELE_PAR_TYPE[passerelle.TYPE_SYNTHESE] = ancien
        return r.texte, r.tokens_in, r.tokens_out

    return appeler


def juge_factice(_grille: str, _message: str):
    return ('{"bonne_reponse": true, "intention_manquee": false, "invention": false, "hors_sujet": false, '
            '"raison": "juge factice"}', 0, 0)


def cle_de_mesure() -> str:
    """`MISTRAL_API_KEY_MESURE` vit dans `.env.dev` ; elle doit rester distincte de la clé de l'application."""
    from dotenv import dotenv_values
    from tools import evaluer_dialogues as ed

    dev = dotenv_values(RACINE / ".env.dev")
    env = {ed.VARIABLE_CLE_MESURE: os.environ.get(ed.VARIABLE_CLE_MESURE) or dev.get(ed.VARIABLE_CLE_MESURE) or ""}
    return ed.cle_de_mesure(env, cle_du_bot=dev.get("MISTRAL_API_KEY") or "")


def verifier(etapes) -> int:
    """L'attendu des 135 étapes, écrit par l'application sans Gaston : prouve que le scénario tient debout."""
    with conditions.figees(JOUR):
        ctx, session = preparer_potager("verification")
        potager, kg = saison.Potager(ctx, session), {}
        defauts, connus = [], 0
        for etape in etapes:
            avant, erreur = potager.photo(), ""
            try:
                potager.ecrire(etape.etat or etape.effets, etape.message)
            except saison.RemiseDAplombError as e:
                erreur = str(e)
            apres = potager.photo()
            if etape.deja_terminee:   # [US-392 / CA13] elle le dit, avec la date, et n'écrit rien
                if apres != avant:
                    defauts.append(f"étape {etape.n} : une fin en double est écrite")
                elif saison._jour_dit(etape.deja_terminee) not in erreur:
                    if not etape.refus_connu:
                        defauts.append(f"étape {etape.n} : la date de fin n'est pas dite ({erreur})")
                    else:
                        print(f"ℹ️ étape {etape.n} : {etape.refus_connu}")
                        connus += 1
                continue
            if erreur:
                if etape.refus_connu:
                    print(f"ℹ️ étape {etape.n} : refusée par l'application, connu ({etape.refus_connu})")
                    connus += 1
                else:
                    defauts.append(f"étape {etape.n} : {erreur}")
                continue
            controle = saison.rapprocher_etape(replace(etape, effets=etape.etat) if etape.etat else etape,
                                               potager.changements(avant, apres), potager)
            defauts += [f"étape {etape.n} : {m}" for m in controle.motifs]
            defauts += controler_vu(etape, potager)
            if {"recolte", "fin_culture"} <= {e["action"] for e in etape.effets} \
                    and potager.boutons_derniere(nouvelles_recoltes(avant, apres)):   # [US-392 / CA14]
                defauts.append(f"étape {etape.n} : « C'était la dernière » proposé alors que la fin est dite")
        for g in potager.photo()["gestes"].values():
            if g["action"] == "recolte" and g["unite"] == "kg":
                kg[g["culture"]] = kg.get(g["culture"], 0) + g["quantite"]
    print("".join(f"❌ {d}\n" for d in defauts)
          + f"Saison : {len(etapes)} étapes, {connus} écart(s) connu(s), {len(defauts)} défaut(s). Récoltes pesées : "
          + ", ".join(f"{c} {q:g}" for c, q in kg.items()))
    return 1 if defauts else 0


def nouvelles_recoltes(avant: dict, apres: dict) -> list[int]:
    return [i for i, g in apres["gestes"].items() if i not in avant["gestes"] and g["action"] == "recolte"]


def controler_vu(etape, potager) -> list[str]:
    """[US-392 / CA12] Ce que le jardinier voit de la culture après l'étape."""
    if not etape.vu:
        return []
    dit = potager.dit_du_plan(etape.vu["culture"], etape.jour)
    return [] if dit == etape.vu["dit"] else [f"étape {etape.n} : {etape.vu['culture']} « {dit} » au lieu de « {etape.vu['dit']} »"]


def verifier_recoltes() -> int:
    """[US-392 / CA16] Les règles de récolte que la saison ne montre pas, dans un potager vide, sans Gaston."""
    defauts, etapes = [], saison.charger_recoltes()
    with conditions.figees(JOUR):
        ctx, session = preparer_potager("recoltes")
        potager = saison.Potager(ctx, session)
        for etape, d in etapes:
            avant = potager.photo()
            try:
                potager.ecrire(etape.effets, etape.message)
            except saison.RemiseDAplombError as e:
                defauts.append(f"étape {etape.n} : {e}")
                continue
            apres = potager.photo()
            defauts += [f"étape {etape.n} : {m}" for m in saison.rapprocher_etape(etape, potager.changements(avant, apres), potager).motifs]
            boutons = potager.boutons_derniere(nouvelles_recoltes(avant, apres))
            if "bouton" in d and bool(boutons) is not d["bouton"]:
                defauts.append(f"étape {etape.n} : bouton « C'était la dernière » {'absent' if d['bouton'] else 'en trop'}")
            elif d.get("appuyer"):
                premier, second = (potager.toucher_derniere(boutons[0]["evenement_id"]) for _ in range(2))
                if premier["deja"] or not second["deja"]:
                    defauts.append(f"étape {etape.n} : la fin doit s'écrire au premier appui, et à lui seul")
            defauts += controler_vu(etape, potager)
            if d.get("a_clore") and potager.est_a_clore(d["a_clore"]["culture"], etape.jour) is not d["a_clore"]["oui"]:
                defauts.append(f"étape {etape.n} : {d['a_clore']['culture']} {'pas ' if d['a_clore']['oui'] else 'encore '}« à clore »")
    print("".join(f"❌ {d}\n" for d in defauts) + f"Récoltes : {len(etapes)} étapes, {len(defauts)} défaut(s).")
    return 1 if defauts else 0


def rejouer(args, toutes, premier: int, dernier: int, plan: dict) -> int:
    import json

    from llm import contexte_appel
    from tools import evaluer_dialogues as ed

    cle = None if args.simule else cle_de_mesure()
    dossier = RACINE / "rapports_evaluation" / f"saison_{datetime.now():%Y%m%d_%H%M%S}{'_simule' if args.simule else ''}"
    dossier.mkdir(parents=True)
    code = etat_code.ecrire_etat(dossier)
    contexte_appel.demarrer_outil()
    compteur = Compteur(plan["total"])
    totaux = json.loads(saison.CORPUS.read_text(encoding="utf-8"))["totaux_kg"]
    entete = {"date du rejeu": f"{datetime.now():%d/%m/%Y %H:%M}", "Gaston": MODELE, "juge": MODELE_JUGE,
              "étapes": f"{premier} à {dernier}", "passages": args.passages, "jour simulé": JOUR.isoformat(),
              "commit": f"{code.get('commit_court')}" + ("" if code.get("copie_propre") else " + modifications locales"),
              **({"simulation": SIMULATION_GASTON if args.ancien else SIMULATION_FICHE} if args.simule else {})}
    par_fiches = args.simule and not args.ancien
    resultats: list[saison.Resultat] = []
    parfait = GastonParfait() if args.simule else None
    arret = ""

    def sauver() -> None:
        entete["appels faits"] = f"{compteur.appels} sur {plan['total']} acceptés"
        entete["jetons"] = f"{compteur.jetons[0]} en entrée, {compteur.jetons[1]} en sortie"
        if arret:
            entete["⚠️ INTERROMPU"] = arret
        if par_fiches:   # [US-394 / CA20] une étape bloquée se nomme, avec son fait
            from tools.jeu_evaluation import ecriture

            entete.update(ecriture.limites(resultats, toutes))
        (dossier / "resultats.json").write_text(saison.en_json(resultats, entete), encoding="utf-8")
        (dossier / "RAPPORT.md").write_text(saison.rapport(toutes, resultats, entete, totaux), encoding="utf-8")
        (dossier / "JOURNAL.md").write_text(saison.journal(resultats), encoding="utf-8")

    with ExitStack() as pile:
        if cle:
            pile.enter_context(ed.cle_branchee(cle))
        pile.enter_context(conditions.figees(JOUR))
        appeler_chat = pile.enter_context(gaston_branche(compteur, parfait))
        try:
            for passage in range(1, args.passages + 1):
                ctx, session = preparer_potager("simule" if args.simule else "reel")
                potager = saison.Potager(ctx, session)
                for etape in toutes[:premier - 1]:
                    potager.ecrire_etape(etape)
                if par_fiches:
                    from tools.jeu_evaluation import ecriture

                    joueur = ecriture.Joueur(ctx, potager, JOUR)
                else:
                    joueur = saison.Joueur(ctx, potager, outils=(parfait or compteur).vider_outils)
                juge = juge_factice if args.simule else juge_reel(ctx, compteur, appeler_chat)
                for etape in toutes[premier - 1:dernier]:
                    if parfait and not par_fiches:
                        avant = potager.photo()
                        parfait.ouvrir(etape, lambda e=etape, a=avant: saison.rapprocher_etape(
                            e, potager.changements(a, potager.photo()), potager).manquants)
                    r = joueur.jouer(etape, passage)
                    if compteur.appels >= compteur.plafond and not args.simule:
                        raise VolumeDepasseError(f"volume accepté atteint à l'étape {etape.n} du passage {passage}")
                    saison.juger(juge, etape, r)
                    resultats.append(r)
                    print(f"p{passage} {etape.n:>3} {saison.SIGNE[r.verdict]} {etape.message[:70]}", flush=True)
                    sauver()   # rien n'est perdu si le rejeu s'arrête
        except (VolumeDepasseError, saison.RemiseDAplombError) as e:
            arret = str(e)
            print(f"⚠️ Rejeu interrompu : {e}")
        sauver()
    print(f"\nRapport : {dossier / 'RAPPORT.md'}\nJournal : {dossier / 'JOURNAL.md'}")
    if arret:
        return 2
    return 0 if saison.bilan(resultats)["franchie"] else 1


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Rejoue la saison 2026 avec Gaston, dans un potager jetable")
    p.add_argument("--verifier", action="store_true", help="écrit l'attendu sans Gaston ni juge : 0 appel")
    p.add_argument("--simule", action="store_true", help="modèle et juge factices : 0 appel")
    p.add_argument("--ancien", action="store_true", help="avec --simule : le chemin actuel de Gaston (73 %% au 30/12)")
    p.add_argument("--dry-run", action="store_true", help="annonce le volume et le coût : 0 appel")
    p.add_argument("--passages", type=int, default=1)
    p.add_argument("--etapes", type=lire_etapes, default=(1, saison.NB_ETAPES), help="par exemple 1-10")
    p.add_argument("--accord", type=int, help="le volume annoncé par --dry-run, accepté par le porteur")
    args = p.parse_args(argv)
    if args.passages < 1:
        p.error("au moins un passage")
    toutes = saison.charger()
    if args.verifier:
        return verifier(toutes) | verifier_recoltes()
    premier, dernier = args.etapes
    plan = volume(dernier - premier + 1, args.passages)
    if not args.simule:
        print(f"Gaston : {MODELE} · juge : {MODELE_JUGE}\nÉtapes {premier} à {dernier} × {args.passages} passage(s)\n"
              f"Volume annoncé : {plan['total']} appels au plus (attendus : ≈ {plan['gaston']} pour Gaston, {plan['juge']} pour le juge) · "
              f"coût estimé ≈ {plan['cout']:.2f} $")
        if args.dry_run:
            return 0
        if args.accord != plan["total"]:
            print(f"Rien n'est lancé : il faut l'accord du porteur, puis --accord {plan['total']}.")
            return 2
    return rejouer(args, toutes, premier, dernier, plan)


if __name__ == "__main__":
    sys.exit(main())
