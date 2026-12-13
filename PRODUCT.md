# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Un même jardinier amateur francophone, dans deux postures très différentes. Toute surface sert les deux, chacune selon
son appareil.

**1. Au jardin, sur téléphone (posture « faire »).** Debout, une main occupée ou sale, parfois en plein soleil, quelques
secondes d'attention. Son travail : noter un geste sur le moment (semis, plantation, levée, récolte, perte, observation),
souvent à la voix, et savoir ce qui est à faire aujourd'hui. Il veut une seule action évidente par écran, pas une vue complète.

**2. Chez lui, sur ordinateur (posture « piloter »).** Assis, du temps devant lui, un grand écran. Son travail :
planifier la saison, dessiner et modifier le plan du potager, comparer, faire le bilan. Il attend une vue complète et
dense : plusieurs informations côte à côte, la fiche ouverte à côté de la liste, sans aller-retour entre les écrans.
Le téléphone hors du jardin (canapé, transports) sert à consulter, avec la mise en page mobile.

Publics secondaires confirmés :

- **Le débutant (cible SaaS).** Il ne connaît pas encore le vocabulaire du jardinier ni le calendrier des cultures.
  Chaque nouvel inscrit crée son propre potager et en devient le responsable (rôle Propriétaire) : il doit pouvoir
  démarrer seul, sans accompagnement.
- **Les membres d'un potager partagé.** Invités par le propriétaire avec le rôle Éditeur ou Lecture seule, ils utilisent les
  mêmes écrans selon leurs droits.

## Product Purpose

Assistant Potager permet de **suivre et piloter son potager à la voix, avec un compagnon**. Gaston est un élément
central de l'application, pas une aide à côté : on lui dit ce qu'on a fait, on lui demande où l'on en est et comment
faire.

L'interface est d'abord **le carnet du potager** : en un coup d'œil, le jardinier voit ce qui va et ce qui ne va pas.
Le jardinier dicte ou écrit un geste, qui devient un événement daté et rattaché à une parcelle, un rang ou un lot. Le
carnet répond ensuite à : qu'est-ce qui ne va pas, que faire aujourd'hui, où en est chaque parcelle et chaque culture,
que semer, qu'ai-je en stock, qu'est-il arrivé, comment cette saison se compare aux autres.

Plus le jardinier alimente son carnet, mieux Gaston répond et mieux il cible les actions que le jardinier attend.

Réussir, c'est qu'un geste fait au jardin soit noté sur le moment, et que le jardinier retrouve et exploite ce qu'il a
noté, pour planifier la saison suivante.

## Positioning

**Gaston connaît votre potager.** Le compagnon conseille à partir du carnet du jardinier, de ses cultures et de la météo
de son lieu, et non à partir de généralités de jardinage. Un écran qui pourrait figurer tel quel dans une autre
application de jardinage n'utilise pas cet avantage.

## Operating Context

- Deux portes d'entrée sur les mêmes données : la PWA (mobile et ordinateur) et un bot Telegram, en voix ou en texte.
  Le bot ne relève pas d'impeccable, mais un geste noté sur Telegram doit se retrouver à l'identique dans la PWA.
- Sections de la PWA : Tableau de bord (Vue d'ensemble, Statistiques), Plan (Plan, Rotation), Cultures (Au potager,
  Catalogue), Pépinière (Parcours, Semer, Lots), Stocks (dont Récoltes par saison), Journal, l'écran de Gaston.
  Écrans annexes : connexion, onboarding, paramètres du potager, gestion des membres, Pilotage (administration).
- « Noter » est la seule porte vers Gaston depuis les écrans.
- Rôle de chaque appareil :

  | | Téléphone (< 900 px) | Ordinateur (≥ 900 px) |
  |---|---|---|
  | Priorité | Noter, agir sur ce qui est à faire, consulter | Planifier, dessiner, comparer, faire le bilan |
  | Densité | Une chose à la fois, en tête ce qui demande une action | Vue complète, plusieurs zones de travail visibles ensemble |
  | Fiche et Gaston | Feuille par-dessus l'écran (Gaston en plein écran) | Panneau droit à côté du contenu, sans le masquer |
  | Usages propres | Saisie à la voix, appui long | Édition du plan, modes comparatifs entre saisons, calendriers plus riches, représentation des cultures plus réaliste, exports |

- **Le plan sur téléphone est un problème ouvert.** Un plan de potager entier tient mal sur 375 px : réduit, il devient
  illisible et méconnaissable. Sur téléphone, le plan doit d'abord servir au jardin : se repérer (« je suis devant
  quelle parcelle, quel rang ? »), voir ce qui est à faire là où l'on se trouve, et noter au bon endroit. La vue complète
  et fidèle à l'échelle reste l'affaire de l'ordinateur.
- Le réseau est supposé disponible au jardin : aucun mode hors-ligne n'est attendu.

## Capabilities and Constraints

- Rien n'est écrit dans le carnet sans confirmation du jardinier : Gaston propose (carte « À enregistrer »), le
  jardinier corrige ou confirme.
