# Migrations de base de données

Fichiers SQL manuels dans `migrations/`, numérotés séquentiellement (v2 → v82),
chacun avec son `rollback_vN.sql` depuis v16. À appliquer dans l'ordre sur une
base neuve. En dev, `scripts/update_dev.ps1` joue celles qui manquent (suivi
dans `.migrations_applied`) ; en prod et en dev distant, les workflows
`.github/workflows/deploy*.yml` font de même.

```bash
psql -d potager -f migrations/migration_v57.sql
```

## Ce que portent les dernières migrations

- **v82** — les valeurs du référentiel posées sous l'origine `wind_river_greens` (calendriers, associations, attributs de `culture_config`) passent sous `redaction_interne`, puisque les trois anciens manifestes sont fusionnés dans `data/referentiel/cultures_redaction_interne.json`. Sans cela, l'import ne réécrirait jamais ces valeurs. Aucune valeur modifiée. Rollback : sans effet. **À jouer AVANT le déploiement du nouveau `deploiement.json`.**
- **v81 [US-343]** — `echanges_conversation.messages` JSONB nullable : le tour complet de la boucle à capacités (phrase datée,
  appels d'outils avec arguments, résultats datés et tronqués, réponse). NULL pour l'ancien moteur. Même RLS (v61), même purge
  à 30 jours. Additive, sans backfill. Rollback : `rollback_v81.sql` (le fil retombe sur phrase + réponse). **À jouer AVANT de
  déployer le code** : le modèle déclare la colonne, toute lecture d'`echanges_conversation` échoue sans elle (la mémoire des
  deux moteurs serait vide). **Jouée nulle part pour l'instant.**
