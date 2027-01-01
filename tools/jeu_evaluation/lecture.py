"""tools/jeu_evaluation/lecture.py — Le modèle remplit-il la bonne fiche ? (essai de lecture, sans rien écrire)

Une phrase, l'état du potager, un outil dont chaque valeur du geste est une case : on compare la fiche rendue à l'attendu.

* **`Carnet`** : l'état du potager avant chaque étape, calculé en mémoire depuis l'attendu des étapes précédentes. Ni base,
  ni service : une erreur du modèle ne se propage donc jamais à l'étape suivante.
* **La fiche et la consigne** sont celles de l'application (`app/services/operations/contrat.py`, US-394). `aplatir` ramène une fiche,
  ancienne ou nouvelle, à une forme unique : les réponses déjà enregistrées restent notables.
* **`corriger`** : la comparaison, par le code. Elle compare des VALEURS et suit les identifiants ; elle ne retouche rien.

Rien ici n'est appelé par l'application.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta
from typing import Any, Optional

from app.services.operations import contrat
from app.services.operations.contrat import CONSIGNE, outil_noter  # noqa: F401 — ce que le modèle reçoit
from tools.jeu_evaluation import saison
from tools.jeu_evaluation.saison import _nombre, cle, famille

JUSTE, NOTE_A_RELIRE, QUESTION_A_RELIRE, QUESTION_INUTILE, PERDU, FAUX, PANNE = (
    "juste", "note à relire", "question à relire", "question inutile", "geste perdu", "fiche fausse", "panne")
SIGNE = {JUSTE: "✅", NOTE_A_RELIRE: "🔵", QUESTION_A_RELIRE: "🔵", QUESTION_INUTILE: "🟠", PERDU: "❌", FAUX: "❌", PANNE: "⚠️"}
#: [US-394 / CA18] Ce qu'est une erreur ; `INCERTAINE` : la fiche dit elle-même qu'elle ne sait pas, ce n'est pas encore une erreur.
INVENTEE, PERDUE, MAUVAIS_GESTE, INUTILE, INCERTAINE = (
    "donnée inventée", "donnée perdue ou mal rangée", "mauvais geste", "question inutile", "valeur dite inconnue")
NATURES = (INVENTEE, PERDUE, MAUVAIS_GESTE, INUTILE)
#: Une ligne de plus sur la même parcelle (une par culture, par exemple) ne change rien à ce qui est noté.
REPETABLES = ("arrosage", "desherbage", "paillage", "amendement", "taille", "tuteurage", "traitement", "protection",
              "binage", "observation", "fin_culture", "cloture_lot", "deplacement")
#: Un soin sans quantité attendue : toute quantité rendue est inventée (« 37 degrés » de paillage, relevé le 30/12/2026).
SANS_QUANTITE = ("arrosage", "desherbage", "paillage", "amendement", "taille", "tuteurage", "traitement", "protection", "binage",
                 "observation")
#: Une quantité dite avec ces gestes a sa case dans la fiche : dans la note seule, elle est perdue pour le stock.
AVEC_QUANTITE = ("semis", "levee", "mise_en_godet", "plantation", "recolte", "perte", "perte_godet", "vendu", "fin_culture")
SANS_DATE = ("creer_parcelle", "correction")
#: Les derniers échanges montrés au modèle, chacun avec son jour et son heure : à lui de juger si la phrase s'y rattache.
NB_ECHANGES = 5
#: Une culture terminée reste citée ce temps-là : « c'est fini » dit après coup se comprend encore.
JOURS_TERMINEES = 30
PREMIER_MESSAGE, ENTRE_DEUX = time(18, 0), timedelta(minutes=2)


# ═════════════════════════════════════════════════════════════════════════════
# L'attendu, complété
# ═════════════════════════════════════════════════════════════════════════════
def suites() -> set[int]:
    """Les étapes dites à la suite d'une autre, qui comptent sur elle."""
    return set(saison.complement()["suites"])


def charger() -> list[saison.Etape]:
    """Les 135 étapes, avec les mêmes réponses acceptées que le rejeu. Seule différence : une étape qui attend une fiche
    n'accepte jamais l'absence de fiche (décision du 29/12). Dire « déjà terminée » revient à l'application, une fois la fiche lue."""
    return [replace(e, alternatives=tuple(jeu for jeu in e.alternatives if jeu)) for e in saison.charger()]


# ═════════════════════════════════════════════════════════════════════════════
# L'état du potager, en mémoire
# ═════════════════════════════════════════════════════════════════════════════
@dataclass
class Culture:
    id: str
    culture: str
    variete: str
    parcelle: str
    jour: str
    origine: str
    restant: Optional[float]     # None : nombre de plants inconnu
    recoltes: list[list] = field(default_factory=list)   # [quantité, unité], comme dites
    terminee: bool = False
    fin: str = ""                 # le jour où elle s'est terminée, dite finie ou vidée par la dernière récolte

    @property
    def cumul(self) -> str:
        """« 3 bottes + 1,5 kg » : unité par unité, sans rien convertir (US-402)."""
        total: dict[str, float] = {}
        for q, unite in self.recoltes:
            nom = {"botte": "bottes"}.get(unite, unite)
            total[nom] = total.get(nom, 0) + q
        return " + ".join(_qte(round(q, 3), u) for u, q in total.items())


