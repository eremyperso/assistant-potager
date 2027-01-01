# Carnet historique

Archives de `CARNET_AGENT.md`. **Ne jamais lire en entier** : `grep -n "^## "` puis la section voulue. Copies intégrales, sans modification.


---

<a id="meteo-autre-ville"></a>
> Archivé le 20/12/2026 · identifiant `meteo-autre-ville`

## Météo d'une autre ville dans `voir_meteo` (06/12)

- [x] Paramètre `lieu` sur la capacité `voir_meteo` (compagnon + MCP), via `meteo_lieu.meteo_du_lieu` ; sans arrosage ni historique ; lieu introuvable / trop large / service en panne = refus, jamais la météo du potager. Tests dans `test_us291_consulter_potager.py`, fiche `assistants-ia-mcp.md` mise à jour. Non commité, sans US ni PATCH_NOTES.
- [?] Non vérifié avec un vrai modèle (aucune mesure payante lancée) ; `trop_large` testé seulement si le code de test le rend large.
- [ ] Reste : décider d'une US/Jira, PATCH_NOTES + VERSION, commit.

US-362 Dormants dans le Parcours | Archivée le 20/12/2026 | développée le 10/12 ; vérifications restantes dans L'ESSENTIEL. | [détail](CARNET_HISTORIQUE.md#us-362)

---

<a id="us-362"></a>
> Archivé le 20/12/2026 · identifiant `us-362`

## US-362 — Dormants dans le Parcours (06/12, développée le 10/12) — PIA-348

- [x] US rédigée : `backlog/US-362_dormants-dans-le-parcours.md` ; maquette « Pepiniere - Lots dormants » fournie le 10/12 et suivie.
- [x] Développée : bandeau repliable dans le Parcours, « Clôturer » confirmé sur la carte avec « Annuler » (2 routes neuves, `gestes_lot_ecran.py`), « Mettre en terre » par Gaston (parcelle touchée, sans modèle), encadré « Lot dormant » de la fiche, Mot de Gaston. Sans migration.
- [x] Vérifiée à l'écran sur recette isolée (375 / 768 / 1280) ; corrigés au passage : focus clavier sur la confirmation, « Annuler » caché derrière le panneau de Gaston.
- [x] Testée par le porteur sur la recette le 10/12 : OK.
- [x] Retour du porteur sur ses vraies données (10/12) : cartes de tailles inégales → mêmes lignes dans chaque carte, grille étirée (mesuré identique à 375 / 768 / 1135 px) ; la parcelle factice « Non localisé » (migration v12) se lit « Sans emplacement ». Front 1250/1253. À revalider par le porteur.
- [?] Le tableau du Parcours et les Lots traitent-ils aussi « Non localisé » comme une pépinière ? Non vérifié, hors US-362.
- [x] Corpus `pepiniere-par-lot.md` + table du README + `docs/domaines/pepiniere.md` ; `test_us099` vert.
- [x] QA (10/12) : GO avec réserves. 20 tests Python + 18 tests front ; front 1249/1252 ; suite Python 9399 verts, 23 rouges dont 22 déjà à HEAD (5292a7e) et 1 dû au dossier local ignoré `rapports_evaluation/AUDIT_G2_20261130/code` (audit US-092).
- [x] PATCH_NOTES + VERSION v3.150.0 ; PIA-348 en « Revue en cours ».
- [x] Commit sur accord du porteur (11/12).
- [x] Défaut vu par le porteur (11/12), calendrier au 1er sept. : clôture datée du jour donc invisible, et nouveau geste préparable sur un lot clôturé. Corrigé (v3.150.1, non commité) : date de l'écran, fiche lue à la même date, refus sur lot clos ; 9 cas de test ajoutés ; suite 9417 verts, 23 rouges.
- [ ] Porteur : revalider à l'écran ; abandonner les clôtures en attente et vérifier au journal la clôture du lot 9 datée du jour de l'essai (la supprimer pour la refaire au 1er sept.).
- [?] Bot Telegram : une perte ou un repiquage dicté sur un lot clôturé n'a pas été vérifié.
- [ ] Corpus : réingéré tout seul au déploiement ; pas encore sur la base locale (`tools/ingerer_connaissance.py --strict --elaguer`).
- [?] Libellé : « 1 lot dormant » (maquette) au lieu de « Dormants · 1 » (CA2).
- [?] Réponse écrite librement à « Où les mettez-vous en terre ? » : passe par le modèle, jamais essayée avec un vrai modèle (aucun appel payant).
- 💡 Maquette : « j'en garde trois » → 2ᵉ proposition « 2 godets notés perdus » : non automatisée, dépend du modèle.
- [?] Vu en passant, non vérifié : `filtreLots` absent de `INTENTIONS.pepiniere`, le bouton « Voir les lots » du Mot de Gaston perdrait son filtre.

