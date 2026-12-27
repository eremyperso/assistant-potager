**ID :** US-384
**Titre :** Gérer les parcelles et les pépinières avec Gaston
**Épic :** ÉPIC 23 — Gaston autonome *(nom à valider)*

**Story :**
En tant que jardinier
Je veux créer, modifier, renommer ou supprimer une parcelle, et créer une pépinière chaude ou froide, d'une simple phrase à Gaston
Afin de faire évoluer mon potager depuis la PWA

**Contexte fonctionnel :**
Lignes du tableau de parité (US-380) : **P1 à P6**. Telegram fait tout cela avec `/parcelle` ou en une phrase. Ajouter, modifier et supprimer s'exécutent déjà hors du bot ; renommer, non. Ces commandes sont aujourd'hui retirées à Gaston et rouvertes par US-344.

US-332 a déjà posé les règles du retrait d'une parcelle depuis le plan, et US-289 (CA7, CA8) avait prévu renommage et suppression dans la PWA. Cette US les livre pour les parcelles, sans refaire US-332.

Les règles communes R1 à R8 d'US-380 s'appliquent.

**Critères d'acceptance :**
- [ ] CA1 : **Lister** : Gaston donne les parcelles et leurs caractéristiques, dont « pépinière chaude », « pépinière froide » ou « type non renseigné »
- [ ] CA2 : **Créer** : le nom suffit ; exposition, superficie, longueur et rangs sont repris s'ils sont dits. Un nom déjà pris est signalé, jamais créé en double
- [ ] CA3 : **Créer une pépinière chaude ou froide** en une phrase : une seule carte montre la parcelle, son statut et son type, avec une seule confirmation. Si le type n'est pas dit, Gaston propose « chaude », « froide » ou « sans précision »
- [ ] CA4 : **Modifier** : la carte montre l'avant et l'après de chaque caractéristique que Telegram permet de changer, pépinière comprise. `pepiniere=non` retire aussi le type
- [ ] CA5 : **Renommer** : la carte dit l'ancien et le nouveau nom, et le nombre de gestes concernés ; l'historique suit
- [ ] CA6 : **Supprimer** : Gaston exige le nom exact, dit ce qui dépend de la parcelle (cultures, lots, gestes) et demande le bouton. Le résultat est celui de Telegram, revérifié avec les règles d'US-332 (inactive si elle a vécu, supprimée si elle est vide). Un désaccord entre les deux est soumis au porteur
- [ ] CA7 : Un nom approchant est proposé, jamais choisi d'office
- [ ] CA8 : **Plusieurs demandes** en une phrase donnent un plan à confirmer en une fois, avec les mêmes limites que Telegram ; en cas d'échec, Gaston dit ce qui est fait, refusé et non exécuté
- [ ] CA9 : Une parcelle créée sans position apparaît « à placer » sur le plan, et Gaston le dit
- [ ] CA10 : Aucune de ces demandes ne renvoie vers Telegram ni vers une commande à taper
- [ ] CA11 : Après confirmation, le plan et les listes ouverts se mettent à jour
- [ ] CA12 : Corpus `doc_app`, aide et guide mis à jour, en particulier `parcelles-et-plan.md`
- [ ] CA type : Le rendu correspond visuellement à l'écran de Gaston de référence (US-357) à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement
- Migration BDD requise : non
- Dépendances : US-380 ; **US-344** (réouverture des commandes) ; US-332, US-208, US-289
- Renommer, modifier ou supprimer une parcelle ne crée ni récolte ni perte, quelle que soit la culture en place (végétative ou reproductrice)
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — le renommage et la suppression touchent l'historique

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Scénario: Créer une pépinière chaude
  Given aucune parcelle ne s'appelle "véranda"
  When je dis à Gaston "crée une pépinière chaude dans la véranda"
  Then une carte propose la parcelle "véranda", pépinière chaude
  When je confirme
  Then "véranda" existe et est une pépinière chaude

Scénario: Renommer une parcelle
  Given la parcelle "sud" porte 42 gestes
  When je demande à Gaston de la renommer "carré sud" et je confirme
  Then la parcelle s'appelle "carré sud"
  And les 42 gestes lui sont toujours rattachés

Scénario: Supprimer demande le bouton
  Given Gaston me propose de retirer la parcelle "nord"
  When je réponds "oui" par une phrase
  Then rien n'est retiré
  And Gaston m'invite à toucher le bouton
```

**Labels :** `us`, `compagnon`, `pwa`, `parcelles`, `pepiniere`
