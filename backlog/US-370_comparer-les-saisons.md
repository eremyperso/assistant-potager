**ID :** US-370
**Titre :** Comparer les saisons : kg, pièces, rendement par pied et cultures d'une année sur l'autre
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux comparer mes saisons culture par culture, en kg, en pièces et par pied
Afin de voir ce qui progresse, ce qui recule et ce que je n'ai cultivé qu'une année

**Contexte fonctionnel :**
Lot 2 de l'ÉPIC 22. Audit § 5.6 (« Comparer les saisons »). Reprend « Récoltes par saison » d'US-354, aujourd'hui accroché à la tuile des kg de Stocks, et l'élargit. Une seule lecture : `GET /saisons` et `GET /saisons/{annee}` (US-367), plus les trois appels `GET /stats/rendement` par année.

**Critères d'acceptance :**
- [ ] CA1 : « Comparer les saisons » s'ouvre depuis le chiffre des kg de la vue Saison (même geste qu'aujourd'hui depuis Stocks)
- [ ] CA2 : Une barre par année qui a des récoltes, proportionnelle au maximum ; un appui affiche ses cultures
- [ ] CA3 : Par culture : kg, **pièces et bottes à part** (jamais converties), rendement par pied quand il est connu les deux années
  - Décision du porteur (22/12/2026) : plus de pieds ni de rendement par pied dans ce tableau ; une vue en kg seuls, une vue en pièces et bottes (un plant récolté compte pour une pièce)
- [ ] CA4 : Les cultures présentes une année et absentes l'autre sont signalées (« pas cultivé en 2025 »)
- [ ] CA5 : Les chiffres viennent du service `bilan_saison` ; les totaux en kg restent identiques à ceux de `GET /stats/rendement` (D2 : quantités à la date des gestes)
- [ ] CA type : Le rendu correspond visuellement à la **maquette Claude Design de l'ÉPIC 22** (comparaison) à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : consultation (PWA)
- Migration BDD requise : non
- Dépendances : US-367, US-368 ; **maquette Claude Design de la comparaison validée** ; US-354 (Récoltes par saison)
- Modèle / effort conseillé : **Sonnet 5.5, `low`** — extension d'un panneau existant sur des chiffres déjà calculés ; ni Opus ni Fable ne sont requis

**Estimation :** 3 points

**Scénario Gherkin :**
```gherkin
Given 6 tomates ont donné 18,4 kg en 2025 et 5 tomates 15 kg en 2026
And 40 radis en bottes en 2026 seulement
When le jardinier compare 2025 et 2026
Then la tomate affiche "3,1 kg par pied" puis "3,0 kg par pied"
And le radis affiche "40 bottes" et "pas cultivé en 2025"
```

**Labels GitHub :** `us`, `frontend`, `pwa`, `saison`, `stats`, `bilan-saison`