- Suivi par parcelle, rang et place, et par étape de culture ; pépinière par lot (emplacement × stade) ; stocks par
  variété ; calendrier de culture par climat ; météo du lieu du potager.
- Le jardinier peut consulter le carnet à une autre date que le jour même (règle des temps) ; l'interface signale
  clairement qu'il ne regarde pas aujourd'hui.
- Les textes d'écran de Gaston (Mot de Gaston, phrase d'ouverture, suggestions) se calculent à partir des données, sans
  appel au modèle : le coût LLM est le goulot du produit à l'échelle SaaS.
- **Voulu, pas encore entièrement construit : la fiche à la demande.** Le jardinier demande, Gaston comprend et sort le
  bon document : tutoriel, fiche complète d'une culture, **sachet de semis** (les informations typiques d'un sachet,
  pour le jardinier habitué à semer cette culture), fiche de recommandations, « comment faire ». L'existant sur lequel
  s'appuyer : la fiche commune (onglet Référence), la fiche catalogue, le corpus de connaissance. Une fiche ne contient
  que des informations présentes dans les données ou le corpus.
- Multi-tenant : l'unité est le potager ; un utilisateur peut avoir plusieurs potagers et passer de l'un à l'autre.
- Frontend React (Vite, Tailwind). Breakpoints réservés à la structure de page (bascule mobile / ordinateur à 900 px,
  768 px reste mobile) ; container queries pour tout composant réutilisable.
- Toute modification visuelle se vérifie à 375 px de large au minimum, et sur ordinateur à 1440 px (cadres de la
  maquette : 390 × 844 et 1440 × 900).
- Interface, messages et vocabulaire en français.

### Vocabulaire du domaine

À employer tel quel dans l'interface : **potager**, **parcelle**, **rang**, **place**, **culture**, **variété**,
**geste** (ce que le jardinier fait), **étape** (Semé, Levé, Planté, En godet, En croissance, En fleur, En récolte,
Terminé), **prévu / à confirmer** (étape attendue mais pas encore constatée), **à faire** (aujourd'hui) et **en retard** — jamais « dû » à
l'écran), **rang à libérer**, **lot** et **godet** (pépinière), **stade** (En levée, En godet, Endurcissement, Prêt à
sortir), **fenêtre de semis**, **carnet** et **note** (ce que le jardinier a dicté ou écrit), **Mot de Gaston**,
**fiche** (Suivi, Référence).

## Brand Commitments

- Nom : Assistant Potager. Compagnon : Gaston, qui a un visage.
- Voix : français simple, vocabulaire du jardinier ; l'interface vouvoie. Gaston parle court (deux phrases au plus
  sur un écran) et ne propose que des actions qu'il peut mener.
- Référence validée pour les sept vues, mobile et ordinateur, mode sombre compris :
  `docs/EPIC 21 - SOCLE COMMUN DES VUES/maquette/Socle commun - 7 vues.html`, et ses décisions dans
  `docs/EPIC 21 - SOCLE COMMUN DES VUES/01_ANALYSE.md` (une grammaire commune à toutes les vues, une fiche commune
  pour toute culture).
- Système de design existant : `ds-bundle/` (tokens clair et sombre, composants) et `frontend/src/brand.css`.

## Evidence on Hand

- Données réelles du potager du porteur (environnement de développement) et référentiel de cultures dans `data/`.
- Corpus de connaissance dans `data/connaissance/` (fonctionnement de l'application, agronomie).
- Maquettes : `docs/EPIC 21 - SOCLE COMMUN DES VUES/maquette/`, `maquette front/haute-fidelite/` (Cultures, Plan),
  `maquette front/pilotage/` (administration).
- Vidéos promotionnelles et éléments de marque : `videos/`.
- Aucun témoignage, tarif, chiffre d'audience ni étude de cas : ne pas en inventer.

## Product Principles

1. Noter doit coûter moins d'effort que de remettre à plus tard.
2. Le jardinier garde la main : l'application propose, il confirme.
3. Un conseil s'appuie sur son potager ; quand la donnée manque, on le dit.
4. Chaque écran répond à une question du jardinier et met en tête ce qui demande une action. Une zone sans contenu
   disparaît ; elle n'est jamais remplacée par un contenu de remplissage.
5. Le téléphone va à l'essentiel, l'ordinateur montre tout : même données, même vocabulaire, profondeur différente.
6. La voix et Gaston sont un chemin complet pour suivre et piloter le potager, à égalité avec les écrans.
7. Ce qui ne va pas se voit sans chercher, sur le carnet, avant ce qui va bien.
8. Chaque information notée doit rendre service en retour : le jardinier voit que son carnet améliore les réponses.

## Accessibility & Inclusion

- Lisible dehors : contrastes WCAG AA, grandes zones tactiles, texte lisible en plein soleil, mode sombre sur toutes
  les vues.
- Utilisable d'une main occupée : la saisie à la voix est un chemin principal, pas une option.
- Toute information donnée au survol de la souris a son équivalent au doigt (appui long).
- Le débutant doit comprendre un écran sans connaître le vocabulaire : un terme métier s'explique là où il apparaît.
