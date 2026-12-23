**ID :** US-367
**Titre :** Exposer les saisons et les cultures de saison dans l'API
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux que la PWA puisse lire mes saisons, leur synthèse et le bilan de chaque culture
Afin que tous les écrans affichent le même bilan, calculé une seule fois côté serveur

**Contexte fonctionnel :**
Lot 1 de l'ÉPIC 22. Audit § 5.5. Les routes sont des adaptateurs du service d'US-366 : aucune logique dans les handlers, aucun `db.query` hors `app/services/`.

**Critères d'acceptance :**
- [ ] CA1 : `GET /saisons` rend les années qui ont des gestes, chacune avec un résumé (kg, cultures par statut), pour le sélecteur d'année et la comparaison
- [ ] CA2 : `GET /saisons/{annee}` rend la synthèse et les cultures de saison, filtrables par statut, parcelle, famille et culture
- [ ] CA3 : `GET /saisons/{annee}/cultures/{id}` rend une culture de saison : chiffres, étapes, gestes, lot, manière dont chaque geste a été rattaché
- [ ] CA4 : Toutes acceptent `date_ref` (règle des temps) et `potager_id` (potager archivé), comme les autres lectures ; un potager d'un autre jardinier répond 404
- [ ] CA5 : Une culture inconnue ou d'une autre saison répond 404 ; une année sans geste rend une synthèse vide, pas une erreur
- [ ] CA6 : `docs/openapi.json` mis à jour ; tests d'API sur le cas du pâtisson (annexe A de l'audit)

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : consultation (API)
- Migration BDD requise : non
- Dépendances : US-366
- Maquette : non requise
- Modèle / effort conseillé : **Sonnet 5.5, `low`** — trois routes minces sur un service testé ; ni Opus ni Fable ne sont requis

**Estimation :** 3 points

**Scénario Gherkin :**
```gherkin
Given un potager avec des gestes en 2025 et en 2026
When la PWA appelle GET /saisons
Then elle reçoit 2025 et 2026 avec leurs kg et leurs cultures par statut

When elle appelle GET /saisons/2026?statut=a_clore
Then elle reçoit le pâtisson de la parcelle 17
```

**Labels GitHub :** `us`, `api`, `bilan-saison`
