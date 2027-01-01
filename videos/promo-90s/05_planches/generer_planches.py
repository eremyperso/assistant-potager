"""
videos/promo-90s/05_planches/generer_planches.py — planches 9:16 du film 1 min 30
==================================================================================
Une planche = l'image clé d'un plan du storyboard (`04_storyboard/STORYBOARD.md`), 1080 × 1920.
Les écrans de l'app sont les **vraies captures** de `captures/png/` (jeu de données du film, horloge
figée au 12 mai) ; les éléments qui « sortent de l'écran » sont des **découpes de ces captures**
(`decoupe`), jamais redessinés. Telegram et l'assistant IA sont des reconstitutions HTML.

Usage (depuis la racine du dépôt) :
    .venv/Scripts/python.exe -I videos/promo-90s/05_planches/generer_planches.py [S03_P02 ...]
Écrit `planches/<plan>.html` et rend `apercus/<plan>.png` (Chrome sans fenêtre), puis
`apercus/_planche_contact.png` si tout est rendu.
"""
import re
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[2]
PLANCHES, APERCUS = ICI / "planches", ICI / "apercus"
CAP = "../captures/png/"
MARQUE = "../../../../docs/identite-visuelle/export/png/"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
LARGEUR_CAPTURE = 1170  # captures mobiles : 390 × 844 à 3x

# --------------------------------------------------------------------------- Gaston (dessin de l'app)
_jsx = (RACINE / "frontend/src/components/Gaston.jsx").read_text(encoding="utf-8")
_defs = re.search(r"<defs>(.*?)</defs>", _jsx, re.S).group(1)
for a, b in [("strokeWidth", "stroke-width"), ("strokeLinejoin", "stroke-linejoin"),
             ("strokeLinecap", "stroke-linecap"), ("className", "class")]:
    _defs = _defs.replace(a, b)
GASTON_DEFS = f'<svg width="0" height="0" style="position:absolute"><defs>{_defs}</defs></svg>'


def gaston(taille, salue=True):
    bras = ('<use href="#c-arm" width="100" height="120" style="transform-origin:69px 60px;'
            'transform:rotate(-14deg)"/>') if salue else ""
    return (f'<svg viewBox="0 0 100 120" width="{taille}" height="{taille * 1.2:.0f}" overflow="visible">'
            f'<use href="#c-body" width="100" height="120"/>{bras}</svg>')


def visage(taille):
    return (f'<span class="visage" style="width:{taille}px;height:{taille}px"><svg viewBox="22 22 56 56" '
            f'width="{taille}" height="{taille}"><use href="#c-body" width="100" height="120"/></svg></span>')


