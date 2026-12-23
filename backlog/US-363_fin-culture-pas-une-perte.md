**ID :** US-363
**Titre :** Compter une fin de culture comme une culture terminée, et non comme une perte
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux que les pieds arrivés au bout de leur cycle soient comptés comme « terminés » et non comme « perdus »
Afin que mes chiffres de pertes ne me disent pas que j'ai raté une culture que j'ai menée à son terme

**Contexte fonctionnel :**
Lot 0 de l'ÉPIC 22 (« vérité »), sans dépendance : il corrige les écrans existants avant toute nouvelle vue. Audit § 3.3 et § 5.4 (`docs/EPIC 22 - BILAN DE SAISON/01_AUDIT_ET_PROPOSITIONS.md`).
Aujourd'hui `fin_culture` et `perte` alimentent ensemble `plants_perdus`. Le calcul des pieds restants est juste (les deux retirent des pieds) ; c'est ce qui est **affiché** qui est faux. Cas réel : les 4 pâtissons de la planche centrale, finis le 13/12, figurent dans la tuile « perdues ».

**Critères d'acceptance :**
- [ ] CA1 : Le stock par culture distingue `plants_perdus` (gestes `perte`) et `plants_termines` (gestes `fin_culture`). Le nombre de pieds restants ne change pas
- [ ] CA2 : Rétrocompatibilité : `/stats`, `/stats/varietes` et `/stats/rendement` gardent toutes leurs clés ; `plants_termines` est **ajouté**, `plants_perdus` ne compte plus les fins
- [ ] CA3 : PWA, écran Stocks : la tuile « perdues » ne compte plus les fins de culture (elle disparaîtra avec Stocks en US-368, la correction vaut d'ici là)
- [ ] CA4 : Bot `/stats` : la ligne « perdu N » ne compte que les pertes ; une ligne « terminé N » apparaît quand il y en a
- [ ] CA5 : Compagnon : la capacité `voir_statistiques` rend `pieds_perdus` sans les fins et `pieds_termines` à part ; les réponses chiffrées sur les pertes ne comptent plus les fins
- [ ] CA6 : Couverture des cycles de vie :
  - végétatif (laitue) : 10 plantées, 2 perdues, 8 récoltées par arrachage → 2 perdues, 0 terminée ;
  - reproducteur planté (tomate) : 6 plantées, 1 perdue, 4 récoltes successives, fin de culture sur 5 → 1 perdue, 5 terminées ;
  - reproducteur semé en pleine terre (haricot) : 40 graines, 3 récoltes, fin de culture → 0 perdu, 40 terminés
- [ ] CA7 : Corpus `doc_app` (US-099) : `stock-plants-calcul.md`, `recoltes-et-pertes.md` et `statistiques-et-bilans.md` corrigées dans la même livraison ; `pytest tests/test_us099_corpus_fonctionnement.py` reste vert

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : analyse, consultation (PWA, bot, compagnon)
- Migration BDD requise : non
- Dépendances : aucune ; préalable utile à US-366
- Maquette : non requise (changement de libellé et de chiffre)
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — un calcul partagé par quatre consommateurs, à suivre jusqu'au bout sans casser de clé ; ni Opus ni Fable ne sont requis

**Estimation :** 3 points

**Scénario Gherkin :**
```gherkin
Given 4 pâtissons plantés sur la planche centrale, une récolte de 2 kg, puis une fin de culture sur 4 plants
When le jardinier demande ses statistiques au bot
Then le pâtisson affiche "perdu 0" et "terminé 4"
And la tuile "perdues" de l'écran Stocks n'augmente pas
```

**Labels GitHub :** `us`, `stats`, `stocks`, `bot`, `compagnon`, `bilan-saison`
