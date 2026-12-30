"""tools/essai_lecture.py — Le modèle remplit-il la bonne fiche, une fois informé et bien outillé ?

    python tools/essai_lecture.py --simule                      # le correcteur éprouvé par de fausses réponses : 0 appel
    python tools/essai_lecture.py --exemples 30,51              # ce que le modèle recevrait : 0 appel
    python tools/essai_lecture.py --dry-run                     # le volume et le coût : 0 appel
    python tools/essai_lecture.py --accord N                    # le vrai essai, N = volume annoncé
    python tools/essai_lecture.py --reformulations FICHIER ...  # les phrases d'autres jardiniers, au lieu du scénario

Gaston n'est ni appelé ni modifié, aucun geste n'est écrit. Les phrases des reformulations ne sont JAMAIS affichées ni
copiées dans le dépôt : le rapport ne porte que des numéros d'étape et des notes ; le détail reste à côté du fichier.
Code de sortie : 0 essai terminé, 2 s'il ne peut pas partir ou s'est interrompu.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from tools import rejouer_saison as rejeu  # noqa: E402 — impose APP_ENV=test
from tools.jeu_evaluation import conditions, etat_code, lecture, saison  # noqa: E402

SMALL, LARGE = "mistral/mistral-small-2603", "mistral/mistral-large-4-0"
#: USD par million de jetons (entrée, sortie). Large 4 : 0,70 / 2,10 sur la grille Mistral, 1,36 / 4,18 hors promotion
#: selon une source tierce (relevé du 29/12/2026) ; le devis retient le plus cher.
TARIFS = {SMALL: (0.15, 0.60), LARGE: (1.36, 4.18)}
#: Un jeton relu depuis le cache de Mistral est facturé 10 % du prix d'entrée (documentation, 30/12/2026).
PART_CACHE = 0.10
CARACTERES_PAR_JETON = 3.0     # prudent pour du français et du JSON
#: Relevé du 30/12/2026 : 226 en moyenne pour Large 4 en réflexion basse avec l'ancienne fiche ; la nouvelle est plus détaillée.
JETONS_SORTIE = 450
MARGE_VOLUME = 1.02
#: [US-394 / CA19] Fixés par le porteur le 30/12/2026, avant l'essai : ils ne changent plus au vu d'un résultat.
SEUIL_SAISON, SEUIL_REFORMULATIONS = 90, 85
#: Réflexion comprise : à 1 500, quatre réponses de Large 4 sont revenues vides le 30/12/2026.
MAX_JETONS = 6000


def lire_reformulations(chemin: Path) -> dict[int, str]:
    """`30. ma phrase` par ligne. Le fichier vit hors du dépôt ; une erreur cite le numéro de ligne, jamais la phrase."""
    chemin = Path(chemin).resolve()
    if chemin.is_relative_to(RACINE):
        raise ValueError("le fichier des reformulations doit rester hors du dépôt")
    phrases: dict[int, str] = {}
    for i, ligne in enumerate(chemin.read_text(encoding="utf-8-sig").splitlines(), 1):
        m = re.match(r"^\s*(\d{1,3})\s*[.):-]\s*(\S.*)$", ligne)
        if not m:
            if ligne.strip():
                raise ValueError(f"ligne {i} : attendu « numéro. phrase »")
            continue
        n = int(m.group(1))
        if n in phrases or not 1 <= n <= 135:
            raise ValueError(f"ligne {i} : numéro {n} en double ou hors du scénario")
        phrases[n] = m.group(2).strip()
    if not phrases:
        raise ValueError("aucune phrase lue")
    return phrases


def devis(etapes, phrases, modeles, passages, choix=None) -> dict:
    fixe = len(lecture.CONSIGNE) + len(json.dumps(lecture.outil_noter(), ensure_ascii=False))
    tailles = [fixe + len(m) for e, *_, m in lecture.situations(etapes, phrases) if not choix or e.n in choix]
    entree = sum(tailles) / CARACTERES_PAR_JETON * passages
    couts = {m: (entree * TARIFS[m][0] + len(tailles) * passages * JETONS_SORTIE * TARIFS[m][1]) / 1e6 for m in modeles}
    appels = len(tailles) * passages * len(modeles)
    return {"phrases": len(tailles), "appels": appels, "total": round(appels * MARGE_VOLUME), "couts": couts}


def operations_de(reponse) -> "list | None":
    """Les opérations rendues par `noter`, tous appels du message réunis ; `None` s'il n'y en a aucun."""
    ops, vu = [], False
    for a in reponse.appels or ():
        vu = True
        x = a.arguments if isinstance(a.arguments, dict) else {}
        ops += x["operations"] if isinstance(x.get("operations"), list) else [None]
    return ops if vu else None


def jouer(etapes, phrases, modele: str, passage: int, appeler, sauver=lambda _: None, choix=None) -> list[dict]:
    lignes = []
    for e, phrase, carnet, message in lecture.situations(etapes, phrases):
        if choix and e.n not in choix:
            continue
        r = appeler(modele, e, carnet, message)
        if getattr(r, "statut", "ok") != "ok":
            ops, c = None, lecture.Correction(lecture.PANNE, [r.statut])
        else:
            ops = operations_de(r)
            c = lecture.corriger(e, ops, r.texte, carnet, phrase)
        types = [x["action"] for x in e.effets if not x.get("facultatif")]
        lignes.append({"n": e.n, "modele": modele, "passage": passage, "phrase": phrase, "type": types[0] if types else "rien à noter",
                       "verdict": c.verdict, "motifs": c.motifs, "notes": c.notes, "en_plus": c.en_plus,
                       "natures": c.natures, "provenances": c.provenances,
                       "operations": ops, "texte": r.texte, "ms": getattr(r, "latence_ms", 0),
                       "jetons_entree": getattr(r, "tokens_in", 0), "jetons_cache": getattr(r, "tokens_cache", 0),
                       "jetons_sortie": getattr(r, "tokens_out", 0)})
        sauver(lignes[-1])
    return lignes


def releve_cache(lignes: list[dict], modeles: list[str]) -> list[str]:
    """Ce que le cache de Mistral a servi ; vide pour un essai d'avant ce relevé."""
    mesurees = [x for x in lignes if x.get("jetons_entree")]
    if not mesurees:
        return []
    s = ["", "## Cache de Mistral", "",
         "| Modèle | Messages servis par le cache | Jetons d'entrée relus du cache | $ pour 1 000 messages sans cache | avec le cache | "
         "Médiane si servi | Médiane sinon |", "|---|" + "--:|" * 6]
    for m in modeles:
        g = [x for x in mesurees if x["modele"] == m]
        if not g:
            continue
        entree, cache, sortie = (sum(x.get(k) or 0 for x in g) for k in ("jetons_entree", "jetons_cache", "jetons_sortie"))
        prix_e, prix_s = TARIFS[m]
        plein = (entree * prix_e + sortie * prix_s) / 1000 / len(g)
        reduit = plein - cache * prix_e * (1 - PART_CACHE) / 1000 / len(g)
        servis, autres = ([x["ms"] for x in g if bool(x.get("jetons_cache")) is oui] for oui in (True, False))
        temps = [f"{sorted(t)[len(t) // 2] / 1000:.2f} s" if t else "—" for t in (servis, autres)]
        s.append(f"| {m} | {len(servis)} sur {len(g)} | {100 * cache / entree:.0f} % | {plein:.2f} | {reduit:.2f} | {temps[0]} | {temps[1]} |")
    return s + ["", "Coûts calculés avec les tarifs du programme (le plus cher relevé). « 0 » veut dire : non servi, ou non indiqué par Mistral."]


