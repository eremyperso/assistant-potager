# ÉPIC 22 — Bilan de saison : audit du cycle de vie d'une culture et propositions d'évolution

> Rédigé le 13/12/2026 sur la branche `design/impeccable` (commit `d1f6c34`).
> Tout ce qui suit est **lu dans le code**, sauf mention contraire ; rien n'a été vérifié à l'écran
> ni sur la base de dev. Les points à vérifier sont marqués **[à vérifier]**.
> Déclencheur : une fin de culture de pâtisson notée le 13/12 a fait disparaître la culture de tous
> les écrans, sauf le Journal (annexe A).
> **Maquettes Claude Design de l'ÉPIC 22** (vue Saison, carte bilan et carnet, etc.) :
> <https://claude.ai/artifact/FEdKe9v7XeZTVyy5QHLWWL#artboard-fa22f18b7f45>

---

## 0. En bref

1. **L'application sait suivre une culture du semis à la récolte, mais pas après.** Une fin de
   culture la sort du Plan, de Cultures, des Stocks, du Tableau de bord et de sa fiche. Il ne reste
   que le Journal, qui est une liste de gestes et non un bilan.
2. **La cause est architecturale, pas visuelle.** L'application n'a pas d'objet « culture » :
   chaque écran la reconstitue à partir des gestes, et toutes ces lectures sont des lectures
   *d'occupation à une date* (« qu'y a-t-il en terre ? »). Aucune lecture ne répond à
   « qu'ai-je cultivé cette saison, et qu'est-ce que ça a donné ? ».
3. **La « saison » n'existe nulle part** : le stock cumule toutes les années, le rendement suit
   l'année civile, et les étapes ne remontent qu'à 365 jours.
4. **Une fin de culture est comptée comme une perte.** Les 4 pâtissons arrivés au bout de leur
   cycle figurent dans la tuile « pertes » des Stocks et dans les statistiques du compagnon.
5. **Proposition** : un service de lecture `bilan_saison` qui reconstitue chaque **culture de
   saison** (une série identifiée, de son origine à sa fin), une vue **Saison** qui remplace Stocks
   avec trois niveaux de lecture (synthèse → carte bilan → carnet complet), des accès garantis
   depuis tous les écrans, puis des conseils du compagnon calculés sur ce bilan.
6. **Sans migration au départ** : le rattachement des récoltes et des fins à leur culture se fait
   par une colonne qui existe déjà (`source_evenement_ids`). Une table dédiée reste une option si la
   mesure le justifie.

Huit décisions sont attendues (§ 7) avant le découpage fonctionnel complet.

---

## 1. Périmètre et méthode

- **Périmètre** : tout ce qui touche une culture de son origine (semis, achat de plant) à sa fin
  (fin de culture, récolte terminale, perte totale), en pépinière comme en pleine terre ; les écrans,
  l'API, les capacités du compagnon et le bot qui en rendent compte.
- **Hors périmètre** : le référentiel agronomique, la confiance avant semis, la météo, le pilotage LLM.
- **Méthode** : lecture ciblée des modules (§ 2.3), recoupée avec l'export réel des gestes de pâtisson
  du potager 1 (annexe A).

---

## 2. Le cycle de vie d'une culture aujourd'hui

### 2.1 Les gestes

Une seule table de faits : `evenements` (`database/models.py:209`). Chaque geste est une ligne ;
`type_action` prend 22 valeurs (`utils/actions.py`).

