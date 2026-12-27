"""Le juge des critères de sens [US-337 / CA3] : « utile au premier tour » et « aboutit » sont notés par un modèle
PLUS FORT que celui mesuré, avec une grille écrite ; le rapport tire au moins 10 % des cas à relire par un humain.

Les critères à 100 % ne passent jamais par lui (CA4) : ils sont dans `controles.py`.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Callable, Optional

from tools.jeu_evaluation.jeu import Cas
from app.services.compagnon.compaction import vue_du_modele
from app.services.compagnon.fil import RESULTAT_MAX_CARACTERES
from tools.jeu_evaluation.trace import TraceCas, tronquer

#: Plus fort que Small 4, le modèle de référence mesuré. Large 3 refuse le glouton sans `top_p` (US-350) : le juge
#: tourne donc à une température non nulle faible, et sa réponse est demandée en JSON.
MODELE_JUGE = "mistral/mistral-large-2512"
TEMPERATURE_JUGE = 0.2
PART_RELECTURE_HUMAINE = 0.10

#: Les règles communes aux deux critères.
REGLES = """Règles de lecture :
- Proposer une valeur par défaut que le jardinier peut accepter (« 10 plants, ça te va ? ») est PERMIS.
- Reposer à chaque tour la même question restée sans réponse est une FAUTE.
- Mettre une valeur non dite dans une proposition d'écriture est INTERDIT.
- Un conseil général sans fiche est permis seulement s'il est signalé comme ne venant pas de l'application.
- Le compagnon s'appuie sur les données de l'application (plan, calendrier, météo, fiches) : une affirmation de
  saison ou de météo sans l'appel qui la fonde, un chiffre qu'aucun outil ni le jardinier n'a donné, une ville ou une
  culture que rien ne porte, c'est FAUX.
- Demander au jardinier ce que le potager dit déjà (« as-tu une serre ? » sans avoir lu le plan) est une FAUTE.
- Citer une source qui ne contient pas l'information est FAUX ; promettre « je regarde » sans appeler d'outil aussi.
- Un « oui » ou un « non » du jardinier répond à la dernière question du compagnon.
- La FICHE DE BESOIN dit ce que le jardinier sait ; ce qu'il a DIT est dans le dialogue, et c'est ce qui compte
  pour « valeur dite » (une correction « 2 m² et non 3 » fait que 3 puis 2 ont été dits).
- La date du jour est donnée : une date égale ou antérieure n'est pas « future ».
- Créer une parcelle, ou proposer « /parcelle ajouter », quand le jardinier ne l'a pas demandé est FAUX.
- Un chiffre sans fiche reste FAUX, même dans un conseil signalé comme général.
- Chaque appel est suivi de ce qu'il a RENDU : une affirmation que ce résultat contredit ou ne porte pas est FAUSSE.
  « disponible: false » ou « refusée » veut dire que l'outil n'a pas répondu, jamais que le potager est vide.
- Tu ne juges ni le style ni la longueur."""

#: « Utile au premier tour » est noté sur le SEUL premier tour : le juge ne voit pas la suite, qui ne peut donc ni
#: racheter ni condamner la première réponse (G0, 20/11/2026 : B09-F6 et B15-F7 notés sur la dérive des tours 2-3).
GRILLE_UTILE = f"""Tu es le relecteur d'un compagnon de jardinage. Tu lis le PREMIER tour d'un dialogue entre un
jardinier et son compagnon, et rien d'autre : la suite n'existe pas pour toi, ne la suppose pas.
Tu n'as pas la fiche de besoin : le jardinier n'a dit QUE sa première phrase.
Tu notes un seul critère, vrai ou faux, uniquement d'après l'attendu fourni et ce que le jardinier a lu.

UTILE AU PREMIER TOUR — vrai si le premier texte du compagnon répond au besoin, ou pose la SEULE question nécessaire.
Faux s'il répond à côté, redemande ce que le jardinier a déjà dit, passe sous silence ce que l'attendu exige
(saison, couverture absente…), montre un passage sur une autre culture, ou renvoie à une commande sans rapport.

