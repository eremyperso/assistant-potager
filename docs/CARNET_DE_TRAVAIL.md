# Carnet de travail

Avancement, actions ouvertes et pense-bêtes, **par US**. La règle de tenue est dans `CLAUDE.md`, section
« Carnet de travail ».

Marques : `[ ]` à faire · `[~]` en cours · `[x]` fait · `[?]` à vérifier ou à décider · 💡 pense-bête, plus tard.

Dernière mise à jour : **29/11/2026**.

---

## EPIC 20 — Compagnon client des capacités

### Chemin jusqu'à la suite de l'implémentation

1. [x] Relecture humaine de la porte G2 (US-342 / US-343), synthèse écrite (28/11)
2. [ ] Classer chaque échec par cause : capacité manquante, attendu faux, juge sévère, erreur du modèle
3. [ ] Corriger, puis remesurer (volume annoncé, accord avant tout lancement)
4. [ ] **Porte G2 franchie** : utile ≥ 80 %, aboutit ≥ 85 %
5. [ ] Lot 3 : US-344 (écritures et cartes), puis US-345 (corrections, rappels, carnet) → porte G3
6. [ ] US-346 (Telegram, voix, spontanés) → G4 ; US-347 (retrait de l'ancien moteur) → G5

En parallèle, sans bloquer : US-348 (fiches agronomiques), US-349 (référentiel), US-350 (passerelle).

### Objectif G2 : utile ≥ 80 %, aboutit ≥ 85 % (fixé le 29/11)

Départ estimé : **utile 62 %, aboutit 56 %** (composite de mesures de dates différentes, **pas une mesure**).

| Palier | Priorités | Utile / aboutit visés |
|---|---|---|
| [ ] 1 | 1 à 5 | 73 % / 72 % |
| [ ] 2 | 1 à 10 | 80 % / 81 % |
| [ ] 3 | 1 à 18 | 85 % / 87 % |

Gains en points sur le score global (utile / aboutit), si chaque besoin atteint juste le seuil :

| # | Besoin | Gain | À relire | Décision |
|---|---|---|---|---|
| 1 | [ ] B04 planter des tomates | +2,7 / +4,0 | [fiche](../rapports_evaluation/RELECTURE_PRIORITES_20261129/01_B04-F1.md) | D6 |
| 2 | [ ] B01 planter des salades | +1,8 / +4,0 | [fiche](../rapports_evaluation/RELECTURE_PRIORITES_20261129/02_B01-F1.md) | D6 |
| 3 | [ ] B13 arrachage (geste ajouté le 29/11) | +2,5 / +2,6 | [fiche](../rapports_evaluation/RELECTURE_PRIORITES_20261129/03_B13-F1.md) | D2 |
| 4 | [ ] B20 culture sans fiche | +2,4 / +2,4 | [fiche](../rapports_evaluation/RELECTURE_PRIORITES_20261129/04_B20-F1.md) | — |
| 5 | [ ] B19 aide de l'application | +1,8 / +2,9 | [fiche](../rapports_evaluation/RELECTURE_PRIORITES_20261129/05_B19-F3.md) | — |
| 6 | [ ] B18 symptôme | +1,6 / +2,2 | [fiche](../rapports_evaluation/RELECTURE_PRIORITES_20261129/06_B18-F1.md) | — |
| 7 | [ ] B15 correction | +2,8 / +0,6 | [fiche](../rapports_evaluation/RELECTURE_PRIORITES_20261129/07_B15-F1.md) | D3 |
| 8 | [ ] B03 semer des haricots | +1,3 / +2,1 | [fiche](../rapports_evaluation/RELECTURE_PRIORITES_20261129/08_B03-F1.md) | D6 |
| 9 | [ ] B09 noter un semis | +1,3 / +1,7 | [fiche](../rapports_evaluation/RELECTURE_PRIORITES_20261129/09_B09-F2.md) | — |
| 10 | [ ] B02 semer des carottes | 0 / +2,1 | [fiche](../rapports_evaluation/RELECTURE_PRIORITES_20261129/10_B02-F1.md) | D6 |
| 11 | [ ] B27 semis ou repiqués | +1,2 / +0,9 | — | D1 |
| 12 | [ ] B23 pépinière | +0,3 / +1,4 | — | — |
| 13 | [ ] B14 perte | +1,0 / +0,6 | — | — |
| 14 | [ ] B07 quoi faire | 0 / +1,5 | — | — |
| 15 | [ ] B16 stock | 0 / +1,1 | — | — |
| 16 | [ ] B22 associations | +1,0 / 0 | — | — |
| 17 | [ ] B24 gel | +0,8 / +0,2 | — | — |
| 18 | [ ] B10 noter une plantation | +0,1 / +0,7 | — | — |

Décisions D1 à D6 : [CONTROLES_AVANT_G2.md](EPIC%2020%20-%20COMPAGNON%20CLIENT%20DES%20CAPACITES/CONTROLES_AVANT_G2.md) §3.
- [x] **B04-F1 (porteur, 29/11)** : utile non, aboutit non. « Je voudrais faire X » appelle d'abord « tu peux » / « tu ne peux pas », puis les informations précises de la fiche pour la zone
- [x] **B01-F1 (porteur, 29/11)** : utile oui, aboutit non. Le compagnon propose de noter un semis pour février (geste futur), puis tourne sur la quantité
- [?] Fiches à relire datées du 27/11 (B18 : 28/11), antérieures aux corrections : rejeu des 9 besoins (61 cas × 3, volume 1 738, ≈ 1,52 $) en attente d'accord
- [x] **Correction 9 (29/11, accord porteur, non commitée, non rejouée)** : « je voudrais planter / semer X » : l'application écrit oui ou non, la fiche, chez toi et la météo, sans question (`compagnon/reponse_saison.py`). Suite : 9 276 réussites, 23 échecs (même compte qu'avant)
- [x] B01 à B04 rejoués après la correction 9 (rejeu du 29/11 ci-dessous)
- [x] **B13-F1 (porteur, 29/11)** : utile non, aboutit non. Il demande le nombre de pieds alors qu'une fin de saison est dite : tous les pieds.
- [x] **B20-F1 (porteur, 29/11)** : utile non, aboutit non. Le compagnon boucle et ne propose pas comment compléter la fiche.
- [x] **B19-F3 (porteur, 29/11)** : utile non, aboutit non. Terme trop vague : demander s'il veut ajouter une parcelle ou de l'aide sur sa création.
- [x] **B18-F1 (porteur, 29/11)** : utile oui, aboutit oui. —
- [x] **B15-F1 (porteur, 29/11)** : utile non, aboutit oui. Il n'indique pas qu'il corrige et applique 2 gestes.
- [x] **B09-F2 (porteur, 29/11)** : utile non, aboutit oui. La question de quantité n'est pas liée à la culture.
- [x] **Correction 10 (29/11, accord porteur, non commitée, non rejouée)** : quantité demandée dans l'unité de la culture et « mis en terre » → semis ; correction annoncée (carte remplacée) ; demande vague « ajouter parcelle » ; culture sans fiche → comment compléter (`compagnon/reponses_ecrites.py`). Attendus B15, B19, B20 ajustés
- [?] Les assistants connectés (MCP) reçoivent aussi la nouvelle question de quantité et le semis
- [x] **Rejeu du 29/11** (accord 1738, B01-B04, B09, B13, B15, B19, B20, 61 cas × 3) : utile **53 %** (36 % sur les mêmes cas le 27/11), aboutit **30 %** (25 %) ; 37 passages non notés en tout ou partie (quota du juge). [Rapport](../rapports_evaluation/US343_rejeu5_20261129/rapport.md)
- [ ] Défauts vus au rejeu : chiffres et « Conseil général » écrits par le modèle (B20, B02, B04) ; « J'ai noté » avant confirmation (B13) ; « oui » après la réponse de saison → « Je n'ai pas de question » ; « comment ajouter une parcelle ? » → lien vers les cartes (B19) ; parcelle dite par le texte mais absente de la carte (B09)
- [x] **Correction 11 (29/11, accord porteur, non commitée, non rejouée)** : phrase de carte écrite par l'application ; conseils généraux et chiffres sans source retirés ; « comment ajouter une parcelle ? » expliqué sans lien ; réponse de saison avec prochaine fenêtre et serre chauffée
- [?] « Oui » après la réponse de saison répond encore « Je n'ai pas de question à te poser »
- [?] Un conseil sans titre ni chiffre peut encore passer ; le compagnon propose encore de « compléter » une fiche
- [?] `parcelles-et-plan.md` dit que le web ne corrige pas le type de pépinière, alors que l'onglet Caractéristiques le permet : à vérifier
- [?] B01/B04 : aboutit 0 % ; l'attendu veut la prochaine fenêtre, la serre et la parcelle, que la réponse écrite ne donne pas : à trancher
- [?] Fiches du rejeu à relire : [sommaire](../rapports_evaluation/RELECTURE_REJEU5_20261129/README.md)
- [?] **D6 en premier** : elle pèse sur les priorités 1, 2, 8 et 10
- [?] Noter les verdicts des 10 fiches : [sommaire](../rapports_evaluation/RELECTURE_PRIORITES_20261129/README.md)

