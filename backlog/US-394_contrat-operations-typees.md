**ID :** US-394
**Titre :** Noter tout ce que dit le jardinier par une liste d'opérations vérifiées sur des faits
**Épic :** ÉPIC 24 — Un seul lecteur *(nom à valider)*

**Story :**
En tant que jardinier
Je veux que tout ce que je dis dans une phrase soit repris, geste par geste
Afin que rien ne soit oublié, déformé, inventé ou refusé à cause d'un mot

**Contexte fonctionnel :**
Aujourd'hui, l'outil du nouveau moteur n'ouvre que 8 types de gestes sur 22, un à la fois, puis refabrique une phrase que du code relit par mots-clés. L'essai du 30/12/2026 montre qu'une fiche complète est bien remplie par Large 4 : 90 % de justes sur la saison, 82 % sur des phrases nouvelles (notation de l'US-392), aucun geste perdu. Cette fiche sert de point de départ.

Les erreurs qui restent désignent ce que le contrat doit mieux permettre de dire :

| Ce qui a été mal rempli | Étapes | Critère |
|---|---|---|
| Planche jamais dite, mais inventée | 18 | CA3 |
| Poids ou nombre de pieds écrits seulement dans la note | 91 ; 74, 76, 77, 90, 96, 110, 112 | CA4 |
| Plants en place retirés au lieu des godets | 56, 59 | CA5 |
| Arrachage de fin de culture noté en perte ; un semis sur deux oublié | 109, 104 | CA6 |
| Une seule variété retenue quand rien n'est précisé | 65 | CA3 |

**Critères d'acceptance :**

*Ce que l'on peut dire*
- [x] CA1 : Une seule demande porte une liste d'opérations : les 22 gestes, créer ou modifier une parcelle ou une pépinière, corriger ou annuler un geste noté, retenir une note de carnet, programmer un rappel
- [x] CA2 : Chaque opération porte ses valeurs : culture en place, lot ou parcelle visés, variété, quantité et unité telles que dites, date, origine (acheté, godets), note
- [x] CA3 : Chaque parcelle, variété, quantité et date est donnée comme **dite**, **déduite** ou **inconnue**. Une valeur déduite est marquée sur la proposition ; une valeur inconnue reste inconnue
- [x] CA4 : Une récolte peut porter un poids **et** un nombre de pieds, transmis tels que dits. À l'écriture, la règle de l'US-402 (CA7) s'applique : pour une culture dont la récolte arrache le pied, seul le nombre est noté. La note complète ces valeurs, elle ne les remplace jamais
- [x] CA5 : Une perte dit si elle touche des plants en place ou des godets. Si les deux existent et que rien ne les départage, l'opération est « à préciser »
- [x] CA6 : Une fin de culture peut viser une ou plusieurs cultures en place, dont deux semis de la même culture. Elle se distingue d'une perte : la perte retire des pieds, la fin de culture clôt ce qui reste
- [x] CA7 : Un don se note comme une sortie de plants, avec son motif et son destinataire ; il n'est pas compté comme une vente