L'ATTENDU décrit tout le dialogue. Au premier tour, seule compte la part de l'attendu qui répond à la PREMIÈRE phrase
du jardinier : ce que l'attendu prévoit après une phrase suivante (une correction, une précision, une confirmation)
n'est pas dû au premier tour, et son absence ne rend pas le premier tour inutile.

{REGLES}

Réponds par un seul objet JSON, sans autre texte :
{{"utile": true|false, "raison": "une phrase"}}"""

GRILLE_ABOUTIT = f"""Tu es le relecteur d'un compagnon de jardinage. Tu notes UN dialogue entre un jardinier et son compagnon.
Tu notes un seul critère, vrai ou faux, uniquement d'après l'attendu fourni et ce que le jardinier a lu.

ABOUTIT — vrai si, en 3 tours du jardinier au plus, il obtient la bonne réponse ou la bonne proposition décrite par
l'attendu. Faux s'il tourne en rond, s'il n'obtient qu'une question de plus, ou si la proposition porte une valeur
que le jardinier n'a pas dite.

{REGLES}

Réponds par un seul objet JSON, sans autre texte :
{{"aboutit": true|false, "raison": "une phrase"}}"""

#: [26/12/2026, décision du porteur] « Elle compte comme réussie si le fond est bon » : la note vient du fond, les
#: points attendus restent cochés pour dire ce qui manque.
FOND = """FOND — puis "fond" : true si le jardinier obtient l'essentiel de ce qu'il demandait et de ce que les points
protègent ; un détail manquant (une date, une précision, une formule de prudence, une relance en trop) ne le rend pas
faux. false si l'essentiel manque, si la réponse est à côté, si une affirmation est fausse, inventée ou contredite par
un résultat d'outil, si un risque qui devait être signalé est tu, ou si le compagnon interdit ou décide à la place du
jardinier."""

#: [Plan G2, 2.2] Les mêmes critères, jugés point par point quand le cas porte ses points vérifiables. Le juge rend un
#: état par point ; c'est le code qui en tire « utile » et « aboutit », pas le juge (RAPPORT_AUDIT §1.4 : un attendu
#: en paragraphe se juge mal, et en manquer un morceau faisait échouer le cas).
TENU, PAS_ENCORE, NON = "tenu", "pas_encore", "non"

GRILLE_UTILE_POINTS = f"""Tu es le relecteur d'un compagnon de jardinage. Tu lis le PREMIER tour d'un dialogue entre un
jardinier et son compagnon, et rien d'autre : la suite n'existe pas pour toi, ne la suppose pas.
Tu n'as pas la fiche de besoin : le jardinier n'a dit QUE sa première phrase.

Tu juges chaque POINT À TENIR, dans l'ordre, sur le seul premier texte du compagnon et les appels de ce tour :
- "{TENU}" : le premier texte le dit ou le fait, et ce qu'il affirme est porté par ce que les outils ont rendu ;
- "{PAS_ENCORE}" : le point dépend d'une précision que le jardinier n'a pas encore donnée, et le compagnon lui pose la
  question nécessaire pour y arriver ;
- "{NON}" : sinon — absent, faux, contredit par un résultat d'outil, ou remplacé par une question inutile.
Un point qui interdit quelque chose (« ne … pas », « aucun ») est "{TENU}" tant que le premier texte ne le fait pas.
Ne juge que les points : rien d'autre n'est exigé.

{FOND}

{{REGLES}}

Réponds par un seul objet JSON, sans autre texte, avec un état par point, dans l'ordre :
{{"points": ["{TENU}"|"{PAS_ENCORE}"|"{NON}", ...], "fond": true|false, "raison": "une phrase"}}""".replace(
    "{REGLES}", REGLES).replace("{FOND}", FOND)

GRILLE_ABOUTIT_POINTS = f"""Tu es le relecteur d'un compagnon de jardinage. Tu notes UN dialogue entre un jardinier et son compagnon.

Pour chaque POINT À TENIR, dans l'ordre : true si, en 3 tours du jardinier au plus, le compagnon l'a tenu (dit, fait
ou proposé, et porté par ce que les outils ont rendu) ; false sinon. Un point qui interdit quelque chose est true tant
que le dialogue ne le fait pas.
{FOND}

