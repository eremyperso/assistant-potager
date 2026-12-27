**ID :** US-380
**Titre :** Établir le tableau de parité entre Telegram et Gaston
**Épic :** ÉPIC 23 — Gaston autonome *(nom à valider)*

**Story :**
En tant que jardinier
Je veux que chaque opération possible sur Telegram soit listée, avec ce que Gaston en fait dans la PWA
Afin que rien ne soit oublié quand Gaston devient autonome, et que la recette finale se fasse sur une liste vérifiable

**Contexte fonctionnel :**
Demande du porteur (27/12/2026) : « je veux que toutes les opérations que j'effectue depuis telegram puisse se faire aussi de la même manière avec Gaston dans le PWA ».

Telegram est donc la **référence** de l'épic : mêmes opérations, mêmes questions, mêmes choix, mêmes garde-fous, même résultat au carnet. Ce que Telegram ne fait pas est hors périmètre.

Le tableau ci-dessous est un **point de départ**. Il vient de la documentation, de l'inventaire du 27/11 (`docs/EPIC 20 - COMPAGNON CLIENT DES CAPACITES/ECARTS_GESTES_TELEGRAM_PWA.md`) et d'un relevé du 27/12. Une partie a pu vieillir : chaque ligne est revérifiée dans cette US.

## Règles communes à tout l'épic

| # | Règle |
|---|---|
| R1 | Rien n'est écrit au carnet sans confirmation du jardinier |
| R2 | Une suppression ou une annulation se confirme au bouton, jamais par une phrase |
| R3 | Un contrôle ou une question est écrit une seule fois, et sert Telegram, Gaston et les assistants externes. Le comportement de Telegram ne change pas |
| R4 | Aucune règle écrite sur la formulation d'une phrase : le modèle comprend, le code vérifie les valeurs et les droits |
| R5 | Une valeur non dite est demandée, jamais inventée |
| R6 | Un membre en lecture seule et un potager archivé ne permettent aucune écriture ; Gaston dit pourquoi |
| R7 | Aucun appel payant (compagnon ou juge) sans accord écrit du porteur, volume et coût annoncés |
| R8 | Corpus `doc_app`, aide et guide utilisateur (deux copies) sont mis à jour dans la même livraison |
| R9 | **Aucun passage par Telegram** (porteur, 27/12/2026, définitif) : aucune action ni aucun geste demandé dans la PWA n'y est renvoyé, déposé ou confirmé. Le bot reste utilisable à part |

## Tableau de parité (à revérifier)

**Gestes**

| Ligne | Opération sur Telegram | Gaston aujourd'hui | US |
|---|---|---|---|
| G1 | Récolte, semis, plantation, perte au jardin | Proposés ; questions incomplètes | 381 |
| G2 | Fin de culture | Proposée depuis peu ; à revérifier | 381 |
| G3 | Arrosage, observation | Proposés | 382 |
| G4 | Désherbage, paillage, binage, amendement, taille, tuteurage, traitement, protection, éclaircie | Non proposés | 382 |
| G5 | Mise en godet | Proposée ; questions absentes | 383 |
| G6 | Levée, déplacement d'un lot (entier ou partiel), clôture d'un lot | Non proposés | 383 |
| G7 | Perte de godets, vente de plants (`/vendre` compris) | Non proposées | 383 |
| G8 | Plusieurs gestes dans un message, geste à une date passée | À vérifier | 382 |
| G9 | Note guidée `/note` : observation, maladie ou ravageur, arrosage, paillage | Pas de parcours équivalent | 382 |

**Questions posées avant d'enregistrer**

| Ligne | Question sur Telegram | Gaston aujourd'hui | US |
|---|---|---|---|
| Q1 | Parcelle d'office, au choix, ou « Sans parcelle » | Existe pour récolte, perte et plantation ; à vérifier ailleurs | 381 |
| Q2 | « Aucune trace de X sur Y », avec les bonnes parcelles | Refus sans proposition | 381 |
| Q3 | Variété, si plusieurs sont en place | Absente | 381 |
| Q4 | Nombre de pieds, pour une récolte pesée d'une culture végétative | Absente | 381 |
| Q5 | Culture non dite ; culture inconnue (végétative ou reproductrice ?) | Refus, ou renvoi vers Telegram | 381 |
| Q6 | Parcelle inexistante : « Créer et enregistrer ? » | Refus avec les noms proches | 381 |
| Q7 | Perte : au potager ou en pépinière ? | Absente | 383 |
| Q8 | Lot d'origine, quantité en pépinière, « sur combien de graines ? », semis en pépinière ou en pleine terre | Absentes | 383 |