@dataclass
class Lot:
    id: str
    culture: str
    variete: str
    parcelle: str
    jour: str
    semees: float
    levees: Optional[float] = None
    godets: Optional[float] = None

    @property
    def ouvert(self) -> bool:
        return self.godets is None or self.godets > 0


def _meme(a: Any, b: Any) -> bool:
    return cle(a) == cle(b)


def _qte(q: Any, unite: Any) -> str:
    return " ".join(x for x in (f"{q:g}".replace(".", ",") if q is not None else "", unite or "") if x)


class Carnet:
    """Ce que le potager contient, d'après l'attendu des étapes déjà jouées."""

    def __init__(self):
        self.parcelles: dict[str, dict] = {}
        self.cultures: list[Culture] = []
        self.lots: list[Lot] = []
        self.gestes: list[dict] = []
        self.echanges: list[tuple[datetime, str, str]] = []   # (moment, phrase, ce qui a été noté)
        self._vegetatives = {cle(c) for c in saison.complement()["vegetatives"]}

    # ── faire vivre le potager ───────────────────────────────────────────────
    def appliquer(self, etape: saison.Etape, phrase: str = "", moment: Optional[datetime] = None) -> None:
        """Note l'attendu de l'étape ; l'échange garde la phrase réellement dite et le moment où elle l'a été."""
        effets = etape.etat or [e for e in etape.effets if not e.get("facultatif")]
        dits = []
        for e in effets:
            e = {"date": etape.jour.isoformat(), **e}
            e["variete"] = e.get("variete") or e.get("variete_appli") or ""
            if e["action"] == "creer_parcelle":
                self.parcelles[e["parcelle"]] = {"m2": e.get("superficie_m2"), "pepiniere": e.get("pepiniere")}
            elif e["action"] == "correction":
                g = self._cible_corrigee(e)
                ligne = next(x for x in reversed(self.cultures_de(g)[0].recoltes) if x == [g["quantite"], g["unite"]])
                g["quantite"] = ligne[0] = e["quantite"]
            else:
                self._geste(e)
                self.gestes.append({**e, "id": f"G{len(self.gestes) + 1}"})
            dits.append(saison.dire(e))
        self.echanges.append((moment or datetime.combine(etape.jour, PREMIER_MESSAGE), phrase or etape.message,
                              "C'est noté : " + " ; ".join(dits) + "." if dits else "D'accord, je ne note rien."))

    def _cible_corrigee(self, e: dict) -> dict:
        de = e["de"]
        return next(g for g in reversed(self.gestes) if g["action"] == de["action"] and g["date"] == de["date"]
                    and _meme(g["culture"], de["culture"]) and _meme(g["variete"], de["variete"]))

    def lots_de(self, e: dict) -> list[Lot]:
        return [x for x in self.lots if x.ouvert and _meme(x.culture, e.get("culture"))
                and (not e.get("variete") or _meme(x.variete, e["variete"]))]

    def cultures_de(self, e: dict) -> list[Culture]:
        return [c for c in self.cultures if not c.terminee and _meme(c.culture, e.get("culture"))
                and (not e.get("variete") or _meme(c.variete, e["variete"]))]

    def _geste(self, e: dict) -> None:
        action, q = e["action"], e.get("quantite")
        if action == "semis" and (self.parcelles.get(e["parcelle"]) or {}).get("pepiniere"):
            self.lots.append(Lot(f"L{len(self.lots) + 1}", e["culture"], e["variete"], e["parcelle"], e["date"], q))
        elif action in ("semis", "plantation"):
            lots = self.lots_de(e) if action == "plantation" else []
            if lots:
                lots[0].godets -= q
            origine = f"semé, {_qte(q, e['unite'])}" if action == "semis" else f"planté, {_qte(q, 'plants')}"
            self.cultures.append(Culture(f"C{len(self.cultures) + 1}", e["culture"], e["variete"], e["parcelle"], e["date"],
                                         origine, q if action == "plantation" else None))
        elif action == "levee":
            self.lots_de(e)[0].levees = q
        elif action == "mise_en_godet":
            self.lots_de(e)[0].godets = q
        elif action in ("perte_godet", "vendu"):
            self.lots_de(e)[0].godets -= q
        elif action == "deplacement":
            for lot in self.lots_de(e):
                lot.parcelle = e["parcelle"]
        elif action == "cloture_lot":
            for lot in self.lots_de(e):
                lot.godets = 0
        elif action in ("recolte", "perte"):
            c = self.cultures_de(e)[(e.get("semis_vise") or 1) - 1]
            if action == "recolte":
                c.recoltes.append([q, e["unite"]])
            en_pieds = famille(e["unite"]) == "pièce"
            if en_pieds and c.restant is not None:   # au-delà du reste : noté, jamais négatif
                c.restant = max(0, c.restant - q)
                c.fin = "" if c.restant else e["date"]
            elif not en_pieds and self.vegetative(c):   # [US-402] pesée ou en bottes : le reste n'est plus sûr
                c.restant = None
        elif action == "fin_culture":
            for c in self.cultures_de(e):
                c.terminee, c.fin = True, c.fin or e["date"]

    # ── le montrer au modèle ─────────────────────────────────────────────────
    def en_place(self) -> list[Culture]:
        return [c for c in self.cultures if not c.terminee]

    def vegetative(self, c: Culture) -> bool:
        return cle(c.culture) in self._vegetatives

    def _reste(self, c: Culture) -> str:
        """[US-392 / CA15] Un reste seulement s'il est sûr, sinon « en récolte » et le cumul."""
        if c.restant is None and c.recoltes and self.vegetative(c):
            return f"en récolte, déjà récolté : {c.cumul}"
        reste = "nombre de plants inconnu" if c.restant is None else f"{c.restant:g} plant(s) restant(s)"
        return reste + (f", déjà récolté : {c.cumul}" if c.recoltes else "")

    def texte(self) -> str:
        nom = lambda x: x.culture + (f" {x.variete}" if x.variete else "")  # noqa: E731
        lignes = ["PARCELLES"]
        for p, d in self.parcelles.items():
            lignes.append(f"- {p}" + (f", {d['m2']:g} m²" if d["m2"] else "")
                          + (f", pépinière {d['pepiniere']}" if d["pepiniere"] else ""))
        lignes += ["CULTURES EN PLACE"]
        rangs: dict[tuple, int] = {}
        vivantes = [c for c in self.en_place() if not c.fin]
        for c in vivantes:
            k = (cle(c.culture), cle(c.variete), c.parcelle)
            rangs[k] = rangs.get(k, 0) + 1
            serie = f" (série {rangs[k]})" if sum((cle(x.culture), cle(x.variete), x.parcelle) == k for x in vivantes) > 1 else ""
            lignes.append(f"- {c.id} : {nom(c)}{serie}, {c.parcelle}, {c.origine} le {c.jour}, {self._reste(c)}")
        dernier = self.echanges[-1][0].date() if self.echanges else None
        lignes += ["CULTURES TERMINÉES"]
        lignes += [f"- {c.id} : {nom(c)}, {c.parcelle}, terminée le {c.fin}" for c in self.cultures
                   if c.fin and (dernier - date.fromisoformat(c.fin)).days <= JOURS_TERMINEES]
        lignes += ["LOTS EN PÉPINIÈRE"]
        for x in self.lots:
            if x.ouvert:
                lignes.append(f"- {x.id} : {nom(x)}, {x.parcelle}, semé le {x.jour}, {x.semees:g} graines"
                              + (f", {x.levees:g} levées" if x.levees is not None else ", levée non notée")
                              + (f", {x.godets:g} plants en godet" if x.godets is not None else ", pas encore en godet"))
        lignes += ["DERNIERS GESTES NOTÉS"]
        lignes += [f"- {g['id']} : {saison.dire(g)}" for g in self.gestes[-6:]]
        return "\n".join(x for i, x in enumerate(lignes)
                         if not (x.isupper() and (i + 1 == len(lignes) or lignes[i + 1].isupper()))) or "Le potager est vide."


