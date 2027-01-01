**ID :** US-362
**Titre :** Afficher les lots dormants dans le Parcours de la pépinière
**Épic :** ÉPIC 21 — Socle commun des vues

**Story :**
En tant que jardinier
Je veux voir, dans le Parcours de ma pépinière, les lots que j'ai oubliés (des plants encore en godet, sans geste depuis longtemps), et pouvoir les mettre en terre ou les clôturer d'un geste
Afin de ne pas perdre de plants et de retrouver dans le Parcours tous les plants dont Gaston me parle

**Contexte fonctionnel :**
Constat du 06/12/2026 sur le potager de recette : le lot n° 3 (cornichon, 5 godets, semé le 15 avril, aucun geste depuis 196 jours) apparaît dans l'onglet Lots (état « À régler », badge « Sans geste depuis 196 j ») et dans le mot de Gaston (« le cornichon est sans geste depuis 196 jours »). Il est **absent du Parcours** : ni dans une colonne de stade, ni dans « Sans emplacement ». Le jardinier voit 5 pieds en godet dans Lots et une colonne « En godet · 0 » dans le Parcours.

Cause : un lot est dormant quand il a encore des graines ou des godets, aucun geste depuis 60 jours (`SEUIL_DORMANCE_JOURS`) et pas de mise en terre prévue à venir. Le serveur le retire alors des étiquettes du kanban et le range dans `parcours.dormants` (US-240, CA12). Le tiroir qui affichait ces dormants (US-218, CA19, A37) n'a pas été repris par l'onglet `OngletParcours` lors du passage sur le socle (US-356) : la logique existe encore (`resteDormant`, `gestesDormant` dans `frontend/src/lib/parcours.js`), l'écran ne l'affiche pas.

Cette US rétablit l'affichage. **Le dessin de l'emplacement des dormants (tiroir sous le kanban, ligne dédiée, bandeau repliable, présentation mobile) n'est pas arrêté ici : il passe par Claude Design** (voir Notes), pour l'intégrer dans le langage visuel du socle (US-321, US-352) plutôt que de rajouter un bloc.

**Critères d'acceptance :**
- [ ] CA1 : Un lot dormant est visible dans l'onglet Parcours. Avec le potager de recette, le lot n° 3 (cornichon, 5 godets, 196 j sans geste) y apparaît, avec sa culture, son numéro, ses 5 godets, sa date de semis et « Sans geste depuis 196 j ».
- [ ] CA2 : Le nombre de dormants se lit d'un coup d'œil dans le Parcours (« Dormants · 1 »), et vaut zéro sans rien afficher d'inutile quand il n'y en a pas. Il est cohérent avec le compteur `compteurs.dormants` du serveur, le filtre « dormants » de la liste des lots et le mot de Gaston (mêmes lots comptés, règle US-356).
- [ ] CA3 : Les gestes proposés sont ceux de la règle existante (`gestesDormant`, A37) : « Mettre en terre » seulement si le lot a des godets, puis « Clôturer ». Aucune règle n'est recopiée côté écran : le serveur dit qui est dormant et pourquoi (RT7 de l'US-218).
- [ ] CA4 : Le lot dormant n'apparaît jamais comme une étiquette de colonne : il ne fausse ni les totaux « En levée · N », « En godet · N » ni l'urgence des étiquettes ; un lot n'est jamais à la fois dormant et dans une colonne.
- [ ] CA5 : Un lot dormant rattaché à une pépinière se reconnaît (nom de la pépinière dans la ligne du dormant, champ `emplacement_id`) ; un lot sans emplacement se dit « Sans emplacement ». Le filtre par pépinière du Parcours s'applique aux dormants.
- [ ] CA6 : Après « Mettre en terre » ou « Clôturer » sur un dormant, le Parcours se rafraîchit : le lot disparaît des dormants, et le compteur, le mot de Gaston et l'onglet Lots sont à jour.
- [ ] CA7 : Le lot dormant se lit au clavier et au lecteur d'écran (libellé de ce qu'il est et du nombre de jours), sans dépendre de la couleur seule.
- [ ] CA8 : Mobile : les dormants sont atteignables à 375 px sans défilement horizontal du kanban, dans le mode « un stade ou un filtre à la fois » du Parcours (US-356).
- [ ] CA9 : La fiche de `data/connaissance/doc_app/` qui décrit le Parcours et les lots dormants est corrigée dans la même livraison (règle US-099 / CA9), et `pytest tests/test_us099_corpus_fonctionnement.py` reste vert.
- [ ] CA type (UI) : Le rendu correspond à la maquette Claude Design produite pour cette US, à 375 px / 768 px / desktop. **Sans maquette validée, l'US n'est pas démarrée.**

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : consultation (Parcours de la pépinière) et gestes sur un lot (mise en terre, clôture).
- Migration BDD requise : non. Le bloc `parcours.dormants` de `GET /pepiniere/lots` rend déjà, par lot : `lot` (id, numéro, culture, variété, date de semis), `emplacement_id`, `jours_sans_geste`, `dernier_geste`, `reste` (graines, godets, unité), `a_des_godets`. À vérifier au démarrage que ce contenu suffit au dessin retenu.
- **À faire avant tout code : une maquette dans Claude Design.** Questions à lui poser : où placer les dormants (tiroir sous le kanban, 5e colonne « À sauver » grisée, ligne « Dormants » au bas de chaque pépinière, bandeau replié en tête) ; comment les distinguer des étiquettes sans les confondre avec un stade ; quel traitement mobile ; quel lien avec le mot de Gaston (bouton « Voir le lot »). Partir de la version 2 de la maquette de l'ÉPIC 21 (Pépinière · Parcours) et de `docs/EPIC 21 - SOCLE COMMUN DES VUES/maquette`.
- Hors périmètre : changer le seuil de 60 jours, la règle de dormance du serveur, l'onglet Lots (badge déjà en place), et les messages spontanés sur les lots oubliés.
- Dépendances : US-218 (tiroir d'origine), US-240 (bloc `parcours`), US-352 / US-356 (socle et Pépinière en trois onglets), US-358 (Gaston en contexte).

**Estimation :** 3 points

**Scénario Gherkin :**
```gherkin
Given un potager avec un lot de cornichon en godet, semé le 15 avril, sans geste depuis 196 jours
  And aucune mise en terre n'est prévue à venir
When le jardinier ouvre l'onglet Parcours de sa pépinière
Then le lot n° 3 est visible comme dormant, avec 5 godets et « Sans geste depuis 196 j »
  And la colonne « En godet » ne le compte pas
  And le compteur « Dormants » affiche 1
  And « Mettre en terre » et « Clôturer » sont proposés sur ce lot

Given le lot dormant affiché dans le Parcours
When le jardinier clôture le lot
Then il disparaît du Parcours, le compteur des dormants tombe à 0 et le mot de Gaston ne le cite plus
```

**Labels GitHub :** `us`, `sprint-X`, `pepiniere`, `frontend`
