**ID :** US-377
**Titre :** Donner aux vivaces un statut propre dans le bilan de saison
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux que mes vivaces (ciboulette, thym, rhubarbe, fraisiers…) apparaissent comme « vivaces » dans le bilan de saison, et non « à clore »
Afin de ne pas être invité à clôturer des cultures qui ne finissent jamais, ce qui fausserait mon historique et noierait le bilan sous des alertes inutiles

**Contexte fonctionnel :**
Lot 1 de l'ÉPIC 22 (service). Décision du porteur du 18/12/2026 : option B, un statut propre `vivace`. Le service du bilan (US-366) classe « à clore » toute culture sans geste depuis 30 j (après la dernière récolte d'une végétative) ou 60 j (règle D7) ; les vivaces ne reçoivent jamais de « fin de culture » et sortent donc « à clore » (constaté sur la base de dev, potager 1 : 27 à clore, dont des vivaces). Le référentiel accepte déjà la mention libre `"vivace"` dans `durees.recolte` (seules asperge et framboise la portent) et le recalage du calendrier la reconnaît ; le bilan ne la lit pas. Statuts actuels : en_cours, a_clore, terminee.
À livrer après US-366 et **avant US-367** (les routes partent sur le bon contrat), puis avant US-368 et US-374.

**Critères d'acceptance :**
- [ ] CA1 : Une culture dont le référentiel porte la mention « vivace » prend le statut `vivace` ; elle n'est jamais « à clore », quelle que soit l'ancienneté de son dernier geste, tant qu'aucune fin n'est notée
- [ ] CA2 : Une vivace dont une fin de culture (ou un arrachage) est notée devient « terminée », comme les autres cultures
- [ ] CA3 : Les récoltes de l'année d'une vivace comptent dans les kg et le nombre de récoltes de la saison, comme pour les autres cultures ; la récolte ne consomme pas les pieds (logique reproductive)
- [ ] CA4 : Une vivace plantée dans l'année reste `vivace` ; « plantée en <année> » est donnée en information, pas comme statut — confirmé par le porteur le 18/12/2026
- [ ] CA5 : Portée par l'entrée sans variété du référentiel, la mention s'applique à la culture entière (toutes variétés) — confirmé par le porteur le 18/12/2026
- [ ] CA6 : Le référentiel est complété pour les vivaces courantes : ciboulette, thym, menthe, rhubarbe, fraisier, estragon (liste validée par le porteur le 18/12/2026, limitée à ces six cultures pour l'instant) ; une culture absente du référentiel est signalée dans le compte rendu de livraison, jamais inventée
- [ ] CA7 : La synthèse du bilan et la culture de saison exposent le statut `vivace` ; le compte des vivaces est distinct de celui des « à clore »
- [ ] CA8 : Tests : scénario de la ciboulette (ci-dessous) ; une vivace avec fin notée ; une annuelle inchangée (non-régression D7 à 30 j / 60 j)
- [ ] CA9 : La fiche `data/connaissance/` « calendrier-cultural » (§ Bilan de saison) est mise à jour dans la même livraison ; le test du corpus reste vert

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : analyse (service du bilan de saison) et référentiel
- Migration BDD requise : non
- Dépendances : US-366 ; à livrer avant US-367, US-368, US-374
- Effets sur les US suivantes : US-367 (le filtre par statut et le résumé acceptent `vivace`), US-368 (pastille « vivace » dans la vue Saison, à prévoir dans la maquette Claude Design), US-374 (la clôture assistée ignore les vivaces)
- Maquette : non requise
- Modèle / effort conseillé : **Sonnet 5.5, effort moyen** — règle tranchée, Opus non requis

**Estimation :** 2 points

**Scénario Gherkin :**
```gherkin
Given une ciboulette plantée en 2024 sur la parcelle « Aromatiques »
And le référentiel porte la mention « vivace » pour la ciboulette
And sa dernière récolte date du 10/09/2025, sans aucun geste depuis
When le bilan de la saison est calculé au 18/12/2026
Then la ciboulette a le statut « vivace »
And elle ne figure pas parmi les cultures « à clore »

Given la même ciboulette avec une fin de culture notée le 01/12/2026
When le bilan 2026 est calculé
Then elle a le statut « terminée »

Given une laitue sans geste depuis 40 jours après sa dernière récolte
When le bilan est calculé
Then elle reste « à clore »
```

**Labels GitHub :** `us`, `bilan-saison`, `service`
