# Audit de la saison 2026 et plan « Un seul lecteur »

*29/12/2026, code lu à v3.164.5 (5febe07). Source : le [3e passage à la main](SCENARIO_SAISON_2026_resultats_telegram_manuel_passage3_potager33.md),
135 phrases sur Telegram, potager 33. Audit en lecture seule : six sous-agents, une contre-expertise, points décisifs revérifiés
dans le code. Aucun appel payant. Plan approuvé par le porteur le 29/12/2026.*

**Règle qui prime sur tout le reste** : aucun contrôle greffé, aucune réécriture de ce que le modèle a compris, aucune condition
sur les mots. Une autre formulation doit marcher aussi bien.

## 1. En bref

64 ✅, 21 🟠, 50 ❌. Le plus souvent, l'application **ne permet pas au modèle de dire ce qu'il a compris** :

- un comptage de mots choisit qui lit la phrase ;
- l'outil pour noter un geste est vide ;
- le « oui » du jardinier part seul, sans la demande à laquelle il répond ;
- un second modèle relit à l'aveugle, puis du code corrige par mots-clés.

Le témoin : avec le même modèle, créer une parcelle réussit 10 fois sur 10, parce que cet outil porte ses valeurs.

## 2. Le tri

| Famille | Étapes | Nb |
|---|---|--:|
| **A.** Il parle, il ne note pas | 11, 20, 26, 29, 30, 37, 41, 42, 51, 56, 59, 61, 70, 80, 83, 92, 97, 104, 105, 109, 117, 118, 122, 129 | 24 ❌ |
| **B.** « Aucune trace de… », « Aucune action » | 17, 98, 115, 119, 124 | 5 ❌ |
| **C.** Récolte refusée par un stock faux | 33, 90, 112 | 3 ❌ |
| **D.** Compris de travers | 21, 60, 100, 102, 114, 127 | 6 ❌ |
| **E.** Questions et bilan | 130 à 135 | 6 ❌ |
| **F.** Non jouées, par ricochet de 21 et 30 | 34, 55, 76, 77, 78, 93 | 6 ❌ |
| **G.** Mot à ajouter, retirer ou changer | 16, 53, 54, 73, 79, 85, 87, 94, 95, 99, 101, 107, 108, 111, 113 | 15 🟠 |
| **H.** Date ou ordre des mots à déplacer | 25, 27, 28, 43, 46, 50 | 6 🟠 |
| **I.** Verts fragiles : acceptés, donnée fausse ou manquante en base | 35, 38, 47, 62, 65, 72, 74, 89, 96, 110, 123, 126 | 12 ✅ |

## 3. Les huit causes

| | Cause | Preuve |
|---|---|---|
| **C1** | Un mot de geste dans les 4 premiers mots, sinon la phrase prend un autre chemin | `llm/routeur.py:319, 444` ; `app/services/interpreteur_commandes.py:3314` |
| **C2** | L'outil `saisir_geste` n'a aucun argument : le modèle dit « c'est un geste », pas lequel | `app/services/agent/catalogue_outils.py:541` |
| **C3** | Le « oui » part seul au second modèle, la demande reconstituée est ignorée | `app/bot/messages.py:855`. 18 « oui » sur 18, aucun geste écrit |
| **C4** | Le second modèle lit sans contexte (ni parcelles, ni cultures, ni conversation), avec un vocabulaire trop pauvre | `llm/groq_client.py:366`, consigne l. 252-261 |
| **C5** | Le code corrige, complète ou efface la lecture par mots-clés | `app/services/normalisation_gestes.py:119-191` ; `utils/validation.py:152, 202` ; `llm/parseur_deterministe.py` |
| **C6** | Une quantité inconnue devient un nombre de pieds : 1 sachet, 1 graine, 1 pied | `app/services/evenements.py:1542-1559` ; `utils/stock.py:271, 835, 970` |
| **C7** | Un geste vise des mots, pas une culture en place | `app/services/rattachement_culture.py:473` ; `app/services/recalage_calendrier.py:800` |
| **C8** | Les bons calculs existent, mais le bot n'y a pas accès | `app/services/compagnon/orchestrateur.py:101` ; `app/services/capacites/bilan.py` |