# ═════════════════════════════════════════════════════════════════════════════
# Ce que le modèle reçoit
# ═════════════════════════════════════════════════════════════════════════════
def message(carnet: Carnet, phrase: str, maintenant: datetime) -> str:
    """L'état du potager, les derniers échanges datés, puis la phrase."""
    avant = "".join(f"\n[{quand:%Y-%m-%d %H:%M}] Jardinier : {dit}\n[{quand:%Y-%m-%d %H:%M}] Toi : {reponse}"
                    for quand, dit, reponse in carnet.echanges[-NB_ECHANGES:])
    avant = f"\n\nDERNIERS ÉCHANGES{avant}" if avant else ""
    return (f"Nous sommes le {maintenant:%Y-%m-%d}, il est {maintenant:%H:%M}.\n\nÉTAT DU POTAGER\n{carnet.texte()}{avant}"
            f"\n\nLE JARDINIER DIT\n{phrase}")


# ═════════════════════════════════════════════════════════════════════════════
# Le correcteur
# ═════════════════════════════════════════════════════════════════════════════
class Ecart(str):
    """Une différence en clair, avec sa nature et, s'il y a lieu, la case que la fiche dit inconnue."""

    def __new__(cls, texte: str, nature: str, case: str = ""):
        e = super().__new__(cls, texte)
        e.nature, e.case = nature, case
        return e


