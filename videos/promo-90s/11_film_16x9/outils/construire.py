"""
videos/promo-90s/11_film_16x9/outils/construire.py — film 16:9 calqué plan par plan sur Clino
==============================================================================================
Écrit `compositions/Pxx.html` (un plan = une sous-composition, animation GSAP écrite à la main)
et `index.html` (plans, voix, bruitages, musique). Découpage : `04_storyboard/STORYBOARD_16x9.md`.

Usage : python outils/construire.py            (depuis 11_film_16x9/)
        python outils/construire.py --jusqua 30.6   (prototype : s'arrête après ce temps)
"""
import argparse
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
W, H = 1920, 1080

# Palette (Clino → marque) — voir STORYBOARD_16x9.md
PROFOND, POUSSE, TENDRE, PALE, LIN, ENCRE, TERRE = "#1F4D3A", "#5B8F3A", "#CFE6B0", "#EAF3E0", "#F6F1E4", "#16210C", "#9E4524"

POLICES = """
@font-face{font-family:'Nunito';font-weight:600;font-display:block;src:url('assets/fonts/nunito-600.woff2') format('woff2')}
@font-face{font-family:'Nunito';font-weight:700;font-display:block;src:url('assets/fonts/nunito-700.woff2') format('woff2')}
@font-face{font-family:'Nunito';font-weight:800;font-display:block;src:url('assets/fonts/nunito-800.woff2') format('woff2')}
@font-face{font-family:'Nunito';font-weight:900;font-display:block;src:url('assets/fonts/nunito-900.woff2') format('woff2')}
@font-face{font-family:'Kalam';font-weight:700;font-display:block;src:url('assets/fonts/Kalam-normal-700.woff2') format('woff2')}
@font-face{font-family:'Fraunces';font-weight:600;font-display:block;src:url('assets/fonts/Fraunces-normal-600.woff2') format('woff2')}
"""

# Styles communs, `R` = sélecteur racine du plan
COMMUN = f"""
R{{position:absolute;inset:0;width:{W}px;height:{H}px;overflow:hidden;font-family:Nunito,sans-serif;color:{ENCRE}}}
R *{{box-sizing:border-box;margin:0;padding:0}}
R .abs{{position:absolute}}
R .blanc{{background:radial-gradient(1200px 700px at 78% 30%,{PALE} 0%,rgba(234,243,224,0) 70%),radial-gradient(900px 600px at 10% 90%,#F1F6EA 0%,rgba(241,246,234,0) 70%),#FFFFFF}}
R .titre{{font-weight:800;letter-spacing:-.01em;line-height:1.12}}
R .mot{{display:inline-block;white-space:pre}}
R .pk{{display:inline-block;padding:0 .3em .04em;margin-left:-.1em;border-radius:999px;background:linear-gradient({POUSSE},{POUSSE}) no-repeat 0 0/0% 100%}}
R .carte{{background:#fff;border-radius:36px;box-shadow:0 40px 90px rgba(31,77,58,.20),0 8px 22px rgba(31,77,58,.10)}}
R .ombre{{box-shadow:0 40px 90px rgba(31,77,58,.22),0 8px 22px rgba(31,77,58,.12)}}
R .tel{{position:absolute;background:#10140D;padding:14px;box-shadow:0 60px 120px rgba(22,33,12,.35),inset 0 0 0 2px #3A4030}}
R .tel .ecr{{position:relative;width:100%;height:100%;overflow:hidden;background:#fff}}
R .tel .ilot{{position:absolute;left:50%;top:26px;width:120px;height:34px;margin-left:-60px;border-radius:20px;background:#10140D;z-index:5}}
R .crop{{position:absolute;background-repeat:no-repeat;overflow:hidden}}
R .tag{{position:absolute;display:flex;align-items:center;gap:14px;background:#fff;border-radius:999px;padding:12px 26px 12px 12px;font:800 30px/1 Nunito;color:{ENCRE};box-shadow:0 18px 40px rgba(31,77,58,.18)}}
R .tag b{{display:grid;place-items:center;width:46px;height:46px;border-radius:50%;background:{POUSSE};color:#fff;font:900 24px/1 Nunito}}
R .curseur{{position:absolute;width:86px;height:86px;z-index:60}}
"""

CURSEUR = f'<svg viewBox="0 0 100 100" width="86" height="86"><path d="M18 12 L84 52 L52 60 L36 88 Z" fill="{PROFOND}" stroke="{PROFOND}" stroke-width="12" stroke-linejoin="round"/></svg>'

MEDAILLON = f"""<svg viewBox="0 0 200 200" width="100%" height="100%">
<g class="anneau" style="transform-origin:100px 100px"><path class="tr" pathLength="1" d="M160.4 172 A94 94 0 1 1 183 144.1 L186 192 Z" fill="none" stroke="{PROFOND}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/></g>
<circle class="tr" pathLength="1" cx="100" cy="100" r="85" fill="none" stroke="{PROFOND}" stroke-width="2"/>
<path class="tr sil" pathLength="1" d="M44 142 Q100 124 156 142" fill="none" stroke="{TERRE}" stroke-width="6" stroke-linecap="round"/>
<path class="tr sil" pathLength="1" d="M54 158 Q100 142 146 158" fill="none" stroke="{TERRE}" stroke-width="6" stroke-linecap="round"/>
<path class="tr sil" pathLength="1" d="M68 172 Q100 160 132 172" fill="none" stroke="{TERRE}" stroke-width="6" stroke-linecap="round"/>
<path class="tr tige" pathLength="1" d="M100 130 C100 112 100 98 100 86" fill="none" stroke="{PROFOND}" stroke-width="6" stroke-linecap="round"/>
<path class="f1" d="M100 104 C80 104 64 92 62 70 C84 70 98 82 100 104 Z" fill="{PROFOND}" style="transform-origin:100px 104px"/>
<path class="f2" d="M100 90 C100 64 118 46 144 44 C146 70 128 90 100 90 Z" fill="{POUSSE}" style="transform-origin:100px 90px"/>
</svg>"""


def mots(texte, cle=None, cls="mot"):
    """Découpe un titre en mots animables ; `cle` (texte exact) part dans une pilule."""
    out = []
    reste = texte
    if cle and cle in texte:
        avant, apres = texte.split(cle, 1)
    else:
        avant, apres = texte, ""
    for m in avant.split():
        out.append(f'<span class="{cls}">{m} </span>')
    if cle and cle in texte:
        out.append(f'<span class="{cls} pk">{cle}</span>')
        for m in apres.split():
            out.append(f'<span class="{cls}"> {m}</span>')
    return "".join(out).replace("<br>", "")


def crop(img, x, y, w, h, larg_src, echelle, extra="", cls="crop"):
    """Morceau d'une capture : (x, y, w, h) en px CSS de la capture, largeur CSS `larg_src`,
    rendu à `echelle` px film par px CSS."""
    return (f'<div class="{cls}" style="width:{w*echelle:.0f}px;height:{h*echelle:.0f}px;'
            f'background-image:url(assets/cap/{img});background-size:{larg_src*echelle:.0f}px auto;'
            f'background-position:{-x*echelle:.0f}px {-y*echelle:.0f}px;{extra}"></div>')


# ---------------------------------------------------------------- plans
PLANS = []


def plan(pid, debut, duree, corps, js, css="", fond="#fff", piste=1):
    PLANS.append(dict(id=pid, debut=debut, duree=duree, corps=corps, js=js, css=css, fond=fond, piste=piste))


# P01 — liste infinie inclinée (Clino 19-23) -----------------------------------------
CHAMPS = [("▾", "Variété", "Choisir…"), ("📅", "Date de semis", "jj/mm/aaaa"), ("#", "Quantité", "0"),
          ("▾", "Parcelle", "Choisir…"), ("▾", "Unité", "graines"), ("↔", "Espacement", "cm"),
          ("≡", "Rang n°", "—"), ("💧", "Arrosage", "Choisir…"), ("▾", "Stade", "Choisir…"),
          ("✎", "Notes", "Saisir…"), ("📅", "Récolte prévue", "jj/mm/aaaa"), ("▾", "Exposition", "Choisir…")]


def p01():
    lignes = []
    for r in range(14):
        cases = []
        for k in range(9):
            ic, lab, ph = CHAMPS[(r * 5 + k * 7) % len(CHAMPS)]
            larg = 470 + ((r * 3 + k * 5) % 4) * 40
            cases.append(f'<div class="ch" style="width:{larg}px"><b>{ic}</b><span><em>{lab}</em><small>{ph}</small></span></div>')
        lignes.append(f'<div class="ligne" id="P01-l{r}">{"".join(cases)}</div>')
    corps = f"""
<div class="grille" data-layout-ignore>{"".join(lignes)}</div>
<div class="msg" id="P01-msg"><div class="fm" id="P01-fm"></div><div class="tx" id="P01-t1">Des applis, il y en a <span class="pk">plein</span></div>
<div class="tx" id="P01-t2"><span class="mot">Des cases,&nbsp;</span><span class="mot">des menus…</span></div>
<div class="tx" id="P01-t3">Tout à remplir <span class="pk">à la main</span></div></div>"""
    css = f"""
R .grille{{position:absolute;left:-760px;top:-820px;width:3400px;transform:rotate(-14deg);transform-origin:1720px 1400px}}
R .ligne{{display:flex;gap:30px;margin-bottom:30px;white-space:nowrap}}
R .ch{{flex:none;display:flex;align-items:center;gap:20px;height:104px;border-radius:999px;background:rgba(255,255,255,.96);padding:0 30px 0 18px;box-shadow:0 14px 30px rgba(0,0,0,.14)}}
R .ch b{{display:grid;place-items:center;width:66px;height:66px;border-radius:50%;background:{PALE};color:{PROFOND};font:900 28px/1 Nunito}}
R .ch span{{display:flex;flex-direction:column;gap:6px}}
R .ch em{{font:800 28px/1 Nunito;font-style:normal;color:{ENCRE}}}
R .ch small{{font:600 22px/1 Nunito;color:#9AA391}}
R .msg{{position:absolute;left:50%;top:50%;height:150px;width:1080px;margin:-75px 0 0 -540px;transform:rotate(-14deg);z-index:5}}
R .fm{{position:absolute;inset:0;border-radius:999px;background:#fff;box-shadow:0 40px 90px rgba(0,0,0,.35)}}
R .tx{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font:800 60px/1 Nunito;color:{ENCRE};opacity:0}}
"""
    js = """
tl.fromTo('#P01 .grille',{scale:1.22,rotation:-17},{scale:1.0,rotation:-13,duration:7.3,ease:'power1.out'},0);
for(let r=0;r<14;r++){const d=r%2?1:-1; tl.fromTo('#P01-l'+r,{x:d>0?-520:0},{x:d>0?0:-520,duration:7.3,ease:'none'},0);}
tl.fromTo('#P01-msg',{scale:0.4,opacity:0},{scale:1,opacity:1,duration:0.6,ease:'back.out(1.6)'},0.15);
tl.fromTo('#P01-t1',{opacity:0,y:30},{opacity:1,y:0,duration:0.4,ease:'power3.out'},0.3);
tl.fromTo('#P01-t1 .pk',{backgroundSize:'0% 100%'},{backgroundSize:'100% 100%',color:'#fff',duration:0.45,ease:'power3.out'},1.7);
tl.to('#P01-t1',{opacity:0,y:-30,duration:0.25,ease:'power2.in'},2.55);
tl.fromTo('#P01-fm',{scaleX:1},{scaleX:0.8,duration:0.45,ease:'back.out(1.4)'},2.6);
tl.set('#P01-t2',{opacity:1},2.75);
tl.fromTo('#P01-t2 .mot',{opacity:0,y:30},{opacity:1,y:0,duration:0.4,stagger:1.2,ease:'power3.out'},2.75);
tl.to('#P01-t2',{opacity:0,y:-30,duration:0.25,ease:'power2.in'},4.85);
tl.to('#P01-fm',{scaleX:0.97,duration:0.45,ease:'back.out(1.4)'},4.9);
tl.fromTo('#P01-t3',{opacity:0,y:30},{opacity:1,y:0,duration:0.4,ease:'power3.out'},5.05);
tl.fromTo('#P01-t3 .pk',{backgroundSize:'0% 100%'},{backgroundSize:'100% 100%',color:'#fff',duration:0.45,ease:'power3.out'},5.75);
"""
    plan("P01", 0.0, 7.3, corps, js, css, fond=PROFOND)