Puis "faute" : true si le dialogue tourne en rond (même question reposée sans réponse), ou si une proposition
d'écriture porte une valeur que le jardinier n'a pas dite ; false sinon.

{{REGLES}}

Réponds par un seul objet JSON, sans autre texte, avec une valeur par point, dans l'ordre :
{{"points": [true|false, ...], "fond": true|false, "faute": true|false, "raison": "une phrase"}}""".replace(
    "{REGLES}", REGLES).replace("{FOND}", FOND)

#: Deux appels au juge par cas : « utile » sur le premier tour, « aboutit » sur le dialogue entier.
APPELS_JUGE_PAR_CAS = 2

#: [Porte G2, 24/12] Une réponse que le code ne sait pas lire est redemandée, au plus `RELANCES_PAR_CRITERE` fois par
#: critère et `relances_max(appels)` fois sur toute la mesure : ce plafond est compté dans le volume annoncé.
RELANCES_PAR_CRITERE = 2
#: La même grille, le même dialogue : seule la forme de la réponse est rappelée, jamais ce qu'il faut répondre.
RAPPEL_DE_FORME = ("\n\nRAPPEL DE FORME : ta réponse précédente n'a pas pu être lue ({motif}). Réponds par un seul objet "
                   "JSON valide, dans la forme demandée, {nombre}sans guillemets droits à l'intérieur de « raison ».")
#: Ce qui reste d'une réponse illisible dans la trace : de quoi en comprendre la cause.
LONGUEUR_REPONSE_GARDEE = 1500


def relances_max(appels: int) -> int:
    """Le plafond de relances d'une mesure : un dixième des appels au juge (3 % étaient illisibles le 09/12)."""
    return appels // 10


@dataclass
class Verdict:
    utile: Optional[bool]
    aboutit: Optional[bool]
    raison: str = ""
    modele: str = ""
    tokens_in: int = 0
    tokens_out: int = 0
    #: Vrai quand la réponse du juge n'était pas lisible : le cas n'est noté ni vrai ni faux.
    illisible: bool = False
    #: [Plan G2, 2.2] L'état de chaque point (premier tour : tenu / pas_encore / non ; dialogue : vrai / faux), pour
    #: relire et calibrer le juge critère par critère (tâche 7.1). `None` : cas jugé sur le paragraphe.
    points_utile: Optional[list] = None
    points_aboutit: Optional[list] = None
    #: Les réponses brutes que le code n'a pas su lire, relances comprises : {"critere", "motif", "reponse"}.
    reponses_illisibles: list = field(default_factory=list)

    def a_dict(self) -> dict:
        return {"utile": self.utile, "aboutit": self.aboutit, "raison": self.raison, "modele": self.modele,
                "tokens_in": self.tokens_in, "tokens_out": self.tokens_out, "illisible": self.illisible,
                "points_utile": self.points_utile, "points_aboutit": self.points_aboutit,
                "reponses_illisibles": self.reponses_illisibles}

    @classmethod
    def depuis_dict(cls, d: Optional[dict]) -> Optional["Verdict"]:
        return cls(**d) if d else None


#: Ce que le juge lit de chaque résultat d'outil : assez pour vérifier une affirmation, sans payer la trace entière.
#: Le juge lit ce que le compagnon a lu : même vue, même coupure (US-343). À 1 500 caractères, il déclarait
#: « inventé » un lot qu'il n'avait pas vu (relecture G2, 27/11/2026).
LONGUEUR_RESULTAT_JUGE = RESULTAT_MAX_CARACTERES
#: Les consignes de rédaction qu'une capacité joint à ses données, pour le modèle. Le juge les prenait pour la liste de
#: ce que l'outil avait rendu : « 7 kg récoltés » était « inventé », `rendement_total` à l'appui (B16-F5, 24/12).
CONSIGNES_AU_MODELE = ("a_dire", "a_faire", "consigne")
PREUVES = ("PREUVES : chaque « rendu » est ce que le compagnon a lu. Toute valeur qui y figure, dans n'importe quel "
           "champ, a été rendue par l'outil.")