# --------------------------------------------------------------------------- styles communs
CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1920px;overflow:hidden;background:#F5F7F1;font-family:"Segoe UI",system-ui,sans-serif;color:#16210C}
.cadre{position:absolute;inset:0;overflow:hidden;background:#F5F7F1}
.disque{position:absolute;border-radius:50%;background:#E6EEDA}
.titre{position:absolute;left:120px;right:120px;top:320px;font:700 62px/1.1 Lora,Georgia,serif;letter-spacing:-.01em;color:#16210C}
.titre.c{text-align:center}
.pill{display:inline-block;background:#4A7C22;color:#fff;border-radius:999px;padding:0 .32em .06em;line-height:1.12}
.surtitre{position:absolute;left:72px;top:96px;font:700 30px/1 "Segoe UI",sans-serif;letter-spacing:.12em;text-transform:uppercase;color:#4A7C22}
.tel{position:absolute;width:560px;border-radius:78px;background:#151A11;padding:14px;box-shadow:0 50px 90px rgba(22,33,12,.32),inset 0 0 0 2px #3A4030}
.tel .ecr{position:relative;width:532px;height:1151px;border-radius:64px;overflow:hidden;background:#fff}
.tel .ecr>img{display:block;width:532px}
.tel .ilot{position:absolute;left:50%;top:26px;width:150px;height:40px;margin-left:-75px;border-radius:22px;background:#000;z-index:9}
.decoupe{position:absolute;background-repeat:no-repeat;border-radius:30px;box-shadow:0 30px 60px rgba(22,33,12,.26),0 0 0 1px rgba(22,33,12,.06)}
.st{position:absolute;left:120px;right:300px;bottom:672px;text-align:center;z-index:50}
.st span{display:inline-block;max-width:660px;font:700 46px/1.22 "Segoe UI",sans-serif;color:#16210C;background:rgba(243,238,226,.94);padding:10px 26px 14px;border-radius:14px;box-shadow:0 2px 12px rgba(22,33,12,.14)}
.zones{position:absolute;inset:0;pointer-events:none;z-index:60}
.zones i{position:absolute;left:0;right:0;border:0 dashed rgba(179,65,46,.35)}
.carte{position:absolute;background:#fff;border-radius:30px;box-shadow:0 30px 60px rgba(22,33,12,.22),0 0 0 1px #E2E7DA;padding:30px 34px;font-size:34px;line-height:1.35}
.carte small{display:block;font-size:28px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#56634A;margin-bottom:10px}
.visage{display:inline-flex;border-radius:50%;background:#FBE3C8;box-shadow:0 0 0 3px #fff;overflow:hidden;flex-shrink:0}
.pastille{position:absolute;display:flex;align-items:center;gap:14px;background:#fff;border:2px solid #CFE3B6;border-radius:999px;padding:16px 30px;font:700 34px/1 "Segoe UI",sans-serif;color:#2F5416;box-shadow:0 14px 30px rgba(47,84,22,.18)}
.pastille.on{background:#4A7C22;border-color:#4A7C22;color:#fff}
.gros{position:absolute;font:700 220px/1 Lora,Georgia,serif;color:#2F5416;letter-spacing:-.03em}
.legende{position:absolute;font:600 40px/1.2 "Segoe UI",sans-serif;color:#56634A}
"""


def page(plan, corps, sous_titre="", fond="#F5F7F1"):
    st = f'<div class="st"><span>{sous_titre}</span></div>' if sous_titre else ""
    st += ('<svg style="position:absolute;inset:0;z-index:70;pointer-events:none" width="1080" height="1920">'
           '<path d="M120 288H888V840H780V1248H120Z" fill="none" stroke="#B3412E" stroke-width="3" stroke-dasharray="14 10" opacity=".55"/></svg>')
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>{plan}</title>'
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Lora:wght@500;600;700&family=Kalam:wght@700&display=swap">'
            f'<style>{CSS}</style></head><body>{GASTON_DEFS}<div class="cadre" style="background:{fond}">{corps}{st}</div>'
            '</body></html>')


def telephone(contenu, x=None, y=300, transfo="", z=5, img=True, echelle=0.86):
    """Téléphone (560 × 1179 px à l'échelle 1) ; `contenu` = nom de capture ou HTML d'écran.
    À l'échelle 0,86 et en y = 300, son bas tombe à 1314 : au-dessus des sous-titres (1360-1500)."""
    ecran = f'<img src="{CAP}{contenu}" alt="">' if img else contenu
    if x is None:
        x = 260
    t = f"transform-origin:50% 0;transform:{transfo} scale({echelle});"
    return (f'<div class="tel" style="left:{x}px;top:{y}px;{t}z-index:{z}"><div class="ecr">{ecran}'
            '<div class="ilot"></div></div></div>')


def decoupe(capture, x, y, w, h, gx, gy, echelle, transfo="", z=20, rayon=30):
    """Morceau (x, y, w, h) d'une capture mobile (px de la capture), posé en (gx, gy) à `echelle`."""
    k = echelle
    t = f"transform:{transfo};" if transfo else ""
    return (f'<div class="decoupe" style="left:{gx}px;top:{gy}px;width:{w * k:.0f}px;height:{h * k:.0f}px;'
            f'background-image:url({CAP}{capture});background-size:{LARGEUR_CAPTURE * k:.0f}px auto;'
            f'background-position:{-x * k:.0f}px {-y * k:.0f}px;border-radius:{rayon}px;{t}z-index:{z}"></div>')


def disque(cx, cy, r, couleur="#E6EEDA"):
    return f'<div class="disque" style="left:{cx - r}px;top:{cy - r}px;width:{2 * r}px;height:{2 * r}px;background:{couleur}"></div>'


def titre(html, top=320, centre=True, taille=62):
    return f'<div class="titre{" c" if centre else ""}" style="top:{top}px;font-size:{taille}px">{html}</div>'


PENCHE_G = "perspective(2600px) rotateY(16deg) rotateX(5deg) rotateZ(-2deg)"
PENCHE_D = "perspective(2600px) rotateY(-16deg) rotateX(5deg) rotateZ(2deg)"


# --------------------------------------------------------------------------- reconstitutions
def ecran_formulaire():
    """« Une appli de potager » générique : formulaire à remplir case par case (S00)."""
    champs = [("Culture", "Tomate"), ("Variété", "Cœur de bœuf"), ("Date", "12/05/2026"),
              ("Quantité", "12"), ("Unité", "▾ choisir…"), ("Parcelle", "▾ choisir…"), ("Méthode", "▾ choisir…")]
    lignes = "".join(f'<div style="margin:0 34px 22px"><div style="font:600 24px/1 Segoe UI;color:#8A8F86;margin-bottom:8px">{k}</div>'
                     f'<div style="height:66px;border:2px solid #D5D8D2;border-radius:12px;padding:0 20px;display:flex;align-items:center;'
                     f'font:30px/1 Segoe UI;color:{"#5D625A" if "▾" not in v else "#A3A8A0"}">{v}</div></div>' for k, v in champs)
    return ('<div style="position:absolute;inset:0;background:#EEEFEC">'
            '<div style="height:150px;background:#9AA095;display:flex;align-items:flex-end;padding:0 34px 24px;'
            'font:700 34px/1 Segoe UI;color:#fff">Nouvelle opération</div><div style="height:30px"></div>'
            f'{lignes}<div style="margin:10px 34px;height:80px;border-radius:14px;background:#B9BDB4;display:flex;'
            'align-items:center;justify-content:center;font:700 32px/1 Segoe UI;color:#fff">Enregistrer</div></div>')


def ecran_telegram(fil):
    return ('<div style="position:absolute;inset:0;background:#E7EBDF;font-family:Segoe UI,sans-serif">'
            '<div style="height:170px;background:#F7F7F5;border-bottom:1px solid #DADAD5;display:flex;align-items:flex-end;'
            'gap:20px;padding:0 28px 22px"><span style="font:34px/1 Segoe UI;color:#3D8FD6">‹</span>'
            f'<img src="{MARQUE}avatar-bulle-512.png" style="width:64px;height:64px;border-radius:50%">'
            '<div><div style="font:700 30px/1.1 Segoe UI">Les bons gestes</div><div style="font:22px/1.3 Segoe UI;color:#8A8F86">bot</div></div></div>'
            f'<div style="position:absolute;left:0;right:0;top:170px;bottom:120px;padding:22px;display:flex;flex-direction:column;justify-content:flex-end;gap:16px">{fil}</div>'
            '<div style="position:absolute;left:0;right:0;bottom:0;height:120px;background:#F7F7F5;border-top:1px solid #DADAD5;'
            'display:flex;align-items:center;gap:18px;padding:0 26px 22px;font:28px Segoe UI;color:#9A9A9A">'
            '<span style="flex:1">Message</span><span style="width:70px;height:70px;border-radius:50%;background:#3D8FD6;'
            'display:flex;align-items:center;justify-content:center;color:#fff;font-size:34px">🎙</span></div></div>')


def onde(n, depart=0.4):
    import math
    return "".join(f'<i style="display:inline-block;width:6px;margin-right:4px;border-radius:3px;background:currentColor;'
                   f'height:{14 + 30 * abs(math.sin(i * 1.7 + depart)) * (0.4 + 0.6 * abs(math.cos(i * .33))):.0f}px"></i>'
                   for i in range(n))


def bulle_tg(html, moi=False):
    if moi:
        return (f'<div style="align-self:flex-end;max-width:420px;background:#DCF5C5;border-radius:22px 22px 6px 22px;'
                f'padding:16px 20px;font:26px/1.4 Segoe UI;color:#1A1F15">{html}</div>')
    return (f'<div style="align-self:flex-start;max-width:440px;background:#fff;border-radius:22px 22px 22px 6px;'
            f'padding:16px 20px;font:26px/1.4 Segoe UI;color:#1A1F15">{html}</div>')


def ecran_assistant(contenu):
    """Application d'assistant IA générique (sans marque, sans nom de fournisseur)."""
    return ('<div style="position:absolute;inset:0;background:#FAF9F5;font-family:Segoe UI,sans-serif;color:#2F2D26">'
            '<div style="height:150px;display:flex;align-items:flex-end;justify-content:space-between;padding:0 30px 22px;'
            'border-bottom:1px solid #ECE9E0"><span style="font:34px Segoe UI">☰</span>'
            '<span style="font:600 28px Segoe UI;color:#7A766A">Nouvelle conversation</span><span style="font:30px Segoe UI">✎</span></div>'
            f'<div style="padding:34px 30px">{contenu}</div>'
            '<div style="position:absolute;left:22px;right:22px;bottom:30px;height:96px;border:1px solid #E2DFD4;border-radius:28px;'
            'background:#fff;display:flex;align-items:center;padding:0 26px;font:26px Segoe UI;color:#A8A497">Écrire un message…</div></div>')


# --------------------------------------------------------------------------- les plans (v4, 29/11 : zone sûre 9:16)
# Zone que TikTok, Reels et Shorts laissent libre : y 288-1248, x 120-888 (x 120-780 sous y 840).
# Tout ce qui se lit y tient : titre en y 300, cartes et bulles agrandies entre 400 et 1100, sous-titres
# au bas de la zone (bas à 1248). Le téléphone est le décor : il peut déborder de la zone.
P = {}


def plan(nom, sous_titre="", fond="#F5F7F1"):
    def deco(f):
        P[nom] = (f, sous_titre, fond)
        return f
    return deco


def bulle_jardinier(texte, x, y, w=600, taille=36):
    return (f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w}px;z-index:25;background:#4A7C22;color:#fff;'
            f'border-radius:34px 34px 8px 34px;padding:22px 28px;font:{taille}px/1.35 Segoe UI;'
            f'box-shadow:0 20px 40px rgba(47,84,22,.3)">{texte}</div>')


def carte(html, x, y, w, z=30, extra=""):
    return f'<div class="carte" style="left:{x}px;top:{y}px;width:{w}px;z-index:{z};{extra}">{html}</div>'


# ---- Telegram (présentation du bot validée au 60 s) -------------------------------------------
CSS_TG = """
.tg{position:absolute;inset:0;font-family:"Segoe UI",system-ui,sans-serif;color:#111}
.tg-fond{position:absolute;inset:0;background:linear-gradient(160deg,#D6E5BC,#C3D7A4 55%,#B5CD93)}
.tg-h{position:absolute;left:0;right:0;top:0;height:150px;background:#F7F7F5;border-bottom:1px solid #DADAD5;display:flex;align-items:flex-end;padding:0 18px 14px;z-index:2}
.tg-h .ret{color:#3390EC;font-size:21px;width:120px}
.tg-h .mid{flex:1;text-align:center}
.tg-h .mid b{display:block;font-size:22px}
.tg-h .mid span{font-size:17px;color:#8D8D8D}
.tg-h img{width:54px;height:54px;border-radius:50%;background:#fff}
.tg-fil{position:absolute;left:0;right:0;top:150px;bottom:98px;padding:14px 12px;display:flex;flex-direction:column;justify-content:flex-end;gap:9px;overflow:hidden}
.tg-b{max-width:420px;border-radius:21px;padding:10px 14px 8px;font-size:20px;line-height:1.38;box-shadow:0 1px 1px rgba(0,0,0,.12)}
.tg-b.in{background:#fff;align-self:flex-start;border-bottom-left-radius:6px}
.tg-b.out{background:#E2FFC7;align-self:flex-end;border-bottom-right-radius:6px}
.tg-b .t{float:right;font-size:15px;color:#8DA27A;margin:8px 0 -2px 12px}
.tg-b.in .t{color:#A0A0A0}
.tg-b i.tr{display:block;font-style:italic;color:#4B5A3C}
.vx{display:flex;align-items:center;gap:12px;width:300px}
.vx .pl{width:52px;height:52px;border-radius:50%;display:flex;align-items:center;justify-content:center;color:#fff;font-size:22px;flex-shrink:0}
.out .vx .pl{background:#5FB053}.in .vx .pl{background:#3390EC}
.vx .onde{display:flex;align-items:center;gap:3px;height:36px}
.vx .onde i{display:block;width:4px;border-radius:2px}
.out .vx .onde i{background:#78B85F}.in .vx .onde i{background:#3390EC}
.vx small{display:block;font-size:15px;color:#7D9A6A}
.kb{display:flex;gap:8px;align-self:flex-start;width:420px}
.kb span{flex:1;min-height:50px;border-radius:12px;background:rgba(48,70,30,.34);color:#fff;font-size:19px;font-weight:600;display:flex;align-items:center;justify-content:center}
.tg-in{position:absolute;left:0;right:0;bottom:0;height:98px;background:#F7F7F5;border-top:1px solid #DADAD5;display:flex;align-items:center;gap:12px;padding:0 16px 18px;color:#9A9A9A;z-index:2;font-size:22px}
.tg-in .ch{flex:1;height:48px;border-radius:24px;background:#fff;border:1px solid #DADAD5;display:flex;align-items:center;padding:0 18px;font-size:20px}
.tg-in .mi{color:#3390EC;font-size:28px}
.gb{position:absolute;max-width:600px;border-radius:30px;padding:18px 26px;font:36px/1.32 "Segoe UI",sans-serif;color:#111;box-shadow:0 18px 40px rgba(22,33,12,.20);z-index:30}
.gb.in{background:#fff;border-bottom-left-radius:8px}
.gb.out{background:#E2FFC7;border-bottom-right-radius:8px}
.gb i.tr{display:block;font-style:italic;color:#4B5A3C}
.gb .vx{width:440px}.gb .vx .pl{width:64px;height:64px;font-size:28px}.gb .vx .onde{height:46px}.gb .vx .onde i{width:5px}
"""
CSS += CSS_TG


def onde_tg(n, graine):
    return '<div class="onde">' + "".join(f'<i style="height:{8 + ((graine * (i + 3) * 7) % 27)}px"></i>' for i in range(n)) + '</div>'


def tg_vocal(sens, duree, heure, graine=3):
    return (f'<div class="tg-b {sens}"><div class="vx"><span class="pl">▶</span><div>{onde_tg(26, graine)}'
            f'<small>{duree}</small></div></div><span class="t">{heure}{" ✓✓" if sens == "out" else ""}</span></div>')


def tg_texte(sens, html, heure):
    return f'<div class="tg-b {sens}">{html}<span class="t">{heure}{" ✓✓" if sens == "out" else ""}</span></div>'


def tg_clavier(*boutons):
    return '<div class="kb">' + "".join(f"<span>{b}</span>" for b in boutons) + "</div>"


def ecran_tg(fil):
    """Le bot dans Telegram : nom « Les bons gestes », avatar en bulle (jamais Gaston)."""
    return ('<div class="tg"><div class="tg-fond"></div>'
            f'<div class="tg-h"><span class="ret">‹ Discussions</span><div class="mid"><b>Les bons gestes</b><span>bot</span></div>'
            f'<img src="{MARQUE}avatar-bulle-512.png" alt=""></div><div class="tg-fil">{fil}</div>'
            '<div class="tg-in"><span>📎</span><div class="ch">Message</div><span class="mi">🎙</span></div></div>')


def grosse_bulle(sens, html, x, y, w=None):
    largeur = f"width:{w}px;" if w else ""
    return f'<div class="gb {sens}" style="left:{x}px;top:{y}px;{largeur}">{html}</div>'


FIL_TG = (tg_texte("out", "j'ai planté 5 pieds de tomates", "18:02")
          + tg_texte("in", "Je note : 🌱 <b>Plantation</b> — tomate, 5 plants — Planche 3", "18:02")
          + tg_clavier("✅ Confirmer", "❌ Annuler")
          + tg_texte("out", "j'ai récolté 1 salade", "18:03")
          + tg_texte("in", "Je note : 🧺 <b>Récolte</b> — laitue, 1 pièce — Planche 3", "18:03")
          + tg_texte("out", "j'ai paillé ma planche 2", "18:04")
          + tg_texte("in", "Je note : 🍂 <b>Paillage</b> — Planche 2", "18:04"))
FIL_TG_VOCAL = (tg_vocal("out", "0:04", "18:05", 3)
                + tg_texte("in", '<i class="tr">🗣 « Arrosé la planche trois, récolté un kilo de radis »</i>'
                                 'Je note 2 gestes :<br>💧 <b>Arrosage</b> — Planche 3<br>🧺 <b>Récolte</b> — radis, 1 kg', "18:05")
                + tg_clavier("✅ Confirmer", "❌ Annuler")
                + tg_texte("in", "✅ <b>2 actions enregistrées</b>", "18:05")
                + tg_vocal("in", "0:02", "18:05", 5))


# ---- assistant IA mobile, présentation ChatGPT -----------------------------------------------
LOGOS = "../logos/"


def ecran_chatgpt(contenu):
    return ('<div style="position:absolute;inset:0;background:#fff;font-family:Segoe UI,system-ui,sans-serif;color:#0D0D0D">'
            '<div style="height:150px;display:flex;align-items:flex-end;justify-content:space-between;padding:0 28px 22px">'
            '<span style="font-size:34px">☰</span><span style="font:600 28px Segoe UI">ChatGPT <span style="color:#8F8F8F">›</span></span>'
            '<span style="font-size:30px">✎</span></div>'
            f'<div style="padding:18px 28px">{contenu}</div>'
            '<div style="position:absolute;left:18px;right:18px;bottom:28px;height:96px;border-radius:48px;background:#F4F4F4;'
            'display:flex;align-items:center;gap:18px;padding:0 26px;font:26px Segoe UI;color:#8F8F8F">'
            '<span style="font-size:34px;color:#0D0D0D">+</span><span style="flex:1">Poser une question</span>'
            '<span style="font-size:28px;color:#0D0D0D">🎙</span></div></div>')


def tuile_logo(fichier, x, y, taille=110):
    return (f'<div style="position:absolute;left:{x}px;top:{y}px;width:{taille}px;height:{taille}px;border-radius:28px;background:#fff;'
            f'box-shadow:0 14px 30px rgba(22,33,12,.16),0 0 0 1px #E2E7DA;display:flex;align-items:center;justify-content:center;z-index:22">'
            f'<img src="{LOGOS}{fichier}" style="width:{taille * .62:.0f}px;height:{taille * .62:.0f}px;object-fit:contain"></div>')


# ---- les plans ---------------------------------------------------------------------------------
@plan("S00_P02", "Des cases, des menus, tout à remplir à la main.")
def s00_p02():
    haut = ('<div style="position:absolute;left:0;right:0;top:0;height:770px;background:#E4E5E1;overflow:hidden;z-index:6">'
            + titre('Les autres te <span class="pill" style="background:#7D8278">demandent</span>.', taille=54)
            + telephone(ecran_formulaire(), 300, 400, "perspective(2600px) rotateX(12deg)", img=False, echelle=0.68)
            + '</div>')
    bas = ('<div style="position:absolute;left:0;right:0;top:770px;bottom:0;overflow:hidden;z-index:3">'
           + telephone("07_panneau_gaston.png", 300, 60, "", z=3, echelle=0.68) + '</div>')
    trait = '<div style="position:absolute;left:0;right:0;top:767px;height:6px;background:#16210C;z-index:8"></div>'
    return bas + haut + trait + bulle_jardinier("« J'ai semé 12 godets de tomates »", 150, 900, 600, 34)


@plan("S00_P03", "Les bons gestes, c'est l'inverse : un compagnon qui t'écoute.")
def s00_p03():
    c = ('<div style="display:flex;gap:24px;align-items:center"><span style="font-size:64px">🍅</span><div>'
         '<small>Semis · à confirmer</small><b style="font:700 40px/1.2 Lora,serif">Tomate · 12 godets</b>'
         '<div style="color:#56634A;font-size:30px">Pépinière · aujourd\'hui</div></div></div>')
    return (disque(540, 820, 460) + titre('Lui, il t\'<span class="pill">écoute</span>.')
            + f'<img src="{MARQUE}logo-horizontal-1200.png" style="position:absolute;left:380px;top:400px;width:320px">'
            + telephone("07_panneau_gaston.png", 260, 520, "", z=4)
            + bulle_jardinier("« J'ai semé 12 godets de tomates »", 160, 600, 600, 34) + carte(c, 120, 820, 660))


@plan("S01_P01", "Un guide en quatre étapes crée ton potager.")
def s01_p01():
    pilules = [("1 · Votre potager", 130, 420, True), ("2 · Première parcelle", 420, 510, False),
               ("3 · Cultures", 130, 960, False), ("4 · C'est prêt ✓", 420, 1040, False)]
    p = "".join(f'<div class="pastille{" on" if on else ""}" style="left:{x}px;top:{y}px;z-index:20">{t}</div>'
                for t, x, y, on in pilules)
    return (disque(540, 820, 460) + titre('Premier <span class="pill">potager</span>')
            + telephone("12_onboarding_1.png", 260, 420, PENCHE_D) + p
            + decoupe("13_onboarding_2.png", 62, 700, 510, 322, 430, 620, 0.78, "rotate(3deg)", z=25, rayon=24))


@plan("S02_P01", "Crée une planche de quatre mètres sur un mètre vingt.")
def s02_p01():
    c = ('<small>Gaston propose</small><b style="font:700 40px/1.2 Lora,serif">Créer une planche · 4 × 1,20 m</b>'
         '<div style="color:#56634A;font-size:28px;margin:6px 0 20px">4,8 m² · rangs dans la longueur</div>'
         '<div style="display:flex;gap:16px"><span class="pastille on" style="position:static">Confirmer</span>'
         '<span class="pastille" style="position:static">Modifier</span></div>')
    return (disque(540, 820, 460) + telephone("07_panneau_gaston.png", 260, 400)
            + bulle_jardinier("Crée une planche de 4 mètres sur 1,20", 160, 470, 600, 34) + carte(c, 120, 700, 660))


@plan("S02_P02", "Puis, sur ton ordinateur, tu poses chaque parcelle sur le plan.")
def s02_p02():
    k = 768 / 1280
    ecran = (f'<div style="position:absolute;left:120px;top:420px;width:768px;height:{960 * k:.0f}px;border-radius:20px;'
             f'background:url({CAP}11_editeur_plan_desktop.png) no-repeat;background-size:{2880 * k:.0f}px auto;'
             f'background-position:{-120 * k:.0f}px {-840 * k:.0f}px;'
             'box-shadow:0 40px 80px rgba(22,33,12,.30),0 0 0 12px #1C2016;transform:perspective(2600px) rotateY(-10deg) rotateX(5deg);z-index:4"></div>')
    return (disque(540, 820, 480) + titre('Ton <span class="pill">plan</span>') + ecran
            + telephone("02_plan_mobile.png", 640, 820, PENCHE_D, z=6, echelle=0.4))


@plan("S03_P01", "Semis, godets, repiquage, mise en terre.")
def s03_p01():
    mots = [("Semis", 130, 300), ("Godets", 470, 300), ("Repiquage", 130, 400), ("Mise en terre", 470, 400)]
    p = "".join(f'<div class="pastille on" style="left:{x}px;top:{y}px">{t}</div>' for t, x, y in mots)
    return disque(540, 860, 460) + p + telephone("03_pepiniere_parcours.png", 260, 520, PENCHE_G, echelle=0.8)


@plan("S03_P02", "Ta pépinière se suit lot par lot.")
def s03_p02():
    lots = [1108, 1362, 1618]   # Basilic, Courgette, Tomate (onglet Lots)
    cartes = "".join(decoupe("04_pepiniere_lots.png", 56, lots[i % 3], 1058, 228, 120 + (i % 2) * 30, 400 + i * 100,
                             0.62, "rotate(-7deg)", z=10 + i, rayon=22) for i in range(7))
    phare = decoupe("04_pepiniere_lots.png", 56, 1618, 1058, 228, 120, 640, 0.72, "rotate(-3deg)", z=40)
    return titre('Lot par <span class="pill">lot</span>') + cartes + phare


@plan("S03_P03", "Et ton compagnon te dit quoi faire, et quand.")
def s03_p03():
    return (disque(540, 820, 460) + titre('Du <span class="pill">godet</span> au potager')
            + telephone("05_fiche_lot.png", 260, 420)
            + decoupe("02_plan_mobile.png", 50, 625, 1070, 373, 120, 420, 0.72, z=30)
            + decoupe("02_plan_mobile.png", 50, 1415, 1070, 750, 470, 760, 0.3, "rotate(3deg)", z=31, rayon=18))


@plan("S04_P01", "Chaque culture avance d'étape en étape sur ton plan.")
def s04_p01():
    return (disque(540, 820, 470) + titre('D\'étape en <span class="pill">étape</span>')
            + telephone("18_plan_legende.png", 620, 700, PENCHE_D, z=4, echelle=0.5)
            + decoupe("02_plan_mobile.png", 100, 1460, 970, 560, 140, 400, 0.55,
                      "perspective(2000px) rotateX(18deg) rotateZ(-4deg)", z=5, rayon=26)
            + decoupe("18_plan_legende.png", 44, 1480, 1030, 160, 120, 720, 0.74, z=30, rayon=20)
            + decoupe("18_plan_legende.png", 44, 1660, 400, 150, 130, 880, 0.8, z=30, rayon=36))


@plan("S04_P02", "Une observation ? Dis-la : elle est rangée, et retrouvée.")
def s04_p02():
    notes = [("8 juillet 2025 · Planche 2", "Oïdium sur les courgettes après la canicule.", 140, 420, -4),
             ("21 août 2025 · Planche 2", "Cœur de bœuf : belles, mais tardives. Semer plus tôt.", 170, 620, 3),
             ("11 mai · Planche 2", "Feuilles jaunes sur les courgettes.", 120, 850, -2)]
    n = "".join(f'<div class="carte" style="left:{x}px;top:{y}px;width:{620 if y > 800 else 680}px;transform:rotate({r}deg);'
                f'background:#FBF8EF;border:1px solid #E9E1CB;font:40px/1.3 Kalam,cursive;color:#2B3A63;z-index:{10 + i}">'
                f'<small style="font-family:Segoe UI">{d}</small>{t}</div>' for i, (d, t, x, y, r) in enumerate(notes))
    return titre('Il se <span class="pill">souvient</span>') + n


@plan("S05_P01", "Au potager, tu dictes ou tu écris : il note.")
def s05_p01():
    bulles = (grosse_bulle("out", "j'ai planté 5 pieds de tomates", 220, 410)
              + grosse_bulle("in", "🌱 <b>Plantation</b> — tomate, 5 plants", 120, 520)
              + grosse_bulle("out", "j'ai récolté 1 salade", 380, 650)
              + grosse_bulle("in", "🧺 <b>Récolte</b> — laitue, 1 pièce", 120, 760)
              + grosse_bulle("out", "j'ai paillé ma planche 2", 300, 880)
              + grosse_bulle("in", "🍂 <b>Paillage</b> — Planche 2", 120, 990))
    return (disque(540, 820, 460) + titre('Dicte, il <span class="pill">note</span>')
            + telephone(ecran_tg(FIL_TG), 640, 420, PENCHE_D, img=False, echelle=0.62) + bulles)


@plan("S05_P02", "Arrosé la planche trois, récolté un kilo de radis.")
def s05_p02():
    vocal = grosse_bulle("out", f'<div class="vx"><span class="pl">▶</span><div>{onde_tg(30, 3)}<small>0:04</small></div></div>', 300, 330)
    trans = grosse_bulle("in", '<i class="tr">🗣 « Arrosé la planche trois, récolté un kilo de radis »</i>', 120, 470, 660)
    recap = grosse_bulle("in", 'Je note 2 gestes :<br>💧 <b>Arrosage</b> — Planche 3<br>🧺 <b>Récolte</b> — radis, 1 kg', 120, 650, 620)
    ok = grosse_bulle("in", "✅ <b>2 actions enregistrées</b>", 120, 900)
    return (disque(540, 820, 460) + telephone(ecran_tg(FIL_TG_VOCAL), 640, 420, PENCHE_D, img=False, echelle=0.62)
            + vocal + trans + recap + ok)


@plan("S06_P01", "Le soir, fais le point avec lui.", fond="#F4EEDF")
def s06_p01():
    return (disque(540, 820, 470, "#EFE3C9") + telephone("07_panneau_gaston.png", 260, 420)
            + decoupe("17_stocks.png", 50, 952, 522, 252, 130, 520, 1.2, z=30)
            + bulle_jardinier("Qu'est-ce que j'ai fait aujourd'hui ?", 160, 400, 620, 34)
            + decoupe("06_journal.png", 50, 740, 1070, 520, 120, 860, 0.62, z=31))


@plan("S06_P02", "Et s'il gèle jeudi, il te prévient avant.")
def s06_p02():
    verrou = ('<div style="position:absolute;inset:0;background:linear-gradient(#3F5A2A,#22311A)">'
              '<div style="text-align:center;color:#fff;margin-top:170px;font:200 150px/1 Segoe UI">18:40</div>'
              '<div style="text-align:center;color:#E8EFDF;font:30px Segoe UI">mardi 12 mai</div></div>')
    c = ('<div style="display:flex;gap:22px;align-items:flex-start">'
         f'<img src="{MARQUE}avatar-bulle-512.png" style="width:80px;height:80px;border-radius:20px">'
         '<div><small>Les bons gestes · maintenant</small>❄️ <b>2 °C annoncés jeudi à l\'aube.</b> Sur Planche 2, '
         '8 plants de courgette risquent d\'y passer sans protection.</div></div>')
    froid = '<div style="position:absolute;inset:0;background:#2A6E8F;opacity:.12;z-index:28"></div>'
    return disque(540, 820, 460, "#DCE6EC") + telephone(verrou, 260, 380, img=False) + froid + carte(c, 120, 520, 768)


@plan("S07_P01", "Connecte ton assistant IA, et obtiens tes rapports en une question.")
def s07_p01():
    contenu = ('<div style="margin-left:auto;width:fit-content;max-width:400px;background:#F4F4F4;border-radius:28px;padding:18px 24px;'
               'font:27px/1.35 Segoe UI">Fais le bilan de ma semaine au potager des Tilleuls</div>'
               '<div style="display:flex;gap:12px;align-items:center;margin-top:26px;font:22px Segoe UI;color:#5D5D5D">'
               f'<img src="{MARQUE}avatar-bulle-512.png" style="width:36px;height:36px;border-radius:50%">'
               'Les bons gestes · connecteur utilisé</div>'
               '<div style="margin-top:20px;font:26px/1.55 Segoe UI">Voici ta semaine :<ul style="margin:10px 0 0 32px">'
               '<li><b>6 gestes</b> notés, dont 2 arrosages</li><li><b>4 kg</b> de radis depuis début mai</li>'
               '<li>8 courgettes plantées, Planche 2</li><li>Tomates prêtes à sortir après le 15 mai</li>'
               '<li>⚠️ Gel annoncé jeudi à l\'aube</li></ul></div>')
    explication = ('<small>Connecteur MCP « Les bons gestes »</small>'
                   'Ajoute-le une fois à ton assistant : il lit ton carnet, ta pépinière et tes récoltes, '
                   'et prépare des gestes que tu confirmes.')
    logos = tuile_logo("chatgpt.svg", 320, 400) + tuile_logo("claude.svg", 485, 400) + tuile_logo("mistral.svg", 650, 400)
    return (disque(540, 820, 460) + titre('Ton assistant IA, <span class="pill">connecté</span>', taille=56)
            + logos + telephone(ecran_chatgpt(contenu), 260, 540, PENCHE_G, img=False, echelle=0.74)
            + carte(explication, 120, 800, 660, extra="font-size:31px"))


@plan("S08_P01", "Sur ton téléphone ou dans Telegram : ton potager te suit partout.")
def s08_p01():
    return (disque(540, 820, 480) + titre('<span class="pill">Partout</span> avec toi')
            + telephone("01_accueil.png", 70, 420, "perspective(2600px) rotateY(14deg) rotateZ(-4deg)", z=6, echelle=0.66)
            + telephone(ecran_tg(FIL_TG_VOCAL), 520, 450, "perspective(2600px) rotateY(-14deg) rotateZ(4deg)", z=7, img=False, echelle=0.66)
            + '<div class="pastille" style="left:140px;top:420px;z-index:20">📱 Application</div>'
            + '<div class="pastille" style="left:520px;top:470px;z-index:20">✈️ Telegram</div>')


@plan("S09_P01", "Partage ton potager : chacun son rôle, un seul carnet.")
def s09_p01():
    return (disque(540, 820, 480) + titre('À <span class="pill">plusieurs</span>')
            + decoupe("19_invitation_code.png", 158, 1025, 854, 745, 120, 400, 0.52, "rotate(-3deg)", z=12)
            + decoupe("19_invitation_code.png", 158, 312, 854, 320, 120, 830, 0.5, "rotate(-2deg)", z=11)
            + decoupe("19_invitation_code.png", 158, 656, 854, 322, 140, 1000, 0.5, "rotate(1deg)", z=11)
            + telephone("20_plan_hugo.png", 600, 440, PENCHE_D, z=8, echelle=0.56)
            + '<div class="pastille on" style="left:520px;top:400px;z-index:20">Même potager, chez Hugo</div>')


@plan("S10_P01", fond="#F3EEE2")
def s10_p01():
    return (disque(540, 760, 900, "#4A7C22")
            + f'<img src="{MARQUE}medaillon-inverse-512.png" style="position:absolute;left:330px;top:550px;width:420px">')


@plan("S10_P02", fond="#F3EEE2")
def s10_p02():
    return (f'<img src="{MARQUE}logo-horizontal-1200.png" style="position:absolute;left:240px;top:330px;width:600px">'
            + titre('Désormais, tu ne jardines plus <span class="pill">seul</span>.', top=540, taille=54)
            + '<div class="legende" style="left:200px;right:200px;top:710px;text-align:center;font-size:36px">'
              'Cultive autrement, et chaque saison un peu mieux.</div>'
            + f'<div style="position:absolute;left:440px;top:860px">{gaston(200)}</div>')


# --------------------------------------------------------------------------- écriture et rendu
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    PLANCHES.mkdir(exist_ok=True)
    APERCUS.mkdir(exist_ok=True)
    voulus = sys.argv[1:] or list(P)
    for nom in voulus:
        f, st, fond = P[nom]
        html = PLANCHES / f"{nom}.html"
        html.write_text(page(nom, f(), st, fond), encoding="utf-8")
        png = APERCUS / f"{nom}.png"
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        "--window-size=1080,1920", "--virtual-time-budget=4000", f"--screenshot={png}",
                        html.as_uri()], capture_output=True, timeout=120)
        print(("✅ " if png.exists() else "❌ ") + nom)


if __name__ == "__main__":
    main()