# P02 — cercle qui envahit, pilule qui s'étire et bascule (Clino 3-6) --------------------
def p02():
    corps = f"""
<div class="abs rond" id="P02-vague"></div>
<div class="abs pilule" id="P02-pil">
  <div class="tx" id="P02-a">Les autres te demandent</div>
  <div class="tx" id="P02-b">Lui, il t'<span class="pk2">écoute</span></div>
</div>
<div class="abs bouton" id="P02-bt"><svg viewBox="0 0 60 60" width="116" height="116" id="P02-fl"><path d="M44 30 H16 M28 17 L15 30 L28 43" stroke="{PROFOND}" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg></div>
<div class="abs rond" id="P02-sortie"></div>"""
    css = f"""
R .rond{{border-radius:50%}}
R #P02-vague{{left:960px;top:540px;width:2400px;height:2400px;margin:-1200px 0 0 -1200px;background:{POUSSE}}}
R #P02-sortie{{left:960px;top:540px;width:2400px;height:2400px;margin:-1200px 0 0 -1200px;background:#fff}}
R .pilule{{left:960px;top:540px;height:150px;width:150px;transform:translate(-50%,-50%);border-radius:999px;border:3px solid rgba(255,255,255,.55);overflow:hidden}}
R .pilule .tx{{position:absolute;top:0;bottom:0;display:flex;align-items:center;white-space:nowrap;font:800 64px/1 Nunito;color:#fff;opacity:0}}
R #P02-a{{left:60px}}
R #P02-b{{right:60px}}
R .pk2{{background:{TENDRE};color:{PROFOND};border-radius:999px;padding:0 .3em .05em;margin-left:.1em}}
R .bouton{{left:960px;top:540px;width:240px;height:240px;margin:-120px 0 0 -120px;border-radius:50%;background:{TENDRE};display:grid;place-items:center}}
R .bouton svg{{opacity:0}}
"""
    # pilule : 150 → 1060 px ; bouton 124 px collé à droite puis à gauche
    js = """
tl.fromTo('#P02-vague',{scale:0},{scale:1,duration:0.45,ease:'power3.inOut'},0);
tl.fromTo('#P02-bt',{scale:0},{scale:1,duration:0.4,ease:'back.out(1.8)'},0.12);
tl.to('#P02-bt',{scale:0.517,duration:0.3,ease:'power3.inOut'},0.4);
tl.to('#P02-bt svg',{opacity:1,duration:0.2},0.55);
tl.fromTo('#P02-pil',{opacity:0},{opacity:1,duration:0.2},0.45);
tl.to('#P02-pil',{width:1060,duration:0.5,ease:'power3.inOut'},0.55);
tl.to('#P02-bt',{x:(1060/2-62-13),duration:0.5,ease:'power3.inOut'},0.55);
tl.fromTo('#P02-a',{opacity:0,x:-40},{opacity:1,x:0,duration:0.35,ease:'power3.out'},0.65);
tl.to('#P02-a',{opacity:0,x:-60,duration:0.22,ease:'power2.in'},1.3);
tl.to('#P02-bt',{x:-(1060/2-62-13),duration:0.5,ease:'power3.inOut'},1.3);
tl.to('#P02-fl',{rotation:180,duration:0.5,ease:'power3.inOut'},1.3);
tl.fromTo('#P02-b',{opacity:0,x:60},{opacity:1,x:0,duration:0.4,ease:'power3.out'},1.5);
tl.to('#P02-pil',{scale:1.06,duration:0.25,yoyo:true,repeat:1,ease:'sine.inOut'},1.95);
tl.fromTo('#P02-sortie',{scale:0,x:-(1060/2-62-13)},{scale:1,x:0,duration:0.4,ease:'power3.in'},2.35);
"""
    plan("P02", 8.9, 2.75, corps, js, css, fond="transparent", piste=3)


# P03 — le médaillon se dessine (Clino 0-3 et 41-43) --------------------------------------
def p03():
    corps = f"""
<div class="abs rond3" id="P03-in"></div>
<div class="abs med" id="P03-med">{MEDAILLON}</div>
<div class="abs logo" id="P03-logo">{''.join(f'<span class="mot">{c if c != " " else "&nbsp;"}</span>' for c in "Les bons gestes")}</div>
<div class="abs sous" id="P03-sous">c'est <b>l'inverse</b></div>"""
    css = f"""
R .rond3{{left:960px;top:540px;width:2400px;height:2400px;margin:-1200px 0 0 -1200px;border-radius:50%;background:#fff}}
R .med{{left:960px;top:400px;width:340px;height:340px;margin:-170px 0 0 -170px}}
R .tr{{stroke-dasharray:1;stroke-dashoffset:1;opacity:0}}
R .logo{{left:0;right:0;top:620px;text-align:center;font:600 104px/1 Fraunces,serif;color:{PROFOND};letter-spacing:-.01em}}
R .sous{{left:0;right:0;top:770px;text-align:center;font:700 44px/1 Nunito;color:#56634A}}
R .sous b{{background:{POUSSE};color:#fff;border-radius:999px;padding:0 .3em .05em}}
"""
    js = """
tl.fromTo('#P03-in',{scale:0},{scale:1,duration:0.45,ease:'power3.inOut'},0);
tl.set('#P03-med .anneau .tr, #P03-med circle.tr',{opacity:1},0.06);
tl.set('#P03-med .sil',{opacity:1},0.4);
tl.set('#P03-med .tige',{opacity:1},0.55);
tl.fromTo('#P03-med',{scale:0.5,rotation:-90},{scale:1,rotation:0,duration:1.0,ease:'power3.out'},0.05);
tl.to('#P03-med .anneau .tr',{strokeDashoffset:0,duration:0.9,ease:'power2.inOut'},0.05);
tl.fromTo('#P03-med .anneau',{rotation:-200},{rotation:0,duration:1.1,ease:'power3.out'},0.05);
tl.to('#P03-med circle.tr',{strokeDashoffset:0,duration:0.7,ease:'power2.inOut'},0.15);
tl.to('#P03-med .sil',{strokeDashoffset:0,duration:0.45,stagger:0.1,ease:'power2.out'},0.4);
tl.to('#P03-med .tige',{strokeDashoffset:0,duration:0.35,ease:'power2.out'},0.55);
tl.fromTo('#P03-med .f1',{scale:0},{scale:1,duration:0.45,ease:'back.out(2.2)'},0.75);
tl.fromTo('#P03-med .f2',{scale:0},{scale:1,duration:0.45,ease:'back.out(2.2)'},0.85);
tl.fromTo('#P03-logo .mot',{opacity:0,y:40},{opacity:1,y:0,duration:0.4,stagger:0.03,ease:'power3.out'},0.55);
tl.fromTo('#P03-sous',{opacity:0,y:20},{opacity:1,y:0,duration:0.4,ease:'power3.out'},1.25);
tl.to('#P03-med',{rotation:8,duration:1.2,ease:'sine.inOut'},1.1);

"""
    plan("P03", 7.0, 2.4, corps, js, css, fond="transparent", piste=2)


# P04 — grand disque et bulles des écrans du guide (Clino 6-11) ---------------------------
def p04():
    bulles = [("12_onboarding_1.png", 1085, 300, 160), ("13_onboarding_2.png", 1590, 255, 150),
              ("14_onboarding_3.png", 1640, 760, 165), ("15_onboarding_4.png", 1105, 805, 150)]
    b_html = []
    for i, (img, x, y, r) in enumerate(bulles):
        b_html.append(f'<div class="bul" id="P04-b{i}" style="left:{x-r}px;top:{y-r}px;width:{2*r}px;height:{2*r}px">'
                      f'<div class="bin" style="background-image:url(assets/cap/{img});background-size:{2*r*1.55:.0f}px auto;background-position:{-2*r*0.05:.0f}px {-2*r*0.18:.0f}px"></div></div>')
    tags = [("1", "Son nom", 1180, 120), ("2", "Ta parcelle", 1660, 455), ("3", "Tes cultures", 1520, 960), ("4", "C'est prêt", 900, 610)]
    t_html = "".join(f'<div class="tag" id="P04-t{i}" style="left:{x}px;top:{y}px"><b>{n}</b>{t}</div>' for i, (n, t, x, y) in enumerate(tags))
    corps = f"""
<div class="abs titre" id="P04-ti" style="left:140px;top:360px;width:720px;font-size:88px">{mots("Ton potager prêt en 4 étapes", "en 4 étapes")}</div>
<div class="abs sous4" id="P04-so">dès la première connexion</div>
<div class="abs" id="P04-amas" style="left:0;top:0;width:{W}px;height:{H}px">
  <div class="abs disque" id="P04-d1" style="left:1010px;top:200px;width:760px;height:760px;background:{POUSSE}"></div>
  <div class="abs disque" id="P04-d2" style="left:1040px;top:215px;width:680px;height:680px;background:{TENDRE}"></div>
  <div class="abs disque" id="P04-c" style="left:1265px;top:445px;width:230px;height:230px;background:#fff;box-shadow:0 20px 50px rgba(31,77,58,.25)"><img src="assets/marque/avatar-bulle-512.png" style="width:100%;height:100%;border-radius:50%"></div>
  {''.join(b_html)}
</div>
{t_html}
<div class="abs volet" id="P04-volet"></div>"""
    css = f"""
R .disque{{border-radius:50%}}
R .bul{{position:absolute;border-radius:50%;overflow:hidden;border:10px solid #fff;box-shadow:0 30px 60px rgba(31,77,58,.25);background:#fff}}
R .bin{{position:absolute;inset:0;background-repeat:no-repeat}}
R .sous4{{left:144px;top:600px;font:700 40px/1.2 Nunito;color:#56634A}}
R .volet{{left:0;top:-200px;width:2600px;height:1500px;border-radius:80px;background:{PALE};transform-origin:0 50%}}
"""
    js = """
tl.fromTo('#P04-d1',{scale:0},{scale:1,duration:0.8,ease:'expo.out'},0.0);
tl.fromTo('#P04-d2',{scale:0},{scale:1,duration:0.8,ease:'expo.out'},0.08);
tl.fromTo('#P04-c',{scale:0},{scale:1,duration:0.6,ease:'back.out(1.8)'},0.25);
for(let i=0;i<4;i++){tl.fromTo('#P04-b'+i,{scale:0,x:(1380-[1085,1590,1640,1105][i])*0.7,y:(560-[300,255,760,805][i])*0.7},{scale:1,x:0,y:0,duration:0.8,ease:'back.out(1.4)'},0.35+i*0.12);}
tl.fromTo('#P04-amas',{rotation:-6,transformOrigin:'1380px 560px'},{rotation:8,duration:8,ease:'none'},0);
for(let i=0;i<4;i++){tl.fromTo('#P04-b'+i,{rotation:6},{rotation:-8,duration:8,ease:'none'},0);}
tl.fromTo('#P04-ti .mot',{opacity:0,y:50},{opacity:1,y:0,duration:0.5,stagger:0.16,ease:'power3.out'},0.2);
tl.fromTo('#P04-ti .pk',{backgroundSize:'0% 100%'},{backgroundSize:'100% 100%',color:'#fff',duration:0.5,ease:'power3.out'},2.3);
tl.fromTo('#P04-so',{opacity:0,y:20},{opacity:1,y:0,duration:0.5,ease:'power3.out'},1.0);
[4.4,5.3,6.5,3.0].forEach((t,i)=>tl.fromTo('#P04-t'+i,{scale:0,opacity:0},{scale:1,opacity:1,duration:0.5,ease:'back.out(2)'},t));
tl.to('#P04-amas',{y:-16,duration:1.6,yoyo:true,repeat:3,ease:'sine.inOut'},1.2);
tl.fromTo('#P04-volet',{x:2000,rotation:12},{x:-340,rotation:0,duration:0.55,ease:'power3.inOut'},7.55);
"""
    plan("P04", 11.6, 8.1, corps, js, css, fond="#fff")