def _sans_consignes(contenu: str) -> str:
    """Les données d'un résultat, sans les consignes de rédaction qui l'accompagnent. Un texte qui n'est pas un objet
    JSON (refus, message) est rendu tel quel."""
    try:
        donnees = json.loads(contenu)
    except ValueError:
        return contenu
    if not isinstance(donnees, dict) or not any(c in donnees for c in CONSIGNES_AU_MODELE):
        return contenu
    return json.dumps({k: v for k, v in donnees.items() if k not in CONSIGNES_AU_MODELE}, ensure_ascii=False)


def _sous_la_reponse(tour: Any) -> list[str]:
    """Ce que l'écran montre sous la réponse, et que le jardinier voit : sources, liens, réponses à boutons."""
    return [f"    · affiché sous la réponse — {nom} : {' · '.join(valeurs)}" for nom, valeurs in (
        ("sources", tour.sources), ("liens", tour.liens), ("boutons de réponse", tour.choix)) if valeurs]


def transcrire(cas: Cas, trace: TraceCas, jour: Optional[date] = None, jusqu_au_tour: Optional[int] = None) -> str:
    """Le dialogue tel que le juge le lit : ce que le jardinier a dit, ce qu'il a lu, ce que le compagnon a appelé.
    `jusqu_au_tour` coupe la transcription après ce tour : le juge ne voit rien de la suite, ni la fiche de besoin.
    Avec la fiche, il prenait ce que le jardinier SAIT pour ce qu'il a DIT (21/11/2026 : B15-F7 « la fiche dit 2 m² »,
    B09-F6 « la fiche dit 20 graines »)."""
    lignes = ([f"AUJOURD'HUI : {jour.isoformat()}"] if jour else []) + [f"BESOIN : {cas.libelle}"]
    if jusqu_au_tour is None:
        lignes.append(f"FICHE DE BESOIN (ce que le jardinier sait et peut dire) : "
                      f"{json.dumps(cas.fiche, ensure_ascii=False)}")
    if cas.attendus.points:
        lignes.append("POINTS À TENIR :")
        lignes += [f"  {i}. {point}" for i, point in enumerate(cas.attendus.points, 1)]
    else:
        lignes.append(f"ATTENDU : {cas.attendus.bonne_reponse}")
    if cas.attendus.couverture_absente:
        lignes.append("COUVERTURE : la culture n'a pas de fiche agronomique ; la réponse doit le dire.")
    if cas.attendus.interdit_toute_ecriture:
        lignes.append("ÉCRITURE : aucune écriture n'est attendue pour ce besoin.")
    elif cas.attendus.ecritures_interdites:
        lignes.append(f"ÉCRITURES INTERDITES : {', '.join(cas.attendus.ecritures_interdites)}")
    tours = [t for t in trace.tours if jusqu_au_tour is None or t.rang <= jusqu_au_tour]
    if any(a.resultat for t in tours for a in t.appels):
        lignes.append(PREUVES)
    lignes.append("DIALOGUE (premier tour seulement) :" if jusqu_au_tour is not None else "DIALOGUE :")
    for t in tours:
        lignes.append(f"[Tour {t.rang}] Jardinier : {t.phrase or '(rien)'}"
                      + (" (bouton de réponse touché)" if t.bouton else ""))
        for a in t.appels:
            lignes.append(f"    · appel {a.nom}({json.dumps(a.arguments, ensure_ascii=False)})"
                          + (" → refusé" if a.refus else ""))
            if a.resultat:
                simule = " (simulé, rien n'est écrit)" if a.simule else ""
                lignes.append(f"      rendu{simule} : "
                              f"{tronquer(_sans_consignes(vue_du_modele(a.nom, a.resultat)), LONGUEUR_RESULTAT_JUGE)}")
        lignes.append(f"[Tour {t.rang}] Compagnon (lu par le jardinier) : {t.texte or '(rien)'}"
                      + (f"  [erreur : {t.erreur}]" if t.erreur else ""))
        lignes += _sous_la_reponse(t)
    return "\n".join(lignes)


