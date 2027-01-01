---
name: Assistant Potager
description: Un carnet de potager qui se lit comme des étiquettes de jardin.
colors:
  vert-potager: "#4A7C22"
  vert-profond: "#2F5416"
  vert-tendre: "#EAF3DE"
  vert-texte: "#3B6A1B"
  fond: "#F5F7F1"
  surface: "#FFFFFF"
  surface-alt: "#F1F5EB"
  bordure: "#E2E7DA"
  texte: "#16210C"
  texte-second: "#5A6B4B"
  texte-discret: "#8A9880"
  etape-seme: "#E6CFA2"
  etape-leve: "#CDE9A6"
  etape-croissance: "#86C163"
  etape-fleur: "#F4D35E"
  etape-recolte: "#F2A54A"
  etape-termine: "#DADAD2"
  etape-encre: "#2A3A1A"
  du: "#D9822B"
  du-fond: "#FFF1E2"
  du-texte: "#8A3B0B"
  autre-jour-fond: "#FFF4DC"
  autre-jour-texte: "#7A4D00"
  encre-carnet: "#2B3A63"
  papier-carnet: "#FBF8EF"
  pepiniere: "#5B4690"
  alerte: "#AF3A2F"
  information: "#2A6E8F"
typography:
  headline:
    fontFamily: "Lora, Georgia, 'Times New Roman', serif"
    fontSize: "28px"
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: "-0.01em"
  title:
    fontFamily: "Lora, Georgia, 'Times New Roman', serif"
    fontSize: "17px"
    fontWeight: 600
  body:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'SF Pro Text', system-ui, sans-serif"
    fontSize: "13.5px"
    fontWeight: 400
    lineHeight: 1.45
  label:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'SF Pro Text', system-ui, sans-serif"
    fontSize: "11.5px"
    fontWeight: 600
  carnet:
    fontFamily: "Kalam, cursive"
    fontSize: "16.5px"
    fontWeight: 400
    lineHeight: 1.3
rounded:
  case: "2px"
  controle: "10px"
  champ: "12px"
  carte: "16px"
  feuille: "22px"
  pilule: "999px"
spacing:
  xs: "6px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "24px"
components:
  button-primary:
    backgroundColor: "{colors.vert-potager}"
    textColor: "{colors.surface}"
    rounded: "{rounded.controle}"
    padding: "10px 16px"
  button-ghost:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.texte-second}"
    rounded: "{rounded.controle}"
    padding: "10px 16px"
  button-soft:
    backgroundColor: "{colors.vert-tendre}"
    textColor: "{colors.vert-texte}"
    rounded: "{rounded.controle}"
    padding: "10px 16px"
  card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.carte}"
    padding: "16px"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.texte}"
    rounded: "{rounded.champ}"
    height: "46px"
  toolbar-control:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.texte}"
    rounded: "{rounded.champ}"
    height: "40px"
  pastille-etape:
    rounded: "11px"
    size: "40px"
  note-carnet:
    backgroundColor: "{colors.papier-carnet}"
    textColor: "{colors.encre-carnet}"
    typography: "{typography.carnet}"
    rounded: "{rounded.champ}"
    padding: "9px 12px 10px"
  bouton-noter:
    backgroundColor: "{colors.vert-potager}"
    textColor: "{colors.surface}"
    rounded: "{rounded.pilule}"
    size: "62px"
---

# Design System: Assistant Potager

## Overview

**Creative North Star: « L'étiquette de jardin »**

Au potager, une étiquette plantée dans la terre dit en un coup d'œil ce qui pousse là et où il en est. L'interface fait
pareil : chaque culture porte une pastille de couleur et un pictogramme qui donnent son étape, partout au même
endroit et de la même façon. La couleur sert à repérer, pas à décorer.

L'interface est le carnet du potager : en un coup d'œil, ce qui ne va pas ressort et ce qui va reste calme. Gaston en
est un acteur central : on le rejoint depuis chaque écran, à la voix d'abord.

Autour des étiquettes, tout reste calme : surfaces claires, bordures fines, une seule couleur d'action (le vert
potager). Le jardinier lit dehors, au téléphone, en quelques secondes.

L'interface ne doit devenir ni un tableau de bord SaaS froid (cartes de chiffres génériques, gris, graphiques
partout), ni une application ludique (badges, mascotte envahissante, couleurs criardes), ni un décor rustique
(textures bois, illustrations, écriture manuscrite partout).

**Key Characteristics:**

- L'étape d'une culture se lit à la couleur **et** au pictogramme.
- Un vert unique pour agir ; les autres teintes ont chacune un sens fixe.
- L'écriture manuscrite appartient au jardinier.
- Presque à plat : bordures fines, ombre très légère.
- Mode clair et mode sombre sur toutes les vues.