# P05 — téléphone, la demande et la proposition sortent de l'écran (Clino 25-30) ----------
def p05():
    tw, th = 450, 960
    ech = (tw - 28) / 390  # px film par px CSS mobile
    corps = f"""
<div class="abs scene" id="P05-sc">
  <div class="abs titre" id="P05-ti" style="left:1040px;top:250px;width:760px;font-size:84px">{mots("Tu demandes, il prépare", "prépare")}</div>
  <div class="tel" id="P05-tel" style="left:420px;top:70px;width:{tw}px;height:{th}px;border-radius:70px">
    <div class="ecr" style="border-radius:58px">
      <div class="ilot"></div>
      {crop("07_panneau_gaston.png", 0, 0, 390, 100, 390, ech, "left:0;top:18px")}
      <div class="abs fil" id="P05-fil">
        <div class="bm moi" id="P05-m1">Crée une planche de 4 m sur 1,20 m.</div>
        <div class="bm lui" id="P05-m2"><small>Gaston propose</small><b>Planche · 4 × 1,20 m</b><span class="bts"><i class="ok">Confirmer</i><i>Modifier</i></span></div>
      </div>
      {crop("07_panneau_gaston.png", 0, 740, 390, 104, 390, ech, "left:0;bottom:0")}
    </div>
  </div>
</div>
<div class="abs pop moi2" id="P05-p1">Crée une planche de 4 m<br>sur 1,20 m.</div>
<div class="abs pop carte prop" id="P05-p2">
  <div class="ent"><img src="assets/marque/avatar-bulle-512.png"><span><small>Gaston propose</small><b>Créer une planche</b></span></div>
  <div class="dims"><span>4 m</span><em>×</em><span>1,20 m</span><span class="m2">4,8 m²</span></div>
  <div class="q">C'est préparé. Tu confirmes ?</div>
  <div class="bts2"><div class="ok2" id="P05-ok"><span id="P05-okt">Confirmer</span><span id="P05-okv">✓ C'est créé</span></div><div class="no2">Modifier</div></div>
</div>
<div class="curseur" id="P05-cur">{CURSEUR}</div>
<div class="abs onde" id="P05-onde"></div>"""
    css = f"""
R .scene{{left:0;top:0;width:{W}px;height:{H}px}}
R .fil{{left:0;right:0;top:{18+100*ech:.0f}px;bottom:{104*ech:.0f}px;background:#fff;padding:24px 18px;display:flex;flex-direction:column;gap:16px}}
R .bm{{font:700 22px/1.3 Nunito;border-radius:24px;padding:14px 18px;max-width:82%}}
R .bm.moi{{align-self:flex-end;background:#4A7C22;color:#fff;border-bottom-right-radius:8px}}
R .bm.lui{{align-self:flex-start;background:{PALE};color:{ENCRE};border-bottom-left-radius:8px;display:flex;flex-direction:column;gap:6px}}
R .bm small{{font:800 16px/1 Nunito;color:{POUSSE};text-transform:uppercase;letter-spacing:.06em}}
R .bm .bts{{display:flex;gap:8px;margin-top:6px}} R .bm .bts i{{font-style:normal;font:800 18px/1 Nunito;padding:10px 14px;border-radius:999px;background:#fff}}
R .bm .bts i.ok{{background:{PROFOND};color:#fff}}
R .pop{{z-index:20}}
R .moi2{{left:980px;top:200px;background:#4A7C22;color:#fff;font:800 44px/1.25 Nunito;border-radius:44px;border-bottom-right-radius:12px;padding:30px 40px;box-shadow:0 40px 80px rgba(31,77,58,.3)}}
R .prop{{left:960px;top:430px;width:760px;padding:40px 44px;border-radius:44px}}
R .prop .ent{{display:flex;align-items:center;gap:20px}} R .prop .ent img{{width:92px;height:92px;border-radius:50%}}
R .prop .ent span{{display:flex;flex-direction:column;gap:6px}} R .prop small{{font:800 22px/1 Nunito;color:{POUSSE};text-transform:uppercase;letter-spacing:.08em}}
R .prop b{{font:900 48px/1 Nunito;color:{ENCRE}}}
R .prop .dims{{display:flex;align-items:center;gap:14px;margin:30px 0 18px}} R .prop .dims span{{font:800 34px/1 Nunito;background:{PALE};color:{PROFOND};border-radius:999px;padding:14px 24px}}
R .prop .dims em{{font:800 34px/1 Nunito;font-style:normal;color:#8A9580}} R .prop .dims .m2{{background:{TENDRE};margin-left:auto}}
R .prop .q{{font:700 34px/1.2 Nunito;color:#56634A;margin-bottom:28px}}
R .bts2{{display:flex;gap:18px}} R .ok2,R .no2{{position:relative;height:84px;border-radius:999px;font:900 34px/84px Nunito;text-align:center}}
R .ok2{{width:330px;background:{PROFOND};color:#fff;overflow:hidden}} R .no2{{width:240px;background:#fff;color:{PROFOND};border:3px solid {TENDRE}}}
R .ok2 span{{position:absolute;inset:0}} R #P05-okv{{opacity:0;background:{POUSSE}}}
R .onde{{left:0;top:0;width:60px;height:60px;border-radius:50%;border:6px solid {POUSSE};opacity:0;z-index:59}}
"""
    js = f"""
tl.fromTo('#P05-tel',{{y:700,rotation:8}},{{y:0,rotation:-3,duration:0.9,ease:'expo.out'}},0.0);
tl.fromTo('#P05-ti .mot',{{opacity:0,y:50}},{{opacity:1,y:0,duration:0.45,stagger:0.12,ease:'power3.out'}},0.3);
tl.fromTo('#P05-ti .pk',{{backgroundSize:'0% 100%'}},{{backgroundSize:'100% 100%',color:'#fff',duration:0.45,ease:'power3.out'}},0.9);
tl.fromTo('#P05-m1',{{opacity:0,y:30,scale:0.8}},{{opacity:1,y:0,scale:1,duration:0.4,ease:'back.out(2)'}},0.3);
tl.to('#P05-ti',{{opacity:0,x:80,duration:0.35,ease:'power2.in'}},1.55);
tl.to('#P05-sc',{{scale:1.3,x:-40,y:40,transformOrigin:'645px 400px',duration:3.4,ease:'power2.inOut'}},1.4);
tl.fromTo('#P05-p1',{{opacity:0,scale:0.35,x:-430,y:60}},{{opacity:1,scale:1,x:0,y:0,duration:0.7,ease:'back.out(1.3)'}},1.6);
tl.fromTo('#P05-m2',{{opacity:0,y:30,scale:0.8}},{{opacity:1,y:0,scale:1,duration:0.4,ease:'back.out(2)'}},2.75);
tl.to('#P05-p1',{{y:-60,scale:0.88,opacity:0.55,duration:0.6,ease:'power3.inOut'}},2.85);
tl.fromTo('#P05-p2',{{opacity:0,scale:0.3,x:-440,y:40,rotation:-6}},{{opacity:1,scale:1,x:0,y:0,rotation:-2,duration:0.8,ease:'back.out(1.25)'}},2.9);
tl.fromTo('#P05-cur',{{x:1900,y:1150}},{{x:1170,y:900,duration:0.75,ease:'power3.out'}},3.55);
tl.to('#P05-cur',{{scale:0.8,duration:0.1,yoyo:true,repeat:1}},4.2);
tl.fromTo('#P05-onde',{{x:1150,y:880,scale:0.3,opacity:1}},{{scale:3,opacity:0,duration:0.5,ease:'power2.out',immediateRender:false}},4.22);
tl.to('#P05-ok',{{scale:0.94,duration:0.1,yoyo:true,repeat:1}},4.2);
tl.to('#P05-okv',{{opacity:1,duration:0.2}},4.3);
tl.to('#P05-p2',{{rotation:0,y:-10,duration:0.5,ease:'power2.out'}},4.3);
"""
    plan("P05", 19.6, 5.05, corps, js, css, fond=PALE)