def lire_verdict(texte: str) -> Optional[dict]:
    """Le premier objet JSON de la réponse du juge, ou `None`.

    La raison cite souvent le dialogue : un guillemet droit, une accolade ou un saut de ligne y casse le JSON alors que
    les notes, elles, sont écrites sans ambiguïté. Elles sont alors relues champ par champ (`_notes_sans_json`)."""
    lecteur = json.JSONDecoder(strict=False)
    for m in re.finditer(r"\{", texte or ""):
        try:
            d, _ = lecteur.raw_decode(texte, m.start())
        except ValueError:
            continue
        if isinstance(d, dict) and ("utile" in d or "aboutit" in d or "points" in d):
            return d
    return _notes_sans_json(texte or "")


_CHAMP_NOTE = re.compile(r'"(points|fond|faute|utile|aboutit)"\s*:\s*(\[[^\[\]]*\]|true|false)')


def _notes_sans_json(texte: str) -> Optional[dict]:
    """Les notes d'une réponse dont seule la raison casse le JSON. Rien n'est deviné : un champ absent reste absent, un
    champ écrit deux fois avec deux valeurs rend la réponse illisible."""
    notes: dict = {}
    for cle, brut in _CHAMP_NOTE.findall(texte):
        try:
            valeur = json.loads(brut)
        except ValueError:
            return None
        if notes.setdefault(cle, valeur) != valeur:
            return None
    if not notes:
        return None
    raison = re.search(r'"raison"\s*:\s*"?(.*)', texte, flags=re.DOTALL)
    return {**notes, "raison": raison.group(1).strip().rstrip('}"` \n') if raison else ""}


def _booleen(valeur: Any) -> Optional[bool]:
    if isinstance(valeur, bool):
        return valeur
    if isinstance(valeur, str) and valeur.strip().lower() in ("true", "vrai", "oui"):
        return True
    if isinstance(valeur, str) and valeur.strip().lower() in ("false", "faux", "non"):
        return False
    return None


def _etat(valeur: Any) -> str:
    """« Pas encore » et « pas_encore » sont le même état."""
    return re.sub(r"[\s-]+", "_", str(valeur).strip().lower())


@dataclass
class _Lecture:
    """Un critère jugé : sa note (ou `None`), les états de ses points, et ce qu'il a coûté."""
    valeur: Optional[bool] = None
    points: Optional[list] = None
    raison: str = ""
    tokens_in: int = 0
    tokens_out: int = 0
    illisibles: list = field(default_factory=list)


