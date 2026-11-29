"""Construit le film HyperFrames 9:16 (index.html + compositions/) à partir des planches validées.

Source : `05_planches/generer_planches.py` (une fonction par plan, image clé du storyboard). Chaque élément
de premier niveau d'une planche est enveloppé dans un calque animé `<sc>-e<n>` ; son entrée est calée sur
un mot de la voix (`REPERES`, temps relatifs au début du plan, tirés de `04_storyboard/STORYBOARD.md`).
Usage (depuis la racine du dépôt) : .venv/Scripts/python.exe -I videos/promo-90s/08_film/outils/construire.py [--inventaire]
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

FILM = Path(__file__).resolve().parent.parent
PROMO = FILM.parent
sys.stdout.reconfigure(encoding="utf-8")

_spec = importlib.util.spec_from_file_location("gp", PROMO / "05_planches/generer_planches.py")
gp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gp)

POLICES = (FILM / "assets/fonts/polices.css").read_text(encoding="utf-8")

# --------------------------------------------------------------------------- plans : (id, début, durée)
PLANS = [("S00_P02", 0.0, 6.9), ("S00_P03", 6.9, 4.5), ("S01_P01", 11.4, 8.2),
         ("S02_P01", 19.6, 5.0), ("S02_P02", 24.6, 6.0), ("S03_P01", 30.6, 3.7), ("S03_P02", 34.3, 2.1),
         ("S03_P03", 36.4, 3.0), ("S04_P01", 39.4, 3.0), ("S04_P02", 42.4, 4.8), ("S05_P01", 47.2, 3.7),
         ("S05_P02", 50.9, 5.3), ("S06_P01", 56.2, 5.4), ("S06_P02", 61.6, 3.8), ("S07_P01", 65.4, 5.6),
         ("S08_P01", 71.0, 4.8), ("S09_P01", 75.8, 6.0), ("S10_P01", 81.8, 2.8), ("S10_P02", 84.6, 9.4)]
DUREE = 94.0
COUPES = {"S06_P02"}   # coupe sèche (alerte) : le plan précédent ne s'efface pas

# Temps d'entrée de chaque élément de premier niveau (relatif au plan), dans l'ordre de la planche.
REPERES = {
    "S00_P02": [-1, -1, -1, 5.2],   # -1 : déjà à l'écran à la première image (accroche)
    "S00_P03": [0.0, 3.4, 0.7, 0.0, 1.1, 2.0],
    "S01_P01": [0.0, 0.6, 0.1, 2.5, 2.65, 2.8, 2.95, 5.5],
    "S02_P01": [0.0, 0.0, 0.2, 3.2],
    "S02_P02": [0.0, 4.2, 1.2, 0.3],
    "S03_P01": [0.0, 0.28, 1.08, 1.8, 2.76, 0.0],
    "S03_P02": [1.1, 0.0, 0.08, 0.16, 0.24, 0.32, 0.4, 0.48, 1.15],
    "S03_P03": [0.0, 1.56, 0.0, 0.12, 1.6],
    "S04_P01": [0.0, 1.3, 0.0, 0.2, 1.3, 2.4],
    "S04_P02": [3.0, 3.0, 3.2, 1.0],
    "S05_P01": [0.0, 2.76, 0.0, 0.3, 0.8, 1.4, 1.9, 2.5, 3.0],
    "S05_P02": [0.0, 0.0, 0.6, 2.0, 3.0, 4.1],
    "S06_P01": [0.0, 0.0, 4.6, 0.44, 2.76],
    "S06_P02": [0.0, 0.0, 0.4, 0.4],
    "S07_P01": [0.0, 0.8, 0.76, 0.88, 1.0, 0.0, 1.9],
    "S08_P01": [0.0, 3.96, 0.6, 2.28, 0.8, 2.4],
    "S09_P01": [0.0, 0.5, 0.6, 2.1, 2.3, 3.3, 4.2],
    "S10_P01": [0.0, 0.3],
    "S10_P02": [0.0, 0.28, 2.5, 4.5],
}

# --------------------------------------------------------------------------- outils
VIDES = {"img", "br", "hr", "input", "meta", "link", "use", "path", "circle", "ellipse", "source"}


def premier_niveau(html):
    """Découpe un fragment HTML en éléments de premier niveau (texte entre eux ignoré)."""
    morceaux, prof, debut = [], 0, None
    for m in re.finditer(r"<(/?)([a-zA-Z][\w-]*)[^>]*?(/?)>", html):
        ferme, nom, auto = m.group(1), m.group(2).lower(), m.group(3)
        if ferme:
            prof -= 1
            if prof == 0:
                morceaux.append(html[debut:m.end()])
        elif auto or nom in VIDES:
            if prof == 0:
                morceaux.append(m.group(0))
        else:
            if prof == 0:
                debut = m.start()
            prof += 1
    return morceaux


def classe(el):
    m = re.match(r'<\w+[^>]*class="([^"]*)"', el)
    return m.group(1).split()[0] if m else re.match(r"<(\w+)", el).group(1)


def origine(el):
    """Point d'appui (px du cadre) d'un élément positionné en ligne : centre approximatif."""
    s = re.match(r"<[^>]*>", el).group(0)
    g = lambda k: (lambda m: float(m.group(1)) if m else None)(re.search(rf"[;\"]{k}:(-?[\d.]+)px", s))
    x, y, w, h = g("left"), g("top"), g("width"), g("height")
    if x is None or y is None:
        return "50% 50%"
    return f"{x + (w or 0) / 2:.0f}px {y + (h or 120) / 2:.0f}px"


def mots_titre(el):
    """Enveloppe chaque mot d'un titre (la pilule reste un seul mot)."""
    ouv, fin = re.match(r"(<div[^>]*>)(.*)(</div>)$", el, re.S).group(1, 3)
    corps = re.match(r"<div[^>]*>(.*)</div>$", el, re.S).group(1)
    sortie = []
    for part in re.split(r"(<span class=\"pill\"[^>]*>.*?</span>)", corps):
        if part.startswith("<span"):
            sortie.append(part.replace('class="pill"', 'class="pill mot"', 1))
        else:
            sortie += [f'<span class="mot">{w}</span>' for w in part.split()]
    return ouv + " ".join(sortie) + fin