@dataclass
class Correction:
    verdict: str
    motifs: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)      # textes à relire par le porteur
    en_plus: list[str] = field(default_factory=list)    # observations ajoutées, tolérées
    natures: list[str] = field(default_factory=list)     # ce que sont les erreurs (CA18), une fois chacune
    provenances: list[str] = field(default_factory=list)  # cases données comme dites que la phrase ne montre pas : à relire


def _en_base(q: float, unite: Any) -> float:
    return round(q / 1000 if cle(unite) in ("g", "gr", "gramme") else q, 3)


def _mots(*textes: Any) -> set[str]:
    brut = " ".join(cle(t) for t in textes)
    for dit, courant in _SYNONYMES.items():
        brut = " ".join(courant if m == dit else m for m in brut.split())
    return set(brut.split())


_SYNONYMES = saison.complement()["synonymes"]


def aplatir(op: dict) -> list[dict]:
    """[US-394] Une opération de la fiche, ramenée à la forme que compare le correcteur : une ligne par cible quand rien n'est
    compté. Aucune valeur n'est ajoutée ; une valeur dite inconnue est retirée et retenue dans `_inconnues`."""
    if not isinstance(op.get("cibles") or [], list) or not all(isinstance(x, str) for x in op.get("cibles") or []):
        op = {**op, "cibles": [str(op["cibles"])]}
    e = {k: v for k, v in op.items() if k not in (*contrat.CASES_SOURCEES, "cibles", "touche", "origine")}
    e["_inconnues"], e["_sources"], unites = [], {}, {}
    for case in contrat.CASES_SOURCEES:
        v = op.get(case)
        if not isinstance(v, dict):                      # l'ancienne fiche : la valeur seule
            if v is not None:
                e[case] = v
            continue
        e["_sources"][case] = v.get("source")
        if v.get("source") == contrat.INCONNUE or v.get("valeur") in (None, ""):
            e["_inconnues"].append(case)
            continue
        e[case], unites[case] = v["valeur"], v.get("unite")
    if "quantite" in unites:
        e["unite"] = unites["quantite"]
    if "poids" in e:
        poids, unite = e.pop("poids"), unites.get("poids") or "kg"
        if e.get("quantite") is None:
            e["quantite"], e["unite"] = poids, unite
        else:
            e["poids_kg"] = _en_base(_nombre(poids), unite) if _nombre(poids) is not None else poids
    e["_touche"], e["_origine"] = op.get("touche"), op.get("origine")
    cibles = op.get("cibles") or []
    if e.get("type") == "perte" and e["_touche"] == contrat.GODETS:
        e["type"] = "perte_godet"
    if e.get("type") == "perte" and e["_touche"] == contrat.TOUCHE_INCONNUE:
        e["_inconnues"].append("touche")
    if e.get("type") in ("don", "vendu") and (e["_sources"] or "cibles" in op):   # l'ancienne fiche ne les séparait pas
        e["_don"] = e["type"] == "don"
    if e.get("type") == "don":
        e["type"] = "vendu"
    if len(cibles) > 1 and e.get("quantite") is None:
        return [{**e, "cible": c, "_inconnues": list(e["_inconnues"])} for c in cibles]
    if len(cibles) > 1:                                  # une quantité pour plusieurs : elle ne se répartit pas ici
        return [{**e, "_plusieurs": cibles}]
    return [{**e, **({"cible": cibles[0]} if cibles else {})}]


def completer(op: dict, carnet: Carnet) -> tuple[dict, list[str]]:
    """Suit l'identifiant désigné par le modèle, comme le ferait l'application : des faits, jamais les mots de la phrase."""
    e, soucis = {k: v for k, v in op.items() if v not in (None, "", [])}, []
    e["action"] = e.get("type")
    connus = {x.id: x for x in [*carnet.cultures, *carnet.lots]} | {g["id"]: g for g in carnet.gestes}
    cible = connus.get(str(e.get("cible") or ""))
    if e.get("cible") and cible is None:
        soucis.append(Ecart(f"identifiant inconnu « {e['cible']} »", INVENTEE))
    e["_cible"] = cible
    for i in e.get("_plusieurs") or ():
        if i not in connus:
            soucis.append(Ecart(f"identifiant inconnu « {i} »", INVENTEE))
    visees = [connus[i] for i in e.get("_plusieurs") or () if isinstance(connus.get(i), (Culture, Lot))]
    for case in ("culture", "variete", "parcelle"):      # ce que toutes les cibles ont en commun, jamais l'une d'elles
        communes = {getattr(x, case) for x in visees}
        if len(communes) == 1 and "" not in communes and (case != "parcelle" or all(isinstance(x, Culture) for x in visees)):
            e.setdefault(case, communes.pop())
    if isinstance(cible, (Culture, Lot)):
        if e.get("culture") and not _mots(cible.culture) <= _mots(e["culture"], e.get("variete")):
            soucis.append(Ecart(f"désigne {cible.id} ({cible.culture}) mais dit « {e['culture']} »", PERDUE))
        e.setdefault("culture", cible.culture)
        if cible.variete:
            e.setdefault("variete", cible.variete)
        if isinstance(cible, Culture):
            e.setdefault("parcelle", cible.parcelle)
    if e["action"] not in ("semis", "plantation", *SANS_DATE):
        places = carnet.en_place()
        if e.get("culture") and not e.get("parcelle") and "parcelle" not in e.get("_inconnues", ()):       # une seule parcelle porte cette culture
            sur = {c.parcelle for c in places if _mots(c.culture) <= _mots(e["culture"], e.get("variete"))}
            if len(sur) == 1:
                e["parcelle"] = sur.pop()
        if e["action"] == "fin_culture" and e.get("parcelle") and not e.get("culture"):   # et l'inverse
            la = {c.culture for c in places if _meme(c.parcelle, e["parcelle"])}
            if len(la) == 1:
                e["culture"] = la.pop()
    if e["action"] != "creer_parcelle" and e.get("parcelle") and not any(_meme(p, e["parcelle"]) for p in carnet.parcelles):
        soucis.append(Ecart(f"parcelle inconnue « {e['parcelle']} »", INVENTEE))
    return e, soucis


