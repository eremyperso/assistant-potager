**ID :** US-383
**Titre :** Gérer les lots de pépinière avec Gaston
**Épic :** ÉPIC 23 — Gaston autonome *(nom à valider)*

**Story :**
En tant que jardinier
Je veux dire à Gaston qu'un semis a levé, que je l'ai mis en godet, déplacé, vendu, perdu ou terminé
Afin de suivre mes plants du semis à la mise en terre sans passer par Telegram

**Contexte fonctionnel :**
Lignes du tableau de parité (US-380) : **G5, G6, G7, Q7, Q8**. Écarts 4 à 7 et 9 à 11 de l'inventaire du 27/11, à revérifier avant de développer. Cinq gestes manquent à Gaston : levée, déplacement, clôture de lot, perte de godets, vente.

Déplacer un **lot** est un geste daté (US-211, US-241). Changer la parcelle de plantations **déjà notées** est une correction : voir US-385.

Les règles communes R1 à R8 d'US-380 s'appliquent.

**Critères d'acceptance :**
- [ ] CA1 : Les cinq gestes manquants sont proposés par Gaston, avec une carte qui nomme le lot (numéro, culture, variété) et ce qui change
- [ ] CA2 : **Choix du lot** : cité par son numéro, il est repris ; un seul possible, il est retenu comme sur Telegram ; plusieurs possibles, Gaston les propose. Cela vaut aussi pour la mise en godet et la plantation
- [ ] CA3 : **Semis** : la carte dit « en pépinière » ou « en pleine terre » et permet de changer. Une quantité manquante en pépinière est demandée
- [ ] CA4 : **Mise en godet** : la variété et « sur combien de graines ? » sont demandées dans les mêmes cas que sur Telegram ; l'absence de semis en pépinière est signalée de la même façon
- [ ] CA5 : **Levée** : le nombre de levés met à jour le lot, sans changer aucun stock ; une levée terminée clôt la germination
- [ ] CA6 : **Déplacement** : un lot entier ou une partie de ses godets va vers une autre pépinière. Destination absente, Gaston propose les pépinières ; un lot réparti, il demande d'où partent les godets. Aucun stock ne change
- [ ] CA7 : **Perte** : si la culture est à la fois au jardin et en pépinière, Gaston demande « au potager ou en pépinière ? » ; seul le bon stock diminue
- [ ] CA8 : **Vente** : variété, lot, quantité et prix suivent les mêmes questions que sur Telegram ; les plants vendus sortent du stock de pépinière
- [ ] CA9 : **Clôture** : la carte dit ce qui reste dans le lot et ce que la clôture en fait. Une clôture demandée aboutit toujours à une carte ou à une explication, jamais à une promesse sans suite
- [ ] CA10 : **Plantation d'une culture végétative** : les pieds plantés seront consommés par la récolte. **Plantation d'une culture reproductrice** : ils restent actifs après chaque récolte, jusqu'à une perte ou une fin de culture. Dans les deux cas, les godets plantés sortent de la pépinière
- [ ] CA11 : Les refus de Telegram s'appliquent à l'identique : lot inconnu, plus de godets que disponible, destination qui n'est pas une pépinière. Chaque refus dit la raison et ce qu'il est possible de faire
- [ ] CA12 : Après confirmation, l'écran Pépinière ouvert se met à jour
- [ ] CA13 : Corpus `doc_app`, aide et guide mis à jour, en particulier `pepiniere-par-lot.md` et `semis-godet-plantation.md`
- [ ] CA type : Le rendu correspond visuellement à l'écran de Gaston de référence (US-357) à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement
- Migration BDD requise : non
- Dépendances : US-380, US-381 ; US-344
- Un semis direct en pleine terre (haricot, fève) ne crée pas de lot de pépinière : il suit US-381
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — stocks et lots à ne pas fausser

**Estimation :** 8 points

**Scénario Gherkin :**
```gherkin
Scénario: Déplacer une partie d'un lot
  Given le lot 21 a 16 godets de poivron dans la "serre", pépinière chaude
  When je dis à Gaston "passe 6 godets du lot 21 au châssis"
  Then la carte indique "Lot 21 · 6 godets · serre → châssis"
  When je confirme
  Then 10 godets restent dans la serre et 6 sont au châssis
  And le total du lot est toujours de 16

Scénario: Perte ambiguë
  Given j'ai des tomates au jardin et en godets
  When je dis "j'ai perdu 2 tomates"
  Then Gaston demande "au potager ou en pépinière ?"
  When je choisis "en pépinière" et je confirme
  Then 2 godets sont retirés
  And les pieds du jardin ne changent pas
```

**Labels :** `us`, `compagnon`, `pwa`, `pepiniere`, `enregistrement`
