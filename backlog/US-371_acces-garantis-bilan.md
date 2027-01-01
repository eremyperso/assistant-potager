**ID :** US-371
**Titre :** Garantir l'accès au bilan depuis le Tableau de bord, Cultures, le Journal, la fiche, la parcelle et après une fin de culture
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux atteindre le bilan de ma saison ou d'une culture en un appui, depuis l'écran où je suis
Afin de ne jamais avoir à chercher où est passée une culture terminée

**Contexte fonctionnel :**
Lot 2 de l'ÉPIC 22. Audit § 5.6 (« Les accès garantis au bilan »), principe 5 : une information en deux appuis au plus depuis l'accueil, le bilan d'une culture en trois.
**Décision D4 (13/12)** : une 5e section « Saison » au Tableau de bord. Elle **revient sur la décision D11 de l'ÉPIC 21**, qui figeait le Tableau de bord à quatre sections (US-354, CA2).

**Critères d'acceptance :**
- [ ] CA1 : **Tableau de bord** : une carte « Saison 2026 · 38 kg · 3 à clore › » ouvre la vue Saison ; « 3 à clore » ouvre directement le filtre « À clore ». La carte disparaît pour un potager sans geste dans l'année
- [ ] CA2 : **Cultures › Au potager** : pied de liste « 13 cultures terminées cette saison › » vers la vue Saison filtrée sur « Terminées »
- [ ] CA3 : **Fiche commune** : « Voir le bilan » sur une culture terminée, à clore ou qui a déjà été récoltée, ouvre sa carte bilan (US-369)
- [ ] CA4 : **Journal** : un geste d'une culture terminée ouvre sa carte bilan (US-365 en garantit la bonne culture)
- [ ] CA5 : **Plan, détail de parcelle** : « Cette saison sur cette parcelle › » vers la vue Saison filtrée sur la parcelle
- [ ] CA6 : **Après une fin de culture**, la confirmation propose « Voir le bilan » : dans la PWA (Noter, Gaston) par un bouton, au bot par un bouton qui ouvre la PWA sur la carte
- [ ] CA7 : Corpus `doc_app` : les fiches qui décrivent le Tableau de bord et la fin de culture mentionnent ces accès ; test US-099 vert
- [ ] CA7bis *(reporté d'US-368 le 20/12)* : Quand la vue Saison arrive filtrée sur une parcelle (CA5), une pastille « Parcelle : … » retirable le dit, et la retirer rend la saison entière
- [ ] CA type : Le rendu correspond visuellement à la **maquette Claude Design de l'ÉPIC 22** (accès) à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : consultation (PWA), interaction Telegram
- Migration BDD requise : non
- Dépendances : US-368, US-369 ; **maquette Claude Design des accès validée** ; modifie US-354 (D11)
- Modèle / effort conseillé : **Sonnet 5.5, `low`** — six liens et une carte sur des lectures existantes ; ni Opus ni Fable ne sont requis

**Estimation :** 3 points

**Scénario Gherkin :**
```gherkin
Given la saison 2026 compte 38 kg récoltés et 3 cultures à clore
When le jardinier ouvre le Tableau de bord
Then il voit la carte "Saison 2026 · 38 kg · 3 à clore"
When il touche "3 à clore"
Then la vue Saison s'ouvre filtrée sur "À clore"

Given le jardinier vient de noter la fin de culture des pâtissons de la planche centrale
Then la confirmation propose "Voir le bilan"
```

**Labels GitHub :** `us`, `frontend`, `pwa`, `dashboard`, `journal`, `bot`, `bilan-saison`