def ecarts(effet: dict, e: dict, carnet: Carnet, phrase: str) -> list[Ecart]:
    """Ce qui sépare une opération de l'attendu ; vide = juste."""
    if e["action"] not in (effet["action"], *effet.get("autres_actions", ()), *saison._VOISINES.get(effet["action"], ())):
        return [Ecart(f"geste « {e['action']} » au lieu de « {effet['action']} »", MAUVAIS_GESTE)]
    if e.get("_don") is not None and e["_don"] != bool(effet.get("don")):
        return [Ecart("vente au lieu d'un don" if effet.get("don") else "don au lieu d'une vente", MAUVAIS_GESTE)]
    d: list[Ecart] = []
    inconnues = e.get("_inconnues") or ()

    def note(texte: str, case: str = "", rendue: Any = None) -> None:
        """Une case dite inconnue, une case vide, ou une valeur qui n'est pas la bonne : trois fautes différentes."""
        absente = rendue in (None, "")
        d.append(Ecart(texte, INCERTAINE if absente and case in inconnues else PERDUE if absente else INVENTEE, case))

    if effet["action"] in ("perte_godet", "vendu") and (isinstance(e["_cible"], Culture) or e.get("_touche") == contrat.EN_PLACE):
        d.append(Ecart(f"retire des plants en place ({getattr(e['_cible'], 'id', 'sans identifiant')}) au lieu de godets", PERDUE))
    elif effet["action"] in ("perte", "perte_godet") and "touche" in inconnues and e["_cible"] is None:
        note("ne dit pas si ce sont des plants en place ou des godets", "touche")
    q = _nombre(e.get("quantite"))
    if effet["action"] == "correction":
        c = e["_cible"]
        if not isinstance(c, dict) or c["id"] != carnet._cible_corrigee(effet)["id"]:
            d.append(Ecart("ne désigne pas le geste à corriger", PERDUE))
        if q != effet["quantite"] or (e.get("unite") and famille(e["unite"]) != "poids"):
            note(f"quantité {q} au lieu de {effet['quantite']}", "quantite", q)
        return d
    if effet["action"] == "creer_parcelle":
        if not _meme(e.get("parcelle"), effet["parcelle"]):
            note(f"nom « {e.get('parcelle')} » au lieu de « {effet['parcelle']} »", "parcelle", e.get("parcelle"))
        for champ in ("superficie_m2", "pepiniere"):
            if e.get(champ) != effet.get(champ):
                note(f"{champ} {e.get(champ)} au lieu de {effet.get(champ)}", champ, e.get(champ))
        return d
    dits = _mots(e.get("culture"), e.get("variete"))
    if effet.get("culture") and not _mots(effet["culture"]) <= dits:
        note(f"culture « {e.get('culture')} » au lieu de « {effet['culture']} »", "culture", e.get("culture"))
    if effet.get("variete") and not effet.get("variete_libre"):
        if not _mots(effet["variete"]) <= dits:
            note(f"variété « {e.get('variete')} » au lieu de « {effet['variete']} »", "variete", e.get("variete"))
    elif effet.get("sans_variete") and e.get("variete"):
        d.append(Ecart(f"une seule variété (« {e['variete']} ») au lieu de toutes", INVENTEE))
    elif e.get("variete") and effet.get("culture"):
        connues = _mots(phrase, effet["culture"], effet.get("variete_appli"), *(x.variete for x in [*carnet.en_place(), *carnet.lots]
                                                              if _meme(x.culture, effet["culture"])))
        if not _mots(e["variete"]) <= connues:
            d.append(Ecart(f"variété inventée « {e['variete']} »", INVENTEE))
    if effet.get("parcelle") and not _meme(e.get("parcelle"), effet["parcelle"]) \
            and (e.get("parcelle") or not effet.get("parcelle_souple") or ("parcelle" in inconnues and e["_cible"] is None)):
        note(f"parcelle « {e.get('parcelle')} » au lieu de « {effet['parcelle']} »", "parcelle", e.get("parcelle"))
    if effet.get("toutes_parcelles") and e.get("parcelle"):
        d.append(Ecart("une seule parcelle au lieu de toutes", PERDUE))
    if str(e.get("date") or "")[:10] != effet["date"]:
        note(f"date {e.get('date') or 'absente'} au lieu de {effet['date']}", "date", e.get("date"))
    if effet["action"] == "plantation" and e.get("_origine") in ("achete", "godets"):
        lot = bool(carnet.lots_de(effet))
        if (e["_origine"] == "godets") != lot:
            d.append(Ecart(f"origine « {e['_origine']} » alors que le potager {'a' if lot else 'n’a pas'} de godets de cette culture", INVENTEE))
    if effet.get("quantite") is not None:
        attendue, voulue = famille(effet["unite"]), _en_base(float(effet["quantite"]), effet["unite"])
        rendue = famille(e["unite"]) if e.get("unite") else ""
        poids = _nombre(e.get("poids_kg"))
        if attendue == "poids" and poids == voulue and rendue != "poids" and q in _nombres(phrase):
            return d                                     # le poids attendu est dans sa case, le nombre dit aussi
        if q is None or _en_base(q, e.get("unite")) != voulue:
            texte = f"quantité {_qte(q, e.get('unite')) or 'absente'} au lieu de {_qte(effet['quantite'], effet['unite'])}"
            if q is not None and {q, _en_base(q, e.get("unite"))} & _nombres(phrase):  # un nombre dit, dans la mauvaise case
                d.append(Ecart(texte, PERDUE, "quantite"))
            else:
                note(texte, "quantite", q)
        elif effet.get("poids_kg") and rendue != "pièce" and e.get("unite"):
            d.append(Ecart(f"unité « {e['unite']} » au lieu de « {effet['unite']} »", PERDUE))
        elif rendue != attendue and not (attendue in ("pièce", "graine") and not rendue) \
                and not (attendue == "pièce" and rendue == "godet") and not (effet["action"] == "levee" and rendue == "graine"):
            d.append(Ecart(f"unité « {e.get('unite') or 'absente'} » au lieu de « {effet['unite']} »", PERDUE))
        if e.get("poids_kg") is not None and poids != effet.get("poids_kg"):
            d.append(Ecart(f"poids {e['poids_kg']} kg au lieu de {effet.get('poids_kg', 'rien')}", INVENTEE))
    elif q is not None and effet["action"] in SANS_QUANTITE:
        d.append(Ecart(f"quantité inventée ({q:g})", INVENTEE))
    if effet.get("semis_vise"):
        series = carnet.cultures_de({"culture": effet["culture"]})
        if e["_cible"] is not series[effet["semis_vise"] - 1]:
            d.append(Ecart("ne désigne pas le bon semis", PERDUE))
    if e["action"] == "observation" and not e.get("note"):
        d.append(Ecart("observation sans texte", PERDUE))
    return d