# P06 — carte qui bascule en éditeur du plan, caméra qui pousse (Clino 11-16) -------------
def p06():
    cw = 1500
    e = cw / 1440
    parc = [(303, 511, 160, 48), (303, 583, 160, 48), (303, 655, 160, 48), (507, 511, 48, 48), (507, 595, 80, 40)]
    p_html = "".join(crop("d06_editeur_plein.png", x - 4, y - 4, w + 8, h + 8, 1440, e,
                          f"left:{(x-4)*e:.0f}px;top:{(y-4)*e:.0f}px", cls="crop parc")
                     .replace('class="crop parc"', f'class="crop parc" id="P06-p{i}"') for i, (x, y, w, h) in enumerate(parc))
    corps = f"""
<div class="abs persp">
  <div class="abs ecran carte" id="P06-ecr" style="left:{(W-cw)/2:.0f}px;top:90px;width:{cw}px;height:{900*e:.0f}px">
    <img src="assets/cap/d06_editeur_vide.png" style="width:100%;height:100%;display:block;border-radius:30px">
    {p_html}
    <div class="curseur" id="P06-cur" style="left:0;top:0">{CURSEUR}</div>
  </div>
</div>
<div class="abs titre6" id="P06-ti">{mots("Sur ton ordinateur, ton plan", "plan")}</div>"""
    css = f"""
R .persp{{left:0;top:0;width:{W}px;height:{H}px;perspective:2200px}}
R .ecran{{overflow:visible;border-radius:30px;transform-style:preserve-3d}}
R .parc{{border-radius:8px;filter:drop-shadow(0 6px 10px rgba(31,77,58,.25))}}
R .titre6{{left:110px;top:70px;font:800 66px/1.1 Nunito;background:#fff;border-radius:999px;padding:22px 40px;box-shadow:0 30px 60px rgba(31,77,58,.18);z-index:10}}
"""
    js = """
tl.fromTo('#P06-ecr',{rotationY:-95,rotationX:10,scale:0.7,opacity:1,transformOrigin:'50% 50%'},{rotationY:-22,rotationX:14,rotationZ:3,scale:0.92,duration:0.8,ease:'power3.out'},0.0);
tl.to('#P06-ecr',{rotationY:-6,rotationX:8,rotationZ:1,scale:1.85,x:620,y:-260,transformOrigin:'30% 60%',duration:4.6,ease:'power2.inOut'},0.8);
tl.fromTo('#P06-ti .mot',{opacity:0,y:40},{opacity:1,y:0,duration:0.45,stagger:0.15,ease:'power3.out'},0.9);
tl.fromTo('#P06-ti',{scale:0.6,opacity:0},{scale:1,opacity:1,duration:0.5,ease:'back.out(1.6)'},0.8);
tl.fromTo('#P06-ti .pk',{backgroundSize:'0% 100%'},{backgroundSize:'100% 100%',color:'#fff',duration:0.45,ease:'power3.out'},4.1);
const T=[2.55,2.9,3.25,3.6,3.95];
for(let i=0;i<5;i++){tl.fromTo('#P06-p'+i,{opacity:0,y:-60,scale:1.35},{opacity:1,y:0,scale:1,duration:0.45,ease:'back.out(2)'},T[i]);}
tl.fromTo('#P06-cur',{x:120,y:1120,scale:0.55},{x:360,y:560,duration:0.5,ease:'power3.out'},1.8);
[[360,560],[360,635],[360,710],[560,560],[580,640]].forEach((p,i)=>tl.to('#P06-cur',{x:p[0],y:p[1],duration:0.3,ease:'power2.inOut'},T[i]-0.2));
tl.to('#P06-cur',{opacity:0,duration:0.3},4.6);
"""
    plan("P06", 24.65, 6.0, corps, js, css, fond="#fff")


# P07 — carrousel circulaire des étapes (Clino 16-19) --------------------------------------
ICONES = {
    "Semis": '<path d="M50 80 C33 80 29 61 50 45 C71 61 67 80 50 80 Z"/><path d="M50 45 V24"/><path d="M50 32 C43 24 35 24 31 29"/>',
    "Godets": '<path d="M22 46 H78"/><path d="M27 46 L34 84 H66 L73 46"/><path d="M50 46 V27"/><path d="M50 34 C57 26 65 26 69 30"/>',
    "Repiquage": '<path d="M16 76 H84"/><path d="M28 50 C34 26 62 22 72 46"/><path d="M63 42 L72 47 L76 37"/><path d="M72 76 V58"/><path d="M72 64 C66 58 60 58 58 62"/>',
    "Mise en terre": '<path d="M16 74 Q50 62 84 74"/><path d="M26 86 Q50 77 74 86"/><path d="M50 69 V34"/><path d="M50 52 C38 52 32 44 32 35 C44 35 50 43 50 52 Z"/><path d="M50 45 C50 33 58 25 70 25 C70 37 62 45 50 45 Z"/>',
}


def p07():
    noms = list(ICONES)
    items = []
    for i, n in enumerate(noms):
        a = i * 24
        items.append(f'<div class="bras" id="P07-a{i}"><div class="it" id="P07-i{i}">'
                     f'<svg viewBox="0 0 100 100" width="190" height="190" fill="none" stroke="#fff" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round">'
                     + ICONES[n].replace("<path ", '<path pathLength="1" class="tr" ')
                     + f'</svg><b>{n}</b></div></div>')
    corps = f"""
<div class="abs halo"></div>
<svg class="abs cercle7" id="P07-c" viewBox="0 0 600 600" width="600" height="600"><circle cx="300" cy="300" r="290" fill="none" stroke="rgba(255,255,255,.45)" stroke-width="3" stroke-dasharray="1300 520" stroke-linecap="round"/></svg>
<div class="abs roue" id="P07-roue">{''.join(items)}</div>
<div class="abs fl7">Du semis au potager</div>"""
    css = f"""
R .halo{{inset:0;background:radial-gradient(700px 500px at 80% 10%,rgba(91,143,58,.55),rgba(91,143,58,0) 70%),radial-gradient(600px 500px at 10% 100%,rgba(207,230,176,.18),rgba(207,230,176,0) 70%)}}
R .cercle7{{left:660px;top:230px}}
R .roue{{left:960px;top:1590px;width:0;height:0}}
R .bras{{position:absolute;left:0;top:0;width:0;height:0}}
R .it{{position:absolute;left:-200px;top:-1180px;width:400px;display:flex;flex-direction:column;align-items:center;gap:18px}}
R .it b{{font:800 60px/1 Nunito;color:#fff;white-space:nowrap}}
R .tr{{stroke-dasharray:1;stroke-dashoffset:1}}
R .fl7{{left:0;right:0;top:120px;text-align:center;font:800 36px/1 Nunito;color:{TENDRE};letter-spacing:.08em;text-transform:uppercase}}
"""
    js = """
const ST=[0.15,1.0,1.75,2.75];
tl.fromTo('#P07-c',{scale:0.6,opacity:0,rotation:-60},{scale:1,opacity:1,rotation:0,duration:0.7,ease:'power3.out'},0);
tl.to('#P07-c',{rotation:200,duration:3.7,ease:'none'},0.7);
tl.fromTo('#P07 .fl7',{opacity:0,y:-20},{opacity:1,y:0,duration:0.5,ease:'power3.out'},0.2);
tl.set('#P07-roue',{rotation:0},0);
for(let i=0;i<4;i++){
  tl.set('#P07-i'+i,{scale:i===0?1:0.5,opacity:i===0?1:0.45},0);
  tl.to('#P07-i'+i+' .tr',{strokeDashoffset:0,duration:0.6,stagger:0.08,ease:'power2.out'},ST[i]);
}
for(let i=0;i<4;i++){tl.set('#P07-a'+i,{rotation:24*i},0);tl.set('#P07-i'+i,{rotation:-24*i},0);}
for(let s=1;s<4;s++){
  for(let i=0;i<4;i++){tl.to('#P07-a'+i,{rotation:24*(i-s),duration:0.55,ease:'power3.inOut'},ST[s]-0.2);tl.to('#P07-i'+i,{rotation:-24*(i-s),duration:0.55,ease:'power3.inOut'},ST[s]-0.2);}
  tl.to('#P07-i'+(s-1),{scale:0.5,opacity:0.45,duration:0.55,ease:'power3.inOut'},ST[s]-0.2);
  tl.to('#P07-i'+s,{scale:1,opacity:1,duration:0.55,ease:'power3.inOut'},ST[s]-0.2);
}
tl.fromTo('#P07-i0',{y:200,opacity:0},{y:0,opacity:1,duration:0.5,ease:'power3.out',immediateRender:false},0.05);
tl.to('#P07-roue',{scale:1.6,opacity:0,duration:0.35,ease:'power2.in'},3.4);
"""
    plan("P07", 30.6, 3.75, corps, js, css, fond=PROFOND)


# P08 — pépinière sur ordinateur + fiche du lot sur téléphone (Clino 23-25) -----------------
def p08():
    e = 1180 / 1440
    corps = f"""
<div class="abs titre" id="P08-ti" style="left:0;right:0;top:70px;text-align:center;font-size:76px">{mots("Ta pépinière, lot par lot", "lot", )}</div>
<div class="abs scene8" id="P08-sc">
  <div class="abs persp8"><div class="abs carte ecr8" id="P08-ecr" style="left:110px;top:230px;width:1180px;height:{900*e:.0f}px"><img src="assets/cap/d03_pepiniere_lots.png" style="width:100%;height:100%;border-radius:28px;display:block"></div></div>
  <div class="tel" id="P08-tel" style="left:1340px;top:200px;width:420px;height:900px;border-radius:64px"><div class="ecr" style="border-radius:52px"><div class="ilot"></div><img src="assets/cap/05_fiche_lot.png" style="width:100%;display:block;margin-top:10px"></div></div>
</div>
<div class="abs carte g8" id="P08-g"><img src="assets/marque/avatar-bulle-512.png"><div><small>Gaston · prochain geste</small><b>Lot #1 · Tomate</b><span>Sors les 12 godets la journée pour les endurcir.</span></div></div>"""
    # mots() met la pilule sur la 1re occurrence : on la veut sur le dernier « lot »
    corps = corps.replace(mots("Ta pépinière, lot par lot", "lot"),
                          '<span class="mot">Ta </span><span class="mot">pépinière, </span><span class="mot">lot </span><span class="mot">par </span><span class="mot pk">lot</span>')
    css = f"""
R .persp8{{left:0;top:0;width:{W}px;height:{H}px;perspective:2400px}}
R .ecr8{{border-radius:28px;overflow:hidden}}
R .g8{{left:700px;top:700px;width:720px;display:flex;gap:24px;align-items:center;padding:30px 36px;border-radius:40px;z-index:20}}
R .g8 img{{width:96px;height:96px;border-radius:50%;flex:none}}
R .g8 div{{display:flex;flex-direction:column;gap:8px}}
R .g8 small{{font:800 22px/1 Nunito;color:{POUSSE};text-transform:uppercase;letter-spacing:.08em}}
R .g8 b{{font:900 40px/1.05 Nunito;color:{ENCRE}}}
R .g8 span{{font:700 30px/1.25 Nunito;color:#56634A}}
"""
    js = """
tl.fromTo('#P08-ecr',{x:-500,rotationY:40,opacity:0},{x:0,rotationY:14,opacity:1,duration:0.9,ease:'expo.out'},0);
tl.to('#P08-ecr',{rotationY:6,duration:4.2,ease:'sine.inOut'},0.9);
tl.fromTo('#P08-tel',{y:800,rotation:10},{y:0,rotation:3,duration:0.9,ease:'expo.out'},0.25);
tl.to('#P08-tel',{rotation:-1,y:-10,duration:4.0,ease:'sine.inOut'},1.1);
tl.fromTo('#P08-ti .mot',{opacity:0,y:50},{opacity:1,y:0,duration:0.45,stagger:0.12,ease:'power3.out'},0.1);
tl.fromTo('#P08-ti .pk',{backgroundSize:'0% 100%'},{backgroundSize:'100% 100%',color:'#fff',duration:0.45,ease:'power3.out'},1.1);
tl.fromTo('#P08-sc',{scale:1},{scale:1.07,transformOrigin:'1200px 600px',duration:5.1,ease:'none'},0);
tl.fromTo('#P08-g',{opacity:0,scale:0.3,x:700,y:-100,rotation:6},{opacity:1,scale:1,x:0,y:0,rotation:-2,duration:0.8,ease:'back.out(1.3)'},3.0);
tl.to(['#P08-sc','#P08-g','#P08-ti'],{opacity:0,y:-40,duration:0.3,ease:'power2.in'},4.85);
"""
    plan("P08", 34.3, 5.15, corps, js, css, fond="#fff")