def chemins(html):
    return (html.replace(gp.CAP, "assets/cap/").replace(gp.MARQUE, "assets/marque/")
                .replace(gp.LOGOS, "assets/logos/"))


def borner(css, sc):
    racine = f'[data-composition-id="{sc}"]'
    sortie = []
    for bloc in css.split("}"):
        if "{" not in bloc:
            continue
        sel, decl = bloc.split("{", 1)
        sels = []
        for s in sel.split(","):
            s = s.strip()
            if not s:
                continue
            sels.append(racine if s in ("body", ":root") else f"{racine} {s}")
        sortie.append(f"{','.join(sels)}{{{decl}}}")
    return "\n".join(sortie)


# --------------------------------------------------------------------------- une scène
def scene(sc, duree):
    f, _st, fond = gp.P[sc]
    elements = premier_niveau(chemins(f()))
    reperes = REPERES[sc]
    assert len(reperes) == len(elements), f"{sc} : {len(elements)} éléments, {len(reperes)} repères"
    calques, js = [], []
    q = lambda i: f"#{sc}-e{i}"
    for i, (el, t) in enumerate(zip(elements, reperes)):
        c = classe(el)
        if c == "titre":
            el = mots_titre(el)
        calques.append(f'<div id="{sc}-e{i}" class="calque" data-layout-allow-overlap>{el}</div>')
        o = origine(el)
        if t < 0:   # déjà à l'écran à la première image
            continue
        if c == "disque":
            js.append(f"tl.fromTo('{q(i)}', {{opacity:0, scale:0.7, transformOrigin:'{o}'}}, "
                      f"{{opacity:1, scale:1, duration:0.8, ease:'expo.out'}}, {t:.2f});")
        elif c == "titre":
            js.append(f"tl.set('{q(i)}', {{opacity:1}}, 0);")
            js.append(f"tl.fromTo('{q(i)} .mot', {{opacity:0, filter:'blur(6px)'}}, "
                      f"{{opacity:1, filter:'blur(0px)', duration:0.16, ease:'power2.out', stagger:0.08}}, {t:.2f});")
        elif c == "tel":
            js.append(f"tl.fromTo('{q(i)}', {{opacity:0, y:220, transformOrigin:'{o}'}}, "
                      f"{{opacity:1, y:0, duration:0.7, ease:'expo.out'}}, {t:.2f});")
            n = el.count('class="tg-b') + el.count('class="kb"')
            if n:
                pas = max(0.25, min(0.5, (duree - t - 1.0) / n))
                js.append(f"tl.fromTo('{q(i)} .tg-b, {q(i)} .kb', {{opacity:0, y:18}}, "
                          f"{{opacity:1, y:0, duration:0.3, ease:'power2.out', stagger:{pas:.2f}}}, {t + 0.35:.2f});")
        else:
            js.append(f"tl.fromTo('{q(i)}', {{opacity:0, y:50, scale:0.86, filter:'blur(8px)', transformOrigin:'{o}'}}, "
                      f"{{opacity:1, y:0, scale:1, filter:'blur(0px)', duration:0.55, ease:'expo.out'}}, {t:.2f});")
    # mouvement continu du cadre (Clino) et sortie
    js.append(f"tl.fromTo('#{sc}-cadre', {{scale:1}}, {{scale:1.035, duration:{duree:.2f}, ease:'none'}}, 0);")
    suivant = next((p for k, p in enumerate(PLANS[:-1]) if PLANS[k][0] == sc), None)
    idx = [p[0] for p in PLANS].index(sc)
    if idx + 1 < len(PLANS) and PLANS[idx + 1][0] not in COUPES:
        js.append(f"tl.to('#{sc}-cadre', {{opacity:0, filter:'blur(10px)', duration:0.25, ease:'power2.in'}}, {duree - 0.25:.2f});")
    css = (borner(gp.CSS, sc) + f"\n#{sc}-cadre{{position:absolute;inset:0;overflow:hidden;background:{fond}}}"
           f"\n[data-composition-id=\"{sc}\"] .calque{{position:absolute;inset:0}}"
           f"\n[data-composition-id=\"{sc}\"] .titre{{opacity:1}}")
    corps = gp.GASTON_DEFS + f'<div id="{sc}-cadre">' + "".join(calques) + "</div>"
    return (f'<template>\n<style>\n{POLICES}#root{{position:absolute;inset:0;overflow:hidden;background:{fond}}}\n{css}\n</style>\n'
            f'<div id="root" data-composition-id="{sc}" data-width="1080" data-height="1920">\n{corps}\n</div>\n'
            f'<script>\nconst tl = gsap.timeline({{ paused: true }});\n' + "\n".join(js)
            + f'\nwindow.__timelines["{sc}"] = tl;\n</script>\n</template>\n')