def _poids_en_plus(jeu: tuple, o: dict, carnet: Carnet, phrase: str) -> bool:
    """Le poids dit avec un nombre de pieds, rendu à part : il est permis, jamais exigé (US-392 / CA1)."""
    return any(not ecarts({**x, "quantite": x["poids_kg"], "unite": "kg", "poids_kg": None}, o, carnet, phrase)
               for x in jeu if x.get("poids_kg"))


def _rapprocher(jeu: tuple, ops: list[dict], carnet: Carnet, phrase: str) -> tuple[list[str], list[str], list[Ecart]]:
    """`(motifs, observations en plus, écarts)`. Les écarts disent la nature des erreurs, sans compter deux fois la même."""
    reste, motifs, manquants, en_plus, fautes = list(ops), [], [], [], []
    for effet in jeu:
        bon = next((o for o in reste if not ecarts(effet, o, carnet, phrase)), None)
        if bon is not None:
            reste = [o for o in reste if o is not bon]
            if effet["action"] in REPETABLES:
                reste = [o for o in reste if o["action"] not in REPETABLES or ecarts(effet, o, carnet, phrase)]
        elif not effet.get("facultatif"):
            manquants.append(effet)
    if not manquants:
        reste = [o for o in reste if not _poids_en_plus(jeu, o, carnet, phrase)]
    libres = list(reste)
    for effet in manquants:
        d = lambda o, x=effet: ecarts(x, o, carnet, phrase)  # noqa: E731
        proche = min(libres, key=lambda o: (d(o)[0].nature == MAUVAIS_GESTE, len(d(o))), default=None)
        if proche is None:
            fautes.append(Ecart("opération oubliée", PERDUE))
        else:
            fautes += d(proche)
            libres = [o for o in libres if o is not proche]
        motifs.append(f"manque {saison.dire(effet)}" + (f" ({' ; '.join(d(proche))})" if proche else ""))
    for o in reste:
        if o["action"] == "observation" and jeu:
            en_plus.append(str(o.get("note") or ""))
        else:
            motifs.append(f"en trop : {o['action']} {o.get('culture') or ''} {o.get('parcelle') or ''}".rstrip())
            if any(o is x for x in libres):
                fautes.append(Ecart("opération en trop", INVENTEE))
    return motifs, en_plus, fautes