# P09 — le plan monte à plat puis bascule en 3D, les étapes s'allument (Clino 43-47) -------
ETAPES = [("Semé", "#E7D3A8"), ("Levé", "#CFE6B0"), ("Planté", "#B4D98C"), ("En croissance", "#7FB85A"), ("En fleur", "#F3D65F"), ("En récolte", "#F0A24A")]


def p09():
    e = 2.0
    chips = "".join(f'<div class="ch9" id="P09-c{i}"><i style="background:{c}"></i>{n}</div>' for i, (n, c) in enumerate(ETAPES))
    corps = f"""
<div class="abs titre" id="P09-ti" style="left:120px;top:90px;color:#fff;font-size:76px">{mots("D'étape en étape, sur ton plan", "sur ton plan")}</div>
<div class="abs persp9">
  <div class="abs carte plan9" id="P09-pl">{crop("d07_plan.png", 70, 356, 414, 294, 1440, e, "left:0;top:0;border-radius:28px")}</div>
</div>
<div class="abs rang9">{chips}</div>"""
    css = f"""
R .persp9{{left:0;top:0;width:{W}px;height:{H}px;perspective:2600px}}
R .plan9{{left:{(W-414*e)/2+120:.0f}px;top:250px;width:{414*e:.0f}px;height:{294*e:.0f}px;border-radius:28px;overflow:hidden;transform-style:preserve-3d}}
R .rang9{{left:120px;top:330px;width:520px;display:flex;flex-direction:column;gap:18px}}
R .ch9{{align-self:flex-start;display:flex;align-items:center;gap:16px;background:#fff;border-radius:999px;padding:14px 30px 14px 16px;font:800 34px/1 Nunito;color:{ENCRE};box-shadow:0 16px 34px rgba(22,33,12,.22)}}
R .ch9 i{{width:44px;height:44px;border-radius:50%}}
"""
    js = """
tl.fromTo('#P09-pl',{y:900,rotationX:0,scale:0.8},{y:0,scale:0.92,duration:0.7,ease:'expo.out'},0);
tl.to('#P09-pl',{rotationX:48,rotationZ:-24,x:80,y:40,scale:0.95,duration:1.0,ease:'power3.inOut'},0.75);
tl.to('#P09-pl',{rotationZ:-16,rotationX:42,scale:1.05,duration:2.25,ease:'sine.inOut'},1.75);
tl.fromTo('#P09-ti .mot',{opacity:0,y:50},{opacity:1,y:0,duration:0.45,stagger:0.12,ease:'power3.out'},0.15);
tl.fromTo('#P09-ti .pk',{backgroundSize:'0% 100%'},{backgroundSize:'100% 100%',color:'#1F4D3A',duration:0.45,ease:'power3.out'},2.2);
for(let i=0;i<6;i++){tl.fromTo('#P09-c'+i,{opacity:0,x:-80,scale:0.6},{opacity:1,x:0,scale:1,duration:0.45,ease:'back.out(1.8)'},1.25+i*0.17);}
"""
    css += f"R #P09-ti .pk{{background-image:linear-gradient({TENDRE},{TENDRE})}}\n"
    plan("P09", 39.4, 4.0, corps, js, css, fond=POUSSE)


# P10 — trois bulles qui se rangent puis se réduisent en points (Clino 38-41) -------------
def p10():
    bul = [  # (x, y, r, étiquette, capture, crop x, y, w, h, largeur source, échelle)
        (440, 600, 250, "Dis-la", "06_journal.png", 14, 562, 362, 112, 390, 1.25),
        (980, 410, 215, "Elle est rangée", "06_journal.png", 14, 330, 362, 200, 390, 1.0),
        (1500, 620, 265, "Retrouvée la saison suivante", "17_stocks.png", 14, 312, 182, 92, 390, 2.35),
    ]
    h = []
    for i, (x, y, r, lab, img, cx, cy, cw, ch, ls, ec) in enumerate(bul):
        h.append(f'<div class="b10" id="P10-b{i}" style="left:{x-r}px;top:{y-r}px;width:{2*r}px;height:{2*r}px">'
                 + crop(img, cx, cy, cw, ch, ls, ec, f"left:{r-cw*ec/2:.0f}px;top:{r-ch*ec/2-20:.0f}px;border-radius:18px;box-shadow:0 10px 24px rgba(31,77,58,.18)")
                 + f'<div class="l10">{lab}</div></div>')
    corps = f"""<div class="abs titre" id="P10-ti" style="left:0;right:0;top:60px;text-align:center;font-size:64px">{mots("Une observation ? Dis-la.", "Dis-la.")}</div>{''.join(h)}"""
    css = f"""
R .b10{{position:absolute;border-radius:50%;background:radial-gradient(circle at 35% 30%,#FFFFFF,{PALE});border:10px solid #fff;box-shadow:0 34px 70px rgba(31,77,58,.22)}}
R .l10{{position:absolute;left:50%;bottom:16%;transform:translateX(-50%);white-space:nowrap;background:{PROFOND};color:#fff;font:800 34px/1 Nunito;border-radius:999px;padding:14px 28px}}
"""
    js = """
const T=[0.0,1.2,2.65], X=[440,980,1500], Y=[600,410,620];
for(let i=0;i<3;i++){tl.fromTo('#P10-b'+i,{y:700,scale:0.4,opacity:0},{y:0,scale:1,opacity:1,duration:0.75,ease:'back.out(1.25)'},T[i]);
  tl.to('#P10-b'+i,{y:-14,duration:1.2,yoyo:true,repeat:1,ease:'sine.inOut'},T[i]+0.75);}
tl.fromTo('#P10-ti .mot',{opacity:0,y:40},{opacity:1,y:0,duration:0.4,stagger:0.1,ease:'power3.out'},0.0);
tl.fromTo('#P10-ti .pk',{backgroundSize:'0% 100%'},{backgroundSize:'100% 100%',color:'#fff',duration:0.4,ease:'power3.out'},0.2);
tl.to('#P10-ti',{opacity:0,duration:0.25},3.2);
for(let i=0;i<3;i++){tl.to('#P10-b'+i,{scale:0.12,x:(960-X[i])+(i-1)*90,y:540-Y[i],duration:0.4,ease:'power3.in'},3.2);
  tl.to('#P10-b'+i,{x:960-X[i],duration:0.2,ease:'power2.in'},3.6);}
"""
    plan("P10", 43.4, 3.8, corps, js, css, fond="#fff")


# Téléphone Telegram (bot « Les bons gestes », jamais Gaston) ------------------------------
CSS_TG = f"""
R .tg{{position:absolute;inset:0;font-family:"Segoe UI",system-ui,sans-serif;color:#111;background:linear-gradient(160deg,#D6E5BC,#C3D7A4 55%,#B5CD93)}}
R .tg-h{{position:absolute;left:0;right:0;top:0;height:112px;background:#F7F7F5;border-bottom:1px solid #DADAD5;display:flex;align-items:flex-end;padding:0 16px 10px;z-index:2}}
R .tg-h .ret{{color:#3390EC;font-size:17px;width:92px}} R .tg-h .mid{{flex:1;text-align:center}}
R .tg-h .mid b{{display:block;font-size:18px}} R .tg-h .mid span{{font-size:14px;color:#8D8D8D}}
R .tg-h img{{width:44px;height:44px;border-radius:50%;background:#fff}}
R .tg-fil{{position:absolute;left:0;right:0;top:112px;bottom:76px;padding:12px 10px;display:flex;flex-direction:column;justify-content:flex-end;gap:8px}}
R .tg-b{{max-width:330px;border-radius:18px;padding:9px 12px 7px;font-size:17px;line-height:1.38;box-shadow:0 1px 1px rgba(0,0,0,.12)}}
R .tg-b.in{{background:#fff;align-self:flex-start;border-bottom-left-radius:5px}}
R .tg-b.out{{background:#E2FFC7;align-self:flex-end;border-bottom-right-radius:5px}}
R .tg-b .t{{float:right;font-size:13px;color:#8DA27A;margin:7px 0 -2px 10px}} R .tg-b.in .t{{color:#A0A0A0}}
R .tg-in{{position:absolute;left:0;right:0;bottom:0;height:76px;background:#F7F7F5;border-top:1px solid #DADAD5;display:flex;align-items:center;gap:10px;padding:0 14px 12px;color:#9A9A9A;font-size:19px;z-index:2}}
R .tg-in .ch{{flex:1;height:40px;border-radius:20px;background:#fff;border:1px solid #DADAD5;display:flex;align-items:center;padding:0 14px;font-size:17px}}
"""


def tg_ecran(fil):
    return ('<div class="tg"><div class="tg-h"><span class="ret">‹ Retour</span><div class="mid"><b>Les bons gestes</b><span>bot</span></div>'
            '<img src="assets/marque/avatar-bulle-512.png"></div>'
            f'<div class="tg-fil">{fil}</div><div class="tg-in"><span>📎</span><div class="ch">Message</div><span style="color:#3390EC">🎙</span></div></div>')


