**ID :** US-368
**Titre :** Remplacer l'écran Stocks par la vue « Saison » : la saison d'un coup d'œil
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux une vue qui me montre ma saison : ce que j'ai récolté, ce qui est en cours, ce qui est terminé et ce qui reste à clore
Afin de faire le point sur mon potager sans reconstituer moi-même l'histoire de chaque culture

**Contexte fonctionnel :**
Lot 2 de l'ÉPIC 22, niveau 1 des trois niveaux de lecture. Audit § 3.5 et § 5.6. Décisions du 13/12 :
- **D5** : l'entrée « Saison » prend la place de « Stocks » dans « Plus » sur mobile, pas dans la barre basse ;
- **D6** : le contenu actuel de Stocks (lignes en terre par parcelle) est remplacé par le filtre « En cours » ; pas d'écran en double ;
- **D8** : la clôture assistée est proposée une fois au premier affichage (portée par US-374).
Le filtre reprend celui du journal des lots de la Pépinière (US-242, `lib/lotsJournal.js`) : le jardinier le connaît déjà. La comparaison des saisons est traitée par US-370, la carte bilan par US-369.

**Critères d'acceptance :**
- [ ] CA1 : L'entrée « Stocks » devient « Saison » (nouveau nom, nouvelle icône) à la même place de la navigation ; l'ancienne adresse redirige vers la vue Saison
- [ ] CA2 : En-tête « Ma saison », sélecteur d'année (années de `GET /saisons`, l'année en cours par défaut) et « Au 13 décembre » selon la règle des temps
- [ ] CA3 : Trois chiffres : kg récoltés, cultures menées, cultures à clore. « À clore » est un bouton qui filtre ; les récoltes en pièces ne sont jamais converties en kg
- [ ] CA4 : Filtre par statut « En cours · n / À clore · n / Terminées · n / Toutes », **« À clore » en tête quand il n'est pas vide** ; groupements par culture, par parcelle, par famille
- [ ] CA5 : Une ligne par culture de saison : emoji, culture, variété, statut, parcelle, période (« 6 juin → 13 déc » ou « depuis le 10 juin »), pieds, kg, rendement par pied quand il est connu, sinon la donnée manquante nommée (« aucune récolte notée »). Les cultures d'un même lot sont regroupables
- [ ] CA6 : Un appui sur une ligne ouvre la carte bilan (US-369)
- [ ] CA7 : États vides : potager sans geste dans l'année, première saison sans comparaison possible
- [ ] CA8 : La vue lit uniquement les routes d'US-367 : elle ne déduit aucun chiffre
- [ ] CA9 : Le Mot de Gaston de la vue est prévu dans la coquille (US-353) ; ses règles sont écrites en US-373
- [ ] CA10 : Corpus `doc_app` : `statistiques-et-bilans.md` et `stock-plants-calcul.md` décrivent la vue Saison au lieu de Stocks ; aide de la vue (`aideDesVues.js`) mise à jour ; test US-099 vert
- [ ] CA type : Le rendu correspond visuellement à la **maquette Claude Design de l'ÉPIC 22** (vue Saison) à 375px/768px/desktop ; breakpoints Tailwind pour la page, container queries pour les lignes

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : consultation (PWA)
- Migration BDD requise : non
- Dépendances : US-367 ; **maquette Claude Design de la vue Saison validée** ; US-352/353 (socle), US-242 (filtre des lots)
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — une vue de liste sur le socle, d'après maquette, qui remplace un écran existant ; ni Opus ni Fable ne sont requis

**Estimation :** 8 points

**Scénario Gherkin :**
```gherkin
Given la saison 2026 compte 38 kg récoltés, 5 cultures en cours, 3 à clore et 13 terminées
When le jardinier ouvre "Saison" depuis "Plus"
Then il voit "38 kg récoltés", "21 cultures menées" et "3 à clore"
And le filtre "À clore · 3" est en tête
When il choisit "Terminées"
Then le pâtisson de la planche centrale apparaît avec "4 pieds · 2 kg · 0,5 kg/pied"
```

**Labels GitHub :** `us`, `frontend`, `pwa`, `saison`, `bilan-saison`