**C5, exécuté** : `_infer_culture` rend « ail » pour « p**ail**lage » et « courge » pour « fumier planche courges ».

**Le chemin décide du résultat** (129 étapes jouées)

| Chemin | Total | ✅ | 🟠 | ❌ |
|---|--:|--:|--:|--:|
| Mot de geste en tête, gestes | 47 | 40 | 1 | 6 |
| Mot de geste en tête, questions (132, 133) | 2 | 0 | 0 | 2 |
| Agent, gestes | 66 | 14 | 20 | 32 |
| Agent, étapes 1 à 10 (parcelles et plan) | 10 | 10 | 0 | 0 |
| Agent, bilan (134) | 1 | 0 | 0 | 1 |
| Cascade des questions (130, 131, 135) | 3 | 0 | 0 | 3 |

**La « mémoire » soupçonnée par le porteur est réelle.** Si une question attend une réponse et que le modèle répond encore en
texte, le code le relance. Les étapes 81, 101, 106 et 107 sont passées grâce à la question laissée par l'échec précédent.

## 4. Étape par étape

« Probable » : non prouvé, car la réponse brute du modèle n'est conservée nulle part.

| Étapes | Ce qui s'est passé | Causes |
|---|---|---|
| 11, 129 | Bavardage ; de plus, une observation sans culture est refusée | C1, C2, C5 |
| 20, 26, 29, 30, 37, 41, 61, 70, 83, 92, 104, 117 | « Tu veux que je note ? », « oui », rien | C1, C2, C3 |
| 42, 51, 56, 59 | Promesse sans question (« Je te propose de noter ») : le « oui » n'a plus d'objet | C1, C2 |
| 80, 105, 118, 122 | « Tu veux que je note ? », sans réponse du jardinier | C1, C2 |
| 97 | Deux promesses dans un message : le « oui » est allé au rappel, pas à la note | C1, C2 |
| 109 | Le mot « oïdium » retire l'outil de saisie du catalogue (`agent/projection.py:88`) | C1, C2 |
| 17, 119 | « Planche salades » et « Planche courges » lues comme des cultures ; par le modèle ou par le code, non départagé | C4, C5 |
| 98 | `protection` absent de la consigne (probable) | C4 |
| 115 | Une culture inconnue (basilic) bloque les deux autres | C5 |
| 124 | Lu par le parseur sans modèle : « chou frisé » ne correspond pas à « chou » + « frisé » | C5, C7 |
| 33, 90, 112 | Récolte comparée à 0 ou 1 pied | C6 |
| 21 | Propose de créer une parcelle « Serre chaude » ; le geste demandé en même temps est jeté | C1, C2 |
| 60 | Le don n'existe pas : vente ou plantation | C4 |
| 100 | « Du 2e semis » n'a aucune représentation transmise au modèle | C4, C7 |
| 102 | Seul un geste passé peut s'annuler, pas une phrase en cours | C2 |
| 114 | La consigne dit « variété **ou couleur** » : « des vertes » devient une variété | C4 |
| 127 | Aucune place pour « pas encore levé » ; date perdue | C4 |
| 130, 131 | Aucune recherche faite, réponse « rien d'enregistré » | C8 |
| 132, 133 | Prises pour des gestes, puis « Aucune action » | C1, C8 |
| 134 | Le modèle additionne lui-même une liste tronquée | C8 |
| 135 | La question ne reçoit pas la conversation ; 5 derniers gestes | C8 |
| 34, 55, 93 ; 76, 77, 78 | Ricochet de 21 ; ricochet de 30 | |
| 16, 25, 27, 28, 43, 46, 50, 53, 73, 85, 87, 94, 95, 99, 101, 107, 108, 111, 113 | Réussies en faisant entrer un mot de geste dans les 4 premiers, ou par relance (101, 107) | C1, C2 |
| 54, 79 | « Aussi » et « acheté » mal lus sans contexte (probable) | C4 |
| 35 | Variété « racines » (nom de la planche) ; 0,5 graine | C4, C6 |
| 38 | « Pomme de terre », absent du texte, effacé (probable) | C5 |
| 47, 74, 110, 123 | Mètres ou sachets comptés en pieds ; en 110, la fin de culture est perdue | C6 |
| 62, 72 | Tomate sans parcelle ni lien ; en 62, paillage en double | C5, C7 |
| 65 | Le menu ignore les récoltes | C7 |
| 89, 96 | Betteraves oubliées (probable) ; 08/08 lu 26/08 | modèle |
| 126 | Date non rendue, remplacée en silence par aujourd'hui | C4, C5 |

