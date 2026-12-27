**ID :** US-390
**Titre :** Vérifier que Gaston se passe de Telegram
**Épic :** ÉPIC 23 — Gaston autonome *(nom à valider)*

**Story :**
En tant que jardinier
Je veux que chaque opération de Telegram ait été essayée avec Gaston dans la PWA
Afin de pouvoir tenir mon potager sans jamais être renvoyé vers Telegram

**Contexte fonctionnel :**
Recette finale de l'épic. Elle rejoue **toutes les lignes** du tableau de parité d'US-380 (G, Q, P, C, F, S, L), lignes C1 et S1 d'US-345 comprises. Les tests à modèle simulé ne suffisent pas pour déclarer l'épic terminé : une partie se joue sur le vrai modèle, avec l'accord du porteur.

Les règles communes R1 à R8 d'US-380 s'appliquent.

**Critères d'acceptance :**
- [ ] CA1 : Chaque ligne du tableau porte un résultat : conforme, écart accepté par le porteur, ou défaut ouvert. Aucune ligne n'est laissée vide
- [ ] CA2 : Pour chaque écriture, le même scénario joué sur Telegram et avec Gaston donne le même enregistrement au carnet et les mêmes stocks
- [ ] CA3 : **Végétatif** : semis ou plantation, puis récolte qui retire les pieds. **Reproducteur semé en pleine terre** : semis initial, première récolte, N-ième récolte, puis fin de vie. **Reproducteur planté** : semis, godet, plantation, récoltes, fin de culture. Les trois parcours sont joués en entier avec Gaston seul
- [ ] CA4 : Les demandes citées par le porteur réussissent : créer une parcelle, déplacer une culture, déplacer un semis de pépinière, créer une pépinière chaude puis une froide, corriger un geste de chaque famille (jardin, soin, pépinière)
- [ ] CA5 : Aucune réponse ni carte de Gaston ne renvoie vers Telegram ou vers une commande à taper, sauf pour lier ou délier Telegram
- [ ] CA6 : Un compte sans Telegram lié peut faire toute la recette
- [ ] CA7 : Aucun geste n'est écrit sans confirmation, aucune correction ne crée de doublon, aucune suppression ne part d'une phrase
- [ ] CA8 : Un essai sur le vrai modèle porte sur des phrases écrites par le porteur ou un proche, non lues avant l'essai. Le volume et le coût sont annoncés, et l'accord écrit est obtenu avant. Le seuil de réussite est fixé par le porteur avant l'essai
- [ ] CA9 : Telegram est rejoué sur les mêmes lignes : aucune régression
- [ ] CA10 : Corpus `doc_app`, aide et guide (deux copies) relus ensemble : plus aucune phrase ne dit qu'une écriture se fait seulement sur Telegram
- [ ] CA type : Le rendu correspond visuellement à l'écran de Gaston de référence (US-357) à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : interaction (compagnon PWA), analyse
- Migration BDD requise : non
- Dépendances : US-380 à US-389 ; US-344, US-345
- Une ligne en échec ouvre un défaut décrit par son effet ; elle n'est jamais corrigée par une règle écrite pour la phrase d'essai
- Modèle / effort conseillé : **Sonnet 5.5, `low`** — déroulé d'une liste, sans développement

**Estimation :** 3 points

**Scénario Gherkin :**
```gherkin
Scénario: Une saison de haricots avec Gaston seul
  Given mon compte n'est pas lié à Telegram
  When je note avec Gaston un semis de 40 haricots en pleine terre
  And une première récolte de 800 g puis une seconde de 500 g
  Then le rendement est de 1,3 kg et les pieds actifs n'ont pas changé
  When je corrige la seconde récolte à 600 g
  Then le rendement est de 1,4 kg et le carnet ne porte que deux récoltes
  When je note la fin de culture
  Then les pieds ne sont plus actifs
  And Gaston ne m'a jamais renvoyé vers Telegram
```

**Labels :** `us`, `compagnon`, `pwa`, `recette`, `parite`
