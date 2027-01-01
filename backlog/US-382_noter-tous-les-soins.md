**ID :** US-382
**Titre :** Noter tous les soins et observations avec Gaston
**Épic :** ÉPIC 23 — Gaston autonome *(nom à valider)*

**Story :**
En tant que jardinier
Je veux dire à Gaston que j'ai désherbé, paillé, taillé ou traité, ou lui confier une observation
Afin de tenir tout mon carnet depuis la PWA, sans ouvrir Telegram

**Contexte fonctionnel :**
Lignes du tableau de parité (US-380) : **G3, G4, G8, G9**. Neuf soins sont connus de l'application mais pas proposés par Gaston : désherbage, paillage, binage, amendement, taille, tuteurage, traitement, protection, éclaircie. Les cinq autres gestes manquants concernent la pépinière (US-383).

Les règles communes R1 à R8 d'US-380 s'appliquent.

**Critères d'acceptance :**
- [ ] CA1 : Les neuf soins manquants sont proposés par Gaston, chacun avec sa carte à confirmer ; arrosage et observation restent proposés
- [ ] CA2 : Un soin se note sur une culture, sur une parcelle entière, ou sans l'une des deux, dans les mêmes cas que sur Telegram
- [ ] CA3 : Les questions sont celles de Telegram. Un soin que Telegram enregistre sans question n'en reçoit pas de nouvelle
- [ ] CA4 : Un soin ne change ni le nombre de pieds ni le rendement, pour une culture végétative comme reproductrice. L'éclaircie suit exactement la règle de Telegram, vérifiée avant de développer
- [ ] CA5 : Un traitement est noté tel que le jardinier le dit ; Gaston ne propose ni produit ni dose
- [ ] CA6 : **Note guidée** : à « je veux noter quelque chose », Gaston propose les quatre sortes de Telegram (observation, maladie ou ravageur, arrosage, paillage) et pose la question de chacune. Une remarque d'arrosage reste une observation, pas un arrosage
- [ ] CA7 : **Plusieurs gestes** dans un message donnent plusieurs propositions distinctes, comme sur Telegram ; aucun geste dit n'est oublié en silence
- [ ] CA8 : **Date passée** : « hier », « lundi dernier » ou une date complète sont repris sur la carte ; une date future est refusée avec une explication
- [ ] CA9 : Une question (« quand pailler ? ») ou une envie (« je pense tailler demain ») ne crée aucune proposition de geste fait
- [ ] CA10 : Le geste apparaît au Journal et, pour les soins du sol, dans la fiche de la parcelle, comme s'il venait de Telegram
- [ ] CA11 : Corpus `doc_app`, aide et guide mis à jour, en particulier `enregistrer-un-geste.md` et `notes-et-observations.md`
- [ ] CA type : Le rendu correspond visuellement à l'écran de Gaston de référence (US-357) à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement
- Migration BDD requise : non
- Dépendances : US-380, US-381 (questions communes) ; US-344
- Modèle / effort conseillé : **Sonnet 5.5, `low`** — types déjà connus, à ouvrir à Gaston

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Scénario: Noter un paillage
  Given la parcelle "Nord" porte des tomates
  When je dis à Gaston "j'ai paillé la nord hier"
  Then la carte indique "Paillage · Nord" à la date d'hier
  When je confirme
  Then le paillage est au Journal et dans la fiche de "Nord"
  And le nombre de pieds de tomate ne change pas

Scénario: Deux soins dans la même phrase
  When je dis "j'ai désherbé la sud et taillé les tomates"
  Then Gaston propose les deux gestes
  And aucun n'est écrit avant ma confirmation
```

**Labels :** `us`, `compagnon`, `pwa`, `enregistrement`