def part_juste(lignes, cle: str = "verdict") -> str:
    """« 118 sur 127 (93 %) », les messages où rien n'est à noter mis à part."""
    ecrit = [x for x in lignes if x["type"] != "rien à noter"]
    justes = sum(x[cle] == lecture.JUSTE for x in ecrit)
    return f"{justes} sur {len(ecrit)} ({100 * justes / max(1, len(ecrit)):.0f} %)"


def comparer_notes(lignes: list[dict]) -> list[str]:
    """[US-392 / CA7] L'ancienne et la nouvelle note des mêmes réponses, côte à côte ; aucune phrase citée."""
    a_part = saison.complement()["a_trancher"]
    s = ["", "## Ancienne et nouvelle note des mêmes réponses", "",
         "| Modèle | Avant | Maintenant | Maintenant, sans les étapes à trancher |", "|---|--:|--:|--:|"]
    for m in dict.fromkeys(x["modele"] for x in lignes):
        g = [x for x in lignes if x["modele"] == m]
        s.append(f"| {m} | {part_juste(g, 'avant')} | {part_juste(g)} | {part_juste(x for x in g if x['n'] not in a_part)} |")
    s += ["", "| Étape | Modèle | Passage | Avant | Maintenant |", "|--:|---|--:|---|---|"]
    return s + [f"| {x['n']} | {x['modele'].split('/')[-1]} | {x['passage']} | {x['avant']} | {x['verdict']} |"
                for x in lignes if x["avant"] != x["verdict"]]