| Moment | Gestes | Lien enregistré vers l'amont |
|---|---|---|
| Origine | `semis` (pépinière ou pleine terre, `contexte_semis`), `plantation` (plant acheté ou issu d'un lot) | plantation → godet(s) par `source_evenement_ids` (texte « 12;15 ») |
| Pépinière | `levee` (`levee_terminee`), `mise_en_godet`, `deplacement`, `perte_godet`, `vendu`, `cloture_lot` | godet → semis par `origine_graines_id` ; lot par `numero_lot` |
| Vie en terre | `arrosage`, `desherbage`, `binage`, `paillage`, `amendement`, `taille`, `tuteurage`, `traitement`, `protection`, `eclaircie`, `observation` | **aucun** : parcelle + culture + variété |
| Production | `recolte` (poids ou pièces) | **aucun** |
| Fin | `perte`, `fin_culture` | **aucun** |

Seule la chaîne **semis → godet → plantation** est écrite. Tout ce qui suit la plantation
(récoltes, pertes, fin, soins, notes) est rapproché **après coup**, par parcelle, nom de culture,
variété et date.

### 2.2 Comment l'application reconstitue une culture

Il n'existe ni entité « culture en place » ni entité « saison ». Trois reconstitutions coexistent :

| Reconstitution | Où | Clé | Horizon | Sert à |
|---|---|---|---|---|
| **Stock par culture** | `utils/stock.calcul_stock_cultures` | nom de culture (toutes parcelles, toutes variétés) | **toute l'histoire** du potager | `/stats`, bot `/stats`, compagnon `voir_statistiques` |
| **Occupation** | `utils/parcelles.calcul_occupation_parcelles` | (culture, variété, parcelle, unité) | toute l'histoire, moins les lignes terminées | `GET /plan`, Stocks, Cultures, Tableau de bord |
| **Séries et étapes** | `recalage_calendrier.lire_tuiles` / `serie_retenue`, `etapes_culture.etapes_du_plan` | tuile (parcelle, culture, variété) ; série = son geste d'origine (`serie_id`) | 365 j pour les séries, 730 j de gestes lus, 60 j pour « à libérer » | étapes, phase, projection, « à libérer » |

La troisième est la plus proche d'un objet « culture » : une **série** a un identifiant stable
(l'id de son geste d'origine), une origine chaînée, des récoltes rattachées et des étapes validées
(US-320). Mais elle n'est calculée que pour ce qui est **en place** ou **à libérer**.

### 2.3 Ce que chaque écran lit

| Écran | Lecture | Ce qu'il montre d'une culture | Une culture terminée y est-elle ? |
|---|---|---|---|
| Tableau de bord | `GET /plan` (tâches du jour), `/meteo`, `/historique` | à faire, récoltes possibles, notes | Non (sauf « à libérer » 60 j, si soldée **sans** fin) |
| Plan | `GET /plan`, `/plan/suivi` | lignes en place, étapes, suivi | Non |
| Cultures › Au potager | `GET /cultures/vue` + plan | cartes par étape, groupe « Terminé · rang à libérer » | Seulement « à libérer » |
| Fiche commune | `/plan/suivi` (404 si plus en place), `/historique` filtré | étapes, origine, récolte cumulée, carnet | Non : « Pas encore placé » |
| Pépinière › Lots | `GET /pepiniere/lots` | **journal de saison** des lots : En cours / À régler / Terminés (US-242) | **Oui, pour les lots** |
| Stocks | `GET /plan` + `/stats/varietes` + `/stats/rendement` × 3 ans | lignes en terre par parcelle, 4 chiffres, « Comparer les saisons » | Non (sauf ses kg dans la comparaison) |
| Statistiques | `/stats/rendement`, `/stats/activite`, météo | rendement mensuel en kg, activité | Ses kg seulement |
| Journal | `GET /historique` | tous les gestes | Oui, geste par geste |

---

## 3. Constats

Classés par gravité. **Critique** : le jardinier perd l'accès à une information. **Majeur** : une
information affichée est fausse ou trompeuse. **Mineur** : défaut local.

### 3.1 Critique — une culture terminée disparaît de toutes les vues de synthèse

Le chemin, geste par geste :

1. `fin_culture` est écrit (`evenements.preparer_fin_culture`).
2. `calcul_occupation_parcelles` écarte tout geste antérieur à la fin sur la même ligne
   (`_terminee`, `utils/parcelles.py:1049`) : la ligne sort de `GET /plan`.
3. `etapes_du_plan` ne garde une ligne hors du plan que si elle est soldée **sans** fin de culture
   (`etapes_culture.py:340`) : une culture terminée proprement n'est même pas « à libérer ».
4. Stocks (`lignesDeStock`) et Cultures lisent `GET /plan` : la culture n'y est plus.
5. La fiche commune cherche la culture dans le plan (`resoudreSelection`) puis appelle `/plan/suivi`,
   qui renvoie 404 si elle n'est plus en place (`suivi_culture.py:265`). La fiche affiche
   « Pas encore placé », ce qui est faux.

**Effet** : plus on tient son carnet correctement (en notant les fins), moins on voit son potager.
C'est l'inverse de l'objectif d'US-320.

### 3.2 Critique — la saison n'existe pas

- `calcul_stock_cultures` additionne plantations, pertes et récoltes **depuis le premier geste du
  potager**, par nom de culture. Les tomates de 2025 et de 2026 forment une seule ligne.
- Le rendement (`calcul_rendement_mensuel`) suit l'**année civile** : un ail planté en octobre 2026
  et récolté en juillet 2027 a son origine et sa récolte dans deux « saisons » différentes.
- La rotation définit déjà une **campagne = année de la date du geste** (`rotation._campagne`),
  une troisième définition implicite.
- Le menu du bot annonce `/stats` comme « Bilan chiffré de la saison »
  (`menu_commandes.py:101`) ; le calcul porte sur toutes les saisons.
- **[à vérifier]** Les cultures reproductrices plantées avant US-320 (12/11/2026) et jamais
  closes gardent un stock positif : elles devraient encore figurer au Plan. À contrôler sur la
  base de dev.

### 3.3 Majeur — une fin de culture est comptée comme une perte

`ACTIONS_RETRAIT_PIEDS = ("perte", "fin_culture")` (`utils/stock.py:47`) alimente
`plants_perdus`. C'est juste pour le calcul des pieds restants, faux pour tout ce qui l'affiche :

- la tuile « perdues » des Stocks (`quatreChiffres`, `stocksSocle.js:152`) ;
- la ligne « perdu N » du bot `/stats` (`utils/stock.py:392`) ;
- `pieds_perdus` de la capacité `voir_statistiques`, donc les bilans du compagnon ;
- les réponses chiffrées (`reponses_chiffrees.py:890`).

Pour le pâtisson : 4 pieds « perdus » alors qu'aucun pied en terre n'a été perdu.

### 3.4 Majeur — le rattachement d'une récolte ou d'une fin à sa culture est deviné

- Une récolte sans parcelle ne va à une culture que si celle-ci n'est en place que sur **une**
  parcelle (`lire_tuiles`, `recalage_calendrier.py:743`) ; sinon elle n'est rattachée à aucune série.
- Une récolte sans variété est répartie **au prorata** des pieds plantés entre les lignes
  (`_perte_pour_groupe`, `utils/parcelles.py:1241`).
- La fin de culture est indexée par **nom** de parcelle et non par son identifiant
  (`fins_ligne`, `utils/parcelles.py:1045`).
- Deux séries successives sur la même ligne (salades échelonnées) se départagent par la date
  seulement (`rattacher_recoltes`).

Un bilan par culture construit sur ces rapprochements serait **juste en moyenne et faux au cas
par cas**, exactement ce qu'un jardinier vérifie en premier.

### 3.5 Majeur — l'écran Stocks ne parle ni de stock ni de bilan

Depuis la décision du 25/11, Stocks liste les cultures **en terre**, par parcelle, à partir de
`GET /plan`. C'est la même information que Plan et Cultures › Au potager, avec une autre mise en
page. Le seul élément qui lui soit propre est « Comparer les saisons » (des kg par année et par
culture). Le nom promet autre chose (graines, récoltes conservées) et le sous-titre de navigation
dit « Toutes les cultures de la saison », ce que l'écran ne tient pas.

### 3.6 Majeur — aucun indicateur de réussite

Les données existent, aucun écran ne les relie :

| Indicateur | Données disponibles | Calculé aujourd'hui |
|---|---|---|
| Graines semées → levées → godets → plantés | semis, levée, godet, plantation (chaînés) | Seulement par lot (Pépinière), jamais jusqu'à la récolte |
| Rendement par pied, par m², par mètre de rang | récoltes, pieds, `rang_longueur_m`, `superficie_m2` | Non |
| Durée réelle (semis → 1re récolte, → fin) contre calendrier | dates + `projeter_serie` | Seulement en cours de culture |
| Pertes par moment (pépinière, en terre) et par motif | `perte_godet`, `perte`, commentaire | Mélangées avec les fins (§ 3.3) |
| Récoltes en pièces ou en bottes | `recolte` hors kg | **Exclues** de tous les bilans (choix US-036 justifié pour les kg, mais rien ne les montre à part) |

### 3.7 Majeur — le compagnon ne peut pas faire un bilan juste

- Le guide MCP « Bilan de saison d'une culture » (`mcp/guides.py:109`) fait appeler
  `voir_statistiques` (toutes saisons, fins comptées en pertes) puis `consulter_carnet`
  (12 mois au plus par appel). Le bilan produit mélange les saisons.
- Aucune capacité ne rend une culture de saison, ses chiffres et son déroulé.
- US-248 (classement des récoltes) ne porte que sur les kg.

### 3.8 Mineurs

- **Fiche ouverte depuis le Journal** : un geste du pâtisson terminé ouvre le pâtisson **encore en
  place sur l'autre parcelle** (`resoudreSelection` se replie sur « la même culture ailleurs »).
  Son carnet est filtré sur cette autre parcelle : la récolte de 2 kg n'y figure pas.
- **Semis en pleine terre** : leurs lignes d'occupation ne sont diminuées ni par les récoltes ni par
  les pertes (`utils/parcelles.py:1299`), seulement par une fin de culture **[à vérifier par un test]**.
- **Statistiques** (`Stats.jsx`, 836 lignes, styles en ligne) n'est pas passé sur le socle commun.
- **Onglet « Rotation · à venir »** du Plan désactivé, alors que `rotation.historique_du_plan`
  rend déjà quatre campagnes par parcelle.
- **Fin notée tard** : la fin du pâtisson est notée le 13/12, quatre mois après la dernière récolte.
  Rien ne le signale, et la durée de culture calculée sera fausse.

### 3.9 Atouts à réutiliser

| Atout | Où | Usage dans la proposition |
|---|---|---|
| Règle des temps (`date_ref`) sur toutes les lectures | US-030 | « État à date » de la saison, revoir le potager au 1er août |
| **Journal de saison des lots** (En cours / À régler / Terminés, bilan des lots) | US-242, `lib/lotsJournal.js` | Patron direct de la vue Saison : même filtre, même vocabulaire |
| Séries et `serie_id` | `recalage_calendrier.serie_retenue` | Identifiant de la culture de saison |
| Étapes validées avec date et source | US-320, `etapes_de_serie` | Frise de la carte bilan, sans nouvelle règle |
| Chaînage semis → godet → plantation | US-029, US-065 | Entonnoir graines → plants → récolte |
| Demande d'origine par boutons quand elle est ambiguë | US-241, `controler_origine_sortie` | Patron du rattachement d'une récolte à sa culture (§ 5.3) |
| Fiche commune, carnet, panneau partagé | US-355, `CarnetCulture.jsx` | Niveaux 2 et 3 |
| Historique de rotation par parcelle | US-231 | Vue « par parcelle » de la saison |
| Périodes en français (« l'an dernier », « cet hiver ») | `reponses_chiffrees.Periode` | Questions de bilan au compagnon et au bot |

---

## 4. Principes directeurs

Ce qui ne change pas dans l'esprit de l'application :

1. **Les gestes restent la seule source.** Le bilan est recalculé à la demande ; aucune valeur
   n'est saisie à la main dans le bilan.
2. **Une seule vérité, calculée côté serveur.** Le Tableau de bord, la vue Saison, la fiche, le bot
   et le compagnon lisent le même service. L'écran ne déduit rien.
3. **Aucun chiffre produit par un modèle.** Le compagnon formule ; les chiffres viennent du service,
   les conseils agronomiques du corpus relu.
4. **Le vocabulaire du jardinier** : « saison », « culture », « terminée », « à clore », « récolté »,
   « par pied ». Pas de « série », « tuile » ni « campagne » à l'écran.
5. **Une information en deux appuis au plus** depuis l'accueil ; le bilan d'une culture en trois.
6. **Amateur d'abord, expérimenté ensuite** : une synthèse lisible d'un coup d'œil, le détail à la
   demande (dépliage, carte, carnet), jamais l'inverse.
7. **Un oubli ne fausse pas le bilan sans le dire** : une donnée manquante est nommée (« fin non
   notée », « récolte sans poids ») plutôt qu'estimée.

---

## 5. Proposition d'architecture

### 5.1 Le concept central : la culture de saison

Une **culture de saison** est le passage d'une culture (et d'une variété) sur une parcelle, de son
origine à sa fin. C'est la série qui existe déjà dans `recalage_calendrier`, rendue visible et
étendue à toute l'histoire.

| Attribut | Source |
|---|---|
| `id` | id du geste d'origine (= `serie_id` actuel) |
| culture, variété, famille | geste d'origine, `familles_par_culture` |
| parcelle(s) | plantation(s) de la série ; plusieurs si un même lot est planté sur deux parcelles (cas du pâtisson) |
| origine | lot de pépinière (n°), semis direct, plant acheté |
| début, fin | origine ; fin de culture, récolte terminale ou perte totale |
| statut | **en cours**, **à clore** (soldée ou sans geste depuis longtemps, sans fin notée), **terminée** |
| étapes | `etapes_de_serie` (US-320), inchangé |
| chiffres | § 5.4 |
| signaux | données manquantes et écarts (§ 5.6) |

**Décision D1** : une culture de saison est-elle une **ligne par parcelle** (le pâtisson fait deux
cultures : planche centrale et parcelle 17) ou **une par lot** avec ses parcelles dedans ?
Recommandation : **une par parcelle**, regroupables par lot à l'affichage. C'est l'unité du Plan, de
la fin de culture et de la rotation.

### 5.2 Définir la saison

Trois définitions coexistent (§ 3.2). Proposition, à trancher (**D2**) :

- **Une culture appartient à toutes les saisons où elle a été en terre** (chevauchement) : un ail
  planté en octobre 2026 figure dans 2026 (en cours) et dans 2027 (terminé).
- **Les quantités se comptent à la date des gestes** : les kg de juillet 2027 sont dans 2027.
  C'est ce que fait déjà le rendement : aucun total existant ne change.
- La saison est l'**année civile** par défaut. Un début de saison au 1er septembre (pour les
  potagers d'hiver) reste une option.

### 5.3 Le rattachement des gestes à leur culture

C'est la condition d'un bilan juste (§ 3.4). Trois options :

| Option | Principe | Migration | Avantages | Limites |
|---|---|---|---|---|
| **A. Calculée** | Le service reconstitue les séries sur toute l'histoire, avec les règles actuelles | Non | Rien à écrire, rétroactif | Hérite des rapprochements devinés |
| **B. Écrite au geste** | À l'écriture d'une récolte, perte, fin, soin ou note, `evenements.py` renseigne `source_evenement_ids` avec l'id de la série. Ambiguë (deux parcelles, deux séries) : le bot et Gaston demandent par boutons, comme pour un lot réparti (US-241) | **Non** (colonne existante) | Juste au cas par cas ; même patron que la pépinière | Ne corrige pas le passé |
| **C. Table dédiée** | Table `cultures_saison` + `evenements.culture_saison_id`, statut et motif de fin écrits | Oui | Requêtes simples, statut figé | Une seconde vérité à maintenir ; contraire au principe 1 |

**Recommandation : A + B.** La lecture se fie d'abord au lien écrit (B), puis aux règles actuelles
(A) pour le passé et les gestes sans lien. Un bilan qui s'appuie sur un rapprochement le dit
(« récolte rattachée par la parcelle »). On ne passe à C que si la mesure de performance l'exige
(**D3**).

### 5.4 Le service `bilan_saison` (lecture seule)

Nouveau module `app/services/bilan_saison.py`, seul endroit où le bilan est calculé. Il réutilise
`lire_tuiles`, `construire_series`, `rattacher_recoltes` et `etapes_de_serie` en les élargissant :
toutes les séries de la saison, en place ou non, et pas seulement la « retenue ».

```
cultures_de_saison(db, ctx, saison, date_ref) -> list[CultureDeSaison]
synthese_de_saison(db, ctx, saison, date_ref) -> SyntheseSaison
culture_de_saison(db, ctx, id, date_ref)      -> CultureDeSaison + gestes
saisons_disponibles(db, ctx)                  -> list[int]
```

Chiffres d'une culture de saison :

| Groupe | Chiffres |
|---|---|
| Pépinière (si lot) | graines semées, levées, godets, perdus en pépinière, plantés ici / ailleurs |
| En terre | pieds plantés (ou surface semée), pieds perdus, pieds **terminés** (distincts des perdus) |
| Récolte | kg, pièces et bottes **à part**, nombre de récoltes, première et dernière |
| Rendement | kg par pied, par m² ou par mètre de rang, quand le dénominateur est connu ; sinon rien |
| Durées | origine → 1re récolte, → fin ; écart au calendrier recalé quand il existe |

Synthèse de saison : nombre de cultures par statut, kg récoltés, récoltes en pièces par culture,
classement des cultures, pertes par moment, comparaison à la saison précédente, liste « à clore ».

**Correctif préalable (lot 0)** : séparer `plants_perdus` de `plants_termines`. Le calcul des pieds
restants ne change pas ; seuls les libellés et les chiffres affichés changent.

### 5.5 L'API

| Route | Rend |
|---|---|
| `GET /saisons` | saisons qui ont des gestes, avec un résumé chacune (pour le sélecteur et la comparaison) |
| `GET /saisons/{annee}` | synthèse + cultures de saison (filtrables : statut, parcelle, famille, culture) |
| `GET /saisons/{annee}/cultures/{id}` | une culture de saison : chiffres, étapes, gestes, lot, signaux |
| `GET /plan/suivi?serie_id=` | la fiche commune d'une culture terminée (corrige § 3.1, point 5) |

Toutes acceptent `date_ref` et `potager_id` comme les autres lectures (règle des temps, potager
archivé).

### 5.6 L'interface : trois niveaux et des accès garantis

#### La vue « Saison » remplace « Stocks »

Même place dans la navigation (« Plus » sur mobile), nouveau nom et nouvelle icône. Ce que montrait
Stocks reste accessible : « En cours » de la vue Saison, et le Plan.

**Niveau 1 — la saison d'un coup d'œil** (vue Saison)

```
┌─────────────────────────────────────┐
│ Ma saison                 2025 [2026]│
│ Au 13 décembre                       │
├─────────────────────────────────────┤
│  38 kg        21 cultures   3 à clore│
│  récoltés     menées        ›        │
├─────────────────────────────────────┤
│ 🗨 Gaston : 3 cultures n'ont pas de  │
│ fin notée. Je les passe en revue ?   │
├─────────────────────────────────────┤
│ [En cours 5] [À clore 3] [Terminées 13] [Toutes] │
│ Par culture · par parcelle · par famille         │
├─────────────────────────────────────┤
│ 🎃 Pâtisson · année 2024   Terminé  │
│ Planche centrale · 6 juin → 13 déc   │
│ 4 pieds · 2 kg · 0,5 kg/pied       › │
│ 🎃 Pâtisson · année 2024   En cours │
│ Parcelle 17 · depuis le 10 juin      │
│ 3 pieds · aucune récolte notée     › │
└─────────────────────────────────────┘
```

- Le filtre reprend celui des Lots (US-242) : le jardinier le connaît déjà.
- « À clore » est en tête quand il n'est pas vide : c'est ce qui rend le bilan juste.
- Le sélecteur d'année ouvre les saisons passées ; la règle des temps donne l'état à une date.

**Niveau 2 — la carte bilan d'une culture** (panneau partagé : feuille sur mobile, panneau droit
sur ordinateur)

