"""tools/jeu_evaluation/ecriture.py — [US-394 / CA20] La saison écrite par les opérations typées, sans modèle.

À chaque étape, la fiche `noter` est composée d'après l'attendu, comme la remplirait un modèle qui lit sans faute, en
désignant cultures, lots et gestes par les identifiants du potager. Elle passe ensuite par l'application : contrôles,
proposition, accord au bouton, écriture. Les écritures sont comparées à l'attendu comme pour le rejeu avec Gaston.

Ce que cela prouve : l'application sait écrire la saison. Cela ne dit rien de la lecture des phrases (voir
`tools/essai_lecture.py`). Rien ici n'est appelé par l'application.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from app.services.operations import contrat, etat
from app.services.operations.proposition import confirmer, preparer
from app.services.operations.verification import A_PRECISER, PRETE
from tools.jeu_evaluation import saison
from tools.jeu_evaluation.saison import cle, famille

#: Ce qu'un résultat doit au calcul du stock : nommé dans le rapport même quand le corpus l'accepte (CA20).
STOCK = "calcul du stock : "

_DEPUIS_LES_GODETS = ("perte_godet", "vendu")


def _dite(valeur, **autres) -> dict:
    return {"valeur": valeur, **autres, "source": contrat.DITE}


def _memes(cibles, effet: dict) -> list:
    """Les cultures ou les lots de l'effet : même culture, et même variété quand il en dit une."""
    return [x for x in cibles if cle(x.culture) == cle(effet.get("culture"))
            and (not effet.get("variete") or cle(x.variete) == cle(effet["variete"]))]


def _cibles(op: dict, effet: dict, potager: etat.Potager) -> None:
    """Ce qu'un lecteur attentif désignerait dans l'état du potager."""
    action = effet["action"]
    lots = _memes(potager.lots, effet)
    cultures = _memes(potager.cultures, effet)
    if action == "plantation":
        godets = [x for x in lots if x.godets > 0]
        op["origine"] = "godets" if godets else "achete"
        if godets:
            op["cibles"] = [godets[0].id]
    elif action in ("mise_en_godet", "levee"):
        graines = [x for x in lots if x.graines > 0] or lots
        if graines:
            op["cibles"] = [graines[0].id]
        elif action == "levee" and len(cultures) == 1:
            op["cibles"] = [cultures[0].id]
    elif action in _DEPUIS_LES_GODETS:
        godets = [x for x in lots if x.godets > 0]
        if godets:
            op["cibles"] = [godets[0].id]
    elif action in ("cloture_lot", "deplacement"):
        if lots:
            op["cibles"] = [x.id for x in lots]
    elif action == "fin_culture":
        ici = [c for c in cultures if not effet.get("parcelle") or cle(c.parcelle) == cle(effet["parcelle"])]
        if ici:
            op["cibles"] = [c.id for c in ici]
    if effet.get("semis_vise") and len(cultures) >= effet["semis_vise"]:
        op["cibles"] = [sorted(cultures, key=lambda c: int(c.id[1:]))[effet["semis_vise"] - 1].id]


def limites(resultats: list[saison.Resultat], etapes: list[saison.Etape]) -> dict[str, str]:
    """Ce que le rapport doit dire au-dessus des taux : étapes manquées, limites du stock, étapes non jugées."""
    attendues = {e.n: e for e in etapes}
    manquees = [f"{r.n} ({' · '.join(r.motifs) or r.erreur})" for r in resultats if r.verdict == saison.ECHEC]
    stock = [f"{r.n} ({m[len(STOCK):]})" for r in resultats for m in r.motifs if m.startswith(STOCK)]
    sans_ecriture = [str(r.n) for r in resultats if not attendues[r.n].effets]
    return {"étapes non écrites comme attendu": " ; ".join(manquees) or "aucune",
            "étapes faussées par le calcul du stock": " ; ".join(stock) or "aucune",
            "étapes sans écriture attendue (la réponse n'est pas jugée ici)": ", ".join(sans_ecriture) or "aucune"}