def par_passage(lignes: list[dict], modeles: list[str], seuil: int) -> list[str]:
    """[US-394 / CA18, CA19] Chaque passage face aux seuils, puis les étapes qui changent de note. Le porteur conclut, pas le code."""
    a_part = saison.complement()["a_trancher"]
    s = ["", "## Seuils du porteur, passage par passage", "",
         f"À chaque passage : {seuil} % de justes au moins, aucun geste perdu. Le porteur conclut par écrit.", "",
         "| Modèle | Passage | Justes | Sans les étapes à trancher | Gestes perdus |", "|---|--:|--:|--:|---|"]
    for m in modeles:
        for p in sorted({x["passage"] for x in lignes if x["modele"] == m}):
            g = [x for x in lignes if x["modele"] == m and x["passage"] == p]
            perdus = [str(x["n"]) for x in g if x["verdict"] == lecture.PERDU]
            s.append(f"| {m} | {p} | {part_juste(g)} | {part_juste(x for x in g if x['n'] not in a_part)} | {', '.join(perdus) or 'aucun'} |")
    s += ["", "## Étapes instables d'un passage à l'autre", ""]
    instables = []
    for m in modeles:
        notes = defaultdict(list)
        for x in lignes:
            if x["modele"] == m:
                notes[x["n"]].append(x["verdict"])
        instables += [f"- étape {n}, {m.split('/')[-1]} : {' puis '.join(v)}" for n, v in sorted(notes.items()) if len(set(v)) > 1]
    if not instables and max((x["passage"] for x in lignes), default=1) == 1:
        return s + ["Un seul passage : la stabilité n'est pas mesurée."]
    return s + (instables or ["Aucune."])


def par_nature(lignes: list[dict], modeles: list[str]) -> list[str]:
    """[US-394 / CA18] Les erreurs séparées par nature ; une étape peut en porter plusieurs. Des numéros, aucune phrase."""
    s = ["", "## Erreurs par nature", "", "| Modèle | Nature | Réponses | Étapes |", "|---|---|--:|---|"]
    for m in modeles:
        for nature in lecture.NATURES:
            n = [x["n"] for x in lignes if x["modele"] == m and nature in x.get("natures", ())]
            s.append(f"| {m} | {nature} | {len(n)} | {', '.join(map(str, sorted(set(n)))) or '—'} |")
    p = [x for x in lignes if x.get("provenances")]
    return s + ["", f"Valeurs données comme dites que la phrase ne montre pas (signalées, sans effet sur la note) : {len(p)} réponse(s)"
                + (f", étapes {', '.join(map(str, sorted({x['n'] for x in p})))}" if p else "") + "."]


def cout_reel(lignes: list[dict]) -> float:
    """Le coût des réponses reçues, cache non déduit, aux tarifs du programme."""
    return sum((x.get("jetons_entree") or 0) * TARIFS[x["modele"]][0] + (x.get("jetons_sortie") or 0) * TARIFS[x["modele"]][1]
               for x in lignes) / 1e6