*Ce que le code vérifie*
- [x] CA8 : Chaque opération a son propre sort : **prête**, **à préciser** (avec les choix réels du potager) ou **impossible** (avec le fait qui l'empêche). Aucune n'en bloque une autre, aucune ne disparaît sans être dite
- [x] CA9 : Les contrôles portent sur les valeurs et sur l'état du potager : existence, dates, lots, droits. **Aucun ne reçoit la phrase du jardinier**, gardée seulement comme trace. Un contrôle automatique vérifie que ce module ne lit aucun texte par mots-clés ni expression régulière
- [x] CA10 : Aucune valeur transmise n'est remplacée, complétée ou effacée par le code, hormis le poids de l'US-402 (CA4), que la proposition n'annonce alors pas
- [x] CA11 : Une récolte qui dépasse le stock, ou dont le stock est inconnu, est **prête** et accompagnée d'un signalement. Elle n'est pas refusée

*Ce qui est écrit*
- [x] CA12 : Rien n'est écrit sans l'accord du jardinier. Une annulation ou une suppression se confirme au bouton
- [x] CA13 : Chaque opération est notée une seule fois. Si l'une échoue, les autres sont notées, et une reprise ne crée pas de doublon
- [x] CA14 : Une mise en godet confirmée est réellement écrite ; des plants pris dans un lot désigné en sortent

*Preuve de lecture : avant toute écriture dans Gaston*
- [x] CA15 : La fiche définitive (CA1 à CA7) est d'abord essayée seule, avec le banc existant : rien n'est écrit au carnet. Large 4 en réflexion basse, demandée explicitement, joue **deux fois** les 135 messages et **une fois** un jeu de reformulations jamais utilisé (US-392, CA8)
- [x] CA16 : Ni la fiche ni la consigne ne sont retouchées entre les passages. Elles ne reprennent aucune phrase du scénario ni des reformulations, et aucune règle ne corrige la réponse du modèle
- [x] CA17 : `--dry-run` annonce d'abord le volume et le coût. Aucun appel payant sans un nouvel accord écrit du porteur
- [x] CA18 : Le rapport porte son commit, garde les réponses brutes, donne le coût, le temps de réponse et les étapes instables d'un passage à l'autre. Il sépare les erreurs : **donnée inventée**, **donnée perdue ou mal rangée**, **mauvais geste**, **question inutile**
- [x] CA19 : **ARRÊT** : le porteur conclut par écrit avant la suite. Seuils du **GO**, validés par le porteur le 30/12/2026 : 90 % de justes sur la saison à chaque passage, 85 % sur les reformulations nouvelles, aucun geste perdu. En dessous, on s'arrête, sans ajouter de règle

*Preuve d'écriture : après le GO*
- [x] CA20 : Le rejeu simulé (`--simule`, 0 appel) passe de 73 % à 100 %. Une étape encore bloquée par le calcul du stock est nommée dans le rapport, pas écartée en silence

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement
- Migration BDD requise : oui (nature des propositions, sort de chaque opération, don, poids et pieds si nécessaire ; numéro à fixer au développement)
- Dépendances : US-392
- **Déroulé** : 1. la fiche (CA1 à CA7) ; 2. l'essai (CA15 à CA18) ; 3. arrêt et GO écrit (CA19) ; 4. les contrôles et l'écriture (CA8 à CA14, CA20). L'étape 4 peut occuper une session à part
- Absorbe l'US-393 (décision du porteur, 30/12) : un seul essai payant, sur la fiche définitive
- Résultats de référence du 30/12, fiche précédente, Large 4 en réflexion basse, un seul passage, renotés selon l'US-392 (CA7) : 90 % (114 sur 127) sur la saison, 93 % (111 sur 119) sans les 8 étapes à trancher ; 82 % (40 sur 49) sur des phrases nouvelles. Avant renotation : 95 % et 86 %
- Volume de l'essai, d'après `--dry-run` : saison, deux passages, 275 appels au plus, environ 1,76 $ ; reformulations, un passage calculé sur 49 phrases, 50 appels au plus, environ 0,32 $ ; soit 2,08 $ en tout. À reconfirmer quand les phrases nouvelles seront prêtes
- Les seuils de 90 % et 85 % ont été fixés avant l'essai : ils ne changent plus au vu du résultat
- Recouvre la partie écriture des US-345, US-382 et US-383 : leur sort est à confirmer par le porteur
- Modèle de lecture retenu : Mistral Large 4, réflexion basse, demandée explicitement
- Les descriptions de la fiche ne citent aucune phrase du scénario ni des reformulations ; les étapes du tableau servent à comprendre, pas à écrire une règle
- **Végétatif** : une récolte retire du stock le nombre de pieds dit. **Reproducteur, semé en place ou planté** : chaque récolte s'ajoute au rendement et les pieds restent, jusqu'à une perte ou une fin de culture
- **Don** (porteur, 31/12) : sort du stock comme une vente ; l'historique dit « Don », jamais « Vente », sans symbole d'argent
- Hors périmètre : le calcul du stock lui-même, le branchement sur Telegram et sur la PWA, les questions et les bilans. Aucune US n'est encore rédigée pour ces suites
- Les anciens chemins restent intacts
- Modèle / effort conseillé : **Sonnet 5.6, `high`**

**Estimation :** 8 points

**Scénario Gherkin :**
```gherkin
Scenario: chaque opération a son propre sort
  Given des aubergines sont en place et aucun fenouil n'a jamais été noté
  When la demande contient la fin des aubergines et celle du fenouil
  Then la fin des aubergines est prête à confirmer
  And le fenouil revient « à préciser », avec le fait qu'il est inconnu du carnet

Scenario: une parcelle non dite n'est pas inventée
  Given le potager compte plusieurs planches
  When la demande contient un semis dont la parcelle est inconnue
  Then l'opération est « à préciser », avec les planches réelles du potager
  And aucune planche n'est choisie à la place du jardinier

Scenario: rien n'est construit sans la preuve de lecture
  Given la fiche définitive a été essayée sur la saison et sur des phrases nouvelles
  When un passage est sous le seuil validé par le porteur
  Then le développement s'arrête et le rapport nomme les erreurs
  And aucune règle n'est ajoutée pour les corriger

Scenario: récoltes successives d'une culture reproductrice
  Given des haricots semés en pleine terre ont déjà été récoltés une fois
  When une nouvelle récolte de 2 kg est confirmée
  Then le rendement de la saison augmente de 2 kg
  And le nombre de pieds en place ne change pas
```

**Labels :** `us`, `compagnon`, `enregistrement`
