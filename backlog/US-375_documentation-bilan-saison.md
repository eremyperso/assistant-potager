**ID :** US-375
**Titre :** Documenter le bilan de saison : guide utilisateur, aide des vues, fiches et questions de mesure
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux que le guide, l'aide de la vue et Gaston m'expliquent la vue Saison, la carte bilan et la clôture
Afin de comprendre ce que veulent dire « à clore », « terminée » et « rattachée par la parcelle »

**Contexte fonctionnel :**
Transverse, en fin d'ÉPIC 22. Règle US-099 / CA9 : **chaque US de l'épic corrige elle-même les fiches qu'elle rend fausses** ; celle-ci ne rattrape pas ce travail, elle assure la cohérence d'ensemble, le guide utilisateur et la mesure.

**Critères d'acceptance :**
- [ ] CA1 : Guide utilisateur (les deux copies) : un chapitre « Le bilan de saison » (vue Saison, carte bilan, comparer, à clore, clôture), sections sous la limite Telegram de 4 096 caractères
- [ ] CA2 : Aide de la vue Saison (`aideDesVues.js`) et entrée « Stocks » retirée de toutes les aides
- [ ] CA3 : Relecture d'ensemble des fiches `doc_app` touchées par l'épic (`statistiques-et-bilans.md`, `stock-plants-calcul.md`, `recoltes-et-pertes.md`, `parcelles-et-plan.md`, `journal-et-corrections.md`) : plus aucune mention de l'écran Stocks ni d'une fin comptée en perte
- [ ] CA4 : Questions de mesure ajoutées pour le bilan (« où voir ce que j'ai récolté cette année ? », « que veut dire à clore ? »), écrites de son cru et absentes du jeu d'évaluation du compagnon
- [ ] CA5 : Réingestion du corpus en dev ; `pytest tests/test_us099_corpus_fonctionnement.py` et `tests/test_us140_corpus_agronomique.py` verts

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : consultation, documentation
- Migration BDD requise : non
- Dépendances : US-368 à US-374, US-378
- Maquette : non requise
- Modèle / effort conseillé : **Haiku 5.5, `low`** — rédaction et relecture de documentation sur un comportement déjà livré ; ni Sonnet, ni Opus, ni Fable ne sont requis

**Estimation :** 2 points

**Scénario Gherkin :**
```gherkin
Given l'ÉPIC 22 est livré et le corpus réingéré
When le jardinier demande à Gaston "que veut dire à clore ?"
Then Gaston répond d'après la fiche du bilan de saison et propose d'ouvrir la vue Saison
```

**Labels GitHub :** `us`, `documentation`, `corpus`, `bilan-saison`