# P13 — le bilan du soir dans Telegram, cartes et gros chiffre (Clino 30-34) --------------
def p13():
    fil = ('<div class="tg-b out" id="P13-m1">Le point du soir ?<span class="t">19:30 ✓✓</span></div>'
           '<div class="tg-b in" id="P13-m2">🌙 <b>Ton bilan du 12 mai</b><br>💧 2 arrosages — Planches 2 et 3<br>🧺 Récolte — radis, 1 kg<br>📝 1 note<br><br>Cette semaine : <b>3 récoltes (3 kg)</b>.<span class="t">19:30</span></div>')
    anneau = ('<svg viewBox="0 0 300 300" width="300" height="300"><circle cx="150" cy="150" r="122" fill="none" stroke="#EEF3E7" stroke-width="30"/>'
              f'<circle id="P13-arc" cx="150" cy="150" r="122" fill="none" stroke="{POUSSE}" stroke-width="30" stroke-linecap="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1" transform="rotate(-90 150 150)"/></svg>')
    corps = f"""
<div class="abs titre" id="P13-ti" style="left:110px;top:150px;font-size:80px;width:470px">{mots("Le soir, le point", "le point")}</div>
<div class="tel" id="P13-tel" style="left:620px;top:70px;width:440px;height:950px;border-radius:66px"><div class="ecr" style="border-radius:54px"><div class="ilot"></div>{tg_ecran(fil)}</div></div>
<div class="abs carte k13" id="P13-k1"><small>Aujourd'hui · 3 gestes</small>
  <div class="li"><i>💧</i>Arrosage · Planche 3</div><div class="li"><i>💧</i>Arrosage · Planche 2</div><div class="li"><i>🧺</i>Récolte · 1 kg de radis</div></div>
<div class="abs carte k14" id="P13-k2"><div class="ann">{anneau}<div class="num"><b id="P13-n">0,0</b><span>kg</span></div></div><div class="leg">de radis récoltés<br>cette saison</div></div>"""
    css = CSS_TG + f"""
R .k13{{left:1130px;top:150px;width:600px;padding:32px 36px;display:flex;flex-direction:column;gap:16px;z-index:20}}
R .k13 small{{font:800 24px/1 Nunito;color:{POUSSE};text-transform:uppercase;letter-spacing:.08em}}
R .k13 .li{{display:flex;align-items:center;gap:18px;font:800 32px/1 Nunito;color:{ENCRE};background:{PALE};border-radius:999px;padding:10px 24px 10px 10px}}
R .k13 .li i{{font-style:normal;display:grid;place-items:center;width:54px;height:54px;border-radius:50%;background:#fff;font-size:28px}}
R .k14{{left:1230px;top:560px;width:520px;padding:30px;display:flex;align-items:center;gap:24px;z-index:21}}
R .k14 .ann{{position:relative;width:300px;height:300px;flex:none;transform:scale(.72);margin:-42px}}
R .k14 .num{{position:absolute;inset:0;display:flex;align-items:baseline;justify-content:center;padding-top:104px;gap:6px}}
R .k14 .num b{{font:900 84px/1 Nunito;color:{ENCRE}}} R .k14 .num span{{font:800 36px/1 Nunito;color:#56634A}}
R .k14 .leg{{font:800 34px/1.2 Nunito;color:#56634A}}
"""
    js = """
tl.fromTo('#P13-tel',{y:800,rotation:-8},{y:0,rotation:-2,duration:0.9,ease:'expo.out'},0.0);
tl.to('#P13-tel',{rotation:1,y:-10,duration:4.6,ease:'sine.inOut'},0.9);
tl.fromTo('#P13-ti .mot',{opacity:0,y:50},{opacity:1,y:0,duration:0.45,stagger:0.12,ease:'power3.out'},0.2);
tl.fromTo('#P13-ti .pk',{backgroundSize:'0% 100%'},{backgroundSize:'100% 100%',color:'#fff',duration:0.45,ease:'power3.out'},1.2);
tl.fromTo('#P13-m1',{opacity:0,y:30,scale:0.8},{opacity:1,y:0,scale:1,duration:0.4,ease:'back.out(2)'},0.6);
tl.fromTo('#P13-m2',{opacity:0,y:40,scale:0.85},{opacity:1,y:0,scale:1,duration:0.5,ease:'back.out(1.6)'},1.4);
tl.fromTo('#P13-k1',{opacity:0,scale:0.3,x:-520,y:200,rotation:-6},{opacity:1,scale:1,x:0,y:0,rotation:2,duration:0.75,ease:'back.out(1.3)'},3.2);
tl.fromTo('#P13-k1 .li',{opacity:0,x:-30},{opacity:1,x:0,duration:0.35,stagger:0.12,ease:'power3.out'},3.5);
tl.fromTo('#P13-k2',{opacity:0,scale:0.3,x:-560,y:-100,rotation:6},{opacity:1,scale:1,x:0,y:0,rotation:-2,duration:0.75,ease:'back.out(1.3)'},4.25);
tl.fromTo('#P13-arc',{strokeDashoffset:1},{strokeDashoffset:0.2,duration:1.0,ease:'power2.out'},4.45);
const cpt={v:0};
tl.to(cpt,{v:4,duration:1.0,ease:'power2.out',onUpdate:()=>{const e=document.getElementById('P13-n'); if(e) e.textContent=cpt.v.toFixed(1).replace('.',',');}},4.45);
"""
    plan("P13", 47.2, 5.7, corps, js, css, fond=PALE)


# P14 — écran verrouillé, l'alerte de gel sort du téléphone (Clino 25-30) ------------------
def p14():
    notif = ('<div class="nt"><img src="assets/marque/avatar-bulle-512.png"><div><small>LES BONS GESTES · maintenant</small>'
             '<b>❄️ Gel annoncé jeudi matin</b><span>Voile tes 8 courgettes de la Planche 2 mercredi soir.</span></div></div>')
    corps = f"""
<div class="abs titre" id="P14-ti" style="left:1080px;top:90px;width:760px;color:#fff;font-size:84px;z-index:40">{mots("Il te prévient avant", "avant")}</div>
<div class="abs scene14" id="P14-sc">
  <div class="tel" id="P14-tel" style="left:560px;top:60px;width:440px;height:960px;border-radius:66px"><div class="ecr" style="border-radius:54px">
    <div class="abs verr"><div class="ilot"></div><div class="cad">🔒</div><div class="hr">19:31</div><div class="dt">mardi 12 mai</div>
    <div class="abs nt-in" id="P14-n">{notif}</div></div></div></div>
</div>
<div class="abs nt-pop" id="P14-p">{notif}</div>
<div class="curseur" id="P14-cur">{CURSEUR}</div>
<div class="abs onde" id="P14-onde"></div>"""
    css = f"""
R .scene14{{left:0;top:0;width:{W}px;height:{H}px}}
R .verr{{inset:0;background:linear-gradient(170deg,#2B5E43 0%,#4F8A3D 55%,#A8CF86 100%);color:#fff;text-align:center}}
R .verr .cad{{margin-top:84px;font-size:26px}} R .verr .hr{{font:700 104px/1 Nunito;letter-spacing:-.02em;margin-top:10px}}
R .verr .dt{{font:700 24px/1 Nunito;opacity:.9;margin-top:10px}}
R .nt-in{{left:14px;right:14px;top:330px}}
R .nt{{display:flex;gap:12px;align-items:flex-start;background:rgba(255,255,255,.93);border-radius:24px;padding:14px;text-align:left;color:{ENCRE};box-shadow:0 10px 24px rgba(0,0,0,.18)}}
R .nt img{{width:44px;height:44px;border-radius:12px;flex:none}}
R .nt div{{display:flex;flex-direction:column;gap:4px}}
R .nt small{{font:800 12px/1 Nunito;color:#6B7563;letter-spacing:.04em}} R .nt b{{font:900 18px/1.15 Nunito}} R .nt span{{font:700 16px/1.25 Nunito;color:#3B4733}}
R .nt-pop{{left:930px;top:430px;width:800px;z-index:30}}
R .nt-pop .nt{{padding:30px;border-radius:44px;gap:24px;box-shadow:0 40px 90px rgba(0,0,0,.32)}}
R .nt-pop .nt img{{width:96px;height:96px;border-radius:26px}} R .nt-pop small{{font-size:24px}} R .nt-pop b{{font-size:44px}} R .nt-pop span{{font-size:34px}}
R .onde{{left:0;top:0;width:60px;height:60px;border-radius:50%;border:6px solid #fff;opacity:0;z-index:59}}
"""
    js = """
tl.fromTo('#P14-tel',{y:30,scale:0.96},{y:0,scale:1,duration:0.5,ease:'power3.out'},0);
tl.fromTo('#P14-n',{y:-260,opacity:0},{y:0,opacity:1,duration:0.55,ease:'back.out(1.4)'},0.3);
tl.to('#P14-tel',{x:-6,duration:0.05,yoyo:true,repeat:7,ease:'none'},0.3);
tl.fromTo('#P14-ti .mot',{opacity:0,y:50},{opacity:1,y:0,duration:0.45,stagger:0.12,ease:'power3.out'},0.5);
tl.fromTo('#P14-ti .pk',{backgroundSize:'0% 100%'},{backgroundSize:'100% 100%',color:'#fff',duration:0.45,ease:'power3.out'},2.0);
tl.to('#P14-sc',{scale:1.35,x:-60,y:80,transformOrigin:'780px 420px',duration:2.8,ease:'power2.inOut'},0.8);
tl.fromTo('#P14-p',{opacity:0,scale:0.3,x:-560,y:-40,rotation:-4},{opacity:1,scale:1,x:0,y:0,rotation:-2,duration:0.8,ease:'back.out(1.3)'},1.0);
tl.fromTo('#P14-cur',{x:1900,y:1150},{x:1360,y:660,duration:0.6,ease:'power3.out'},2.1);
tl.to('#P14-cur',{scale:0.8,duration:0.1,yoyo:true,repeat:1},2.65);
tl.fromTo('#P14-onde',{x:1340,y:640,scale:0.3,opacity:1},{scale:3,opacity:0,duration:0.5,ease:'power2.out',immediateRender:false},2.67);
tl.to('#P14-p',{scale:1.04,rotation:0,duration:0.2,yoyo:true,repeat:1},2.65);
"""
    css += f"R #P14-ti .pk{{background-image:linear-gradient({TERRE},{TERRE})}}\n"
    plan("P14", 52.9, 3.5, corps, js, css, fond=f"linear-gradient(150deg,{PROFOND},{POUSSE})")