def rapport(lignes: list[dict], entete: dict, secret: bool) -> str:
    s = ["# Essai de lecture : le modèle remplit-il la bonne fiche ?", "", *(f"- {k} : {v}" for k, v in entete.items()), ""]
    modeles = list(dict.fromkeys(x["modele"] for x in lignes))
    s += ["| Modèle | Phrases à noter | Justes | dont stables à chaque passage | Messages dits à la suite d'un autre : justes | Note à relire | Question à relire | Question inutile | Fiche fausse "
          "| Geste perdu | Panne | Rien à noter : justes | Temps médian |", "|---|" + "--:|" * 12]
    for m in modeles:
        tout = [x for x in lignes if x["modele"] == m]
        ecrit, muet = [x for x in tout if x["type"] != "rien à noter"], [x for x in tout if x["type"] == "rien à noter"]
        v, par = Counter(x["verdict"] for x in ecrit), defaultdict(list)
        for x in ecrit:
            par[x["n"]].append(x["verdict"])
        suite = [x for x in ecrit if x["n"] in lecture.suites()]
        stables = sum(all(y == lecture.JUSTE for y in vs) for vs in par.values())
        ms = sorted(x["ms"] for x in tout)[len(tout) // 2]
        s.append(f"| {m} | {len(ecrit)} | {v[lecture.JUSTE]} ({100 * v[lecture.JUSTE] / max(1, len(ecrit)):.0f} %) | {stables} sur {len(par)} | "
                 + f"{sum(x['verdict'] == lecture.JUSTE for x in suite)} sur {len(suite)} | "
                 + " | ".join(str(v[k]) for k in (lecture.NOTE_A_RELIRE, lecture.QUESTION_A_RELIRE, lecture.QUESTION_INUTILE, lecture.FAUX, lecture.PERDU, lecture.PANNE))
                 + f" | {sum(x['verdict'] == lecture.JUSTE for x in muet)} sur {len(muet)} | {ms} ms |")
    a_part = saison.complement()["a_trancher"]
    s += ["", f"Sans les étapes dont l'attendu n'est pas encore tranché ({', '.join(map(str, a_part))}) : "
          + " ; ".join(f"{m} {part_juste(x for x in lignes if x['modele'] == m and x['n'] not in a_part)}" for m in modeles) + "."]
    s += par_passage(lignes, modeles, SEUIL_REFORMULATIONS if secret else SEUIL_SAISON)
    s += par_nature(lignes, modeles)
    s += ["", "## Temps de réponse du modèle (secondes)", "",
          "| Modèle | Le plus court | Médiane | 9 sur 10 sous | Le plus long | Moyenne |", "|---|" + "--:|" * 5]
    for m in modeles:
        t = sorted(x["ms"] / 1000 for x in lignes if x["modele"] == m and x["verdict"] != lecture.PANNE) or [0]
        s.append(f"| {m} | " + " | ".join(f"{v:.2f}" for v in (t[0], t[len(t) // 2], t[int(0.9 * (len(t) - 1))], t[-1], sum(t) / len(t))) + " |")
    s += releve_cache(lignes, modeles)
    s += ["", "## Par type de geste (justes / essais)", "", "| Geste | " + " | ".join(modeles) + " |", "|---|" + "--:|" * len(modeles)]
    for t in dict.fromkeys(x["type"] for x in lignes):
        s.append(f"| {t} | " + " | ".join(
            f"{sum(x['verdict'] == lecture.JUSTE for x in g)}/{len(g)}" for m in modeles
            for g in [[x for x in lignes if x["type"] == t and x["modele"] == m]]) + " |")
    s += ["", "## Étapes non justes", ""]
    for x in lignes:
        if x["verdict"] != lecture.JUSTE:
            s.append(f"- {lecture.SIGNE[x['verdict']]} étape {x['n']}, {x['modele'].split('/')[-1]}, passage {x['passage']} : {x['verdict']}"
                     + ("" if secret else f" — {' ; '.join(x['motifs'])}"))
    if not secret:
        s += ["", "## Questions à relire par le porteur", "",
              "Utile (il manquait vraiment quelque chose), ou simple demande de permission ? Aucune n'est comptée comme juste.", "",
              "| Étape | Modèle | Phrase | Question posée |", "|--:|---|---|---|"]
        for n, m, phrase, question in dict.fromkeys((x["n"], x["modele"], x["phrase"], x["texte"]) for x in lignes
                                                    if x["verdict"] in (lecture.QUESTION_A_RELIRE, lecture.QUESTION_INUTILE)):
            s.append(f"| {n} | {m.split('/')[-1]} | {phrase} | {' '.join(question.replace('|', '/').split())} |")
        s += ["", "## Notes à relire par le porteur", "", "| Étape | Modèle | Phrase | Note gardée |", "|--:|---|---|---|"]
        vues = {(x["n"], x["modele"], n, x["phrase"]): None for x in lignes for n in [*x["notes"], *x["en_plus"]] if n}
        for n, m, note, phrase in vues:
            s.append(f"| {n} | {m.split('/')[-1]} | {phrase} | {' '.join(note.replace('|', '/').split())} |")
    return "\n".join(s) + "\n"


# ── les fausses réponses ─────────────────────────────────────────────────────
class _Fausse:
    def __init__(self, ops=None, texte=""):
        from types import SimpleNamespace
        self.texte, self.statut, self.latence_ms = texte, "ok", 0
        self.appels = (SimpleNamespace(nom="noter", arguments={"operations": ops}),) if ops else ()


def sabotages(ops: list[dict]) -> dict[str, _Fausse]:
    """Chaque réponse est fausse d'UNE chose ; toutes doivent être vues."""
    premiere = ops[0]
    un = lambda **c: _Fausse([{k: v for k, v in {**premiere, **c}.items() if v is not None}, *ops[1:]])  # noqa: E731
    dite = lambda valeur, **autres: {"valeur": valeur, **autres, "source": "dite"}  # noqa: E731
    inconnue = {"source": "inconnue"}
    mesure = next((c for c in ("quantite", "poids") if c in premiere), None)
    faux = {"geste perdu": _Fausse(texte="Je vais noter ce geste."), "question": _Fausse(texte="Tu veux que je le note ?"),
            "autre geste": un(type="eclaircie"), "parcelle inventée": un(parcelle=dite("Planche de nulle part")),
            "geste inventé": _Fausse([*ops, {"type": "recolte", "date": dite("2026-01-01"), "culture": "melon", "poids": dite(3, unite="kg")}])}
    if mesure:
        faux["quantité fausse"] = un(**{mesure: {**premiere[mesure], "valeur": premiere[mesure]["valeur"] * 10}})
        faux["quantité oubliée"] = un(**{mesure: None})
        faux["quantité dite inconnue"] = un(**{mesure: inconnue})
    if premiere["type"] in lecture.SANS_QUANTITE:
        faux["quantité inventée"] = un(quantite=dite(37, unite="degrés"))
    if premiere.get("culture"):
        faux["autre culture"] = un(culture="melon")
        faux["variété inventée"] = un(variete=dite("Zorglub"))
    if premiere.get("variete") and premiere.get("culture") == "tomate":
        faux["l'autre variété du potager"] = un(variete=dite("coeur de boeuf" if "cerise" in premiere["variete"]["valeur"] else "cerise"))
    if premiere.get("date"):
        faux["autre date"] = un(date=dite("2026-01-01"))
        faux["date dite inconnue"] = un(date=inconnue)
    if "poids" in premiere and "quantite" in premiere:
        faux["le poids noté, les pieds oubliés"] = un(quantite=None, note=f"{premiere['quantite']['valeur']} pieds")
        faux["poids faux"] = un(poids=dite(premiere["poids"]["valeur"] * 10, unite="kg"))
    if premiere.get("touche") == "godets":
        faux["plants en place au lieu de godets"] = un(touche="en_place")
        faux["ne dit pas où est la perte"] = un(touche="inconnu")
    if premiere["type"] in ("don", "vendu"):
        faux["don et vente confondus"] = un(type="vendu" if premiere["type"] == "don" else "don")
    if premiere.get("origine"):
        faux["origine fausse"] = un(origine="achete" if premiere["origine"] == "godets" else "godets")
    if premiere["type"] == "fin_culture":
        faux["fin de culture notée en perte"] = un(type="perte", touche="en_place")
    faux["chiffre inventé dans la note"] = un(note="987 plants restants")
    if len(ops) > 1:
        faux["une opération oubliée"] = _Fausse(ops[1:])
    return faux


def dire_fiche(ops: "list | None") -> str:
    def case(v) -> str:
        if isinstance(v, dict):
            return " ".join(str(x) for x in (v.get("valeur"), v.get("unite"), f"({v.get('source')})") if x is not None)
        return ", ".join(map(str, v)) if isinstance(v, list) else str(v)
    return " + ".join(", ".join(f"{k} {case(v)}" for k, v in o.items() if v is not None) for o in ops or ()) or "aucune fiche"


def simuler(etapes, sortie: "Path | None" = None) -> int:
    """Soumet au correcteur les bonnes réponses, puis les fausses ; `sortie` reçoit le détail, à relire à l'œil."""
    defauts, vus, detail = [], Counter(), []
    for e, phrase, carnet, _ in lecture.situations(etapes):
        parfaite = lecture.fiche_parfaite(e, carnet)
        bonne = lecture.corriger(e, parfaite or None, "", carnet)
        if bonne.verdict != lecture.JUSTE:
            defauts.append(f"étape {e.n} : la bonne réponse est refusée")
        detail += [f"\n## Étape {e.n}", "", f"- Phrase : « {phrase} »", f"- Recette : {e.attendu}", "",
                   "| Réponse fabriquée | Contenu | Note | Raison donnée par le correcteur |", "|---|---|---|---|",
                   f"| **Bonne réponse** | {dire_fiche(parfaite)} | {lecture.SIGNE[bonne.verdict]} {bonne.verdict} | |"]
        if not parfaite:
            continue
        for nom, r in sabotages(parfaite).items():
            vus[nom] += 1
            c = lecture.corriger(e, operations_de(r), r.texte, carnet)
            contenu = f"« {r.texte} »" if r.texte else dire_fiche(operations_de(r))
            detail.append(f"| {nom} | {contenu} | {lecture.SIGNE[c.verdict]} {c.verdict} | {' ; '.join(c.motifs)} |")
            if c.verdict == lecture.JUSTE:
                defauts.append(f"étape {e.n} : « {nom} » n'est pas vu")
    if sortie:
        sortie.parent.mkdir(parents=True, exist_ok=True)
        sortie.write_text("\n".join([
            "# Vérification du correcteur", "", "Aucun modèle n'a répondu ici : toutes les réponses sont fabriquées par `tools/essai_lecture.py`.",
            "", f"{len(etapes)} bonnes réponses, {sum(vus.values())} fausses, {len(defauts)} défaut(s) du correcteur.", *detail]) + "\n", encoding="utf-8")
        print(f"Détail : {sortie}")
    print(f"{len(etapes)} bonnes réponses et {sum(vus.values())} fausses soumises au correcteur")
    print("\n".join(f"  {n:>4} × {k}" for k, n in vus.items()))
    print("\n".join(f"❌ {d}" for d in defauts) or "✅ toutes les bonnes sont acceptées, toutes les fausses sont vues")
    return 1 if defauts else 0


def rejuger(etapes, essai: Path) -> int:
    """Renote les réponses enregistrées d'un essai (son dossier, ou son fichier de réponses), sans aucun appel ; le rapport
    d'origine n'est pas touché. Le nouveau rapport va toujours dans `rapports_evaluation/`."""
    essai = Path(essai)
    source = essai if essai.is_file() else next(essai.glob("lecture_*_reponses.json"))
    dossier = RACINE / "rapports_evaluation" / source.name.removesuffix("_reponses.json")
    lignes = json.loads(source.read_text(encoding="utf-8"))
    phrases = {x["n"]: x["phrase"] for x in lignes} if "reformulations" in source.name else None
    changes = 0
    for x in lignes:
        x["avant"] = x["verdict"]
    for e, phrase, carnet, _ in lecture.situations(etapes, phrases):
        for x in lignes:
            if x["n"] == e.n and x["verdict"] != lecture.PANNE:
                c = lecture.corriger(e, x["operations"], x["texte"], carnet, phrase)
                changes += c.verdict != x["verdict"]
                x |= {"verdict": c.verdict, "motifs": c.motifs, "notes": c.notes, "en_plus": c.en_plus,
                      "natures": c.natures, "provenances": c.provenances}
    entete = {"renoté le": f"{datetime.now():%d/%m/%Y %H:%M}", "réponses": source.name, "notes changées": f"{changes} sur {len(lignes)}"}
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "RAPPORT_RENOTE.md").write_text(
        rapport(lignes, entete, phrases is not None) + "\n".join(comparer_notes(lignes)) + "\n", encoding="utf-8")
    print(f"{changes} notes changées sur {len(lignes)} : {dossier / 'RAPPORT_RENOTE.md'}")
    for m in dict.fromkeys(x["modele"] for x in lignes):
        g = [x for x in lignes if x["modele"] == m]
        print(f"  {m} : {part_juste(g, 'avant')} avant, {part_juste(g)} maintenant")
    return 0


def avec_reflexion(preparer, niveau: "str | None"):
    """Ajoute `reasoning_effort` à la requête : l'application ne l'envoie jamais à Mistral, et Large 4 prend alors « high »."""
    return lambda kwargs, modele: {**preparer(kwargs, modele), **({"reasoning_effort": niveau} if niveau else {})}


def cle_cache() -> str:
    """La même pour tous les messages, et une autre dès que la fiche ou la consigne change."""
    fixe = lecture.CONSIGNE + json.dumps(lecture.outil_noter(), ensure_ascii=False, sort_keys=True)
    return "lecture-" + hashlib.sha256(fixe.encode()).hexdigest()[:16]


def avec_cache(preparer):
    """Demande à Mistral de réutiliser le début de l'envoi ; `extra_body`, car le client Groq ne connaît pas ce réglage."""
    cle = cle_cache()

    def requete(kwargs, modele):
        r = preparer(kwargs, modele)
        return {**r, "extra_body": {**(r.get("extra_body") or {}), "prompt_cache_key": cle}}
    return requete


# ── le vrai essai ────────────────────────────────────────────────────────────
def essayer(etapes, phrases, args, plan) -> int:
    from llm import contexte_appel, passerelle
    from tools import evaluer_dialogues as ed
    from tools.jeu_evaluation.patience import Patience

    secret = phrases is not None
    cle = rejeu.cle_de_mesure()
    dossier = RACINE / "rapports_evaluation" / f"lecture_{datetime.now():%Y%m%d_%H%M%S}{'_reformulations' if secret else ''}"
    dossier.mkdir(parents=True)
    detail = (args.reformulations.resolve().parent if secret else dossier) / f"{dossier.name}_reponses.json"
    code, compteur = etat_code.ecrire_etat(dossier), rejeu.Compteur(plan["total"])
    contexte_appel.demarrer_outil()
    lignes, arret = [], ""
    entete = {"date": f"{datetime.now():%d/%m/%Y %H:%M}", "phrases": "reformulations" if secret else "scénario", "passages": args.passages, "empreinte de la fiche et de la consigne": cle_cache(),
              "réflexion": args.reflexion or "non précisée (réglage par défaut du modèle)",
              "commit": f"{code.get('commit_court')}" + ("" if code.get("copie_propre") else " + modifications locales")}

    def sauver(ligne=None) -> None:
        if ligne:
            lignes.append(ligne)
        entete["appels faits"] = f"{compteur.appels} sur {plan['total']} acceptés"
        entete["jetons"] = f"{compteur.jetons[0]} en entrée, {compteur.jetons[1]} en sortie"
        entete["coût"] = f"{cout_reel(lignes):.2f} $ au plus, cache non déduit"
        entete["cache"] = f"demandé ; {sum(x['jetons_cache'] or 0 for x in lignes)} jetons d'entrée relus du cache"
        if arret:
            entete["⚠️ INTERROMPU"] = arret
        detail.write_text(json.dumps(lignes, ensure_ascii=False, indent=1), encoding="utf-8")
        if lignes:
            (dossier / "RAPPORT.md").write_text(rapport(lignes, entete, secret), encoding="utf-8")

    with ExitStack() as pile:
        pile.enter_context(ed.cle_branchee(cle))
        pile.enter_context(conditions.figees(rejeu.JOUR))
        ctx, _session = rejeu.preparer_potager("lecture")
        ancien = dict(passerelle.GROQ_MODELE_PAR_TYPE)
        pile.callback(setattr, passerelle, "_preparer_requete", passerelle._preparer_requete)
        passerelle._preparer_requete = avec_cache(avec_reflexion(passerelle._preparer_requete, args.reflexion))
        pile.callback(lambda: (passerelle.GROQ_MODELE_PAR_TYPE.clear(), passerelle.GROQ_MODELE_PAR_TYPE.update(ancien),
                               passerelle.reinitialiser_capacites_outils()))
        suivi = Patience(compteur.suivre(passerelle.appeler_chat_outils))

        def appeler(modele, _etape, _carnet, message):
            passerelle.GROQ_MODELE_PAR_TYPE["compagnon"] = modele
            return suivi(ctx=ctx, appel_type="compagnon", outils=[lecture.outil_noter()], prompt_fixe=lecture.CONSIGNE,
                         message_utilisateur=message, tool_choice="auto", max_tokens=MAX_JETONS, temperature=0.0, reasoning=False)

        try:
            for modele in args.modeles:
                for passage in range(1, args.passages + 1):
                    jouer(etapes, phrases, modele, passage, appeler, sauver, args.etapes)
                    print(f"{modele} passage {passage} terminé", flush=True)
        except (rejeu.VolumeDepasseError, passerelle.LLMIndisponibleError) as e:
            arret = str(e)
            print(f"⚠️ Essai interrompu : {e}")
        sauver()
    print(f"Rapport : {dossier / 'RAPPORT.md'}")
    return 2 if arret else 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Essai de lecture : la bonne fiche, sans rien écrire")
    p.add_argument("--simule", action="store_true", help="éprouve le correcteur avec de fausses réponses : 0 appel")
    p.add_argument("--rejuger", type=Path, help="renote les réponses enregistrées d'un essai : 0 appel")
    p.add_argument("--exemples", help="montre ce que le modèle recevrait, par exemple 30,51 : 0 appel")
    p.add_argument("--dry-run", action="store_true", help="annonce le volume et le coût : 0 appel")
    p.add_argument("--reformulations", type=Path, help="fichier hors du dépôt, une ligne par phrase : « 30. ma phrase »")
    p.add_argument("--etapes", type=lambda t: {int(x) for x in t.split(",")}, help="seulement ces étapes, par exemple 32,42")
    p.add_argument("--passages", type=int, default=3)
    p.add_argument("--modeles", nargs="+", choices=list(TARIFS), default=[SMALL, LARGE])
    p.add_argument("--reflexion", choices=("none", "low", "medium", "high"), help="niveau de réflexion demandé au modèle")
    p.add_argument("--accord", type=int, help="le volume annoncé par --dry-run, accepté par le porteur")
    args = p.parse_args(argv)
    if args.passages < 1:
        p.error("au moins un passage")
    etapes = lecture.charger()
    if args.simule:
        return simuler(etapes, RACINE / "rapports_evaluation" / "VERIFICATION_CORRECTEUR.md")
    if args.rejuger:
        return rejuger(etapes, args.rejuger)
    if args.exemples:
        voulues = {int(x) for x in args.exemples.split(",")}
        for e, _p, _c, message in lecture.situations(etapes):
            if e.n in voulues:
                print(f"═══ étape {e.n}\n{message}\n")
        return 0
    try:
        phrases = lire_reformulations(args.reformulations) if args.reformulations else None
    except (ValueError, OSError) as e:
        print(f"Reformulations refusées : {e}")
        return 2
    plan = devis(etapes, phrases, args.modeles, args.passages, args.etapes)
    print(f"{plan['phrases']} phrases × {args.passages} passage(s) × {len(args.modeles)} modèle(s) : {plan['appels']} appels, {plan['total']} au plus")
    print("\n".join(f"  {m} : ≈ {c:.2f} $" for m, c in plan["couts"].items()) + f"\n  total estimé ≈ {sum(plan['couts'].values()):.2f} $")
    if args.dry_run:
        return 0
    if LARGE in args.modeles and not args.reflexion:
        print("Rien n'est lancé : sans --reflexion, Large 4 réfléchit au plus haut. Demandez --reflexion low.")
        return 2
    if args.accord != plan["total"]:
        print(f"Rien n'est lancé : il faut l'accord du porteur, puis --accord {plan['total']}.")
        return 2
    return essayer(etapes, phrases, args, plan)


if __name__ == "__main__":
    sys.exit(main())
