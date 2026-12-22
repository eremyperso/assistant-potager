# Calendrier cultural — US-068, US-069, US-070, US-177, US-178, US-180, US-183, US-213, US-279

## Calendrier cultural et zone climatique [US-068]

Quand semer (en pépinière / en pleine terre), quand récolter, et dans combien
de jours la culture lève ou se récolte — lu à ZÉRO jeton, corrigeable au bot.

```bash
psql -d potager -f migrations/migration_v46.sql
```

```
/calendrier <culture>
/calendrier zone [oceanique|continental|mediterraneen|montagnard|auto]
/calendrier fenetre <culture> [itinéraire] <pepiniere|pleine_terre|plantation|recolte> <mars-mai|aucune>
/calendrier duree <culture> [itinéraire] <levee|recolte|repiquage> <10|70-90|vivace|aucune>
GET /cultures/{culture}/calendrier   (forme de lecture pour US-060 / US-070 / Lot E)
```

Tout est aussi DICTABLE (US-172) : « quand semer les tomates ? », « passe mon
potager en zone méditerranéenne », « délai de levée des carottes : 14 à 21 jours ».
« Plantation » se tranche par la VALEUR (CA29) : des mois corrigent la fenêtre
(« plantation des poireaux : juin-juillet »), des jours la durée `repiquage`
(« délai avant plantation des tomates : 42 à 56 jours ») ; sinon rien n'est deviné.

⚠️ Frontière avec US-096 portée par la règle `calendrier_quand` de
`interpreteur_commandes` : verbe à l'INFINITIF exigé — « quand ai-je semé les
tomates ? » reste une question sur le journal du potager.

Le modèle — `app/services/calendrier_cultural.py` (seul point de lecture/écriture) :