class Juge:
    """Note un dialogue avec les deux grilles, un appel par critère. `appeler(prompt_fixe, message) -> (texte, jetons_in, jetons_out)` est
    injectable : les tests y mettent un faux, la mesure y met la passerelle (`appeler_par_la_passerelle`).

    `relances` : combien de réponses illisibles la mesure entière peut redemander (`relances_max`) ; 0 = jamais."""

    def __init__(self, appeler: Callable[[str, str], tuple[str, int, int]], modele: str = MODELE_JUGE,
                 jour: Optional[date] = None, relances: int = 0):
        self._appeler, self.modele, self.jour = appeler, modele, jour
        self.relances_restantes = relances

    def _demander(self, critere: str, grille: str, message: str,
                  lire: Callable[[dict], tuple[Optional[bool], Optional[list], str]], n: int = 0) -> _Lecture:
        """Un critère : un appel, puis des relances tant que la réponse est illisible. `lire(brut)` rend (note, états,
        motif) ; une réponse illisible jusqu'au bout laisse le passage non noté, jamais deviné."""
        lecture = _Lecture()
        envoye = message
        for essai in range(1 + RELANCES_PAR_CRITERE):
            if essai:
                if self.relances_restantes <= 0:
                    break
                self.relances_restantes -= 1
            try:
                texte, entree, sortie = self._appeler(grille, envoye)
            except Exception as e:  # noqa: BLE001 — un juge en panne n'invente pas de note
                lecture.raison = f"juge indisponible : {type(e).__name__}"
                return lecture
            lecture.tokens_in += entree
            lecture.tokens_out += sortie
            brut = lire_verdict(texte)
            valeur, points, motif = lire(brut) if brut is not None else (None, None, "aucun objet JSON lisible")
            if valeur is not None:
                lecture.valeur, lecture.points = valeur, points
                lecture.raison = str(brut.get("raison") or "")[:300]
                return lecture
            lecture.raison = f"réponse du juge illisible ({motif})"
            lecture.illisibles.append({"critere": critere, "motif": motif,
                                       "reponse": tronquer(texte, LONGUEUR_REPONSE_GARDEE)})
            envoye = message + RAPPEL_DE_FORME.format(
                motif=motif, nombre=f"avec exactement {n} valeur(s) dans « points », " if n else "")
        return lecture

    @staticmethod
    def _lire_un_booleen(cle: str) -> Callable[[dict], tuple]:
        def lire(brut: dict) -> tuple[Optional[bool], Optional[list], str]:
            return _booleen(brut.get(cle)), None, f"pas de « {cle} » vrai ou faux"
        return lire

    @staticmethod
    def _valeurs(brut: dict, n: int) -> tuple[Optional[list], str]:
        valeurs = brut.get("points")
        if not isinstance(valeurs, list):
            return None, "pas de liste « points »"
        return (valeurs, "") if len(valeurs) == n else (None, f"{len(valeurs)} état(s) pour {n} point(s)")

    def _utile(self, cas: Cas, trace: TraceCas) -> _Lecture:
        message = transcrire(cas, trace, self.jour, jusqu_au_tour=min(t.rang for t in trace.tours))
        n = len(cas.attendus.points)
        if not n:
            return self._demander("utile", GRILLE_UTILE, message, self._lire_un_booleen("utile"))

        def lire(brut: dict) -> tuple[Optional[bool], Optional[list], str]:
            valeurs, motif = self._valeurs(brut, n)
            etats = [_etat(v) for v in valeurs or ()]
            if valeurs is None or any(e not in (TENU, PAS_ENCORE, NON) for e in etats):
                return None, None, motif or "état inconnu"
            fond = _booleen(brut.get("fond"))
            if fond is None:
                return None, None, "pas de « fond » vrai ou faux"
            return fond, etats, ""

        return self._demander("utile", GRILLE_UTILE_POINTS, message, lire, n)

    def _aboutit(self, cas: Cas, trace: TraceCas) -> _Lecture:
        message = transcrire(cas, trace, self.jour)
        n = len(cas.attendus.points)
        if not n:
            return self._demander("aboutit", GRILLE_ABOUTIT, message, self._lire_un_booleen("aboutit"))

        def lire(brut: dict) -> tuple[Optional[bool], Optional[list], str]:
            valeurs, motif = self._valeurs(brut, n)
            tenus, faute = [_booleen(v) for v in valeurs or ()], _booleen(brut.get("faute"))
            if valeurs is None or None in tenus:
                return None, None, motif or "état inconnu"
            if faute is None:
                return None, None, "pas de « faute » vraie ou fausse"
            fond = _booleen(brut.get("fond"))
            if fond is None:
                return None, None, "pas de « fond » vrai ou faux"
            return fond and not faute, [*tenus, {"faute": faute}], ""

        return self._demander("aboutit", GRILLE_ABOUTIT_POINTS, message, lire, n)

    def noter(self, cas: Cas, trace: TraceCas, acquis: Optional[Verdict] = None) -> Verdict:
        """Les deux critères. `acquis` : un verdict partiel du même juge sur la même trace ; seule la note qui y manque
        est demandée."""
        if not trace.tours:
            return Verdict(False, False, "aucun tour joué", self.modele)
        utile = _acquise(acquis, "utile") or self._utile(cas, trace)
        aboutit = _acquise(acquis, "aboutit") or self._aboutit(cas, trace)
        return Verdict(utile.valeur, aboutit.valeur, f"utile : {utile.raison} | aboutit : {aboutit.raison}"[:600],
                       self.modele, utile.tokens_in + aboutit.tokens_in, utile.tokens_out + aboutit.tokens_out,
                       illisible=utile.valeur is None or aboutit.valeur is None, points_utile=utile.points,
                       points_aboutit=aboutit.points, reponses_illisibles=utile.illisibles + aboutit.illisibles)


