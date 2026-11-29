# Storyboard — promo 1 min 30 (v1, 29/11/2026, à valider)

**94,0 s**, 1080 × 1920, 30 im/s. Les voix donnent le tempo : chaque repère est **un mot** de la
transcription locale (`03_voix/transcripts/*.json`), en temps absolu du film. Le porteur accepte de
dépasser 90 s pour garder un rythme qui respire (29/11).

Grammaire visuelle reprise de Clino et de Project 15 (`00_brief/REFERENCES_STYLE.md`) :

- **Le téléphone est un personnage** : il entre en pivotant depuis un bord, se penche en perspective
  (rotation Y ±18°, X 8°), se redresse face caméra pour l'action, repart en pivotant. Ombre portée douce,
  **disque clair** derrière lui (Project 15).
- **L'interface sort de l'écran** : une carte, une bulle, une notification quitte le téléphone,
  grandit au premier plan (×1,4 à ×1,8), puis rentre ou devient le plan suivant (Clino 26 s).
- **Écrans en perspective qui flottent** quand il y en a plusieurs (ordinateur + téléphone, éventail).
- **Typographie cinétique** en haut du cadre, mot par mot ; **le mot-clé dans une pilule verte**
  (#4A7C22, texte blanc) qui s'étire en place (Clino « patient care »).
- **Enchaînements par formes** : le médaillon de Gaston (cercle) qui grandit et devient la scène
  suivante ; une pilule qui s'étire ; un élément qui reste immobile pendant que tout change autour.
  Coupes franches rares (alerte, final).
- **Listes inclinées qui défilent** (lots, journal) ; **gros chiffre qui compte**.
- Fond clair #F5F7F1, aplats verts de la marque, ivoire #F3EEE2 pour le final ; pas de violet, pas de
  lueurs, pas de particules.

Zones sûres : texte-clé entre y = 200 et y = 1500, rien d'essentiel à droite de x = 940. Sous-titres
incrustés (Inter 700, 54 px, bas à y = 1500), jamais sur un mot-clé à l'écran.

Plateformes : `PWA-mobile`, `PWA-desktop`, `Telegram`, `Client-LLM`, `Motion`.

## Voix posées

| Voix | Départ | Fin | | Voix | Départ | Fin |
|---|---|---|---|---|---|---|
| 00 narrateur | 0,40 | 11,04 | | 05b Camille | 51,50 | 54,38 |
| 01 narrateur | 11,60 | 19,04 | | 05c Gaston (voix du bot) | 54,70 | 55,58 |
| 02a Camille | 19,80 | 22,28 | | 06 narrateur | 56,40 | 64,72 |
| 02b Gaston | 22,50 | 24,34 | | 07 narrateur | 65,60 | 70,40 |
| 02c narrateur | 24,80 | 30,00 | | 08 narrateur | 71,20 | 75,36 |
| 03 narrateur | 30,80 | 38,56 | | 09 narrateur | 76,00 | 81,28 |
| 04 narrateur | 39,60 | 46,80 | | 10 narrateur | 82,00 | 91,12 |
| 05a narrateur | 47,40 | 51,24 | | | | |

81,9 s de parole ; carte finale tenue jusqu'à 94,0.

## Plans

### S00 — Accroche (0,0 → 11,4)

| Plan | Temps | Plateforme | Image | Mouvement, repères |
|---|---|---|---|---|
| S00_P01 | 0,0-0,6 | Motion | aplat vert → un point → le médaillon de Gaston se dessine, puis se divise en deux | ouverture par forme (Clino 0-3 s) |
| S00_P02 | 0,6-6,9 | PWA-mobile (×2) | **écran partagé**. En haut, « une appli de potager » générique, grise : formulaire « Culture / Variété / Date / Quantité / Parcelle », le curseur remplit case par case. En bas, le téléphone des Bons gestes, micro ouvert. Titre : « Les autres te **demandent**. » | « applis » 0,56 le formulaire glisse en place ; « cases » 3,36 les champs se multiplient ; « menus » 4,40 trois menus déroulants s'ouvrent en cascade ; « main » 6,48 la moitié haute se fige et pâlit, puis sort par le haut |
| S00_P03 | 6,9-11,4 | PWA-mobile | le téléphone du bas monte au centre et **pivote face caméra** ; la phrase dictée « J'ai semé 12 godets de tomates » s'écrit, puis **sort de l'écran** en carte « Semis · Tomate · 12 godets » | « Les bons gestes » 7,60 logotype en haut ; « l'inverse » 8,88 la carte sort ; titre « Lui, il t'**écoute**. » avec « écoute » en pilule à 10,32 |

### S01 — Première connexion (11,4 → 19,6)

| Plan | Temps | Plateforme | Image | Mouvement, repères |
|---|---|---|---|---|
| S01_P01 | 11,4-19,6 | PWA-mobile | le didacticiel « Premier potager » (vraie mise en page de `Onboarding.jsx`), téléphone penché à 12° sur un disque clair | « première connexion » 12,08 le téléphone entre en pivotant depuis la droite ; « quatre étapes » 13,92 **quatre pilules** (Votre potager · Première parcelle · Cultures · C'est prêt) se rangent en arc autour du téléphone ; « Son nom » 16,08 « Le potager des Tilleuls » s'écrit ; « première parcelle » 16,88 la carte « Pleine terre · 4,8 m² » sort de l'écran ; « cultures » 18,16 trois puces (radis, tomate, courgette) volent vers l'écran ; 19,0 « C'est prêt ✓ ». Titre : « Premier **potager** » |

### S02 — Parcelles et plan (19,6 → 30,6)

| Plan | Temps | Plateforme | Image | Mouvement, repères |
|---|---|---|---|---|
| S02_P01 | 19,6-24,6 | PWA-mobile | panneau de Gaston ; la phrase de Camille s'écrit dans la saisie, puis part en bulle | 19,8-22,3 la phrase suit la voix ; « préparé » 22,82 la carte « Créer une planche · 4 × 1,20 m · 4,8 m² » **sort de l'écran** et grandit ; « Tu confirmes » 23,46 appui sur **Confirmer** (0,94 → 1), la carte se replie en tuile |
| S02_P02 | 24,6-30,6 | PWA-desktop | la tuile reste en place pendant que le téléphone pivote et sort ; la caméra recule : **écran d'ordinateur en perspective** (Clino 11-16 s), l'éditeur du plan ; le téléphone revient se poser devant, à droite (deux écrans qui flottent) | « ordinateur » 25,84 l'écran apparaît ; « chaque parcelle » 27,44 les parcelles « à placer » tombent une à une sur la carte (Planche 1, 2, 3, Carré d'aromates, Pépinière) ; « plan » 28,80 la flèche du nord et l'emprise se tracent. Titre : « Ton **plan** » |

### S03 — Semis, godets, plantation (30,6 → 39,4)

| Plan | Temps | Plateforme | Image | Mouvement, repères |
|---|---|---|---|---|
| S03_P01 | 30,6-34,3 | PWA-mobile | Pépinière, onglet Parcours ; quatre pilules au-dessus du téléphone | une pilule par mot, la colonne correspondante s'allume : « Semis » 30,88 ; « godets » 31,68 ; « repiquage » 32,40 ; « mise en terre » 33,36 |
| S03_P02 | 34,3-36,4 | PWA-mobile | **liste inclinée qui défile** (Clino 19-23 s) : cartes de lots « Tomate Cœur de bœuf · 12 godets · J+3 sur 7 », « Basilic · à repiquer », « Courgette · en terre » | « pépinière » 34,40 la liste entre en biais ; « lot par lot » 35,44 une carte s'arrête et grandit |
| S03_P03 | 36,4-39,4 | PWA-mobile | téléphone face caméra : le **Mot de Gaston** « 2 lots à régler » sort de l'écran ; puis la carte du lot de tomates **vole vers une mini-carte du plan** et se pose sur la Planche 3 | « compagnon » 36,52 le Mot de Gaston sort ; « quoi faire » 37,40 ; « et quand » 37,96 la carte part vers le plan. Titre : « Du **godet** au potager » |

### S04 — Suivi et notes (39,4 → 47,2)

| Plan | Temps | Plateforme | Image | Mouvement, repères |
|---|---|---|---|---|
| S04_P01 | 39,4-42,4 | PWA-mobile | plan vu du dessus (vue mobile) ; la caméra glisse en perspective sur les parcelles | « d'étape en étape » 40,72-41,28 les tuiles changent d'étape (semé → levé → en récolte, couleurs du langage visuel de l'app) ; « plan » 41,84 |
| S04_P02 | 42,4-47,2 | PWA-mobile | saisie « Note : feuilles jaunes sur les courgettes » ; la note devient une **fiche manuscrite** (Kalam) qui sort de l'écran | « Dis-la » 43,44 la phrase s'écrit ; « rangée » 44,56 la fiche rejoint une pile datée (« mai 2025 », « juillet 2025 »…) ; « retrouvée » 45,44 la pile s'ouvre en éventail, une fiche de l'an dernier remonte ; « saison suivante » 46,08. Titre : « Il se **souvient** » |

### S05 — Au potager (47,2 → 56,2)

| Plan | Temps | Plateforme | Image | Mouvement, repères |
|---|---|---|---|---|
| S05_P01 | 47,2-50,9 | Telegram | téléphone verrouillé qui entre en pivotant (sorti de la poche, Project 15), puis Telegram s'ouvre : bot « Les bons gestes », avatar en bulle (**pas Gaston**) | « mains dans la terre » 48,52 le téléphone se redresse ; « message vocal » 49,96 le bouton micro grossit. Titre : « Dicte, il **note** » |
| S05_P02 | 50,9-56,2 | Telegram | bulle vocale de Camille ; transcription ; **récap qui sort de l'écran** (Arrosage · Planche 3 ; Récolte · radis 1 kg · Planche 1) ; Confirmer ; réponse vocale du bot | 51,5-54,4 l'onde se remplit avec la voix ; « un kilo de radis » 53,34 le récap sort ; 54,5 appui Confirmer ; « noté » 55,02 la bulle vocale du bot (voix de Gaston, celle de l'app) |

### S06 — Le soir, le bilan (56,2 → 65,4)

| Plan | Temps | Plateforme | Image | Mouvement, repères |
|---|---|---|---|---|
| S06_P01 | 56,2-61,6 | PWA-mobile | lumière du soir (fond qui se réchauffe) ; panneau de Gaston : « Qu'est-ce que j'ai fait aujourd'hui ? » | « soir » 56,64 le fond vire au chaud ; « point » 57,84 la réponse s'écrit ; « ce que tu as fait » 58,96 trois cartes de gestes sortent (Arrosage ×2, Récolte) ; « récolté » 60,80 **gros chiffre « 4 kg » qui compte** de 0 à 4, « de radis depuis avril » (Clino 31 s) |
| S06_P02 | 61,6-65,4 | PWA-mobile | **coupe** : téléphone verrouillé, 18:40 ; la **notification de gel sort de l'écran** et grandit (Clino 26-31 s) : « ❄️ 2 °C annoncés jeudi à l'aube. Sur Planche 2, 8 plants de courgette risquent d'y passer sans protection. » | « gèle jeudi » 62,00 la notification sort ; teinte froide 12 % ; « prévient » 63,92 appui du doigt ; « avant » 64,40 la teinte s'efface |

### S07 — Rapports depuis ton assistant IA (65,4 → 71,0)

| Plan | Temps | Plateforme | Image | Mouvement, repères |
|---|---|---|---|---|
| S07_P01 | 65,4-71,0 | Client-LLM | une application d'assistant IA sur téléphone (reconstitution neutre, logos des assistants seulement, jamais nommés) | « assistant IA » 66,16 l'appli entre en pivotant ; la demande « Bilan de ma semaine » s'écrit ; « connecte-le » 67,28 pastille « Les bons gestes · connecteur » ; « potager » 68,16 les puces du rapport se construisent (6 gestes · 4 kg de radis · 8 courgettes plantées · tomates après le 15 mai · gel jeudi) ; « rapports » 69,60 le rapport **sort de l'écran** en document. Titre : « Ton assistant IA, **connecté** » |

### S08 — De partout (71,0 → 75,8)

| Plan | Temps | Plateforme | Image | Mouvement, repères |
|---|---|---|---|---|
| S08_P01 | 71,0-75,8 | PWA-mobile, PWA-desktop, Telegram, Client-LLM | **éventail d'écrans** (Project 15, fin) : téléphone, ordinateur, Telegram, assistant IA ; la même ligne « Récolte · radis 1 kg » surlignée partout | un écran par mot : « téléphone » 71,60 ; « ordinateur » 72,48 ; « Telegram » 73,28 ; l'assistant 73,9 ; « partout » 74,96 l'éventail se referme en arc. Titre : « **Partout** avec toi » |

### S09 — À plusieurs (75,8 → 81,8)

| Plan | Temps | Plateforme | Image | Mouvement, repères |
|---|---|---|---|---|
| S09_P01 | 75,8-81,8 | PWA-mobile | écran « Inviter » : la carte du code d'invitation sort ; puis trois avatars en bulles (C, H, N) se rangent autour d'un cercle (Clino 6-11 s) ; le Journal avec les gestes des trois | « plusieurs » 76,32 la carte du code sort ; « encore mieux » 77,12 les avatars arrivent ; « Chacun son rôle » 77,92 les pilules **Propriétaire · Éditeur · Lecteur** s'accrochent aux avatars ; « un seul carnet » 79,12 le Journal remonte, lignes de Camille, Hugo et Nadia ; « famille » 80,80 |

### S10 — Accroche finale (81,8 → 94,0)

| Plan | Temps | Plateforme | Image | Mouvement, repères |
|---|---|---|---|---|
| S10_P01 | 81,8-84,6 | Motion | le médaillon de Gaston grandit et **envahit l'écran** (Clino 55 s), fond ivoire | « Les bons gestes » 82,48 le logotype se dévoile de gauche à droite |
| S10_P02 | 84,6-94,0 | Motion | logotype ; phrase mot par mot ; Gaston (dessin de l'app) apparaît et salue ; pilule-bouton « Les bons gestes » (sans adresse) | « Désormais » 83,76 ; « tu ne jardines plus seul » 84,88-86,24, **« seul »** en pilule ; « Cultive autrement » 87,12 ; « chaque saison un peu mieux » 89,12-90,72 ; tenu jusqu'à 94,0 |

## Contrôles

- **Part des écrans de l'app** : plans `Motion` = 0,6 + 12,2 = 12,8 s sur 94 s → **86 % d'écrans** (cible ≥ 70 %).
- Telegram : le bot reste « Les bons gestes » en bulle ; la réponse vocale a la voix de l'app.
- Assistants IA : logos seulement, jamais nommés (H4 à confirmer).
- Données : `06_jeu_de_donnees/JEU_DE_DONNEES.md`.

## À vérifier

- [?] **03 (narrateur)** : la transcription entend « Sumice. Goods. … low par low. And. compagnon » pour
  « Semis, godets, … lot par lot, et ton compagnon » : l'accent américain de Rob sur ces mots est
  peut-être trop fort. À écouter ; reprise possible avec `phoneme_hints` (semis, godets, lot).
- [?] La transcription entend aussi « Créer » (02a), « Arrosez … récoltez » (05b) : sans doute des
  homophones, à confirmer à l'écoute.
- [?] S01 : vraie mise en page du didacticiel à reprendre dans `Onboarding.jsx` (planches).
