"""[Plan G2, 1.3] L'état du code mesuré : chaque dossier de mesure porte le commit qui l'a produite.

Deux mesures ne se comparent qu'à code connu (RAPPORT_AUDIT §6, étape 0). Au lancement, le lanceur écrit dans le
dossier de sortie :

- `ETAT_CODE.json` : commit, branche, date du commit, et la liste des fichiers modifiés ou non suivis ;
- `etat_mesure.diff` : le diff des fichiers suivis par rapport au commit, quand la copie de travail n'est pas propre,
  pour que le code réellement mesuré se reconstitue (`git apply` sur le commit).

Pour les mesures antérieures au 02/12/2026, `etiqueter_anciennes` déduit un commit **estimé** : le dernier commit de la
branche avant la date de la mesure. Il est marqué `"estime": true` : le code exact n'est pas connu, la copie de
travail ayant souvent été modifiée sans commit.
"""
from __future__ import annotations

import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional

RACINE = Path(__file__).resolve().parents[2]
FICHIER_ETAT = "ETAT_CODE.json"
FICHIER_DIFF = "etat_mesure.diff"


def _git(*args: str, racine: Path = RACINE) -> Optional[str]:
    try:
        sortie = subprocess.run(["git", *args], cwd=racine, capture_output=True, text=True, encoding="utf-8",
                                errors="replace", check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return sortie.stdout


def etat_du_code(racine: Path = RACINE) -> dict:
    """Commit, branche et modifications locales. `commit` vaut `None` hors d'un dépôt git."""
    commit = (_git("rev-parse", "HEAD", racine=racine) or "").strip() or None
    statut = _git("status", "--porcelain", racine=racine) or ""
    modifies = [ligne[3:].strip().strip('"') for ligne in statut.splitlines() if ligne.strip()]
    return {
        "commit": commit,
        "commit_court": commit[:7] if commit else None,
        "branche": (_git("rev-parse", "--abbrev-ref", "HEAD", racine=racine) or "").strip() or None,
        "date_commit": (_git("log", "-1", "--format=%cI", racine=racine) or "").strip() or None,
        "copie_propre": not modifies,
        "fichiers_modifies": modifies,
        "estime": False,
        "releve_le": datetime.now().isoformat(timespec="seconds"),
    }


def ecrire_etat(dossier: Path, racine: Path = RACINE) -> dict:
    """Écrit `ETAT_CODE.json` (et `etat_mesure.diff` si la copie n'est pas propre) dans le dossier de la mesure."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    etat = etat_du_code(racine)
    if not etat["copie_propre"]:
        diff = _git("diff", "HEAD", racine=racine) or ""
        if diff:
            (dossier / FICHIER_DIFF).write_text(diff, encoding="utf-8")
            etat["diff"] = FICHIER_DIFF
    (dossier / FICHIER_ETAT).write_text(json.dumps(etat, ensure_ascii=False, indent=1), encoding="utf-8")
    return etat


def lire_etat(dossier: Path) -> Optional[dict]:
    chemin = Path(dossier) / FICHIER_ETAT
    return json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else None


def resume_etat(etat: Optional[dict]) -> str:
    """Une ligne pour l'en-tête du rapport."""
    if not etat or not etat.get("commit"):
        return "code : commit inconnu"
    texte = f"code : `{etat['commit_court']}` ({etat.get('branche') or '?'})"
    if etat.get("estime"):
        texte += " **estimé** d'après la date"
    elif not etat.get("copie_propre"):
        texte += f" + {len(etat.get('fichiers_modifies', []))} fichier(s) non commité(s), voir `{FICHIER_DIFF}`"
    return texte


def _date_de_la_mesure(dossier: Path) -> Optional[str]:
    """La date écrite dans les `resultats_*.json` du dossier. Un dossier sans résultats (relecture, dossier d'audit)
    n'est pas une mesure : `None`."""
    for chemin in sorted(dossier.glob("resultats_*.json")):
        try:
            date = json.loads(chemin.read_text(encoding="utf-8")).get("date")
        except (OSError, ValueError):
            continue
        if date:
            return date
    return None


def etiqueter_anciennes(racine_mesures: Path, racine: Path = RACINE, *, ecrire: bool = True) -> list[tuple[str, dict]]:
    """Pose un `ETAT_CODE.json` **estimé** dans chaque dossier de mesure qui n'en a pas. Ne remplace jamais un état
    relevé au lancement."""
    faits: list[tuple[str, dict]] = []
    for dossier in sorted(p for p in Path(racine_mesures).iterdir() if p.is_dir()):
        if lire_etat(dossier) is not None:
            continue
        date = _date_de_la_mesure(dossier)
        if not date:
            continue
        commit = (_git("rev-list", "-1", f"--before={date}", "HEAD", racine=racine) or "").strip() or None
        etat = {
            "commit": commit,
            "commit_court": commit[:7] if commit else None,
            "branche": None,
            "date_commit": ((_git("log", "-1", "--format=%cI", commit, racine=racine) or "").strip() or None)
            if commit else None,
            "copie_propre": None,
            "fichiers_modifies": [],
            "estime": True,
            "date_mesure": date,
            "diff": FICHIER_DIFF if (dossier / FICHIER_DIFF).exists() else None,
            "note": "Commit estimé après coup (dernier commit avant la date de la mesure). La copie de travail était "
                    "peut-être modifiée : si `etat_mesure.diff` existe, il a été relevé à la main à l'époque.",
            "releve_le": datetime.now().isoformat(timespec="seconds"),
        }
        if ecrire:
            (dossier / FICHIER_ETAT).write_text(json.dumps(etat, ensure_ascii=False, indent=1), encoding="utf-8")
        faits.append((dossier.name, etat))
    return faits


if __name__ == "__main__":  # python -m tools.jeu_evaluation.etat_code [dossier] [--essai]
    import sys

    cible = Path(next((a for a in sys.argv[1:] if not a.startswith("--")), RACINE / "rapports_evaluation"))
    for nom, etat in etiqueter_anciennes(cible, ecrire="--essai" not in sys.argv):
        print(f"{nom:40} {etat['commit_court'] or '?':8} (mesure du {etat['date_mesure'][:16]})"
              + (" + diff d'époque" if etat.get("diff") else ""))