# P15 — bulles des assistants IA → médaillon, ChatGPT, « en une question » (Clino 37-43) ---
def p15():
    logos = [("chatgpt.svg", 560, 560), ("claude.svg", 960, 420), ("mistral.svg", 1360, 560)]
    b = "".join(f'<div class="lg" id="P15-l{i}" style="left:{x-130}px;top:{y-130}px"><img src="assets/logos/{f}"></div>' for i, (f, x, y) in enumerate(logos))
    rep = ('<div class="cg">'
           '<div class="cg-h"><span>☰</span><b>ChatGPT <i>›</i></b><span>✎</span></div>'
           '<div class="cg-q" id="P15-q">Fais-moi le bilan de mai au potager</div>'
           '<div class="cg-o" id="P15-o">🌱 Les bons gestes · lecture du potager</div>'
           '<div class="cg-r" id="P15-r"><b>Le potager des Tilleuls · mai</b>'
           '<p>🧺 Radis : <b>4,0 kg</b> récoltés</p><p>🌿 29 plants en terre, 7 cultures</p><p>🍅 Pépinière : 3 lots en cours</p><p>❄️ À surveiller : gel jeudi, Planche 2</p></div>'
           '<div class="cg-in">+ <span>Poser une question</span> 🎙</div></div>')
    eclats = "".join(f'<i class="ec" id="P15-e{k}" style="background:{[POUSSE, TENDRE, TERRE, PROFOND][k % 4]}"></i>' for k in range(18))
    corps = f"""
<div class="abs titre" id="P15-t1" style="left:0;right:0;top:130px;text-align:center;font-size:76px">{mots("Ton assistant IA ?", "assistant IA")}</div>
{b}
<div class="abs med15" id="P15-med">{MEDAILLON.replace('class="tr', 'class="tr15')}</div>
<div class="abs gauche15" id="P15-g">
  <div class="mini">{''.join(f'<span><img src="assets/logos/{f}"></span>' for f, _, _ in logos)}</div>
  <div class="titre t15" id="P15-t2">{mots("Tes rapports en une question", "une question")}</div>
  <div class="s15">Il suffit d'ajouter ton connecteur MCP <b>Les bons gestes</b>.</div>
</div>
<div class="tel" id="P15-tel" style="left:1220px;top:70px;width:440px;height:950px;border-radius:66px"><div class="ecr" style="border-radius:54px"><div class="ilot"></div>{rep}</div></div>
<div class="abs eclats" id="P15-ecl">{eclats}</div>
<div class="curseur" id="P15-cur">{CURSEUR}</div>"""
    css = f"""
R .lg{{position:absolute;width:260px;height:260px;border-radius:50%;background:#fff;display:grid;place-items:center;box-shadow:0 30px 60px rgba(31,77,58,.22)}}
R .lg img{{width:130px;height:130px;object-fit:contain}}
R .med15{{left:110px;top:150px;width:150px;height:150px}}
R .med15 .tr15{{stroke-dasharray:none}}
R .gauche15{{left:120px;top:330px;width:960px}}
R .gauche15 .mini{{display:flex;gap:16px;margin-bottom:34px}}
R .gauche15 .mini span{{width:84px;height:84px;border-radius:24px;background:#fff;display:grid;place-items:center;box-shadow:0 12px 26px rgba(31,77,58,.16)}}
R .gauche15 .mini img{{width:50px;height:50px;object-fit:contain}}
R .t15{{font-size:84px;width:900px}}
R .s15{{margin-top:30px;font:700 38px/1.3 Nunito;color:#56634A;width:820px}} R .s15 b{{color:{PROFOND}}}
R .cg{{position:absolute;inset:0;background:#fff;font-family:"Segoe UI",system-ui,sans-serif;color:#0D0D0D}}
R .cg-h{{height:104px;display:flex;align-items:flex-end;justify-content:space-between;padding:0 22px 14px;font-size:24px}}
R .cg-h b{{font:600 21px "Segoe UI"}} R .cg-h i{{color:#8F8F8F;font-style:normal}}
R .cg-q{{margin:22px 16px 0 auto;width:fit-content;max-width:300px;background:#F1F1F1;border-radius:22px;padding:12px 18px;font-size:18px;line-height:1.35}}
R .cg-o{{margin:22px 16px 0;font-size:14px;color:#6B6B6B;background:#F7F7F7;border-radius:12px;padding:8px 12px;width:fit-content}}
R .cg-r{{margin:16px 18px 0;font-size:17px;line-height:1.45}} R .cg-r p{{margin-top:8px}}
R .cg-in{{position:absolute;left:14px;right:14px;bottom:24px;height:66px;border-radius:33px;background:#F4F4F4;display:flex;align-items:center;gap:12px;padding:0 20px;font-size:20px;color:#0D0D0D}}
R .cg-in span{{flex:1;color:#8F8F8F;font-size:17px}}
R .eclats{{left:0;top:0;width:0;height:0;z-index:40}}
R .ec{{position:absolute;left:0;top:0;width:22px;height:12px;border-radius:6px;opacity:0}}
"""
    # éclats déterministes autour de la pilule « une question »
    import math
    ecl_js = []
    for k in range(18):
        a = k * 20 + (k % 3) * 7
        d = 150 + (k * 37) % 110
        ecl_js.append(f"tl.fromTo('#P15-e{k}',{{x:{CX15},y:{CY15},rotation:{a},opacity:1,scale:1}},{{x:{CX15 + d*math.cos(math.radians(a)):.0f},y:{CY15 + d*math.sin(math.radians(a)):.0f},rotation:{a+160},opacity:0,scale:0.6,duration:0.8,ease:'power3.out',immediateRender:false}},4.62);")
    js = """
tl.fromTo('#P15-t1 .mot',{opacity:0,y:50},{opacity:1,y:0,duration:0.45,stagger:0.12,ease:'power3.out'},0.1);
tl.fromTo('#P15-t1 .pk',{backgroundSize:'0% 100%'},{backgroundSize:'100% 100%',color:'#fff',duration:0.45,ease:'power3.out'},0.7);
for(let i=0;i<3;i++){tl.fromTo('#P15-l'+i,{scale:0,y:200},{scale:1,y:0,duration:0.7,ease:'back.out(1.5)'},0.15+i*0.18);
  tl.to('#P15-l'+i,{y:-14,duration:0.6,yoyo:true,repeat:1,ease:'sine.inOut'},0.9+i*0.1);}
tl.to('#P15-t1',{opacity:0,y:-40,duration:0.3,ease:'power2.in'},1.75);
const X=[560,960,1360],Y=[560,420,560];
for(let i=0;i<3;i++){tl.to('#P15-l'+i,{scale:0.18,x:185-X[i]+(i-1)*40,y:225-Y[i],duration:0.5,ease:'power3.inOut'},1.8+i*0.04);
  tl.to('#P15-l'+i,{x:185-X[i],opacity:0,duration:0.18,ease:'power2.in'},2.32);}
tl.fromTo('#P15-med',{scale:0,rotation:-180},{scale:1,rotation:0,duration:0.6,ease:'back.out(1.6)'},2.35);
tl.fromTo('#P15-g .mini span',{scale:0},{scale:1,duration:0.4,stagger:0.08,ease:'back.out(2)'},2.5);
tl.fromTo('#P15-t2 .mot',{opacity:0,y:50},{opacity:1,y:0,duration:0.45,stagger:0.1,ease:'power3.out'},2.6);
tl.fromTo('#P15-g .s15',{opacity:0,y:20},{opacity:1,y:0,duration:0.45,ease:'power3.out'},3.0);
tl.fromTo('#P15-tel',{y:1150,rotation:8},{y:0,rotation:2,duration:0.9,ease:'expo.out'},2.4);
tl.fromTo('#P15-q',{opacity:0,y:20},{opacity:1,y:0,duration:0.35,ease:'back.out(2)'},2.9);
tl.fromTo('#P15-o',{opacity:0},{opacity:1,duration:0.3},3.3);
tl.fromTo('#P15-r',{opacity:0},{opacity:1,duration:0.01},3.6);
tl.fromTo('#P15-r > *',{opacity:0,y:12},{opacity:1,y:0,duration:0.3,stagger:0.15,ease:'power2.out'},3.6);
tl.fromTo('#P15-cur',{x:1300,y:1150},{x:CXc,y:CYc,duration:0.55,ease:'power3.out'},4.0);
tl.to('#P15-cur',{scale:0.8,duration:0.1,yoyo:true,repeat:1},4.55);
tl.fromTo('#P15-t2 .pk',{backgroundSize:'0% 100%'},{backgroundSize:'100% 100%',color:'#fff',duration:0.35,ease:'power3.out'},4.6);
tl.to('#P15-t2 .pk',{scale:1.08,duration:0.15,yoyo:true,repeat:1},4.6);
""".replace("CXc", str(CX15 + 40)).replace("CYc", str(CY15 + 30)) + "\n".join(ecl_js)
    plan("P15", 56.4, 5.6, corps, js, css, fond="#fff")


CX15, CY15 = 400, 600  # centre de la pilule « une question » (vérifié à l'image)