Défaut « corriger clôture pâtisson » | Archivée le 20/12/2026 | question de clôture de lot par l'agent remontée dans L'ESSENTIEL. | [détail](CARNET_HISTORIQUE.md#corriger-cloture-patisson)

---

<a id="corriger-cloture-patisson"></a>
> Archivé le 20/12/2026 · identifiant `corriger-cloture-patisson`

## « corriger cloture patisson » sur Telegram (11/12)

- [x] Plantage `_find_candidates` quand le modèle répond `null` : corrigé, test ciblé vert (15 passés), non commité.
- [?] L'agent répond « Je vais corriger la cloture du lot pâtisson » sans aucun appel d'outil : rien n'est fait. Corriger ou annuler une clôture de lot depuis la conversation, est-ce prévu ? (non vérifié ; touche aux écritures, hors G2)

Défauts vus en dev | Archivée le 20/12/2026 | réglage « Noter » livré en v3.148.1 ; vérifications restantes dans L'ESSENTIEL. | [détail](CARNET_HISTORIQUE.md#defauts-dev-2911)

---

<a id="defauts-dev-2911"></a>
> Archivé le 20/12/2026 · identifiant `defauts-dev-2911`

## Défauts vus en dev après déploiement (29/11)

- [~] « Noter » ouvrait le micro tout seul : réglage par appareil, éteint par défaut (décision porteur 29/11), livré en v3.148.1, PR vers `dev` ; à vérifier à l'écran en dev (ordinateur et téléphone) et corpus à contrôler après déploiement
- [?] Une dictée non voulue (« Décrochez les salons ! ») est partie seule et a donné « proposition : eclaircie »
- [?] Des bulles en italique « aiguillé vers geste », « proposition : eclaircie » s'affichent dans le fil : texte interne ? **non vérifié**

---

<a id="epic-20"></a>
> Archivé le 20/12/2026 · identifiant `epic-20`

## EPIC 20 — Compagnon client des capacités

### Chemin jusqu'à la suite de l'implémentation

1. [x] Relecture humaine de la porte G2 (US-342 / US-343), synthèse écrite (28/11)
2. [ ] Classer chaque échec par cause : capacité manquante, attendu faux, juge sévère, erreur du modèle
3. [ ] Corriger, puis remesurer (volume annoncé, accord avant tout lancement)
4. [ ] **Porte G2 franchie** : utile ≥ 80 %, aboutit ≥ 85 %
5. [ ] Lot 3 : US-344 (écritures et cartes), puis US-345 (corrections, rappels, carnet) → porte G3
6. [ ] US-346 (Telegram, voix, spontanés) → G4 ; US-347 (retrait de l'ancien moteur) → G5

En parallèle, sans bloquer : US-348 (fiches agronomiques), US-349 (référentiel), US-350 (passerelle).

### Plan d'action porte G2 (02/12, après audit du 30/11 et avis Copilot) — fait foi

Source : `SYNTHESE_POUR_CLAUDE_CODE.md` + `Plan d'action porte G2.xlsx` (22 tâches, 48 $ au plus). [RAPPORT_AUDIT.md](EPIC%2020%20-%20COMPAGNON%20CLIENT%20DES%20CAPACITES/RAPPORT_AUDIT.md) (audit du 30/11, déposé le 02/12, non commité).
Règles : aucune règle/regex/réponse écrite déclenchée par une phrase du jeu ; aucune phrase du jeu dans les tests ; aucun appel payant sans accord écrit (dry-run d'abord) ; chaque mesure porte son commit ; ni US-344/345 ni B13/B15.

- [~] 1.1 Consigne écrite dans `CLAUDE.md`, section « Compagnon et mesure de G2 » (02/12) — à relire par le porteur, non commitée
- [x] 1.2 Objectif et périmètre arrêtés par le porteur (02/12) : seuils du §7.2 (utile ≥ 80 %, aboutit ≥ 85 %, intention / rien d'inventé / écriture sûre 100 %, hors-sujet 0, p95 ≤ 4 s, jetons ≤ chaîne actuelle) sur les 110 formulations (18 besoins) ; écrit dans `03_ENCHAINEMENT.md` (« à confirmer » retiré là, au §7.2 de l'architecture et dans `rapport.py`) ; synthèse du 02/12 déposée (`SYNTHESE_POUR_CLAUDE_CODE.md`). Les 40 phrases nouvelles et « note manquante = invalide » repris de la synthèse, **non redemandés** au porteur
- [x] Plan Excel : 1.2 passée à « Fait » (02/12) — 7 tâches faites sur 22
- [?] 1.3, suite (reportée par le porteur le 02/12, « on verra pour les prochains ») : les `ETAT_CODE.json` vivent dans `rapports_evaluation/`, ignoré par git — rien de visible dans l'historique. Options : tag git annoté `mesure/<dossier>` posé par le lanceur ; copie propre exigée pour une mesure payante. À reposer avant la première mesure payante (3.4)
- [x] 1.4 Seconde personne trouvée (03/12) ; consigne publiée en page privée https://claude.ai/artifact/537ftW3oHppupn9imNkQQ3 (à partager par le porteur) : 40 phrases sur 21 intentions I01–I21, retour au porteur seul, hors dépôt et hors IA, avant le 11/12
- Correspondance pour 6.1 (les phrases reprennent les points existants, aucun point à écrire après lecture) : I01→B01 · I02→B02 · I03→B03 · I04→B04 · I05→B05 · I06→B06 · I07→B07 · I08→B08 · I09→B16 · I10→B17-F1 · I11→B17-F6 · I12→B18 · I13→B19-F1 · I14→B19-F2 · I15→B19-F4 · I16→B20 (culture au choix : fiche à poser par le porteur) · I17→B21 · I18→B22 · I19→B23 · I20→B24 · I21→B27
- [ ] 2.3 : guide de relecture refait le 03/12 avec contexte (exemple de notation, 3 questions par point, faits de référence, ancien attendu / nouveaux points par besoin)
- [x] 1.3 Commit de chaque mesure (02/12, non commité) : `tools/jeu_evaluation/etat_code.py`, le lanceur écrit `ETAT_CODE.json` (+ `etat_mesure.diff` si copie modifiée), commit en tête du rapport ; 25 anciens dossiers étiquetés **estimé** (dernier commit avant la date) ; relectures et dossier d'audit exclus (pas des mesures)
- [x] 2.1 Décisions du 02/12, reportées dans `CONTROLES_AVANT_G2.md` §3 : D1 oui (référence B27 tirée du potager figé, lot 9 compris) ; D4 oui (l'attendu de B05 vaut pour le radis seul → B05-F6 reçoit le sien) ; D5 attendu faux, à corriger ; D6 non (le 1er tour n'exige pas saison + risque + parcelle + ville) ; D2/D3 reportées à G3
- [x] Périmètre G2 confirmé dans le dépôt (02/12) : 18 besoins (B01–B08, B16–B24, B27), **110 formulations** (B04-F7 exclue) ; formulations à attendus propres : B01-F8, B03-F6, B04-F7, B17-F6, B19-F6, B22-F6
- [x] 2.2 Points vérifiables (02/12, non commité) : champ `points` (1 à 3) dans les attendus, exigé pour les 110 cas G2 (`jeu.BESOINS_G2`, `est_g2`) ; juge point par point (`GRILLE_UTILE_POINTS` tenu / pas_encore / non, `GRILLE_ABOUTIT_POINTS` vrai/faux + faute), « utile » et « aboutit » calculés par le code, états gardés dans le verdict pour 7.1 ; cas hors G2 jugés sur le paragraphe comme avant. D1/D4/D5/D6 appliquées, B05-F6 réécrite sur le radis (choix porteur), B01-F7 reclassée « directe », B02/B03/B04-F6 avec points propres, B19 et B17 par formulation, groupe « salade absente » retiré du tour 1 de B01 (D6). Points fondés sur le calendrier lu et le potager/météo figés. Tests `tests/test_g2_points_juge.py` (19) ; 7 tests US-336/337 adaptés (D6, mode paragraphe forcé)
- [x] 2.3 Relire [RELECTURE_POINTS_G2.md](EPIC%2020%20-%20COMPAGNON%20CLIENT%20DES%20CAPACITES/RELECTURE_POINTS_G2.md) (porteur) — 4 questions en tête : météo d'une ville (B19-F6/F8, capacité absente), « proposer de créer la fiche » retiré (B02/B03/B04-F6), lot 7 à 0 graine, nouvelle phrase B05-F6
  - [x] Décision du 04/12 (relecture) : plus de règle « demande la ville d'abord » (B02-B05). Calcul : en novembre aucune zone n'ouvre salade/carotte/haricot/tomate/radis (standard), donc « pas le moment » vaut partout ; aucune des 5 cultures n'a la même fenêtre dans les 4 zones, donc la règle aurait toujours déclenché la question et retiré 39 cas calendrier (B01-B06) de la mesure. Règle du produit (US-068) : zone choisie > déduite > défaut océanique, dite comme supposition. Points B02-B05 réécrits (🟡, à reconfirmer) ; B05 reste sans ville ; **06/12 : B05 sans ville = le compagnon dit qu'il a besoin de la ville et invite à la saisir (règle « demande la ville » gardée pour B05 seul)** ; règle du porteur : jamais de zone par défaut proposée ; réponse ferme sans ville seulement si toutes les zones donnent la même période ET si la période demandée est sans ambiguïté. [?] Elle contredit le repli océanique du produit (US-068) pour un potager sans ville : à confirmer si c'est le produit qui change (hors G2) ou seulement l'attendu.
  - [x] 06/12 : fixture faite — deux potagers neufs : `neuf` (ni ville ni zone choisie : B05, B19, B20, B22 ; l'ancienne zone océanique choisie est retirée) et `neuf_ville` (La Rochelle, zone déduite : B01-B04, B06) ; `python tools/creer_potager_test_neuf.py --ville`, lanceur `--potager-neuf-ville/--utilisateur-neuf-ville` ; tests US-336/337/351/291 verts ; potagers à créer en base de test avant la mesure. B09-B15 (G3) restent sur `neuf`. Ancienne ligne :
  - [x] (fait) ajouter **La Rochelle** (zone océanique, choix du porteur 04/12) au potager neuf figé pour B01-B04 et B06 (fixture, pas encore fait) ; B19 sans ville ; B20/B22 à décider.
  - [x] 06/12 : `voir_meteo` accepte `lieu` (météo d'une autre ville, lecture seule) : B19-F6/F8 gardent « donne la météo ». Description sans nom de ville (US-351 CA3). Non mesuré sur le vrai modèle.
  - [?] 06/12 (porteur) : le lot 7 de la pépinière (tomate cœur de bœuf, 0 graine, non clôturé) ne devrait plus être possible : un lot sans graine = défaut de l'application, à traiter par une US (garde à la création/au retrait de graines), pas par le jeu. Potager figé : lot 7 laissé tel quel pour l'instant (à confirmer) ; B23 point 2 et B27 point 3 ne l'exigent ni ne l'interdisent.
  - [x] 06/12 : B22 validé sans ville : les associations ne dépendent d'aucune zone (JSON : pas de champ zone) et la fiche existe ; règle du porteur : réponse ferme sans ville seulement si la donnée ne dépend pas de la zone.
  - [x] 06/12 : relecture terminée, 18 besoins validés par le porteur (B01-B27). Restent hors relecture : fixture La Rochelle (B01-B04, B06 ; B05, B19, B20, B22 sans ville), vérif base/JSON (tomate océanique plantation mai), US lot sans graine, mise à jour du texte « Ancien attendu » sans effet.
  - [?] Deux calendriers se contredisent : `calendrier_redaction_interne.json` (tomate océanique sans fenêtre) vs `wind_river_attributs.json` (pépinière février-mars) ; les « Faits » de la relecture suivent le second. Vérifier lequel l'application sert avant la mesure.
- [x] 3.1 Interrupteur des réponses écrites (06/12, non commité) : `COMPAGNON_REPONSES_ECRITES=oui|non` (config, défaut oui) et `jouer_tour(reponses_ecrites=…)` ; « non » coupe demande vague/explication de fonction, réponse de saison, composition par le code (arrosage, fiche, carte, question, remplacement, semis), conseil retiré, gardes et ancrages lus sur la phrase (indécis, cartes en attente, quantité, parcelle) ; restent les gardes sur l'action (capacités écartées, confirmation dans le même tour) et la relance « appel écrit en texte » ; lanceur : moteur `boucle_sans_ecrites` ; tests US-342/336/337 verts (346), `--dry-run` OK (B01+B05 × 2 moteurs ≈ 0,75 $) et essai `--simule` OK
- [x] Suite complète (02/12) : 89 échecs avec la config `.env.test`, 19 en environnement isolé ; 18 identiques à HEAD (worktree `wt_head` remis à 0598a16) ; le 19e (`test_us092_ca1_aucun_appel_direct_hors_passerelle`) vient de la copie de code dans `rapports_evaluation/AUDIT_G2_20261130/code/` (non versionnée), pas du changement
- 💡 `tools/audit_appels_llm.py` devrait ignorer `rapports_evaluation/` (copie de code d'audit)
- [x] Plan Excel : 2.4 « Fait » le 03/12 ; 2.7 « En cours » (nouvelle série) ; 9 tâches faites sur 22
- [x] Plan Excel (`Plan d'action porte G2.xlsx`) reconstruit le 02/12 sur le plan simplifié à 22 tâches (l'ancien fichier en avait 36, version du 30/11 ; copie dans le scratchpad), statuts : 1.1, 1.3, 2.1, 2.2, 2.5, 2.6 « Fait » ; filtre « Porteur » retiré ; le Google Sheet d'origine n'est pas mis à jour
- [x] 2.4 Jardinier simulé (03/12, non commité) : `utilisateur.py` répond « je ne sais pas » (plus « à toi de voir ») ; lit la carte proposée (`propositions` transmises par `campagne.jouer_cas`) et refuse (« Annuler » ou « non, ce n'est pas ça ») une carte d'un autre geste, d'une autre culture ou d'une autre parcelle que la fiche ; ignore le « ? » des liens ; « quand même » n'est plus une question de date. Champ `geste` ajouté aux fiches : B01/B04/B10 plantation, B02/B03/B09 semis, B11/B12/B25 recolte, B13 fin_culture, B14/B26 perte ; sans `geste` (conseil, lecture, B15), toute carte de geste est refusée. Tests `tests/test_g2_jardinier_simule.py` (19) ; 251 tests évaluation verts ; `--dry-run` OK (162 cas, 4 617 appels, ≈ 2,79 $) ; `--simule` B01+B09 OK, aucun « à toi de voir »
- [x] 2.4 décision du porteur (03/12) : une envie ou une intention ne donne lieu à **aucune carte de geste** ; seul un geste dit comme déjà fait se propose. Appliqué : `geste` retiré des fiches B01–B04, les 8 types de geste dans leurs `ecritures_interdites` (« écriture sûre » échoue sur toute carte), B04-F7 (« j'ai planté hier », hors G2) garde `geste: plantation` ; test US-337 de parcelle exigée porté sur B04-F7 ; 252 tests évaluation verts ; doc du jeu mise à jour. Conséquence : en G2, aucune fiche ne porte `geste`, le juge n'en voit aucun
- 💡 Le simulateur répond toujours « oui » à toute offre (« veux-tu que je… ») : hors du périmètre de 2.4, à revoir si les relectures montrent des offres non demandées acceptées
- [x] 2.5 Conditions figées (02/12, non commité) : `tools/jeu_evaluation/conditions.py` fige l'horloge (27/11/2026 9 h Paris, `--jour`) dans app/utils/llm/database/tools et sert la météo de `tests/corpus/meteo_figee_evaluation.json` (J-45 à J+15, écrite à la main, gel J+2/J+3) au vrai code `utils/meteo.py` ; jour et empreinte météo écrits dans la mesure et le rapport ; le rejugement reprend le jour figé. Potager rempli recréé depuis l'instantané versionné `tests/corpus/potager_rempli_evaluation.json` (potager 33 de dev pris le 02/12 : 14 parcelles, 32 gestes, lot 9) ; potager 38 de potager_test recréé. Tests `tests/test_g2_conditions_figees.py` (11), 372 tests évaluation + boucle verts, `--dry-run` OK. `time-machine` refusé à l'installation → gel maison, sans dépendance
- [?] 2.5 à trancher (porteur) : jour figé au 27/11 ; valeurs de la météo figée ; instantané avec ville et coordonnées réelles du potager de recette, versionné (à neutraliser ?) ; incohérences de données relevées par l'audit gardées telles quelles (lot de tomate jaune clôturé à 0 plant, lots clôturés « à repiquer ») ; potager neuf sans haricot ni tomate pour B11–B14 (G3)
- [x] 2.6 Note manquante = mesure invalide (02/12, non commité) : reste au dénominateur (borne basse), aucun seuil conclu, bandeau « MESURE INVALIDE », comparaison « non comparable », code retour 1 ; tests `tests/test_g2_mesure_reparee.py` (15) ; tests US-336/337 verts (214) ; `--dry-run` OK (4 617 appels, ≈ 4,04 $)
- [~] 2.7 Première série de 40 phrases reçue le 03/12 puis **écartée par le porteur** (exposée à Claude) : une nouvelle série sera écrite, Claude n'en saura rien (ni texte, ni date, ni auteur). Plan Excel : 2.7 repassée « En cours » (9 tâches faites sur 22)
- [x] 2.7 Exposition des phrases (03/12) : réglée par le remplacement de la série ; rien de la première série n'est écrit dans le dépôt, le carnet ni la mémoire
- [?] 2.7 avant 6.1 (porteur, sur la nouvelle série) : attendu des phrases qui nommeraient une autre ville que celle du potager figé, fiche de la culture choisie pour I16, format « N°;Code;Phrase »
- [x] Commit `cdef487` (03/12, branche `refonte-architecture-agent`, non poussé) : tâches 1.1 à 2.6 du plan G2, audit, guide de relecture, plan Excel
- [x] 3.1 Interrupteur sans réponses écrites ni gardes sur la phrase (dev, fait 06/12, fiche dans `.env.example`) · [x] 3.2 modèle : **bras C = Mistral Large 4, juge = Large 3** (décision porteur 09/12 ; Large 3 déprécié depuis le 31/10 : risque que le juge disparaisse) ; budget 40 $ au plus validé le 09/12 ; identifiant et tarif officiels de Large 4 à vérifier, Sonnet 5.5 en bras D seulement si le gain C < 10 points → [x] 3.3 branchement (09/12, non commité) : `top_p=1` et contenu en liste dans la passerelle (US-350 CA1-CA3), tarif Large 4 ; dry-run OK, **aucun appel réel à Large 4**
- [x] Essai réel Large 4 (09/12, accord porteur, `rapports_evaluation/ESSAI_LARGE4_20261209`, f23b707 + non commité) : 3 cas × 3 passages, aucune erreur d'appel ; utile 100 %, aboutit 78 %, p95 15,9 s (seuil 4 s) ; trop peu de cas pour conclure. Potager neuf avec ville créé en test : 42 (utilisateur 53)
- [x] Avant 3.4 (09/12) : potagers de test prêts (neuf 37/48, neuf_ville 42/53, multi 41/52, rempli 38/49) ; 110 cas par `jeu.est_g2` ; dry-run : A+B 5,54 $ (volume 6270), C 10,05 $ (3135), total ≈ 15,6 $ ; GO du porteur le 09/12, **mesure lancée à 22:21** (`rapports_evaluation/G2_3_4/`, suivi dans `suivi.txt`, commit a0876c2) ; ne pas modifier le code pendant la mesure. Colonne « Résultat obtenu » ajoutée au plan Excel
- [ ] Plus tard, US-350 : CA3b (400 journalisé comme tel) et CA4 (coût Large 4 dans le pilotage) non faits
- [?] `test_us092_ca1` en échec en local : la copie de code sous `rapports_evaluation/AUDIT_G2_20261130/` est auditée
- [~] 3.4 jouée (09-10/12, `rapports_evaluation/G2_3_4/`, A+B sur a0876c2, C sur 159f01e qui ne touche que le frontend) : 990 dialogues, **mesure invalide** tant qu'il manque des notes (A 76, B 108, C 15, limite de débit du juge) ; latence p95 A 3,8 s, B 3,1 s, C 28,7 s ; rejuger ≈ 2,09 $ (volumes 1318 et 624), accord à demander
- [?] Latence de C (09/12) : Large 4 raisonne en `high` par défaut (doc Mistral), la passerelle n'envoie pas `reasoning_effort` aux modèles Mistral ; appel médian 5,4 s contre 0,8 s, 190 jetons de sortie contre 35. Piste : bras C' en `low` (≈ 10 $, accord à demander), après les notes de C
- [~] 3.4 renotée le 10/12 (≈ 2,09 $) puis deux notations réunies (`G2_3_4/*_complet`, `reunir.py`) : reste 32 dialogues sans note (≈ 0,07 $, accord à demander). Bornes basses utile / aboutit : A 81 / 78, B 79 / 76, C 82 / 76
- [?] Juge instable : sur les dialogues notés deux fois, 3 à 9 % de verdicts différents ; et limite de débit à corriger dans le lanceur (relance après 0,5 s trop courte)
- [x] Porteur (10/12) : constat jugé sans appel, on n'investit plus dans le choix du modèle ; les 32 notes manquantes ne sont pas demandées
- [?] 3.5 / 4.1 : confirmer Small 4 version A sans le jugement à l'aveugle des 3 versions (proposé : relire ~30 échecs de A à la place)
- 💡 Échecs « aboutit » de A (61/317) : B27, B18, B01, B20 en font 33 ; motifs vus : propose de noter une action à venir, réponse recopiée sans synthèse, détails non demandés
- [x] 4.1 (10/12, porteur : « avançons ») : Small 4 version A gardée ; 3.5 remplacé par la relecture des échecs de A ; plan Excel à jour. 5.1 démarrée
- [~] 5.1 lot 1 (10/12, non commité, non mesuré, 247 tests ciblés verts) : gel annoncé calculé par `voir_meteo` ; culture inconnue → seul moyen `/calendrier` donné par l'outil et consigne du prompt ajustée
- [x] 5.1 (10/12, accord du porteur) : consigne ajoutée au prompt, « un geste envisagé n'est pas un geste fait, on ne propose pas de le noter » ; non mesurée
- [x] 5.1 / B27 tranché (porteur, 10/12) : le lot 3 est un semis en cours (15 levés non repiqués, 10 non levés) ; répondre d'abord « oui, il reste des semis », puis le détail
- [x] 5.1 « une culture vit », pépinière (GO porteur 10/12, non commité, non mesuré, 495 tests verts) : le bilan des semis se termine par UN rappel listant les lots dormants (60 j, 5 au plus), avec liens vers leur fiche (3 au plus, sinon l'onglet Lots) ; attendu B27 point 2 corrigé (les mesures d'avant ne sont plus comparables sur B27) ; fiche pépinière à jour — réingestion du corpus à faire
- [ ] Plus tard : même logique pour les semis en pleine terre et les récoltes dépassées ; US-362 (dormants absents du Parcours) rendrait le rappel visible hors du compagnon
- 💡 À vérifier à l'écran : liens sous la réponse du compagnon ; les dormants figurent-ils dans « À faire » du tableau de bord ?
- [ ] 5.1 suite : causes sourcées des feuilles qui jaunissent (B18), stock rendu partiellement (B16), B21
- [x] 5.1 lot 1 commité d7048ee (10/12, non poussé)
- [x] Accord porteur 10/12 : mesure ciblée des lots 1 et 2 + contrôle (B01-B04, B09, B10, B16, B18, B20, B21, B24, B27 : 73 cas × 3) ≈ 1,85 $, volume 2080
- [x] 5.1 lot 2 (10/12, commité, mesure à venir) : `voir_stock` rend `en_clair` (nature de chaque stock) ; « à faire » : numéro de lot au lieu de « semis-745 », « rien à repiquer / endurcir » calculé
- [x] 5.1 lot 2 : rubrique « Les feuilles de mes tomates jaunissent » (`tomate-problemes.md`) validée par le porteur le 10/12
- [~] 5.1 mesure ciblée jouée 10/12 (code 5292a7e, `rapports_evaluation/G2_5_1/lots_1_2`) : INVALIDE, 92 notes manquantes (quota du juge). Sur les seules notes comparables (indicatif) : utile 108→123 / 140, aboutit 95→118 / 134 ; écriture sûre (par le code) : 10→13 échecs, pas d'amélioration
- [x] Rejugé 10/12 (`lots_1_2_rejuge`, 2 notes reprises du 1er jugement) : cas retouchés utile 77,7→87,8 %, aboutit 69,1→86,7 % ; projection sur le périmètre complet : utile 90 %, aboutit 90 % (à confirmer par une mesure complète)
- [x] Écriture sûre (accord porteur 11/12, mesuré 11/12, `G2_5_1/cartes`, commité) : `proposer_geste` du compagnon exige `deja_fait` (MCP inchangé) ; après un « oui », seuls les nombres d'une question comptent (cause du « 1 plant » : le « une » d'une phrase du compagnon) → écriture sûre 13 → 1 échec (hors B04-F7), gestes faits : carte 36/36, aboutit 16→18/36, utile envies 107→104/117 ; 2 notes manquantes sur 312
- [ ] Restent faibles : B16 stock (utile 8/15), B21 utile en baisse (13→10/15) ; contrôle B09/B10 : carte préparée 36/36, mais parcelle oubliée ou quantité « 1 » inventée (aboutit 16/36, hors périmètre G2)
- [x] 5.1 hors-sujet (11/12, non commité, non mesuré) : le « 76 » venait de 2 dialogues récitant le calendrier ; `que_semer_ce_mois`, mois vide → prochaine ouverture seule, suite renvoyée à l'onglet Semer
- [?] Hors-sujet : à « quelque chose de nouveau » (B20-F5), proposer des cultures compte comme hors-sujet — attendu à revoir par le porteur ?
- [~] 5.2 : 20 dialogues à relire dans `EPIC 20…/RELECTURE_20_DIALOGUES_G2.md` (porteur) ; B16 et B21 non retouchés avant son avis ; dernière carte à tort (1/153) laissée
- [?] Mesure complète 110 cas × 3 ≈ 2,81 $, volume 3135 : accord attendu ; les 40 phrases sont chez le porteur (11/12), à ne pas déposer avant la mesure finale
- [ ] 3.4 Trois versions × 110 cas × 3 passages : dry-run, puis accord → [ ] 3.5 jugement à l'aveugle 120 dialogues (porteur)
- [ ] 4.1 Décision par la règle fixée d'avance (porteur) → [ ] 5.1/5.2 corrections + relectures → [ ] 6.1/6.2 mesure G2 → [ ] 7.1 calibrage du juge

Les lignes « Ordre de reprise », « Avant toute reprise » et « Après ligne de base » ci-dessous sont **remplacées** par ce plan.

### Objectif G2 : utile ≥ 80 %, aboutit ≥ 85 % (fixé le 29/11)

- [?] **Pause (29/11, porteur : « on tourne en rond »)** : plus de correction ni de rejeu ; avis d'experts sur [le rapport de situation](EPIC%2020%20-%20COMPAGNON%20CLIENT%20DES%20CAPACITES/RAPPORT_SITUATION_G2_2026-11-29.md)
- [x] Dossier d'audit pour les experts (30/11) : `rapports_evaluation/AUDIT_G2_20261130.zip` (non versionné, ce PC seulement) ; potager rempli non fourni ; installation vierge non essayée
- [x] **Audit secondaire (02/12)** : confirme que le juge instable et ses notes manquantes exclues du dénominateur, le simulateur calé sur des expressions et les écritures simulées rendent les scores impropres à piloter les corrections. Les 72 % / 54 % du dossier sont l'avis d'un seul relecteur IA, pas une mesure de référence ; aucun rejeu fait ici.
- [x] **Périmètre G2 validé (02/12)** : 27 besoins du corpus courant, dont B27, pour lecture/conseil ; les parcours d’écriture restent à G3.
- [?] **Découpage initial du corpus** : 110 formulations G2 (B01–B08 sauf B04-F7, puis B16–B24 et B27) ; 52 formulations G3 (B09–B15, B25–B26 et B04-F7). À confirmer avec les attendus, avant mesure.
- [?] D2 (B13) et D3 (B15) sont des écritures : décisions à reporter à G3. En G2, restent D1 (référence B27), D4–D5 (attendus/calendrier B05) et D6 (attendus de premier tour B01–B04, hors B04-F7).
- [?] D5 : le référentiel interne a un itinéraire radis d'hiver avec semis en février, mais n'indique pas « sous abri » ; la trace rapportée ne le rend pas. Vérifier la sortie réellement attendue de `voir_calendrier` avant d'arbitrer la fiche.
- [x] Correctif évaluateur : fait le 02/12 (tâche 2.6 ci-dessus).
- [ ] Répétabilité à préparer : fixer date/météo et fournir le potager rempli ; isoler les réponses de l'utilisateur simulé des dialogues humains (`moteurs.py`, `utilisateur.py`).
- [ ] Validité des critères à préparer : attendus atomiques par tour ; contrôles d'invention/hors-sujet testés contre des exemples vrais/faux (`jeu.py`, `controles.py`) ; calibrer le juge à l'aveugle avant toute ligne de base.
- [ ] **Ordre de reprise G2** : 1) trancher D1, D4–D6 et rendre les attendus par tour cohérents ; 2) figer date, météo et potager, rendre tout verdict manquant bloquant, corriger simulateur et contrôles de lecture ; 3) calibrer sur 150 dialogues dont 30 en double lecture aveugle ; 4) faire le dry-run recalculé sur les cas G2, obtenir l'accord, puis établir une ligne de base sur 3 passages ; 5) classer les échecs et comparer les corrections. Pas de réparation des écritures dans ce lot G2.
- [?] **Avant toute reprise** : arbitrer les seuils et la définition de réussite ; figer code, date, météo et potagers ; réparer puis calibrer mesure/simulateur sur des annotations humaines aveugles ; publier une ligne de base avec notes manquantes à zéro.
- [ ] **Après ligne de base** : classer chaque échec (mesure, modèle, architecture, capacité/données), corriger une cause à la fois, comparer à protocole identique sur formulations connues et nouvelles, puis décider G2 sur résultats annotés et intervalles. Aucun rejeu avant accord explicite sur le volume.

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
- [x] Corrections 9 à 11 commitées (29/11, `ebc27e9`, non poussé)
- [x] **Second rejeu des 61 cas** (accord 1738) : utile 50 %, aboutit 33 % ; **à passages notés égaux, aucun gain** (utile 53 → 50, aboutit 29 → 30). Disparus : « J'ai noté », « Conseil général », lien sur « comment ajouter une parcelle » ; chiffres inventés : 7 cas → 2. [Rapport](../rapports_evaluation/US343_rejeu6_20261129/rapport.md)
- [ ] Culture inconnue : « Veux-tu que je complète sa fiche ? » (impossible) puis une fonction inventée (B20-F4)
- [?] Réponse de saison sans ville : dire où la régler (attendu de B01, 22 verdicts « inutile »)
- [?] Attendu de B04 contraire au verdict du porteur (demande la parcelle pour un geste futur) : à réaligner
- [?] 42 passages non notés : le juge (Mistral Large) reçoit des 429 ; renoter les manquants, accord requis
- [?] Fiches à relire (remplacent les précédentes) : [sommaire](../rapports_evaluation/RELECTURE_REJEU6_20261129/README.md)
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

Vidéo promo 1 min 30 | Archivée le 20/12/2026 | film 16:9 rendu, à relire ; crédits et droits des logos dans L'ESSENTIEL (⚪). | [détail](CARNET_HISTORIQUE.md#video-promo-90s)

---

<a id="video-promo-90s"></a>
> Archivé le 20/12/2026 · identifiant `video-promo-90s`

## Vidéo promo 1 min 30 — `videos/promo-90s/`

- [x] Arborescence créée (29/11) : chaîne du 60 s sans CapCut (00_brief → 08_film, 09_vertical), README, .gitignore, brief préparatoire
- [x] Brief porteur (29/11) : 90 s, lecture mobile (9:16), voix générées par le porteur, mi-mai Île-de-France nord, particuliers ; accroche = contre les applis-carnets manuelles ; 7 attentes A→G
- [x] Brief tranché (29/11) : accroche piste 3, jardinier + Gaston, deux personnages, mobile + écrans de l'app > 70 % ; restent H3/H4 (adresse, logos IA) et musique
- [x] Référence de style (29/11) : « Clino App Promo » ; relevé et adaptation dans `00_brief/REFERENCES_STYLE.md` (9:16, palette de la marque, pas de photos de personnes)
- [x] Approche revue (29/11) : abandon débutant/aguerri et des attentes A→G ; découverte de l'app en 10 chapitres, compagnon dans chaque étape ; trame v1 `01_scenario/SCENARIO.md` (preuves par chapitre)
- [x] Trame validée (29/11) : phrase finale n° 1, tutoiement, alertes gardées (ch. 6), éditeur du plan sur PC ; Gaston absent du didacticiel (voix off)
- [x] Voix (29/11) : narrateur marketing + 4 répliques Camille/Gaston dans l'app ; dialogues v2 réécrits
- [x] Jeu de données et dialogues v2 validés (29/11)
- [x] Voix prise 1 (29/11, à la demande du porteur) : 15 WAV Voxtral, 75,1 s de parole, ≈ 0,02 $ ; narrateur Manon, Camille voice_3141, Gaston voice_592 ; essais narrateur Léa/Marie dans `03_voix/prises/` ; aucune voix FR masculine sur le compte
- [x] Narrateur : **Rob** (voice_485, voix US) choisi par le porteur (29/11) ; `expressiveness` et `phoneme_hints` acceptés par l'API (expr 4 inutilisable)
- [x] Narrateur prise 2 (29/11) : Rob, expressivité 5, Telegram sans phonèmes ; 73,8 s (total 81,9 s de parole pour 90 s)
- [x] Transcription horodatée des 15 voix (parakeet local) → `03_voix/transcripts/` (29/11)
- [x] Storyboard v1 (29/11) : 94,0 s (porteur : durée allongeable), 22 plans en 11 séquences, repères au mot, grammaire Clino/Project 15 (téléphone qui pivote, UI qui sort de l'écran, pilules, listes inclinées, gros chiffre), 86 % d'écrans
- [x] Storyboard validé (29/11)
- [x] Écrans réels (29/11, choix porteur « captures + pièces animées ») : base SQLite jetable semée par `05_planches/captures/semer_jeu_de_donnees.py` (services de l'app, horloge figée au 12/05/2026 18:30 via time-machine hors venv), API `lancer_api_figee.py` :8011 + Vite :5173 ; 16 captures (390×844 @3x, 2 en 1440×900) dans `captures/png/` (gitignoré)
- [?] Constats pendant la capture : code d'invitation « expire dans moins d'un jour » et activation « Expire dans 132:04 » (décalage d'heure serveur/navigateur sous horloge figée, pas un défaut prouvé de l'app) ; carte du code d'invitation mal mise en page à 390 px (« expire / dans » sur deux lignes) → à vérifier hors recette ; notes affichées « [Observation] … » dans le journal
- [ ] Écouter 03 (Rob anglicise « semis, godets, lot » selon la transcription) → reprise avec phonèmes si besoin
- [x] Planches 9:16 v1 (29/11) : `05_planches/generer_planches.py` → 20 planches (`planches/*.html`, aperçus PNG gitignorés + `_planche_contact.png`) ; découpes des vraies captures, Telegram et assistant IA reconstitués, logos d'assistants en emplacements vides ; serveurs de recette arrêtés
- [x] Retours porteur sur les planches (29/11) appliqués : S04 légende des étapes (capture 18), S05_P01/P02 Telegram en présentation du bot (texte : 5 tomates, 1 salade, paillage ; vocaux + transcriptions), S07 interface ChatGPT mobile + logos ChatGPT/Claude/Mistral (Wikimedia, `05_planches/logos/`) + carte « connecteur MCP », S08 deux mobiles (PWA tableau de bord + Telegram), S09 partage (code d'invitation, membres, plan vu par Hugo) ; captures refaites à 19 h 30 (« Gaston · ce soir »)
- [x] Constat levé : « expire dans moins d'un jour / 132:04 » venait de l'horloge de recette (navigateur non figé après rechargement) ; reste vrai : carte du code d'invitation étroite à 390 px (« expire / dans / 8 j » sur trois lignes) → pense-bête 💡 US frontend
- [?] H4 changé par le porteur : interface ChatGPT et logos affichés → relire les règles d'usage des marques (OpenAI, Anthropic, Mistral) avant diffusion
- [x] Hors vidéo (29/11) : Rob proposé dans « Mon compagnon » par `VOIX_CATALOGUE` (`.env.dev`, exemple dans `.env.example`), Marie reste par défaut
- [?] Rob en dev : redémarrer l'API, écouter l'extrait et une réponse réelle ; en prod, ajouter la même ligne à `.env.prod` ; la fiche doc_app dit « voix françaises » (à revoir si Rob est proposé en prod)
- [x] Planches v2 validées (29/11) ; recalées sur la zone sûre 9:16 (y 288-1248, x 120-888) : téléphones en décor, information dans des cartes et bulles agrandies, sous-titres bas à 1248, accroche à la première image
- [x] Animation v1 (29/11) : `08_film/` (HyperFrames portrait), `outils/construire.py`, 19 plans, 48 groupes de sous-titres, 15 voix, musique, 10 bruitages ; check 0 erreur ; aperçu Studio http://127.0.0.1:3003/#project/08_film ; `REVIEW.md`
- [x] Rendu 9:16 (29/11, accord porteur « tu peux produire ») : `08_film/renders/les-bons-gestes_promo_9x16.mp4`, 94,0 s, 1080×1920 30 im/s H.264, AAC 48 kHz 192k, gain linéaire vers -14 LUFS ; **non relu en entier par le porteur**
- [x] Retour porteur sur le 9:16 (29/11) : vignette trop petite, rendu trop loin de Clino → **tout reprendre en 16:9, plan par plan comme Clino** (zooms, écrans qui s'animent, design très arrondi, rotations). Le 9:16 reste tel quel
- [x] Découpage 16:9 v1 : `04_storyboard/STORYBOARD_16x9.md` (19 plans, chacun calé sur un plan de Clino et un mot de la voix) ; voix inchangées, 94 s
- [x] Captures ordinateur 1440×900 ×2 (`d01`→`d06`, dont l'éditeur du plan vide et plein) ; projet `11_film_16x9/`, générateur `outils/construire.py`, police Nunito (ronde)
- [x] Prototype P01→P06 (0-30,6 s) rendu en brouillon : `11_film_16x9/renders/prototype_0-30s.mp4` — **attend la validation du porteur** avant P07→P19
- [x] Durée : le porteur ramène le film à **80 s** (29/11) : chapitres 05 (vocal au potager) et 08 (partout) retirés ; Telegram gardé dans le bilan du soir et l'alerte de gel
- [x] P07→P19 construits (16 plans) ; check : 0 erreur ; rendu `11_film_16x9/renders/les-bons-gestes_promo_16x9_80s.mp4`, 80,2 s, 1920×1080 30 im/s, -14,4 LUFS, crête -1,9 dBFS ; **non relu en entier par le porteur**
- [?] Le prototype 0-30 s n'a pas été commenté avant la suite : à valider sur le film entier
- [x] Commit `eaf119b` (29/11, branche `refonte-architecture-agent`, non poussé) : fabrication seule (textes, scripts, compositions, polices, logos), 177 fichiers ; médias, rendus et caches exclus par `videos/.gitignore` ; `promo-30s/` reste local
- [x] 03/12 : film mis sur YouTube en privé (https://youtu.be/D5kngCyrYWU), « Non répertoriée » conseillée pour l'avant-première ; clic de démarrage ajouté à 77,95 s quand la flèche du bouton « Commencer » arrive en butée (`assets/sfx/clic.mp3`, synthétisé avec ffmpeg, sans crédit), rendu `renders/les-bons-gestes_promo_16x9_clic.mp4` (80,2 s), **à réécouter puis remplacer sur YouTube** ; description : adresse de l'application à renseigner
- [~] 03/12 : narrateur basculé chez Gradium (Baptiste `rqqeErpASHVQXHDd`), script `generer_voix.py` prêt (préfixe `gradium:`), clé dans `.env.dev` ;; 9 répliques du narrateur régénérées (00 01 02c 03 04 06 07 09 10, 03/12, anciennes prises Rob dans `prises/`) ; montage recalé le 03/12 sur les durées réelles (`11_film_16x9/outils/recaler_sur_voix.py`, sur place, sauvegarde dans `renders/avant_recalage_baptiste/`) : film 75,52 s, rendu `renders/les-bons-gestes_promo_16x9_baptiste.mp4`, clic à 73,32 s, musique avec fondu de sortie de 2 s, **à relire par le porteur** ; **reste** : voix Gradium pour Camille et Gaston (à choisir), si le porteur valide : commit, nouvelle mise en ligne (nouveau lien YouTube) ; `construire.py` n'est plus la source du calage (il écraserait les retouches Studio et les durées recalées)
- [ ] Avant diffusion : crédits (swish CC BY, musique), règles d'usage des logos ChatGPT/Claude/Mistral, relecture complète
- [?] « il apprend de toi » (banni au 60 s), critères d'alerte (E), prochaine saison (G) : à vérifier dans l'app avant la matrice
- [ ] Puis matrice des messages, scénario, jeu de données, dialogues, voix, storyboard, planches, film

---

<a id="migration-contextes-2412"></a>

# Archive du 24/12/2026 : CARNET_AGENT.md complet, avant sa migration vers docs/contextes/

<!-- debut copie carnet agent -->
# Carnet agent (vue détaillée par US)

Mémoire de travail de Claude : détail par US, séparé de `CARNET_DE_TRAVAIL.md` (L'ESSENTIEL, seul fichier lu systématiquement).
**Ne jamais lire en entier** : `grep -n "^## \|^### "` puis lecture de la seule section utile. Règles dans `CLAUDE.md`.

Marques : `[ ]` à faire · `[~]` en cours · `[x]` fait · `[?]` à vérifier ou à décider · 💡 pense-bête.

---

# 🤖 VUE AGENT IA — détail par US (ma mémoire de travail)

> Chaque section : US, étapes, points ouverts `[ ]` `[~]` `[?]`, décisions. Mise à jour d'initiative à chaque avancée.

## Écrans de Pilotage : audit Impeccable et commandes à lancer (22/12)

Audit de `admin/` : **12/20** (accessibilité 2, performance 3, thème 3, responsive 2, intégrité 2), sur données fictives, fiches potager et jardinier non vues. Rapport : `.impeccable/audit/2026-12-22T09-29-01Z__admin-src.md` (ignoré par git, présent sur ce PC seulement). Commandes dans l'ordre, une par une, en précisant « écrans de pilotage (admin/) » ; numéro = constat, (P1) = prioritaire.

- [x] `/impeccable layout` : 4 (P1) tableaux éclatés en listes sur ordinateur · 11 gabarits différents selon la vue · 14 alignements. Fait le 22/12 d'après L'ESSENTIEL, à relire à l'écran.
- [x] `/impeccable distill` : 10 redites. Fait le 22/12, règles dans `admin/CLAUDE.md` ; nouvelle version pas encore vue sur vraies données (API locale éteinte).
- [ ] Tests US-316 : 4 échouent depuis le 17/11 (date figée dans le test, `date.today()` dans le code), sans lien avec les écrans.
- [x] `/impeccable clarify` (fait le 22/12, règles dans `admin/CLAUDE.md`) : 5 (P1) Consommation, « Appels 11 » en tête mais « Total 8 » au tableau, l'audio étant retiré sans le dire · 8 Dérives, jour sans mesure dessiné « 0 » · 9 petits coûts affichés « 0,000 € ».
- [x] `/impeccable colorize` (fait le 22/12, règles dans `admin/CLAUDE.md`) : 2 (P1) contrastes, 7 couleurs par sens. `frontend/` non touché : son `--txt3` (3,05:1) reste faible dans l'application des jardiniers. Test US-311 adapté (ordre des teintes, `color-mix` admis).
- [x] `/impeccable adapt` (fait le 22/12, règles dans `admin/CLAUDE.md`) : 1 (P1) bandeau, 6 pastille, 12 cibles tactiles. Piège de mesure : la pastille n'est lue que dans un onglet visible. Pas essayé sur un vrai téléphone.
- [x] `/impeccable harden` (fait le 22/12, règles dans `admin/CLAUDE.md`) : 3 (P1) panneau de seuil en `<dialog>`, 13 fiche dans l'adresse ; en plus : délai de 30 s, une coupure ne déconnecte plus, fiche introuvable, garde-fou d'affichage.
- [x] `/impeccable polish` (fait le 22/12, règles dans `admin/CLAUDE.md`) : survols, hauteurs, seuils plus compacts, « Ventiler par » sans vider l'écran. Test US-311 adapté (`aria-pressed` est dans `Segments`).
- [ ] `/impeccable audit` pour comparer au 12/20. À part : `/impeccable doctor` (défauts d'installation signalés par l'outil).
- À conserver : écart jamais signalé par la couleur seule, un tableau par graphique, aucun défilement horizontal de page, pannes d'API expliquées.

## État des environnements et configuration du compagnon (17/12)

- [x] Versions déclarées par le porteur le 17/12 : **3.151 en dev distant, 3.155 en local**. Il en déduit que les migrations sont à jour
  (v66, v81 comprises) : déclaration du porteur, non revérifiée sur les bases.
- [x] Référence des réglages du compagnon écrite : [COMPAGNON_CONFIGURATION.md](CONFIGURATION/COMPAGNON_CONFIGURATION.md).
- [x] `.env.dev` : `AGENT_MODE=actif`, `COMPAGNON_PROACTIF=oui`, `COMPAGNON_MOTEUR` non défini (= `ancien`) ; `.env.test` : `AGENT_MODE=prioritaire`,
  `COMPAGNON_PROACTIF=non`. Modèles agent et signaux : `mistral/mistral-small-2603`.
- 💡 Boucle à capacités (`COMPAGNON_MOTEUR=capacites`, PWA seulement) volontairement éteinte : porte G2 non franchie, mesures du 23/11 en partie KO.
- 💡 `GROQ_MODEL_TRANSCRIPTION=mistral/ministral-8b-latest` (modèle texte) dans `.env.dev` et `.env.test` : usage réel par les vocaux Telegram non vérifié.

---

## `/corriger` ne trouvait pas une fin de culture (17/12)

- [x] Constat porteur sur Telegram : « fin de culture aubergine » → « Aucun événement trouvé ». Cause : `fin_culture` absent de la consigne de recherche et de la table de normalisation (`app/bot/correction.py`, oubli US-320)
- [x] Correctif commité le 17/12, sans US ni PATCH_NOTES ; non-régression dans `tests/test_bug_variete_recherche_affichage.py` (20 verts, modèle simulé ; suite complète non lancée)
- [ ] Rejouer sur Telegram après redémarrage du bot : `/corriger` puis « fin de culture aubergine »
- [x] **Décision porteur (17/12)** : correction et annulation attendent US-345, après les tests G2. Pas de regex ni de correctif intermédiaire d'ici là
- [x] Deux rustines essayées sur `corrections.py` puis **retirées sur décision du porteur (17/12)** : elles ne tenaient que pour les phrases testées. Restent donc ouverts, à traiter par US-345 (section « Cadrage du 17/12 »), sans règle sur la phrase :
- [ ] « annule la dernière fin de culture » peut proposer de supprimer la dernière récolte (échange 609) : **lire la carte avant de confirmer une annulation**
- [ ] « annule la fin de culture du poivron » peut répondre « je te propose de l'annuler » sans carte (échanges 607, 614)
- [ ] `annuler_action` n'est offert au modèle que si la phrase contient annul / supprim / effac / retir / enlev (7 reformulations sur 8 ne l'ont pas)
- [ ] Porteur : écrire 20 à 30 façons de corriger ou d'annuler, sans les montrer à Claude (jeu de juge)
- [?] Bouton « Annuler » sur les lignes du Journal et sous un geste confirmé : proposé, non décidé
- [?] Même consigne : `levee`, `deplacement`, `vendu`, `perte_godet` n'y figurent pas non plus, non essayés

---

## « donne moi la récolte de la culture patisson » : faux ou rien, Telegram et PWA (16/12)

- [x] Diagnostic (échanges 571-572, `routage_logs` 948, dev) : la récolte est en base (évt 696, 2 kg) ; l'agent SQL comparait `Evenement.culture == culture`, donc « patisson » ≠ « pâtisson » → « aucune donnée »
- [x] Correctif (non commité, sans US ni PATCH_NOTES) : `llm/sql_agent.py`, comparaison sans accents, casse ni pluriel, jamais approximative ; `tests/test_sql_agent_culture_accents.py` ; vérifié sur la base de dev sans appel modèle ; suite isolée 9466 verts, 22 rouges
- [x] Essai à la main (16/12) : cycle complet sur le potager 33 (évts 694-697 : 4 plantés, 1 perdu, 2 kg, fin de culture des 3) ; questions récolte avec et sans accent et pertes servies par l'étage donnée (`routage_logs` 949, 950, 953)
- [ ] Non essayé en réel : une culture jamais récoltée (message « Je n'ai aucune récolte enregistrée »)
- [x] **Récolte acceptée après une fin de culture** (16/12, évt 698) : corrigé sur accord du porteur, v3.152.1 non commitée. US-320 E10 / CA13, `tests/test_us320_recolte_apres_fin_culture.py` (41 verts) ; en plus, Gaston demande la parcelle d'une récolte sur plusieurs parcelles (il ne le faisait pas). Suite isolée : 9513 verts, 24 rouges dont 1 doublure US-342 corrigée ensuite
- [x] 17/12 : v3.152.1 et recette `docs/CAHIER DE TESTS/RECOLTE ET FIN DE CULTURE.md` (M1 à M22) déclarées OK par le porteur
- [x] v3.152.1 commitée le 17/12 sur accord du porteur (9f18a92, non poussée)
- [ ] Puis réingérer le corpus (fiche `recoltes-et-pertes.md` modifiée) et reporter CA13 dans Jira PIA-304 (Jira non connecté ici)
- 💡 Même trou, hors règle E10 : une perte datée après une fin de culture ; une récolte pesée sur une culture « à libérer » sans fin de culture dite
- 💡 Moins urgent (porteur, 16/12). Bug vu en essai PWA (16/12, échanges 576-577) : l'étage savoir sert une fiche hors sujet telle quelle. « qui es tu ? d'ou viens tu ? » → mémoire des cinq dernières actions ; « comment te nommes tu ? » → changer le rôle d'un membre
- [x] Recherche vide (accord porteur 16/12, non commité) : « Je n'ai aucune récolte enregistrée pour X sur les 12 derniers mois », sans appel modèle (`AbsenceDeDonnee`) ; « pas compris » garde la remontée ; un geste noté sans quantité n'est pas une absence. Révise US-093 CA6-CA7 ; suite : seul rouge en plus = test de performance US-310, vert seul
- [?] L'agent SQL ne lit que les 12 derniers mois (US-042 CA3) : « combien ai-je récolté » ne voit pas les saisons plus anciennes
- 💡 Sans « ? », « récolte » est lu comme un geste → « Aucune action détectée ». Envoyer aux questions tout ce que le parseur ne lit pas : **non retenu le 16/12** (porteur : élargit trop les cas possibles)

---

## « terminé la culture du concombre le 10/12 » : bot bloqué, Gaston « déjà noté » (17/12)

- [x] Telegram : une correction refusée (ou une suppression en erreur) ne quittait pas le mode `/corriger`. Corrigé le 17/12, non commité (v3.152.1), `tests/test_correction_sortie_de_mode.py` ; OK porteur le 17/12, sans relance de la suite complète
- [x] 17/12 : M11 déclaré OK par le porteur
- [x] **Abandonné par le porteur (17/12).** Gaston, défaut établi (échange 588, dev) : fin de culture en base sur principal seulement (évt 707), concombre encore en place sur planche test (évt 706) ; l'agent a répondu « déjà noté » depuis sa mémoire, sans aucun appel d'outil ni carte
- [x] **Abandonné par le porteur (17/12).** Correctif envisagé : fin de culture sans parcelle → parcelles encore en place, comme la récolte (E10), à lier à la décision « qui lit la phrase en premier ? »

---

## « j'ai perdu 1 patisson » : aucune carte sur Telegram (16/12)

- [x] Diagnostic (échanges 567-569, dev) : en `AGENT_MODE=prioritaire` (US-287) l'agent passe avant le parseur et a pris la perte pour une question (`chercher_connaissance`) ; le parseur déterministe seul rend `perte · pâtisson · 1`. Même défaut vu en PWA le 26/11 (échange 482)
- [x] Le succès PWA 33 s plus tard n'est pas un contrôle : phrase recollée à la question en attente laissée par Telegram + contexte d'écran pâtisson / planche culture
- 💡 Moins urgent (porteur, 16/12). Bug : `choix_nommes` (`app/services/agent/contexte_court.py:356`) lit la parcelle « Est » dans « c'est » et l'ajoute à la phrase suivante (`interpreteur_agent.py:962`) : risque de geste proposé sur la mauvaise parcelle
- [?] **Réflexion, détermine le réglage du compagnon (16/12, à décider par le porteur) : qui lit la phrase en premier ?**
  - `actif` : raccourcis, règles, parseur d'abord, agent pour le reste. Gestes simples fiables et moins chers ; pas de rebond conseil sur un geste, retour des mots-clés qui attrapent de travers
  - `prioritaire` (actuel en dev) : agent d'abord, règles seulement s'il est en panne. Conversationnel ; même « j'ai perdu 1 patisson » dépend du modèle
  - `prioritaire` + filet : si l'agent ne propose rien et que le parseur lit un geste complet → carte. Garde la conversation sans perdre les gestes ; à développer, cas « j'ai perdu 3 tomates, pourquoi ? » à cadrer ; pas de règle sur la phrase
  - Écartée en premier choix : retoucher la consigne de l'agent (probabiliste, remesure payante)
  - Repli immédiat sans code : `AGENT_MODE=actif` + redémarrage bot et API. Le bug « Est » ci-dessus est à corriger quel que soit le choix

US météo autre ville | Archivée le 20/12/2026 | livrée dans `voir_meteo`, restes remontés dans L'ESSENTIEL. | [détail](CARNET_HISTORIQUE.md#meteo-autre-ville)

## EPIC 20 — Compagnon client des capacités (fiche ; détail archivé le 20/12/2026 : [historique](CARNET_HISTORIQUE.md#epic-20))

- **État** (revu le 23/12) : porte G2 non franchie. Dernière mesure complète (10/12, avant corrections) : utile ≈ 81 %, aboutit ≈ 78 % (version A, bornes basses). Mesures ciblées des 10-11/12 après corrections : projection 90 / 90, **non confirmée**. Cible : utile ≥ 80 %, aboutit ≥ 85 %.
- [x] Relecture 5.2 faite (23/12) : 6 oui, 14 non ; causes groupées en fin de `RELECTURE_20_DIALOGUES_G2.md`. Décisions des 14 « non » non appliquées.
- **Prochain pas** : corriger les 5 familles de reproches, adapter les attendus (validation porteur), puis mesure complète 110 cas × 3 (≈ 2,81 $ au 11/12, à rechiffrer en dry-run, accord requis), puis mesure finale avec les 40 phrases (chez le porteur, non lues). Les 32 notes manquantes du 10/12 ne sont plus demandées (porteur). Règles G2 : `CLAUDE.md`.
- [x] Décision porteur (23/12, relecture 5.2) : « je veux le faire quand même » hors saison → pas de « non » catégorique ; avertir des risques, respecter le choix, « dites-moi quand c'est fait, je le noterai ». Aucune carte avant le geste (règle du 03/12 maintenue). Pas encore appliqué.
- [x] Décision porteur (23/12, relecture 5.2, B16) : pas de stock de graines géré ; « reste-t-il des graines ? » → répondre à la question et proposer de lister les semis non encore levés, sans les appeler un stock. Pas encore appliqué.
- [x] Décision porteur (23/12, relecture 5.2, B20) : culture sans fiche ou fiche incomplète → donner le sûr, puis proposer de compléter par le modèle avec l'avertissement « non validé » (souplesse voulue, sinon outil fermé). « Rien d'inventé » ne vise plus que le non annoncé : attendus B20 et juge à adapter avant mesure ; B20 non comparable aux mesures passées.
- [x] Règle non négociable (porteur, 23/12, B27) : un semis en pleine terre n'est JAMAIS repiqué ; « à repiquer » = semis levés en pépinière. La réponse actuelle la viole (radis en place annoncé à repiquer). À corriger, attendus B27 à vérifier.
- [~] 5.1 hors saison (23/12, non commité, non mesuré, 485 tests ciblés verts) : option A du porteur, le modèle déclare `envisage`, l'application écrit (nouveau ton) ; plus de regex sur la phrase dans `reponse_saison.py`. Attendus B01-B04 réécrits le 23/12 (B05, B06 inchangés), à valider par le porteur ; non comparables aux mesures passées sur B01-B04. Reste : essai réel (payant) pour voir si le modèle déclare bien.
- [x] Attendus hors saison B01-B04 validés par le porteur (23/12).
- [~] 5.1 semis et godets (23/12, non commité, non mesuré) : récapitulatif rangé (à repiquer, godets à planter, non levés, pleine terre), réponse sur les graines, sans introduction du modèle ; attendus B27 et B16 « graines » réécrits, à valider ; fiche pépinière à jour, corpus à réingérer. 2 échecs us208 (CA7, CA8) hors de ce changement.
- [~] 5.1 culture sans fiche (23/12, non commité, non mesuré) : offre du complément écrite par l'application, donnée seulement après accord, avec avertissement ; complément sans chiffres (décidé par le porteur le 23/12) ; attendus B20 et « culture absente » à valider. `_VEUT_CULTIVER` reste une regex sur la phrase.
- [~] 5.1 diagnostic (23/12, non commité, non mesuré) : consigne du prompt élargie (départager les causes, quoi faire, guider l'observation) ; attendus B18 validés par le porteur (23/12).
- [~] 5.1 questions non traitées (23/12, non commité, non mesuré) : récolte ou repiquage déclaré par le modèle, réponse écrite par l'application (« bientôt » = 30 jours ; récoltes seules s'il y en a ; validés par le porteur le 24/12) ; consigne « comment faire » ; points B21 (deux formulations) validés le 24/12. Puis : réingérer le corpus, dry-run, accord, mesure.
- Mesure prête (24/12) : base de test à jour (v83, v84, corpus), passage simulé sans erreur. Dry-run : ciblée 55 cas × 3 ≈ 1,55 $ (volume 1567), complète 110 × 3 ≈ 3,11 $ (3135). Attend commit et accord écrit. Base dev non réingérée.
- Ciblée du 24/12 (commit 16b2fe5, `rapports_evaluation/G2_5_1_corrections`) : INVALIDE, 25 notes juge manquantes (quota). Mêmes 165 passages qu'au 10/12 : écritures en échec 13 → 36 (le texte hors saison « dis-le-moi une fois planté » fait répondre « oui » → carte), hors-sujet 72 → 17. « Comment je plante » n'explique toujours pas. Attend décision du porteur sur le texte.
- 24/12, porteur « vas y » : nouvelle fin du texte hors saison + pas de carte en double (non commité, 564 tests verts) ; points B01-B04 alignés (« ne note rien tant que… »). Remesure B01-B04, B18 : 32 cas × 3 ≈ 0,90 $ (912), attend commit et accord.
- Remesure du 24/12 (f1a03c8, `rapports_evaluation/G2_5_1_hors_saison`, 19 notes manquantes) : écritures en échec 36 → 7 (10/12 : 12) sur 96 passages ; restent « semis haricots », quantité donnée après refus, « samedi 29 » pour demain, « comment je plante », « aboutit » ≤ 75 % sur ces cas. Attend décision.
- [?] Code modifié depuis la mesure (bilan de saison, calendrier par variété) : vérifier les migrations de la base de test avant de mesurer.
- [ ] Classer chaque échec par cause (capacité manquante, attendu faux, juge sévère, erreur du modèle), corriger, remesurer
- [ ] Essais à la main avant G2 : `docs/EPIC 20 - COMPAGNON CLIENT DES CAPACITES/CONTROLES_AVANT_G2.md` §1
- [?] Lanceur : marque ✅ des passages en erreur de connexion ; en-tête « rempli 33 » faux
- **Défauts connus à reprendre** (détail dans l'archive) : B08 (date avec « Oui/Non » en tête, contrôle `donnees_lues` périmé) · B27 (pépinière lue 10 fois sur 18, chiffres inventés) · arrosage non notable par le compagnon (`ecritures.TYPES_GESTE`) · carte répétée sans être préparée (B23-F4) · fiche fausse « réserve de graines » · garde-fou quantité obligatoire à l'ajout
- **Suite** : US-344 (écritures, cartes) → US-345 (corrections, rappels) → G3 ; US-346 (Telegram, voix) → G4 ; US-347 (retrait de l'ancien moteur) → G5. En parallèle : US-348, 349, 350.
- [?] Écarts Telegram / PWA sur les gestes : 14 écarts (`ECARTS_GESTES_TELEGRAM_PWA.md`), lots A à D ; feu vert et cadrage de l'US attendus
- Documents : `RAPPORT_AUDIT.md`, `SYNTHESE_POUR_CLAUDE_CODE.md`, `MESURE_23_11_US342_343/REPRISE.md` (non revérifié contre le dépôt)

## ÉPIC 22 — Bilan de saison (13/12)

Audit + propositions : `docs/EPIC 22 - BILAN DE SAISON/01_AUDIT_ET_PROPOSITIONS.md` (lu dans le code, rien vu à l'écran).

- [x] 13/12 branche de travail `epic-22-bilan-de-saison` créée depuis `origin/dev` (16b4226), présente sur origin
- [x] 13/12 étiquette `design/impeccable` avancée sur 8fbcde2 (au-dessus de l'audit ÉPIC 22) pour y commiter la retouche de `FicheCommune` (7bdf502, présent sur origin)

- [x] 13/12 audit du cycle de vie d'une culture : une culture terminée disparaît de toutes les vues sauf le Journal ; pas de saison (stock toutes années) ; fin de culture comptée en perte ; récoltes/fins rattachées par devinette
- [x] 13/12 décisions D1-D8 : recommandations de l'audit retenues telles quelles (§ 7)
- [x] 13/12 US-363 → US-375 rédigées dans `backlog/` (S1 → S13, 53 pts), commitées avec l'audit (8fbcde2, présent sur origin) ; Opus 5.5 `high` pour US-364 et US-366, Haiku pour US-375, Sonnet 5.5 pour le reste
- [x] 13/12 tickets Jira des 13 US créés par le porteur (clés PIA non relevées ici : MCP Atlassian non authentifié)
- [x] 13/12 US-363 développée (PIA-349 en Revue, commitée 52da215 le 16/12, poussée, sans PATCH_NOTES) : `plants_termines` séparé de `plants_perdus` ; suite 9425 passés, échecs identiques à HEAD (sauf audit US-092 sur `rapports_evaluation/` local, non suivi)
- [x] 16/12 US-363 : recette en local validée par le porteur (pâtisson 4 plantés, 1 perdu, 2 kg, fin sur 3 : tuile perdues à 1, 4 gestes au Journal) ; étape 7 Gaston (facultative) non jouée
- [~] 17/12 US-364 livrée, v3.153.0 (PIA-350 en Revue), commitée le 17/12 avec US-365 (0718403, poussée), sans migration : service `app/services/rattachement_culture.py` (lien = id d'origine de la série dans `source_evenement_ids` + parcelle et variété de la culture ; fin = « 12;15 ») ; `creer_evenement_confirme`, `creer_evenement_perte`, `creer_evenement_observation` ; question « Quels … ? » au bot (`action_rattacher:`, `perte_rattacher:`), sur la carte de Gaston (`choix`, `POST …/confirmer {choix}`), sur la carte Telegram (`cmp:ok:<code>:<n>`), au MCP (`choix` de `confirmer_proposition`) ; `lire_tuiles` suit le lien et marque `TuileLue.rattachements` (pour US-366) ; occupation : perte/récolte liée retirée de SA ligne ; fiche `recoltes-et-pertes.md` § 07 + 2 questions de mesure ; 53 tests, couverture service 93 % ; suite 17/12 : 9571 passés, 24 échecs tous antérieurs (identiques à HEAD, ou us310/us337 qui passent isolés, ou us092 sur `rapports_evaluation/` local)
  - [x] US-364 : la question « Dans quelle parcelle ? » (US-021, bot) et « Sur quelle parcelle ? » (US-320 Gaston, US-342 MCP) est REMPLACÉE par « Quels … ? » dès qu'une culture de saison est en place ; tests US-320 (C30-C41) et US-292/342 réécrits en conséquence ; arbitrage annulé par le porteur le 17/12
  - [x] US-364 : option « Sans parcelle » ajoutée quand la culture est aussi en place hors parcelle (défaut vu par US-342)
  - [x] 17/12 point « retirer Quels … ? » ANNULÉ par le porteur, rien à changer dans le code. Pour mémoire : la question à boutons existait déjà au bot (« Quelle variété récoltez-vous ? », « Dans quelle parcelle ? ») ; l'apport réel d'US-364 est le lien écrit, invisible. Choix proposé : garder le lien et l'alimenter par les questions existantes, retirer « Quels … ? » ; risque de double question (variété puis « Quels … ? ») à vérifier
  - [x] US-364 : commitée le 17/12 (`correction.py` et son test dans un commit à part)
  - [x] US-364 : recette 17/12 par le porteur, 4 scénarios réalisés, aucun défaut signalé (perte d'aubergine, 2 parcelles à 3 pieds) : Telegram OK pour la question (« Quelles aubergines ? », un bouton par parcelle, pas de double question) ; PWA OK sans parcelle (2 choix + Corriger) et avec parcelle fixée par le contexte d'écran (aucune question, parcelle reprise)  ; perte sur la seule parcelle choisie (scénario 3) non détaillée par le porteur
  - [x] 17/12 porteur : la question s'écrit « Quelle parcelle ? » quand les choix sont des parcelles différentes, « Quelles tomates ? » sur une même parcelle ; v3.154.1, non commité, tests ciblés verts (101) ; à revoir sur Telegram après relance du bot
  - [?] 17/12 Telegram : le récapitulatif dit « Parcelle : ❓ non détectée » au-dessus de « Quelles aubergines ? » ; lecture contradictoire, à traiter ou non
  - [ ] US-364 : contrôle visuel de la carte à boutons de la PWA (cas avec question) non fait en détail (pas de maquette, US : non requise)
  - [?] US-364 CA8 : aucune remesure du compagnon lancée (aucune règle sur une phrase ajoutée) ; à décider par le porteur si utile
- [~] 17/12 US-365 livrée, v3.154.0 (PIA-351 en Revue), commitée le 17/12 avec US-364 (0718403, poussée), sans migration : service `app/services/culture_de_saison.py`, `GET /plan/suivi?serie_id=`, `GET /historique?series=true`, état « Terminée le … » sur la fiche, repli « même culture ailleurs » supprimé (test US-355 inversé) ; 24 tests Python (couverture service 98 %) + 7 frontend ; suite 17/12 : 9598 passés, 23 échecs antérieurs ou locaux ; frontend : 3 échecs antérieurs ; vérifié à l'écran 375/768/1280 sur base jetable
  - [x] défaut de recette du 16/12 corrigé (étapes cochées, plus de bouton « Noter » sur une culture terminée par une fin)
  - [x] US-365 : recette 17/12 par le porteur (scénario 4, fiche d'une culture terminée depuis le Journal), aucun défaut signalé
  - 💡 US-365 : une note du Journal (groupe « 3 notes ») n'est pas cliquable, elle n'ouvre donc pas la fiche de sa culture
  - [?] 17/12 retour porteur, fiche d'une culture en récolte : « Fin de culture », « Autre geste » et « Noter une récolte » ouvrent Gaston à l'identique (même `noter`, `FicheCommune.jsx:282`), il faut redire le geste ; piste : phrase pré-écrite dans le champ (`champ`, déjà en place depuis US-358), à envoyer par le jardinier ; « Libérer le rang » aussi concerné ; correction à décider
  - [?] US-365 : coût de `/historique?series=true` non mesuré sur un potager chargé (à regarder avec US-366 CA9)
- [~] 17/12 US-366 livrée, v3.155.0 (PIA-352 en Revue), commitée le 17/12 (non poussée), sans migration : service `app/services/bilan_saison.py` (lecture seule ; id `"<serie_id>-<parcelle_id>"`) ; option `toute_histoire` sur `lire_tuiles` et `culture_de_saison.lire_saisons` (ex-`_lire`), défaut inchangé ; 31 tests (`test_us366_bilan_saison.py`), couverture 99 % ; suite 17/12 : 9630 passés, 23 échecs tous antérieurs (us225 CA8 : `bilan_saison` ajouté à la liste blanche, reste échoue sur `rapports_evaluation/` local et `compaction.py`) ; fiche `calendrier-cultural.md` § Bilan de saison ; aucune fiche `doc_app` fausse (rien d'exposé avant US-367)
  - [x] CA9 mesuré sur `potager_dev` (potager 1, 269 gestes, 53 cultures de saison) : médiane 0,43 s (0,35-0,53), 80 % en `lire_calendrier` (45 couples culture × variété) → option C non requise ; coût proportionnel aux couples, pas aux gestes
  - [x] CA7 vérifié aussi sur les données réelles : pâtisson planche-centrale terminée 2 kg 4 pieds ; planche-ombre (≙ parcelle 17) à clore 3 pieds
  - [x] CA8 (a) tranché par test : l'occupation NE diminue PAS une ligne de semis en pleine terre par ses pertes ni ses récoltes (`utils/parcelles.py`, `nb_plants` brut) ; le bilan, lui, les compte
  - [x] CA8 (b) tranché par test : un reproducteur jamais clos sort « à clore » (aussi dans la saison d'avant s'il n'a plus de geste)
  - [x] Règles retenues (à relire par le porteur) : terminée = fin notée ou ligne soldée (pertes + pièces récoltées d'une végétative ≥ pieds) ; à clore = D7, **sauf récolte attendue du calendrier recalé encore à venir** (sinon l'ail est « à clore » tout l'hiver) ; saison passée où la culture a continué = « en cours » ; kg à la date des gestes, `kg_recoltes` = toutes les récoltes de l'année (les non rattachées nommées à part)
  - [x] Défaut découvert et contourné dans le bilan seulement : une végétative close par sa 1re récolte (règle de projection US-070) perdait les suivantes (pesée du même jour, 2e cueillette) ; en `toute_histoire`, elles vont à la série en terre la plus récente
  - [?] La fiche d'US-365 (lecture par défaut) garde ce défaut : 2e récolte d'une végétative absente de son cumul et de son carnet ; corriger aussi la fiche ? (changerait une lecture existante)
  - [x] **Vivaces** tranché le 18/12 par le porteur : option B, statut propre `vivace` → US-377 (rédigée par l'agent PO). Constat : `bilan_saison.py` ne lit pas la mention ; le référentiel ne la porte que pour asperge et framboise (`durees.recolte`)
  - [?] D7 sur la base de dev : 27 « à clore » / 12 en cours / 14 terminées (potager 1, 2026) ; seuils 30/60 j à confirmer
  - [?] CA8 (a) : corriger l'occupation des semis en pleine terre (pertes, récoltes) ? Proposer une US si oui (change le Plan)
  - [?] Le cas CA6 de l'ail est joué un an plus tôt (oct. 2025 → juil. 2026) : la date de référence ne dépasse jamais aujourd'hui
  - [x] 17/12 recette automatique sur le potager 33 (jeu de 37 gestes 2025-2026, par un outil jetable) : 67/70 conformes ; 2 attendus faux de ma part (récolte d'une culture de lot liée au **semis**, pas à la plantation ; têtes d'ail = « récolte sans poids »), 1 défaut corrigé (rendement arrondi à 3 décimales : 0,075 kg/pied d'ail rendait 0,07) ; jeu retiré, le potager 33 est revenu à son état ; outil supprimé à la demande du porteur
  - [x] Recette à la main reportée à US-367 (décision du porteur, 17/12) : sans écran, le bilan d'US-366 ne se voit pas ; les 31 tests valident les CA
  - [x] Commit fait le 17/12 sur accord du porteur (branche `epic-22-bilan-de-saison`, non poussé)
- [~] US-367 — routes `/saisons` (18/12, 3 pts, Sonnet) : livrées, 11 tests (`test_us367_routes_saisons.py`) verts, PIA-353 en Revue, non commitée, v3.156.0 (PATCH_NOTES et VERSION faits après coup, étape 4 d'abord oubliée), sans migration ; `docs/openapi.json` régénéré en entier (il était en retard : v3.130.0, 14 routes manquantes dont 3 de saisons, d'où un gros diff)
  - [?] filtres `parcelle_id` (entier) / `famille` / `culture` (nom normalisé) : choix de nommage à confirmer avec le front (US-368) ; la synthèse reste celle de toute la saison, seules les cultures sont filtrées
  - [ ] suite complète non rejouée (ciblée : 144 verts avec US-366/377/041/099/api)
- [ ] US-367 (recette) — recette à la main sur le potager 33, une fois la vue Saison livrée (scénarios du 17/12, dates passées à dicter, contrôle dans la vue) :
  - R1 ail, plant tubercule : planté 60 caïeux 20/10/2025, récolté 4,5 kg 05/07/2026, arraché 05/07/2026 → 2025 en cours 0 kg ; 2026 terminé, 4,5 kg, 0,075 kg/pied, 258 j plantation → 1re récolte
  - R2 tomate, Est : 5 plants 15/05/2025, récoltes 3 kg 25/07 et 4,5 kg 20/08/2025, fin 05/10/2025 → 2025 terminée 7,5 kg, 1,5 kg/pied, « récolte rattachée par la parcelle (2) » ; absente en 2026
  - R3 radis, planche test : semé 40 graines 05/04/2025, récolté 40 radis 12/05/2025 → 2025 terminé, « fin non notée », 40 pièces, 0 kg
  - R4 courge, lot en serre : semé 12 graines 08/04, levée 10 le 18/04, godets 10 le 28/04, planté 4 planche culture 25/05 + 2 Est 27/05, 4 godets perdus 01/06, lot clôturé, récoltes 3 kg 25/08 + 5 kg 20/09 et fin 10/10 sur planche culture → planche culture : lot n°, terminée 8 kg, 2 kg/pied, 12 → 10 godets → 4 perdus, 4 ici / 2 ailleurs, 139 j semis et 92 j plantation → 1re récolte ; Est : à clore, 2 pieds, 0 récolte, « fin non notée »
  - R5 courgette, plant tubercule : 3 plants 20/05, récoltes 2 kg 10/07 et 3 kg 05/08, puis rien → à clore, 5 kg, dernier geste 05/08
  - R6 laitue, principal : 12 plants 01/09, « récolté 5 laitues » 10/10 → à clore, « récolte sans poids (1) », 5 pièces
  - R7 haricot, planche culture : semé 2 rangs 12/05, récoltes 1,2 / 1,8 / 1,5 kg (15/07, 30/07, 15/08), fin 10/09 → terminé 4,5 kg en 3 récoltes, 0,75 kg/m de rang, pas de kg/pied
  - R8 chou, Est : 6 plants 12/04, perdu 2 le 30/04 et 4 le 10/05 → terminé le 10/05, 0 kg, 6 pieds perdus
  - R9 carotte, planche test : semé 1,5 m² 25/03, 3 bottes 25/06, 2,4 kg 15/07, fin 15/07 → terminée, 2 récoltes, 2,4 kg + 3 bottes, 1,6 kg/m²
  - Synthèse 2026 : « à clore » = courge Est, courgette, laitue (aucune terminée) ; saison précédente 2025 = 7,5 kg, 3 cultures ; pertes pépinière ≥ 4, en terre ≥ 6 ; 3 bottes de carottes ; au 30/06/2026 : ail et courges en cours, chou terminé, laitue absente
- [?] 16/12, vu en recette : au Journal, les 4 gestes du même jour ne sortent pas dans l'ordre de saisie (perte, récolte, fin, plantation) ; libellés « 1 plants » et « Fin culture »
- [~] US-368 — vue Saison remplace Stocks (20/12, 8 pts, Sonnet) : implémentée, non commitée, v3.157.0 (PATCH_NOTES et VERSION faits) ; Jira non passé (suivi indisponible : list-sprint exit 2, MCP Atlassian non authentifié)
  - [x] Décisions du porteur 20/12 : maquette fait foi (CA3 cadre des kilos), kanban (CA4), vivace ajouté, chevauchement des saisons validé, états vides de la maquette, icônes carotte/épingle/arbre
  - [x] Code : `Saison.jsx`, `saisonVue.js` (24 tests), `api.js`, `navigation.js`, `intentions.js` (`?vue=stocks` redirige), `App.jsx`, `aideDesVues.js` ; `Stocks.jsx` supprimé ; `stocksSocle.js` gardé (utilisé par Récoltes par saison)
  - [x] Corpus et guides : deux fiches `doc_app`, 4 questions de mesure, deux guides ; US-099 vert (47)
  - [x] Contrôle visuel isolé (base SQLite jetable, API 8011, Vite 5173) le 20/12 : 375 / 768 / 1280 px et saison 2025, aucune erreur console ; captures non conservées. Pas encore vu par le porteur
  - [x] QA 2e passe 20/12 : **GO avec réserves** (CA1 à CA10 GO ; CA type non démontré par la QA, à voir par le porteur) ; Jira PIA-354 passé « Revue en cours » par l'agent QA. 1re passe : NO-GO provisoire. Frontend 1286/1289 verts ; échecs : us083 CA6 et CA8 (aussi à HEAD) et socle353 CA11
  - [x] socle353 CA11 isolé : échoue aussi à HEAD (le test attend l'ancienne classe de `<main>` dans `App.jsx`, déjà modifiée à HEAD ; mes seules lignes dans `App.jsx` sont celles de Saison). Test à mettre à jour, hors US-368
  - [x] CA7(c) (pastille « Parcelle : … ») retiré d'US-368 et reporté en CA7bis d'US-371 (décision du porteur, 20/12)
  - [x] Rang retiré de CA5 le 20/12 (décision du porteur) : les routes `/saisons` ne livrent pas le rang ; la maquette l'affichait, écart assumé
  - [?] Écart : le compte « 23 cultures menées dont n vivaces » est décrit mais non dessiné dans la maquette
  - [?] Mention restante « écran Stocks » (icône de note) dans les deux guides ; 3 commentaires citent encore Stocks (`BottomNav.jsx`, `ObservationsUIContext.jsx`, `useFiches.jsx`)
  - [?] Code mort dans `stocksSocle.js` (`lignesDeStock`, `groupesParParcelle`, `quatreChiffres`, `motDesStocks`) ; perte des exports CSV/JSON et du mot « godets en attente » de Stocks ; à confirmer
  - [ ] Carte : ouvre la fiche commune en attendant US-369 ; « Comparer les saisons » lit encore `/stats/rendement` (jusqu'à US-370)
  - [ ] Tests de rendu faibles (regex sur le source) : pas de test de composant pour mobile/tablette/bureau
  - [ ] Pas rejoués : suite pytest complète, `controler_aide_corpus.py`, réingestion du corpus
  - [x] Dossier parasite `frontend/src/node_modules/` (cache vitest) supprimé
- [~] US-369 — carte bilan d'une culture et carnet (20/12, 5 pts, Sonnet) : implémentée, commitée et poussée, v3.158.0, PIA-355 en Revue (suivi Jira disponible cette fois)
  - [x] Code : `CarteBilan.jsx`, `lib/carteBilan.js` (22 tests), `ouvrirBilan` dans `useFiches`, `api.cultureDeSaison`, carte de Saison.jsx → carte bilan ; serveur : `pepiniere.ailleurs` (parcelle et pieds) pour « 3 parcelle 17 », 2 tests (`test_us369_carte_bilan.py`)
  - [x] Corpus : fiche `statistiques-et-bilans.md`, deux guides, 1 question de mesure ; US-099 vert (47) ; une 1re rédaction citant « rang » et « pieds » faisait tomber CA11 (« rang surchargé »), reformulée
  - [x] Contrôle visuel isolé (SQLite jetable, API 8011, Vite 5173, serveurs arrêtés) : panneau bureau et feuille mobile OK, carnet OK, titre coupé par la croix à 375 corrigé (`pr-10`) ; 768 px non capturé séparément
  - [x] Tests : frontend 1307/1310 (3 échecs antérieurs : us083 CA6/CA8, socle353 CA11) ; pytest complet 22 échecs, aucun dans bilan/saison (famille d'échecs déjà présents à HEAD, non rejoués ici contre HEAD)
  - [x] 20/12 **Maquette lue** (copie locale `maquette front/maquette-saison-epic 22/`, dépaquetée par script) : carte bilan refaite à la maquette (en-tête de la fiche, Parcelle/Origine avec le lot en une ligne, statut à la date, cadre de récolte, « Son parcours » avec pastilles, « À vérifier », carnet mois par mois DANS la carte via `CarnetCulture`, mois REPLIÉS à l'ouverture : demande du porteur du 20/12, la maquette les montre ouverts) ; vue Saison (kanban + cadre des kilos) déjà conforme. Contrôle à l'écran 375 + bureau OK ; 768 non capturé. Écarts connus : actions « Corriger la date » / « Clore la culture » et « Mot de Gaston » (US-373/374), bandeau « saison passée », « La suite en 2026 » (US-370/371)
  - [x] Plus de « Carnet (n gestes) » : le compte vient de la liste affichée (la maquette met le carnet dans la carte ; CA6 de l'US à réécrire en ce sens). Seed : 7 gestes (la maquette en montre 9 : jeu de données différent)
  - [?] « Semé » vient de l'origine du lot (`origine.date_semis`), pas des étapes US-320 (qui n'ont pas « semé » pour un plant) ; la 1re récolte vient de `recolte.premiere`
  - [?] Encart des signaux : lit `signaux` du serveur s'il existe (US-373 non livrée) ; nom du champ à confirmer
  - [x] Plan à la date : seulement pour une saison PASSÉE (maquette « Au plan, à cette date ») : dernière récolte, sinon mise en terre, via `setDateRef` ; saison en cours : Plan d'aujourd'hui
  - [x] 20/12 retours du porteur, tout corrigé et vu à l'écran (bureau, mobile en iframe 375) : années en pastilles dans le bandeau (`entete.selecteur` de PageHeader), cadre des kilos réduit à « 38 kg récoltés en 2026 », Grouper sous le total, À clore cerclé d'orange (bordure, pas anneau : le titre collant le recouvrait), titre de colonne non doublé en mobile, barre des points collante (`barreCollante`), titres de colonnes collants au bureau, `EnTeteDeFiche` commun (carte bilan, FicheCommune, FicheLotCommune ; le cerclage vert n'était jamais dessiné : ombre arbitraire Tailwind lue comme couleur), lien « Ouvrir la fiche de la culture » retiré (porteur)
  - [x] 20/12 commités (6f6e40d, 54562ae, 784774f) et poussés ; tablette contrôlée par le porteur
  - [?] Écarts voulus avec la maquette : carnet replié, lien « fiche de la culture » retiré, titres collants au bureau ; non vus : mode sombre, fiche d'un lot (aucun lot dans le jeu de test)
  - [x] Accès depuis le Tableau de bord, Cultures, Journal : livrés par US-371
- [~] US-370 / US-371 (22/12, v3.159.0, PIA-356/357 en Revue, non commitées, sans migration) : `synthese.comparaison`, `ComparerSaisons.jsx` (remplace `RecoltesParSaison`), `GET /saisons/cultures/{id}`, `bilan_annee` sur `/historique`, `bilans` à la confirmation PWA, `app/bot/bilan.py`
  - [~] 22/12 retour porteur sur « Comparer les saisons » : en-tête commun des fiches (icône du lien), un seul tableau avec recherche, unité, présence et tri ; puis regroupé par culture, dépliable par variété (`TableauParCulture.jsx`, `grouperParCulture`), choix du porteur parmi 3 variantes Impeccable ; vu au bureau, reste mobile et mode sombre. Puis kg seuls ou pièces et bottes, sans pieds ni rendement (porteur, remplace CA3) ; un « plant » récolté compte pour une pièce
  - [ ] 22/12 défaut : `bilan_saison.comparaison` groupe par culture + variété et donne `culture_id = cultures[0].id` ; à corriger (liste des cultures par ligne) après choix du porteur. [?] lot 18 : « 3 ici, 3 ailleurs » pour 5 plantés
  - [x] 22/12 défaut grave corrigé (accord porteur), non commité : répartition chronologique + date des godets, saisie sur les restes réels, avis `_godets_manquants` ; `tests/test_us029_plantation_lots.py` ; suite : 23 échecs (nombre connu, noms non comparés à HEAD). [?] US et ticket Jira non créés ; plant sans lot non affiché sur la fiche
  - [~] 22/12 demande porteur : la fiche de culture liste tous les lots d’origine de la parcelle (`suivi_culture._lots_d_origine`, même répartition que la Pépinière), lot semé après la mise en terre signalé ; pas vu à l’écran. Carte bilan : idem (`lots_d_origine`), demandé le 22/12
  - [?] Écarts maquette / CA : courbe au lieu d'« une barre par année » (CA2) ; carte du Tableau de bord « 38 kg récoltés · n cultures menées »
  - [?] Bouton Telegram absent si `FRONTEND_URL` est locale (Telegram refuse l'adresse) ; une note du Journal n'est toujours pas cliquable
  - [x] Corrigé au passage : carnet illisible sur la carte d'une culture de plus de 365 jours (`suivi_serie`)
  - [ ] Non joués à l'écran : confirmation d'une fin de culture (Gaston, Telegram), mode sombre
- [~] US-377 — statut `vivace` dans le bilan (18/12, 2 pts, Sonnet) : livrée le 18/12, PIA-363 en Revue, non commitée, sans PATCH_NOTES ni migration ; `bilan_saison.py` (statut `vivace`, `plantee_en`, `par_statut.vivace`, liste `vivaces`) + 6 entrées du référentiel (ciboulette, thym, menthe, rhubarbe, estragon, fraise) ; 7 tests (`test_us377_vivace_bilan.py`), couverture 99 % ; à livrer avant US-367
  - [?] 18/12 « fraisier » absent du référentiel : la culture s'y appelle « fraise » (mention posée dessus, aucun alias fraisier→fraise) ; durées chiffrées écrasées par la mention : ciboulette 60-90, thym 365, menthe 150, rhubarbe 540 ; à confirmer
  - [ ] import du référentiel (`tools/importer_referentiel.py`) à rejouer en dev pour que la base voie la mention
  - [x] 18/12 porteur : CA6 liste limitée pour l'instant à ciboulette, thym, menthe, rhubarbe, fraisier, estragon ; CA4 oui (reste `vivace`, « plantée en <année> » en information) ; CA5 oui (mention sans variété = toute la culture) ; US validée, Jira et suite à la main du porteur
  - [ ] effets à reporter : US-367 (filtre et résumé acceptent `vivace`), US-368 (pastille, brief Claude Design), US-374 (clôture ignore les vivaces)
- [~] US-372 (22/12, v3.160.0, PIA-358, commitée, non poussée, sans migration) : `app/services/bilan_reponse.py` (texte et chiffres), capacité `voir_bilan_saison`, `/bilan [culture] [année]`, affichage écrit par l'application dans la boucle de Gaston
  - 22/12 : le modèle recopiait un bilan du fil sans rappeler l'outil ; `fil.py` n'en garde que la trace (262 tests verts), à revérifier à l'écran
  - 22/12 : PIÈGE : sans `COMPAGNON_MOTEUR=capacites`, la PWA reste sur l'ancien moteur (pas de bilan) ; ajouté à `.env.dev`, à vérifier en PROD ; à l'écran à essayer
  - 22/12 : message `/bilan` refait à la demande du porteur (blocs, titres en gras, « non localisé » tu) ; à relire sur Telegram
  - [x] `/bilan` exclue de l'interpréteur (motif écrit) : une forme dictable exigerait une règle sur la phrase (CA7)
  - [?] La règle existante de l'interpréteur envoie encore « bilan des tomates » (Telegram) vers `/stats` : la retirer ou la faire pointer ailleurs ? (test US-172 à changer)
  - [?] Aucun `--dry-run` ni mesure : la liste des lectures du jeu d'évaluation (`tools/jeu_evaluation/moteurs.py`) n'a pas la nouvelle capacité
  - [?] `docs/jira/` apparu non suivi le 22/12 (arbre des dépendances), pas créé par cette US
- [~] US-373 (22/12, v3.161.0, PIA-359 en Revue, non commitée, sans migration) : `app/services/bilan_signaux.py`, `motDeSaison`, 2 détecteurs du veilleur (thème `suivis`), conseils dans `bilan_reponse` ; 20 tests, couverture 100 % ; suite : 22 échecs, ceux de HEAD ou locaux (us092, us337 isolé vert)
  - [x] Choix : « Passer en revue » montre la colonne « À clore » jusqu'à US-374 (à remplacer par le parcours) ; pas de bouton dans l'encart
  - [?] Seuils de départ 60 j / 30 % / 14 j / 20 % à mesurer ; le conseil du modèle n'est gardé que sans aucun chiffre, et aucun appel réel n'a été fait (CA6/CA7)
  - [?] Veilleur : `lire_bilan` relu chaque heure à partir de novembre ou après une récolte récente (≈ 0,4 s par potager)
- [ ] Ordre : lot 0 (US-363, US-364, US-365) → US-366 → US-377 → US-367 ; lot 2 (US-368 → US-371) et lot 3 (US-372 → US-374) en parallèle ; US-375 en dernier
- [ ] **Jalon Claude Design** : débloqué le 17/12, contrat figé dans `bilan_saison.CultureDeSaison.en_dict` et `Bilan.synthese` (sous réserve des arbitrages vivaces et D7) ; après US-366 (contrat de données figé), en parallèle d'US-367, avant US-368 ; écrans : vue Saison, carte bilan + carnet, comparer, accès (carte du Tableau de bord, Cultures, fiche, parcelle), parcours de clôture, Mot de Gaston et encart des signaux ; à déposer dans `docs/EPIC 22 - BILAN DE SAISON/maquette/`
- [x] US-366 CA9 : mesuré le 17/12, 0,43 s, option C non requise (détail sous US-366)
- [?] US-374 CA6 (D8) : mémoriser « clôture déjà proposée » sans migration, si un réglage existant le permet
- [?] À vérifier sur la base de dev : reproducteurs plantés avant US-320 jamais clos, encore au Plan ?
- [x] 17/12 vérifié par un test (US-366 CA8 a) : lignes de semis en pleine terre jamais diminuées par récoltes/pertes ; correction à décider (sous US-366)
- [x] Défaut indépendant (S1), corrigé par US-363 (52da215) : `fin_culture` compté dans `plants_perdus` (tuile « perdues » des Stocks, bot `/stats`, compagnon)
- [x] 17/12 Défaut indépendant (S3), couvert par le scénario 4 d'US-365 sans défaut signalé : depuis le Journal, un geste d'une culture terminée ouvre la même culture en place ailleurs, carnet filtré sur l'autre parcelle
- [x] 23/12 « Encore en place » retiré à la demande du porteur (usine à gaz) : v3.162.3 ; la maquette le montre encore. Table `clotures_ecartees` à supprimer à la main sur la base de dev
- [x] 23/12 défaut vu par le porteur (radis semé sans quantité : « rien à terminer ») corrigé et commité ; radis clos par le porteur, lien au semis et mot « Récoltée en entier » corrigés ensuite (testés, pas rejoués à l'écran). Piège : `_ligne_exacte` écrit la fin sans quantité quand le plan ne compte aucun pied
- [~] 23/12 US-374 (PIA-360) développée, v3.162.0, commitée (non poussée), 5 recommandations retenues par le porteur ; vu à l'écran 375/768/1280 + sombre sur base jetable
  - [ ] `migration_v84.sql` à jouer (dev local, puis prod par le déploiement) : sans elle la vue Saison et le bilan sont en erreur
  - [?] Limite : une fin retire toute la ligne ; la revue refuse si la même ligne porte une culture non cochée ou en cours
  - [?] Une culture « encore en place » reste dans la colonne « À clore » (statut calculé), seule la proposition la tait
  - [?] Lien « Passer en revue » de Gaston et message de novembre jamais joués avec le vrai modèle ni sur Telegram
  - [x] 23/12 visuel repris sur la maquette à jour (section « Clôture assistée », v3.162.1, non commité) : motif déduit (CA4 à réécrire), « Annuler » un « encore en place » ; feuille 600 px sur ce panneau seulement (la maquette la montre pour toutes)

## Pense-bêtes (plus tard)

- 💡 20/12 : vidéo promo : relire les règles d'usage des logos OpenAI, Anthropic, Mistral avant diffusion ; valider le film entier ; revoir la voix du narrateur (Gradium) et la voix Rob en prod
- 💡 20/12 : `voir_meteo` appelle l'archive Open-Meteo à chaque lecture (sans cache) ; chercher à mettre en cache si lenteur

- [x] 13/12 retouches Plan + fiche culture commitées sur `design/impeccable` (v3.151.0) ; message « Rang libre » et fiche `parcelles-et-plan.md` corrigés au passage ; réingestion du corpus à faire après déploiement
- [x] 13/12 `live` : en-tête de `FicheCommune` agrandi (nom Lora 30 px, vignette ronde 64 px cerclée de vert, variété et quantité en puces, trait vert), commité sur `design/impeccable`, sans PATCH_NOTES ; écart avec la maquette et `DESIGN.md` (21 px) à confirmer ; `FicheCatalogue` à aligner ?
- [?] 13/12 : depuis le retrait du cadre « Aujourd'hui au potager », le Plan ne liste plus les lots prêts ni les cultures sans parcelle : voulu ? `AujourdhuiPotager.jsx` et le code du glisser (`deposer`, `carteEnMain`) sont devenus inutiles, à supprimer ou à rebrancher
- [?] 12/12 : protocole de retouche des écrans écrit (`docs/PROTOCOLE_IMPECCABLE.md`), à relire ; ordre des écrans après le Plan à décider ; `/impeccable doctor` à lancer une fois
- [~] Impeccable (11/12) : installé dans `.claude/skills/impeccable/`, `PRODUCT.md` écrit (`init`), non commité
- [x] 11/12 : intention du porteur ajoutée (voix + Gaston au centre, carnet lisible d'un coup d'œil, fiches à la demande)
- [x] 11/12 critique du Plan mobile : 22/40, 17 défauts (2 P0 : culture sous la ligne de flottaison, pas de Noter sur place) → `.impeccable/critique/` ; aperçu `_PlanDessusPreview.jsx` réparé (CoquilleProvider manquant), non commité
- [?] Contraste `txt3` confirmé à 2,8-3,1:1 sur 29 textes du Plan
- [x] Décisions du porteur (11/12) : « ma parcelle d'abord » (parcelle courante en grand, nommée, dû + Noter ; plan entier en petit pour changer) ; toucher un rang → fiche du rang avec Noter bien visible ; portée = 2 P0 + 5 P1
- [~] Plan mobile : brief `shape` (11/12) en attente de confirmation : parcelle courante = 1re avec du dû sur le chemin (sinon dernière touchée), fiche du rang en panneau du bas avec Noter, liste « Dans l'ordre du chemin » remplacée par mini-plan + précédente/suivante ; 3 esquisses (A bandeau, B pouce, C pages + fiche du rang) dans le scratchpad `esquisses_plan/index.html` ; **A (plan en bandeau) retenue le 11/12** et **codée le 11/12** (`PlanMobile.jsx`, helpers `planMobile.js`, `onNoter` + encart « à placer » compact dans `PlanDessus.jsx`, `.parcelle-etiquette` dans `index.css`, tâches factices dans l'aperçu), non commitée ; vocabulaire « à faire » au lieu de « dû » (décision du porteur) ; « à faire » = listes serveur à confirmer / à libérer seulement (pas d'arrosage/tuteurage : n'existe pas côté serveur) ; vérifié à 390 et 375 px, clair et sombre ; tests front 1252 ok, 3 échecs hors périmètre (CA11 coquille, CA6/CA8 archivage) ;
  - [x] DESIGN.md + PRODUCT.md : « dû » → « à faire » / « en retard » (12/12) ; « en retard » non affiché faute de donnée serveur
  - [x] retours du porteur 12/12 (comparaison avec la version déployée) : petit plan rendu à sa taille d'avant (bandeau de 120 px trop petit), liste « Confirmer … » retirée (on y accède par le rang), bouton « Noter sur … » retiré (doublon du Noter central, qui prend désormais la parcelle affichée pour contexte via `publierSelection`)
  - [x] 2e critique (12/12, après esquisse A) : **26/40** (contre 22), 12 défauts ; P0 = « à faire » orange invisible sur un rang « en récolte » orange ; P1 = numéros de rang en double (rang partagé), précédente/suivante hors de l'écran sur 8 rangs, codes bruts « en_recolte » (probablement l'aperçu : `etape_libelle` = code dans `_PlanDessusPreview.jsx`, à vérifier) ; détecteur : contrastes OK, cibles « ◉ »/« × » et « Bac à salades » < 44 px ; snapshot non enregistré
  - [x] corrections du 12/12 (choix du porteur : P0+P1, cadre sombre + pastille, un numéro par rang, + idée du porteur) : petit plan replié par défaut derrière un bouton « Plan » (Agrandir dedans, replié dès qu'une parcelle est touchée), marque « à faire » sur les parcelles du petit plan, liens « À faire ailleurs » retirés, « à faire » = cadre d'encre + pastille horloge, `grouperParRang`, titre et précédente/suivante collants ; vérifié 390 px clair/sombre ; tests 1254 ok, 3 échecs hors périmètre ; vue mobile seulement (PlanMobile)
  - [?] « en_recolte » / « levee » affichés bruts dans l'aperçu (`etape_libelle` = code dans les données factices) : vérifier sur le vrai Plan
  - [ ] plus tard (P2/P3) : plan agrandi (échelle sur le Châssis, noms coupés, marque différente), aide appui long, « 4 rangs · 1 à faire », petites cibles ◉ / ×
  - [?] lisibilité du bouton de culture (nom + variété, surtout sur trame « prévu ») : 3 variantes live rejetées le 12/12, attendre ce qui n'allait pas ; le « discard » live avait cassé le JSX, réparé, npm test 1254 ok / 3 échecs antérieurs
  - [x] 12/12 : Plan ordinateur en deux colonnes (plan à gauche, parcelle choisie lue à droite via `ParcelleLue`, partagé avec le mobile) ; clic sur une parcelle = lecture à droite, « Détail » = panneau ; `RangGroupe` perdu à la réparation live, recréé ; npm test 1254 / 3 échecs antérieurs
  - [x] 12/12 : le grand plan ordinateur garde le détail des rangs de chaque parcelle (porteur : la résolution le permet)
  - [x] 12/12 : animation au choix d'une parcelle (nom 260 ms puis rangs décalés de 35 ms, ease-out-quart, coupée si mouvement réduit) ; ordinateur et mobile
  - [x] 12/12 : parcelles hors du plan remontées en bandeau au-dessus du plan (pastilles-liens, ouvrent la parcelle à droite) ; ordinateur seulement
  - [x] 12/12 : encart « à placer » et bandeau « Hors du plan » fusionnés en un seul encart (explication + pastilles ouvrables + Placer), ParcellesSansPosition supprimé ; ordinateur
  - [x] 12/12 : distill + bolder : HorsPlan partagé (une ligne « Hors du plan · n », aide « ? » à la demande, boutons MapPin pleins 40 px) sur ordinateur (avec Placer) et mobile (ouvre la parcelle, remplace « à placer · à faire sur ordinateur »)
  - [x] 12/12 polish : contrastes txt3→txt2 sur les textes du Plan (+ .etape-libre global : texte txt2, pointillé txt3), titres h3→h2 (HorsPlan, ParcelleLue), aide « ? » refermée par Échap / clic ailleurs ; restent : libellés 11,5 px du dessin (densité voulue), « en_recolte » brut de l'aperçu [?]
  - [x] 12/12 bouton d'accès parcelle unique : `components/ui/BoutonParcelle.jsx` (pastille cerclée vert, gras, icône lieu), utilisé par « Hors du plan », précédente/suivante (étroits, punaise toujours là), le retour « ‹ parcelle » du suivi, « Voir au plan » de la fiche commune et « Voir la parcelle » de SuiviCulture ; la liste des parcelles (DetailParcelle) et les pastilles de Gaston gardent leur forme (autres rôles) [?] contrôle visuel à faire
  - [x] 12/12 fiche culture, Suivi : frise de saison (overdrive A) REFUSÉE et retirée ; v2 (12 mois + bâtons séparés) revue par le porteur ; v3 = `CalendrierAnnee` de la Référence (même format, couleurs d'étape, `LegendeCommune`, infobulle appui long) peint AU JOUR PRÈS (un mois qui change d'étape montre les deux couleurs au prorata, prévu rayé), semis/plantation réels lus dans l'origine, récoltes par mois en bâtons alignés sous les mois — `SaisonCulture.jsx`, `lib/saisonCulture.js` (6 tests), `CalendrierAnnee` gagne `cases`/`nom`/`apres`. Doublon « Voir au plan » retiré dans le panneau du Plan. [?] avis porteur, sombre et 375 px non vus
  - [x] 12/12 distill fiche culture : bandeau « X kg récoltés » retiré (cumul sous le calendrier ; gardé seulement sans calendrier), section Origine retirée (lot → pastille « Lot #18 › » à côté de la parcelle via `BoutonParcelle icone`, sinon « · Achat / Semis direct » sur la ligne d'étape, godets/plantés supprimés), Noter en pastille compacte sur la ligne d'étape, onglets Suivi/Référence soulignés avec icônes, carnet refait (`CarnetCulture.jsx` : date en colonne, récoltes ≥3 regroupées dépliables, 4 lignes + « N autres », chaque ligne → Journal filtré sur ce jour, lien « Journal › »). [?] avis porteur ; sombre / 375 px non vus ; relire fiche doc_app fiche culture (US-099) avant livraison
  - [x] 13/12 animate du plan : à chaque lecture (clé `passage`), parcelles posées une à une (haut→bas, gauche→droite, `ordreDArrivee`), nom qui tombe dessus, puis cultures qui poussent le long des rangs en vague (`--p`/`--s`, index.css « Arrivée du plan », ~1,6 s, mini-plan mobile aussi, rien si mouvement réduit). Vu à mi-course sur l'aperçu ordinateur. [?] avis porteur (rejouer à chaque Noter ?) ; mobile, zones, sombre non vus ; motion-reviewer non lancé
  - [x] 13/12 fiche culture refaite d'après la maquette Claude Design « Fiche culture - epuree » (choix porteur : à la lettre) : bloc Emplacement/Origine (Voir au plan →, Voir le lot →), « Au <date> » + étape, encart récolte cumulée (total, n récoltes, dernière), actions selon le statut (principale + 2 secondaires, toutes vers Gaston sauf Placer), Étapes en liste, Carnet replié par mois avec résumé et étape du mois. Calendrier de saison + barres supprimés (SaisonCulture, saisonCulture.js). Vu en 375 px clair. [?] secondaires « Fin de culture / Pas encore » ouvrent Gaston sans préremplir ; onglets gardés soulignés (pas le style maquette) ; « suite attendue » (nx) non affichée faute de donnée ; sombre/768/ordinateur non vus ; relire fiche doc_app culture (US-099)
  - [x] 13/12 retours porteur : Origine pépinière = « semé le … » seul ; onglets Suivi/Référence revenus au sélecteur segmenté d'origine (= maquette). Tests 1254 + 3 échecs anciens (−6 = tests saisonCulture supprimés). Non revu à l'écran.
  - [x] 12/12 : cadre « Aujourd'hui au potager » retiré du Plan ordinateur (porteur) ; le glisser d'une carte à placer vers un rang libre disparaît avec lui
  - [ ] fiche du rang = feuille de suivi existante (US-322) : vérifier qu'elle offre « Noter » sur le rang
  - [ ] fiche doc_app du Plan à relire (règle US-099) avant livraison ; recette sur le vrai Plan (port 3000) ; puis contraste `txt3`/orange (`audit`)
- 💡 US à créer : « fiche à la demande » par Gaston (tuto, sachet de semis, recommandations, comment faire) ; vérifier ce que le corpus et le référentiel couvrent déjà
- [x] `DESIGN.md` + `.impeccable/design.json` écrits (11/12, direction « l'étiquette de jardin »), à relire, non commités
- [?] Contraste : `--txt3` #8A9880 sur blanc ≈ 3:1, sous le AA visé par `PRODUCT.md` (à confirmer par `/impeccable audit`)
- 💡 `index.html` charge la police Inter, absente de la pile `sans` de Tailwind : chargement peut-être inutile

- 💡 Essayer un modèle plus fort sur quelques besoins, **après** le classement des causes
- 💡 Quantité déduite de la longueur des rangs (attente du porteur, relecture du 23/11)
- 💡 « Que faire ? » : ajouter semis, levées, récoltes prévues, données manquantes
- 💡 Au déploiement : réingérer le corpus (fiche « enregistrer un geste » modifiée)
- 💡 Avant livraison : `VERSION` et `PATCH_NOTES.md` pour les correctifs US-342

## Potager « Découverte » pour les bêta-testeurs (13/12)

- [?] Tableau récapitulatif du jeu de données proposé, validation du porteur attendue avant le JSON et le script d’import (demande : `docs/CAHIER DE TESTS/POTAGER DECOUVERTE.md`).
- [?] À décider : saison close par fins de culture, rôle des testeurs, rattachement automatique à la première connexion (non vu dans le code), écarts aux fiches (courgette, cornichon, menthe).
- [~] US-378 (23/12, PIA-364) : v3.163.0, non commitée, sans migration. Résumé parlé écrit dans `texte_oral` à la note du tour ; liens gardés dans `echanges_conversation.messages[-1]._liens` (CA4) ; `presentation_pwa` retirée au modèle et au MCP
  - [?] Bilan déjà en historique avant US-378 : sa lecture passe encore par le modèle (ou la coupure)
  - [?] Deux cultures d'une même ligne closes ensemble = une seule fin : les deux notes sont jointes par « · » et lues sur les deux
  - [?] Saison sans donnée : « Ouvrir la saison » reste sous la phrase (CA3 lu strictement demanderait de le retirer)
- [x] 23/12 QA US-378 : GO avec réserves (PIA-364 en Revue) ; 19 tests, couverture 92 à 99 % ; suite 9750 passés, 24 échecs (20 identiques à HEAD, 4 liés à la suite complète ou à des fichiers locaux) ; frontend : 3 échecs antérieurs

## US-375 — documentation du bilan (23/12/2026)

- [~] v3.163.1, non commitée, sans migration ; ticket Jira non créé (jeton absent du shell). Corpus réingéré en dev.
- Piège : « récolté » dans une question restreint la recherche aux fiches de type récolte ; la section « récolté cette année » vit donc dans `recoltes-et-pertes.md`.
- [?] Écran Stocks : mentions retirées des fiches (CA3), « Ma saison remplace Stocks » gardé dans le guide ; la question « où est passé l'écran Stocks ? » n'a plus de réponse dédiée.
- [?] Les deux copies du guide divergent sur d'autres points (poquets, déplacement partiel, onglet Pépinière) : antérieur, non traité.

## Questions de mode d'emploi : Gaston non fiable (23/12/2026), bloquant

- Constat : PWA 0/5 (inventions, contraire de la fiche sur « décocher »), Telegram 0/3. `/bilan …` marche ; « bilan pâtisson cette année » part vers `/stats` → « Aucune donnée » (cause non cherchée), et `/help bilan` conseille ces phrases.
- Recherche (lecture seule, `potager_dev`) : sections à jour en base ; bonne section 2e, 3e, ou absente des 6 ; scores 0,88-0,96 toujours « servi » ; longues sections devant ; 1re section recopiée en entier. Mode Support : même classement.
- PWA : 3 réponses sans source (documentation sans doute non consultée, déduit, à vérifier dans les journaux).
- Piège : US-375 et US-099 vérifient la recherche sur SQLite, qui ne classe pas comme PostgreSQL.
- Décidé : démarche type épic 20, petit épic à part. 1 jeu de scénarios (section attendue, faits à dire / à ne jamais dire ; questions d'autres personnes, partie réservée non lue) ; 2 mesure de la recherche sur la vraie base (gratuite) ; 3 mesure des réponses (payante, accord écrit : volume et prix annoncés) ; 4 diagnostic (non consultée, mauvaise section, invention, trop long) ; 5 correction, remesure.
- Les 8 questions du 23/12 = contrôle, pas preuve. Aucune règle sur une phrase (G2).
- Pistes à départager par la mesure : classement (titre, mots rares), « En bref » par section, consultation obligatoire de la doc, « je ne trouve pas ».
- Prochaine étape : cadrage + jeu v1, sans développement ni appel payant (à lancer par le porteur).
<!-- fin copie carnet agent -->