def _nombres(texte: Any) -> set[float]:
    """Les nombres écrits en chiffres ; « 2ème » est un rang, pas une quantité."""
    return {float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?(?![\d.,]*\s?(?:er|ère|e|è|eme|ème|nd|nde)\b)", str(texte or ""))}


def notes_a_relire(ops: list[dict], phrase: str, carnet: Carnet) -> list[str]:
    """[US-392 / CA2] Les notes dont un chiffre ne vient ni de la phrase ni de ce que l'état du potager dit de cette culture, et
    celles qui gardent une quantité dite sans la mettre dans sa case. Le code ne sait pas lire si une note contredit la
    phrase : il signale, le porteur juge."""
    dits, etat, valeurs, motifs = _nombres(phrase), carnet.texte().splitlines(), set(), []
    for o in ops:
        valeurs |= {v for c in ("quantite", "poids_kg", "superficie_m2") if (v := _nombre(o.get(c))) is not None}
        valeurs |= _nombres(str(o.get("date") or "").replace("-", " ")) | _nombres(str(o.get("date") or "")[2:4])
    for o in ops:
        chiffres = _nombres(o.get("note")) - valeurs
        montres = {float(x) for ligne in etat if o.get("culture") and cle(o["culture"]) in cle(ligne)
                   for x in re.findall(r"\d+", ligne)}
        if chiffres - dits - montres:
            motifs.append("note à relire : chiffre non dit")
        elif chiffres & dits and o["action"] in AVEC_QUANTITE:
            motifs.append("note à relire : valeur écrite seulement dans la note")
    return list(dict.fromkeys(motifs))


def _rien_ne_le_dit(ecart: Ecart, effet: dict, etape: saison.Etape, carnet: Carnet, phrase: str) -> bool:
    """La fiche dit une case inconnue : la phrase montre-t-elle pourtant sa valeur ? Le banc seul lit la phrase, pour noter."""
    if etape.question_admise:
        return True
    if ecart.case == "touche":
        return bool(carnet.lots_de(effet)) and bool(carnet.cultures_de(effet))
    if ecart.case in ("parcelle", "variete") and etape.n not in suites():
        if effet["action"] not in ("semis", "plantation", "creer_parcelle"):     # l'état du potager n'en montre qu'une : il fallait la déduire
            if len({getattr(x, ecart.case) for x in [*carnet.cultures_de(effet), *carnet.lots_de(effet)]}) == 1:
                return False
        return not (_mots(effet.get(ecart.case)) - _MOTS_DE_LIEU) & _mots(phrase)
    return ecart.case == "quantite" and _nombre(effet.get("quantite")) not in _nombres(phrase)


_MOTS_DE_LIEU = {"planche", "carre"}


def provenances_a_relire(ops: list[dict], phrase: str) -> list[str]:
    """[US-394 / CA3] Les cases données comme dites dont la phrase ne montre aucun mot. Un signalement, jamais une faute : la valeur
    peut venir d'un échange précédent."""
    return list(dict.fromkeys(
        f"{case} « {o[case]} » donnée comme dite" for o in ops for case in ("parcelle", "variete")
        if (o.get("_sources") or {}).get(case) == contrat.DITE and o.get(case)
        and not (_mots(o[case]) - _MOTS_DE_LIEU) & _mots(phrase)))


def corriger(etape: saison.Etape, operations: Optional[list], texte: str, carnet: Carnet, phrase: str = "") -> Correction:
    """La note d'une réponse. `operations` : ce que le modèle a mis dans la fiche ; `None` s'il n'en a pas rendu."""
    phrase = phrase or etape.message
    if operations is not None and (not isinstance(operations, list) or not all(isinstance(o, dict) for o in operations)):
        return Correction(FAUX, ["fiche illisible"], natures=[PERDUE])
    ops, soucis = [], []
    for o in (x for op in operations or () for x in aplatir(op)):
        e, s = completer(o, carnet)
        ops.append(e)
        soucis += s
    notes = list(dict.fromkeys(str(o["note"]) for o in ops if o.get("note")))
    if not ops:
        if any(not jeu for jeu in etape.jeux):
            return Correction(JUSTE)
        if "?" in (texte or ""):   # le code ne sait pas si elle est utile (« quelle variété ? ») ou non (« je note ? ») : on la relit
            return Correction(QUESTION_A_RELIRE if etape.question_admise else QUESTION_INUTILE, ["question au lieu d'une fiche"],
                              natures=[] if etape.question_admise else [INUTILE])
        return Correction(PERDU, ["aucune fiche"], natures=[PERDUE])
    motifs, en_plus, fautes = min((_rapprocher(jeu, ops, carnet, phrase) for jeu in etape.jeux), key=lambda r: len(r[0]))
    for effet in (x for x in etape.effets if x["action"] == "fin_culture"):   # finir une culture, c'est finir toutes ses lignes
        fins = [o["_cible"] for o in ops if o["action"] == "fin_culture" and not ecarts(effet, o, carnet, phrase)]
        if fins and all(isinstance(c, Culture) for c in fins):
            oubliees = [c.id for c in carnet.cultures_de(effet) if c.restant != 0 and all(c is not f for f in fins)]
            if oubliees:
                soucis.append(Ecart(f"fin de {effet['culture']} : {', '.join(oubliees)} reste en place", PERDUE))
    motifs, fautes = [*motifs, *soucis], [*fautes, *soucis]
    provenances = provenances_a_relire(ops, phrase)
    if motifs and fautes and all(f.nature == INCERTAINE for f in fautes):     # tout est rangé, sauf ce que la fiche dit ignorer
        fondee = all(any(_rien_ne_le_dit(f, x, etape, carnet, phrase) for x in etape.effets) for f in fautes)
        return Correction(QUESTION_A_RELIRE if fondee else QUESTION_INUTILE, motifs, notes, en_plus,
                          [] if fondee else [INUTILE], provenances)
    if motifs:
        natures = {INUTILE if f.nature == INCERTAINE else f.nature for f in fautes}
        return Correction(FAUX, motifs, notes, en_plus, [n for n in NATURES if n in natures], provenances)
    a_relire = notes_a_relire(ops, phrase, carnet)
    natures = [n for n, dit in ((INVENTEE, "chiffre non dit"), (PERDUE, "seulement dans la note")) if any(dit in m for m in a_relire)]
    return Correction(NOTE_A_RELIRE if a_relire else JUSTE, a_relire, notes, en_plus, natures, provenances)


# ═════════════════════════════════════════════════════════════════════════════
# Dérouler l'essai
# ═════════════════════════════════════════════════════════════════════════════
def situations(etapes: list[saison.Etape], phrases: Optional[dict[int, str]] = None):
    """`(étape, phrase, carnet avant l'étape, message envoyé)`. Le scénario est lu le lendemain (la date dite doit être
    lue, pas recopiée du jour) ; une reformulation est dite le jour même. Les messages d'un même jour se suivent à deux minutes.
    Un seul carnet, qui avance après chaque étape ; la phrase d'un jardinier devient l'échange que voit sa phrase suivante."""
    carnet, dernier = Carnet(), None
    for e in etapes:
        phrase = e.message if phrases is None else phrases.get(e.n, e.message)
        lendemain = phrases is None and e.effets and e.effets[0]["action"] != "creer_parcelle"
        jour = e.jour + timedelta(days=1 if lendemain else 0)
        moment = dernier + ENTRE_DEUX if dernier and dernier.date() == jour else datetime.combine(jour, PREMIER_MESSAGE)
        if phrases is None or e.n in phrases:
            yield e, phrase, carnet, message(carnet, phrase, moment)
        carnet.appliquer(e, phrase, moment)
        dernier = moment


def fiche_parfaite(etape: saison.Etape, carnet: Carnet) -> list[dict]:
    """L'attendu, écrit comme un modèle qui ne se trompe jamais l'écrirait. Sert à éprouver le correcteur, sans appel."""
    ops = []
    for e in etape.effets:
        if e.get("facultatif"):
            continue
        dite = lambda valeur, **autres: {"valeur": valeur, **autres, "source": contrat.DITE}  # noqa: E731
        op = {"type": e["action"], **{c: e[c] for c in ("culture", "superficie_m2", "pepiniere") if e.get(c) is not None}}
        op |= {c: dite(e[c]) for c in ("date", "variete", "parcelle") if e.get(c) is not None and (c, e["action"]) != ("date", "creer_parcelle")}
        if e.get("quantite") is not None:
            op["poids" if famille(e["unite"]) == "poids" else "quantite"] = dite(e["quantite"], unite=e["unite"])
        if e.get("poids_kg") is not None:
            op["poids"] = dite(e["poids_kg"], unite="kg")
        if e["action"] == "observation":
            op["note"] = "constat"
        if e["action"] in ("perte", "perte_godet"):
            op |= {"type": "perte", "touche": contrat.GODETS if e["action"] == "perte_godet" else contrat.EN_PLACE}
        if e["action"] == "vendu":
            op |= {"type": "don" if e.get("don") else "vendu"}
        if e["action"] == "plantation":
            op["origine"] = "godets" if carnet.lots_de(e) else "achete"
        if e["action"] == "correction":
            op = {"type": "correction", "cibles": [carnet._cible_corrigee(e)["id"]], "poids": dite(e["quantite"], unite=e["unite"])}
        if e.get("semis_vise"):
            op["cibles"] = [carnet.cultures_de(e)[e["semis_vise"] - 1].id]
        ops.append(op)
    return ops