# --------------------------------------------------------------------------- voix et sous-titres
VOIX = [("00_narrateur", 0.40), ("01_narrateur", 11.60), ("02a_camille", 19.80), ("02b_gaston", 22.50),
        ("02c_narrateur", 24.80), ("03_narrateur", 30.80), ("04_narrateur", 39.60), ("05a_narrateur", 47.40),
        ("05b_camille", 51.50), ("05c_gaston", 54.70), ("06_narrateur", 56.40), ("07_narrateur", 65.60),
        ("08_narrateur", 71.20), ("09_narrateur", 76.00), ("10_narrateur", 82.00)]


def repliques():
    texte = (PROMO / "02_dialogues/DIALOGUES.md").read_text(encoding="utf-8")
    r = {}
    for ligne in texte.splitlines():
        m = re.match(r"\|\s*(\d{1,2})([a-z]?)\s*\|[^|]*\|\s*(\w+)\s*\|\s*(.+?)\s*\|", ligne)
        if m:
            r[f"{int(m.group(1)):02d}{m.group(2)}_{m.group(3).lower()}"] = m.group(4)
    return r


def groupes(mots_txt, n_max=6):
    """Coupe une réplique en groupes de 6 mots au plus, de préférence après une ponctuation."""
    g, cour = [], []
    for i, w in enumerate(mots_txt):
        cour.append(i)
        if len(cour) >= n_max or (w[-1] in ".,:;?!" and len(cour) >= 3):
            g.append(cour)
            cour = []
    if cour:
        if g and len(cour) < 2:
            g[-1] += cour
        else:
            g.append(cour)
    return g


def legendes():
    rep = repliques()
    html, js, fin_prec, k = [], [], 0.0, 0
    for nom, depart in VOIX:
        if nom == "10_narrateur":
            continue  # la carte finale porte le texte
        mots_txt = rep[nom].split()
        d = json.loads((FILM / f"assets/transcripts/{nom}.json").read_text(encoding="utf-8"))
        w = d if isinstance(d, list) else d.get("words", d)
        total = w[-1]["end"]
        for g in groupes(mots_txt):
            if len(w) == len(mots_txt):
                a, b = w[g[0]]["start"], w[g[-1]]["end"]
            else:   # transcription imparfaite : répartition proportionnelle
                a, b = total * g[0] / len(mots_txt), total * (g[-1] + 1) / len(mots_txt)
            debut = max(depart + a - 0.05, fin_prec + 0.02, 0.1)
            fin = depart + b + 0.15
            fin_prec = fin
            texte = " ".join(mots_txt[i] for i in g)
            html.append(f'<div id="lg-{k}" class="groupe"><span>{texte}</span></div>')
            js.append(f"tl.fromTo('#lg-{k}', {{opacity:0, visibility:'visible'}}, {{opacity:1, duration:0.1}}, {debut:.3f});")
            js.append(f"tl.set('#lg-{k}', {{opacity:0, visibility:'hidden'}}, {fin:.3f});")
            k += 1
    css = ("#root{position:absolute;inset:0;pointer-events:none}"
           ".groupe{position:absolute;left:120px;right:300px;bottom:672px;text-align:center;opacity:0;visibility:hidden}"
           ".groupe span{display:inline-block;max-width:660px;font:700 46px/1.22 'Segoe UI',sans-serif;color:#16210C;"
           "background:rgba(243,238,226,.94);padding:10px 26px 14px;border-radius:14px;box-shadow:0 2px 12px rgba(22,33,12,.14)}")
    return (f'<template>\n<style>\n{css}\n</style>\n<div id="root" data-composition-id="legendes" data-width="1080" '
            f'data-height="1920">\n' + "\n".join(html) + '\n</div>\n<script>\nconst tl = gsap.timeline({ paused: true });\n'
            + "\n".join(js) + '\nwindow.__timelines["legendes"] = tl;\n</script>\n</template>\n'), k