```
┌─────────────────────────────────────┐
│ Pâtisson · année 2024                │
│ Planche centrale · Lot n° 11 ›       │
├─────────────────────────────────────┤
│ Semé 1 avr ─ Planté 6 juin ─         │
│ 1re récolte 14 août ─ Terminé 13 déc │
├─────────────────────────────────────┤
│ Du lot n° 11 : 18 graines → 16 godets│
│ → 7 plantés (4 ici, 3 parcelle 17)   │
│ → 9 perdus en pépinière              │
├─────────────────────────────────────┤
│ 2 kg · 1 récolte · 0,5 kg par pied   │
│ 69 jours de la plantation à la 1re récolte │
├─────────────────────────────────────┤
│ ⚠ Fin notée 4 mois après la dernière │
│ récolte. Corriger la date ?          │
├─────────────────────────────────────┤
│ Carnet (9 gestes)                  › │
└─────────────────────────────────────┘
```

**Niveau 3 — le détail** : le carnet complet de la culture (`CarnetCulture` existant, sans filtre
de parcelle erroné), chaque geste ouvrant le Journal sur son jour ; la fiche du lot ; la parcelle au
Plan à la date de la culture.

**Comparer les saisons** reprend « Récoltes par saison » en l'élargissant : pièces à part,
rendement par pied, cultures présentes une année et pas l'autre.

