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