# (id, fichier, début, durée, volume, piste)
BRUITAGES = [
    ("fouet-1", "whoosh.mp3", 6.80, 0.95, 0.3, 4), ("tap-1", "tap.mp3", 23.43, 0.41, 0.45, 4),
    ("fouet-2", "swish.mp3", 24.50, 0.44, 0.3, 4), ("fouet-3", "whoosh.mp3", 34.20, 0.95, 0.3, 4),
    ("papier", "papier.mp3", 43.40, 0.57, 0.35, 4), ("tap-2", "tap.mp3", 54.50, 0.41, 0.45, 4),
    ("vibration", "vibration.mp3", 61.57, 1.4, 0.5, 4), ("tap-3", "tap.mp3", 63.90, 0.41, 0.45, 5),
    ("fouet-4", "swish.mp3", 70.90, 0.44, 0.3, 4), ("tampon", "tampon.wav", 82.45, 1.1, 0.4, 4),
]


def duree_wav(nom):
    import wave
    with wave.open(str(FILM / f"assets/audio/{nom}.wav")) as w:
        return w.getnframes() / w.getframerate()


def ecrire():
    comp = FILM / "compositions"
    comp.mkdir(exist_ok=True)
    hotes = []
    for sc, debut, duree in PLANS:
        (comp / f"{sc}.html").write_text(scene(sc, duree), encoding="utf-8")
        hotes.append(f'      <div id="{sc}" data-composition-id="{sc}" data-composition-src="compositions/{sc}.html" '
                     f'data-start="{debut}" data-duration="{duree}" data-track-index="1" data-track-kind="graphics" '
                     f'data-width="1080" data-height="1920"></div>')
    lg, n = legendes()
    (comp / "legendes.html").write_text(lg, encoding="utf-8")
    hotes.append('      <div id="legendes" data-composition-id="legendes" data-composition-src="compositions/legendes.html" '
                 f'data-start="0" data-duration="{DUREE}" data-track-index="2" data-track-kind="captions" '
                 'data-width="1080" data-height="1920" style="z-index:50"></div>')
    audios = [f'      <audio id="voix-{nom.replace("_", "-")}" class="clip" src="assets/audio/{nom}.wav" data-start="{d}" '
              f'data-duration="{duree_wav(nom):.2f}" data-track-index="3" data-volume="1"></audio>' for nom, d in VOIX]
    audios += [f'      <audio id="sfx-{n_}" class="clip" src="assets/sfx/{f}" data-start="{d:.2f}" data-duration="{u}" '
               f'data-track-index="{piste}" data-volume="{v}"></audio>' for n_, f, d, u, v, piste in BRUITAGES]
    audios.append(f'      <audio id="musique" class="clip" src="assets/audio/musique.wav" data-start="0" '
                  f'data-duration="{DUREE}" data-track-index="7" data-volume="1"></audio>')
    index = f"""<!doctype html>
<html lang="fr" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #F5F7F1; }}
      #root {{ position: relative; width: 100%; height: 100%; }}
      #fond {{ position: absolute; inset: 0; background: #F5F7F1; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{DUREE}" data-width="1080" data-height="1920">
      <div id="fond"></div>
{chr(10).join(hotes)}
{chr(10).join(audios)}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
    (FILM / "index.html").write_text(index, encoding="utf-8")
    print(f"{len(PLANS)} plans, {n} groupes de sous-titres, {len(VOIX)} voix, {len(BRUITAGES)} bruitages")


if __name__ == "__main__":
    if "--inventaire" in sys.argv:
        for sc, _, _ in PLANS:
            els = premier_niveau(chemins(gp.P[sc][0]()))
            print(sc, len(els), [classe(e) for e in els])
    else:
        ecrire()