## Colors

Un fond végétal très pâle, un vert d'action, et une famille de couleurs d'étiquettes qui portent l'information.

### Primary

- **Vert potager** (vert-potager) : boutons principaux, onglet actif, bouton Noter, micro.
- **Vert profond** (vert-profond) : départ du dégradé du bandeau, libellés actifs.
- **Vert tendre** (vert-tendre) : fond de la sélection, du Mot de Gaston, de l'en-tête « À enregistrer ».
- **Vert texte** (vert-texte) : texte vert sur fond clair.

### Secondary : les étiquettes d'étape

Semé (etape-seme), Levé, Planté et En godet (etape-leve), En croissance (etape-croissance), En fleur (etape-fleur),
En récolte (etape-recolte), Terminé (etape-termine). L'encre posée dessus est toujours foncée (etape-encre).

### Tertiary : les signaux

- **Orange « à faire »** (jetons du, du-fond, du-texte) : ce qui attend un geste aujourd'hui (« à faire ») ou en retard (« en retard »). À l'écran on n'écrit jamais « dû ».
- **Ambre autre jour** (autre-jour-fond, autre-jour-texte) : on regarde une date qui n'est pas aujourd'hui.
- **Violet pépinière** (pepiniere) : la pépinière et ses lots.
- **Encre et papier du carnet** (encre-carnet, papier-carnet) : le texte du jardinier.
- **Rouge** (alerte) : refus, perte, retard grave. **Bleu** (information) : eau, froid, information.

### Neutral

Fond (fond), surface (surface), surface secondaire (surface-alt), bordure (bordure), texte (texte), texte secondaire
(texte-second), texte discret (texte-discret).

En mode sombre, les surfaces et les textes changent (valeurs dans `frontend/src/index.css`, bloc `.dark`). Les
couleurs d'étape ne changent pas, et les boutons pleins gardent le vert potager.

### Named Rules

**La règle de l'étiquette.** Une couleur d'étape ne dit que l'étape. Elle ne sert jamais à décorer un bloc, un bouton
ou un graphique sans rapport.

**La règle des deux indices.** Aucune information ne repose sur la couleur seule : un pictogramme, une trame ou un mot
la double. Les hachures veulent dire « prévu, à confirmer » ; le point orange veut dire « à faire ».

**La règle du coup d'œil.** Les signaux (orange « à faire », rouge) sont réservés à ce qui demande l'attention, placé en tête.
Ce qui va bien ne réclame rien. Le test : sans lire une phrase, on trouve ce qui ne va pas.

## Typography

**Titres :** Lora (repli Georgia). **Corps :** police système. **Carnet :** Kalam.

Lora donne le ton d'un carnet de jardin sans nuire à la lecture ; la police système reste nette en petit et dehors.

### Hierarchy