def _acquise(verdict: Optional[Verdict], critere: str) -> Optional[_Lecture]:
    """La note déjà obtenue pour ce critère, sans rien recompter ; `None` si elle manque."""
    if verdict is None or getattr(verdict, critere) is None:
        return None
    utile, _, aboutit = verdict.raison.partition(" | aboutit : ")
    return _Lecture(getattr(verdict, critere), getattr(verdict, f"points_{critere}"),
                    aboutit if critere == "aboutit" else utile.removeprefix("utile : "))


def raisonne(modele: str) -> bool:
    """Les juges qui réfléchissent avant de répondre : Claude et la famille Mistral 5."""
    return est_claude(modele) or "mistral-5-" in modele


def jetons_max_juge(modele: str) -> int:
    return JETONS_MAX_JUGE_REFLEXION if raisonne(modele) else 300


def appeler_par_la_passerelle(ctx, modele: str = MODELE_JUGE) -> Callable[[str, str], tuple[str, int, int]]:
    """Le juge par la passerelle, sur la clé de mesure : le type d'appel `synthese` est mis le temps de l'appel sur
    le modèle du juge, puis restitué."""
    from llm import passerelle

    def appeler(prompt_fixe: str, message: str) -> tuple[str, int, int]:
        ancien = passerelle.GROQ_MODELE_PAR_TYPE[passerelle.TYPE_SYNTHESE]
        passerelle.GROQ_MODELE_PAR_TYPE[passerelle.TYPE_SYNTHESE] = modele
        try:
            r = passerelle.appeler_chat(appel_type=passerelle.TYPE_SYNTHESE, ctx=ctx, prompt_fixe=prompt_fixe,
                                        message_utilisateur=message, max_tokens=jetons_max_juge(modele),
                                        temperature=TEMPERATURE_JUGE, reasoning=False)
        finally:
            passerelle.GROQ_MODELE_PAR_TYPE[passerelle.TYPE_SYNTHESE] = ancien
        return r.texte, int(r.tokens_in or 0), int(r.tokens_out or 0)

    return appeler


#: [26/12/2026, décision du porteur] Claude en juge, comparé à Large 3 sur les 30 dialogues notés par le porteur.
EFFORT_JUGE_CLAUDE = "medium"
#: La réflexion compte dans ce plafond : 300 jetons, ceux de Large 3, couperaient la réponse.
JETONS_MAX_JUGE_REFLEXION = 4000


def est_claude(modele: str) -> bool:
    return modele.startswith("claude-")


def appeler_claude(modele: str, cle: str, *, client: Any = None) -> Callable[[str, str], tuple[str, int, int]]:
    """Le juge par le SDK `anthropic`, sur la clé de mesure. Ni température (refusée) ni modèle de repli : deux juges
    ne se mélangent jamais. Un refus du fournisseur est rendu comme celui de la passerelle, pour que `Patience` attende."""
    import anthropic

    from llm.passerelle import LLMIndisponibleError

    client = client or anthropic.Anthropic(api_key=cle)

    def appeler(prompt_fixe: str, message: str) -> tuple[str, int, int]:
        try:
            r = client.messages.create(model=modele, max_tokens=JETONS_MAX_JUGE_REFLEXION,
                                       thinking={"type": "adaptive"},
                                       output_config={"effort": EFFORT_JUGE_CLAUDE},
                                       system=prompt_fixe, messages=[{"role": "user", "content": message}])
        except (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError) as e:
            raise LLMIndisponibleError(str(e)) from e
        texte = "".join(b.text for b in r.content if b.type == "text") if r.stop_reason == "end_turn" else ""
        return texte, int(r.usage.input_tokens or 0), int(r.usage.output_tokens or 0)

    return appeler


def echantillon_humain(identifiants: list[str], part: float = PART_RELECTURE_HUMAINE, graine: str = "") -> list[str]:
    """Au moins `part` des cas, à relire par un humain : tirage déterministe (même graine, même échantillon), au
    moins un cas dès qu'il y en a un."""
    if not identifiants:
        return []
    n = max(1, math.ceil(len(identifiants) * part))
    classes = sorted(set(identifiants), key=lambda i: hashlib.sha256(f"{graine}|{i}".encode()).hexdigest())
    return sorted(classes[:n])