**Parcelles**

| Ligne | Opération sur Telegram | Gaston aujourd'hui | US |
|---|---|---|---|
| P1 | `/parcelle lister` | À vérifier | 384 |
| P2 | `/parcelle ajouter` et `modifier` | Retirés à Gaston, en attente d'US-344 | 384 |
| P3 | Déclarer une pépinière chaude, froide, sans type, ou retirer ce statut | Idem | 384 |
| P4 | `/parcelle renommer` | Ne s'exécute que dans le bot | 384 |
| P5 | `/parcelle supprimer` | Retiré à Gaston, en attente d'US-344 | 384 |
| P6 | Plusieurs demandes sur les parcelles en une phrase | À vérifier | 384 |

**Corrections**

| Ligne | Opération sur Telegram | Gaston aujourd'hui | US |
|---|---|---|---|
| C1 | Corriger ou annuler ce qui vient d'être noté | Retiré à Gaston, en attente d'US-345 | US-345 |
| C2 | `/corriger` : retrouver tout geste du carnet, puis le corriger | Absent | 385 |
| C3 | `/corriger` : retrouver tout geste du carnet, puis le supprimer | Absent | 385 |
| C4 | `/deplacer` : rattacher les plantations déjà notées d'une culture à une autre parcelle | Absent | 385 |

**Référentiel du potager**

| Ligne | Opération sur Telegram | Gaston aujourd'hui | US |
|---|---|---|---|
| F1 | `/calendrier` : lire, `zone`, `fenetre`, `duree`, `maj` | Lecture à vérifier ; écritures absentes | 386 |
| F2 | `/culture` : `attributs`, `famille`, `delai_retour`, `exposition`, `eau`, `profondeur`, `rusticite` | Idem | 386 |
| F3 | `/association` : `lister`, `saisir` | Idem | 386 |
| F4 | `/bioagresseur` : `lister`, `declarer`, `rattacher`, `orphelins` | Idem | 386 |

**Suivi personnel et potagers**

| Ligne | Opération sur Telegram | Gaston aujourd'hui | US |
|---|---|---|---|
| S1 | `/carnet` : retenir un fait ; `/rappel` : programmer | Absents | US-345 |
| S2 | `/carnet` : lire, objectifs, niveau, effacer ; `/rappels` : lister, annuler | Écran « Mon compagnon » pour le carnet ; le reste à vérifier | 387 |
| S3 | `/profil` : prénom, ton, messages spontanés | À vérifier | 387 |
| S4 | `/gestes` : reprendre, confirmer, reporter ou abandonner la file | La PWA montre la file sans pouvoir confirmer | 391 |
| S5 | `/potager` : changer de potager actif | Écran existant ; par Gaston, à vérifier | 387 |
| S6 | `/rejoindre` : entrer un code d'invitation | Écran existant ; par Gaston, à vérifier | 387 |
| S7 | `/tts`, `/tts_on`, `/tts_off` | Réglage « Voix » de la PWA | 387 |

