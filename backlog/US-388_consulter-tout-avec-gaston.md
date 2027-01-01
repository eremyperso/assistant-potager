**ID :** US-388
**Titre :** Consulter avec Gaston tout ce que Telegram affiche
**Épic :** ÉPIC 23 — Gaston autonome *(nom à valider)*

**Story :**
En tant que jardinier
Je veux demander à Gaston mes statistiques, mon historique, un lot, une rotation ou la météo
Afin d'avoir dans la PWA les mêmes réponses que sur Telegram

**Contexte fonctionnel :**
Lignes du tableau de parité (US-380) : **L1 à L6**. L'étude du 26/12 compte 12 lectures couvertes sur 18, 3 partielles et 3 absentes (ordre de grandeur). Cette US ne reprend que les lectures qu'US-380 aura trouvées absentes ou incomplètes : elle ne refait pas ce qui marche.

Les règles communes R1 à R8 d'US-380 s'appliquent.

**Critères d'acceptance :**
- [ ] CA1 : Chaque lecture des lignes L1 à L6 reçoit une réponse de Gaston, sans renvoi vers Telegram ni commande à taper : statistiques, bilan, historique, plan, lot, fiche de culture, rotation, confiance, « que semer », météo, question libre, analyse approfondie, aide, version
- [ ] CA2 : Les chiffres sont les mêmes que sur Telegram, pour la même demande, le même potager et la même date
- [ ] CA3 : Les filtres de Telegram sont acceptés : culture, variété, parcelle, type de geste, période, année, numéro de lot, autre ville
- [ ] CA4 : Les pieds actifs et le rendement de la saison sont donnés séparément. **Végétatif** : les pieds récoltés ne sont plus actifs. **Reproducteur** : les récoltes successives se cumulent et les pieds restent actifs jusqu'à une perte ou une fin de culture
- [ ] CA5 : Une donnée absente est dite absente. Une longue liste est résumée, avec un lien vers l'écran qui la montre en entier
- [ ] CA6 : L'aide de Gaston décrit ce qu'il sait faire dans la PWA, avec des phrases à dire et non des commandes Telegram
- [ ] CA7 : Une lecture n'écrit jamais rien et ne produit aucune carte à confirmer
- [ ] CA8 : Les lectures ajoutées n'abaissent pas les réponses déjà mesurées du compagnon. Toute mesure payante demande l'accord écrit du porteur
- [ ] CA9 : Corpus `doc_app`, aide et guide mis à jour, en particulier `statistiques-et-bilans.md`

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : consultation
- Migration BDD requise : non
- Dépendances : US-380 ; US-342 et US-343 (moteur de conversation) ; US-372 (bilan de saison par le compagnon)
- La fiabilité de Gaston sur le mode d'emploi est un chantier distinct (`gaston-mode-emploi`) ; cette US ne le remplace pas
- Modèle / effort conseillé : **Sonnet 5.5, `low`** — lectures existantes à relier

**Estimation :** 3 points

**Scénario Gherkin :**
```gherkin
Scénario: Même chiffre dans les deux canaux
  Given 1,3 kg de haricots récoltés cette saison en deux fois sur 40 pieds
  When je demande mes statistiques de haricots à Gaston puis sur Telegram
  Then les deux donnent 1,3 kg et 40 pieds actifs

Scénario: Rotation d'une parcelle
  Given des tomates étaient sur "Nord" l'an dernier
  When je demande à Gaston si je peux y mettre des poivrons
  Then il signale la même famille et le délai de retour connu
  And il ne propose aucun geste à confirmer
```

**Labels :** `us`, `compagnon`, `pwa`, `consultation`
