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
- [ ] CA3 *(réécrit le 20/12 d'après la maquette, remplace les « trois chiffres »)* : Un **cadre des kilos** : « 38 kg récoltés en 2026 » (`kg_recoltes`), avec dessous les pièces et les bottes (`recoltes_en_pieces`) **jamais converties en kg**, et le lien « Comparer les saisons » (le parcours est traité par US-370). Il n'y a plus de tuiles « cultures menées » ni « à clore » : le compte « à clore » vit dans l'en-tête de sa colonne (CA4) et dans le Mot de Gaston
- [ ] CA4 *(réécrit le 20/12 : le filtre devient un kanban des statuts, comme Pépinière › Parcours et Lots)* : Les statuts sont des **colonnes** avec leur compte, « En cours · n ». Saison en cours : **À clore** (en tête, **masquée quand elle est vide**), En cours, **Vivaces** (US-377), Terminées. Saison passée : Terminées, Vivaces, « Continuent en {année+1} » (culture non finie au 31 décembre : elle appartient aux deux saisons, D2). Mobile : une colonne à la fois, points de navigation (la colonne « À clore » marquée) ; tablette : deux colonnes par page ; ordinateur : toutes côte à côte. Pas de colonne « Toutes ». **Grouper** : trois boutons-icônes à état `aria-pressed`, exactement ceux de la maquette : carotte « Par culture » (défaut), épingle « Par parcelle », arbre « Par famille botanique », avec libellé, infobulle et `aria-label`. Statut dit par la forme et le texte, jamais par la couleur seule : À clore (horloge), En cours (pastille d'étape du socle), Vivace (pousse), Terminée (coche)
- [ ] CA5 *(précisé le 20/12)* : Une **carte** par culture de saison dans sa colonne : emoji, culture, variété, pastille d'étape si en cours, parcelle (le rang n'est pas affiché : les routes ne le livrent pas, décision du 20/12), période (« 6 juin → 13 déc », « depuis le 10 juin » ; « depuis 2025 » pour une culture venue de l'année d'avant), pieds, kg ou pièces ou bottes, rendement quand le dénominateur est connu (par pied, par m de rang), sinon la donnée manquante nommée (« aucune récolte notée », « fin non notée »). Groupée par culture, les cultures d'un même lot partagent un en-tête « Tomate · lot n° 3 · 2 parcelles » ; groupée par parcelle ou famille, l'en-tête dit « nom · n »
- [ ] CA6 : Un appui sur une carte ouvre la carte bilan (US-369)
- [ ] CA7 *(précisé le 20/12, états vides de la maquette)* : États vides : (a) **colonne vide** : encart centré en pointillés, hauteur fixe de 184 px, icône de la colonne, titre sur une ligne et phrase de deux lignes au plus qui disent l'état et le contexte (« Rien à clore · Toutes les cultures cette saison ont leur fin notée ») ; rien à cliquer ; (b) **potager sans geste dans l'année** : « Votre saison commence ici » et le bouton « Noter un premier geste », avec « Comparer les saisons : il faut au moins deux saisons notées »  *(la pastille « Parcelle : … » retirable d'un filtre de parcelle est reportée à US-371, décision du 20/12)*
- [ ] CA8 : La vue lit uniquement les routes d'US-367 : elle ne déduit aucun chiffre
- [ ] CA9 : Le Mot de Gaston de la vue est prévu dans la coquille (US-353) ; ses règles sont écrites en US-373
- [ ] CA10 : Corpus `doc_app` : `statistiques-et-bilans.md` et `stock-plants-calcul.md` décrivent la vue Saison au lieu de Stocks ; aide de la vue (`aideDesVues.js`) mise à jour ; test US-099 vert
- [ ] CA type : Le rendu correspond visuellement à la **maquette Claude Design de l'ÉPIC 22** (vue Saison) à 375px/768px/desktop ; breakpoints Tailwind pour la page, container queries pour les lignes

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : consultation (PWA)
- Migration BDD requise : non
- Décisions du porteur du 20/12 : la maquette (`Saison - Bilan EPIC 22.html`, projet Claude Design) fait foi sur l'US ; kanban et statut **vivace** (US-377) adoptés ; chevauchement des saisons (D2) validé : saison passée = « Terminées / Vivaces / Continuent en {année+1} », saison en cours = carte « depuis {année} » ; états vides de la maquette conservés. Contrat lu : `GET /saisons`, `GET /saisons/{annee}` (filtres `statut`, `parcelle_id`, `famille`, `culture`) d'US-367
- Dépendances : US-367 ; **maquette Claude Design de la vue Saison validée** ; US-352/353 (socle), US-242 (filtre des lots)
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — une vue de liste sur le socle, d'après maquette, qui remplace un écran existant ; ni Opus ni Fable ne sont requis

**Estimation :** 8 points

**Scénario Gherkin :**
```gherkin
Given la saison 2026 compte 38 kg récoltés, 5 cultures en cours, 3 à clore, 2 vivaces et 13 terminées
When le jardinier ouvre "Saison" depuis "Plus"
Then il voit le cadre "38 kg récoltés en 2026" avec le lien "Comparer les saisons"
And la colonne "À clore · 3" est en tête, suivie de "En cours · 5", "Vivaces · 2" et "Terminées · 13"
When il ouvre la colonne "Terminées"
Then le pâtisson de la planche centrale apparaît avec "4 pieds · 2 kg · 0,5 kg/pied"
When il choisit le groupement "Par parcelle" (icône épingle)
Then les cultures de la colonne sont regroupées sous le nom de leur parcelle
```

**Labels GitHub :** `us`, `frontend`, `pwa`, `saison`, `bilan-saison`