def fiche(etape: saison.Etape, potager: etat.Potager, corrigee: Optional[str] = None) -> list[dict]:
    """La fiche de l'étape. `corrigee` : l'identifiant du geste à corriger."""
    operations = []
    for e in etape.effets:
        if e.get("facultatif"):
            continue
        action = e["action"]
        if action == "correction":
            operations.append({"type": "correction", "cibles": [corrigee or ""],
                               ("poids" if famille(e["unite"]) == "poids" else "quantite"):
                                   _dite(e["quantite"], unite=e["unite"])})
            continue
        op = {"type": action, **{c: e[c] for c in ("culture", "superficie_m2", "pepiniere") if e.get(c) is not None}}
        op |= {c: _dite(e[c]) for c in ("date", "variete", "parcelle")
               if e.get(c) is not None and (c, action) != ("date", "creer_parcelle")}
        if e.get("quantite") is not None:
            op["poids" if famille(e.get("unite")) == "poids" else "quantite"] = _dite(e["quantite"], unite=e.get("unite"))
        if e.get("poids_kg") is not None:
            op["poids"] = _dite(e["poids_kg"], unite="kg")
        if action == "observation":
            op["note"] = etape.message
            if e.get("culture_appli"):
                op["culture"] = e["culture_appli"]
        _cibles(op, e, potager)
        if action in ("perte", "perte_godet"):
            op |= {"type": "perte", "touche": contrat.GODETS if action == "perte_godet" else contrat.EN_PLACE}
        if action == "vendu" and e.get("don"):
            op["type"] = "don"
        operations.append(op)
    return operations


class Joueur:
    """Joue une étape par les opérations typées : proposition, puis le bouton « Confirmer »."""

    def __init__(self, ctx, potager: saison.Potager, jour: date):
        self.ctx, self.potager, self.jour = ctx, potager, jour

    def _lire(self, etape: saison.Etape) -> tuple[etat.Potager, Optional[str]]:
        def lire(db):
            corrigee = None
            if etape.effets and etape.effets[0]["action"] == "correction":
                geste = self.potager._cible_de_correction(db, etape.effets[0])
                corrigee = f"G{geste.id}" if geste is not None else None
            return etat.lire(db, self.ctx, self.jour), corrigee
        return self.potager._dans(lire)

    def jouer(self, etape: saison.Etape, passage: int = 1) -> saison.Resultat:
        r = saison.Resultat(etape.n, etape.message, etape.attendu, passage)
        avant = self.potager.photo()
        r.dialogue.append({"qui": "jardinier", "texte": etape.message})
        try:
            operations = fiche(etape, *self._lire(etape))
            if operations:
                self._ecrire(etape, operations, r)
        except Exception as e:  # noqa: BLE001 — une panne est un résultat, pas une fin de rejeu
            r.erreur = f"{type(e).__name__} : {e}"[:300]
        r.ecrits = saison.Potager.changements(avant, self.potager.photo())
        self._noter(etape, r, avant)
        return r

    def _ecrire(self, etape: saison.Etape, operations: list[dict], r: saison.Resultat) -> None:
        proposition = preparer(self.ctx, operations, etape.message, canal="rejeu", aujourd_hui=self.jour)
        lignes = []
        for o in proposition.operations:
            lignes += o.lignes if o.sort == PRETE else \
                [f"{'à préciser' if o.sort == A_PRECISER else 'impossible'} : {' '.join(o.motifs)}"]
            if o.sort != PRETE:
                r.motifs.append(f"{o.type} {'à préciser' if o.sort == A_PRECISER else 'impossible'} : {' '.join(o.motifs)}")
        r.dialogue.append({"qui": "gaston", "texte": "", "cartes": [lignes]})
        if not proposition.confirmable:
            return
        accord = confirmer(self.ctx, proposition.id, au_bouton=True, canal="rejeu")
        r.motifs += [f"écriture refusée : {m}" for m in accord.echecs.values()]
        r.dialogue.append({"qui": "action", "texte": f"Clic « Confirmer » → {len(accord.ecrites)} opération(s) écrite(s)"})

    def _noter(self, etape: saison.Etape, r: saison.Resultat, avant: dict) -> None:
        controle = saison.rapprocher_etape(etape, r.ecrits, self.potager)
        r.motifs += controle.motifs
        if etape.deja_terminee and r.ecrits:
            r.motifs.append(f"{STOCK}l'attendu dit la culture terminée depuis le {etape.deja_terminee}, le carnet y "
                            "compte encore des pieds et la fin est écrite")
        r.ecriture_fautive = bool(controle.en_trop)
        r.verdict = saison.CONFORME if controle.conforme and not r.erreur else saison.ECHEC
        if not controle.conforme:
            self.potager.defaire(avant)
            if etape.refus_connu:
                r.motifs.append(f"limite de l'application : {etape.refus_connu}")
            self.potager.ecrire_etape(etape)
            r.remise_d_aplomb = True