| Table | Rôle |
|---|---|
| `itineraire_cultural` | une CONDUITE (« standard », « culture d'hiver ») de la culture, ou d'une de ses VARIÉTÉS (US-376) |
| `fenetre_culturale` | une par (itinéraire, zone, phase), au mois ; absente = vide |
| `duree_culturale` | une par (itinéraire, étape), en jours ou mention libre, COMMUNE à toutes les zones (physiologie, pas latitude) |

⚠️ Trois décisions à ne pas rouvrir sans rouvrir l'US :

- **ZONE** : `potagers.zone_climatique` ne porte que le CHOIX du jardinier. Sans
  choix, la zone se DÉDUIT de la localisation À LA LECTURE
  (`zone_depuis_localisation` : règle grossière, déclarée), puis
  `CALENDRIER_ZONE_DEFAUT` (`app/config.py`, `oceanique`). Aucun backfill SQL
  de la zone : une seconde règle divergerait.
  [US-193] La règle lit aussi `potagers.altitude` (migration v48) : au-delà de
  `CALENDRIER_SEUIL_MONTAGNARD_M` (700) → montagnard ; sinon sud de 44,7° N et
  est de 2,8° E → méditerranéen ; est de 3,8° E → continental ; sinon
  océanique. Limites calées sur le tableau de villes d'US-193 / CA5
  (`tests/test_us193_zone_altitude.py`), en penchant vers le plus froid. Sans
  altitude, jamais « montagnard ». L'altitude arrive avec la ville
  (`elevation` d'Open-Meteo dans `VilleSearch.jsx`) et change AVEC les
  coordonnées (`modifier_potager`) ; les potagers déjà localisés la reçoivent
  par `tools/renseigner_altitude_potagers.py`, lancé après les migrations.
- **CORRECTION** : TOUJOURS locale au potager (CA11). La première correction COPIE
  l'itinéraire partagé en itinéraire personnalisé (`potager_id` non nul) qui
  le remplace pour ce potager. `culture_config.nom` étant UNIQUE, la
  convention « fiche personnalisée » s'applique sur les tables du calendrier,
  pas sur `culture_config`. L'import n'écrit que du PARTAGÉ : il ne peut pas
  écraser une correction, par construction (CA9). [US-279] Seul le jardinier
  peut reprendre le référentiel, par `/calendrier maj` : sa copie est alors
  SUPPRIMÉE, jamais fusionnée (voir la section dédiée plus bas).
- **HONNÊTETÉ** : aucune fenêtre empruntée à une zone voisine, aucune durée
  moyenne, jamais une date calculée (CA4, CA13). Sans donnée : frise vide,
  durée « — ».

### Pré-remplissage (CA9) — le calendrier du commerce est une œuvre protégée

- **DURÉES** : Wind River Greens (CC BY 4.0), bloc `cultures_calendriers` du
  manifeste existant — levée ; récolte en pleine terre SEULEMENT
  (`days_to_harvest` compte depuis la plantation pour ce qui est élevé à l'abri) ;
  repiquage depuis « start indoors N-M weeks ».
- **FENÊTRES** : même source, même bloc, lues dans `planting_calendar.csv`
  (identique au tag v1.0.0, extrait aux cultivars du périmètre).
  TOUT `culture_config` retrouvé dans la source (`APPARIEMENTS_CALENDRIER`,
  le particulier avant le général ; `ALIAS_CALENDRIER` : salade = laitue) :
  336 fenêtres (dont 64 de plantation) et 45 durées sur 33 cultures.
  Attributs et associations restent sur les dix d'`APPARIEMENTS`.
  Couverture détaillée et motifs d'exclusion : `wind_river_greens/SOURCE.md`.
- **PLANTATION** (amendement d'US-068 du 15/09/2026) : quatrième phase, mise en
  place DÉFINITIVE, lue dans `outdoor_transplant_*` — JAMAIS déduite
  du semis en pépinière + délai de repiquage, et jamais un indice de
  pépinière pour la proposition de contexte d'US-069. Portée par 16
  cultures (dont la fraise, plantation seule) ; les autres se plantent
  au gabarit de rédaction interne ou au bot, ou se sèment en place.

```bash
python tools/adapter_wind_river.py
python tools/importer_referentiel.py data/referentiel/cultures_redaction_interne.json
```

⚠️ Deux choses à savoir avant de toucher aux fenêtres :

- La source est en zones USDA. `adaptateur_wind_river.ZONE_USDA_PAR_ZONE`
  (océanique ← 7, continental ← 6, méditerranéen ← 8, montagnard ← 4) est
  une DÉCISION calée sur la date de dernière gelée, pas une équivalence de
  rusticité (qui mettrait la Bretagne au calendrier du Texas). À valider.
- Le calendrier source est un GABARIT PAR CATÉGORIE (10 profils pour 91
  tomates), printemps seulement : aucun semis de fin d'été ni d'automne.
  Six règles de rejet dans `construire_fenetres` — plantation majoritaire
  (ail, échalote, pomme de terre, fraise, framboise, menthe : semis et récolte
  écartés, plantation gardée sauf fiche de plantation d'automne), jointure id +
  catégorie, fenêtre à cheval sur l'année (artefact), phase minoritaire,
  médiane basse, semis contredit par les fiches de la source (pépinière du
  cornichon et du fenouil). `fenetres_incompletes` liste les cultures dont les
  fiches parlent d'un semis d'automne que le calendrier ignore.

Gabarit de rédaction interne, livré VIDE, pour ce que la source ne couvre pas
(aucun chiffre produit par un modèle de langage) — une valeur déjà écrite par
wind_river_greens y est PRÉSERVÉE, jamais écrasée :

```bash
python tools/importer_referentiel.py data/referentiel/cultures_redaction_interne.json --dry-run
python tools/importer_referentiel.py data/referentiel/cultures_redaction_interne.json
```

[US-254] Ces manifestes (`cultures_redaction_interne.json`, fusion du 04/12/2026 des anciens manifestes calendrier, attributs et Wind River)
sont importés automatiquement à chaque déploiement dev et prod, selon
`data/referentiel/deploiement.json` : la commande manuelle ne sert plus qu'à un essai.

## Reprendre le référentiel après une correction [US-279]

Une copie personnalisée ne reçoit plus rien de l'import (CA9) : le jardinier
TIRE la mise à jour, l'import ne la pousse jamais.

```
/calendrier maj              — cultures en retard sur le référentiel, boutons par culture,
                               « Tout mettre à jour (N) » à partir de deux
/calendrier maj <culture>    — avant/après (zone du potager + durées),
                               ✅ Remplacer par le référentiel · 🔒 Garder ma version
```

Boutons `calmaj:` (`_calendrier_maj_cb`) : `v:<id>` détail, `r:<id>` remplacer,
`g:<id>` garder, `t` puis `T` tout remplacer, `x` annuler. L'id est celui de la
COPIE, revérifié contre `ctx.potager_id` à chaque clic (`_copie_du_contexte`).

⚠️ Trois décisions (28/10/2026), à ne pas rouvrir sans rouvrir l'US :

- **REMPLACER = SUPPRIMER LA COPIE** (fenêtres, durées, itinéraire) :
  `lire_calendrier` retombe sur le partagé, que le potager suit de nouveau
  jusqu'à sa prochaine correction (qui recopie la version courante). Jamais de
  fusion : aucune ligne « vidée volontairement » à distinguer d'une nouveauté.
  Tout ou rien sur plusieurs cultures (une transaction).
- **ÉCART = EMPREINTE** : `itineraire_cultural.empreinte_reference` (migration
  v63) retient le partagé copié (`_itineraire_personnalise`) ou gardé
  (`garder_version_locale`). Sans elle, une correction se confondrait avec une
  évolution du référentiel et le jardinier serait alerté en permanence.
  L'empreinte (`_empreinte`) porte sur les VALEURS, pas sur `source_id`. Copie
  d'avant v63 (NULL) : comparée valeur par valeur. Une copie identique au
  partagé, ou sans homologue partagé de même nom, n'est jamais listée.
- **INDICE PASSIF** : `/calendrier <culture>` ajoute une ligne quand un écart
  existe ; aucun message spontané (US-267 non livrée). Pas de dictée, pas
  d'écran frontend : `ecarts_referentiel` / `etat_mise_a_jour` sont la forme de
  lecture qu'une US ultérieure pourra exposer.

## Semis en pépinière ou en pleine terre [US-069]

Un semis porte sa FILIÈRE (`evenements.contexte_semis`) : dite dans la phrase
(« en pépinière », « en godets », « en pleine terre », « en place »), sinon
PROPOSÉE au récapitulatif du bot et adoptée par « Confirmer » — un seul geste.

```bash
psql -d potager -f migrations/migration_v47.sql
```

Un seul module — `app/services/contexte_semis.py` :

| Fonction | Rôle |
|---|---|
| `detecter_contexte` | ce qui est DIT, jamais deviné (« sous abri » n'y est pas) |
| `proposer_contexte` | deux indices et deux seulement : parcelle déclarée pépinière, puis un calendrier (US-068) qui ne connaît QU'UNE des deux fenêtres de semis. Sinon : sans contexte |
| `correction_contexte_seule` | « non, c'était en pépinière » se corrige SANS modèle |
| `semis_par_contexte` | trois totaux par culture et saison (`/stats`, `GET /stats`) |
| `fenetre_conseillee` | la fenêtre du référentiel qu'US-070 ancrera |

⚠️ Le contexte ne pilote AUCUN calcul de stock (CA8) : le stock se déduit
toujours de `parcelles.est_pepiniere`. Une parcelle ordinaire n'est pas non plus
un indice de pleine terre — un semis de pépinière est rattaché à une parcelle
comme tout événement.

⚠️ Pas d'interrogatoire (point de vigilance de l'US) : la proposition n'est faite
que pour une saisie d'UN geste ; une dictée multi-gestes s'enregistre sans
contexte non dit, corrigeable ensuite. La clé `contexte_semis` PRÉSENTE et vide
dans un item vaut « sans préciser » : la phrase n'est pas relue derrière ce choix.

## Calendrier recalé sur les événements réels [US-070]

Une culture EN PLACE se lit sur son propre calendrier : levée et première
récolte attendues depuis la date réelle du semis. Lecture seule, zéro jeton.

```
GET /plan/calendriers?culture=…&date_ref=YYYY-MM-DD   bloc `projections`
```

Un seul module — `app/services/recalage_calendrier.py` :

| Fonction | Rôle |
|---|---|
| `construire_series` / `semis_chaine` | séries : semis de la parcelle, ou chaînage plantation → godet → semis |
| `ancrer_serie` | [US-177] D'OÙ part la projection — règle à UN seul endroit : le SEMIS (durée `recolte`) prime toujours ; à défaut seulement, la PLANTATION (durée `plantation_recolte`) |
| `rattacher_recoltes` | [US-364] la série du lien écrit d'abord ; sans lien, plus ancienne série ouverte ; en végétatif la récolte CLÔT la série (CA6, CA10) |
| `projeter_serie` | fourchettes, état, mois de la frise (CA7) |

⚠️ Rien n'est deviné (CA11) : semis sans filière connue, durée `recolte` non
chiffrée, plantation sans `plantation_recolte`, ou culture sans référentiel →
`sans_recalage`, la tuile garde la frise CONSEILLÉE. Un semis dont la durée
manque n'emprunte JAMAIS celle de la plantation (US-177 / CA8). Un semis
chaîné à un godet vaut pépinière (même preuve que v47).

## Durée plantation → première récolte [US-177]

Quatrième étape de `duree_culturale` (`plantation_recolte`), aucune migration
(VARCHAR(20) sans CHECK). Portée par un itinéraire qui SE PLANTE seulement
(`calendrier_cultural._se_plante`) ; pré-remplie depuis `days_to_harvest` de
Wind River là où la source compte depuis la plantation (à l'abri, ou ce qui ne
se sème pas) — JAMAIS par soustraction de `repiquage` à `recolte`.

```
/calendrier duree <culture> plantation-recolte 60-80
« délai entre la plantation et la récolte des tomates : 60 à 80 jours »
```

⚠️ « plantation » SEUL reste l'alias de `repiquage` (semis → mise en place) :
la dictée d'US-177 exige les DEUX bornes, plantation ET récolte.

⚠️ Aucune écriture, aucun calcul de stock touché (CA13) — un test le vérifie.

## Délai semis → repiquage en godet [US-213]

Cinquième étape de `duree_culturale` (`semis_godet`), aucune migration
(VARCHAR(20) sans CHECK, comme US-177). C'est le passage de la barquette au
godet — PAS la mise en place, qui reste `repiquage`. Consommateur : US-214
(échéance de repiquage d'un lot) ; la fiche culture (US-206) la lira ensuite.

```
/calendrier duree <culture> [itinéraire] semis-godet 10-15      (aucune la retire)
« délai de repiquage en godet des choux : 10 à 15 jours »
« les tomates se mettent en godet 15 à 20 jours après le semis »
GET /cultures/{culture}/calendrier   étape `semis_godet` dans `durees`
GET /plan/calendriers                champ AJOUTÉ `duree_semis_godet` (bornes, mention)
```

⚠️ Quatre décisions à ne pas rouvrir sans rouvrir l'US :

- **LE MOT « GODET » SÉPARE LES DEUX DÉLAIS.** « délai de repiquage des tomates :
  42 à 56 jours » garde son sens (semis → mise en place, US-068 / CA29). Deux
  règles de dictée (`calendrier_duree_semis_godet`, `…_verbe`) exigent le mot, et
  la règle générique `calendrier_duree` porte un `(?!… godet)` : la phrase ne
  dépend pas de l'ordre de déclaration. Le corpus `us172_commandes.csv` porte
  les deux formes côte à côte.
- **JAMAIS DÉDUITE** (CA5) : ni de la levée, ni de `repiquage`, ni d'une
  moyenne. Sans valeur, `lire_calendrier` rend « non renseigné »
  (`affichage_absent`) — les autres étapes gardent le tiret — et rien n'est
  projeté. Wind River ne porte aucune colonne pour ce délai : l'étape n'est
  pré-remplie par aucun adaptateur (`SOURCE.md`), le gabarit interne la livre
  vide.
- **PORTÉE** : servie pour un itinéraire qui passe par la pépinière
  (`_passe_par_pepiniere`), ou qui porte déjà sa valeur ; refusée à la
  correction sur un itinéraire qui a des fenêtres et aucune de semis en
  pépinière, comme `repiquage`.
- **AUCUN CALCUL TOUCHÉ** (CA7) : frise, projections (`recalage_calendrier`),
  confiance et stock ne la lisent pas. Un test le vérifie.

## Moteur de confiance semis / plantation [US-178]

« Est-ce raisonnable de semer ça, ici, maintenant ? » — 1 à 3 étoiles et les
MOTIFS qui l'expliquent, à zéro jeton. Le module CALCULE et EXPOSE ; il n'affiche
rien (consommateurs : US-179 bot, US-180 écran Plan) et n'écrit rien (CA11).

```
GET /cultures/{culture}/confiance?action=&date=&parcelle_id=&itineraire=
GET /plan/confiances?culture=…&culture=…&action=&date=      (lecture groupée, UNE lecture météo)
```

Un seul module — `app/services/confiance_semis.py` :

| Règle | Ce qu'elle lit | Points |
|---|---|---|
| R1 fenêtre conseillée de la zone | `fenetre_culturale` via `lire_calendrier` | 40 / 20 (mois adjacent) / 0 |
| R2 dernière gelée moyenne de la ZONE | `culture_config.rusticite_min_c` + table déclarée | 20 / 10 / 0 |
| R3 gel annoncé sur la quinzaine | prévisions en cache (US-182) | 20 / 0 |
| R4 nuits douces (7 j) | prévisions en cache (US-182) | 10 / 0 |
| R5 saison restante | durée `recolte` / `plantation_recolte` + fenêtre `recolte` | 10 / 0 |

⚠️ **R5 teste une APPARTENANCE à la saison de récolte, jamais l'antériorité de
sa seule fin** — correctif du 18/09/2026, constaté sur deux potagers réels.
Comparer à la seule borne de fin obligeait, quand ce mois était déjà passé, à
reporter la saison d'un an ; ce report offrait onze mois de marge à la culture la
PLUS hors saison. Le même haricot semé le 19 septembre GAGNAIT la règle en zone
océanique (récolte juillet → août, reportée à l'an prochain) et la PERDAIT en
zone montagnarde (récolte août → octobre, encore ouverte) : plus on était en
retard, plus on marquait. Le report, lui, reste indispensable — un ail planté en
octobre se récolte bien dans la fenêtre « mars → mai » de l'année suivante — et
vit désormais dans `prochaine_saison_de_recolte`, qui rend l'intervalle entier.
Son balayage commence à l'année PRÉCÉDENTE : une fenêtre qui enjambe le 31/12
(« novembre → février ») est encore ouverte en janvier bien qu'ayant commencé
l'année d'avant. Le motif perdu distingue « après la fin de saison » de « saison
de récolte déjà passée », qui ne se corrigent pas de la même façon.

⚠️ Quatre décisions à ne pas rouvrir sans rouvrir l'US :

- **UN SEUL ENDROIT** (CA3) : barèmes, seuils d'étoiles (≥ 75 ★★★, ≥ 45 ★★),
  `DERNIERE_GELEE_MOYENNE_PAR_ZONE`, `SEUIL_NUITS_DOUCES_C`, `SEUIL_GELIVITE_C`
  vivent dans le bloc « Barème » du module, et nulle part ailleurs. Ce sont des
  **décisions produit**, comme `ZONE_USDA_PAR_ZONE` — pas des mesures. La table
  des dernières gelées (méditerranéen 15-03, océanique 05-04, continental 25-04,
  montagnard 10-05) est celle que le plan d'épic 8 § 12 a fait **valider par un
  humain le 17/09/2026** : la changer, c'est rouvrir l'arbitrage, et un test la
  compare valeur par valeur. Les deux seuils 🧪 restent des hypothèses.
- **MUET PLUTÔT QUE MENTEUR** (CA5) : une donnée absente rend un motif
  `indetermine` à 0 point et ABAISSE `score_max_atteignable` — sans météo le
  plafond est 70, la troisième étoile est hors d'atteinte et un avertissement le
  dit. Aucune valeur par défaut, aucune compensation.
- **PAS DE SCORE SANS R1** : la phase demandée sans fenêtre pour la zone rend un
  tiret (`etoiles: null`), jamais la fenêtre d'une autre phase ni d'une autre
  zone (CA4). La priorité des corrections locales est celle de `lire_calendrier`,
  sans second mécanisme.
- **R2 ET R3 RESTENT DEUX RÈGLES** : climatologie de la zone d'un côté, météo de
  la quinzaine de l'autre. Les fusionner perdrait le motif « trop tôt pour ta
  zone » quand la quinzaine est douce.

Le résultat porte aussi la **fourchette de récolte attendue** si l'action a lieu à
cette date (`recolte_attendue`, bornes ou rien) : le gabarit de réponse du bot
(`docs/EPIC 8-confiance-calendrier/GABARIT_REPONSE_CONFIANCE_BOT.md`) interdit à
US-179 de recalculer quoi que ce soit ou de reformuler un motif — les libellés
rendus ici sont donc ceux du gabarit, à la lettre, et un test les fige.

⚠️ Une parcelle déclarée pépinière IMPOSE le semis en pépinière quand la filière
n'est pas dite (CA8) ; une plantation qu'on y demande n'est pas corrigée en
douce — elle porte un avertissement. [US-220] Un semis en pépinière lit le TYPE
de la pépinière (US-208), table `REGLES_ACQUISES_PAR_TYPE_PEPINIERE` :

| Type de pépinière | R2 dernière gelée | R3 gel annoncé | R4 nuits douces | Motif |
|---|---|---|---|---|
| chaude | acquise | acquise | acquise | « pépinière chauffée » |
| froide | évaluée | acquise | évaluée | « pépinière froide : à l'abri du gel annoncé, pas des nuits fraîches » |
| non renseigné | acquise | acquise | acquise | motifs d'avant US-220 + avertissement « la confiance suppose une pépinière chauffée » |

Quelle pépinière : celle de la parcelle dite si c'en est une ; sinon la MEILLEURE
du potager (chaude, puis non renseigné, puis froide), nommée dans
`pepiniere.evaluation`. Aucune pépinière : comportement d'avant, avec
l'avertissement « Aucune pépinière déclarée ». Un potager qui a des pépinières
froides ET d'autres reçoit aussi `par_pepiniere`, une évaluation par type — même
fonction, donc même niveau sur le bot, le Plan, la fiche calendrier et la carte
« À semer » (`resume.a_semer.cultures[].confiance`). La ligne « non renseigné »
conserve le niveau d'avant pour ne pas faire chuter tous les potagers d'un coup :
décision produit à revoir quand les pépinières seront typées. Les règles R2 à R4
s'évaluent toujours « exposées » ; la pépinière, puis l'abri, acquièrent ensuite
ce qu'ils couvrent. [US-181] L'abri et le paillage DÉCLARÉS sur la parcelle acquièrent
d'office R2/R3/R4 (serre, tunnel), R3 (châssis, voile) ou R4 (paillage) : la table
`REGLES_ACQUISES_PAR_ABRI` de `confiance_semis.py` est une décision produit, à
corriger là. R1 et R5 ne sont jamais modulées ; « non renseigné » ≠ « aucun ».


## « Je peux semer ? » au bot [US-179]

Le moteur d'US-178 mis dans la main du jardinier, à zéro jeton. Trois fichiers,
et trois seulement :

| Fichier | Rôle |
|---|---|
| `interpreteur_commandes.py` (bloc « Confiance ») | quatre règles reconnaissent la question et la traduisent en `/confiance` |
| `menu_commandes.FORMES_DICTABLES` | la commande, ses quatre arguments, `confirmation=False` |
| `app/bot/commandes_confiance.py` | le handler, le gabarit de réponse, les boutons |

Forme : `/confiance <culture> <semis|pepiniere|pleine_terre|plantation> [date] [parcelle]`.

⚠️ Cinq décisions à ne pas rouvrir sans rouvrir l'US :

- **L'ACTION EST LE PIVOT** de `ctx.args`, et c'est pour cela qu'elle est
  obligatoire : « pomme de terre » et « planche nord » comptent chacune plusieurs
  mots, et sans un jeton connu entre les deux, aucune lecture positionnelle ne
  dit où finit l'une. Les quatre règles la renseignent toujours — elle vient du
  verbe, qu'aucune ne rend facultatif.
- **AUCUNE RÈGLE NE RECONNAÎT UN VERBE DE SEMIS NU.** Il faut une MODALITÉ
  (« je peux », « c'est le moment », « bonne idée », « ou j'attends ? »). Sans
  cette exigence, la règle capterait la SAISIE, qui est le geste le plus fréquent
  du bot : « je sème les carottes ce week-end » reste une déclaration, seule
  l'alternative finale en fait une question. Le corpus porte les deux formes
  côte à côte pour que ça ne puisse pas se perdre.
- **LE GARDE 1 D'US-172 S'EFFACE ICI, ET ICI SEULEMENT** : « peut-on semer des
  haricots ? » s'ouvre comme une demande de procédure et n'en est pas une.
  `_est_question_d_opportunite` est assemblé des mêmes briques que les règles,
  pour que le garde et elles ne puissent pas diverger. « comment semer des
  haricots ? », sans modalité, reste une demande de savoir.
- **ARBITRAGE CONFIANCE ⟩ ROTATION** (17/09/2026, `_ARBITRAGES`) : « je peux
  semer des tomates sur la planche nord ? » est à la fois une question de
  rotation (US-163) et de saison. Les deux lectures sont justes ; demander
  laquelle ajouterait un geste à la question la plus fréquente de l'application.
  La confiance répond ; la rotation garde `/rotation` et sa formulation explicite
  (« vérifie la rotation des tomates sur la planche nord »). La table est ÉCRITE,
  jamais déduite de l'ordre de déclaration des règles.
- **AUCUN NOUVEAU CHEMIN D'ÉCRITURE** : le bouton « Enregistrer » appelle
  `saisie._parse_and_save` avec un item PRÉ-PARSÉ — même contrat que le parseur
  déterministe d'US-094. Donc la confirmation habituelle, les avertissements de
  rotation, la demande de parcelle : tout est celui du flux existant, et aucun
  jeton n'est consommé.

L'état de la question vit dans `etat._CONFIANCE_PENDING` (15 min), jamais dans
`ctx.user_data['mode']` qui capturerait la commande suivante (CA10).

⚠️ **La grammaire de dates a gagné un MODE, pas une seconde grammaire.**
`utils/date_utils.resoudre_ancrage_temporel(..., futur=True)` : jusqu'ici tout
`date_utils` datait le PASSÉ (`_construire` refuse explicitement une date future),
parce qu'il ne servait qu'à rattacher un geste déjà fait. « Samedi » vaut la
dernière occurrence pour « j'ai semé samedi », la prochaine pour « je peux semer
samedi » — aucune lecture ne peut être la bonne partout. Le mode ouvre
« demain », « après-demain », « dans N jours », « dans N semaines », « la semaine
prochaine », « cette semaine », « ce week-end » (le samedi qui vient) et le jour
de semaine seul, et fait basculer d'un an l'année sous-entendue d'une date
absolue. Sans `futur=True`, rien ne change pour les appelants existants.


## Confiance sur l'écran Plan et fiche calendrier [US-180, US-183]

Le moteur d'US-178 mis sous les yeux, dans la PWA, à zéro jeton. Maquette gelée
le 18/09/2026 (`US-183 - Fiche calendrier culture`, projet Claude Design
« potager 2026 ») : elle fait foi pour la pastille de tuile, la puce de Stocks,
« Pourquoi ce niveau ? » et la fiche.

```
GET /plan/confiances/candidates?culture=…&culture=…&date=   (UNE lecture météo pour l'écran)
```

`confiance_semis.confiances_de_culture` évalue les trois gestes et rend deux
listes tirées de la MÊME évaluation :

| Clé | Contenu | Consommateur |
|---|---|---|
| `candidates` | gestes dont R1 est gagnée (en fenêtre ou à un mois), score décroissant | pastille de la tuile, puce de Stocks |
| `actions` | tous les gestes dont la phase a une fenêtre, ordre du geste | sélecteur de la fiche calendrier |

⚠️ Trois décisions à ne pas rouvrir sans rouvrir l'US :

- **« EN FENÊTRE OU À UN MOIS » = R1 GAGNÉE**, rien d'autre : aucune seconde
  marge d'approche. Le barème d'US-178 reste seul juge.
- **LA PRIORITÉ DES PHASES VIT AVEC LA FRISE** (`PRIORITE_PHASES`,
  `frontend/src/lib/calendrier.js`) : le serveur ne tranche pas les égalités, un
  test interdit qu'une copie apparaisse dans le moteur.
- **TUILE ET FICHE NE PEUVENT PAS DIVERGER** : depuis le Plan, la fiche reçoit la
  lecture groupée déjà chargée (zéro lecture de plus) ; depuis Stocks, la même
  lecture groupée faite au chargement de l'écran, plus `GET /plan/calendriers`
  pour la culture (au plus deux lectures, US-183 / CA13).

Les projections d'US-070 portent désormais `parcelle_nom` (une requête pour
toutes les tuiles) : la fiche s'ouvre aussi depuis Stocks, qui n'a pas la liste
des parcelles.

**Le bouton d'enregistrement de la fiche existe depuis US-196.** La règle
d'US-183 n'a pas changé — `FicheCalendrier` ne le rend que si l'appelant fournit
`onEnregistrer` — mais Plan et Stocks le fournissent désormais tous les deux.
Le bouton n'écrit pas : c'est `BoutonGeste` (`frontend/src/components/`), qui
PRÉPARE une intention de geste (`POST /gestes/intentions`) et ouvre le compagnon
Telegram dessus. `/parse` n'existe plus (US-274) : l'écriture ne passe que par une proposition confirmée.

- **AUCUN SECOND CHEMIN D'ÉCRITURE** : l'unique écriture reste
  `saisie._parse_and_save`, avec son item pré-parsé. C'est le contrat du bouton
  « Enregistrer » d'US-179, repris à la lettre par `app/bot/geste_prerempli.py` —
  donc confirmation (US-021), avertissement de rotation (US-167), parcelle
  demandée si elle manque, et zéro jeton.
- **LE BOUTON RESTE ACTIF HORS FENÊTRE** (US-196 / CA15, arbitrage A8) : la
  confiance conseille, elle n'interdit pas. Aucune condition de fenêtre ni de
  niveau d'étoiles ne garde le bouton, et un test du front le vérifie.
- **UN GESTE NE SE DATE JAMAIS DANS LE FUTUR** : la date de référence d'un écran
  peut l'être, pas le geste. La règle s'écrit deux fois exprès — `lib/gestes.js`
  pour que le bouton la DISE avant qu'on appuie, `intentions_geste.py` en
  garde-fou serveur.

## Étapes d'une culture, prévues puis validées [US-320]

`app/services/etapes_culture.py` est le **seul** endroit où s'écrivent les étapes
d'une culture en place ; `GET /plan` les recopie (`cultures[].etapes`,
`parcelles[].a_liberer`), l'écran ne déduit rien (E9). La phase d'US-194 reste
servie à côté, inchangée (CA10).

- **Séquences** (arbitrage P3, 12/11/2026) : semis direct `semee → levee →
  en_recolte → terminee` ; plant `plantee → en_recolte → terminee`. Ni « en
  croissance » ni « en fleur » : aucun geste ne les porte.
- **Validée** = un geste : semis, plantation, `levee` rattachée au semis
  (`origine_graines_id`), première récolte de la série, `fin_culture`. Source
  `compagnon` si le geste est devenu une action menée (US-261), sinon `jardinier`.
- **Prévue** = le calendrier : levée (`ETAPE_LEVEE` du référentiel, itinéraire
  non implicite), début et fin de `recolte_attendue` (projection US-070). Sans
  calendrier, rien n'est prévu.
- **À confirmer** : l'étape suivant la dernière validée a une date prévue
  atteinte. « Pas encore » (`POST /plan/etapes/pas-encore`,
  `reporter_etape`) = un **rappel US-266** de cible `etape_<code>` / id de la
  série, à J+3 ; redit, le même rappel est repoussé. Aucune table nouvelle.
- **À libérer** : ligne sortie de l'occupation sans `fin_culture` (végétatif
  récolté jusqu'au dernier pied, perte totale), soldée depuis ≤ 60 jours
  (`JOURS_A_LIBERER_MAX`).
- `lire_tuiles` lit en plus `levee`, `perte`, `fin_culture` dans `TuileLue.suivis`
  — ni la projection ni la phase ne les lisent.
- **[US-364] Rattachement écrit au geste** (`app/services/rattachement_culture.py`) : à
  l'écriture d'une récolte, perte, fin de culture, d'un soin ou d'une note,
  `source_evenement_ids` reçoit l'id de l'origine de la série (= `serie_id`), et le geste
  la parcelle et la variété de sa culture ; une fin cite toutes les séries qu'elle termine
  (« 12;15 »). Plusieurs cultures en place pour une récolte/perte/fin → question
  « Quels … ? » par boutons, posée par le canal (bot `action_rattacher:`/`perte_rattacher:`,
  carte `choix` de la PWA et `cmp:ok:<code>:<n>`, `choix` de `confirmer_proposition`) ;
  soins et notes : jamais de question. À l'écriture, jamais de refus : ambigu sans réponse
  = sans lien. `lire_tuiles` suit le lien d'abord (tuile = parcelle du geste + série),
  sinon les règles d'avant, et marque chaque geste dans `TuileLue.rattachements`
  (`RATTACHE_ECRIT` / `_PARCELLE` / `_SEULE_PARCELLE` / `_DATE`, libellés pour US-366).
  L'occupation retire une perte ou une récolte rattachée de SA ligne, sans prorata.
  Plantation : la colonne garde ses godets (US-029) ; aucun lien ancien n'est réécrit.

**Culture de saison, fiche d'une culture terminée** (US-365,
`app/services/culture_de_saison.py`) : une culture de saison = (`serie_id`, `parcelle_id`).
`GET /historique?series=true` étiquette chaque geste de la sienne ;
`GET /plan/suivi?serie_id=&parcelle_id=` rend son suivi, en place ou non (`en_place`,
`terminee_le`) et son `carnet`. Attribution : lien US-364 d'abord, sinon les tuiles de
`lire_tuiles` découpées aux fins de culture ; même horizon de 365 jours par défaut.

**Routes du bilan** (US-367, `app/api/main.py`, adaptateurs sans logique ; filtres et résumés dans
`bilan_saison.resume_des_saisons` / `lire_saison`) : `GET /saisons` (années avec gestes : kg, cultures par statut),
`GET /saisons/{annee}` (synthèse + cultures ; filtres `statut`, `parcelle_id`, `famille`, `culture` ; synthèse non
filtrée), `GET /saisons/{annee}/cultures/{id}` (404 si inconnue ou d'une autre saison). Toutes : `date_ref`,
`potager_id` (potager d'un autre jardinier → 404, pas 403). Année sans geste : synthèse vide, 200.

**Signaux du bilan** (US-373, `app/services/bilan_signaux.py`) : calculés sans modèle à la fin de `lire_bilan`, seuils `SIGNAL_*`
de `.env`. « à clore » n'est rendu que dans la saison où la culture l'est. La rotation reprend les antécédents d'US-231. Le conseil
(`bilan_reponse._conseils`) n'est donné au modèle que si la culture a une fiche agronomique ; son texte est gardé sans chiffre.

**Bilan de saison** (US-366, `app/services/bilan_saison.py`, seul endroit où il est calculé,
lecture seule) : `lire_bilan` lit TOUTE l'histoire du potager (`lire_tuiles(…, toute_histoire=True)`,
`culture_de_saison.lire_saisons(…, toute_histoire=True)` ; par défaut, plancher et horizon
inchangés) et rend chaque culture de saison (id `"<serie_id>-<parcelle_id>"`) avec origine, statut,
étapes, chiffres (pépinière du lot via `calcul_lots_pepiniere`, pieds, récolte en kg et pièces à
part, rendement si le dénominateur est connu, durées, écart au calendrier recalé), gestes et
manière dont chacun est rattaché, données manquantes nommées. Saison = année civile ; une culture
appartient aux années où elle est en terre ; les kg comptent à la date des gestes.
Statut : **terminée** (fin notée, ou ligne soldée par pertes et, en végétatif, récoltes en
pièces), **à clore** (sans fin : 30 j après la dernière récolte d'une végétative, 60 j sans geste
sinon, sauf récolte attendue encore à venir — seuils `SEUIL_A_CLORE_*` à mesurer), **vivace**
(US-377 : le référentiel porte la mention « vivace » en `durees.recolte` ; l'entrée sans variété vaut pour
toutes les variétés ; jamais « à clore » sans fin notée, « terminée » dès qu'une fin l'est ; la récolte ne
solde pas les pieds ; `plantee_en` donne l'année de plantation en information ; la synthèse expose
`par_statut.vivace` et la liste `vivaces`, distincts de `a_clore` ; référentiel : ciboulette, thym, menthe,
rhubarbe, estragon, fraise), **en cours**.
En mode `toute_histoire`, une récolte qu'une série végétative close par sa 1re récolte (règle de
projection US-070) laisserait orpheline va à la série en terre la plus récente.
Coût (CA9, 17/12/2026) : ~0,4 s sur le potager de dev le plus chargé ; 80 % en `lire_calendrier`,
une fois par couple (culture, variété).

**Geste `fin_culture`** (`utils/actions.py` ; « arraché » y a quitté la perte,
arbitrage du 12/11/2026). `evenements.preparer_fin_culture` relit à la
confirmation les lignes en place (`calcul_occupation_parcelles`) : la quantité
écrite est **le reste de la ligne**, un événement par variété. Le stock la compte
comme une perte (`utils.stock.ACTIONS_RETRAIT_PIEDS`) ; l'occupation sort la
ligne de **sa** parcelle (plantations, semis, pertes et récoltes datés jusqu'à la
fin), jamais par la répartition au prorata. Plusieurs parcelles sans parcelle
dite → `FinCultureAmbigueError` ; rien en place → `FinCultureRefuseeError` ; un
nombre inférieur au reste d'une ligne unique → reste une `perte`.

**Récolte après une fin de culture** (US-320 / E10) :
`evenements.fins_de_culture_opposables` dit, par parcelle et à la date de la récolte,
si la culture y est encore récoltable. Une fin vaut à partir du lendemain ; une
plantation ou un semis en pleine terre postérieur rouvre le cycle. Le refus
(`CultureTermineeError`) vit dans `valider_evenement`, **seulement si l'appelant
passe `date_geste`** : tout nouveau chemin d'écriture d'une récolte doit la passer.
Les listes de parcelles d'une récolte passent `recoltable_le`.

**Levée en pleine terre** : `resoudre_lot_levee` retombe sur
`semis_pleine_terre_pour_levee` quand aucun lot de pépinière ne correspond (ou
quand la parcelle dite est de pleine terre). Le nombre de levés y est
facultatif ; en pépinière il reste obligatoire (US-212).

## Calendrier propre à une variété [US-376]

Abroge « une conduite, jamais une variété » (US-068). `itineraire_cultural.variete` / `variete_normalisee`
(migration v83) ; chaîne vide = calendrier de la culture, comme tout l'existant.

- `lire_calendrier(db, culture, potager_id, variete)` : variété sans calendrier → celui de la culture ;
  variété avec calendrier → ses fenêtres EN BLOC pour la zone (aucune n'est empruntée à la culture tant qu'elle
  en a une), et les durées de la culture pour les étapes qu'elle ne renseigne pas.
- Rapprochement du nom : `normaliser_variete` (casse, accents, espaces, ponctuation), jamais de ressemblance.
- Manifeste : champ facultatif `variete` sur une entrée de `cultures_calendriers`.
- `/calendrier` (`separer_variete`) reconnaît les variétés ayant un calendrier PUIS celles cultivées dans le potager :
  sans les secondes, la première correction créerait un itinéraire au nom de la variété. Un itinéraire existant prime.
- Culture + variété AYANT un calendrier prime sur une culture du nom complet (`separer_culture_variete_itineraire`) :
  « courge pleine de Naples » reste en `culture_config` depuis la migration v13.
- Toute requête directe sur `ItineraireCultural` DOIT filtrer `variete_normalisee`, sinon une variété se
  mêle au calendrier de sa culture.
- Suivent la variété : recalage du plan, confiance de semis (API et fiche), proposition de contexte, lots de
  pépinière, levée et rappels, fiche culture, `/calendrier`. Restent PAR CULTURE : bande « bon moment pour semer »,
  veilleur, écran Cultures, frise conseillée des tuiles, `/semer`.

## Clôture de saison assistée (US-374)

`app/services/cloture_saison.py`, sans écriture propre : la fin passe par `creer_evenement_confirme`, la date par
`corriger_evenement`. Garde-fou : une fin retire TOUTE la ligne (culture, variété, parcelle) du Plan ; la revue refuse
donc de clore une ligne qui porte une autre culture non cochée ou en cours, et vise la variété exacte, vide comprise
(`parsed["_ligne_exacte"]`). « Encore en place » : table `clotures_ecartees` (v84), levée par un geste plus récent.
Proposition unique : `potagers.cloture_proposee_le`.
