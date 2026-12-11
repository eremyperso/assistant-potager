"""
videos/promo-90s/11_film_16x9/outils/recaler_sur_voix.py — recale le montage sur la durée réelle des voix
===========================================================================================================
Quand une voix change (autre synthétiseur, autre prise), sa durée change et tout ce qui est calé dessus dérive :
plans, raccords, bruitages. Ce script lit la durée réelle de chaque WAV de `assets/audio/` et recale, **sur place**
(sans régénérer : les retouches faites dans Studio sont gardées) :

- `index.html` : début et durée des plans, des voix, des bruitages, de la musique et du film ;
- `compositions/Pxx.html` : la vitesse de l'animation du plan (`tl.timeScale`), pour qu'elle suive sa voix.

Principe : une carte du temps `f`, linéaire par morceaux. Pendant une réplique, l'ancien temps est étiré ou comprimé
à la nouvelle durée de la voix ; entre deux répliques, les silences sont gardés. Un plan qui commençait à tel mot de
la voix commence donc au même mot de la nouvelle voix, et ses animations suivent la même proportion.
Rejouable : si les durées déclarées sont déjà celles des WAV, la carte est l'identité et rien ne change.

Usage (depuis la racine du dépôt) :
    .venv/Scripts/python.exe -I videos/promo-90s/11_film_16x9/outils/recaler_sur_voix.py [--essai]
"""
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
INDEX = RACINE / "index.html"
SEUIL = 0.02  # écart sous lequel une durée n'a pas changé (s)


def duree_wav(chemin: Path) -> float:
    """Durée mesurée par ffprobe : l'en-tête d'un WAV de Gradium (flux continu) ne donne pas sa taille."""
    sortie = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(chemin)],
        capture_output=True, text=True, check=True)
    return float(sortie.stdout.strip())


def lire_attribut(balise: str, nom: str):
    m = re.search(rf'(?<![\w-]){nom}="([^"]*)"', balise)
    return m.group(1) if m else None


def fixer(balise: str, nom: str, valeur: float) -> str:
    return re.sub(rf'(?<![\w-]){nom}="[^"]*"', f'{nom}="{valeur:g}"', balise, count=1)


def carte_du_temps(voix: list[tuple[float, float, float]]):
    """`voix` : (début, durée actuelle, nouvelle durée) triées. Rend `f(t)` linéaire par morceaux."""
    points, decalage = [(0.0, 0.0)], 0.0
    for debut, ancienne, nouvelle in sorted(voix):
        points.append((debut, debut + decalage))
        decalage += nouvelle - ancienne
        points.append((debut + ancienne, debut + ancienne + decalage))
    reste = decalage

    def f(t: float) -> float:
        for (a0, n0), (a1, n1) in zip(points, points[1:]):
            if a0 <= t <= a1:
                return n0 if a1 == a0 else n0 + (t - a0) * (n1 - n0) / (a1 - a0)
        return t + reste

    return f


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    essai = "--essai" in sys.argv
    html = INDEX.read_text(encoding="utf-8")

    # 1. Les voix : début, durée déclarée, durée réelle du WAV
    voix = []
    for balise in re.findall(r"<audio[^>]*id=\"voix-[^>]*>", html):
        src = lire_attribut(balise, "src")
        debut, declaree = float(lire_attribut(balise, "data-start")), float(lire_attribut(balise, "data-duration"))
        reelle = round(duree_wav(RACINE / src), 2)
        voix.append((debut, declaree, reelle if abs(reelle - declaree) > SEUIL else declaree, balise))
    f = carte_du_temps([(d, a, n) for d, a, n, _ in voix])

    # 2. Réécriture des balises (une passe sur le texte)
    def recaler(m):
        balise = m.group(0)
        ident = lire_attribut(balise, "id") or ""
        if "data-start" not in balise or "data-duration" not in balise:
            return balise
        debut, duree = float(lire_attribut(balise, "data-start")), float(lire_attribut(balise, "data-duration"))
        if ident.startswith("voix-"):
            n = next(n for d, a, n, _ in voix if abs(d - debut) < 1e-6)
            return fixer(fixer(balise, "data-start", round(f(debut), 2)), "data-duration", n)
        if ident.startswith("sfx-"):  # le son garde sa durée, seul son départ suit
            return fixer(balise, "data-start", round(f(debut), 2))
        if ident in ("musique", "root") or lire_attribut(balise, "data-composition-id") == "main":
            return fixer(balise, "data-duration", round(f(debut + duree), 2))
        if ident.endswith("-h") and lire_attribut(balise, "data-composition-src"):
            a, b = f(debut), f(debut + duree)
            return fixer(fixer(balise, "data-start", round(a, 2)), "data-duration", round(b - a, 2))
        return balise

    nouveau = re.sub(r"<(?:audio|div)\b[^>]*data-start=[^>]*>", recaler, html)

    # 3. Vitesse d'animation de chaque plan
    plans = {}
    for balise in re.findall(r"<div[^>]*id=\"P\d+-h\"[^>]*>", html):
        pid = lire_attribut(balise, "data-composition-id")
        debut, duree = float(lire_attribut(balise, "data-start")), float(lire_attribut(balise, "data-duration"))
        a, b = f(debut), f(debut + duree)
        plans[pid] = (duree, round(b - a, 2))

    bilan = []
    for pid, (ancienne, nouvelle) in sorted(plans.items()):
        chemin = RACINE / "compositions" / f"{pid}.html"
        src = chemin.read_text(encoding="utf-8")
        k = ancienne / nouvelle if nouvelle else 1.0
        if abs(k - 1) > 0.005:
            m = re.search(r"tl\.timeScale\(([\d.]+)\);", src)
            if m:  # déjà recalé une fois : on compose les deux vitesses
                src = src.replace(m.group(0), f"tl.timeScale({float(m.group(1)) * k:.4f});")
            else:
                src = src.replace("const tl = gsap.timeline({ paused: true });", "const tl = gsap.timeline();")
                src, n = re.subn(rf'\nwindow\.__timelines\["{pid}"\] = tl;',
                                 f'\ntl.timeScale({k:.4f});\nconst __racine = gsap.timeline({{ paused: true }});\n'
                                 f'__racine.add(tl, 0);\nwindow.__timelines["{pid}"] = __racine;', src)
                assert n == 1, f"{pid} : enregistrement de la timeline introuvable"
            src = re.sub(r'(data-composition-id="%s"[^>]*data-duration=")[^"]*"' % pid, rf'\g<1>{nouvelle:g}"', src, count=1)
            if not essai:
                chemin.write_text(src, encoding="utf-8")
        bilan.append((pid, ancienne, nouvelle, k))

    fin = round(f(float(lire_attribut(re.search(r"<div[^>]*id=\"root\"[^>]*>", html).group(0), "data-duration"))), 2)
    print(f"Film : {fin} s")
    for pid, a, n, k in bilan:
        print(f"  {pid} : {a:g} s → {n:g} s (animation ×{k:.3f})")
    for d, a, n, _ in voix:
        if n != a:
            print(f"  voix à {d:g} s : {a:g} s → {n:g} s")
    if not essai:
        INDEX.write_text(nouveau, encoding="utf-8")
    else:
        print("(essai : rien n'est écrit)")


if __name__ == "__main__":
    main()