**Le scénario est cohérent sur les salades** : les 7 récoltées à l'étape 65 sont 1 batavia et 6 feuilles de chêne. Il en reste alors
4, perdues à l'étape 70. Tout noter en feuille de chêne fausse 70, 75 et 130.

## 5. Le moteur de la PWA ne suffit pas tel quel

Il a la bonne forme : outils typés, registre partagé avec le connecteur MCP, fil commun, proposer puis confirmer. Mais :

- `capacites/ecritures.py:378` refabrique une phrase à partir du geste structuré, et `gestes_conversation.controler` la relit avec les
  mots-clés de C5 ;
- `proposer_geste` ouvre 8 types sur 22, un geste à la fois, et une nouvelle carte remplace la précédente ;
- environ 25 endroits lisent la phrase ou remplacent le texte du modèle ;
- la mise en godet est toujours refusée à l'écriture : l'outil remplit `quantite`, `evenements.py:2341` exige `nb_plants_godets`.

Avec un modèle parfait, il plafonne à 61 % du premier coup et 73 % au total (`rapports_evaluation/saison_20261227_184122_simule`).

## 6. L'architecture cible

```
Aujourd'hui  phrase → 17 filtres de mots → modèle 1 (outil vide) → modèle 2 (aveugle) → corrections par mots → refus ou écriture
Cible        phrase + état du potager → UN modèle → opérations typées → vérification des FAITS → carte → « oui » → écriture
```

1. **Un seul lecteur.** Celui qui converse produit aussi les opérations. Seuls les `/commandes` et les boutons passent à côté.
2. **Un lecteur informé** : date, parcelles, cultures en place avec leur identifiant, lots, derniers actes, opération en préparation.
   Mesuré sur deux potagers : 1 400 à 3 400 caractères.
3. **Un contrat aussi large que le jardin** : une liste d'opérations par phrase, quantité et unité telles que dites, « inconnu » permis.
4. **Le code vérifie des faits, jamais des mots.** La phrase n'est transmise à aucune fonction de contrôle. En cas de désaccord, le fait
   revient au modèle, qui corrige ou demande avec ses mots.
5. **Chaque opération a son sort** : prête, à préciser, impossible. Aucune n'en bloque une autre, aucune ne disparaît.
6. **Une seule opération en préparation, en base.** « Oui », « plutôt 3 », « non rien » agissent sur elle.
7. **La carte montre tout ce qui sera écrit.**

**Contre le retour des rustines** : un test d'architecture vérifie que le moteur et les opérations n'importent ni `re`, ni le routeur,
ni la normalisation par mots-clés. Les consignes et les descriptions d'outils ne reprennent aucune phrase du scénario.

## 7. Le plan

ÉPIC 24 — Un seul lecteur *(nom à valider)*. Une US = une session.