- **v76 [US-326]** — géométrie du plan vue du dessus. `potagers` : `emprise_longueur_m`, `emprise_largeur_m`, `angle_deg`, `orientation_nord` (CHECK `ck_potagers_geometrie`). `parcelles` : `forme`, `x_m`, `y_m`, `largeur_m`, `rotation_deg`, `sens_rangs` (CHECK `ck_parcelles_geometrie` : x et y NULL ensemble, vocabulaires, bornes). `evenements` : `rang_position` SMALLINT (1-99, la POSITION ; `rang` reste le multiplicateur) et `rang_longueur_m` (exige une position ; CHECK `ck_evenements_rang_position`). Tout est nullable, **aucun backfill** : les parcelles existantes sont « à placer », les cultures gardent la numérotation d'installation. Les numéros v73 à v75 sont pris par la branche du pilotage LLM (US-306→309). Rollback : `rollback_v76.sql` (perd la géométrie et les positions dites, aucun geste).
- **v80 [US-317]** — `bilans_pilotage` : la trace des résumés quotidiens et bilans hebdomadaires envoyés (`type` quotidien|hebdomadaire, `periode_debut`, `periode_fin`, `statut` envoye|echoue, `tentatives` — 2 au plus —, `envoye_le`, `erreur`), **UNIQUE `(type, periode_debut)`** : jamais deux envois pour la même période. Table d'administration, **sans RLS**, aucune donnée de jardinier. Idempotente. Rollback : `rollback_v80.sql` (le résumé du jour peut repartir). **Non jouée sur PostgreSQL.**
- **v79 [US-316]** — `seuils_pilotage` (indicateur, périmètre, fenêtre en jours 1-31, comparaison fixe|ecart_7j, valeur, gravité haute|moyenne|basse, actif, à valider ; UNIQUE sur la définition) et `alertes_pilotage` (seuil ON DELETE CASCADE, valeur mesurée et de référence, déclenchée / résolue, `canaux_notifies`, `dernier_rappel_le`, `retour_notifie`) avec l'**index partiel unique `uq_alertes_pilotage_ouverte`** (une seule alerte ouverte par seuil). Tables d'administration, **sans RLS** ; les seuils par défaut sont posés par le code, pas par la migration. Idempotente. Rollback : `rollback_v79.sql` (perd seuils réglés et historique). **Non jouée sur PostgreSQL ; ne pas laisser `create_all` la créer (pas de RLS à retirer ici, mais les contraintes nommées doivent venir du SQL).**
- **v78 [US-310]** — index de lecture des agrégats de pilotage : `idx_conso_tokens_date_provenance` (`date`, `provenance`) et `idx_conso_tokens_cree_le` sur `conso_tokens`. Aucune colonne, aucune donnée, aucune RLS ajoutée ; `echange_ref` est déjà indexé (v74). Idempotente. Rollback : `rollback_v78.sql` (rien n'est perdu, les lectures de pilotage ralentissent). **Non jouée sur PostgreSQL ; exige v73 (colonne `provenance`) : jouer v73 → v78 dans l'ordre.** Fiche : [pilotage-llm.md](pilotage-llm.md).
- **v77 [US-323]** — `echanges_conversation.contexte` JSONB nullable : le contexte d'écran de la PWA (niveau, parcelle_id, parcelle, culture, variété, rang) gardé avec l'échange pour mesurer son effet (CA6). Additive, sans backfill. Rollback : `rollback_v77.sql` (perd le contexte gardé, aucun échange).
- **v75 [US-309]** — le coût de chaque appel au modèle. Ajoute à `conso_tokens` trois colonnes NULLABLES : `fournisseur` VARCHAR(40), `cout_micro_eur` BIGINT (CHECK ≥ 0) et `tarif_version` VARCHAR(40). Le coût est calculé par la passerelle à l'écriture d'après `data/tarifs/tarifs_llm.json` et figé ; l'existant n'est PAS chiffré à la migration (`python tools/chiffrer_historique.py`, simulation par défaut, `--appliquer` pour écrire ; ne touche jamais une ligne déjà chiffrée). Additive, sans RLS ajoutée. Rollback : `rollback_v75.sql` (perd les coûts figés, rejouables). Fiche : [pilotage-llm.md](pilotage-llm.md).
- **v74 [US-307]** — relier les appels d'un même échange. Ajoute à `conso_tokens` `echange_ref` VARCHAR(40) NULL (indexé), `canal` VARCHAR(12) NOT NULL DEFAULT `inconnu` (CHECK `telegram|pwa|mcp|fond|outil|inconnu`), `version_app` VARCHAR(40) NULL et `unite` VARCHAR(10) NOT NULL DEFAULT `jeton` (CHECK `jeton|seconde|caractere`). L'existant est **rejoué** : `unite` déduite du type d'appel (`dictee` → `seconde`, `voix` → `caractere`), `canal` à `inconnu`, `echange_ref` et `version_app` nuls. Ajoute aussi `echanges_conversation.echange_ref` VARCHAR(40) NULL (indexé), **sans clé étrangère**. Additive, rejouable. Rollback : `rollback_v74.sql`.
- **v73 [US-306]** — la provenance des appels. Ajoute `conso_tokens.provenance` VARCHAR(12) NOT NULL DEFAULT `historique` (CHECK `usage|mesure|test|fond|historique`) : toutes les lignes existantes reçoivent `historique`, **sans reclassification heuristique** (une ligne mal classée fausserait durablement les séries). Le défaut reste `historique` : une ligne écrite par un processus qui ne connaît pas encore la colonne n'échoue pas. Nom distinct de l'« origine de la clé » d'US-188. Additive. Rollback : `rollback_v73.sql`.
- **v73 à v75 ne sont pas encore jouées sur PostgreSQL.**
- **v70 [US-294]** — voir et révoquer les assistants IA connectés. Deux colonnes, additives, sans backfill : `potagers.assistants_externes_interdits` BOOLEAN NOT NULL DEFAULT FALSE (le propriétaire interdit les assistants externes pour ce potager, D6 ; les connexions existantes perdent l'accès dès l'appel suivant, la page de consentement ne le propose plus) et `mcp_appels.evenement_id` INTEGER NULL, **sans clé étrangère** (le geste écrit par un appel confirmé, pour que « Activité » renvoie au Journal). Rollback : `rollback_v70.sql`.
- **v69 [US-290]** — le canal MCP (assistants IA externes). Crée cinq tables de **compte, sans RLS** (comme `liaisons_telegram`) : `mcp_clients` (clients OAuth enregistrés dynamiquement, `redirect_uris` JSONB, `secret_empreinte` pour un client confidentiel), `mcp_autorisations` (le consentement : `type` oauth|personnel, `portee` lecture|ecriture, `potager_ids` JSONB, `dernier_appel_le`, `revoque_le`), `mcp_jetons` (`type` acces|rafraichissement|personnel, **empreinte SHA-256 seule**, `expire_le`, `revoque_le`), `mcp_codes_autorisation` (10 min, usage unique, `code_challenge` PKCE S256) et `mcp_appels` (journal : client, outil, potager, `resultat` ok|refus|erreur, `motif`, `duree_ms` — **jamais** le contenu des arguments ; sert aussi au plafond d'appels, index `(autorisation_id, horodatage)`). `ON DELETE CASCADE` depuis `users`. Le potager d'un appel est vérifié par le service (consentement + appartenance) avant d'armer le GUC RLS. Additive, aucun backfill. Rollback : `rollback_v69.sql` (chaque assistant devra se reconnecter).
- **v67 [US-284]** — la question en attente du compagnon. Ajoute à `echanges_conversation` `question` JSONB nullable (`{"phrase": phrase d'origine ancrée, "question", "choix": [parcelles nommées]}`). Seule celle du dernier échange du jardinier dans le potager est lue, 10 minutes au plus ; `conversations.clore_question` la remet à NULL quand une phrase la consomme sans laisser d'échange. RLS inchangée (stricte, v61). Additive, aucun backfill. Rollback : `rollback_v67.sql` (perd les questions en attente).
- **v66 [US-267]** — le distributeur des messages spontanés. Ajoute à `potager_membres` `proactivite_compagnon` JSONB nullable (`{theme: {"mode": immediat|resume|coupe, "le", "auto"}}`, thème absent = défaut), `silence_debut` / `silence_fin` / `heure_resume` SMALLINT nullables (CHECK 0-23 ; NULL = 21 h, 8 h, 8 h ; début = fin : pas de silence). `signaux.etat` gagne `planifie` (CHECK recréé). Crée `messages_spontanes` (un message vers UN jardinier : `genre` signal|resume, `themes`, `texte`, `redige` agent|gabarit, `telegram_chat_id` / `telegram_message_id` gardés pour réécrire la carte — F2, `envoye_le`, `reaction_le`) et `envois_signaux` (le sort d'un signal pour un jardinier : `mode`, `etat` en_attente|envoye|ignore, `envoyer_le`, `motif`, `annonce_bascule`, `message_id` ON DELETE SET NULL, `signal_id` ON DELETE CASCADE) avec **UNIQUE `(signal_id, user_id)`**. **RLS stricte** par `potager_id` sur les deux. Purge à 30 jours avec les signaux. Additive, aucun backfill. Rollback : `rollback_v66.sql` (perd messages, envois et réglages ; `planifie` → `detecte`).

- **v65 [US-266]** — crée `signaux` (ce que le veilleur a détecté, sans modèle : `theme`, `cle_unique`, `priorite` `immediat|normal|resume`, `expire_le`, `donnees` JSONB, `etat` `detecte|envoye|regroupe|ignore|repondu`, `detecte_le` ; `user_id` NULL = fait du potager) avec **UNIQUE `(potager_id, cle_unique)`** : un même fait (« gel:2026-10-28:parcelle-12 ») ne fait qu'un signal par potager. Crée aussi `rappels` (`objet`, `echeance_le`, `cible_type` / `cible_id`, `etat` `programme|echu|annule`, `proposition_id` ON DELETE SET NULL), que US-268 écrira après confirmation. **RLS stricte** par `potager_id` sur les deux (comme `actions_menees`) ; le veilleur arme chaque potager à son tour. Horodatages en heure locale (Europe/Paris), écrits par le service. Purge à 30 jours par le job de 04h00 (`compagnon/signaux.purger` ; un rappel encore programmé n'est jamais effacé). Additive, aucun backfill. Rollback : `rollback_v65.sql` (perd signaux et rappels).

- **v64 [US-265]** — crée `carnet_faits` (le carnet du compagnon : un fait de 200 caractères au plus par ligne, `origine` = la phrase du jardinier, `cree_le`), rangée par `(user_id, potager_id)`, **RLS stricte** par `potager_id` (comme `echanges_conversation`). Ajoute à `potager_membres` `niveau_compagnon` VARCHAR(10) nullable (CHECK `debutant|confirme`, NULL tant que le jardinier n'a pas confirmé) et `objectifs_saison` JSONB nullable (3 textes au plus, borne tenue par le service). **Aucun backfill**. Écrite uniquement à la confirmation d'une proposition ; effacée avec l'appartenance. Rollback : `rollback_v64.sql` (perd les faits, niveaux et objectifs).

- **v63 [US-279]** — ajoute `itineraire_cultural.empreinte_reference` VARCHAR(64)
  nullable : sur une copie personnalisée, l'empreinte du partagé copié ou gardé
  (« Garder ma version »), qui dit que le référentiel a évolué DEPUIS. NULL sur
  un partagé, et pour les copies d'avant v63 (comparées alors valeur par
  valeur). **Aucun backfill**, pas de RLS ajoutée (policy de v46). Rollback :
  `rollback_v63.sql` (perd les « Garder ma version » ; aucun calendrier perdu).

- **v62 [US-261, US-260]** — crée `actions_menees` (la mémoire de ce que le compagnon a
  FAIT : une entrée par écriture exécutée, geste ou commande ; `nature`
  `geste | commande`, `cible_type` + `cible_id` ou `cible_nom`, `resume`, `avant` /
  `apres` JSONB, `canal`, `statut` `reussie | echouee`, `proposition_id` ON DELETE SET
  NULL), **RLS stricte** par `potager_id` (comme `echanges_conversation`) : les actions
  d'un potager ne se lisent jamais depuis un autre. Écrite par le chemin d'exécution
  (`compagnon/actions_menees`), jamais par un outil de l'agent ; purgée à 30 jours par le
  job de 04h00. Ajoute `propositions.traite_canal` (le canal qui l'a fait sortir de
  l'attente : un « oui » sur une proposition déjà traitée répond où et quand). Additive :
  rien à reprendre. Rollback : `rollback_v62.sql` (perd les actions menées).

- **v61 [US-259]** — une seule table de **propositions**, communes aux canaux.
  `gestes_intentions` est RENOMMÉE `propositions` (séquence, index et policy
  suivent) : chaque geste en attente reste la même ligne, même `id`, même `code`,
  donc même lien `?start=`. `geste` devient `contenu` ; `nature` (`geste` |
  `commande` | `plan`, CHECK) distingue le geste de la file d'US-224 d'une
  proposition de conversation. Les états passent au féminin (CHECK
  `en_attente | confirmee | abandonnee | perimee | remplacee`) — reprise entre
  marqueurs `REPRISE`, exécutée telle quelle par
  `tests/test_us259_conversation_propositions.py`, idempotente. `notifiee`
  (TRUE pour les gestes : 3 jours ; FALSE en conversation : 30 min), `canal`,
  `remplacee_par_id`. La sortie de l'attente est un `UPDATE … WHERE etat =
  'en_attente'` (`compagnon/propositions.sortir`) : jamais une lecture puis une
  écriture. Crée `echanges_conversation` (10 derniers échanges, 30 min
  glissantes, purge à 30 jours par le job de 04h00), **RLS stricte** : la purge
  arme chaque potager à son tour. La policy de `propositions` reste celle de v50
  (lecture tolérante au GUC désarmé, écriture stricte). Rollback :
  `rollback_v61.sql` (perd échanges et propositions de conversation).

- **v60 [US-258]** — ajoute à `potager_membres` (clé `(user_id, potager_id)`, donc le couple jardinier × potager)
  `prenom_compagnon` VARCHAR(30) nullable (NULL = jamais donné, jamais supposé),
  `registre_compagnon` VARCHAR(12) NOT NULL DEFAULT `voisin` (CHECK `sobre|voisin|gouailleur`)
  et `compagnon_accueilli` BOOLEAN NOT NULL DEFAULT FALSE (le premier contact a eu lieu).
  Pas de nouvelle table ni de RLS. **Aucun backfill** : chaque membre est accueilli une fois. Rollback : `rollback_v60.sql` (perd prénoms et registres).

- **v57 [US-212]** — ajoute `evenements.levee_terminee` (BOOLEAN nullable) : la levée d'un
  lot de semis déclarée **terminée**, qui clôt la germination du lot. CHECK
  `ck_evenements_levee_terminee_levee_seule` : seul un événement `levee` la porte. NULL pour
  tout autre geste ; une levée en cours porte FALSE ou NULL (les deux se lisent « pas
  terminée »). **Aucun backfill** : aucune levée n'existait. Le nombre de levés tient dans
  `quantite`, le lot dans `origine_graines_id` — aucune autre colonne. Rollback :
  `rollback_v57.sql` (perd l'indication « terminée » ; les comptages restent).

- **v55 [US-209]** — ajoute `evenements.numero_lot` (INTEGER nullable, CHECK
  semis seul, index unique partiel `(potager_id, numero_lot)`) et
  `potagers.compteur_lots` (INTEGER NOT NULL DEFAULT 0). Le numéro est posé par
  l'écouteur `before_flush` de `database/numerotation_lots.py` : le compteur se
  prend par `UPDATE … compteur_lots + 1` dans la transaction du semis (la ligne du
  potager est verrouillée → pas de collision) et ne recule jamais (jamais
  réutilisé). Ensemble numéroté = celui de `GET /pepiniere/lots` (parcelle absente
  ou pépinière, filière non `pleine_terre`). **Reprise** entre marqueurs
  `REPRISE` (modèle v47), exécutée telle quelle par
  `tests/test_us209_numero_lot.py` : potager par potager, dans l'ordre des dates
  puis des identifiants, À LA SUITE du plus grand numéro existant ; ne touche que
  les NULL (idempotente) ; aligne le compteur sans jamais l'abaisser. Le numéro
  n'est jamais `evenements.id`. Rollback : `rollback_v55.sql` (perd les numéros
  attribués).
- **v54 [US-208]** — ajoute `parcelles.type_pepiniere` (VARCHAR(8) nullable) :
  `chaude` (chauffée ou à l'intérieur) ou `froide`. NULL = type non renseigné,
  état à part entière ; AUCUN backfill. CHECK `ck_parcelles_type_pepiniere` :
  aucun type hors pépinière (`est_pepiniere`), deux valeurs seulement — revalidé
  au point d'écriture (`utils.parcelles._pepiniere`). Ce n'est PAS `abri` (v49).
  Ne pilote encore aucun calcul (US-214, US-219, US-220 le consommeront).
  Rollback : `rollback_v54.sql`.
- **v53 [US-225]** — ajoute `parcelles.longueur_m` (NUMERIC(5,1) nullable,
  CHECK 0,5–200) : la longueur UTILE de la planche dans le sens où l'on plante,
  base de calcul des places de TOUS ses rangs (US-227). NULL = jamais
  renseignée, ce qui n'est PAS « zéro mètre ». AUCUN backfill : la longueur ne
  se déduit jamais de la superficie.
  ⚠️ Aucune colonne de LARGEUR, et c'est délibéré : la largeur se déduit à la
  lecture (`superficie_m2 ÷ longueur_m`, `utils.parcelles.largeur_deduite`), ne
  sert qu'à l'affichage et n'est jamais réinjectée dans un calcul. La stocker
  aurait créé un triplet longueur × largeur × superficie dont deux valeurs sur
  trois auraient dérivé à la première correction.
  Comme la borne 1–99 de `nb_rangs` (v52), les bornes sont une propriété stable
  du domaine : CHECK SQL, revalidé au point d'écriture Python.
- **v52 [US-197]** — ajoute `parcelles.nb_rangs` (SMALLINT nullable) : le
  nombre de rangs DÉCLARÉS d'une planche, dénominateur de la Vue plan
  (« 13 rangs occupés sur 18 déclarés »). **Aucun backfill** — NULL veut dire
  « jamais renseigné », et le lire comme « zéro rang » ferait passer chaque
  planche existante pour une planche sans place. Contrairement à `parcelles.abri`
  (v49), dont le vocabulaire se révise en Python, la borne 1–99 est une propriété
  stable du domaine : elle est posée en CHECK SQL (`ck_parcelles_nb_rangs`) et
  redoublée au point d'écriture (`utils.parcelles._nb_rangs`), que SQLite — donc
  les tests — n'obtiendrait pas du CHECK. La colonne ne pilote AUCUN calcul :
  ni stock, ni `occupation_pct`, ni confiance. Elle n'a rien à voir avec le
  « rang » d'un événement, qui reste un multiplicateur de geste.
- **v51 [US-224]** — transforme `gestes_intentions` en **file d'attente**.
  `consomme_le` devient `traite_le` (renommage délibéré : ce n'est plus « ce
  lien a servi », à l'ouverture, mais « ce geste est sorti de la file », à la
  confirmation ou à l'abandon — garder l'ancien nom aurait laissé cohabiter
  deux sémantiques opposées sous la même colonne), et ajoute `etat`
  (`en_attente | confirme | abandonne | perime`), `motif_refus` et
  `avertissement_le`. `expire_le` ne change pas de forme, seulement de valeur :
  trois jours depuis le dépôt, **par geste** — jamais par pile. Crée
  `files_gestes_reglages`, une ligne par compte pour ce qui relève de la
  RELANCE et n'appartient à aucun geste (coupure, dernière invitation,
  dernière relance, message à remplacer) ; **pas de RLS** sur celle-ci, comme
  `liaisons_telegram` : c'est une table de compte, pas de jardin. La RLS de
  `gestes_intentions` est INCHANGÉE, et c'est un choix : US-224 fait du bot un
  écrivain sur cette table, il arme donc `app.potager_id` sur le potager DU
  GESTE avant chaque mise à jour (`file_gestes._ecriture`) plutôt que de
  relâcher le `WITH CHECK`, ce qui aurait ouvert l'écriture croisée entre
  potagers.
- **v50 [US-196]** — crée `gestes_intentions` : un geste pré-parsé déposé par
  la PWA, que le bot confirme. La table existe parce que l'API et le bot sont
  DEUX PROCESSUS — un cache mémoire ne traverse pas cette frontière. Sa policy
  RLS est **tolérante au GUC non armé en lecture**, seul moyen pour le bot de
  retrouver un geste par son code avant de savoir de quel potager il relève ;
  l'écriture, elle, exige le GUC.
- **v47 [US-069]** — ajoute `evenements.contexte_semis` nullable (`pepiniere` |
  `pleine_terre` | NULL), avec un CHECK qui n'autorise ce contexte que sur un
  `semis`, et rejoue le seul backfill non présomptueux : un semis chaîné à une
  `mise_en_godet` (`origine_graines_id`) devient `pepiniere`, tout autre reste
  NULL — jamais présumé `pleine_terre`. Cet UPDATE vit entre des marqueurs
  `REPRISE` et est exécuté tel quel par `tests/test_us069_contexte_semis.py` :
  on l'édite là, on ne le recopie jamais. La colonne ne pilote AUCUN calcul de
  stock (le stock dérive toujours de `parcelles.est_pepiniere`).
- **v46 [US-068]** — crée le calendrier cultural (`itineraire_cultural`,
  `fenetre_culturale` par zone climatique, `duree_culturale` commune à toutes
  les zones), les trois sous la politique RLS `potager_id NULL = partagé`, et
  ajoute `potagers.zone_climatique` nullable, qui ne stocke que le choix
  explicite du jardinier : la zone déduite de la localisation se calcule à la
  lecture (`app/services/calendrier_cultural.zone_depuis_localisation`), jamais
  en backfill SQL. Aucune ligne de calendrier n'est semée.
- **v45 [US-165]** — crée `symptome` (index GIN plein texte) et
  `symptome_bioagresseur` (arête pondérée), toutes deux sous RLS. `symptome` n'a
  volontairement **pas** de `culture_id` : un symptôme n'appartient à aucune
  culture, et c'est la jointure avec `culture_bioagresseur` qui désigne la piste —
  une colonne de culture aurait dupliqué chaque symptôme par culture et rendu la
  désambiguïsation CA14 structurellement impossible.
- **v44 [US-172]** — ajoute `commande_interpretee` / `issue_interpretation` à
  `routage_logs` (nullable, idempotent), pour journaliser une commande
  interprétée et le sort de sa confirmation sans surcharger `issue_savoir` d'US-098.
- **v43 [US-162]** — bioagresseurs et relation culture × bioagresseur.
- **v42 [US-098]** — crée `knowledge_documents` / `knowledge_chunks` (index GIN
  plein texte, RLS sur les deux tables), ajoute `score_savoir` / `issue_savoir` à
  `routage_logs`, et crée la configuration de recherche `french_sans_accent`
  (`french` + `unaccent`). Ce n'est pas un raffinement : `french` seul lemmatise
  mais ne retire PAS les accents, donc « récolter » et « recolter » sont deux
  lexèmes sans rapport, et un jardinier qui tape sans accents — la norme sur
  mobile — rate chaque terme accentué du corpus. La migration le vérifie
  (`to_tsvector('french_sans_accent', 'récolter recolter')` doit rendre un seul
  lexème). Elle doit rester identique à `app/services/connaissance.CONFIG_FTS`,
  qui sert à l'écriture comme à la requête.

## RLS

Une fiche ou une ligne GLOBALE (`potager_id NULL`) ne s'écrit qu'avec le rôle
propriétaire de la base, jamais `app_user` — même règle pour
`tools/importer_referentiel.py` et `tools/ingerer_connaissance.py`.