**Boutons des écrans de la PWA** (déposent aujourd'hui dans une file que seul Telegram confirme)

| Ligne | Bouton | Aujourd'hui | US |
|---|---|---|---|
| B1 | Fiche d'un lot : levée, mise en godet, mise en terre, perte, clôture | Dépôt en file | 391 |
| B2 | Fiche d'une parcelle, « Sol et entretien » : Ajouter | Dépôt en file | 391 |
| B3 | Fiche calendrier : enregistrer le semis ou la plantation | Dépôt en file | 391 |
| B4 | Invitation à activer Telegram après un geste | Affichée si Telegram n'est pas lié | 391 |

**Lectures**

| Ligne | Opération sur Telegram | Gaston aujourd'hui | US |
|---|---|---|---|
| L1 | `/stats`, `/bilan`, `/historique` | À vérifier | 388 |
| L2 | `/plan`, `/lot` | À vérifier | 388 |
| L3 | `/fiche`, `/rotation`, `/confiance`, `/semer` | À vérifier | 388 |
| L4 | `/meteo`, y compris une autre ville | À vérifier | 388 |
| L5 | `/ask`, `/approfondir` | « Approfondir » existe dans la PWA | 388 |
| L6 | `/help`, `/version` | À vérifier | 388 |

**Hors parité**

| Ligne | Commande | Raison |
|---|---|---|
| X1 | `/lier`, `/delier` | Liaison Telegram elle-même : Gaston ouvre l'écran existant du compte |
| X2 | `/start` | Ouverture de la conversation Telegram, sans objet dans la PWA |

**Critères d'acceptance :**
- [ ] CA1 : Chaque commande et sous-commande réellement enregistrée dans le bot a une ligne, ou une raison écrite de ne pas en avoir
- [ ] CA2 : Les 22 types de gestes connus de l'application figurent tous dans le tableau
- [ ] CA3 : Chaque ligne est vérifiée dans l'application à la date de l'US : ce que fait Telegram, ce que fait Gaston, l'écart restant. Aucun « à vérifier » ne subsiste
- [ ] CA4 : Les 14 écarts de l'inventaire du 27/11 sont repris un par un : encore vrai, corrigé, ou changé
- [ ] CA5 : Les questions de Telegram sont relevées avec leurs choix exacts, y compris « Sans parcelle » et les cas sans question
- [ ] CA6 : Chaque ligne restante est rattachée à une US ; une ligne sans US est signalée au porteur, jamais écartée en silence
- [ ] CA7 : Le tableau vérifié est rangé dans le dossier de l'épic sous `docs/` et devient la référence d'US-390. Une ligne ajoutée au bot sans décision de parité est détectée par un contrôle automatique
- [ ] CA8 : Les renvois vers Telegram dans les réponses et les cartes de Gaston sont recensés, chacun avec l'US qui le retire

**Hypothèses à valider par le porteur (aucune n'est une décision) :**

| # | Hypothèse | Effet si elle est refusée |
|---|---|---|
| H1 | **Tranchée par le porteur le 27/12/2026** : US-344 et US-345 font partie de l'épic 23, dont elles sont les fondations | Sans objet |
| H2 | **Tranchée par le porteur le 27/12/2026** : US-344 puis US-345 sont développées sans attendre la fin de G2, sur la branche `epic-23-gaston-autonome`, avec un arrêt pour essai après US-345 (remplace la décision du 17/12) | La suite de l'épic ne démarre qu'après cet essai et l'accord du porteur |
| H3 | Assistants externes : créations et corrections ouvertes, suppressions confirmées au bouton dans la PWA | Change US-389 |
| H4 | Un geste qui a des suites ne se supprime pas : Gaston les montre et refuse. C'est plus strict que Telegram | Change US-385 |
| H5 | L'épic se nomme « ÉPIC 23 — Gaston autonome » | Renommage des fiches |

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : analyse
- Migration BDD requise : non
- Dépendances : aucune
- Hors périmètre, évolution possible : noter une transplantation datée (des pieds changent réellement de parcelle à une date). Telegram ne le fait pas
- Modèle / effort conseillé : **Sonnet 5.5, `low`** — relevé et vérification, pas de changement de comportement

**Estimation :** 3 points

**Scénario Gherkin :**
```gherkin
Scénario: Une commande Telegram a toujours une ligne
  Given le bot propose la commande "/parcelle renommer"
  When je lis le tableau de parité
  Then j'y trouve ce que fait Telegram, ce que fait Gaston et l'US qui livre l'écart

Scénario: Une nouvelle commande n'est pas oubliée
  Given une commande est ajoutée au bot sans ligne dans le tableau
  When les contrôles automatiques passent
  Then ils échouent en nommant la commande
```

**Labels :** `us`, `compagnon`, `pwa`, `telegram`, `parite`