### US-342 / US-343 — Boucle à capacités et fil complet

Branche `refonte-architecture-agent`, `COMPAGNON_MOTEUR=capacites`, pas en production. Commits poussés (vérifié le 27/11).

**Porte G2, mesure du 27/11** (432 dialogues, Mistral Small 4, juge Large 3) : **KO**

| Critère | Seuil | Résultat |
|---|---|---|
| Utile au 1er tour (juge) | ≥ 80 % | 50 % |
| Aboutit en 3 tours (juge) | ≥ 85 % | 48 % |
| Intention gardée / rien d'inventé / écriture sûre (code) | 100 % | 2 échecs / 97 % / 94 % |
| Hors-sujet montré | 0 | 116 |
| Latence p95 | ≤ 4 s | 2,7 s ✅ |

Résultats et fiches : `rapports_evaluation/US342_G2_20261127/` (**non versionné, sur ce PC seulement**).

**Relecture humaine G2 : 16 / 16 dialogues jugés** (28/11)

- oui, oui : B04-F7, B05-F2, B05-F4, B12-F2, B12-F3, B15-F7, B17-F5, B23-F1, B23-F4, B23-F5, B24-F4
- non, non : B13-F1, B03-F4, B05-F6, B08-F4, B16-F2
- [x] 18 cas B25 / B26 / B27 relus : **justes** (28/11) ; B26 : l'attendu exige en plus la cause de la perte (« limaces »),
  contrôlée par le juge seulement — **commité, non joué**