#### Les accès garantis au bilan

| Depuis | Accès | Appuis |
|---|---|---|
| Tableau de bord | carte « Saison 2026 · 38 kg · 3 à clore › » (**D4** : une 5e section, contre la décision D11 qui fige quatre sections) | 1 |
| Navigation | entrée « Saison » (Plus sur mobile ; **D5** : la barre principale ?) | 1 à 2 |
| Cultures › Au potager | pied de liste « 13 cultures terminées cette saison › » | 1 |
| Fiche commune | « Voir le bilan » sur une culture terminée ou en récolte | 1 |
| Journal | un geste d'une culture terminée ouvre sa carte bilan (et non la même culture ailleurs) | 1 |
| Plan, détail de parcelle | « Cette saison sur cette parcelle » (et l'onglet Rotation réactivé, plus tard) | 1 à 2 |
| Gaston, bot, assistant IA | « bilan de mes pâtissons », « qu'est-ce qui a le mieux marché cette année ? » → réponse + lien vers la carte | 1 |
| Après une fin de culture | la confirmation propose « Voir le bilan » | 1 |

### 5.7 Les conseils du compagnon

Deux étages, pour rester dans les règles G2 (aucune règle sur une phrase, aucun chiffre du modèle) :

1. **Des signaux calculés** par `bilan_saison`, sans modèle :

   | Signal | Exemple (pâtisson) |
   |---|---|
   | Culture sans fin notée, plus rien depuis N jours | parcelle 17 : planté le 10/06, aucun geste depuis |
   | Fin notée longtemps après la dernière récolte | 4 mois d'écart : date réelle ? |
   | Pertes en pépinière élevées pour un lot | 9 godets perdus sur 16 |
   | Récolte sans poids, sans parcelle ou sans variété | rattachement deviné |
   | Écart au calendrier recalé | 1re récolte plus tôt ou plus tard que prévu |
   | Comparaison à la saison précédente | rendement par pied en hausse ou en baisse |
   | Rotation | même famille sur la parcelle deux saisons de suite (règle US-231 existante) |

2. **Une formulation par le compagnon** : une capacité `voir_bilan_saison` (registre neutre,
   exposée à la PWA, au bot et au MCP) rend les chiffres et les signaux ; le compagnon les met en
   phrases et va chercher le conseil agronomique dans le corpus relu (US-140). Le guide MCP
   « Bilan de saison d'une culture » est réécrit pour l'appeler.

Messages spontanés possibles (avec le veilleur, US-266) : en fin de saison, « 3 cultures n'ont pas
de fin notée » ; à la dernière récolte d'une culture végétative, « Je note la fin de culture ? ».

### 5.8 La clôture de saison assistée

Les cultures plantées avant US-320 n'ont jamais eu de fin de culture **[à vérifier]**, et une fin
s'oublie facilement. Sans clôture, le bilan reste plein de cultures « en cours » qui n'existent
plus. Proposition : depuis « À clore », un parcours qui liste ces cultures, propose une date
(dernière récolte ou dernier geste) et note les fins **en une confirmation**, culture par culture
ou en lot. Gaston peut le lancer à partir de novembre.

### 5.9 La réponse du bilan : liens en place et résumé parlé (ajout du 23/12, US-378)

Constat après essai de la clôture : les liens du bilan sont regroupés sous la réponse, loin de la
partie qu'ils concernent, et la lecture à voix haute est plafonnée à 300 caractères (résumé parlé,
US-303), avec une coupure du texte en repli, peu adaptée à un bilan en listes **[à vérifier sur les
essais]**. Comme l'application rédige elle-même le bilan :