| Étape | US | Porte de sortie | Points | Modèle / effort |
|---|---|---|--:|---|
| 0. Filet | [392](../../backlog/US-392_filet-recette-saison.md) | `--verifier` vert, 0 appel | 5 | Sonnet 5.6, medium |
| 1. Preuve | [393](../../backlog/US-393_preuve-lecture-modele-informe.md) | Absorbée par l'US-394 le 30/12 | — | — |
| 2. Contrat | [394](../../backlog/US-394_contrat-operations-typees.md) | Essai de lecture sur la fiche définitive, **ARRÊT** pour GO écrit, puis `--simule` de 73 % à 100 % | 8 | Sonnet 5.6, high |
| 3. Tranche Telegram | [395](../../backlog/US-395_moteur-court-operation-preparation.md) | Tests à modèle factice | 8 | Sonnet 5.6, high |
| | [396](../../backlog/US-396_telegram-texte-voix-un-lecteur.md) | **ARRÊT : le porteur rejoue 11 à 41 avec ses mots, puis d'autres** | 8 | Sonnet 5.6, medium |
| 4. Potager juste | [397](../../backlog/US-397_quantite-inconnue-noter-signaler.md) | 33, 47, 66, 74, 90, 110, 112, 123 | 8 | Sonnet 5.6, high |
| | [398](../../backlog/US-398_gestes-lies-culture-en-place.md) | 46, 62, 65, 72, 100, 113, 131 | 8 | Sonnet 5.6, high |
| 5. Questions | [399](../../backlog/US-399_questions-calculs-tout-faits.md) | 130 à 135 | 5 | Sonnet 5.6, medium |
| 6. Recette | [400](../../backlog/US-400_recette-saison-complete.md) | ≥ 130 ✅ sur 135 | 3 | Sonnet 5.6, low |
| 7. PWA et retrait | [401](../../backlog/US-401_pwa-meme-moteur-que-telegram.md) | **ARRÊT** : essai à l'écran par le porteur | 5 | Sonnet 5.6, medium |
| | [391](../../backlog/US-391_boutons-ecrans-carte-gaston.md) (épic 23, avancée ici le 01/01) | Aucun bouton de la PWA ne passe par Telegram | 5 | Sonnet 5.6, medium |
| | [403](../../backlog/US-403_retirer-ancien-moteur-gaston.md) (séparée de la 401 le 01/01) | Suite de tests, recette rejouée | 5 | Sonnet 5.6, high |

Environ 58 points, ordre de grandeur. Ni Opus ni Fable requis. L'essai de l'US-394 teste, pour un coût faible, que le modèle lit bien
une fois informé et outillé.

**Deux exigences du porteur (30/12), à reprendre comme critères d'acceptance à la rédaction :**

- **US-395** : le moteur ne contient rien de propre à Telegram ; un test automatique le vérifie.
- **US-401** : les mêmes phrases donnent la même fiche dans la PWA et sur Telegram.

## 8. Décisions

**Prises par le porteur le 29/12** : écart avec le stock, on **note et on signale** ; essai avec **Small 4 et un Mistral plus fort**.

**Remplacées par l'approbation du plan**

| Avant | Maintenant |
|---|---|
| Telegram est la référence (US-380 R3, US-381 CA11, US-390) | La **fiche de recette** est la référence |
| US-345, 346, 347, 381, 382, 383, 388 | Absorbées par l'épic 24 |
| Refus : semis sans nombre (US-342), récolte au-delà du stock (INC-009), observation sans culture (US-011) | On note |
| Planter sans variété laisse les godets au lot (07/10) | Lot unique possible : lié ; sinon demandé |

Inchangé : rien n'est écrit sans accord, nombre obligatoire en pépinière, ni dose ni produit, « à repiquer » = pépinière seulement.

## 9. Ce que l'on ne sait pas

- **Le gain réel.** Aucun modèle n'a encore été essayé avec le contexte et l'outil complets. Les étapes 16, 28, 42, 53, 54, 56, 59, 79,
  97, 102, 117 et 119 dépendront du modèle seul. Si aucun des deux ne passe l'étape 1, on compare d'autres fournisseurs : on n'ajoute
  pas de règle.
- **Les chiffres dans les réponses.** Le 25/12, sans le contrôle du code, 25 passages fautifs sur 330, contre 2 avec. Le plan retire ce
  contrôle et fait calculer les totaux par l'application. On mesure à l'étape 5 ; s'il reste des fautes, le porteur décide.
- **Le risque sur les écrans.** 24 modules lisent le stock ou l'occupation : l'étape 4 est la plus délicate.