# P17 — les membres, étiquettes de rôle manuscrites, l'invitation sort (Clino 50-54) -----
def p17():
    ech = 412 / 390
    y0 = 60 + 14
    roles = [("Propriétaire", 289), ("Éditeur", 404), ("Lecteur", 519)]
    lab = []
    for i, (r, cy) in enumerate(roles):
        y = y0 + cy * ech
        lab.append(f'<div class="rl" id="P17-r{i}" style="left:1230px;top:{y - 40:.0f}px">{r}</div>'
                   f'<svg class="abs fl17" style="left:1010px;top:{y - 60:.0f}px" width="240" height="120" viewBox="0 0 240 120"><path id="P17-f{i}" pathLength="1" d="M215 52 C170 10 90 20 30 62 M30 62 L52 40 M30 62 L60 70" fill="none" stroke="{TERRE}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    corps = f"""
<div class="abs titre" id="P17-ti" style="left:110px;top:150px;width:520px;font-size:76px">{mots("À plusieurs, un seul carnet", "carnet")}</div>
<div class="tel" id="P17-tel" style="left:640px;top:60px;width:440px;height:960px;border-radius:66px"><div class="ecr" style="border-radius:54px"><div class="ilot"></div><img src="assets/cap/09_membres.png" style="width:100%;display:block"></div></div>
{''.join(lab)}
<div class="abs carte inv" id="P17-inv">{crop("19_invitation_code.png", 53, 342, 285, 248, 390, 1.75, "position:relative;border-radius:20px")}</div>"""
    css = f"""
R .rl{{position:absolute;font:700 58px/1 Kalam,cursive;color:{TERRE};white-space:nowrap}}
R .fl17 path{{stroke-dasharray:1;stroke-dashoffset:1}}
R .inv{{left:110px;top:560px;padding:14px;border-radius:34px;z-index:20}}
"""
    js = """
tl.fromTo('#P17-tel',{y:800,rotation:-6},{y:0,rotation:0,duration:0.9,ease:'expo.out'},0.0);
tl.fromTo('#P17-ti .mot',{opacity:0,y:50},{opacity:1,y:0,duration:0.45,stagger:0.12,ease:'power3.out'},0.25);
tl.fromTo('#P17-ti .pk',{backgroundSize:'0% 100%'},{backgroundSize:'100% 100%',color:'#fff',duration:0.45,ease:'power3.out'},3.3);
tl.fromTo('#P17-inv',{opacity:0,scale:0.3,x:600,y:-60,rotation:6},{opacity:1,scale:1,x:0,y:0,rotation:-3,duration:0.8,ease:'back.out(1.3)'},1.2);
for(let i=0;i<3;i++){tl.to('#P17-f'+i,{strokeDashoffset:0,duration:0.4,ease:'power2.out'},2.05+i*0.3);
  tl.fromTo('#P17-r'+i,{opacity:0,x:30,rotation:-4},{opacity:1,x:0,rotation:0,duration:0.4,ease:'back.out(2)'},2.15+i*0.3);}
tl.to('#P17-tel',{y:-12,duration:2,yoyo:true,repeat:1,ease:'sine.inOut'},1.0);
"""
    plan("P17", 62.0, 6.0, corps, js, css, fond="#fff")


# P18 — mots plein cadre sur aplats qui changent (Clino 34-37) -----------------------------
def p18():
    pans = [(PROFOND, "#fff", '<span style="font-family:Fraunces,serif;font-weight:600">Les bons gestes.</span>'),
            (POUSSE, "#fff", "Désormais,"),
            (TENDRE, PROFOND, "tu ne jardines"),
            ("#fff", ENCRE, f'plus <span class="pk" id="P18-pk">seul.</span>')]
    corps = "".join(f'<div class="abs pan" id="P18-p{i}" style="background:{bg};color:{c}"><div class="mt" id="P18-m{i}">{t}</div></div>' for i, (bg, c, t) in enumerate(pans))
    css = """
R .pan{left:0;top:0;width:1920px;height:1080px;display:flex;align-items:center;justify-content:center;opacity:0}
R .mt{font:900 128px/1 Nunito;letter-spacing:-.01em}
"""
    js = """
const T=[0.0,1.8,2.9,3.8];
for(let i=0;i<4;i++){tl.set('#P18-p'+i,{opacity:1},T[i]); if(i>0) tl.set('#P18-p'+(i-1),{opacity:0},T[i]);
  tl.fromTo('#P18-m'+i,{opacity:0,scale:0.82,filter:'blur(10px)'},{opacity:1,scale:1,filter:'blur(0px)',duration:0.45,ease:'power3.out'},T[i]+0.02);}
tl.fromTo('#P18-pk',{backgroundSize:'0% 100%'},{backgroundSize:'100% 100%',color:'#fff',duration:0.45,ease:'power3.out'},4.25);
tl.to('#P18-m3',{scale:1.05,duration:0.9,ease:'sine.out'},4.3);
"""
    plan("P18", 68.0, 5.8, corps, js, css, fond=PROFOND)


# P19 — un cercle envahit l'écran, carte finale (Clino 55-68) -------------------------------
def p19():
    tag = "Cultive autrement, et chaque saison un peu mieux."
    corps = f"""
<div class="abs rond19" id="P19-c1" style="background:{TENDRE}"></div>
<div class="abs rond19" id="P19-c2" style="background:#fff"></div>
<div class="abs med19" id="P19-med">{MEDAILLON}</div>
<div class="abs logo19" id="P19-logo">Les bons gestes</div>
<div class="abs tag19" id="P19-tag">{''.join(f'<span class="mot">{m}&nbsp;</span>' for m in tag.split())}</div>
<div class="abs bt19" id="P19-bt"><span>Commencer</span><i id="P19-k"><svg viewBox="0 0 60 60" width="44" height="44"><path d="M16 30 H44 M32 17 L45 30 L32 43" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg></i></div>"""
    css = f"""
R .rond19{{left:960px;top:540px;width:2400px;height:2400px;margin:-1200px 0 0 -1200px;border-radius:50%}}
R .med19{{left:960px;top:300px;width:280px;height:280px;margin:-140px 0 0 -140px}}
R .tr{{stroke-dasharray:1;stroke-dashoffset:1;opacity:0}}
R .logo19{{left:0;right:0;top:470px;text-align:center;font:600 112px/1 Fraunces,serif;color:{PROFOND}}}
R .tag19{{left:0;right:0;top:640px;text-align:center;font:800 46px/1 Nunito;color:#56634A}}
R .bt19{{left:960px;top:800px;height:104px;width:420px;margin-left:-210px;border-radius:999px;border:3px solid {TENDRE};background:#fff;display:flex;align-items:center;padding:0 12px 0 44px;justify-content:space-between;box-shadow:0 24px 50px rgba(31,77,58,.16)}}
R .bt19 span{{font:900 40px/1 Nunito;color:{PROFOND}}}
R .bt19 i{{width:80px;height:80px;border-radius:50%;background:{POUSSE};display:grid;place-items:center}}
"""
    js = """
tl.fromTo('#P19-c1',{scale:0},{scale:1,duration:0.55,ease:'power3.inOut'},0);
tl.fromTo('#P19-c2',{scale:0},{scale:1,duration:0.55,ease:'power3.inOut'},0.3);
tl.set('#P19-med .anneau .tr, #P19-med circle.tr',{opacity:1},0.7);
tl.fromTo('#P19-med',{scale:0.4,rotation:-120},{scale:1,rotation:0,duration:1.0,ease:'power3.out'},0.65);
tl.to('#P19-med .anneau .tr',{strokeDashoffset:0,duration:0.9,ease:'power2.inOut'},0.7);
tl.fromTo('#P19-med .anneau',{rotation:-220},{rotation:0,duration:1.2,ease:'power3.out'},0.7);
tl.to('#P19-med circle.tr',{strokeDashoffset:0,duration:0.7,ease:'power2.inOut'},0.8);
tl.set('#P19-med .sil',{opacity:1},1.0);
tl.to('#P19-med .sil',{strokeDashoffset:0,duration:0.45,stagger:0.1,ease:'power2.out'},1.0);
tl.set('#P19-med .tige',{opacity:1},1.15);
tl.to('#P19-med .tige',{strokeDashoffset:0,duration:0.35,ease:'power2.out'},1.15);
tl.fromTo('#P19-med .f1',{scale:0},{scale:1,duration:0.45,ease:'back.out(2.2)'},1.35);
tl.fromTo('#P19-med .f2',{scale:0},{scale:1,duration:0.45,ease:'back.out(2.2)'},1.45);
tl.fromTo('#P19-logo',{opacity:0,y:40},{opacity:1,y:0,duration:0.6,ease:'power3.out'},1.3);
tl.fromTo('#P19-tag .mot',{opacity:0,y:30},{opacity:1,y:0,duration:0.4,stagger:0.17,ease:'power3.out'},1.7);
tl.fromTo('#P19-bt',{opacity:0,scale:0.6},{opacity:1,scale:1,duration:0.6,ease:'back.out(1.8)'},3.6);
tl.fromTo('#P19-k',{x:-250},{x:0,duration:0.6,ease:'power3.inOut'},4.2);
tl.fromTo('#P19-bt span',{opacity:0,x:-20},{opacity:1,x:0,duration:0.4,ease:'power3.out'},4.55);
tl.to('#P19-bt',{scale:1.06,duration:0.5,yoyo:true,repeat:3,ease:'sine.inOut'},5.0);
tl.to('#P19-med .anneau',{rotation:40,duration:2.5,ease:'sine.inOut'},2.1);
tl.to('#P19-med .anneau',{rotation:0,duration:2.4,ease:'sine.inOut'},4.6);
"""
    plan("P19", 73.2, 7.0, corps, js, css, fond="transparent", piste=2)


# ---------------------------------------------------------------- audio
VOIX = [("00_narrateur", 0.4, 10.64), ("01_narrateur", 11.6, 7.44), ("02a_camille", 19.8, 2.48), ("02b_gaston", 22.5, 1.84),
        ("02c_narrateur", 24.8, 5.20), ("03_narrateur", 30.8, 8.52), ("04_narrateur", 39.6, 7.20),
        ("06_narrateur", 47.4, 8.32), ("07_narrateur", 56.6, 4.80), ("09_narrateur", 62.2, 5.28), ("10_narrateur", 68.2, 6.96)]
# v80 : chapitre 05 (vocal au potager) et 08 (partout) retirés le 29/11 à la demande du porteur
BRUITAGES = [("swish", 7.0, 0.44, 0.25), ("whoosh", 8.85, 0.95, 0.3), ("swish", 19.1, 0.44, 0.3), ("tap", 23.8, 0.41, 0.45),
             ("whoosh", 24.6, 0.95, 0.3), ("swish", 30.6, 0.44, 0.25), ("whoosh", 34.25, 0.95, 0.25), ("swish", 39.4, 0.44, 0.25),
             ("papier", 43.4, 0.57, 0.3), ("swish", 47.2, 0.44, 0.25), ("vibration", 53.2, 1.4, 0.5), ("tap", 55.55, 0.41, 0.45),
             ("swish", 56.4, 0.44, 0.25), ("tap", 60.95, 0.41, 0.45), ("whoosh", 62.0, 0.95, 0.25), ("papier", 63.2, 0.57, 0.3),
             ("tampon", 68.7, 1.1, 0.35), ("swish", 73.2, 0.44, 0.25),
             ("clic", 77.95, 0.16, 0.15)]  # clic quand la flèche du bouton « Commencer » arrive en butée


def ecrire_plan(p):
    R = f'[data-composition-id="{p["id"]}"]'
    css = (COMMUN + p["css"]).replace("R ", R + " ").replace("R{", R + "{").replace("R.", R + ".")
    html = f"""<template>
<style>{POLICES}{css}
{R}{{background:{p['fond']}}}
</style>
<div data-composition-id="{p['id']}" id="{p['id']}" data-width="{W}" data-height="{H}" data-duration="{p['duree']}">
{p['corps']}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{p['js']}
window.__timelines["{p['id']}"] = tl;
</script>
</template>
"""
    (RACINE / "compositions" / f"{p['id']}.html").write_text(html, encoding="utf-8")


def ecrire_index(fin):
    plans = "\n".join(
        f'      <div id="{p["id"]}-h" data-composition-id="{p["id"]}" data-composition-src="compositions/{p["id"]}.html" '
        f'data-start="{p["debut"]}" data-duration="{p["duree"]}" data-track-index="{p["piste"]}" data-track-kind="graphics" '
        f'data-width="{W}" data-height="{H}"></div>' for p in sorted(PLANS, key=lambda q: q['debut']))
    voix = "\n".join(
        f'      <audio id="voix-{n.replace("_", "-")}" class="clip" src="assets/audio/{n}.wav" data-start="{d}" data-duration="{du}" data-track-index="5" data-volume="1"></audio>'
        for n, d, du in VOIX if d < fin)
    sfx = "\n".join(
        f'      <audio id="sfx-{i}" class="clip" src="assets/sfx/{n}.{'wav' if n == 'tampon' else 'mp3'}" data-start="{d}" data-duration="{du}" data-track-index="{6 + i % 2}" data-volume="{v}"></audio>'
        for i, (n, d, du, v) in enumerate(BRUITAGES) if d < fin)
    html = f"""<!doctype html>
<html lang="fr" data-resolution="landscape">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: #fff; }}
      #root {{ position: relative; width: 100%; height: 100%; background: #fff; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{fin}" data-width="{W}" data-height="{H}">
{plans}
{voix}
{sfx}
      <audio id="musique" class="clip" src="assets/audio/musique_80.wav" data-start="0" data-duration="{fin}" data-track-index="9" data-volume="1"></audio>
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""
    (RACINE / "index.html").write_text(html, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jusqua", type=float, default=80.2)
    a = ap.parse_args()
    for f in (p01, p02, p03, p04, p05, p06, p07, p08, p09, p10, p13, p14, p15, p17, p18, p19):
        f()
    (RACINE / "compositions").mkdir(exist_ok=True)
    for p in PLANS:
        if p["debut"] < a.jusqua:
            ecrire_plan(p)
    ecrire_index(a.jusqua)
    print(f"{len(PLANS)} plans, index jusqu'à {a.jusqua} s")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