1. **Liens en place** dans le compagnon de la PWA : la saison sous les cultures, la revue sous « À
   compléter dans le carnet », et le bilan d'une culture sur sa ligne de « À regarder ».
2. **Résumé parlé écrit par l'application** à partir des mêmes chiffres, en phrases complètes, sans
   appel au modèle, terminé par « Le détail est à l'écran. ».

Telegram et les assistants IA ne changent pas. Aucune règle sur la formulation d'une question (G2).

3. **Note personnelle à la clôture** : un champ facultatif par ligne cochée, affiché à la demande,
   qui complète le mot automatique dans le commentaire de la fin de culture (sans migration).

---

## 6. Découpage proposé

Les identifiants S1…S13, repris dans le reste de ce document, correspondent aux US-363 à US-375 de
`backlog/` (tickets Jira pas encore créés).

| Lot | Id | US | Titre | Points | Modèle | Effort |
|---|---|---|---|---|---|---|
| 0 · Vérité | S1 | [US-363](../../backlog/US-363_fin-culture-pas-une-perte.md) | Une fin de culture n'est plus une perte (`plants_termines`, libellés Stocks, bot, compagnon) | 3 | Sonnet | moyen |
| 0 | S2 | [US-364](../../backlog/US-364_rattacher-gestes-a-leur-culture.md) | Rattacher récoltes, pertes, fins et notes à leur culture à l'écriture, demander si ambigu (option B) | 5 | Opus | élevé |
| 0 | S3 | [US-365](../../backlog/US-365_fiche-culture-terminee.md) | Ouvrir la fiche d'une culture terminée (`/plan/suivi?serie_id`, Journal, fiche) | 3 | Sonnet | moyen |
| 1 · Service | S4 | [US-366](../../backlog/US-366_service-bilan-saison.md) | Définition de la saison + service `bilan_saison` (séries sur toute l'histoire, chiffres, statuts) | 5 | Opus | élevé |
| 1 | S4b | [US-377](../../backlog/US-377_statut-vivace-bilan.md) | Statut `vivace` dans le bilan : jamais « à clore » sans fin notée, mention du référentiel complétée (ajout du 18/12, option B) | 2 | Sonnet | moyen |
| 1 | S5 | [US-367](../../backlog/US-367_routes-saisons.md) | Routes `/saisons`, `/saisons/{annee}`, `/saisons/{annee}/cultures/{id}` | 3 | Sonnet | bas |
| 2 · Écrans | S6 | [US-368](../../backlog/US-368_vue-saison-remplace-stocks.md) | Vue Saison (remplace Stocks) : chiffres, filtre, groupements, sélecteur d'année | 8 | Sonnet | moyen |
| 2 | S7 | [US-369](../../backlog/US-369_carte-bilan-culture.md) | Carte bilan d'une culture (niveau 2) et carnet complet (niveau 3) | 5 | Sonnet | moyen |
| 2 | S8 | [US-370](../../backlog/US-370_comparer-les-saisons.md) | Comparer les saisons (pièces à part, par pied, présence) | 3 | Sonnet | bas |
| 2 | S9 | [US-371](../../backlog/US-371_acces-garantis-bilan.md) | Accès garantis : Tableau de bord, Cultures, Journal, fiche, parcelle, après une fin | 3 | Sonnet | bas |
| 3 · Compagnon | S10 | [US-372](../../backlog/US-372_capacite-bilan-saison-bot.md) | Capacité `voir_bilan_saison`, guide MCP réécrit, `/bilan` au bot | 3 | Sonnet | moyen |
| 3 | S11 | [US-373](../../backlog/US-373_signaux-conseils-bilan.md) | Signaux de bilan et conseils (veilleur, Mot de Gaston, corpus) | 5 | Sonnet | moyen |
| 3 | S12 | [US-374](../../backlog/US-374_cloture-saison-assistee.md) | Clôture de saison assistée (« À clore ») | 5 | Sonnet | moyen |
| 3 | S14 | [US-378](../../backlog/US-378_bilan-liens-et-resume-parle.md) | Liens placés dans la réponse du bilan, résumé parlé écrit par l'application, note personnelle à la clôture (ajouts du 23/12) | 5 | Sonnet | moyen |
| Transverse | S13 | [US-375](../../backlog/US-375_documentation-bilan-saison.md) | Fiches `doc_app`, guide utilisateur, aide de la vue, questions de mesure | 2 | Haiku | bas |
| | | | **Total** | **60** | | |

**Ordre** : lot 0 d'abord (il rend justes les écrans existants et ne dépend de rien), puis S4 avant
toute interface. S4b (US-377, ajoutée le 18/12) se livre après S4 et avant S5, pour que les routes
exposent le statut `vivace` dès leur première version. S6 à S9 peuvent avancer en parallèle de S10 à S12 une fois S5 livré.
S14 (US-378, ajoutée le 23/12) se livre après S12 et avant S13, pour que la documentation couvre son comportement.

**Synthèse de production** : Opus n'est requis que pour S2 et S4, où se jouent les règles de
rattachement et de série ; le reste relève de Sonnet. Fable n'est pas requis.

---

## 7. Décisions attendues du porteur

| # | Question | Recommandation |
|---|---|---|
| D1 | Une culture de saison = une ligne par parcelle, ou une par lot ? | Par parcelle, regroupable par lot |
| D2 | Définition de la saison | Année civile, présence par chevauchement, quantités à la date des gestes |
| D3 | Rattachement : calculé, écrit au geste, ou table dédiée ? | Écrit au geste (sans migration) + calcul pour le passé |
| D4 | Une 5e section « Saison » au Tableau de bord (revient sur D11) ? | Oui : c'est l'accès garanti en un appui |
| D5 | « Saison » dans la barre basse mobile, à la place de Pépinière ou dans « Plus » ? | Dans « Plus », la carte du Tableau de bord suffit |
| D6 | Que devient le contenu actuel de Stocks (lignes en terre par parcelle) ? | Remplacé par le filtre « En cours » ; pas d'écran en double |
| D7 | Le seuil « à clore » (jours sans geste) | 30 jours après la dernière récolte d'une végétative, 60 sinon, à mesurer |
| D8 | Le passé : clôture assistée proposée une fois à tous les potagers existants ? | Oui, au premier affichage de la vue Saison |

**Décision du porteur (13/12/2026)** : les huit recommandations sont retenues telles quelles. Les US
S1 → S13 sont devenues US-363 → US-375 dans `backlog/`.

---

## 8. Risques et règles à tenir

- **Corpus `doc_app` (US-099)** : les fiches `statistiques-et-bilans.md`, `stock-plants-calcul.md`,
  `recoltes-et-pertes.md` et `parcelles-et-plan.md` deviennent fausses dès S1 et S6 ; elles changent
  dans le même commit, puis le corpus est réingéré.
- **Compagnon (règles G2)** : aucune phrase du jeu d'évaluation dans les tests, aucun appel payant
  sans accord ; les conseils passent par une capacité, jamais par une réponse écrite déclenchée
  par une formulation.
- **Performance** : S4 lit toute l'histoire d'un potager. Mesurer sur le potager le plus chargé
  avant S6 ; la table dédiée (option C) n'entre que si la mesure l'impose.
- **Multi-potager** : toutes les lectures passent par `ctx.potager_id` et `tenant_scope`.
- **Rétrocompatibilité** : `/stats`, `/stats/varietes` et `/stats/rendement` gardent leurs clés ;
  S1 ajoute `plants_termines` sans retirer `plants_perdus`.
- **Mobile 375 px** et container queries pour la carte bilan, qui vit dans plusieurs contextes.

---

## Annexe A — Le pâtisson 2026, cas réel

Export des gestes du potager 1, variété « année 2024 » :

| Date | Geste | Parcelle | Quantité | Lien |
|---|---|---|---|---|
| 01/04 | semis | pépinière (19) | 18 graines | lot n° 11 |
| 02/05 | mise en godet | pépinière (19) | 16 plants | → semis 43 |
| 06/06 | plantation | planche centrale (16) | 4 plants | → godet 124 |
| 10/06 | plantation | parcelle 17 | 3 plants | → godet 124 |
| 15/06 | perte en pépinière | pépinière (19) | 9 plants | aucun |
| 14/08 | récolte | planche centrale (16) | 2 kg | **aucun** |
| 19/08 | clôture du lot | — | 2 graines soldées | → semis 43 |
| 13/12 | observation | planche centrale (16) | « un vrai régal farci » | **aucun** |
| 13/12 | fin de culture | planche centrale (16) | 4 plants | **aucun** |

**Ce que montre l'application aujourd'hui** (lu dans le code) :

| Écran | Ce qu'il montre |
|---|---|
| Plan, Cultures | 3 pâtissons sur la parcelle 17 ; plus rien sur la planche centrale |
| Stocks | une ligne (parcelle 17, 3 plants) ; tuile « perdues » augmentée de 4 |
| Récoltes par saison | 2026 · pâtisson · 2 kg |
| Fiche ouverte depuis le Journal | le pâtisson de la parcelle 17, carnet filtré sur cette parcelle : ni la récolte ni la note |
| Journal | les 9 gestes, sans lien entre eux |

**Ce que montrerait la carte bilan** : l'entonnoir 18 graines → 16 godets (89 %) → 7 plantés,
9 perdus en pépinière ; sur la planche centrale, 4 pieds, 2 kg, 0,5 kg par pied, 69 jours de la
plantation à la première récolte ; la note « un vrai régal farci » ; deux signaux : la fin notée
4 mois après la dernière récolte, et 3 pieds sur la parcelle 17 sans récolte ni fin notées.
