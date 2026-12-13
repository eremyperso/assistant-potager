**ID :** US-373
**Titre :** Calculer les signaux du bilan et en tirer des conseils (Mot de Gaston, veilleur, corpus)
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux que l'application me signale ce qui cloche ou ce qui ressort de ma saison, et me dise quoi en tirer
Afin d'améliorer ma prochaine saison sans relire tout mon carnet

**Contexte fonctionnel :**
Lot 3 de l'ÉPIC 22. Audit § 5.7. Deux étages, pour rester dans les règles G2 : des **signaux calculés sans modèle** par `bilan_saison`, puis une **formulation** par le compagnon, qui va chercher le conseil agronomique dans le corpus relu (US-140).

**Critères d'acceptance :**
- [ ] CA1 : Signaux calculés par le service, sans modèle, chacun avec ses chiffres :
  - culture sans fin notée, sans geste depuis le seuil « à clore » (D7) ;
  - fin notée longtemps après la dernière récolte (« 4 mois d'écart : date réelle ? ») ;
  - pertes en pépinière élevées pour un lot (« 9 godets perdus sur 16 ») ;
  - récolte sans poids, sans parcelle ou sans variété (rattachement deviné) ;
  - écart au calendrier recalé (1re récolte plus tôt ou plus tard que prévu) ;
  - rendement par pied en hausse ou en baisse par rapport à la saison précédente ;
  - même famille sur la parcelle deux saisons de suite (règle de rotation US-231 existante)
- [ ] CA2 : Les seuils (écart de fin, part de pertes, écart au calendrier) sont réglables dans `.env` et documentés dans `.env.example` ; les valeurs de départ sont marquées « à mesurer »
- [ ] CA3 : Les signaux sont rendus par `GET /saisons/...` (carte bilan, US-369) et par `voir_bilan_saison` (US-372)
- [ ] CA4 : **Mot de Gaston de la vue Saison**, calculé sans modèle selon le contrat d'US-353 : à clore > fin notée tard > rien. Exemple : « **3 cultures n'ont pas de fin notée.** Je les passe en revue ? » → *Passer en revue* (clôture, US-374)
- [ ] CA5 : Messages spontanés du veilleur (US-266/267), soumis à `COMPAGNON_PROACTIF` : à partir de novembre, « n cultures n'ont pas de fin notée » ; à la dernière récolte d'une culture végétative qui ne laisse plus de pied, « Je note la fin de culture ? »
- [ ] CA6 : Le compagnon formule les signaux et le conseil à partir du corpus agronomique ; il n'ajoute aucun chiffre. Un conseil sans fiche du corpus n'est pas inventé : le compagnon dit qu'il n'a pas de fiche
- [ ] CA7 : Règles G2 : aucune règle sur une phrase, aucune phrase du jeu d'évaluation dans les tests ; mesure réelle seulement avec accord écrit du porteur
- [ ] CA8 : Corpus : fiche `doc_app` sur les signaux du bilan ; si un retour de terrain contredit une fiche agronomique, elle est corrigée (test US-140 vert)

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : analyse, compagnon PWA, interaction Telegram
- Migration BDD requise : non
- Dépendances : US-366, US-372 ; US-353 (Mot de Gaston), US-266/267 (veilleur, messages spontanés), US-140 (corpus agronomique), US-231 (rotation)
- Maquette : l'encart des signaux de la carte bilan et le Mot de Gaston de la vue Saison font partie de la **maquette Claude Design de l'ÉPIC 22**
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — sept règles de calcul simples et leur branchement sur des mécanismes existants ; ni Opus ni Fable ne sont requis

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Given la fin de culture du pâtisson de la planche centrale est notée le 13/12, sa dernière récolte le 14/08
When le jardinier ouvre sa carte bilan
Then l'encart des signaux affiche "Fin notée 4 mois après la dernière récolte. Corriger la date ?"

Given 3 cultures de la saison sont à clore
When le jardinier ouvre la vue Saison
Then le Mot de Gaston dit "3 cultures n'ont pas de fin notée. Je les passe en revue ?"
```

**Labels GitHub :** `us`, `compagnon`, `services`, `veilleur`, `bilan-saison`
