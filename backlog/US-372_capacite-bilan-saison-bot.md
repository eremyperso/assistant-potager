**ID :** US-372
**Titre :** Donner le bilan de saison au compagnon, aux assistants IA et au bot (`voir_bilan_saison`, `/bilan`)
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux demander à Gaston, au bot ou à mon assistant IA « le bilan de mes pâtissons » ou « ce qui a le mieux marché cette année »
Afin d'obtenir une réponse juste, chiffrée par l'application, avec un lien vers la carte bilan

**Contexte fonctionnel :**
Lot 3 de l'ÉPIC 22. Audit § 3.7 et § 5.7 (étage 2). Aujourd'hui le guide MCP « Bilan de saison d'une culture » fait appeler `voir_statistiques` (toutes saisons, fins comptées en pertes) puis `consulter_carnet` : le bilan mélange les saisons. Le menu du bot annonce `/stats` comme « Bilan chiffré de la saison », ce qui est faux.
Une capacité du registre neutre (US-338) sert la PWA, le bot et le MCP à la fois.

**Critères d'acceptance :**
- [ ] CA1 : Capacité `voir_bilan_saison` au registre : paramètres saison (défaut : l'année en cours), culture et parcelle facultatives ; elle rend la synthèse ou les cultures de saison avec leurs chiffres et signaux, lus dans `bilan_saison`, et le lien vers la carte bilan
- [ ] CA2 : Les périodes en français (« cette année », « l'an dernier ») sont résolues par le code existant (`reponses_chiffrees.Periode`), pas par le modèle
- [ ] CA3 : Le guide MCP « Bilan de saison d'une culture » est réécrit pour appeler `voir_bilan_saison`
- [ ] CA4 : Bot : commande `/bilan [culture]` qui rend la synthèse de la saison ou le bilan d'une culture, avec un bouton vers la PWA. Le libellé de `/stats` au menu ne parle plus de « saison »
- [ ] CA5 : Commande ajoutée selon la règle du projet : `/help`, menu natif, guide utilisateur (les deux copies), SETUP, fiche `doc_app` et questions de mesure, puis réingestion du corpus
- [ ] CA6 : **Aucun chiffre produit par le modèle** : tout chiffre de la réponse vient de la capacité ; un test le vérifie sur une réponse simulée
- [ ] CA7 : Règles G2 : aucune expression régulière ni réponse écrite déclenchée par une phrase (seule la forme fixe `/bilan` est reconnue par motif) ; aucune phrase du jeu d'évaluation dans les tests ; aucun appel payant sans accord écrit du porteur (`--dry-run` d'abord)

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : interaction Telegram, compagnon PWA, MCP
- Migration BDD requise : non
- Dépendances : US-366, US-367 ; US-338 (registre), US-290 à US-292 (MCP)
- Maquette : non requise
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — une capacité, une commande et un guide, avec la checklist de commande ; ni Opus ni Fable ne sont requis

**Estimation :** 3 points

**Scénario Gherkin :**
```gherkin
Given la saison 2026 du potager contient deux cultures de pâtisson
When le jardinier envoie "/bilan pâtisson" au bot
Then le bot répond avec la planche centrale (terminée, 2 kg, 0,5 kg par pied) et la parcelle 17 (à clore, aucune récolte)
And un bouton ouvre la carte bilan dans la PWA
```

**Labels GitHub :** `us`, `compagnon`, `mcp`, `bot`, `capacites`, `bilan-saison`