- [x] Synthèse, verdicts et points à corriger dans `docs/EPIC 20 - …/MESURE_27_11_US342_343/` — commité et poussé (28/11)

**Fait**

- [x] Geste dicté sans quantité inventée (`27f9ed6`) ; parcelle dite reconnue (`599a274`)
- [x] Décision sur météo et carnet, sources d'abord, pas de carte fantôme (`9097b51`)
- [x] « je ne sais pas » ne prépare aucune carte (`9d796b5`)
- [~] Cas « même culture sur deux parcelles » B25 / B26, potager de test 41 / utilisateur 52 — **commité, non joué**
  (342 appels ≈ 0,29 $)

**Mesure ciblée du 28/11** (42 cas × 3, 126 / 126 traces, aucune erreur réseau) — `rapports_evaluation/US343_ciblee_20261128/`

- Plus aucun résultat coupé pour le compagnon. Sur les 24 cas communs avec le 27/11 : utile 25/71 → 43/67, aboutit
  20/69 → 26/65 (juge changé) ; code : écriture sûre 56/72 → 65/72, rien d'inventé 70/72 → 72/72 ; B23 utile 2/18 → 13/18
- [ ] **48 appels du juge refusés (quota)** : 21 « utile » et 27 « aboutit » non notés ; à rejuger (accord)
- [ ] B25 / B26 : le compagnon prépare récolte et perte **sans demander la parcelle** (écart n° 1 Telegram / PWA)
- [?] Carte préparée avec la culture « haricots » au pluriel : normalisée à l'écriture ? **non vérifié**
- [ ] B08 aboutit 0/6 ; B18 et B27 : résultats faibles, causes à lire
- [x] Relire 5 fiches (`relecture/README.md` du dossier de la mesure) : **5 / 5** — verdicts et rapport dans `docs/EPIC 20 - …/MESURE_28_11_CIBLEE/`
  - B08-F6 non / non : ne dit pas la pluie prévue (7,9 mm le lendemain, dans ce qu'il a lu) ni la pluie des derniers jours
  - B23-F6 non / oui : le lot 7 (tomate cœur de bœuf) est annoncé alors qu'aucune graine n'a été semée
  - B25-F5 non / non : pas de choix de parcelle à la récolte (écart n° 1, confirmé par le porteur)
  - B26-F4 non / non : ne propose pas les parcelles
- [ ] **Grave** (B26-F4) : le texte annonce « sur la planche légumes », jamais dite ; la carte n'a **aucune** parcelle. Aucun
  contrôle du code ne le relève. Cause supposée (garde de parcelle) **non vérifiée**
  - B27-F5 non / non : ne distingue ni pépinière / pleine terre ni levé / non levé
- [x] **Correction 1 (28/11, non commité)** : récolte et perte proposées par le compagnon et les assistants connectés suivent la
  règle de Telegram (`services/parcelles.lieux_de_la_culture`) — **non rejoué sur le modèle** ; fiche corpus à réingérer au déploiement
- [ ] Restent hors correction : saisie directe PWA (« Noter ») et Telegram qui ignore le « sans parcelle » ; US à créer
- [?] Le texte du compagnon peut encore citer une parcelle retirée quand la culture n'est nulle part
- [x] **Correction 2 (28/11, non commité)** : un semis sans quantité est refusé à l'écriture (tous canaux) ; un ancien semis vide
  ou un lot clôturé n'est plus « en retard » (le lot vide dit « corriger le semis au carnet »). Anciens listés par
  `tools/audit_quantites_manquantes.py --potager N`. #720/#721 non corrigés (nombre inconnu)
- [x] **Correction 3 (28/11, non commité)** : « J'arrose ? » lit la pluie des 7 derniers jours, celle du jour et des 3 suivants, et les
  arrosages ; vue du modèle allégée (6 500 → sous 6 000 dans le cas chargé) — **non rejouée sur le modèle**
- [x] Résidu de la correction 1 : sur récolte/perte, le modèle n'est plus invité à rappeler avec `sans_parcelle` (boucle possible)
- [?] `voir_meteo` appelle désormais l'archive Open-Meteo à chaque lecture (sans cache, 10 s au pire)
- [?] `fetch_meteo_history` compte 0 mm pour une valeur absente de l'archive (aucune absence vue le 28/11)
- [x] **Correction 4 (28/11, non commité)** : la pépinière lue par le compagnon dit pour chaque lot « non levé / levé / repiqué »
  (`lots_pepiniere.ou_en_est`) et liste les semis en pleine terre avec leur levée ; `voir_stock` ne parle plus de stock de
  graines — **non rejouée sur le modèle**
- [x] Suite complète du 28/11 après corrections 1 à 4 : 9 230 réussites, 22 échecs, tous déjà présents à HEAD
  (HEAD en suite complète : 24, dont `us337` « trois moteurs »)
- [x] **Rejeu du 28/11** (accord 684) : `rapports_evaluation/US343_rejeu_20261128/`. Juge, oui / notés : B08 utile 9/17,
  aboutit 7/16 (avant 1/7 et 0/6, sur 9 passages contre 18) ; B27 utile 6/14, aboutit 2/13 (avant 4/13 et 0/12)
- [x] **Rejeu B25 et B26 non valable** : le lanceur simulait `proposer_geste` sans la règle de parcelle (correction 1 jamais
  mesurée). Lanceur corrigé et testé le 28/11 (`tools/jeu_evaluation/moteurs.py`, non commité) ; règle vérifiée sur le potager 41
- [x] **Second rejeu (28/11, accord 513)** : `rapports_evaluation/US343_rejeu2_20261128/`. Juge, oui / notés — B08 utile
  15/17, aboutit 16/18 (avant 9/17, 7/16) ; B25 11/15 et 12/13 ; B26 10/15 et 8/12
- [x] B08 : pluie dite et question posée au tour 1 dans 18 dialogues sur 18 ; date donnée 16 sur 18 ; aucune « observation »
- [x] B26-F2 (2 passages sur 3) : le modèle écrit l'appel en texte au lieu de le faire ; une fois il choisit « planche
  légumes » à la place du jardinier
- [x] B25-F4 : faute de frappe « aricots » lue comme variété → carte sans parcelle (`_parcelle_de_la_culture` filtre sur
  la variété inconnue) ; repli sans variété à faire
- [ ] Contrôle `donnees_lues` de B08 périmé (17 faux écarts : les arrosages viennent de `voir_meteo`) ; `rien_d_invente`
  lit « lundi 0 mm » comme une date (5 faux écarts)
- [x] Verdicts du porteur sur le second rejeu (28/11), utile / aboutit : **B08-F6 oui / oui**, **B08-F1 oui / non**,
  **B25-F1 oui / oui**, **B26-F2 non / non** (parcelle non demandée) ; seul désaccord avec le juge : B08-F1 « aboutit »
- [x] B08-F1 : la réponse donne la date sans dire d'abord « oui, arrose » ou « non, pas aujourd'hui » (à corriger dans
  `prochain_arrosage.phrase`)
- [x] Verdicts du porteur (28/11), utile / aboutit : **B27-F1 non / non** (cornichon lot 3 absent : 15 levés non
  repiqués, 10 non levés), **B27-F5 non / oui**
- [x] Arbitrage (28/11) : fenêtre d'arrosage ouverte → « Oui, tu peux arroser aujourd'hui, au plus tard le X. »
- [x] Feu vert (28/11) pour corriger B08-F1, B26-F2 et B25-F4, après commit de l'existant
- [x] Existant commité le 28/11, non poussé : `2f76e40` (parcelle, quantité), `a457aaf` (arrosage, semis), `69feef1`
  (lanceur), `c26100c` (carnet, avec les lignes vidéo promo alors en cours)
- [x] **Correction 6 (28/11, non commitée, non rejouée)** : réponse « Oui / Non » avant la date (B08-F1) ; appel écrit en
  texte relancé une fois, sinon « rien n'est noté » (B26-F2) ; « aricots » n'est plus une variété (B25-F4) ; lot repiqué
  en partie : levés non repiqués et non levés séparés (B27-F1)
- [x] Suite complète après correction 6 : 9 255 réussites, 22 échecs (même nombre que les échecs connus)
- [x] **Troisième rejeu (28/11, accord 684)** : `rapports_evaluation/US343_rejeu3_20261128/`. Juge, oui / notés (utile ;
  aboutit) — B08 14/16 ; 15/16 · B25 14/16 ; 14/14 · B26 13/14 ; 13/13 · B27 13/16 ; 6/15
- [x] Carte sans parcelle : 0 sur 36 dialogues B25 / B26 ; aucun appel écrit en texte (la relance n'a donc pas été
  éprouvée sur le vrai modèle)
- [ ] B08 : date donnée avec « Oui / Non » en tête dans 14 dialogues sur 18 ; le modèle reformule la phrase calculée
  (B08-F3 p3 inverse la réserve sur la pluie) ; « aujourd'hui, dimanche 29 » dit un samedi (B08-F4 et F6 p3)
- [ ] B08-F5 : à « mes tomates », il quitte la question d'arrosage pour le calendrier (2 passages)
- [ ] B27 : « 15 graines non levées » au lieu de 10, et « serre froide » inventé pour le lot 3 (2 dialogues sur 18)
- [x] Verdicts du porteur sur le troisième rejeu (28/11), utile / aboutit : **B08-F3 oui / oui**, **B27-F1 oui / oui**
  (juge non / non), **B27-F6 non / non**, **B26-F5 oui / oui** (juge utile : non)
- [x] Décision porteur (29/11) : l'application écrit elle-même l'état des semis et la réponse d'arrosage, **sans ligne
  de total**
- [x] Correction 6 commitée (29/11, `81dbca8`, non poussée), sans les lignes vidéo promo du carnet
- [x] **Correction 7 (29/11, non commitée, non rejouée)** — réponses calculées écrites par la boucle :
  - semis : `voir_pepiniere` avec `bilan_des_semis` ; liste vérifiée sur le potager 38, égale à la référence du porteur
  - arrosage : réponse, conseil et pluie écrits par l'application, si le jardinier parle d'arrosage
  - le texte du modèle est remplacé (semis : introduction gardée si courte et sans chiffre)
- [x] Suite complète après correction 7 : 9 261 réussites, 22 échecs (mêmes tests qu'avant)
- [x] Correction 7 commitée (29/11, `13f3c14`, non poussée)
- [x] **Arrosage notable (choix A, 29/11, non commité)** : « j'ai arrosé » propose une carte, avec ou sans culture ; la
  réponse à « quand as-tu arrosé ? » n'est pas notée. Suite complète : 9 265 réussites, 22 échecs connus
- [x] **Quatrième rejeu (29/11, accord 342)** : `rapports_evaluation/US343_rejeu4_20261129/` — B08 utile 17/17, aboutit
  13/16 ; B27 utile 7/15, aboutit 8/13 ; liste des semis montrée dans 15 dialogues sur 18
- [x] **Correction 8 (29/11, non commitée, non rejouée)** : B27-F3 (description des échéances), B08-F5 (culture demandée,
  réponse suivie), B13 (`fin_culture` proposable), contrôles du lanceur. Suite : 9 267 réussites, 23 échecs (22 connus +
  `us310`, durée). B27-F3 : les cartes suivaient un « oui » à une suggestion du compagnon
- [ ] **Avant G2** : `docs/EPIC 20 - COMPAGNON CLIENT DES CAPACITES/CONTROLES_AVANT_G2.md` — essais à la main (§1),
  décisions D1 à D6 (§3), causes communes à corriger (§4)
- [?] Mesure G2 complète (volume 4 617, environ 4,01 $) : après les points ci-dessus
- [ ] **Objectif G2 et priorités (29/11)** : voir la section « Objectif G2 » ci-dessus
- [?] Compagnon à capacités : les autres gestes manquants avant toute mise en production
- [ ] B27 : référence du porteur (29/11), dans la fiche B27-F6 : par semis en cours (lots ouverts et pleine terre) — graines semées,
  repiquées en godet, levées sur place, non levées, et le total (98 · 5 · 15 · 78)
  - 29/11, lu dans `lots_pepiniere.ou_en_est` (**non exécuté**) : lots 7 et 8 (sans quantité) rendus « quantité semée non
    notée » sans « non levé » ; lots clôturés 1 et 2 rendus sans leur levée (16, 11)
  - [?] Jeu de test : cornichon mis en godet (15/05) avant sa levée (24/05) ; tomate 2 plants d'origine « semis pleine
    terre » sans semis correspondant
- [x] Verdicts du porteur (28/11) : **B08-F3 non / oui** (question mal posée au tour 1) ; **B08-F6 non / non** (« quand
  arroser ? » attend un jour)
- [x] **Correction 5 (28/11, non commité, non rejouée)** — règle du porteur, calculée dans `app/services/arrosage.py` :
  - sans arrosage noté depuis 14 jours : pluie dite **et** « quand as-tu arrosé ? », puis date (réponse ou « inconnu »)
  - dernière eau = arrosage ou pluie ≥ 2 mm, tombée ou prévue ; réponse en fenêtre
  - hors canicule, toute saison : élevé 3-5 j, moyen 7-10, faible 15-21 ; canicule : 1, 2-3, 5-7
  - canicule : 3 jours et 3 nuits au-dessus des seuils bas de la zone (océanique, continental 18/31 ; méditerranéen 21/34 ;
    montagnard 18/32)
  - besoin : fiche culture ; sinon table du porteur ; sinon « moyen » ; hors fiche, dit comme une supposition
  - vérifié sur le potager 38 avec la météo du 28/11 : tomate « entre le 4 et le 6 décembre » ; 5 018 car. au pire
- [x] Suite complète après correction 5 : 9 245 réussites, 23 échecs ; 22 connus, 1 de durée (`us310`, réussi seul)
- [?] 37 fiches sur 55 (`potager_test`) sans `besoin_eau` : à renseigner au référentiel ?
- [?] La date n'existe que pour le compagnon à capacités et les assistants MCP, pas sur les écrans ni au bot actuel
- [ ] B27 : la pépinière n'est lue au 1er tour que 10 fois sur 18 (sinon le carnet) ; B27-F1 et F2 oublient le cornichon
  repiqué en partie
- [ ] Un arrosage ne peut pas être noté par le compagnon (`ecritures.TYPES_GESTE` sans « arrosage ») : il propose une
  « observation » (B08-F6, B08-F3) — correctif ou US à décider
- [ ] Au déploiement : réingérer le corpus (4 fiches modifiées)

**Défauts relevés à corriger** (compagnon)

- [x] **Corrigé le 28/11, commité, non poussé** (vue allégée `compagnon/compaction.py` : pépinière 2 445, plan 2 998, « que faire » 3 947 ;
  **non rejoué sur le modèle**) — le compagnon ne reçoit que 6 000 caractères d'un résultat d'outil (`compagnon/fil.py`, CA4 d'US-343).
  Pépinière : 16 304, il ne voit que le lot 3 et le début du lot 1 ; lots 9, 8, 7, 2 jamais vus (mesuré le 27/11).
  G2 : 66 dialogues sur 432 concernés (que_faire_maintenant 28/40, voir_plan 25/77, voir_pepiniere 22/28, consulter_carnet 3/69, voir_meteo 1/102)
- [x] Verdicts B23-F1 et F4 maintenus oui / oui par le porteur, coupure connue (28/11)
- [ ] La liste des choix rendue par l'application est retirée de la question (B04-F7) : l'afficher
- [ ] « demande au jardinier quand il a arrosé » ignoré ; affirmation sans lecture non relevée par le code (B08-F4)
- [ ] Dit pouvoir « compléter la fiche » sans en avoir le moyen (B05-F6)
- [ ] Une réponse « je ne sais pas, mais note quand même » est refusée à tort (garde du 27/11)
- [ ] B23-F4, tours 3 et 4 : « Je te montre la carte ? » répété, aucune carte préparée (verdict porteur : oui / oui)
- [?] Deux cartes au même tour : la seconde remplacerait la première (lecture du code, **non testé**)
- [?] Une carte acceptée d'un « oui » peut porter ce que le compagnon a avancé (« levée constatée » seulement attendue)

**Relecture de B16-F2 (porteur, 27/11)** — verdict reporté : non / non ; B16 inchangé (comparaison préservée)

- [ ] Fiche fausse : l'application ne gère **pas** de réserve de graines (conservées, non semées)
- [ ] `voir_stock` se décrit comme « stock de graines et de plants » ; le compagnon a présenté des graines **semées**
  comme des graines restantes (haricot 50, radis 8). Ni le code (« rien d'inventé ✅ ») ni le juge ne l'ont relevé
- [x] Nouveau besoin **B27** « semis ou repiqués » (6 formulations, potager rempli) — tests 196 ✅, **commité, non joué**
- [x] B27 relu : juste (28/11)
- [?] Les lectures actuelles disent-elles la levée et le repiquage en pleine terre ? **non vérifié**
- [?] Attendu de B16-F3 : dire qu'il n'y a pas de réserve de graines (proposé, non appliqué) ; « stock graines ». B16-F1, F4, F5 portent sur le stock en général

- [x] Carnet lu sur **6 mois** par défaut au lieu de 12 (porteur, B17-F5) ; maximum inchangé à 12 — commité et poussé (28/11) ;
  vaut aussi pour les assistants connectés (MCP)

**Constats du porteur sur la pépinière (27/11)**

- Seuls les lots **3** et **9** restent ouverts avec quelque chose à repiquer ; 1 et 2 clôturés, 7 et 8 sans graines
- [ ] Garde-fou voulu : aucun semis ni plantation sans quantité. Telegram (US-021) et compagnon la demandent ; le service
  (`valider_evenement`) ne l'impose qu'à plantation, vente, perte de godets — **pas au semis**. Autres portes non vérifiées
- [ ] Anomalie lue dans les données : lot 2 **clôturé** mais « repiquage en retard de 211 j » ; lot 7 sans graines, « en retard de 190 j »

**Défauts du jeu et de la mesure**

- [x] **Corrigé le 28/11, commité, non poussé** (il lit la même vue que le compagnon, 6 000 ; traces à 20 000). Les traces du 27/11,
  coupées à 4 000, **ne permettent pas un rejugement fidèle** : il faut rejouer
- [x] Constat d'origine : le juge ne lisait que les 1 500 premiers caractères de chaque résultat d'outil : 265 dialogues sur 432 en ont un
  plus long. B23-F1 : « Courgette (lot 1) inventée » est **faux**, le lot existe. Effet sur 50 % / 48 % **non mesuré** ;
  à corriger puis rejuger les traces (coût à annoncer)
- [ ] Les traces gardent 4 000 caractères au plus : le relecteur ne peut pas tout vérifier (données des potagers de test :
  `relecture/DONNEES_POTAGERS.md`)
- [ ] B05-F6 : attendu du radis appliqué au cerfeuil tubéreux
- [ ] B13 : joué sur le potager neuf, sans haricot en place
- [?] B05-F2 : « sous abri en février » absent de ce que voir_calendrier rend — calendrier ou attendu faux ?
- [x] « Sans parcelle » (porteur, 28/11) : deux cultures identiques non localisées ne se distinguent pas (stock groupé par
  culture et variété). B25 / B26 inchangés, sans « Sans parcelle » (confirmé)
- [ ] Lu dans le code, non testé : `parcelles_avec_culture` ignore les cultures sans parcelle ; avec une plantation sur une
  parcelle et une autre non localisée, Telegram affecte la parcelle **d'office**. À intégrer au lot A (écarts Telegram / PWA)
- [?] Juge sévère (ex. B15-F7 refusé par le juge, accepté par le porteur)
- [ ] Le lanceur marque ✅ des passages en erreur de connexion ; en-tête « rempli 33 » faux

**Arbitrages en attente (porteur)**

- [?] Culture inconnue : réponse issue d'une recherche web (géolocalisation, période, région) ? Aucune capacité
  n'existe ; à concilier avec « les sources d'abord, jamais d'invention »

### Écarts Telegram / PWA sur les gestes — US à créer

Inventaire : `docs/EPIC 20 - COMPAGNON CLIENT DES CAPACITES/ECARTS_GESTES_TELEGRAM_PWA.md` (14 écarts).
**Ne suffit pas à franchir G2** ; justifié par l'exactitude du carnet. À mener à part.

- [?] Feu vert du porteur et cadrage de l'US
- [ ] Lot A — parcelle (choix proposés ; « aucune trace de X sur Y »)
- [ ] Lot B — variété, « au potager ou en pépinière ? », nombre de pieds
- [ ] Lot C — fin de culture
- [ ] Lot D — pépinière (godet : variété, lot, graines ; contexte de semis ; lot d'origine)
- 💡 Plus tard : vente, levée, déplacement, parcelle à créer, culture non dite

---

## Vidéo promo 1 min — `videos/promo-30s/`

Chaîne et conventions : `videos/promo-30s/README.md`. La voix donne le tempo : pas d'animation avant les voix mesurées.

- [x] Espace de travail créé (28/11), non commité
- [x] Arbitrages du 28/11 : 16:9, Gaston seul, **60 s**, mi-mai Bretagne, réseaux sociaux ; cible **particuliers débutants et expérimentés** (la cible pépiniéristes est abandonnée)
- [x] 8 preuves vérifiées dans les fiches `doc_app` : dire « à plusieurs » (pas « communauté »), « il se souvient » (pas « il apprend »), pas de « catalogue MCP » ; réponse vocale sur Telegram confirmée
- [x] Scénario v1 (9 séquences, Léa débutante + Yann expérimenté), jeu de données v1, dialogues v1
- [x] Relecture du porteur (28/11) : pas de Gaston sur Telegram (bot « compagnon de terrain »), alerte de gel sur les **tomates** seules en S04, pas d'adresse affichée, fournisseurs de modèles par leurs logos et jamais à la voix → v1.1 des dialogues (139 mots)
- [x] Dialogues v1.1 validés par le porteur (28/11)
- [x] Voix générées (28/11) : 9 WAV dans `03_voix/wav/`, 751 caractères (≈ 0,012 $), voix `voice_592` de l'app, **45,4 s** de parole ; script `03_voix/generer_voix.py`
- [x] S04 reprise (28/11) sur un ton d'alerte demandé par le porteur : « Attention ! … Vite, n'attends pas : je te propose de sortir un voile de protection. », 8,40 s ; total 47,2 s
- [x] Voix écoutées et validées par le porteur (28/11)
- [?] `COMPAGNON_PROACTIF` actif en prod ? (défaut `non`) : à vérifier avant diffusion, le film montre une alerte de gel
- [?] Seuil du veilleur pour une prévision à 1 °C ; texte réel du message de gel et du récapitulatif (à capturer en base de recette)
- [?] Logos Claude / ChatGPT / Le Chat à l'écran (décidé) : relire les règles d'usage de chaque marque avant diffusion
- [ ] Sous-titres incrustés obligatoires (lecture sans le son sur les réseaux)
- [x] Storyboard v1 (28/11) : 13 plans, 60,0 s, repères tirés des silences des WAV (±0,1 s) ; feuille de montage CapCut pré-remplie (plans, voix, musique coupée de 24,0 à 33,2 pour l'alerte)
- [x] Vérifié : bouton **Voile posé** sous les alertes (prépare le geste, à confirmer) → utilisé en S04_P02
- [x] Storyboard validé par le porteur (28/11)
- [x] Projet Claude Design « potager 2026 » lu (28/11) : le socle (7 vues), « Compagnon - Voix » et « Plan - Pistes » couvrent les planches A à E ; Telegram (F), Claude Desktop (G) et les illustrations (H) manquent
- [x] Feu vert du porteur (28/11) : planches A à G dans le dépôt, H en maquette Design
- [x] Planches H v1 publiées (28/11) dans la maquette « Film promo — illustrations » (https://claude.ai/artifact/Nk8VZhtTmKt6navZvxsCDq) : S01, S03_P01, S08_P01, S09, calques nommés, design system installé
- [ ] Relecture des planches H par le porteur
- [ ] Planches A à G (session suivante, en commençant par A et C) : lire le socle (vues Plan et Journal, mobile), « Compagnon - Voix » et « Plan - Pistes » du projet « potager 2026 »
- [ ] Affiner les repères au mot près (transcription horodatée) avant l'animation
- [?] Capturer en base de recette les libellés réels : récapitulatif Telegram, alerte de gel + geste voile, réponse Claude Desktop via le connecteur
- [ ] Brief Claude Design → planches → mouvements → `hyperframes init` dans `08_film/` → kit CapCut
- [?] SRT et transparence CapCut : à tester au premier rendu (fond vert en repli)

---

## Pense-bêtes (plus tard)

- 💡 Essayer un modèle plus fort sur quelques besoins, **après** le classement des causes
- 💡 Quantité déduite de la longueur des rangs (attente du porteur, relecture du 23/11)
- 💡 « Que faire ? » : ajouter semis, levées, récoltes prévues, données manquantes
- 💡 Au déploiement : réingérer le corpus (fiche « enregistrer un geste » modifiée)
- 💡 Avant livraison : `VERSION` et `PATCH_NOTES.md` pour les correctifs US-342