- **Headline** (Lora 700, 28 px sur ordinateur, 25 px sur mobile, 18 px quand l'en-tête se resserre) : titre de page.
- **Title** (Lora 600, 17 px) : titre de carte ; 21 px pour le nom d'une culture dans sa fiche.
- **Body** (système 400, 13 à 14,5 px, interligne 1,45) : texte courant et contrôles.
- **Label** (système 600 à 700, 10,5 à 12,5 px) : métadonnées, pastilles, barre basse.
- **Carnet** (Kalam 400, 16,5 px, encre bleue) : le texte dicté ou écrit.

### Named Rules

**La règle du carnet.** Kalam est réservée à ce que le jardinier a dicté ou écrit. Ni le nom de Gaston, ni un titre,
ni une date. Le test `frontend/src/lib/kalam.test.js` le surveille.

## Layout

- Une page s'empile toujours dans le même ordre : en-tête, Mot de Gaston, barre d'outils, contenu. Seul le contenu
  défile. Une bande sans contenu disparaît.
- Une seule bascule de structure à 900 px : barre basse en dessous, bandeau haut au-dessus. Largeur maximale 1320 px.
- Les composants réutilisables s'adaptent à leur conteneur (container queries), pas à l'écran.
- Marges latérales de 16 px sur mobile, 24 px sur ordinateur. Intérieur de carte 16 px, écarts courants 6 à 12 px.
- La fiche s'ouvre en feuille montante sur mobile, en panneau droit de 400 px sur ordinateur.

## Elevation & Depth

Presque à plat : une bordure de 1 px sépare, l'ombre ne fait que soulever légèrement.

### Shadow Vocabulary

- **Carte** (`0 1px 2px rgba(22,33,12,.06), 0 4px 14px rgba(22,33,12,.05)`) : toutes les cartes.
- **Noter** (`0 0 0 5px var(--surface), 0 8px 18px rgba(47,84,22,.42)`) : le seul élément franchement détaché.
- **Menu montant** (`0 -12px 30px rgba(0,0,0,.14)`) : le menu « Plus » de la barre basse.

## Shapes

Des coins arrondis qui grandissent avec la taille de l'objet : contrôle 10 px, champ et note 12 px, carte 16 px,
feuille mobile 22 px en haut. Les actions de Gaston, les puces et les onglets mobiles sont des pilules. La pastille
d'étape est un carré arrondi (40 px, rayon 11 px ; 30 px en petit).

## Components

### Buttons

Sobres et nets. Principal en vert plein, fantôme avec bordure, doux en vert tendre, discret sans fond. Texte 13,5 px
en 600, rayon 10 px ; désactivé à 40 % d'opacité.

### Chips

Pilules de 11,5 px en 600 sur fond doux de leur teinte. La **puce d'étape** associe pictogramme et libellé ; sa
variante prévue est hachurée.

### Cards / Containers

Fond surface, bordure 1 px, rayon 16 px, ombre « Carte ». En-tête : icône dans un carré teinté de 40 px, titre en
Lora, sous-titre discret.

### Inputs / Fields

Hauteur 46 px, libellé au-dessus en 12,5 px. Au focus, bordure verte et halo vert tendre de 3 px. Dans la barre
d'outils, les contrôles font 40 px. Sur iOS, le texte saisi passe à 16 px pour éviter le zoom.

### Navigation

Bandeau vert en dégradé sur ordinateur ; barre basse sur mobile, avec une pastille vert tendre de 56 × 30 px derrière
l'icône active. Les onglets de page sont des tuiles de 84 × 64 px sur ordinateur, des pilules de 36 px sur mobile.

### La pastille d'étape (signature)

Carré arrondi à la couleur de l'étape avec un pictogramme au trait de 21 px. Hachurée : prévu, à confirmer. Point
orange en coin : à faire. Au survol ou après un appui long de 380 ms, une infobulle nomme l'étape.

### Noter (signature)

Bouton rond de 62 px en dégradé vert, seule porte vers Gaston. Il déborde de la barre basse sur mobile et se place en
bas à droite sur ordinateur. Sa pastille montre ce qui sera noté.

### La note du carnet

Papier crème, métadonnée en police système (« Dicté · aujourd'hui »), texte en Kalam à l'encre bleue.

### Le Mot de Gaston

Bloc vert tendre bordé, visage de 40 px, deux phrases au plus, une à trois actions en pilules dont la principale en
vert plein. Il se replie sur une ligne au défilement et peut être fermé.

### Le plan sur téléphone (à améliorer)

Aujourd'hui : un plan réduit, une légende repliable, puis les cartes de parcelles dans l'ordre du chemin. Ce qui est
attendu : que le jardinier reconnaisse son potager au premier regard (formes, positions relatives, repères), puis
trouve sa parcelle et ce qui y est à faire en un geste. Mieux vaut un plan simplifié qu'on reconnaît qu'un plan exact
qu'on ne lit pas. La vue complète à l'échelle reste sur ordinateur.

### La fiche sortie par Gaston (à concevoir)

Tutoriel, sachet de semis, recommandations ou « comment faire » demandés à Gaston. Pas encore dessinée : elle
reprendra la grammaire de la fiche commune. Le sachet de semis suit la règle « pas de décor rustique » : ses
informations d'abord, sans imitation de papier kraft.

## Do's and Don'ts

### Do:

- **Do** montrer l'étape d'une culture avec la pastille ou la puce d'étape, jamais avec un style local.
- **Do** passer par les variables de `frontend/src/index.css` ; elles portent le mode sombre.
- **Do** viser le contraste WCAG AA et des cibles tactiles confortables : l'écran se lit dehors.
- **Do** doubler tout survol d'un appui long.
- **Do** garder une seule action principale en vert plein par bloc.

### Don't:

- **Don't** utiliser Kalam pour autre chose que le texte du jardinier.
- **Don't** composer un tableau de bord SaaS froid : grille de chiffres génériques, gris, graphiques sans question.
- **Don't** gamifier : pas de badges de récompense, pas de mascotte envahissante, pas de couleurs criardes.
- **Don't** ajouter de décor rustique : textures bois, illustrations de remplissage.
- **Don't** employer les alias `g-*` dans du code neuf.
- **Don't** remplacer une zone vide par un contenu de remplissage.
