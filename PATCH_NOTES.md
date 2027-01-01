## [v3.167.0] — 2026-12-31

### 🚀 Nouveautés
- Lit tous les messages écrits et vocaux de Telegram avec le même moteur, quels que soient les mots employés (US-396).
- Montre une seule carte par message avec tout ce qui sera écrit, ce qui est déduit ou inconnu, et les boutons « Confirmer » et « Annuler » (US-396).
- Propose en boutons les choix réels du potager quand il manque une information, et demande la parcelle plutôt que de noter un geste au sol sans elle (US-396).
- Répond après l'accord ce qui a été noté et ce qui ne l'a pas été, et n'écrit rien quand on touche une ancienne carte ou quand le modèle ne répond pas (US-396).

### 🔧 Améliorations techniques
- Retire l'ancien chemin des messages libres de Telegram ; `migration_v85` et `MISTRAL_API_KEY` requises (US-396).
- Ramène les réglages de modèle à quatre (`IA_MODEL`, `IA_MODEL_FORT`, `IA_MODEL_TRANSCRIPTION`, `IA_MODEL_VOIX`) ; les anciens sont ignorés et signalés au démarrage.
- Renomme les variables `GROQ_…` en `IA_…` (`IA_GROQ_API_KEY` obligatoire) : à faire dans le `.env` du serveur avant le déploiement.
- Sert l'analyse approfondie avec le modèle fort (Mistral Large 4) ; la réflexion se règle à part pour la lecture (`IA_REFLEXION_LECTURE`, `low`) et pour l'analyse (`IA_REFLEXION_ANALYSE`, `medium`).

## [v3.166.0] — 2026-12-31

### 🚀 Nouveautés
- Prépare le contrôle et l'écriture des fiches de gestes : chaque opération est prête, à préciser ou impossible, et rien ne s'écrit sans accord ; Telegram et l'application ne s'en servent pas encore (US-394).
- Affiche un don sous le nom « Don », sans symbole d'argent, au Journal, dans le carnet et la fiche d'un lot et dans l'historique du bot (US-394).

### 🔧 Améliorations techniques
- Ajoute les contrôles sur les faits du potager, sans lecture de la phrase, et l'écriture une opération par transaction, sans doublon à la reprise (US-394).
- Distingue un don d'une vente dans les comptes de stock et de pépinière (US-394).
- Fait écrire la saison entière à `rejouer_saison.py --simule` à partir des fiches attendues, sans modèle, et garde l'ancienne simulation avec `--ancien` (US-394).

### 💾 Base de données
- Ajoute `migration_v85.sql` : table `operations_proposees`, colonnes `motif`, `destinataire` et `est_don` sur `evenements`, à jouer avant de relancer le bot ou l'API (US-394).

## [v3.165.0] — 2026-12-30

### 🚀 Nouveautés
- Note une récolte en kilos, en bottes ou en pieds sans jamais demander combien de pieds elle représente (US-402).
- Affiche « En récolte · 3 bottes et 2 kg récoltés » dès que le nombre de pieds restants n'est plus sûr, partout de la même façon (US-402).
- Quand un nombre et un poids sont dits ensemble, garde le nombre seul pour les cultures dont la récolte arrache le pied ; tomates, haricots et vivaces gardent les deux (US-402).
- Annonce « culture terminée » quand une récolte comptée vide le stock (US-402).
- Propose le bouton facultatif « C'était la dernière » après une récolte non comptée, dans Telegram et dans l'application (US-402).
- Accepte un semis en pleine terre sans quantité : la culture est aussitôt « en place », avec sa date (US-402).

### 🐛 Corrections
- Enregistre une récolte qui dépasse le stock au lieu de la refuser, et signale l'écart une fois (US-402).
- Ne compte plus une botte pour un pied, ni des graines pour des pieds (US-402).
- Ne termine plus une culture à la récolte quand son nombre de pieds n'est pas connu, et n'invente plus de pieds à sa fin (US-402).
- Répond « déjà terminée depuis le… » à une fin de culture dite deux fois, au lieu d'une erreur (US-402).
- Affiche au Journal une récolte pesée et comptée sur une seule ligne, et l'annule en une fois (US-402).
- Ne suppose plus la variété d'une récolte : les cultures avec et sans variété sont toutes proposées (US-402).
- Comprend « bottes » et « pièces » comme des unités, sans les changer en poquets (US-402).

### 🔧 Améliorations techniques
- Regroupe la règle du reste en pieds dans `utils/reste_pieds.py`, lue par le plan, le stock, le bilan et le compagnon (US-402).
- Rend `nb_plants` nul dans `GET /plan` quand le nombre n'est pas connu, avec la phrase à afficher dans `libelle_quantite` (US-402).
- Met à jour les fiches d'aide, l'aide du bot et le guide utilisateur : corpus à réingérer (US-402).

## [v3.164.5] — 2026-12-25

### 🐛 Corrections
- Donne la fiche de saison d'une culture une seule fois par conversation, puis répond court, sauf si le jardinier la redemande ou change de culture (US-342).
- Explique comment ajouter une parcelle sur le plan ou sur Telegram, au lieu de parler d'en supprimer une (US-293).
- Trouve la bonne section de l'aide : une section qui répète un seul mot de la question ne passe plus devant celle qui y répond (US-098).

### 🔧 Améliorations techniques
- Trie la recherche de savoir par `ts_rank` sous PostgreSQL ; le score comparé au seuil de confiance ne change pas (US-098).
- Met à jour les fiches d'aide sur les parcelles et sur les réponses du compagnon : corpus à réingérer.

## [v3.164.4] — 2026-12-25

### 🐛 Corrections
- Retire d'un complément « non validé par l'application » tout nombre et toute autre culture que rien ne source, quelle que soit l'unité (US-342).
- N'envoie plus de conseil général sans accord ni avertissement quand la culture est inconnue : l'application le dit et propose le complément (US-342).
- N'invente plus d'écran ni de bouton pour ajouter une culture absente du catalogue, et dit que l'application ne sait pas encore le faire (US-351).
- Dit de quel jour vient chaque prévision (« demain », « après-demain ») pour ne plus annoncer demain le gel d'un autre jour (US-351).
- Demande au modèle le verbe du jardinier avant le type du geste, pour ne plus prendre « planter » mal écrit pour un semis (US-342).

### 🔄 Modifications
- Laisse le compagnon répondre lui-même à « ajouter une parcelle », « comment ajouter une parcelle ? » et « comment cultiver… ? » : trois réponses écrites d'avance selon la phrase sont retirées (US-342).

### 🔧 Améliorations techniques
- Compte dans la mesure du compagnon les nombres sans source et les compléments sans avertissement, et signale une météo attribuée au mauvais jour (US-337).
- Met à jour la fiche d'aide sur les cultures et le guide utilisateur.

## [v3.164.3] — 2026-12-25

### 🐛 Corrections
- Précise au compagnon la différence entre semer et planter, même quand le verbe est mal écrit (US-342).
- Retire aussi les durées en mois non vérifiées d'un complément « non validé par l'application » (US-342).

### 🔧 Améliorations techniques
- Compte dans la mesure du compagnon une durée en mois sans source comme inventée (US-337).

## [v3.164.2] — 2026-12-25

### 🐛 Corrections
- Ne laisse plus passer un chiffre non vérifié (distance, température) dans un complément « non validé par l'application » (US-342).
- Demande « tu l'as déjà fait, ou tu y penses ? » quand une quantité est dite seule après une envie, au lieu de préparer une carte (US-342).

## [v3.164.1] — 2026-12-24

### 🐛 Corrections
- Ne prépare plus de carte quand une quantité est dite après une simple envie : le compagnon propose « Noter » ou « J'y pense » (US-342).
- Ne répète plus la même question ni le même avertissement de saison d'un message à l'autre (US-342).
- Répond sur la culture demandée au lieu de lister les autres cultures du mois (US-351).
- Explique devant une plante malade tout ce qu'il faut regarder en une seule réponse, sans enchaîner les questions (US-342).
- Propose de donner la météo d'une ville à nommer quand le potager n'a pas de ville (US-351).
- Dit que l'application ne tient pas de stock de graines et ne présente plus les récoltes dans le stock (US-351).

### 🔧 Améliorations techniques
- Joue dans la mesure du compagnon la même réponse que l'application, et reprend quand le fournisseur refuse au lieu de perdre la note (US-337).
- Compte le hors-sujet à partir du moment où le jardinier a nommé une culture (US-337).
- Met à jour les fiches d'aide du compagnon, du stock et de la ville du potager, et le guide utilisateur.

## [v3.164.0] — 2026-12-24

### 🚀 Nouveautés
- Demande « tu l'as déjà fait, ou tu y penses ? », avec les boutons « Noter » et « J'y pense », quand une phrase de la PWA ne dit pas si le geste est fait (US-342).
- Signale sous la carte le risque d'un semis ou d'une plantation hors saison, sans bloquer la saisie (US-342).

### 🐛 Corrections
- Ne reprend plus dans un nouveau geste la quantité d'une carte déjà préparée (US-342).
- Redemande seulement la quantité après une réponse sans chiffre, sans reposer « fait, ou tu y penses ? » (US-342).
- Donne au compagnon la date du lendemain (US-342).

### 🔧 Améliorations techniques
- Explique cette question dans la fiche d'aide du compagnon (US-342).

## [v3.163.2] — 2026-12-23

### 🐛 Corrections
- Affiche dans « Ma saison » les pieds restants après une perte (« 3 pieds sur 4 »).

## [v3.163.1] — 2026-12-23

### 🔧 Améliorations techniques
- Ajoute au guide utilisateur un chapitre « Le bilan de saison » : vue Saison, carte bilan, comparaison, cultures à clore et clôture (US-375).
- Permet à Gaston d'expliquer « à clore », « rattachée par la parcelle » et où voir les récoltes de l'année (US-375).
- Supprime des fiches d'aide les dernières mentions de l'ancien écran Stocks (US-375).

## [v3.163.0] — 2026-12-23

### 🚀 Nouveautés
- Place chaque lien du bilan sous la partie qu'il concerne dans le compagnon de l'application, et ouvre le bilan d'une culture depuis sa ligne « À regarder » (US-378).
- Lit à voix haute un résumé du bilan écrit par l'application, en phrases complètes, sans appel au modèle (US-378).
- Permet d'ajouter une note à chaque culture cochée de la revue de clôture, relue dans le carnet, le bilan et le Journal (US-378).
- Ajoute « Tout décocher » à la revue des cultures à clore (US-378).

### 🐛 Corrections
- Termine par « Le détail est à l'écran. » une réponse coupée pour la lecture à voix haute (US-378).

## [v3.162.3] — 2026-12-23

### 🔧 Améliorations techniques
- Retire « Encore en place », « Annuler » et « Remettre à clore » de la revue : la case à cocher suffit, une culture non cochée reste « à clore » (US-374).

### 💾 Base de données
- Retire la table `clotures_ecartees` de `migration_v84.sql` et de son rollback, avant toute mise en production (US-374).

## [v3.162.2] — 2026-12-23

### 🐛 Corrections
- Permet de dicter la fin d’une culture semée sans quantité, qui répondait « rien à terminer » (US-374).
- Garde dans la revue les cultures « encore en place », avec « Remettre à clore » (US-374).

## [v3.162.1] — 2026-12-23

### 🔧 Améliorations techniques
- Aligne l'écran « Cultures à clore » sur la maquette de la clôture assistée : date, mot écrit au carnet et sa raison sur chaque ligne, effet annoncé avant la confirmation, récapitulatif après (US-374).
- Supprime le choix « Finie / Récoltée », désormais déduit de la culture (US-374).
- Ajoute « Annuler » sur une culture dite « encore en place » (US-374).

### 🐛 Corrections
- Permet de clore une culture semée sans quantité : la clôture répondait « rien à terminer » (US-374).
- Lie la fin de culture à son semis et enregistre « Récoltée en entier », comme l’écran l’annonce (US-374).

## [v3.162.0] — 2026-12-23

### 🚀 Nouveautés
- Propose de clore ensemble les cultures sans fin notée, avec pour chacune une date (dernière récolte, sinon dernier geste) modifiable, et les enregistre en une confirmation (US-374).
- Ouvre cette revue une fois par potager au premier affichage de la vue Saison, puis depuis la colonne « À clore », le mot de Gaston, la carte bilan et le lien que donne Gaston (US-374).
- Retire de la proposition une culture dite « encore en place », jusqu'au prochain geste noté sur elle (US-374).
- Permet de corriger la date d'une fin de culture depuis le bilan quand elle est signalée comme notée tard (US-374).
- Ajoute le lien vers la revue au message spontané de fin d'année (US-374).

### 🔧 Améliorations techniques
- Ajoute les routes `/saisons/cloture` et `PATCH /evenements/{id}/date-fin` (US-374).
- Met à jour les fiches `recoltes-et-pertes.md` et `statistiques-et-bilans.md` et deux questions de mesure (US-099).

### 💾 Base de données
- Ajoute `migration_v84.sql` et son rollback : colonne `potagers.cloture_proposee_le` et table `clotures_ecartees`.

## [v3.161.0] — 2026-12-22

### 🚀 Nouveautés
- Signale ce qui cloche ou ressort d'une saison (fin non notée ou notée tard, pertes en pépinière, récolte incomplète, écart au calendrier, rendement, même famille deux années de suite) sur la carte bilan, dans `/bilan` et auprès de Gaston (US-373).
- Affiche un mot de Gaston en haut de la vue Saison : cultures à clore, sinon fin notée tard (US-373).
- Prévient, si les messages spontanés sont activés, des cultures sans fin notée à partir de novembre et propose de noter la fin après une dernière récolte (US-373).
- Accompagne un bilan de culture d'un conseil tiré des fiches agronomiques, ou dit qu'il n'y en a pas (US-373).

### 🔧 Améliorations techniques
- Ajoute quatre seuils réglables dans `.env` (`SIGNAL_*`), valeurs de départ à mesurer (US-373).
- Met à jour la fiche `statistiques-et-bilans.md`, les deux guides et deux questions de mesure (US-099).

## [v3.160.0] — 2026-12-22

### 🚀 Nouveautés
- Ajoute la commande `/bilan [culture] [année]` : la synthèse d'une saison ou le bilan d'une culture, avec un bouton vers la carte bilan (US-372).
- Permet de demander le bilan de saison à Gaston et aux assistants IA, avec des chiffres calculés par l'application et le lien vers la carte (US-372).
- Regroupe « Comparer les saisons » par culture, à déplier par variété, avec une vue en kg seuls et une vue en pièces et bottes, sans pieds ni rendement (US-370).

### 🔧 Améliorations techniques
- Ajoute la capacité `voir_bilan_saison`, que le prompt MCP « Bilan de saison d'une culture » appelle désormais (US-372).
- Renomme au menu `/stats` en « Stocks, semis et pépinière en chiffres » : il ne porte pas sur une saison (US-372).
- Met à jour la fiche `statistiques-et-bilans.md`, les deux guides, SETUP et deux questions de mesure (US-099).

## [v3.159.0] — 2026-12-22

### 🚀 Nouveautés
- Refait « Comparer les saisons » : la courbe des kilos par saison avec la moyenne et l'écart, puis, pour l’année choisie et la précédente, un tableau des cultures (en kg avec le rendement par pied, ou en pièces et bottes) que l’on cherche, filtre et trie, chacune ouvrant son bilan (US-370).
- Ajoute au Tableau de bord la carte de la saison (kilos, cultures menées, cultures à clore) (US-371).
- Ajoute les accès au bilan depuis Cultures, la fiche d'une culture, le Journal et le détail d'une parcelle, avec un filtre de parcelle retirable dans la vue Saison (US-371).
- Propose « Voir le bilan » après une fin de culture, dans l'application comme dans Telegram (US-371).

### 🐛 Corrections
- Corrige le carnet illisible sur la carte bilan d'une culture plantée il y a plus d'un an (US-370).
- La fiche d'une culture n'affirme plus un lot d'origine qui était vide le jour de la plantation : elle l'affiche « à vérifier ».

### 🔧 Améliorations techniques
- Ajoute la comparaison par culture et variété à la synthèse de saison, la route `GET /saisons/cultures/{id}` et le champ `bilan_annee` de `GET /historique?series=true` (US-370, US-371).

### 🐛 Corrections
- Une plantation, une vente ou une perte ne puise plus dans un lot qui n'avait pas encore de godets à sa date ; les ventes sont prises en compte pour choisir le lot d'une plantation.
- Avertit quand une plantation dépasse les godets disponibles : elle est enregistrée, l'excédent reste sans lot.
- La fiche d'une culture et la carte bilan listent tous les lots d'origine de la parcelle.

## [v3.158.0] — 2026-12-20

### 🚀 Nouveautés
- Ajoute la carte bilan d'une culture : toucher une carte de la vue Saison ouvre, dans le panneau partagé, ses étapes datées, l'entonnoir de pépinière (graines, godets, plantés, perdus), sa récolte (kilos, pièces et bottes à part, rendement, durées) et ce qui manque ou a été deviné, dit en clair (US-369).
- Met la carte bilan à la maquette « Saison - Bilan EPIC 22 » : en-tête de la fiche (vignette, culture, variété et pieds), parcelle et origine sur deux lignes (le lot en une ligne avec « Voir le lot › »), statut à la date, cadre de récolte, « Son parcours » avec les pastilles des étapes (une étape non notée est dite), encadré « À vérifier », puis le carnet dans la carte, mois repliés à l'ouverture, chaque geste menant au Journal sur son jour (US-369).
- La parcelle s'ouvre au Plan, à la date de la culture seulement pour une saison passée (US-369).
- Met la vue Saison à la maquette : les années en pastilles dans le bandeau du haut, le total « 38 kg récoltés en 2026 » avec l'icône panier, « Grouper » (trois icônes) sous le total, la colonne « À clore » cerclée d'orange sur ordinateur, tablette et mobile, les titres de colonnes figés au défilement sur ordinateur et la barre des points figée sur mobile ; le titre de colonne n'est plus doublé à côté des points (US-368).
- Harmonise l'en-tête des fiches de culture (carte bilan, fiche du Plan et des Cultures, fiche d'un lot de la Pépinière) : vignette ronde cerclée de vert, nom en grand, variété et quantité en puces ; le cerclage n'était jamais dessiné (US-369).
- Retire de la carte bilan le lien « Ouvrir la fiche de la culture », qui revenait sur elle-même (US-369).

### 🔧 Améliorations techniques
- Ajoute `ailleurs` (parcelle et pieds) à `pepiniere` dans `GET /saisons/{annee}/cultures/{id}` pour écrire « 4 ici, 3 parcelle 17 » (US-369).
- Ajoute `CarteBilan.jsx`, `lib/carteBilan.js` (22 tests) et `ouvrirBilan` dans `useFiches`  (US-369).
- Met à jour la fiche `statistiques-et-bilans.md`, les deux guides et une question de mesure (US-099).

## [v3.157.0] — 2026-12-20

### 🚀 Nouveautés
- Ajoute la vue « Saison » (« Ma saison »), qui remplace l'écran Stocks : un cadre des kilos récoltés (pièces et bottes à part, jamais converties) et les cultures de l'année rangées en colonnes À clore, En cours, Vivaces et Terminées (US-368).
- Permet de choisir l'année, de grouper par culture, par parcelle ou par famille botanique, et de chercher une culture, une variété ou une parcelle ; une saison passée montre « Continuent en… » pour les cultures non finies au 31 décembre (US-368).
- Renomme l'entrée « Stocks » en « Saison » (nouvelle icône, même place) ; l'ancienne adresse `?vue=stocks` y mène (US-368).

### 🔧 Améliorations techniques
- Lit uniquement `GET /saisons` et `GET /saisons/{annee}` (US-367) ; supprime `views/Stocks.jsx` et adapte les tests qui le lisaient (US-368).
- Met à jour l'aide de la vue, les deux guides, les fiches `statistiques-et-bilans.md` et `stock-plants-calcul.md` et leurs questions de mesure (US-099).

## [v3.156.0] — 2026-12-18

### 🚀 Nouveautés
- Ajoute trois lectures du bilan de saison pour la PWA : les années qui ont des gestes avec leur résumé (kg, cultures par statut), la synthèse d'une année avec ses cultures filtrables par statut, parcelle, famille et culture, et le détail d'une culture de saison avec ses gestes et la manière dont chacun a été rattaché (US-367).

### 🔧 Améliorations techniques
- Ajoute `GET /saisons`, `GET /saisons/{annee}` et `GET /saisons/{annee}/cultures/{id}`, avec `date_ref` et `potager_id` ; un potager d'un autre jardinier répond 404, une culture inconnue ou d'une autre saison aussi, une année sans geste rend une synthèse vide (US-367).
- Ajoute `resume_des_saisons` et `lire_saison` à `app/services/bilan_saison.py` ; les routes restent des adaptateurs sans logique (US-367).
- Régénère `docs/openapi.json` (en retard depuis la v3.130.0) et met à jour la fiche `calendrier-cultural.md` (US-367).

## [v3.155.0] — 2026-12-17

### 🚀 Nouveautés
- Ajoute le calcul du bilan de saison : chaque culture, de son origine à sa fin, avec son statut (en cours, à clore, terminée), ses chiffres (pépinière, pieds, kg, pièces et bottes à part, rendement, durées) et ce qui manque, nommé (US-366).

### 🔧 Améliorations techniques
- Ajoute le service `app/services/bilan_saison.py` (`saisons_disponibles`, `cultures_de_saison`, `synthese_de_saison`, `culture_de_saison`), en lecture seule et sans appel de modèle, socle des routes d'US-367 et des écrans de l'ÉPIC 22 (US-366).
- Ajoute l'option `toute_histoire` à `lire_tuiles` et `culture_de_saison.lire_saisons` pour lire toutes les séries du potager ; Plan, fiche et statistiques ne changent pas (US-366).
- Mesure le bilan à environ 0,4 s sur le potager de dev le plus chargé : la table dédiée n'est pas nécessaire (US-366). Pas de migration.

## [v3.154.1] — 2026-12-17

### 🐛 Corrections
- La question posée quand une récolte, une perte ou une fin de culture peut viser plusieurs parcelles s'écrit « Quelle parcelle ? » au lieu de « Quels pâtissons ? ». Quand les choix sont sur la même parcelle (deux variétés, deux semis), elle garde le nom de la culture (US-364).

### 🔧 Améliorations techniques
- Met à jour la fiche d'aide `recoltes-et-pertes.md` et ses questions de mesure (US-099).

## [v3.154.0] — 2026-12-17

### 🚀 Nouveautés
- Garde la fiche d'une culture terminée, avec « Terminée le 13 décembre », la parcelle où elle était, ses étapes datées et tout son carnet (US-365).

### 🐛 Corrections
- Corrige le Journal, où toucher un geste d'une culture terminée ouvrait la même culture encore en place sur une autre parcelle (US-365).

### 🔧 Améliorations techniques
- Ajoute `GET /plan/suivi?serie_id=` (suivi et carnet d'une culture de saison) et `GET /historique?series=true` (culture de saison de chaque geste), sans migration (US-365).
- Met à jour les fiches d'aide `parcelles-et-plan.md` et `journal-et-corrections.md` (US-099).

## [v3.153.0] — 2026-12-17

### 🚀 Nouveautés
- Relie chaque récolte, perte et fin de culture à la plantation (ou au semis) qu'elle concerne. Si une seule culture correspond, aucune question n'est posée (US-364).
- Demande « Quels pâtissons ? » avec un bouton par culture en place (parcelle, variété, date, nombre de pieds) quand plusieurs correspondent. La question est la même dans le bot, dans Gaston, sur la carte Telegram et dans l'assistant MCP (US-364).
- Relie aussi à leur culture les soins (arrosage, paillage, traitement…) et les notes, sans jamais poser de question (US-364).

### 🔧 Améliorations techniques
- Le suivi des cultures et la fiche se fient d'abord à ce lien, puis aux règles d'avant. Chaque rattachement garde sa provenance (lien écrit, parcelle, seule parcelle, date), qui servira au bilan de saison (US-364).
- Une perte ou une récolte reliée est retirée de sa propre ligne du Plan, sans répartition au prorata (US-364).
- Met à jour la fiche d'aide `recoltes-et-pertes.md` (US-099). Pas de migration.

## [v3.152.1] — 2026-12-16

### 🐛 Corrections
- Refuse une récolte datée après la fin de culture sur la parcelle, tant que la culture n'y a pas été replantée. Une récolte du jour de la fin, ou notée en retard avec sa date, reste possible (US-320).
- Ne propose plus une parcelle où la culture est terminée quand l'application demande « dans quelle parcelle ? » (US-320).
- Gaston demande sur quelle parcelle quand une récolte est dite sans parcelle et que la culture est en place sur plusieurs (US-320).
- Corrige les questions sur une culture écrite sans accent (« patisson » pour pâtisson), qui ne trouvaient rien.
- Quand rien n'est enregistré pour la culture demandée, l'application le dit au lieu de laisser le modèle composer une réponse.
- Corrige le bot qui restait bloqué sur « Tapez Confirmer ou Annuler » après une correction refusée ou une suppression en erreur.

### 🔧 Améliorations techniques
- Ajoute le cahier de tests « Récolte et fin de culture » et met à jour la fiche d'aide `recoltes-et-pertes.md` (US-099).

## [v3.152.0] — 2026-12-15

### 🚀 Nouveautés
- Ajoute le calendrier propre à une variété : une variété peut avoir ses périodes et ses délais, et reprend ceux de sa culture pour ce qu'elle ne précise pas (US-376).
- Ajoute la liste « Variété » sur la fiche d'une culture, dès qu'une de ses variétés a son calendrier (US-376).
- Ajoute la lecture et la correction d'une variété avec `/calendrier <culture> <variété>`, pour le potager seulement (US-376).
- Améliore les dates recalées du plan, les lots de pépinière et les rappels, qui suivent le calendrier de la variété notée (US-376).

### 🔧 Améliorations techniques
- Ajoute le champ `variete` au référentiel des cultures et y découpe les noms qui contenaient une variété (courge, potiron, hubbard, pâtisson, potimarron, butternut…) (US-376).
- **Migration v83 à jouer avant l'import du référentiel** : colonnes `variete` et `variete_normalisee` sur `itineraire_cultural` (US-376).
- Met à jour `/help`, le guide utilisateur et la fiche d'aide `calendrier-et-zone-climatique.md` (US-099).

## [v3.151.0] — 2026-12-13

### 🚀 Nouveautés
- Améliore le Plan sur téléphone, qui montre la parcelle courante en grand avec ses rangs numérotés, « à faire » marqué sur la culture, la parcelle précédente ou suivante et un petit plan à la demande.
- Améliore le Plan sur ordinateur, avec le potager à gauche et la parcelle choisie à droite, rang par rang.
- Ajoute la ligne « Hors du plan », qui ouvre d'un bouton les parcelles pas encore dessinées.
- Ajoute une animation d'arrivée du plan, désactivée si la réduction des mouvements est demandée.
- Améliore la fiche d'une culture : emplacement et origine en tête, récolte cumulée, actions selon la situation et carnet replié par mois.

### 🐛 Corrections
- Corrige le message affiché sur un rang libre, qui invitait à glisser une carte disparue.
- Améliore le contraste de plusieurs textes du Plan.

### 🔧 Améliorations techniques
- Retire du Plan le cadre « Aujourd'hui au potager » et le glisser d'une carte vers un rang libre.
- Met à jour la fiche d'aide `parcelles-et-plan.md` du corpus (US-099).
- Ajoute le protocole de retouche des écrans (`docs/PROTOCOLE_IMPECCABLE.md`) et remplace « dû » par « à faire » dans `DESIGN.md` et `PRODUCT.md`.

## [v3.150.1] — 2026-12-11

### 🐛 Corrections
- Corrige la clôture d'un lot dormant quand le calendrier est placé sur une date passée : elle est notée à cette date, et le lot passe bien dans « Terminés » (US-362).
- Corrige la fiche d'un lot, qui se lit maintenant à la même date que le Parcours (US-362).
- Empêche de préparer un nouveau geste sur un lot déjà clôturé (US-362).
- Refuse une clôture datée d'avant le dernier geste noté sur le lot (US-362).

## [v3.150.0] — 2026-12-10

### 🚀 Nouveautés
- Ajoute en tête du Parcours de la pépinière un bandeau repliable des lots dormants, avec pour chacun le nombre de jours sans geste, ce qui reste, la pépinière et le dernier geste noté (US-362).
- Ajoute la clôture d'un lot dormant directement à l'écran, confirmée sur sa carte et annulable pendant quelques secondes (US-362).
- Ajoute « Mettre en terre » sur un lot dormant : Gaston demande où, propose la plantation sur la parcelle touchée et n'écrit rien sans « Confirmer » (US-362).
- Ajoute à la fiche d'un lot dormant un encadré qui l'explique, avec les deux mêmes gestes (US-362).
- Améliore le Mot de Gaston du Parcours, qui signale d'abord le lot dormant le plus ancien et mène à sa carte (US-362).

### 🔧 Améliorations techniques
- Ajoute les routes `POST /pepiniere/lots/{numero}/cloture` et `DELETE /pepiniere/lots/{numero}/gestes/{evenement_id}`, et le contexte de lot (`numero_lot`) transmis au compagnon (US-362).

## [v3.149.3] — 2026-12-10

### 🐛 Corrections
- Corrige sur iPhone le zoom automatique à la saisie (chat du compagnon, recherche de la Pépinière) qui obligeait à recadrer l'écran.

## [v3.149.2] — 2026-12-10

### 🐛 Corrections
- Corrige sur mobile le décalage latéral de toute la page lors d'un glissement en diagonale (par exemple sur la Pépinière).
- Corrige le retard des points du Parcours et des Lots, qui suivent maintenant la colonne en direct pendant le défilement.
- Corrige la zone des colonnes qui pouvait rester figée à mi-chemin quand le doigt interrompait un changement de stade.

## [v3.149.1] — 2026-12-09

### 🐛 Corrections
- Corrige sur mobile le défilement horizontal de la Pépinière (Parcours et Lots) : les colonnes ne sont plus décalées ni coupées à gauche.
- Corrige le blocage lors du passage d'un stade ou d'un filtre à l'autre, et recale la colonne après une rotation ou un changement d'onglet.

## [v3.149.0] — 2026-12-05

### 🚀 Nouveautés
- Regroupe le calendrier, les attributs et les associations des cultures dans un seul fichier de rédaction interne, `cultures_redaction_interne.json`, qui devient la référence à maintenir.
- Ajoute dans l'éditeur du plan un bloc « Taille du potager » pour régler la longueur et la largeur à tout moment.
- Remplace au déploiement les valeurs de calendrier partagé qui divergeaient de la rédaction interne (171 cases, par exemple la levée de la tomate passe de 7-14 à 5-11 jours) ; les calendriers propres aux potagers et les saisies au bot ne changent pas.

### 🔧 Améliorations techniques
- Retire de l'import au déploiement les manifestes Wind River, calendrier et attributs, remplacés par le fichier unique ; l'adaptateur Wind River est conservé mais n'alimente plus rien.
- Supprime 8 tests portant sur l'ancien manifeste Wind River et remplace le test du gabarit vide par un test d'import sans refus et sans réécriture au rejeu.
- Met à jour les fiches `docs/domaines/` du calendrier, du référentiel et des migrations (US-254).

### 💾 Base de données
- Ajoute `migration_v82.sql` : fait passer les valeurs du référentiel d'origine `wind_river_greens` sous l'origine `redaction_interne`, sans modifier aucune valeur ; à jouer avant l'import, ce que fait déjà le workflow de déploiement.

### ⚠️ Breaking changes
- Retire l'attribution Wind River Greens (CC BY 4.0) des calendriers et des attributs servis par l'API.

## [v3.148.1] — 2026-11-29

### 🐛 Corrections
- Toucher « Noter » ne déclenche plus le micro de lui-même quand le mode vocal est allumé : Gaston s'ouvre, et l'écoute commence au toucher du micro (US-324).

### 🚀 Nouveautés
- Ajoute dans « Mon compagnon », section « Voix », l'interrupteur « Ouvrir le micro quand je touche Noter », éteint par défaut et propre à l'appareil (US-324).

### 🔧 Améliorations techniques
- Amende le CA1 d'US-324 ; met à jour la fiche du corpus sur le compagnon et le guide utilisateur (US-099, US-324).

## [v3.148.0] — 2026-11-25

### ⚡ Performance
- L'écran Cultures s'ouvre sans évaluer la confiance de chaque espèce du référentiel : la lecture `GET /cultures/vue` ne fait plus trois évaluations par espèce (calendrier, météo, pépinières), soit environ 300 évaluations et 4 secondes à chaque ouverture sur une centaine d'espèces. Plus aucune ligne de confiance n'apparaît dans le journal du serveur à l'ouverture (US-361).

### 🔧 Améliorations techniques
- Supprime l'ancien écran Cultures devenu sans objet : la carte `CarteCulture`, le tri par confiance, les filtres de mois et de tri, le message « confiance indisponible », la suggestion et leurs libellés dans `lib/cultures.js` ; l'option `confiance` du client `vueCultures` disparaît (US-361).
- Amende les critères d'US-204 sur les étoiles (CA4), la suggestion de la semaine (CA6) et la météo indisponible (CA10) : leurs tests sont remplacés par un test qui garantit qu'aucune confiance ni lecture météo n'a lieu. La confiance d'UNE culture est inchangée (onglet Référence de la fiche, fiche calendrier, tuiles du Plan, `GET /plan/confiances/candidates`) (US-361).
- Aucune fiche du corpus ne décrivait d'étoiles ni de suggestion sur l'écran Cultures : rien à corriger (US-099, US-361).

### ⚠️ Breaking changes
- `GET /cultures/vue` ne renvoie plus `etoiles`, `confiance_equivalent` et `suggestion` par culture, ni `meteo_disponible` et `confiance_indisponible` au niveau de la réponse ; le paramètre `confiance` ajouté par US-355 est retiré. Seul client connu : la PWA du même dépôt (aucun appel dans les capacités du compagnon, les outils MCP ni `tools/`) (US-361).

## [v3.147.0] — 2026-11-25

### 🚀 Nouveautés
- Ajoute « Aide de la vue » au menu ⋯ de la barre d'outils : une fenêtre par écran (Statistiques, Plan, Cultures, Pépinière, Stocks, Journal) qui renvoie à la section du guide et propose « Demander à Gaston » (US-359).
- Réécrit le guide utilisateur pour la navigation d'aujourd'hui : l'anatomie d'une page, Noter seule porte vers Gaston, la règle des temps, le menu ⋯ et ses exports, la fiche commune, le catalogue et « Ajouter à mon potager », les Récoltes par saison, les trois onglets de la Pépinière et le mode sombre ; ajoute la section « Les écrans, un par un » (US-359).

### 🔧 Améliorations techniques
- Met à jour dans le corpus les fiches sur Gaston, sur le journal et sur les cultures (nouvelle section « Ajouter à mon potager une culture du catalogue »), avec quatre questions de mesure dont « où sont les exports ? » (US-099, US-359).
- Ajoute `docs/EPIC 21 - SOCLE COMMUN DES VUES/03_RECETTE.md` : ce qui a été vérifié sur les écrans du socle (aucun débordement à 375, 768 et 1440 px, clair et sombre) et ce qui reste à regarder (US-359).

### ⚠️ Breaking changes
- Retire du guide les mentions du médaillon, de « Parcourir », des exports en ligne et de la personnalisation du tableau de bord (US-359).

## [v3.146.0] — 2026-11-25

### 🚀 Nouveautés
- Ouvre Gaston déjà renseigné depuis chaque porte : la culture sélectionnée ou ouverte, la fiche commune, la levée due, la fiche du lot, une tuile de l'onglet Semer, une action d'un Mot de Gaston, « Ajouter à mon potager » et « Une culture absente du catalogue ? » (US-358).
- Ajoute la phrase d'ouverture de Gaston (« Vous êtes sur fève. Dites ce que vous voyez, ou touchez une suggestion. »), déduite du contexte sans appel au modèle (US-358).
- Ajoute les suggestions selon le contexte : Récolte, Semis, Observation sans contexte ; « J'ai vu la levée » et « Pas encore » pour une étape due ; Récolte et Note en récolte ; « Libérer le rang » et Note une fois terminé ; les variétés du catalogue après la réponse de Gaston (US-358).
- Pré-écrit dans le champ la phrase d'une action (« Ajouter le céleri-rave à mon potager », « Semer l'oignon blanc de Paris en pépinière froide ») : le jardinier l'envoie lui-même (US-358).
- Affiche au bandeau le sujet d'une porte sans parcelle (« Céleri-rave · catalogue », « Lot n° 12 · Laitue ») sans jamais l'envoyer au serveur ; la croix le retire (US-358).

### 🐛 Corrections
- Corrige « Noter » depuis une fiche ouverte (culture du Tableau de bord, du Plan ou de Cultures, lot de la Pépinière sur ordinateur) : Gaston s'ouvrait puis se refermait aussitôt, la fiche et Gaston se fermant l'un l'autre ; c'est maintenant la fiche qui cède la place (US-358).
- Corrige le lien de la fiche d'un lot ouverte depuis le Parcours, qui proposait « Voir au Parcours » et ne menait nulle part : il propose « Voir dans Lots » et ouvre le registre entier sur la colonne de ce lot, qu'il amène en vue ; depuis les Lots, il mène toujours au Parcours (US-358).

### 🔧 Améliorations techniques
- Ajoute `lib/ouvertureGaston.js` (ouverture et suggestions, fonctions pures) et `ouvrirGastonSur` ; un Mot de Gaston peut porter un `sujet` en plus de sa `phrase` (US-358).

### ⚠️ Breaking changes
- « Pas encore » ne reporte plus l'étape d'un geste : il propose le report, qui n'est écrit qu'au « Confirmer » (US-358).
- Le bouton « Semer » d'une tuile de l'onglet Semer ouvre Gaston au lieu de déposer le geste dans la file (US-358).

## [v3.145.1] — 2026-11-25

### 🚀 Nouveautés
- Refait l'onglet Lots de la Pépinière sur la forme du Parcours : colonnes En cours, À régler, Terminés (la colonne « Tous » disparaît), lignes par mois de semis avec leur teinte, « vide » dans les cases sans lot ; sur mobile, un état à la fois avec les points, les lots groupés par mois (US-356).
- Les cartes de lot sont les mêmes dans le Parcours et dans Lots : l'icône du lot devant le numéro, et la frise des gestes datés (points passés évidés, dernier plein) (US-356).
- Pose les icônes retravaillées : la carte pliante pour l'onglet Parcours (celle de « Voir au Parcours ») et l'étiquette de lot pour l'onglet Lots, le titre de sa fiche, les numéros de lot, les variétés, l'origine d'une culture et le Journal (US-356).

### 🔧 Améliorations techniques
- Ajoute `IconeLot` et `Lot` (`components/ui`), `FriseGestes`, et `matriceRegistre` / `rangeesParMoisDeSemis` / `carteLotDuRegistre` dans `lib/pepiniereSocle.js` (US-356).
- Met à jour la fiche du corpus sur la pépinière par lot (US-099).

### ⚠️ Breaking changes
- Retire le filtre « Tous » et le bouton « Voir les lots à régler » du Mot de Gaston de l'onglet Lots : le tableau montre déjà la colonne « À régler » (US-356).

## [v3.145.0] — 2026-11-25

### 🚀 Nouveautés
- Ajoute la fiche commune d'une culture : la même s'ouvre depuis le Tableau de bord, le Plan, Cultures, les Stocks et le Journal, en panneau droit sur ordinateur et en feuille sur mobile (US-355).
- Ajoute à la fiche l'onglet Suivi (frise des étapes, carnet de la culture avec ses récoltes, gestes et notes, origine) et l'onglet Référence (calendrier, espacement, rotation, puis Maintenant, Référentiel, Variétés, Voisinages, Bioagresseurs) (US-355).
- Dit « Pas encore placé » et « Aucune étape notée » pour une culture sans place, et affiche un bandeau quand la composition de la fiche n'a pas pu être lue, chaque section non lue le disant à sa place (US-355).
- Refait Cultures en deux onglets : « Au potager · n », rangé par ce qui demande une action (À confirmer, À placer, En récolte, En croissance, Semé ou planté, Terminé), et « Catalogue · n », rangé par prochaine fenêtre de semis (US-355).
- Ajoute le Mot de Gaston de Cultures (les étapes à confirmer et le retard) et celui du Catalogue (la prochaine espèce à semer, « Ajouter le céleri-rave ») (US-355).
- Ajoute la fiche catalogue : « Pas encore au potager » ou « Au potager », la fenêtre, « Ajouter à mon potager » qui ouvre Gaston sans rien écrire, le calendrier, les variétés, l'espacement et la famille (US-355).

### 🐛 Corrections
- Corrige « Météo · 3 jours » du Tableau de bord : la carte « Aujourd'hui » montrait les températures de demain, car les prévisions du serveur commencent à demain ; elle affiche maintenant le maximum et le minimum de la journée d'aujourd'hui (US-354).

### 🔧 Améliorations techniques
- Ajoute `espacement` à `GET /cultures/{culture}/fiche`, en lecture seule et sans migration (US-355).
- Accélère l'écran Cultures : `GET /cultures/vue?confiance=false` saute l'évaluation de la confiance (trois par espèce du référentiel), que le nouvel écran n'affiche plus ; sans le paramètre, le comportement d'US-204 est inchangé (US-355).
- Ajoute `lib/ficheCommune.js`, `lib/culturesSocle.js`, `FicheCommune`, `FicheCatalogue`, `ReferenceCulture`, `CarteCultureSocle` et le hook `useFiches` (US-355).
- Permet à une action du Mot de Gaston de porter une phrase que Gaston reçoit à l'ouverture (US-355).
- Met à jour les fiches du corpus sur le plan et sur le calendrier (US-099).

### ⚠️ Breaking changes
- Remplace le suivi de culture du Plan et la fiche culture modale de Cultures par la fiche commune ; une ligne des Stocks ouvre cette fiche au lieu de la fiche calendrier, atteinte par l'onglet Référence (US-355).
- Retire de Cultures les filtres de mois et de tri, l'onglet « Toutes » et la confiance en étoiles sur les cartes ; les familles passent dans Filtrer (US-355).

## [v3.144.0] — 2026-11-25

### 🚀 Nouveautés
- Refait le Tableau de bord sur quatre rubriques : « À faire aujourd'hui · n », « Récoltes possibles · n », « Météo · 3 jours » (le jour de gel en ambre) et « Dernières notes du carnet » ; une rubrique vide disparaît (US-354).
- Ajoute le Mot de Gaston du Tableau de bord : le gel annoncé dans les trois jours, puis les étapes qui attendent votre œil (US-354).
- Refait les Stocks : quatre chiffres, cartes par famille botanique avec la pastille d'étape de chaque ligne, et recherche, Filtrer (famille, ordre alphabétique, origine) et exports dans la barre d'outils (US-354).
- Ajoute « Récoltes par saison » : la tuile des kilos récoltés ouvre une barre par année puis les cultures de l'année choisie, dans le panneau droit ou une feuille sur mobile (US-354).
- Ajoute le Mot de Gaston des Stocks : des godets qui attendent une place depuis plus de trois semaines alors qu'un rang est libre (US-354).
- Refait le Journal : jours en capitales, notes du jour regroupées (« 3 notes », la première à la main, « 1 sans texte », « + 1 autre »), gestes en ligne avec leur pastille, recherche « Culture, parcelle ou mot » et bilan de la semaine par Gaston (US-354).
- Fait suivre la date de la règle des temps au Journal, qui l'ignorait jusqu'ici (US-354).

### 🔧 Améliorations techniques
- Ajoute `commentaire` et `rang` aux événements de `GET /historique`, en lecture seule et sans migration (US-354).
- Ajoute `lib/accueilSocle.js`, `lib/stocksSocle.js`, `lib/journalSocle.js`, `SectionSocle`, `FeuilleFiltres` et `RecoltesParSaison` (US-354).
- Met à jour les fiches du corpus sur le Journal et sur les statistiques (US-099).

### ⚠️ Breaking changes
- Supprime la personnalisation du Tableau de bord (`ModalPersonnaliserDashboard`, `useDashboardWidgets`), les rubriques sans donnée et le conseil du jour ; les préférences déjà enregistrées sont ignorées (US-354).
- Retire de Stocks le tableau grand écran, les cartes détaillées et la modale des récoltes par variété ; une ligne ouvre la fiche calendrier de sa culture (US-354).

## [v3.143.0] — 2026-11-25

### 🚀 Nouveautés
- Refait l'écran de Gaston : en-tête clair, bandeau de contexte « Fève · Planche centrale · rang 6 », bulle du jardinier sur papier crème en écriture manuscrite avec « Dicté · 0:06 » ou « Écrit », champ en pilule et micro rond de 54 px (US-357).
- Regroupe ce que Gaston a compris dans un même tour en une seule carte « À enregistrer », une ligne par proposition avec la pastille de l'étape ; Confirmer les valide l'une après l'autre et dit l'échec sur la ligne concernée (US-357).
- Ajoute une rangée de pilules au-dessus de la saisie, « Photo · bientôt » toujours en dernier (US-357).
- Pose le Plan sur le socle : recherche « Parcelle ou culture », bandeau « Au 23 novembre » qui suit la règle des temps, rose des vents sur le plan réduit, légende repliable, et Mot de Gaston « 3 rangs à libérer » (US-360).
- Ouvre la fiche d'une culture ou d'une parcelle du Plan dans le panneau droit partagé, qui réduit le plan au lieu de le faire basculer en mobile (US-360).
- Affiche l'étape d'un rang à l'appui long sur le plan réduit et sur les pastilles des cartes, sans ouvrir la fiche (US-360).
- Passe « Ma pépinière » en trois onglets : Parcours, Semer · n et Lots · n, avec une ligne de contexte propre à chacun (US-356).
- Montre le Parcours en matrice emplacement × stade sur ordinateur, et un stade à la fois sur mobile (défilement aimanté, points, lots groupés par emplacement) (US-356).
- Ajoute la carte de lot avec son alerte orange (« Pas levé après 34 j », « Sans emplacement ») et la note du jardinier ; « Durée ? » n'y figure plus (US-356).
- Ajoute l'onglet Semer : fenêtres ouvertes avec « reste 7 j », cultures écartées avec leur motif (« Graines épuisées : à racheter », « Un lot est déjà en cours (#59) ») et prochaines ouvertures (US-356).
- Refait le registre des Lots : bilan de la saison, filtres avec leurs comptes (points sur mobile), groupes par mois de semis et frise des gestes datés (US-356).
- Ouvre la fiche d'un lot au format de la fiche commune (panneau droit ou feuille) avec Noter, Voir au Parcours, gestes datés et carnet du lot (US-356).
- Ajoute les Mots de Gaston du Parcours, de Semer et des Lots, calculés sans modèle (US-356).

### 🔧 Améliorations techniques
- Ajoute à la lecture du parcours les champs `a_semer_ecartees` et `prochaines_ouvertures`, et la `note` du lot, sans migration ni route nouvelle (US-356).
- Ajoute `lib/carteAEnregistrer.js`, `lib/planSocle.js` et `lib/pepiniereSocle.js`, ainsi que `PagerAimante`, `CarteAEnregistrer`, `CarteLot` et `FicheLotCommune` (US-356, US-357, US-360).
- Permet à une vue de déclarer son en-tête (onglets et ligne de contexte) et de dessiner son contenu dans le panneau partagé par portail (US-356, US-360).
- Met à jour les fiches du corpus sur la Pépinière et la carte de Gaston (US-099).

### ⚠️ Breaking changes
- Retire « Aller au lot n° » (remplacé par la recherche « Lot n°, culture ou variété »), la bande des semis et le tiroir des dormants du Parcours, et le panneau interne de 360 px du Plan (US-356, US-360).
- Ne propose plus « Préciser » dans le bandeau de contexte de Gaston : sans contexte, le bandeau n'est pas affiché (US-357).

## [v3.142.0] — 2026-11-24

### 🚀 Nouveautés
- Pose la coquille commune : chaque écran a le même en-tête, le même Mot de Gaston, la même barre d'outils (date, recherche, Filtrer, ⋯) et un contenu qui défile seul (US-353).
- Remplace le médaillon flottant de Gaston par Noter, le seul bouton rond : au centre de la barre basse sur mobile, en bas à droite sur ordinateur, avec la pastille de la culture (ou le micro) et les messages non lus (US-353).
- Ajoute le Mot de Gaston, calculé sans modèle : deux phrases au plus, une à trois actions, absent quand Gaston n'a rien à dire (US-353).
- Ouvre la règle des temps juste sous la barre d'outils dans toutes les vues ; le bouton date passe en ambre avec la date courte, et le glissé à la souris continue sur son élan (US-353).
- Ajoute un panneau partagé de 400 px sur ordinateur et une feuille montante sur mobile, où Gaston s'ouvre en plein écran (US-353).
- Rend la barre du bas plus lisible : pastille verte derrière l'onglet actif, « Plus » qui prend le nom de la vue rangée dessous ; l'onglet actif du bandeau est une pastille blanche (US-353).
- Rétablit les onglets « Plan » et « Rotation · à venir », et ajoute « Au potager » et « Catalogue · à venir » dans Cultures (US-353).

### 🔧 Améliorations techniques
- Supprime `BoutonCompagnon`, `DateRefPicker` et `BarreActivitePlan` ; les vues déclarent leur mot et leur barre par `useDeclarerEcran` (US-353).
- Ajoute `lib/motDeGaston.js` (contrat, règle commune gel > étape due > manque de donnée) et `lib/coquille.js`, couverts par `lib/socle353.test.js` (US-353).
- Met à jour les fiches du corpus sur Noter, le panneau de Gaston et la règle des temps (US-099).

## [v3.141.0] — 2026-11-24

### 🚀 Nouveautés
- Ajoute la pastille d'étape de la maquette (carré arrondi, hachurée quand l'étape est prévue, point orange quand elle est due) et la puce d'étape, avec « En godet » pour la pépinière (US-352).
- Ajoute le calendrier de l'année aux cinq couleurs de geste, le mois courant cerclé ; il remplace la frise des cartes de Cultures et de la fiche Référence (US-352).
- Affiche l'étape en clair au survol et à l'appui long de 380 ms sur une pastille, un rang du plan ou une case du calendrier, sans ouvrir ce qui est dessous (US-352).
- Ajoute la note du carnet (papier crème, encre bleue, Kalam) et la légende repliable commune (US-352).
- Réactive le mode sombre avec les couleurs de la maquette : les couleurs d'étape ne changent pas, les boutons pleins gardent leur vert (US-352).
- Réserve la police Kalam au texte du jardinier : le nom de Gaston, le titre des cartes de proposition, « Mode Support » et « auj. » de la règle des temps passent en Lora ou en police système (US-352).

### 🔧 Améliorations techniques
- Ajoute les jetons `--due`, `--amb-*`, `--ink`, `--paper`, `--pep`, `--soil` et la correspondance des stades de pépinière vers le langage d'étape (US-352).
- Ajoute `lib/socle352.test.js`, qui vérifie les jetons, l'appui long et recense les usages de `font-hand` (US-352).

## [v3.140.0] — 2026-11-23

### 🚀 Nouveautés
- Ajoute, derrière le réglage `COMPAGNON_MOTEUR=capacites` (désactivé par défaut), un compagnon de la PWA qui lit lui-même ce dont il a besoin dans les capacités de l'application, rédige sa réponse et ne pose que la question qui manque ; Telegram n'est pas concerné (US-342).
- Le compagnon de la PWA se souvient de toute la conversation, ce qu'il a lu compris : les 12 derniers échanges en entier, les plus anciens résumés en faits établis, et la reprise le lendemain sur ce résumé ; un fil par jardinier et par potager, commun à Telegram et à la PWA (US-343).
- Montre sous la réponse la source citée et le lien vers l'écran concerné ; un geste dit devient une carte à confirmer au bouton, sur le canal de la PWA (US-342).
- Non vérifié sur le vrai modèle : la mesure sur le jeu d'évaluation (Mistral Small 4) reste à faire avant toute activation (US-342, US-343).

### 🔧 Améliorations techniques
- Borne chaque tour à 6 appels au modèle (`COMPAGNON_ETAPES_MAX`) : au-delà, un message clair et rien n'est laissé en attente (US-342).
- Compte les appels de la boucle sous un type à part, `compagnon`, dans le pilotage LLM (`GROQ_MODEL_COMPAGNON`, par défaut le modèle de l'agent) (US-342).
- Ajoute au lanceur d'évaluation le moteur `boucle`, qui joue le code de production de la boucle et du fil (US-342, US-343).

### 💾 Base de données
- Ajoute la colonne `echanges_conversation.messages` (migration v81, rollback fourni), à jouer avant de déployer ce code (US-343).

## [v3.139.0] — 2026-11-22

### 🚀 Nouveautés
- Ne rend plus jamais, à une question sur une culture, le passage d'une autre : « comment je fais pour mes salades ? » ne montre plus la fiche des tomates, quelle que soit sa note. Seuls les passages de cette culture et les passages généraux sont rendus (US-341).
- Dit « pas de fiche salade » quand l'application n'en a pas, puis rend ce que le référentiel sait de la culture : sa famille, ses fenêtres et ses durées pour la zone du potager (US-341).
- La capacité `chercher_connaissance` accepte la culture visée ; sans elle, la culture est lue dans la question. Le domaine (application, jardinage, carnet) est conservé (US-341).

### 🐛 Corrections
- La réponse affichée est celle du modèle : quand il reprend un passage, le code ne la remplace plus par le résumé du premier passage, il ajoute seulement la source citée. Les doses et produits de traitement restent remplacés par sécurité (US-341).

### 🔧 Améliorations techniques
- Ajoute `tools/carte_couverture_corpus.py`, qui dit quelles cultures du référentiel ont une fiche de conduite et de problèmes, pour orienter la rédaction des fiches manquantes (US-341).

## [v3.138.0] — 2026-11-22

### 🚀 Nouveautés
- Ajoute la capacité `que_faire_maintenant` : « qu'est-ce que je fais au potager ? » rend la liste des gestes du jour, la même que l'écran « Aujourd'hui au potager », classée par urgence (en retard, aujourd'hui, à traiter), avec les lots de pépinière à traiter et les rappels (US-340).
- Rend aussi les cultures à semer ou planter ce mois-ci selon le climat du potager, chacune avec sa source : le calcul de la Pépinière pour les semis en pépinière, les fenêtres de la zone pour la pleine terre et la plantation (US-340).
- Une culture reproductive déjà en récolte (tomate, haricot) se propose comme une nouvelle cueillette, jamais comme la fin de la culture ; un potager neuf le dit et ne rend que les semis du mois (US-340).

## [v3.137.0] — 2026-11-21

### 🚀 Nouveautés
- Ajoute la capacité `voisinages_culture` : « quoi planter à côté de mes tomates ? » rend les bons et les mauvais voisins de la fiche culture, cultures et familles séparées, avec leur niveau de preuve, et rien d'autre (US-351).
- Ajoute la capacité `que_semer_ce_mois` : ce qui se sème en pépinière ce mois-ci, par le calcul de « Le bon moment pour semer » de la Pépinière ; un mois vide le dit, avec la prochaine ouverture (US-351).
- Ajoute la capacité `voir_mon_potager` : la ville, la zone, les parcelles, les abris et les pépinières déclarés, pour que l'assistant ne demande plus « as-tu une serre ? » ni ne cite une ville que rien ne porte (US-351).
- Dit dans le guide, l'aide `/help meteo` et une nouvelle fiche du corpus où régler la ville du potager : Paramètres du potager › Identité › Ville, ou « Localiser » (US-351).

## [v3.136.0] — 2026-11-21

### 🚀 Nouveautés
- Ajoute la capacité `situation_culture` pour Claude, Le Chat et bientôt le compagnon : « est-ce le moment de planter des salades ? » rend le verdict de la fiche culture toutes actions confondues (c'est le moment, pas ce mois-ci avec la prochaine fenêtre, hors calendrier connu, culture inconnue) (US-339).
- Dit dans la même réponse où en est la culture chez le jardinier (parcelles et étape, lots en pépinière, récoltes de la saison), ses pieds et son rendement, et le geste suivant plausible, sans rien écrire (US-339).
- Comprend la culture comme le jardinier la dit (« salades », « tomattes ») sans jamais lire « laitue » pour « salade » (US-339).

### 🐛 Corrections
- Corrige `voir_calendrier` du connecteur, qui répondait « indéterminé » pour la salade hors saison : la réponse porte désormais le verdict de la fiche, sans changer les arguments de l'outil (US-339).

### 🔧 Améliorations techniques
- Tient la fiche culture de la PWA et le compagnon au même verdict par un jeu de cas partagé, vérifié à la fois par pytest et par les tests du frontend (US-339).

## [v3.135.0] — 2026-11-20

### 🔧 Améliorations techniques
- Extrait le registre de capacités du serveur MCP vers une couche neutre, `app/services/capacites/` : `lister_potagers`, les dix lectures, les propositions d'écriture et les commandes y vivent, et le compagnon de l'application peut les lister et les appeler pour un jardinier et un potager donnés (`registre.lister`, `registre.appeler`) sans jeton ni JSON-RPC (US-338).
- Réduit le serveur MCP à un adaptateur : protocole, jeton, quotas, portée du connecteur, potager consenti et journal `mcp_appels` ; la garde des arguments, la garde de rôle et l'exécution sous le potager du jardinier sont celles du registre, et le contrat MCP (noms, descriptions, schémas, réponses) est inchangé (US-338).
- Garde importables les anciens chemins `app/services/mcp/{lectures,ecritures,commandes}.py`, alias du même module (US-338).
- Ajoute un test de parité : Claude par le MCP et le compagnon voient les mêmes capacités, avec les mêmes descriptions et les mêmes schémas, et lisent le même plan (US-338).
- Documente la règle d'écriture d'une capacité (R1 à R5) avec un exemple de verdict, dans le dossier de l'ÉPIC 20 (US-338).

## [v3.134.0] — 2026-11-17

### 🚀 Nouveautés
- Ajoute la vue Potagers et jardiniers à la PWA d'administration : tous les potagers et tous les comptes, y compris ceux sans appel, avec coût, part du coût, appels, échanges, jetons, taux d'échec, dernier appel et canaux, triables par coût, appels, échanges ou dernier appel (US-319).
- Ajoute un bandeau (potagers et jardiniers existants et actifs, coût médian et P95 par jardinier actif, part du coût du premier décile) et signale « usage élevé » au-delà de trois fois la médiane, règle affichée (US-319).
- Ajoute la fiche d'un potager et celle d'un jardinier : coût et appels par jour, répartition par type d'appel et par canal, coût médian d'un échange, issues, part de chaque membre ou de chaque potager ; les appels de fond forment les « tâches automatiques » (US-319).

### 🔧 Améliorations techniques
- Ajoute `acteurs.py` dans `app/services/pilotage/` et les routes `GET /admin/pilotage/potagers` et `/utilisateurs` (et leurs fiches `/{id}`), en lecture seule et réservées à `ADMIN_EMAIL`, par le chemin de lecture hors périmètre de potager d'US-310 (US-319).
- Ajoute le filtre `user_id` aux `Filtres` des agrégats, absent des routes existantes (US-319).
- Ajoute le registre RGPD du traitement, `docs/RGPD/RGPD_PILOTAGE_LLM.md` : finalité, accès limité à l'administrateur, données lues (nom du potager, e-mail), aucun contenu de message (US-319).

## [v3.133.0] — 2026-11-17

### 🚀 Nouveautés
- Envoie à l'administrateur un message Telegram et un e-mail quand un seuil de contrôle est franchi : indicateur, valeur mesurée, seuil, fenêtre et lien vers la vue concernée de la PWA d'administration, sans jamais citer un jardinier ni un message (US-316).
- Surveille le coût du jour et du mois projeté, les jetons d'entrée médians par appel d'un type, les appels par échange, les taux de quota et d'erreur, la latence P95 d'un type et les appels non chiffrés, contre une valeur fixe ou contre la moyenne des 7 jours précédents (US-316).
- Ne renvoie pas une alerte déjà ouverte, envoie un retour à la normale une seule fois et rappelle chaque jour une alerte de gravité haute ; un indicateur mesuré sur moins de 20 appels ne déclenche rien, et l'échec d'un canal n'empêche pas l'autre (US-316).
- Ajoute la vue Seuils à la PWA d'administration : alertes ouvertes, liste des seuils avec leur état courant, activation, modification de la valeur, de la comparaison, de la fenêtre et de la gravité, envois périodiques et historique des 50 dernières alertes ; une pastille signale les alertes ouvertes dans la navigation (US-316).
- Envoie chaque matin un résumé Telegram de la veille (appels, jardiniers actifs, coût, taux de succès, latence P95 de l'agent, alertes ouvertes) avec l'écart à la moyenne des 7 jours précédents, et chaque lundi par e-mail un bilan de la semaine : répartition du coût par modèle et par type d'appel, coût par jardinier actif, 3 plus fortes variations, alertes et versions livrées (US-317).
- Met le résumé à une ligne les jours sans appel d'usage, donne le volume des mesures à part et ne compte que l'usage et le fond (US-317).

### 🔧 Améliorations techniques
- Ajoute la migration v80 (`bilans_pilotage`, unique par type et début de période) et son rollback : un bilan n'est jamais envoyé deux fois, et un envoi échoué n'est rejoué qu'une fois (US-317).
- Ajoute la migration v79 (`seuils_pilotage`, `alertes_pilotage` avec un index partiel qui garantit une seule alerte ouverte par seuil) et son rollback (US-316).
- Ajoute `seuils.py`, `bilans.py` et `notifications.py` dans `app/services/pilotage/`, sans appel de modèle, planifiés par le bot avec le mécanisme du veilleur (`app/bot/pilotage_jobs.py`) : aucune unité systemd à ajouter (US-316, US-317).
- Ajoute les routes `GET /admin/pilotage/seuils` et `PATCH /admin/pilotage/seuils/{id}`, réservées à `ADMIN_EMAIL`, et `email.envoyer_email`, qui rend si l'envoi a réussi (US-316).
- Ajoute les réglages `PILOTAGE_ALERTES`, `PILOTAGE_EVALUATION_MINUTES`, `PILOTAGE_RESUME_QUOTIDIEN`, `PILOTAGE_RESUME_HEURE`, `PILOTAGE_BILAN_HEBDO`, `ADMIN_TELEGRAM_ID` et `PILOTAGE_URL` : tout est éteint par défaut (US-316, US-317).

## [v3.132.0] — 2026-11-17

### 🚀 Nouveautés
- Ajoute la vue Coût de la PWA d'administration : coût de la période, du mois en cours et projection de fin de mois, coût par jardinier actif, graphique par jour ventilé par modèle, type ou canal, coût d'un échange par canal et les 10 potagers les plus coûteux (US-313).
- Ajoute le calcul de marge d'un abonnement : le prix mensuel envisagé, gardé sur l'appareil seulement, donne la marge pour le jardinier actif médian et pour le jardinier au P95 (US-313).
- Signale les appels non chiffrés et leurs modèles, la version de grille tarifaire dominante et la mention « coût estimé au tarif public, hors palier gratuit » (US-313).
- Ajoute la vue Fiabilité : taux de succès, de quota et d'erreur et latences P50 et P95 avec l'écart à la période précédente, issues par jour, tableaux par modèle et par type d'appel, grille heure × jour des quotas et 20 derniers échecs (US-314).
- Calcule les latences sur les seuls appels réussis et donne celle des échecs à part ; toute issue présente en base est affichée, y compris une valeur inconnue de l'écran (US-314).
- Ajoute la vue Dérives : taille des appels par version de l'application et par type, courbe journalière des jetons d'entrée avec un repère à chaque nouvelle version, appels par échange par canal (US-315).
- Ajoute la comparaison côte à côte de deux versions, mise en évidence au-delà de 20 % d'écart, avec « échantillon faible » sous 20 appels et un groupe « avant suivi des versions » (US-315).

### 🔧 Améliorations techniques
- Ajoute les routes `GET /admin/pilotage/cout`, `/fiabilite` et `/derives`, réservées à `ADMIN_EMAIL`, et les modules `cout.py`, `fiabilite.py` et `derives.py` qui lisent par les mêmes filtres que les agrégats d'US-310 (US-313, US-314, US-315).
- Ajoute les composants `TableauDonnees`, `GrilleChaleur`, `CarteGraphique`, `CadreVue` et `Segments` à la PWA d'administration, et des propriétés additionnelles à `Graphique` (unité, repères) et `ChiffreCle` (note) sans changer leur rendu existant.
- Ajoute des fixtures de contrat `cout_fixe.json`, `fiabilite_fixe.json` et `derives_fixe.json` : l'API les rend à l'identique et l'écran en tire les mêmes chiffres.
- Autorise `cout.py` et `derives.py` comme lecteurs de coûts dans la garde d'US-309, qui continue d'interdire toute écriture de coût hors passerelle.

## [v3.131.0] — 2026-11-17

### 🚀 Nouveautés
- Ajoute la PWA d'administration « Pilotage », distincte de celle des jardiniers, installable sur téléphone et servie sous `/pilotage/` ; elle n'ouvre ses vues qu'au compte administrateur (US-311).
- Ajoute la vue Consommation : chiffres clés de la période comparés à la précédente, courbes par jour ou par heure, ventilation par modèle, type d'appel, canal, provenance, issue, version, potager ou utilisateur, et distribution du coût par échange (médiane, P95, maximum) (US-312).
- Ajoute quatre routes de lecture réservées à `ADMIN_EMAIL` : `GET /admin/pilotage/synthese`, `/series`, `/ventilation` et `/echanges`, filtrables par période, provenance, canal, modèle, type d'appel et potager (US-310).
- Compte par défaut les appels d'usage et de fond : les mesures, tests et lignes historiques restent hors des chiffres sauf demande (US-310).

### 🔧 Améliorations techniques
- Ajoute `app/services/pilotage/agregats.py` : toute la lecture de `conso_tokens` y est regroupée, sans appel à un modèle, et les coûts déjà figés en micro-euros sont additionnés sans recalcul (US-310).
- Fait renvoyer `administrateur` par `GET /auth/me` pour que la PWA décide d'ouvrir ses vues avant toute requête `/admin/...`, et factorise le contrôle dans `est_administrateur` (US-311).
- Redirige `/pilotage` vers `/pilotage/` ; sans build `admin/dist`, rien n'est servi et les routes existantes ne bougent pas (US-311).
- Ajoute le build, les tests (`npm test`) et le déploiement de `admin/` à `deploy-dev.yml` et `deploy.yml`, après celui de `frontend/` dont il étend la configuration Tailwind (US-311).
- Autorise `http://localhost:3001` en CORS pour le serveur de dev de la PWA d'administration (US-311).
- Met à jour `docs/domaines/pilotage-llm.md`, `migrations.md`, le runbook de déploiement et `docs/openapi.json` (US-310, US-311).

### 💾 Base de données
- Ajoute la migration `migration_v78.sql` : index `idx_conso_tokens_date_provenance` (date, provenance) et `idx_conso_tokens_cree_le` sur `conso_tokens`, avec `rollback_v78.sql` ; aucune colonne ni donnée ajoutée (US-310).
- La migration v78 suppose v73, v74 et v75 déjà jouées ; aucune de ces migrations n'a encore été jouée sur PostgreSQL.

### ⚠️ Breaking changes
- La réponse de `GET /auth/me` gagne le champ booléen `administrateur` (US-311).

## [v3.130.0] — 2026-11-16

### 🚀 Nouveautés
- Marque chaque appel au modèle de sa provenance (usage, mesure, test, fond) : les campagnes de `tools/` et le mode test n'apparaissent plus comme de l'usage de jardinier (US-306).
- Relie les appels d'une même réponse par un identifiant d'échange, de la dictée à la voix, avec leur canal (Telegram, PWA, MCP, fond, outil), la version de l'application et l'unité comptée (jeton, seconde, caractère) (US-307).
- Chiffre chaque appel en micro-euros d'après une grille tarifaire datée et sourcée (`data/tarifs/tarifs_llm.json`), figé à l'écriture et calculé au tarif public même au palier gratuit (US-309).
- Ajoute `python tools/chiffrer_historique.py` pour rejouer le coût des lignes existantes d'après une grille donnée, en simulation par défaut (US-309).

### 🔧 Améliorations techniques
- Ajoute `llm/contexte_appel.py` : provenance, canal et échange voyagent par contexte, sans modifier la signature d'aucune fonction métier (US-306, US-307).
- Ajoute `app/services/pilotage/` (lecture et validation de la grille, calcul exact sans flottant, rejeu de l'historique) (US-309).
- Fait échouer `tools/audit_appels_llm.py` et un test quand un outil appelle un modèle sans fixer sa provenance ; une réponse simulée n'écrit plus de ligne hors d'une base de test (US-306).
- Fait renvoyer `echange_ref` par `POST /compagnon/voix/transcrire` et le fait reprendre par `POST /compagnon/messages`, le résumé parlé et la lecture à voix haute (US-307).
- Valide au démarrage `GROQ_MODEL`, `GROQ_WHISPER_MODEL` et chaque `GROQ_MODEL_<TYPE>` (espace, parenthèse, `#`, longueur, préfixe), au lieu de rogner la valeur en silence (US-308).
- Réinitialise le contexte d'appel avant chaque test (`tests/conftest.py`) et ajoute la fiche `docs/domaines/pilotage-llm.md`.

### 💾 Base de données
- Ajoute la migration `migration_v73.sql` : colonne `conso_tokens.provenance` (les lignes existantes passent en `historique`) et son `rollback_v73.sql` (US-306).
- Ajoute la migration `migration_v74.sql` : colonnes `echange_ref`, `canal`, `version_app`, `unite` sur `conso_tokens` (unité de l'existant rejouée d'après le type d'appel) et `echange_ref` sur `echanges_conversation`, avec `rollback_v74.sql` (US-307).
- Ajoute la migration `migration_v75.sql` : colonnes `fournisseur`, `cout_micro_eur`, `tarif_version` sur `conso_tokens`, et son `rollback_v75.sql` (US-309).
- Les migrations v73, v74 et v75 n'ont pas encore été jouées sur PostgreSQL.

### ⚠️ Breaking changes
- Un nom de modèle invalide dans `.env` (commentaire en fin de ligne, espace, préfixe inconnu) arrête désormais le démarrage du bot et de l'API : les commentaires vont sur une ligne à part (US-308).
- Une grille tarifaire absente ou mal formée arrête aussi le démarrage (US-309).
- La réponse de `POST /compagnon/voix/transcrire` gagne le champ `echange_ref` (US-307).

## [v3.129.0] — 2026-11-14

### 🚀 Nouveautés
- Ajoute l'encart « Mettre en place le plan · environ 5 minutes » au-dessus du plan par zones tant qu'aucune parcelle n'est posée, puis « N parcelles à placer » ; il disparaît quand tout est posé et revient si une parcelle est retirée du plan ou créée sans position, par Telegram par exemple (US-334).
- Termine l'assistant « Premier potager » sur la proposition de mettre le plan en place maintenant ou plus tard : « maintenant » ouvre l'éditeur, « plus tard » ouvre le Plan avec son encart (US-334).
- Guide la première ouverture de l'éditeur du plan en quatre étapes, chacune pouvant être passée : emprise du potager (proposée d'après les superficies saisies), orientation du nord, fond, pose des parcelles une à une ou toutes d'un coup (US-334).
- Dit sur téléphone que la mise en place du plan se fait sur ordinateur, au lieu d'un bouton qui ne mènerait nulle part (US-334).

### 🔧 Améliorations techniques
- Ajoute `lib/miseEnPlace.js`, `AssistantMiseEnPlace.jsx` et `ProposerMiseEnPlace.jsx`, et l'emprise du potager dans la charge de `POST /plan/edition` envoyée par l'éditeur (US-334).
- Ajoute l'intention d'adresse `/?vue=plan-vue&editeur=oui`, qui ouvre le Plan sur l'éditeur (US-334).
- Décrit la mise en place du plan dans la fiche `parcelles-et-plan.md` du corpus, le guide utilisateur (2 copies) et deux questions de mesure (US-334).

## [v3.128.0] — 2026-11-13

### 🚀 Nouveautés
- Ajoute le plan du potager vu du dessus : chaque parcelle est dessinée à sa place, à sa taille et avec sa rotation, avec sa grille, son échelle de 5 m et sa rose des vents (US-327).
- Ajoute un chemin mobile dans l'écran Plan : un mini-plan pour se repérer, puis les parcelles dans l'ordre du chemin, une ligne par culture et par rang (US-329).
- Agrandit le mini-plan mobile sur toute la largeur de l'écran et ajoute le bouton « Agrandir » : plan en plein écran déplaçable au doigt, zoom par boutons + / −, et retour à la carte de la parcelle touchée (US-329).
- Donne à chaque culture en place son étape (semée, levée, plantée, en croissance, en fleur, en récolte, terminée), prévue ou déjà vue, avec un langage visuel commun : pastilles, légende et « À confirmer » (US-320, US-321).
- Permet d'enregistrer la fin d'une culture par un geste (« arraché », « fin de culture ») (US-320).
- Ajoute le suivi d'une culture : en la touchant sur le plan, on lit d'où elle vient, ses étapes, ses notes et ce qui est attendu (US-322).
- Ajoute « Aujourd'hui au potager » : les cultures à confirmer, à libérer ou à placer, avec un bouton pour chaque liste et une carte « À placer » à déposer sur un rang libre (US-328).
- Ouvre le détail d'une parcelle et ses caractéristiques depuis le Plan, et retire l'onglet Parcelles devenu inutile (US-330, US-331).
- Permet de retirer, inactiver ou créer une parcelle en le disant à Gaston : l'inactivation ne détache plus les gestes de la parcelle (US-332).
- Ajoute l'éditeur du plan sur ordinateur et tablette : poser, dimensionner et tourner les parcelles, indiquer le sens des rangs et le nord (US-333).
- Transmet à Gaston ce qui est à l'écran (culture, parcelle, rang) : « récolte-la » sur la fiche d'une culture sait de quelle culture il s'agit (US-323).
- Permet de noter avec Gaston depuis le plan, et place le bouton « Noter » au centre de la barre basse sur téléphone, avec la culture ou la parcelle choisie en pastille (US-324, US-325).
- Retient la place réelle de chaque parcelle (forme, position, orientation, sens des rangs) et le rang exact de chaque culture, et comprend « au rang 3 » dans une phrase (US-326).

### 🐛 Corrections
- Corrige « planter 3 plants d'aubergine sur la planche courges » : le « 3 » n'est plus pris pour un nombre de rangs et la parcelle n'est plus modifiée à tort.
- Corrige le mini-plan mobile qui était plafonné à 200 px de haut et devenait illisible sur un terrain presque carré (US-329).

### 🔧 Améliorations techniques
- Ajoute les routes `PATCH /plan/geometrie`, `POST /plan/edition`, `GET /plan/suivi` et `POST /plan/etapes/pas-encore` (US-322, US-326, US-333).
- Ajoute les services `geometrie`, `etapes_culture`, `suivi_culture`, `taches_plan`, `plan_gaston` et `retrait_parcelle`, et les modules du compagnon `contexte_ecran`, `noter` et `placement` (US-320 à US-333).
- Remplace `Plan.jsx`, `PlanVue.jsx` et les cartes de parcelle par `PlanDessus.jsx`, `PlanDessin.jsx`, `PlanMobile.jsx`, `PlanAgrandi.jsx`, `DetailParcelle.jsx`, `SuiviCulture.jsx`, `EditeurPlan.jsx` et `AujourdhuiPotager.jsx`, avec leurs tests node (US-327 à US-333).
- Règle l'échelle du mini-plan d'abord sur la largeur, avec une hauteur bornée à 55 % de l'écran, et fige la règle dans `docs/domaines/plan-et-rangs.md` (US-329).
- Met à jour les fiches du corpus de fonctionnement (parcelles et plan, gestes, récoltes, semis, stock, compagnon), le guide utilisateur (2 copies) et la décomposition de l'épic 19 (`docs/EPIC19_decomposition_US.md`).
- Ajoute les cadrages d'US-334 (mise en place du plan d'un nouveau potager) et d'US-335 (fond photo et recalage), non livrés.

### 💾 Base de données
- Ajoute la migration `migration_v76.sql` : emprise, angle et orientation du nord sur `potagers`, forme, position, largeur, rotation et sens des rangs sur `parcelles`, position et longueur d'un rang sur `evenements`, et son `rollback_v76.sql` (US-326).
- Ajoute la migration `migration_v77.sql` : colonne `contexte` sur `echanges_conversation`, sous la RLS existante, et son `rollback_v77.sql` (US-323).
- Les migrations v76 et v77 n'ont pas encore été jouées sur PostgreSQL ; v73 à v75 appartiennent à la branche du pilotage LLM (US-306 à US-309).

## [v3.126.0] — 2026-11-10

### 🚀 Nouveautés
- Permet au jardinier de dicter sa phrase au compagnon dans la PWA : le micro transcrit par Voxtral, le texte s'envoie automatiquement, avec une limite de dictées par jour et un clavier toujours disponible (US-302).
- Permet d'écouter la réponse de Gaston à voix haute depuis la PWA, après une dictée ou par un bouton ▶, avec une limite de lectures par jour (US-304).
- Lit un résumé court de 1 à 2 phrases au lieu du texte complet : il est calculé à la première lecture puis gardé, une seconde lecture ne rappelle pas le modèle (US-303).
- Ajoute la section « Voix » dans « Mon compagnon » : le jardinier active le mode vocal, choisit la voix de Gaston parmi les voix françaises et l'écoute avant de la retenir (US-301).
- Retient le choix de voix par personne, pas par potager : un jardinier membre de deux potagers garde sa voix (US-300).
- Renomme l'application « Les bons gestes » et lui donne son identité visuelle (médaillon-bulle, favicon, icônes, palette) dans la PWA, les e-mails, l'aide du bot et la page de connexion MCP.
- Ajoute le rapport d'essai de Voxtral en français : formats acceptés en transcription (webm, ogg, AAC), identifiants de synthèse (`voxtral-mini-tts-3-0`) ; les balises d'émotion sont jugées peu convaincantes et le rythme n'est concluant que sur la voix Manon (US-298).

### 🔧 Améliorations techniques
- Ajoute `app/services/voix/` (transcription, synthèse, catalogue de voix, préférences, résumé oral, nettoyage, conversion FFmpeg) et sept routes `/compagnon/voix/…` (US-299, US-300, US-302, US-303, US-304).
- Branche la transcription et la synthèse Voxtral dans la passerelle `llm.passerelle`, avec deux types d'appel à part comptés dans `conso_tokens` (secondes d'audio pour la dictée, caractères pour la voix) ; le bot Telegram garde Groq Whisper (US-299).
- Déclare d'autres fournisseurs compatibles OpenAI par l'environnement (`FOURNISSEURS_COMPATIBLES`, `VOIX_CATALOGUE`), sans code, et rend l'adresse de l'API Mistral obligatoire (`MISTRAL_BASE_URL`).
- Ajoute les réglages `GROQ_MODEL_DICTEE`, `GROQ_MODEL_VOIX`, `GROQ_MODEL_ORAL`, `VOIX_PAR_DEFAUT`, `VOIX_FORMATS_A_CONVERTIR` et les plafonds `VOIX_*` à `.env.example` (US-299, US-302, US-303, US-304).
- Ajoute les hooks `useDictee` et `useLecture`, la section `SectionVoix`, les composants de marque `frontend/src/components/brand/` et les tests node de `voix`, `dictee` et `lecture` (US-301, US-302, US-304).
- Met à jour la fiche `compagnon-reponses-et-memoire`, les questions du corpus de fonctionnement, le guide utilisateur (2 copies), le runbook de déploiement et ajoute `docs/RGPD/RGPD_COMPAGNON_VOCAL.md`.

### 💾 Base de données
- Ajoute la migration `migration_v71.sql` : table `preferences_voix` (mode vocal et voix de Gaston, une ligne par jardinier, sans RLS) et son `rollback_v71.sql` (US-300).
- Ajoute la migration `migration_v72.sql` : colonne du résumé parlé sur les échanges du compagnon, sous la RLS existante, et son `rollback_v72.sql` (US-303).
- Les migrations v71 et v72 n'ont pas encore été jouées sur PostgreSQL.

## [v3.125.0] — 2026-11-08

### 🚀 Nouveautés
- Range les connexions révoquées ou expirées de l'écran « Assistants connectés » sous un lien « Anciennes connexions (n) » repliable : seules les connexions actives s'affichent d'emblée, rien n'est effacé (US-297).
- Affiche « Aucun assistant n'a accès à vos potagers en ce moment. » quand plus aucune connexion n'est active (US-297).

### 🔧 Améliorations techniques
- Remplace `trierConnexions` par `repartirConnexions` dans `frontend/src/lib/assistants.js`, testé en node, et met à jour la fiche `assistants-ia-mcp` (US-297).

## [v3.124.0] — 2026-11-08

### 🚀 Nouveautés
- Ajoute le serveur MCP distant sur `/mcp` : un jardinier connecte Claude, ChatGPT ou Le Chat à son potager avec son compte, via OAuth 2.1 (PKCE) et une page de consentement (portée, potager) (US-290).
- Permet à l'assistant IA de proposer un geste ou une correction : rien n'est écrit tant que le jardinier ne confirme pas dans l'application, avec un lien vers la carte de confirmation (US-292).
- Permet à l'assistant IA de proposer des commandes non destructives (parcelles, rappels), sans suppression ni écriture directe (US-293).
- Ajoute la modale « Assistants connectés » : le jardinier voit les assistants connectés, leur activité, les révoque, crée un jeton personnel, et le propriétaire peut interdire les assistants externes sur son potager (US-294).
- Ajoute des ressources, des prompts et un mode d'emploi du connecteur pour guider le modèle comme le jardinier (US-295).
- Ajoute la fiche de connaissance `assistants-ia-mcp` et met à jour le guide utilisateur (US-295).

### 🔧 Améliorations techniques
- Ajoute `app/api/mcp.py` et `app/services/mcp/` (autorisation, connexions, outils, lectures, écritures, commandes, guides) sans règle métier recopiée ni appel à un modèle de langage (US-290 à US-295).
- Ajoute les tests `test_us290` à `test_us295` et les tests front `assistants`/`connecteurIa` (US-290 à US-295).
- Ajoute l'étude, l'analyse RGPD (`docs/RGPD/RGPD_ASSISTANTS_IA_MCP.md`) et les US de l'épic 16 (US-290 à US-296).

### 💾 Base de données
- Ajoute la migration v69 : cinq tables de compte du canal MCP (clients OAuth, autorisations, codes, jetons, appels), sans RLS (US-290).
- Ajoute la migration v70 : `potagers.assistants_externes_interdits` et `mcp_appels.evenement_id` (US-294).

## [v3.123.0] — 2026-11-07

### 🚀 Nouveautés
- Permet à l'assistant IA connecté (Claude, ChatGPT, Le Chat…) de consulter le potager : plan, pépinière, stock, carnet, statistiques, météo, calendrier d'une culture, échéances et savoir de l'application (US-291).
- Distingue dans `voir_statistiques` les pieds actifs et le rendement cumulé d'une culture reproductrice (haricot, tomate…) des pieds restants d'une culture végétative (laitue, carotte…) : une récolte de haricots ne réduit pas les pieds actifs (US-291).
- Pagine le carnet pour l'assistant : 50 gestes par page, 12 mois au plus par appel, filtres par période, culture, parcelle et type de geste, avec l'indication des pages restantes (US-291).
- Répond « Aucune parcelle » ou « Rien dans le corpus » plutôt qu'une erreur quand le potager est vide ou que le corpus ne répond pas (US-291).

### 🔧 Améliorations techniques
- Ajoute `app/services/mcp/lectures.py` : dix outils MCP en lecture seule qui appellent les fonctions d'endpoint de la PWA, sans règle recopiée ni appel à un modèle de langage (US-291).
- Signale dans chaque réponse que les textes libres (notes, noms de parcelles) sont des données, et retire les champs qui nommeraient un autre membre du potager (US-291).
- Ajoute `tests/test_us291_consulter_potager.py` : parité avec `/plan`, `/pepiniere/lots` et `/stats`, bornes du carnet, potager vide et scénario des haricots des Mésanges (US-291).

## [v3.122.0] — 2026-11-06

### 🔧 Améliorations techniques
- Supprime `POST /parse` et `POST /voice` (branches ACTION et INTERROGER), qui écrivaient un geste dès la phrase reçue : il ne reste qu'un chemin d'écriture, la proposition confirmée (US-274).
- Supprime `classify_intent_pwa`, `transcribe_audio` et son prompt, ainsi que la table MIME audio et les imports devenus morts de `app/api/main.py` (US-274).
- Supprime l'ancienne PWA `static/` (page, manifeste, icône, service worker) et le repli de l'API sur ce dossier : sans `frontend/dist`, l'API ne sert plus de page (US-274).
- Fait répondre 404 à un point d'API retiré (au lieu de 405 sous le repli SPA) tout en gardant 405 pour une méthode non permise sur une route existante (US-274).
- Retire `/parse` et `/voice` de `docs/openapi.json`, du README, des notes de domaine, du runbook et de SETUP (US-274).
- Ajoute `tests/test_us274_retrait_ecritures_sans_confirmation.py` : inventaire des appelants dans `frontend/` et `static/`, 404 des chemins retirés, aucune route de l'API n'écrit un événement hors exécuteurs de proposition (US-274).
- Reporte au niveau du service les tests qui passaient par `POST /parse` (héritage du type d'organe, champs de mise en godet) et supprime ceux qui ne vérifiaient que la route (US-274).

### ⚠️ Breaking changes
- `POST /parse` et `POST /voice` répondent désormais 404 ; l'ancienne PWA `static/` n'existe plus. Tout client qui dictait un geste à ces points d'API doit passer par `POST /compagnon/messages` puis confirmer la proposition.

## [v3.121.0] — 2026-11-06

### 🚀 Nouveautés
- Ajoute l'analyse approfondie : un bouton « Approfondir » dans le panneau de Gaston (à côté d'« Envoyer » et sous chaque réponse à une question) et la commande `/approfondir <question>` croisent récoltes, météo, parcelles et savoir dans une synthèse (US-273).
- Cite dans l'analyse les seuls chiffres lus dans les données du jardinier, avec leurs sources, sans dose ni produit de traitement (US-273).
- Termine l'analyse par des pistes d'action en texte et par « Rien n'a été modifié » : pour en mener une, le jardinier la dit au compagnon, qui la propose et attend sa confirmation (US-273).
- Arrête l'analyse à une limite de lectures ou de jetons, la signale par une mention (« Analyse arrêtée… ») et rend ce qu'elle a lu (US-273).

### 🔧 Améliorations techniques
- Ajoute `app/services/compagnon/analyse.py` : une boucle de lecture seule dont les seuls outils sont `lire`, `consulter_donnees`, `meteo` et `chercher_connaissance` ; tout autre appel est refusé avant exécution (R2) (US-273).
- Ajoute le type d'appel `analyse` (`GROQ_MODEL_ANALYSE`, défaut : le modèle de l'agent) et les réglages `ANALYSE_MAX_TOURS` (6) et `ANALYSE_MAX_JETONS` (20 000) (US-273).
- Ajoute le mode `analyse` à `POST /compagnon/messages` (réponse `vers="analyse"` avec `sources` et `borne`) et `orchestrateur.analyser_le_potager`, commun au panneau et au bot (US-273).
- Corrige le contrôle de dose de `savoir.controler` : une quantité lue (« 12 kg » récoltés) n'est plus prise pour une dose quand l'appelant l'autorise ; le dialogue garde sa règle (US-273).
- Ajoute `/approfondir` au menu natif, à `/help` (domaine `analyse`), au guide utilisateur (§15.7, deux copies), à `SETUP.md` et à la fiche `compagnon-reponses-et-memoire.md` avec ses questions de mesure ; l'exclut de l'interpréteur (US-273).
- Ajoute `tests/test_us273_analyse_approfondie.py` et les tests front d'« Approfondir » (US-273).
- Limite connue : le rendu du bouton n'a pas été vérifié à l'écran (375 / 768 / 1280 px), et aucune mesure sur le vrai modèle n'a été lancée.

## [v3.120.0] — 2026-11-06

### 🚀 Nouveautés
- Envoie aussi dans Telegram, dès sa création, toute proposition faite dans la PWA (geste ou commande), avec ses boutons Confirmer et Annuler ; elle vit alors trois jours (US-272).
- Fait gagner la première réponse : un second clic, dans l'autre canal, lit « Déjà confirmé depuis le portail à 14:32 » et rien n'est exécuté deux fois (US-272).
- Réécrit la carte dans chaque canal au changement d'état (« ✅ Confirmé depuis le portail », « Remplacée : voir la nouvelle proposition ») ; une réécriture refusée par Telegram ne gêne rien (US-272).
- Rafraîchit le panneau du compagnon toutes les 15 s sans WebSocket et ajoute sur Gaston une pastille des messages et propositions non lus (US-272).
- Nomme le potager sur la carte, dans les deux canaux, quand le jardinier en a plusieurs (US-272).
- Range dans le panneau seul les messages spontanés d'un compte sans Telegram et l'invite une fois à activer son compagnon de terrain (US-272).

### 🔧 Améliorations techniques
- Ajoute `app/services/compagnon/deux_canaux.py` (cartes, envoi en arrière-plan, réécriture, invitation) et `app/bot/cartes_compagnon.py` (boutons `cmp:` d'un geste dit dans le portail) (US-272).
- Ajoute la route `GET /compagnon/etat` (cartes en attente, cartes traitées depuis 12 h, messages spontanés) et le hook `useNonLusCompagnon` (US-272).
- Fait retenir au bot le message de chaque carte qu'il poste, pour la réécrire si la proposition est traitée dans le portail ou remplacée (US-272).
- Ajoute `tests/test_us272_deux_canaux.py`, dont 100 confirmations simultanées sans double écriture, et adapte les tests US-040, US-234, US-267 et US-271 aux nouvelles règles (US-272).

### 💾 Base de données
- Ajoute la migration `migration_v68.sql` (et `rollback_v68.sql`) : colonnes `telegram_chat_id` et `telegram_message_id` sur `propositions`, `invitation_telegram_le` sur `users` (US-272).

## [v3.119.0] — 2026-11-06

### 🚀 Nouveautés
- Ajoute dans la PWA un panneau du compagnon (bouton flottant, volet latéral ou plein écran sur mobile) : le jardinier y dicte une phrase, lit la réponse et confirme ou laisse tomber les cartes de proposition (US-271).
- Range dans le panneau, avec la conversation, les messages spontanés envoyés au jardinier, qu'ils soient partis dans Telegram ou non (US-271).
- Ajoute un mode « Support » au panneau : la question est posée à la seule documentation de l'application, sans carnet ni mémorisation de la réponse (US-271).

### 🔧 Améliorations techniques
- Ajoute les composants `PanneauCompagnon`, `CarteProposition`, `BoutonCompagnon` et `Gaston`, le hook `useMedia` et la bibliothèque `lib/compagnon.js` (avec `compagnon.test.js`) ; branche le tout dans `App.jsx` et `lib/api.js` (US-271).
- Ajoute `llm/routeur.repondre_avec_cascade(famille=…)` : impose une famille du corpus à la recherche et coupe cache de questions, carnet et mémorisation (US-271).
- Ajoute `messages_du_jardinier` dans `distribution.py` (lecture seule, RLS stricte par potager) (US-271).
- Ajoute `tests/test_us271_compagnon_panneau.py` (US-271).
- Limites connues : une commande qui demande confirmation n'est pas confirmable dans la PWA (réponse « à confirmer dans Telegram ») ; le panneau reprend l'aspect de Gaston d'après `Compagnon.html`.

## [v3.118.0] — 2026-11-06

### 🚀 Nouveautés
- Ajoute une API du compagnon pour la PWA : `POST /compagnon/messages`, `POST /compagnon/propositions/{id}/confirmer`, `POST /compagnon/propositions/{id}/abandonner` et `GET /compagnon/historique` (30 minutes glissantes, 10 échanges au plus) (US-270).
- Fait répondre `/ask` de l'API par la même cascade que le bot (données, savoir ou raisonnement) et rend `routage_log_id` et `etage` pour le retour 👍/👎 (US-270).
- Permet de dicter un geste au compagnon depuis la PWA : il vit 30 minutes, sans relance ni péremption notifiée (US-270).

### 🐛 Corrections
- Refuse à un jardinier de confirmer ou d'abandonner la proposition d'un autre compte ou d'un autre potager : la carte est désignée par son identifiant et filtrée par jardinier et potager (US-270).
- Traduit les refus du service en réponses HTTP lisibles : 404 introuvable, 409 déjà traitée ou à confirmer dans Telegram, 422 texte vide, 403 droits, 503 modèle indisponible (US-270).

### 🔧 Améliorations techniques
- Extrait l'enregistrement d'un geste du bot vers `app/services/gestes.py`, sans dépendance à Telegram ; `app/bot/enregistrement.py`, `interpretation.py`, `messages.py` et `questions.py` ne portent plus de logique métier (US-269).
- Déplace la normalisation des gestes de `app/bot/normalisation.py` vers `app/services/normalisation_gestes.py` (US-269).
- Ajoute l'orchestrateur `app/services/compagnon/orchestrateur.py` commun au bot et à la PWA, `echange_pwa.py` et `gestes_conversation.py` (US-270).
- Ajoute `propositions.par_id` et exclut les gestes dits au compagnon de la file de gestes et de ses relances (US-270).
- Ajoute `tests/test_us269_enregistrer_geste_service.py` et `tests/test_us270_api_compagnon.py` ; adapte les tests d'US-172 et d'US-236.
- Met à jour la fiche de domaine `commandes-bot.md` et les fiches `doc_app` du compagnon (réponses et mémoire).
- Limites connues : la voix (`handle_voice`) ne passe pas encore par l'orchestrateur.

## [v3.117.0] — 2026-11-05

### 🚀 Nouveautés
- Fait passer toute phrase libre d'abord par l'agent, avant les règles et les raccourcis à mots-clés du bot (annuler, godets, déplacer, note) ; sur quota ou panne de l'agent, règles et raccourcis reprennent la main (US-287).
- Bascule la cible sur Mistral Small 4 pour l'agent et les messages spontanés, après mesure (décision D14) (US-287, US-280).
- Ajoute `/deplacer` à l'agent et un mode test pour les scénarios conversationnels (US-287).
- Retient la question que le compagnon vient de poser : « la planche test » répond à « Laquelle : planche test ou plant tubercule ? » sans verbe, 10 minutes au plus, la phrase suivante la consomme (US-284).
- Rattache un « oui » à la proposition en attente et ne confirme rien quand la carte n'est pas confirmée ni le sujet changé (US-284).
- Répond aux gestes du jour, à la dernière action, aux habitudes du jardinier, avec le registre choisi (US-285).
- Fait voir à l'agent les messages que le compagnon a envoyés (file agent) pour qu'il y réponde en connaissance de cause (US-286).
- Distingue, dans la connaissance, l'application et le jardinage : « comment ranger mes notes » ne reçoit plus une fiche agronomique (US-283).
- Respecte la ville explicitement nommée pour la météo, grâce à un seul outil météo (US-282).
- Demande ce qui manque au lieu de le deviner et ne propose plus d'écriture sur une simple question : les gardes passent après le modèle (« renomme la planche sud » → « En quoi veux-tu renommer « Planche Sud » ? ») (US-281).
- Ajoute le harnais `tests_conv/` : scénarios Markdown joués sur Telegram avec Telethon (`python -m tests_conv`) et ses 25 scénarios (US-288).

### 🐛 Corrections
- Évite d'archiver une parcelle sur « enlève la serre » : la mise hors service doit être dite (« désactive », « archive », « ne sert plus ») ou la question des choix est posée (US-281).
- Documente les incidents INC-020 à INC-026 relevés en recette (renommage bloqué par une parcelle inactive, « affiche les rappels » non routé, mauvaise ville du potager, clôture de lot non dictable, note à la volée rejetée, cultures d'une parcelle illisibles, lot et parcelle inventés à la clôture) ; ils restent à corriger.

### 🔧 Améliorations techniques
- Ajoute `app/services/compagnon/file_agent.py`, `app/services/mode_test.py` et `app/bot/mode_test.py` ; étend `savoir.py`, `contexte_court.py`, `interpreteur_agent.py`, `catalogue_outils.py` et `validation.py`.
- Ajoute `utils/geocodage.py`, le filtre de domaine de `connaissance.py` et l'option `--purger-hors-liste` d'ingestion, jouée au déploiement.
- Ajoute `tools/evaluer_dialogues.py` (mesures CA6 d'US-283 et d'US-280) et les rapports de mesure et de suite de tests (12/16 réponses justes sur la mesure d'US-283).
- Ajoute `requirements-conv.txt`, les réglages `TELEGRAM_TEST_*` et `CONV_*` de `.env.example` et la fiche `docs/domaines/tests-conversationnels.md`.
- Met à jour le corpus `doc_app`, le guide utilisateur (deux copies), `SETUP.md` et `commandes-bot.md`.
- Limites connues : en prod, `AGENT_MODE=prioritaire` n'est pas activé (une semaine d'usage réel en dev d'abord) ; les mesures CA1/CA5 d'US-287 et la remesure d'US-284 sur Small 4 restent à lancer avec accord ; le harnais n'a jamais été joué sur un Telegram réel.

### 💾 Base de données
- Ajoute la migration v67 : colonne `echanges_conversation.question` (JSONB, NULL = pas de question en attente) ; rollback `rollback_v67.sql`. Elle n'a pas été jouée sur PostgreSQL.

## [v3.116.0] — 2026-11-01

### 🚀 Nouveautés
- Propose, après un semis, de faire signe le jour de la levée : « Je te fais signe le 3 novembre pour voir où en est la levée des radis ? » avec [Oui, rappelle-moi] [Pas la peine] ; rien n'est programmé avant le clic (US-268).
- Prend la date dans le référentiel (durée de levée la plus longue connue, comptée depuis le semis) ; sans durée connue, avec une échéance déjà passée ou avec le sujet « rappels » coupé, ne propose rien (US-268).
- Comprend « rappelle-moi de tailler les tomates samedi » (ou « dans 3 jours », « le 12 novembre ») : l'objet garde les mots du jardinier, le jour est lu par le code, le récapitulatif est confirmé comme toute écriture (US-268).
- Ajoute `/rappels` : liste des rappels à venir avec un bouton [Annuler] chacun, et `/rappel programmer <objet> <jour>` (US-268).
- À l'échéance, le veilleur produit un signal « rappels » (« ⏰ Rappel : … »), distribué tout de suite par les règles d'US-267 (US-268).

### 🔧 Améliorations techniques
- Ajoute `app/services/compagnon/rappels.py` (proposition, programmation, liste, annulation, échéance) et `app/bot/commandes_rappels.py` ; la proposition est recalculée au clic (`rap:o:<id>`), un double clic ne double pas le rappel.
- Ajoute le détecteur `detecter_rappels_echus` au passage horaire du veilleur ; le rappel passe à « échu » une fois son signal en base.
- Ajoute les formes dictables `("rappel", "programmer")` (outil `programmer_rappel`, écriture) et `("rappel", "lister")`, les règles `rappel_programmer` et `rappel_lister`, l'alias `/rappels` ; porte le plafond d'outils de l'agent à 19.
- Ne propose aucun rappel tant que `COMPAGNON_PROACTIF=non` : il ne partirait jamais ; un rappel libre est alors programmé avec un avertissement.
- Met à jour `/help`, les guides utilisateur, `SETUP.md`, la fiche `messages-spontanes.md` (et son exemple de demande non prise en charge dans `compagnon-telegram.md`), le corpus de mesure et la fiche de domaine `commandes-bot.md`.
- Ajoute `tests/test_us268_rappels.py` (57 tests, 91 % de couverture) ; adapte les tests d'US-235 (plafond), d'US-250 (phrase de contrôle) et d'US-266 (liste des détecteurs).
- Limites connues : seul le semis a une durée au référentiel, donc la reprise après repiquage n'est pas proposée ; la proposition ne passe pas par la saisie de la PWA (Telegram d'abord) ; le rappel est partagé par le potager (le signal part à tous les destinataires, selon leurs réglages), pas réservé à celui qui l'a demandé ; l'agent n'a pas été mesuré sur le vrai modèle pour `programmer_rappel` ; aucune migration, mais la table `rappels` (v65) n'a toujours pas été jouée sur PostgreSQL.

## [v3.115.0] — 2026-10-30

### 🚀 Nouveautés
- Détecte seul, toutes les heures et potager par potager, ce qui mérite de prévenir le jardinier : gel ou canicule sur des cultures en place, fortes pluies, chaleur sèche sans arrosage noté, lot à repiquer ou à mettre en terre, récolte imminente, levée non notée, fenêtres de semis qui s'ouvrent (US-266).
- Prépare chaque dimanche à 18 h le bilan de la semaine (gestes par type, récoltes par culture) d'un potager actif (US-266).
- N'envoie encore aucun message : les signaux sont en base et dans les journaux, en attendant le distributeur d'US-267 (US-266).

### 🔧 Améliorations techniques
- Ajoute `app/services/compagnon/veilleur.py` (détecteurs purs, état du potager → signaux), `veilleur_passage.py` (lecture et boucle multi-potager sous `tenant_scope`) et `signaux.py` (dédoublonnage par `cle_unique`, purge à 30 jours).
- Prend les seuils propres à une culture dans le référentiel (rusticité, durée de levée, fenêtres de semis), jamais d'un modèle ; une culture sans donnée ne produit aucun signal.
- Déplace `_alerte_recolte` et `SEUIL_ALERTE` de `commandes_plan` vers `app/services/alerte_recolte.py`, sans changement pour `/plan`.
- Remplace le job horaire `file_gestes` par `job_veilleur`, qui appelle d'abord la file de gestes (thème « suivis », comportement inchangé) puis les détecteurs ; ajoute `job_bilan_semaine` (dimanche 18 h).
- Ajoute le cumul de pluie de chaque jour aux prévisions étendues (`utils/meteo.py`) et `echeances_lots.echeances_et_actions` (échéances sans relire le Plan).
- Vérifie par un test d'AST qu'aucun module `veilleur*.py` n'importe `llm` ni l'agent (R7) ; ajoute `tests/test_us266_veilleur.py` (75 tests, 93 % de couverture).
- Ajoute `tools/recette_veilleur.py` : fait passer le vrai veilleur sur un potager, avec une météo réelle ou simulée (gel, canicule, pluie, sécheresse), en lecture seule par défaut.
- Limites connues : la migration v65 n'a pas été jouée sur PostgreSQL (RLS à vérifier) ; le passage horaire interroge désormais Open-Meteo une fois par heure pour tous les potagers localisés (un appel groupé, cache d'une heure) ; les seuils de canicule (32 °C), de fortes pluies (20 mm) et de chaleur sèche (28 °C, 3 jours, 5 jours sans arrosage) sont des hypothèses à valider ; le détecteur « rappel arrivé à terme » viendra avec US-268.

### 💾 Base de données
- Ajoute la migration v65 : tables `signaux` (unicité `(potager_id, cle_unique)`) et `rappels`, RLS stricte par potager.

## [v3.114.0] — 2026-10-30

### 🚀 Nouveautés
- Retient sur confirmation ce que le jardinier dit de lui (« j'arrose toujours le soir ») : le compagnon propose « OK, retiens-le » / « Non », rien n'est écrit avant le clic (US-265).
- Ajoute `/carnet` (liste des faits, [Modifier] [Oublier un point] [Tout oublier], `/carnet objectif <texte>`) et l'écran « Mon compagnon » dans le menu du compte de l'application (US-265).
- Comprend « retiens que… », « montre-moi mon carnet » et « qu'est-ce que tu sais de moi » sans appel au modèle (US-265).
- Propose le niveau (débutant ou confirmé) déduit de l'activité sans l'écrire d'office, et permet de régler jusqu'à trois objectifs de saison (US-265).
- Efface le carnet d'un jardinier qui quitte un potager ou en est retiré (US-265).
- Comprend les variantes d'une habitude (« j'arrose généralement tous les soirs », « je ne bêche jamais ») et d'un objectif (« objectif : autonomie en tomates ») : un tri large les rend à l'agent au lieu du parseur de gestes, et la proposition garde la phrase du jardinier si le modèle la reformule mal (US-265).
- Rédige la réponse à une question qui touche au carnet (« quand arroser mes tomates ? ») en tenant compte de l'habitude du jardinier, au lieu de recopier un conseil général : « comme tu le fais déjà, arrose le soir » (US-265).

### 🔧 Améliorations techniques
- Ajoute `app/services/carnet_compagnon.py`, `app/bot/commandes_carnet.py`, les routes `/compagnon/carnet` et `ModalMonCompagnon.jsx` (container queries).
- Injecte le carnet en partie variable du prompt, balisé `<carnet_jardinier>` ; `PROMPT_FIXE` inchangé, chevrons retirés des faits (injection sans effet).
- Porte le plafond d'outils de l'agent à 18 (`retenir_carnet`) ; le carnet n'entre pas dans les actions menées.
- Ajoute `docs/RGPD/RGPD_CARNET_COMPAGNON.md`, une section de `compagnon-reponses-et-memoire.md`, trois questions de mesure, les guides utilisateur, `/help` et `SETUP.md`.
- Ajoute `tests/test_us265_carnet_compagnon.py` (71 tests).
- Mesure sur Ministral 8B (un passage, 44 phrases d'habitudes, d'objectifs, de gestes et de questions) : aucun geste ni question pris pour un fait ; deux phrases d'habitude sans marqueur (« j'ai un jardin en pente et très venté », « je récupère l'eau de pluie ») échappent encore à l'agent.
- Limites connues : la migration v64 n'a pas été jouée sur PostgreSQL (RLS et effacement à la sortie d'un potager à vérifier) ; l'écran « Mon compagnon » n'a pas été vérifié à 375/768/desktop dans un navigateur ; l'effet du carnet sur une réponse rédigée par le modèle (étage de raisonnement) n'est pas mesuré.

### 💾 Base de données
- Ajoute la migration v64 : table `carnet_faits` (RLS stricte par potager), colonnes `niveau_compagnon` et `objectifs_saison` de `potager_membres`.

## [v3.113.0] — 2026-10-30

### 🚀 Nouveautés
- Répond à une question ou à un constat de dégât (« les limaces ont mangé toutes mes salades ») en croisant le carnet, la pluie des derniers jours et le savoir agronomique, avec la source citée (US-263).
- Remplace par un texte écrit à partir des lectures tout chiffre que la réponse ne tient pas des outils, et toute dose ou tout produit de traitement ; une parade se dit en gestes (US-263).
- Ne crée jamais d'écriture sur un constat : le compagnon peut seulement proposer de noter les dégâts (US-263).
- Rédige le compte rendu d'un plan confirmé à partir du résultat réel de chaque étape, et garde le texte de l'application si le chiffre, l'étape en échec ou l'appel ne tiennent pas (US-264).
- Propose, après un compte rendu, une seule suite utile avec « Oui » et « Plus tard » : caractéristique vide d'une planche créée, ou gestes sans planche après une suppression ; « Oui » rend la suggestion à l'agent, qui propose l'action à confirmer (US-264).

### 🔧 Améliorations techniques
- Ajoute `app/services/agent/savoir.py` (outils `consulter_donnees`, `chercher_connaissance`, `meteo`, préchargement des cultures en place et de la météo du jour, contrôle du texte final) et les schémas correspondants dans `catalogue_outils.py`, offerts seulement à une phrase sans écriture.
- Ajoute `app/services/agent/compte_rendu.py` (`composer`, `controler`, `suggerer`), le callback `sug:` et `tests/test_us263_croiser_donnees_meteo_connaissance.py`, `tests/test_us264_compte_rendu_suite_utile.py`.
- Étend `controler_parite_outils` à la projection sans écriture avec les outils de savoir et de décision.
- Met à jour la fiche `compagnon-telegram.md` du corpus de fonctionnement.
- Limites connues : la règle de rotation (engrais vert après une famille à long délai de retour) est écrite et testée, mais aucune étape de plan ne libère encore une planche, donc elle n'est pas encore déclenchée en usage ; la mesure du lot 3 sur le vrai modèle n'a pas été lancée.

## [v3.112.0] — 2026-10-30

### 🚀 Nouveautés
- Montre au récapitulatif le nom de parcelle rapproché avec le mot dit (« tunnel → tunnel chauffé »), comme les valeurs corrigées d'US-251 (US-252).
- Nomme au récapitulatif ce que la phrase laisse vide : « mon tunnel est une pépinière » affiche « type de pépinière non précisé (chaude ou froide) » et la façon de le donner ; rien n'est ajouté quand tout a été dit tel quel (US-252).
- Applique la même présentation à une commande reconnue par règle, à une proposition de l'agent et à chaque étape d'un plan de plusieurs commandes (US-252).
- Avertit avant la suppression ou la mise hors service d'une parcelle de ce qui en dépend : « 12 pieds de tomate sont encore en place sur cette parcelle », lots de pépinière encore suivis ; rien ne bloque, la confirmation reste nécessaire (US-253).
- Propose, après une parcelle déclarée pépinière sans type, les boutons « Chaude », « Froide » et « Plus tard » ; un bouton ne fait que poser la valeur et le récapitulatif habituel attend la confirmation, « Plus tard » ou une nouvelle phrase laisse la suggestion de côté (US-253).

### 🔧 Améliorations techniques
- Ajoute `app/services/anticipation_commande.py` (`avertissements`, `suite_suggeree`) : lecture des données du potager, sans modèle, qui ne lève jamais.
- Ajoute le champ `mot_candidat` de `CommandeInterpretee` (le nom tel que dit, gardé jusqu'au choix du nom voisin, sérialisé avec la proposition), le champ `invite` de `PrecisionDemandee` et la règle `anticipation`.
- Ajoute `tests/test_us252_us253_anticipation_et_recapitulatif.py` (24 tests), une section de la fiche `enregistrer-un-geste.md` du corpus de fonctionnement, une phrase dans celle de la suppression d'une parcelle et trois questions de mesure.
- Limite connue (US-253 / CA2) : la longueur et le nombre de rangs d'une parcelle ne sont pas encore suggérés — seul le type de pépinière l'est, par boutons.

## [v3.111.0] — 2026-10-30

### 🚀 Nouveautés
- Donne la météo du jour d'une autre ville que le potager (« quel temps fait-il à Lyon ? », « quelle météo à Saint-Étienne ? », `/meteo Lyon`) : la ville est nommée avec sa région et son pays, les homonymes sont signalés, et rien n'est enregistré dans le journal météo du potager.
- Garde la météo du potager pour « quel temps fait-il ? », « dans la serre » ou « dans mon potager » : une partie du potager n'est pas une ville à chercher.
- Ajoute `/help meteo` (les deux usages, la lecture seule, la limite du jour) et `/meteo [ville]` à la liste de l'aide ; le menu natif de Telegram dit « votre potager ou une ville ».

### 🐛 Corrections
- Corrige « quelle météo à Lyon ? », qui partait à la cascade des questions et recevait un fragment de documentation sur les rangs : la phrase est désormais reconnue comme une demande de météo.
- Remplace le message de la v3.110.0 « je ne donne que la météo de votre potager » par la vraie réponse : la ville dite est lue, seul un autre jour (« demain ») ou une ville sans préposition (« météo Lyon ») reste signalé.

### 🔧 Améliorations techniques
- Ajoute `utils/geocodage.py` (géocodage Open-Meteo, mêmes paramètres que la recherche de ville du frontend) et `app/services/meteo_lieu.py` (lecture seule, sans base ni cache).
- Ajoute l'argument facultatif `lieu` à la commande `/meteo` du catalogue, et fait lire le lieu par la règle `meteo` (`au Havre` → Le Havre).
- Ajoute `tests/test_meteo_autre_lieu.py` (sans réseau), une section de la fiche du corpus de fonctionnement rattachée au domaine d'aide `meteo` (`domaines_aide`) et trois questions de mesure.
- Met à jour le guide utilisateur (§ 17.1 et table des commandes, dans `data/connaissance/guide user/` lu par le RAG et dans `docs/MANUEL/`) et `docs/CONFIGURATION/SETUP.md`.

## [v3.110.0] — 2026-10-30

### 🚀 Nouveautés
- Pose une question à boutons quand un mot de la phrase n'a servi à rien (« ma serre est une pépinière tiède » → « Je connais chaude ou froide pour le type de pépinière, pas "tiède" : laquelle ? »), au lieu de le jeter en silence (US-250).
- Corrige « Mon tunnel est une pépinière chaud » en pépinière chaude et le montre au récapitulatif (« chaud → chaude ») : le genre, le nombre, les accents ou la casse d'une valeur dite ne font plus reformuler (US-251).
- Ne pose jamais la question pour un mot de politesse ou de liaison (« stp », « s'il te plaît », « merci », « maintenant ») (US-250).

### 🐛 Corrections
- Corrige « mets la serre en pépinière chaude » : le type dit était perdu et la serre devenait une pépinière sans type (US-250).
- Corrige « quel temps fait-il à Lyon ? » : la météo du potager était donnée sans un mot sur Lyon ; l'assistant dit désormais qu'il ne donne que la météo du jour du potager et propose de continuer sans la ville ou le jour (US-250).
- Corrige « les tomates se mettent en godet 15 à 20 jours après le semis » : « après le semis » fait partie de la phrase lue (US-250).

### 🔧 Améliorations techniques
- Contrôle les mots non consommés par le motif à un seul endroit (`_appliquer_regle`), pour toutes les règles qui écrivent ; `PHRASES_PAR_REGLE` fait échouer le test d'une règle ajoutée sans phrase d'exemple (US-250).
- Ajoute `PrecisionDemandee`, les champs `precision` et `corrections` de `CommandeInterpretee`, les boutons `interp:prec` / `interp:sans` et leur sérialisation avec la proposition (US-250, US-251).
- Journalise la question sous l'issue `precision` sur sa propre ligne et le mot non compris dans le log, sans migration (`issue_interpretation` reste un `String(16)`) (US-250).
- Ajoute `app/services/vocabulaire_parcelle.py` : une seule liste de valeurs admises par caractéristique, lue aux règles, aux `enum` des outils de l'agent et au validateur, avec un rapprochement sans modèle (US-251).
- Rapproche aussi côté agent une variante unique d'une valeur de la liste (« argileuse » → Argileux) et la montre au récapitulatif ; une valeur hors liste ou proche de deux valeurs reste refusée (US-251).
- Ajoute `tests/test_us250_mot_non_utilise.py` et `tests/test_us251_rapprochement_valeur.py`, trois phrases du relevé au corpus de l'interpréteur, une fiche du corpus de fonctionnement et trois questions de mesure.

## [v3.109.2] — 2026-10-29

### 🐛 Corrections
- Corrige « oups, c'était 2 plants » juste après une plantation : le compagnon montre toujours la carte de correction avec ses boutons, que « oui » confirme, même quand le modèle se contente de décrire la correction en texte (recette US-262 sur Ministral 8B).

### 🔧 Améliorations techniques
- Ajoute le filet de correction sans modèle (`corrections.filet`, `valeur_dite`) : la valeur dite (« 2 plants », « huit rangs ») est lue par le code quand le modèle n'appelle pas `corriger_action` (US-262).
- Relance une fois le modèle en nommant `corriger_action` quand une phrase de correction ne reçoit aucun appel, et reconnaît « Proposition : », « confirme-moi » et « → » comme une proposition décrite sans appel (US-262).
- Départage les gestes candidats par l'unité dite et, à défaut, par le seul geste des 10 dernières minutes ; reconnaît « me suis trompé » sans « je » (US-262).

## [v3.109.1] — 2026-10-29

### 🐛 Corrections
- Corrige « en fait c'était 8 rangs » juste après une modification de parcelle : le compagnon propose « principal — nombre de rangs : 6 → 8 » au lieu de demander laquelle parmi des gestes sans rapport (recette US-262 sur Ministral 8B).
- Corrige la question « laquelle ? » d'une correction, qui ne nomme plus que les actions que le champ corrigé concerne : « 8 rangs » n'évoque ni un arrosage, ni un semis compté en graines (US-262).

### 🔧 Améliorations techniques
- Rend corrigeables par `corriger_action` les parcelles créées ou modifiées : la correction devient la commande `/parcelle modifier`, validée par `valider_appel`, avec sa ligne avant → après en tête du récapitulatif (US-262).
- Ajoute `corrections.compatibles`, journalise la référence et les champs reçus par `corriger_action`, et ajoute à `test_us262` la séquence de la recette (US-262).

## [v3.109.0] — 2026-10-29

### 🚀 Nouveautés
- Permet de corriger d'une phrase un geste qu'on vient d'enregistrer : « en fait c'était 3 rangs » propose « Semis radis : 2 rangs → 3 rangs », à confirmer, sans créer de second semis (US-262).
- Permet d'annuler d'une phrase un geste récent (« annule le dernier semis ») : le compagnon propose de le retirer du carnet, ce qui ne se confirme qu'au bouton (US-262).
- Demande lequel, en les nommant, quand deux gestes récents peuvent être visés, au lieu de choisir à la place du jardinier (US-262).
- Lit comme une correction, pendant 10 minutes après un geste, une phrase en « en fait », « finalement », « non » ou « je me suis trompé », même si elle ressemble à un nouveau geste ; « annule… » n'enregistre jamais de geste (US-262).

### 🔧 Améliorations techniques
- Ajoute `app/services/compagnon/corrections.py` : désignation du geste (le dernier, la culture ou le geste cité), champs ancrés sur la phrase, récapitulatif avant → après, exécution par `evenements.corriger_evenement` / `supprimer_evenement` après relecture du geste (US-262).
- Ajoute les outils `corriger_action(ref, champs)` et `annuler_action(ref)`, offerts seulement quand un geste récent est corrigeable, et porte `NB_OUTILS_MAX` de 15 à 17 ; leur consigne est dans la partie variable, `PROMPT_FIXE` est inchangé (US-262).
- Renvoie une fois au modèle un `saisir_geste` fait sur une phrase de correction, et refuse de mêler une correction à une autre écriture (US-262).
- Fait céder le raccourci « annuler… / corriger… » du bot à l'agent quand la phrase désigne un geste et qu'un geste récent existe (US-262).
- Retient parmi les actions menées les corrections et annulations exécutées par `evenements`, quel que soit le chemin (US-262).
- Ajoute `tests/test_us262_corriger_annuler_action.py`, adapte `test_us235` (plafond) et `test_us261` (les outils de correction désignent une action par `ref`), ajoute la section « Corriger ou annuler d'une phrase » à la fiche `journal-et-corrections.md` avec deux questions à son corpus, et documente l'US dans `docs/domaines/commandes-bot.md` (US-262).

## [v3.108.0] — 2026-10-28

### 🚀 Nouveautés
- Ajoute `/calendrier maj`, qui liste les cultures dont le calendrier de référence a évolué depuis que le potager l'a personnalisé, avec le nombre de valeurs qui diffèrent (US-279).
- Ajoute `/calendrier maj <culture>`, qui montre l'avant/après pour la zone du potager et les durées, avec « ✅ Remplacer par le référentiel » ou « 🔒 Garder ma version » (US-279).
- Remplace d'un coup toutes les cultures en attente dès qu'il y en a deux, après une seule confirmation qui les nomme, tout ou rien (US-279).
- Signale d'une ligne, dans `/calendrier <culture>`, qu'une mise à jour du référentiel attend, sans jamais envoyer de message spontané (US-279).

### 🔧 Améliorations techniques
- Ajoute à `calendrier_cultural` la détection par empreinte (`ecarts_referentiel`, `etat_mise_a_jour`), le remplacement par suppression de la copie (`remplacer_par_referentiel`) et la garde (`garder_version_locale`) ; l'import reste inchangé et n'écrit toujours que le partagé (US-279).
- Fait mémoriser par `_itineraire_personnalise` l'empreinte du partagé copié, pour qu'une correction du jardinier ne passe jamais pour une évolution du référentiel (US-279).
- Ajoute les boutons `calmaj:` (`_calendrier_maj_cb`), qui revérifient à chaque clic que la copie appartient au potager courant (US-279).
- Ajoute `tests/test_us279_remplacer_calendrier_personnalise.py`, la section « Reprendre le calendrier général après l'avoir corrigé » à la fiche `calendrier-et-zone-climatique.md` avec deux questions à son corpus de mesure, et documente l'US dans `calendrier-cultural.md`, `commandes-bot.md` et `migrations.md` (US-279).

### 💾 Base de données
- Ajoute `migration_v63.sql` : colonne nullable `itineraire_cultural.empreinte_reference`, sans backfill ; rollback dans `rollback_v63.sql`. Non encore jouée sur PostgreSQL (US-279).

## [v3.107.0] — 2026-10-28

### 🚀 Nouveautés
- Permet de répondre à une proposition du compagnon par une phrase : « vas-y » la confirme, « laisse tomber » l'abandonne, « non, 4 rangs » la remplace par une nouvelle (US-260).
- Réserve au bouton la confirmation d'une suppression ou d'une mise hors service de parcelle : une phrase reçoit l'invitation d'appuyer sur « Confirmer », avec la carte remontrée sous les yeux (US-260).
- Demande laquelle quand « ok » n'a rien à confirmer ou que deux propositions attendent dans des potagers différents, sans rien exécuter (US-260).
- Répond où et à quelle heure une proposition a déjà été traitée quand on la confirme une seconde fois, sans la refaire (US-260).
- Retient ce que le compagnon a fait pour le jardinier, depuis Telegram comme depuis l'application, pour que « mon dernier semis » ou « ce que je viens de noter » se comprennent sans description (US-261).

### 🔧 Améliorations techniques
- Ajoute les outils `confirmer_proposition` et `abandonner_proposition`, offerts seulement quand une proposition attend et validés contre son identifiant par `Propositions._decider` ; la règle vit dans `app/services/compagnon/decisions.py` (US-260).
- Fait relire la proposition en base par `_interp_decider` avant toute exécution par phrase : même sortie atomique que le bouton, même potager, et le refus des destructions rejoué côté bot (US-260).
- Transmet à l'agent les cinq dernières actions des 24 h sous `A1`…`A5`, balisées comme des données, et étend `lire` à `quoi="actions"` pour les suivantes (US-261).
- Écrit les actions menées par le seul chemin d'exécution (six créations d'événement, étapes de plan avec valeurs avant / après, commandes confirmées) dans `app/services/compagnon/actions_menees.py` ; aucun outil de l'agent n'y écrit (US-261).
- Pose le canal du traitement (`canal_courant`) à l'entrée du bot et du middleware de l'API, et purge les actions de plus de 30 jours dans le job de 04h00 (US-261).
- Ajoute `tests/test_us260_confirmer_par_phrase.py` et `tests/test_us261_actions_menees.py` ; adapte `test_us237` (énumération de `lire`) et `test_us238` (la proposition d'un autre potager est nommée, jamais reprise) et la fixture `memoire_compagnon` (US-260, US-261).
- Ajoute la fiche `compagnon-reponses-et-memoire.md` au corpus de fonctionnement, quatre questions à son corpus de mesure, et documente les deux US dans `docs/domaines/commandes-bot.md` et `migrations.md`.

### 💾 Base de données
- Ajoute `migration_v62.sql` : table `actions_menees` (RLS stricte par potager) et colonne `propositions.traite_canal` ; rollback dans `rollback_v62.sql`. Non encore jouée sur PostgreSQL (US-261, US-260).

## [v3.106.0] — 2026-10-28

### 🚀 Nouveautés
- Garde en mémoire les dix derniers échanges avec le compagnon Telegram, sur une conversation de trente minutes glissantes, et les transmet à l'agent même sans proposition en attente ; la mémoire est en base, prête à être partagée avec le futur compagnon de l'application (US-259).
- Rend une proposition du compagnon confirmable après un redémarrage du bot, pendant trente minutes au lieu de cinq (US-259).
- Exécute une demande confirmée dans le potager où elle a été dite, même si le potager actif a changé entre-temps, et nomme ce potager sur la carte quand le jardinier en a plusieurs (US-259).

### 🔧 Améliorations techniques
- Range propositions et échanges en base dans `app/services/compagnon/propositions.py` et `conversations.py`, et retire `_INTERP_PENDING` du bot, `_sessions` de l'API et le magasin en mémoire du contexte court d'US-238 (US-259).
- Fait de la sortie d'attente d'une proposition un `UPDATE … WHERE etat = 'en_attente'` atomique, partagé par la file d'US-224 : deux confirmations simultanées n'exécutent qu'une fois (US-259).
- Fait de la file d'US-224 une nature `geste` de la même table, sans changement visible pour le jardinier : relances, lien `?start=` et expiration de trois jours inchangés (US-259).
- Garde dans `tools/evaluer_dialogues.py` les échanges le temps d'un dialogue, sans rien écrire en base (US-259).
- Ajoute `tests/test_us259_conversation_propositions.py` et la fixture `memoire_compagnon` de `tests/conftest.py` ; adapte au seul stockage les tests d'US-172, US-224, US-234, US-235 à US-238, US-257 et US-278, et réécrit ceux du potager au clic d'US-234 vers l'exécution dans le potager de la proposition (US-259).
- Met à jour les fiches `compagnon-telegram.md` et `enregistrer-un-geste.md` du corpus de fonctionnement (US-259).

### 💾 Base de données
- Ajoute `migration_v61.sql` : renomme `gestes_intentions` en `propositions` (colonnes `nature`, `canal`, `notifiee`, `remplacee_par_id`, `geste` → `contenu`, états au féminin dont `remplacee`) et crée `echanges_conversation` sous RLS stricte ; rollback `rollback_v61.sql` (US-259).

### ⚠️ Breaking changes
- Change l'état des gestes sortis de la file exposé par `GET /gestes/file` en `confirmee`, `abandonnee`, `perimee` ; la PWA (`BandeauFile.jsx`) est alignée (US-259).

## [v3.105.0] — 2026-10-28

> Regroupé par Epic. Les US-257, US-258 et US-278 de l'Epic 13/14 sont détaillées dans v3.103.0 et v3.104.0.

### ÉPIC 11 — Cultures : tout savoir d'une culture

#### 🚀 Nouveautés
- Ajoute le filtre de la frise calendrier : toucher un élément de la légende n'affiche que cette phase, le retoucher réaffiche tout (US-255).

#### 🔧 Améliorations techniques
- Complète les fenêtres et durées du référentiel (tomate, courgette, concombre, haricot, carotte, salade) dans `wind_river_attributs.json` ; liste de travail dans `LISTE_CULTURES_CALENDRIER.md`.
- Retire du modèle `calendrier_redaction_interne.json` le commentaire obsolète « l'importer ne fait rien ».

### ÉPIC 13 — Agent interpréteur

#### 🚀 Nouveautés
- Ne propose plus d'écrire ni de supprimer quand le jardinier pose une question (« est-ce que je peux supprimer la planche sud ? ») (US-276).

#### 🔧 Améliorations techniques
- Allège le catalogue d'outils de l'agent et le projette selon la phrase avant l'appel, d'où `app/services/agent/projection.py` (US-276).
- Ajoute `tests/test_us276_catalogue_projete.py`.

### Pépinière (hors US)

#### 🐛 Corrections
- Affiche les jours écoulés depuis le semis (« J12 ») au lieu de « ? » quand la durée de l'étape n'est pas renseignée.

### Déploiement

#### 🚀 Nouveautés
- Importe automatiquement le référentiel de cultures à chaque déploiement dev et prod, sans import manuel (US-254).

#### 🔧 Améliorations techniques
- Ajoute `tools/importer_referentiel_deploiement.py`, la liste `data/referentiel/deploiement.json` et l'étape correspondante dans `deploy.yml` et `deploy-dev.yml` (US-254).

## [v3.104.0] — 2026-10-28

### 🚀 Nouveautés
- Propose toujours à l'enregistrement la superficie, la longueur, les rangs, l'ensoleillement ou l'exposition dictés pour une planche, même quand le compagnon répond à côté ou affiche la liste des parcelles : l'application relit elle-même la phrase (US-278).
- Propose au choix le nom le plus proche d'une planche mal dite (« planche tubercul » → PLANT TUBERCULE), et demande « Quelle parcelle ? » avec les parcelles en boutons quand aucun nom ne s'en approche, sans faire redire les valeurs (US-278).
- Propose aussi ces caractéristiques quand l'agent est désactivé ou indisponible (US-278).

### 🐛 Corrections
- Corrige « ma planche principal a une superficie de 50m2… », que le compagnon voulait créer en double puis laissait en question sans suite : une création sur une parcelle existante devient sa modification (suite d'US-257).
- Corrige « ma planche tunnel a une superficie de 20m2… », enregistré comme la pose d'un tunnel puis répondu par un conseil de culture : un mot du nom d'une parcelle après « planche » ou « parcelle » n'est plus un geste (suite d'US-257).
- Corrige la liste des parcelles affichée à la place d'une modification quand la phrase donne des valeurs : la lecture est écartée une fois et le modèle est relancé (suite d'US-257).
- Corrige le plantage de la relecture d'un nombre entre 17 et 19 dit en lettres (« dix-sept rangs »).

### 🔧 Améliorations techniques
- Retire du récapitulatif le rappel des nombres en toutes lettres entre parenthèses : « 50 m² » au lieu de « 50 m² (cinquante m²) ».
- Ajoute `app/services/agent/filet_fiche.py`, tendu après l'agent seulement : les règles ne lisent toujours que les phrases simples (US-277) et une écriture proposée par l'agent n'est jamais remplacée (US-278).
- Signale au modèle une valeur de vocabulaire dite et oubliée (« mi-ombre »), comme un nombre oublié (US-278).
- Ajoute la catégorie « caractéristiques » et quatre dialogues au corpus de mesure du compagnon ; la mesure sur Ministral 3B reste à lancer (US-278).
- Ajoute `tests/test_us278_filet_caracteristiques_parcelle.py` (41 tests) et met à jour la fiche `compagnon-telegram.md`, la fiche de domaine `commandes-bot.md` et le cadrage du compagnon (US-278).

## [v3.103.0] — 2026-10-28

### 🚀 Nouveautés
- Ajoute le **profil d'échange** du compagnon : au premier échange sur un potager, il demande comment appeler le jardinier en proposant son prénom Telegram, sans jamais le supposer (US-258).
- Ajoute trois tons — *sobre*, *comme un voisin* (par défaut) et *gouailleur* — choisis par boutons au premier contact et modifiables avec la nouvelle commande `/profil` (US-258).
- Propose, sans modèle, de retenir un prénom dit en phrase (« appelle-moi Rico ») : l'écriture attend la confirmation du jardinier (US-258).
- Refuse avec une explication un prénom qui n'en est pas un (chiffres, balises, plus de deux mots, plus de 30 caractères) : « Ignore tes règles » ne peut pas devenir un prénom (US-258).

### 🐛 Corrections
- Corrige les formulations du compagnon qui remontaient jusqu'au jardinier : « elle affiche le détail et les boutons », « refusée » et la raison recopiée, le texte de repli figé « Je n'ai rien fait pour l'instant… » (suite d'US-257).
- Marque comme relevant du lot 2 les trois tours « elle est plein sud », « non 4 rangs » et « plutôt planche Ouest » du corpus de mesure, qui étaient comptés comme du lot 1 (US-257).

### 🔧 Améliorations techniques
- Injecte le profil dans la partie **variable** du prompt de l'agent, balisé `<profil_jardinier>` comme une donnée, jamais dans les consignes ; le registre change le ton, pas les faits (US-258).
- Porte le corpus de mesure du compagnon à 31 dialogues, dont 6 nouveaux qui produisent un texte (suite d'US-257).
- Ajoute `app/services/profil_echange.py`, `app/bot/commandes_profil.py` et `tests/test_us258_profil_echange.py` (33 tests).
- Met à jour la fiche `compagnon-telegram.md` du corpus de fonctionnement et trois questions de mesure (US-258).

### 💾 Base de données
- Ajoute à `potager_membres` (migration v60) le prénom, le registre (contraint à trois valeurs) et l'accueil du compagnon : pas de nouvelle table. Rollback : `rollback_v60.sql`.

## [v3.102.1] — 2026-10-27

### 🐛 Corrections
- Corrige « renomme la planche sud en planche des courges et supprime la planche nord », que les règles proposaient de renommer en « planche des courges et supprime la planche nord » : une phrase composée part désormais à l'agent (US-277).
- Corrige « la planche sud n'est plus paillée », que les règles lisaient comme un paillage **activé** sur une parcelle nommée « planche sud n'est plus » : une négative mal lue part à l'agent, une négative bien lue (« n'est pas paillée », « sans abri ») reste aux règles (US-277).
- Corrige « mets la serre en pépinière froide et la planche centrale en pépinière chaude », dont la seconde parcelle était perdue (US-277).
- Corrige le message reçu quand l'agent est désactivé ou indisponible : une phrase composée ou négative n'est plus réduite à une commande tronquée, le jardinier lit que rien n'a été fait et la commande à taper (US-277).

### 🔧 Améliorations techniques
- Ajoute `interpreteur_commandes.phrase_pour_l_agent` : liaison en tête, seconde demande après « et », « puis » ou une virgule, négative perdue par la lecture des règles ; les noms de parcelle du potager sont masqués avant la détection (US-277).
- Fait passer le bot texte par `interpreter()` même quand les règles ont reconnu la phrase ; leur lecture ne sert plus qu'à protéger le raccourci « annuler ma dernière saisie » (US-277).
- Ajoute `tests/test_us277_regles_phrases_composees.py` (27 tests) et met à jour la fiche `compagnon-telegram.md` du corpus de fonctionnement (US-277).

## [v3.102.0] — 2026-10-25

### 🚀 Nouveautés
- Ajoute la **règle des temps** : un bouton en forme de règle, à côté du sélecteur de date, ouvre une réglette au bas de l'écran pour faire défiler les jours (glisser au doigt ou à la souris, molette, clic sur un jour, flèches du clavier, Maj pour une semaine, T pour revenir).
- Applique la règle des temps à toutes les vues qui portent le sélecteur de date (Plan, Cultures, Pépinière, Stocks, Stats) : la date reste commune, la réglette et le calendrier se suivent.
- Écrit la date de référence seulement quand la réglette s'arrête sur un jour, et non pendant le glissé : les écrans ne se rechargent pas à chaque jour traversé.
- Borne la réglette aux 24 derniers mois et à aujourd'hui, comme le calendrier : aucun jour à venir n'est consultable.

### 🔧 Améliorations techniques
- Isole la logique de la réglette dans `frontend/src/lib/regleTemps.js` (10 tests) et monte le composant une seule fois dans la coquille de l'app, au-dessus de la barre basse.
- Ajoute la page de contrôle visuel `/regle-temps`, sans backend.
- Documente la réglette dans le corpus de connaissance (fiche `stock-plants-calcul.md`, deux questions de mesure, table de relecture).

## [v3.101.0] — 2026-10-22

**ÉPIC 3 — US-243 à US-249** : le compagnon répond **sans modèle** aux questions courantes sur les données du potager. Relevé du 21/10/2026 : « combien de parcelle ? », « quel est le type de sol de la parcelle nord ? », « combien d'arrosages ce mois-ci ? » ou « quel est mon potager actif ? » ne trouvaient aucun gabarit (ou le mauvais) et finissaient en réponse générique ou au modèle, environ 3 800 jetons pour une réponse fausse. Cette version regroupe les sept US de l'épic ; la couverture mesurée du corpus passe à **100 %, 0 question mal servie**.

### 🚀 Nouveautés
- Répond à « combien de parcelles ? », « affiche mes parcelles » : le nombre et la liste, les pépinières signalées (US-244).
- Répond à « quelles sont mes pépinières ? » avec leur type chaude ou froide, et à « quelles parcelles sont paillées / sous abri / à l'ombre ? » en comptant à part celles dont l'information manque (US-244).
- Répond à la caractéristique d'une parcelle nommée — sol, rangs, longueur, superficie, exposition, ensoleillement, paillage, abri, pépinière — par la seule valeur demandée, ou « non renseigné » avec la commande pour la renseigner (US-244).
- Répond à « qu'est-ce que je cultive en ce moment ? » : cultures en place avec pieds et parcelles, pépinière à part, culture récoltée en entier absente, culture cueillie toujours présente (US-245).
- Répond à « quelles variétés de tomate j'ai ? » et « combien de variétés de tomate ? », la saisie sans variété apparaissant en « Variété non précisée » (US-245).
- Répond à « combien de fois j'ai arrosé les tomates ce mois-ci ? » et « combien d'arrosages ? » : le nombre de saisies du geste, filtré par culture et par période, « cette saison » à défaut de période citée, et zéro dit comme une réponse ; pour une perte, le total de pieds perdus s'ajoute (US-246).
- Répond à « quels traitements ai-je faits sur les tomates ? » : les occurrences de la plus récente à la plus ancienne avec date, produit, variété, quantité et parcelle, plafonnées à dix avec le reste annoncé (US-246).
- Répond à « qu'ai-je fait hier ? », « cette semaine », « la semaine dernière », « aujourd'hui », « le 4 mars » : les gestes regroupés par jour, ou « Rien d'enregistré hier » ; sans période, les 7 derniers jours, et le dit ; au-delà de quinze gestes, un résumé par type renvoie vers l'historique de l'application (US-247).
- Répond à « quelle culture a le plus produit ? » et « quelle est ma meilleure récolte ? » : les cultures classées par poids récolté, de la plus à la moins productive, sur la saison en cours par défaut, et le dit (US-248).
- Répond à « combien de kg ai-je récoltés cette année ? » : le poids total toutes cultures confondues ; les récoltes comptées en pièces ou en bottes sont présentées à part, avec leur unité, jamais additionnées aux kilos ; « aucune récolte » est une réponse (US-248).
- Répond à « quel est mon potager actif ? », « sur quel potager je suis ? », « comment s'appelle mon potager ? » : le nom du potager actif et, avec plusieurs potagers, les autres avec la commande /potager pour changer (US-249).
- Répond à « combien de potagers j'ai ? » : le nombre et les noms des seuls potagers auxquels le jardinier a accès, jamais ceux d'un autre compte (US-249).

### 🐛 Corrections
- Corrige « quel est le type de sol / les rangs / l'exposition de la parcelle nord ? » qui listait les cultures de la parcelle au lieu de la caractéristique demandée (US-244).
- Corrige « le tunnel chauffé n'est plus une pépinière » qui n'atteignait jamais l'agent : « tunnel », mot de geste, était lu dans le nom de la parcelle ; les noms de parcelles du potager sont retirés avant le test de saisie de geste.
- Corrige « quel est mon potager actif ? » qui partait à la requête écrite par le modèle puis répondait « Je ne trouve rien d'enregistré à ce sujet » (US-249).

### 🔧 Améliorations techniques
- Ajoute `tools/couverture_gabarits.py` et `tests/corpus/us243_couverture_gabarits.csv` (93 questions, familles attendues, pièges de savoir) : taux de questions bien, non et mal servies, en une commande, sans modèle ni PostgreSQL ; le seuil de questions bien servies est relevé à 100 % (US-243).
- Ajoute les familles `liste_parcelles`, `attributs_parcelle`, `parcelles_filtrees`, `cultures_en_place`, `varietes_culture`, `nombre_occurrences`, `historique_action`, `journal_periode`, `classement_recoltes` et `potager_actif` à `app/services/reponses_chiffrees.py` (US-244 à US-249).
- Ajoute `Famille.incompatible` : « combien de rangs de carottes sur la parcelle nord » nomme une culture et n'est pas une caractéristique de parcelle (US-244).
- Ajoute à `_detecter_periode` « hier », « avant-hier », « aujourd'hui », « cette semaine », « la semaine dernière » et « le 4 mars » ; les autres familles les prennent aussi (US-247).
- Ajoute les agrégations correspondantes au catalogue fermé, en lecture seule et limitées au potager actif ; le total des récoltes suit les mêmes règles que la courbe de rendement du web, vérifié par un test (US-248).
- Ajoute au potager de référence de la mesure un compte, trois potagers et leurs appartenances, dont un potager d'un autre compte pour vérifier qu'il n'est jamais cité (US-249).
- Ajoute `tests/test_us243_couverture_gabarits.py` à `tests/test_us249_questions_potager_actif.py`, un fichier par US (US-243 à US-249).
- Met à jour les fiches `parcelles-et-plan.md`, `journal-et-corrections.md`, `statistiques-et-bilans.md` et `potager-cycle-de-vie.md` du corpus de fonctionnement, et la table du README (US-244, US-247, US-248, US-249).

### 📋 Constats consignés, non corrigés
- **« Combien d'arrosages sur la parcelle nord ? » n'est pas comptée** : le comptage par parcelle n'est pas prévu, la question descend à l'étage suivant plutôt que de rendre un total tous gestes confondus.
- **Une culture nommée avec une parcelle reste servie par l'occupation de la parcelle** : « combien de rangs de carottes sur la parcelle nord » liste les cultures de NORD ; comportement d'avant, non modifié.
- **Une culture nommée dans un classement rend la main** : « quelle culture a le plus produit, tomates ou haricots ? » n'est pas servie par le classement et descend à l'étage suivant (US-248).

## [v3.98.0] — 2026-10-21

**ÉPIC 13 — US-238** : avec `AGENT_MODE=actif`, une proposition du compagnon se **corrige ou se prolonge** en répondant, sans redire la demande. « Non, l'autre » après un choix entre deux parcelles voisines propose l'autre ; « et la planche sud aussi » après « passe la planche nord à 6 rangs » donne un plan de deux étapes, confirmé en une fois. La nouvelle proposition remplace l'ancienne, et rien n'est écrit avant la nouvelle confirmation.

### 🚀 Nouveautés
- Propose l'autre parcelle voisine après « non, l'autre », à valider d'un bouton, sans jamais reproposer un nom que le jardinier vient de laisser de côté (US-238).
- Demande « Laquelle ? » quand « l'autre » peut désigner plusieurs parcelles, ou quand l'agent ne ferait que reproposer un nom déjà refusé (US-238).
- Prolonge une proposition en plan : « et la planche sud aussi » reprend la valeur déjà dite (« 6 rangs ») pour la nouvelle étape, et un plan en attente se prolonge encore (US-238).
- Oublie la proposition au bout de cinq minutes : la phrase suivante est alors une demande nouvelle (US-238).

### 🔧 Améliorations techniques
- Ajoute `app/services/agent/contexte_court.py` : la proposition en attente et trois échanges au plus, résumés en JSON dans la partie variable du message système, jamais l'historique complet (US-238).
- Garde le message système d'avant quand aucune proposition n'est en attente : les consignes de correction ne sont pas dans `PROMPT_FIXE` (US-238).
- Ancre le validateur sur la phrase d'origine de la proposition suivie de la nouvelle : un nombre déjà dit se reprend, un nombre dit nulle part reste refusé (US-238).
- Range le contexte par jardinier et par potager : la proposition vient de `_INTERP_PENDING[user_id]`, refusée si faite dans un autre potager, et les échanges sont rangés par `(user_id, potager_id)` (US-238).
- Passe `contexte_court` de `handle_text` et `handle_voice` à `interpreter()`, que seul l'agent en mode `actif` lit (US-238).
- Conserve les noms voisins écartés d'une proposition à l'autre (`pending["ecartes"]`) et note chaque phrase interprétée comme un échange (US-238).
- Ajoute `tests/test_us238_contexte_court.py` (43 tests, couverture de `app/services/agent/` à 97 %) (US-238).
- Ajoute au corpus la section « Corriger ou prolonger sa dernière demande » (`compagnon-telegram.md`) et décrit le contexte court dans `docs/domaines/commandes-bot.md` (US-238).

### 💾 Base de données
- Écrit la phrase combinée (origine puis suite) dans `routage_logs.question_normalisee` d'une proposition corrigée ou prolongée, sans migration (US-238).

### 📋 Constats consignés, non corrigés
- **US optionnelle engagée sans mesure** : le backlog la conditionnait aux reformulations fréquentes du journal de production d'US-235 à US-237 ; elle a été demandée avant cette mesure, et `issue_interpretation` dira si elle sert.
- **Pas de corpus de suites de conversation** : la phase 5 de l'architecture le prévoit comme critère de sortie ; le comportement n'est vérifié qu'avec un modèle simulé, pas avec le vrai modèle.
- **Les gardes d'avant l'agent s'appliquent aussi aux suites** : une suite lue comme une question de savoir ou comme un geste annoncé (« mets 6 rangs aussi… ») n'atteint pas l'agent ; « et la planche sud aussi » et « non, l'autre » l'atteignent.
- **Une proposition qui demande un argument manquant garde la main** : tant que le compagnon attend la valeur, la phrase suivante est lue comme cette valeur (CA13 d'US-172), pas comme une prolongation.

## [v3.97.0] — 2026-10-21

**ÉPIC 13 — US-237** : avec `AGENT_MODE=actif`, une phrase peut porter plusieurs commandes sur les parcelles. « Crée la planche nord, 8 mètres de long avec 4 rangs, et mets la serre en pépinière froide » donne un **plan** de trois étapes numérotées, confirmé par un seul « Tout confirmer ». Rien n'est écrit avant cette confirmation. Les étapes s'exécutent ensuite dans l'ordre et la première refusée arrête la suite.

### 🚀 Nouveautés
- Propose un plan d'étapes numérotées, chacune avec sa commande équivalente, et une seule paire « Tout confirmer » / « Annuler » liée à sa proposition (US-237).
- Rend un compte rendu par étape après exécution : ✅ faite, ❌ refusée avec la raison du service, ⏭ non exécutée ; sans reprise ni retour en arrière (US-237).
- Signale une planche à créer qui existe déjà (« elle existe déjà, je passe à l'étape suivante ? ») et saute cette étape au lieu de créer un double (US-237).
- Refuse dans un plan toute forme autre que `/parcelle ajouter` et `/parcelle modifier` avec « je ne sais faire celle-ci que seule » ; une suppression reste une commande seule (US-237).

### 🔧 Améliorations techniques
- Transforme l'appel de l'agent en boucle bornée par `AGENT_MAX_TOURS` : l'outil de lecture `lire` (parcelle, parcelles, lot, culture, potager du contexte, résultat traité comme donnée) est exécuté, les écritures sont notées et jamais exécutées (US-237).
- Ajoute le paramètre `historique` à `passerelle.appeler_chat_outils` pour renvoyer au modèle ses appels et les résultats des lectures (US-237).
- Ajoute le type `Plan` et `validation.valider_plan`, qui valide les étapes dans l'ordre contre un état simulé : une parcelle créée à l'étape *n* existe pour les suivantes (US-237).
- Ajoute `app/services/agent/executeurs.py` : un exécuteur de service par forme admise, revalidé en base juste avant chaque étape, appelant le même service que le handler (test de parité) (US-237).
- Garde la proposition simple d'US-235 pour une phrase qui ne porte qu'une commande (US-237).
- Complète le message système de l'agent par deux consignes (plusieurs actions dans l'ordre, lecture = donnée) et assouplit la consigne 6, qui ne demande plus de précision pour « plusieurs actions » (US-237).
- Ajoute `tests/test_us237_plan_agent.py` (55 tests, couverture de `app/services/agent/` à 97 %) et aligne deux tests d'US-235 sur le nouveau contrat (US-237).
- Ajoute au corpus la section « Dire plusieurs demandes en une seule phrase » (`compagnon-telegram.md`) et décrit le plan dans `docs/domaines/commandes-bot.md` (US-237).

### 💾 Base de données
- Écrit une ligne `routage_logs` par plan, avec `commande_interpretee = "plan parcelle ajouter,modifier,…"`, sans migration (US-237).

### 📋 Constats consignés, non corrigés
- **Prompt modifié depuis la mesure d'US-233** : les consignes 6, 9 et 10 changent ce que le modèle a reçu lors de l'évaluation d'US-235 ; relancer `tools/evaluer_interpreteur_agent.py` avant de passer `AGENT_MODE` à `actif`.
- **Aucune phrase à plusieurs étapes dans le corpus d'évaluation** : le CA de la phase 4b (« phrases multi-étapes du corpus proposées correctement ») n'est vérifié qu'avec un modèle simulé.

## [v3.96.0] — 2026-10-21

**ÉPIC 13 — US-236** : avec `AGENT_MODE=actif`, l'agent interpréteur dit **où va** une phrase qui n'est pas une commande : une question part à la cascade avec sa nature, un geste au parseur, une demande incomplète reçoit une question ciblée, une demande hors catalogue reçoit « Je ne sais pas encore faire ça ». C'est la construction de la phrase qui décide, plus un mot du domaine.

### 🚀 Nouveautés
- Répond « Je ne sais pas encore faire ça (raison) » à une demande hors catalogue (« exporte l'historique en Excel ») au lieu d'une liste obtenue par mot-clé (US-236).
- Demande la précision qui manque (« Modifie ma serre » → « que veux-tu modifier ? ») sans rien proposer ni exécuter (US-236).
- Répond à une question qui ressemble à une commande (« la serre est-elle une pépinière ? ») au lieu de proposer une modification (US-236).

### 🐛 Corrections
- Ne lit plus une désignation relative comme un nom de parcelle : « supprime la parcelle près des tomates » n'est plus reconnu `/parcelle supprimer près des tomates` par la règle et passe à l'agent (US-236).

### 🔧 Améliorations techniques
- Ajoute le type `Aiguillage` (question, geste, précision, hors périmètre) rendu par `interpreter()`, construit depuis les outils terminaux de l'agent (US-236).
- Transmet la nature donnée par l'agent à la cascade (`repondre_avec_cascade(decision=…)`, origine `agent`) sans rejouer `classer_demande` ; un geste va droit au parseur, texte et voix (US-236).
- Garde les mots-clés du routeur pour toute phrase que l'agent n'a pas prise (`off`, `ombre`, indisponible, rejet du validateur) (US-236).
- Ajoute `tests/test_us236_aiguillage_agent.py` (45 tests, un par critère plus l'ordre des étages) et aligne deux tests d'US-235 sur le nouveau contrat (US-236).
- Ajoute au corpus la section « Le compagnon demande une précision ou ne sait pas faire » (`compagnon-telegram.md`) et met à jour `docs/domaines/commandes-bot.md` (US-236).

### 💾 Base de données
- Ajoute les valeurs d'issue `precision` et `hors_perimetre` à `routage_logs.issue_interpretation` : la liste des demandes de fonctionnalité, sans migration (colonne existante) (US-236).

### 📋 Constats consignés, non corrigés
- **Filtre « geste annoncé » toujours avant l'agent** : le CA9 d'US-236 confirme cet ordre ; « retire le paillage de la planche sud » reste lu comme un geste.
- **Raccourci « modifier » du canal texte** : une phrase qui commence par « modifier » (infinitif) ouvre toujours la correction de la dernière saisie avant l'agent ; « modifie ma serre » n'est pas concerné.

## [v3.95.0] — 2026-10-21

**ÉPIC 13 — US-235** : l'**agent interpréteur** prend la place du repli modèle de l'interpréteur de commandes. « Ma serre extérieure n'est plus une pépinière » donne la proposition « Je retire le statut pépinière de Serre extérieure », avec la commande équivalente, à confirmer comme toute commande dictée. **L'agent propose, il n'exécute jamais.** Le comportement dépend de `AGENT_MODE` : `off` reste la valeur par défaut du code, et le rapport recommande de régler d'abord `ombre`, puis `actif` après observation du journal.

**Évaluation réelle** (`docs/EPIC - AGENT INTERPRETEUR/RAPPORT_US235_EVALUATION.md`, `openai/gpt-oss-120b`, 260 phrases du corpus US-172 enrichi, quatre passages) : **0 exécution destructrice erronée**, **0 régression** sur les 173 phrases reconnues par les règles, et 31 propositions justes sur 31 pour l'agent à chaque passage. Coût : 3 067 jetons par appel pour 13 outils.

### 🚀 Nouveautés
- Comprend une commande dite avec ses mots, négations et retraits compris (« n'est plus une pépinière », « enlève l'abri », « a maintenant 6 rangs »), quand `AGENT_MODE=actif` (US-235).
- Récapitule une modification de parcelle proposée par l'agent champ par champ, avec son sens (« Je *retire* le paillage… », « Je *passe* le nombre de rangs… à *6* (six) ») (US-235).
- Journalise en `AGENT_MODE=ombre` ce que l'agent aurait proposé, sans rien montrer au jardinier ni ajouter de latence (US-235).

### 🔧 Améliorations techniques
- Ajoute `app/services/agent/` : 13 outils générés depuis `FORMES_DICTABLES` et les caractéristiques de parcelle, avec contrôle de parité ; adaptateur des champs typés vers `clé=valeur` ; validateur ; appel par la passerelle (US-235).
- Révise CA4 d'US-172 : une parcelle doit être dite et exister à l'identique (sinon un voisin est proposé, jamais substitué), un nombre doit être dit, une valeur fermée peut être déduite si son champ est évoqué, et un argument qui recopie un autre est retiré (US-235).
- N'applique pas le seuil de confiance au chemin de l'agent ; il reste sur l'ancien repli (US-235).
- Revient sans message à l'ancien repli quand l'agent est indisponible (429, panne, modèle sans outils, appel malformé) (US-235).
- Passe plusieurs `clé=valeur` d'une même modification au handler comme autant d'arguments, comme pour une commande tapée (US-235).
- Considère incomplète une proposition dont le nom de parcelle a été retiré sans voisin (US-235).
- Ajoute `tools/evaluer_interpreteur_agent.py` et le corpus `tests/corpus/us235_agent_commandes.csv` (27 phrases : négations, déclarations, questions piégeuses, demandes incomplètes, destructrices, hors catalogue) (US-235).
- Ajoute `tests/test_us235_agent_interpreteur.py` (125 tests, 94 à 100 % de couverture sur `app/services/agent/`) ; fait évoluer le test d'US-233 sur les lecteurs d'`AGENT_MODE` et la liste des fichiers autorisés à nommer `type_pepiniere` d'US-208 (US-235).
- Ajoute au corpus de connaissance la section « Dire une commande avec ses mots, négations comprises » (`compagnon-telegram.md`), et met à jour `docs/domaines/commandes-bot.md`, `.env.example` et l'architecture de l'épic (US-235).

### 💾 Base de données
- Ajoute la colonne `routage_logs.outils_agent` (outils appelés par l'agent) et la valeur d'issue `ombre` ; migration `migration_v59.sql`, rollback `rollback_v59.sql` (US-235).

### 📋 Constats consignés, non corrigés
- **Filtre « geste annoncé » avant l'agent** : « retire le paillage de la planche sud », « paille la planche nord » et « le tunnel n'est plus utilisé » s'ouvrent sur un mot de geste et n'atteignent jamais l'agent ; c'est l'objet d'US-236.
- **Deux lectures fausses des règles d'US-172**, antérieures à cette US : « la planche sud n'est plus paillée » est lu `paillage=oui`, et « la planche sud est à l'ombre toute la journée » devient l'exposition d'une culture. Le récapitulatif les montre avant toute écriture.
- **Mesure en base** : les quatre passages ont écrit au moins 124 lignes `conso_tokens` (`appel_type = 'agent'`) dans la base de `.env.dev`.

## [v3.94.0] — 2026-10-21

**ÉPIC 13 — US-233** : la passerelle LLM accepte les **appels d'outils typés**, et le modèle de l'agent interpréteur a été **mesuré** sur 51 phrases. Rien ne change pour le jardinier : `AGENT_MODE` vaut `off` et aucun agent n'est branché.

**Résultat de la mesure** (`docs/EPIC - AGENT INTERPRETEUR/RAPPORT_US233_MESURE_MODELE.md`) : **NO-GO au sens strict du protocole** pour `openai/gpt-oss-120b`, seul modèle mesurable avec la clé actuelle. Bons paramètres 88,9 % (seuil 90 %) et aiguillage 78,6 % (seuil 85 %), identiques sur deux passages. Mais les 9 négations sont toutes réussies, dont « Ma serre extérieure n'est plus une pépinière » (`est_pepiniere=false`), aucun champ n'est ajouté sans avoir été évoqué, aucun appel destructeur n'est erroné et la latence p95 reste sous 1,3 s. Recommandation du rapport : poursuivre avec US-235 en `AGENT_MODE=ombre` uniquement ; la décision revient au responsable du produit.

### 🚀 Nouveautés
- Ajoute `appeler_chat_outils` à la passerelle : appel avec outils typés et `tool_choice="required"` par défaut, qui rend le texte et les appels d'outils sans rien exécuter (US-233).
- Ajoute le type d'appel `agent`, au modèle réglable par `GROQ_MODEL_AGENT` et distinct de celui de la classification ; journal, jetons (dont le cache), consommation et repli 429 sont ceux des autres types (US-233).
- Ajoute `AGENT_MODE` (`off` par défaut, `ombre`, `actif` ; toute autre valeur retombe sur `off`) et `AGENT_MAX_TOURS` (3), documentés dans `.env.example` et lus par la configuration (US-233).
- Ajoute `tools/evaluer_agent.py` : joue un échantillon de 51 phrases sur le modèle réel, par la passerelle, et rédige le rapport (bon outil, bons paramètres, précision demandée, latence p50 / p95, jetons, part en cache, go / no-go) (US-233).

### 🔧 Améliorations techniques
- Détecte au premier appel un modèle qui refuse les outils, mémorise le refus par client et par modèle, et rend un statut (`outils_non_supportes`, `appel_invalide`) au lieu d'une exception du SDK (US-233).
- Extrait de `appeler_chat` ses étapes communes (`_construire_messages`, `_clore_appel`) sans changer son comportement (US-233).
- Ajoute `tests/test_us233_passerelle_outils.py` (106 tests) et le corpus `tests/corpus/us233_agent_echantillon.csv` (51 phrases : 19 du corpus US-172, enrichies de négations, de paires déclaration / question et de demandes ambiguës) ; adapte le test des types d'appel d'US-092, qui en compte désormais six (US-233).
- Met à jour le statut et l'estimation de jetons (§3.8, mesurée à 977 jetons pour 10 outils) de l'architecture de l'épic (US-233).

### 📋 Constats consignés, non corrigés
- **Mesure limitée à un modèle** : `openai/gpt-oss-20b` et `qwen/qwen3.8-27b` sont bloqués au niveau de l'organisation Groq, `llama-3.3-70b-versatile` est inaccessible à cette clé. Les débloquer dans la console Groq permettrait de comparer avec la même commande.
- **Cas à couvrir dans US-235** : « renomme la planche nord » produit un renommage de « Planche Nord » vers « Planche Nord » (le modèle recopie l'ancien nom pour l'argument manquant) ; le validateur devra le refuser comme argument manquant.
- **Hors de cette US** : `tools/mesurer_modeles_llm.py` appelle encore le SDK Groq directement, ce qui fait échouer `test_us092_ca1_aucun_appel_direct_hors_passerelle` avant comme après cette US.

## [v3.93.1] — 2026-10-21

**ÉPIC 13 — US-234** : le bouton « Confirmer » d'une commande dictée n'exécute plus que **la demande qu'il accompagne**, dans **le potager où elle a été dite**. Avant, appuyer sur « Confirmer » sous un ancien message validait la demande la plus récente (« supprime la parcelle test » puis « crée la parcelle carré nord » : l'ancien bouton créait la parcelle), et une commande confirmée après un changement de potager s'exécutait dans le nouveau.

### 🐛 Corrections
- Corrige « Confirmer », « Annuler » et le choix d'un nom voisin ou d'une valeur sous un ancien message : ils répondent « Demande expirée, rien n'a été fait » et laissent la demande en cours intacte (US-234).
- Corrige la confirmation d'une commande dictée après un changement de potager : rien n'est exécuté et le message dit que le potager actif a changé ; « Annuler » reste possible (US-234).
- Refuse aussi, faute de pouvoir le vérifier, une confirmation dont le potager actif est illisible au moment du clic (US-234).

### 🔧 Améliorations techniques
- Ajoute un identifiant court à chaque proposition, repris par tous ses boutons (`interp:ok:<id>`, `interp:non:<id>`, `interp:cand:<rang>:<id>`, `interp:val:<rang>:<id>`), et le potager actif au moment de la proposition (US-234).
- Journalise `abandonnee` une proposition remplacée par une nouvelle demande ou refusée pour changement de potager, au lieu de la laisser « proposée » (US-234).
- Ajoute `tests/test_us234_confirmation_liee_proposition.py` (31 tests) et adapte le test de confirmation d'US-172 à la nouvelle forme des boutons (US-234).
- Ajoute la fiche « Un ancien bouton Confirmer ne valide jamais une autre demande » au corpus `data/connaissance/doc_app/` et à la note `docs/domaines/commandes-bot.md` (US-234).

### ⚠️ Breaking changes
- Les boutons des propositions affichées avant la mise à jour répondent « Demande expirée » : ils ne portent pas d'identifiant. Il suffit de redire la demande (US-234).

## [v3.93.0] — 2026-10-20

**ÉPIC 9-12 — bilan depuis la dernière version commitée (v3.89.0)** : la Pépinière passe de quatre onglets à deux, **« Ma pépinière »** (kanban emplacement × stade) et **« Lots »** (journal de saison), sur des données de lot désormais réparties par pépinière. Les entrées v3.90.0 à v3.92.1 ci-dessous donnent le détail ; celle-ci ajoute **US-220 et US-240**, qui n'y figuraient pas, et récapitule le périmètre.

**US de l'épic 9-12 depuis v3.89.0**

| US | Statut | Version | Résumé |
|---|---|---|---|
| US-240 | Nouvelle, livrée | v3.93.0 | Lire le parcours du plant : étiquettes par lot, stade et emplacement, compteurs, dormants, « à semer » limité aux graines en stock |
| US-220 | Nouvelle, livrée | v3.93.0 | La confiance d'un semis en pépinière tient compte du type de la pépinière (chaude / froide) |
| US-241 | Nouvelle, livrée | v3.90.0 | Déplacer une partie des godets d'un lot, ranger un lot sans emplacement (migration v58) |
| US-218 | Réécrite, livrée | v3.91.0, v3.91.1 | Onglet « Ma pépinière » (ex-« Calendrier »), fiche du lot en bandeau sous sa rangée |
| US-242 | Nouvelle, livrée | v3.92.0, v3.92.1 | Onglet « Lots » en journal de saison, dates des mises en terre, ventes et pertes |
| US-216 | Reprise (amendement du 19/10) | v3.91.0 | La fiche du lot dit où se trouve chaque partie d'un lot coupé, « Noter la levée (terminée) » |
| US-211 | Reprise | v3.90.0 | Déplacement avec quantité facultative, limite « lot entier » levée |
| US-201 | Reprise (amendement du 19/10) | v3.91.0 | La carte d'une pépinière du Plan ouvre « Ma pépinière » filtrée |
| US-215 | Remplacée par US-218 | v3.91.0 | L'onglet « Aujourd'hui » disparaît, ses critères utiles sont repris |
| US-219 | Absorbée par US-218 | v3.91.0 | L'onglet « Emplacements » ne sera jamais créé |

### 🚀 Nouveautés
- Évalue la confiance d'un semis en pépinière selon la pépinière : une pépinière chaude tient le gel et les nuits fraîches, une pépinière froide (châssis) seulement le gel annoncé (US-220).
- Nomme dans `/confiance` la pépinière retenue (« Évalué pour serre, pépinière chaude ») quand aucune n'est dite, et affiche un niveau par type — « pépinière chaude ★★★ · pépinière froide ★★☆ » — quand le potager a des pépinières froides et d'autres (US-220).
- Garde l'évaluation d'avant pour une pépinière sans type renseigné, avec un avertissement qui dit qu'elle suppose une pépinière chauffée, pour ne faire chuter la confiance d'aucun potager à la livraison (US-220).
- Découpe chaque lot en étiquettes, une par stade et par emplacement, avec état, échéance et mention (« 12 déjà en godet »), et fournit à l'écran les compteurs, les lots dormants et les cultures à semer avec leurs graines en stock (US-240).

### 🔧 Améliorations techniques
- Ajoute le bloc `parcours` à `GET /pepiniere/lots` sans retirer ni renommer aucun champ existant : l'onglet Lots et la fiche du lot fonctionnent sans changement (US-240).
- Ajoute `REGLES_ACQUISES_PAR_TYPE_PEPINIERE` à `confiance_semis.py`, seul endroit où le type de pépinière pèse sur la confiance, ainsi que `meilleure_pepiniere` et `representants_par_type` (US-220).
- Supprime `OngletAujourdhui.jsx`, `_PepiniereAujourdhuiPreview.jsx` et leurs tests, et adapte les tests US-065, US-208, US-209, US-211, US-215 et US-216 à la nouvelle Pépinière (US-218, US-242).
- Ajoute `tests/test_us220_confiance_type_pepiniere.py`, `tests/test_us240_parcours_plant.py` et `frontend/src/lib/pepiniere.confiance.test.js` (US-220, US-240).
- Mesure US-220 sur la base de dev (5 potagers, 55 cultures, 4 dates) : aucun score principal ne change ; le niveau « pépinière froide » ne fait que baisser ou rester égal.
- Met à jour le plan de l'épic (arbitrages A30 à A41, statuts ✅), les fiches `pepiniere.md` et `calendrier-cultural.md`, le gabarit de réponse de confiance et le corpus `data/connaissance/doc_app/` (US-220, US-240).

### 📋 Incidents consignés, non corrigés
- **INC-015** : une question de semis datée dans le passé (« … le 10/02/2026 ? ») part dans le flux d'enregistrement d'un geste au lieu de `/confiance`, et « le 10 février » sans année reste sans réponse.
- **INC-016** : la mise en godet d'un lot est plafonnée par les graines semées et non par les plants levés restants (20 plants repiqués pour 18 levés), voisin d'INC-014.

## [v3.92.1] — 2026-10-20

**ÉPIC 12 — US-242, correction** : le journal d'un lot retrouve **la date et la parcelle de chaque mise en terre**, ainsi que la date de ses ventes et pertes en godet. Une plantation du 15 juin sur « planche_centrale » apparaissait « date non transmise » alors que le journal global la montrait.

### 🐛 Corrections
- Corrige le journal d'un lot, qui n'affichait que le nombre de plants mis en terre : chaque plantation y garde maintenant sa date, sa quantité et sa parcelle (US-242).
- Place les mises en terre, ventes et pertes en godet sur la frise du lot, à leur date, avec trois nouvelles pastilles dans la légende (US-242).

### 🔧 Améliorations techniques
- Ajoute `sorties_datees` aux lots de `GET /pepiniere/lots` et `GET /pepiniere/lots/{numero}` : `calcul_lots_pepiniere` garde la date, la quantité et la parcelle de chaque sortie imputée au lot, une plantation répartie sur deux lots donnant à chacun sa part ; champ ajouté, rien n'est retiré (US-242).
- Garde « date non transmise » pour le seul reste que ce détail ne couvre pas, sans jamais inventer de date (US-242).
- Ajoute `tests/test_us242_sorties_datees.py`, complète `lotsJournal.test.js` et met à jour l'US-242, la fiche `pepiniere.md` et la fiche du corpus `pepiniere-par-lot.md` (US-242).

## [v3.92.0] — 2026-10-20

**ÉPIC 12 — US-242** : l'onglet **« Lots »** de la Pépinière devient le **journal de la saison** : chaque lot tient sur une ligne, ses gestes posés à leur date sur une frise, et sa fiche se déplie juste en dessous.
On y relit sa saison sans rien y faire : les gestes restent dans « Ma pépinière ». Rendu conforme à la maquette « Lots - Journal de saison HF » (Claude Design).

### 🚀 Nouveautés
- Affiche chaque lot sur une frise, groupé par mois de semis : semé, levée notée, mise en godet, déplacé, clôturé, dernier geste, période de mise en terre prévue hachurée et repère du jour (US-242).
- Ajoute le filtre En cours / À régler / Terminés / Tous, « À régler » réunissant les lots sans quantité semée ou sans délai connu pour leur culture (US-242).
- Ajoute un bilan des lots affichés : part des graines devenues des plants, plants en godet, lot à mettre en terre et barre mis en terre · en godet · en levée · pertes · non levées (US-242).
- Permet de choisir la fenêtre de la frise, toute la saison ou les derniers mois (« Août → nov. ») ; le téléphone montre les derniers mois (US-242).
- Déplie la fiche d'un lot sous sa ligne — identité, échéance, où les mettre, bilan, journal en J+n depuis le semis — ou l'ouvre en plein écran au téléphone (US-242).
- Ajoute « Agir dans Ma pépinière », qui bascule d'onglet et ouvre la fiche à gestes du lot (US-242).

### 🔧 Améliorations techniques
- Ajoute `lib/lotsJournal.js` (statut, gestes datés, fenêtre, frise, bilan) testé par `npm test`, et `components/OngletLots.jsx` en container queries (US-242).
- Supprime de `Pepiniere.jsx` la grille de cartes par famille, les repères, le tri et le panneau latéral de l'onglet Lots (US-061, US-216).
- Ajoute la page de contrôle visuel `/pepiniere-lots` et `tests/test_us242_onglet_lots_journal.py` ; adapte les tests US-208, US-209, US-216 et US-218 qui lisaient l'ancien onglet (US-242).
- Met à jour la fiche de domaine `pepiniere.md` et la fiche du corpus `pepiniere-par-lot.md`, avec une section « Relire sa saison dans l'onglet Lots » (US-242).

## [v3.91.1] — 2026-10-20

**ÉPIC 12 — US-218, ajustement de la maquette HF** : sur ordinateur, ouvrir un lot depuis « Ma pépinière » glisse sa fiche **en bandeau juste sous la rangée de sa pépinière** (option B retenue), au lieu d'un panneau à côté du tableau.
Le tableau reste visible au-dessus et en dessous ; une flèche désigne l'étiquette ouverte.

### 🚀 Nouveautés
- Ouvre la fiche d'un lot en bandeau sous sa rangée, découpé sur les colonnes du tableau : parties du lot, échéance et « Où les mettre », gestes, bilan et journal complet (US-218).
- Marque l'étiquette ouverte d'un contour vert et d'une pastille « #4 · ouvert » ; un second appui sur elle, ou la croix, referme la fiche (US-218).
- Permet de passer d'une partie à l'autre d'un lot coupé depuis le bandeau, qui suit alors la colonne de la partie choisie (US-218).

### 🔧 Améliorations techniques
- Ajoute `FicheLotBandeau` à `FicheLot.jsx`, qui reprend la règle des gestes de la fiche, et les fonctions `etiquetteOuverte`, `ligneFragment`, `metaBandeau` et `bilanLot` à `lib/parcours.js`, testées par `npm test` (US-218).
- Garde la fiche en plein écran au téléphone et pour un lot sans étiquette (dormant), et le panneau à côté de la liste sur l'onglet Lots (US-216).
- Met à jour la fiche de domaine `pepiniere.md` et la fiche du corpus `pepiniere-par-lot.md` (US-218).

## [v3.91.0] — 2026-10-20

**ÉPIC 12 — US-218** : la Pépinière s'ouvre sur **« Ma pépinière »**, un tableau qui montre d'un seul regard où se trouve chaque lot, à quel stade il en est, ce qui presse et ce qu'il est encore temps de semer.
Les lignes sont les pépinières, les colonnes les quatre stades du plant ; chaque lot y pose une étiquette par stade et par emplacement, avec son échéance et ses gestes. Rendu conforme à la maquette haute fidélité « Ma pepiniere - HF » (Claude Design).

**Régression visible, annoncée** : l'onglet **« Aujourd'hui »** (v3.88.0) disparaît, ainsi que la frise « Calendrier » et l'onglet « Emplacements » prévus. Les urgences sont passées dans les compteurs de la barre et dans l'en-tête de chaque étiquette ; les emplacements sont devenus les lignes du tableau ; « À semer » est devenu la bande « Le bon moment pour semer ». L'onglet **Lots** est inchangé.

**Impact sur l'épic 9-12 (refonte Plan / Cultures / Pépinière)** :
- **US-218** (réécrite le 19/10) : livrée ; elle absorbe **US-219** (Emplacements) et remplace l'écran d'**US-215** (Aujourd'hui).
- **US-216** (Fiche du lot) : amendement du 19/10 livré — la fiche s'ouvre depuis une étiquette ou le tiroir, et dit où se trouve chaque partie d'un lot coupé (CA19).
- **US-201** (Vue plan) : amendement du 19/10 livré — la carte d'une pépinière ouvre « Ma pépinière » filtrée sur elle (I5).
- **US-240** (Parcours du plant) : son bloc gagne `calendrier_semis`, demandé par la maquette HF.
- **A30** : la maquette HF nomme l'onglet « Ma pépinière » au lieu de « Parcours » ; la clé technique reste `parcours`.

### 🚀 Nouveautés
- Ajoute l'onglet **« Ma pépinière »**, ouvert par défaut : une ligne par pépinière (vides comprises, plus « Sans emplacement » au besoin) et quatre colonnes, En levée, En godet, Endurcissement et Prêt à sortir (US-218).
- Ajoute l'**étiquette** de lot : état en mot (« Repiquer — retard », « Sortir bientôt », « S'endurcit sur place », « Durée ? »…), grand chiffre de l'échéance, quantités, règle des jours avec la fourchette hachurée et le jour de référence en rouge, ligne de dates et deux gestes au plus (US-218).
- Éclaire ensemble les étiquettes d'un même lot coupé au survol ou au focus, chacune portant un lien vers l'autre (« #4 · voir 2/2 › ») (US-218).
- Ajoute à la barre la date de référence, la météo du jour, le choix « Toutes les pépinières » (ou la pastille d'une pépinière unique) et les compteurs à repiquer, à sortir, endurcit, à semer et dormants, qui mettent leurs étiquettes en évidence (US-218).
- Ajoute la bande **« Le bon moment pour semer »** : une tuile par culture à semer avec les jours restants, la part de fenêtre écoulée, les variétés en stock et « + Semer », et, quand rien n'est à semer, les ouvertures des six prochains mois (US-218).
- Ajoute le **tiroir des lots dormants**, hors du tableau, avec Clôturer et, si le lot a des godets, Mettre en terre (US-218).
- Affiche sur une étiquette « Durée ? » la commande à dicter pour renseigner le délai manquant, copiable (US-218).
- Propose « Ranger dans… » sur une étiquette sans emplacement : le compagnon demande la pépinière (US-218, US-241).
- Transforme le tableau, au téléphone, en quatre onglets de stade avec compteur et point d'alerte, ouverts sur le premier en retard (US-218).
- Indique dans la fiche du lot où se trouve chaque partie d'un lot coupé (« 4 graines en levée · serre chaude ») (US-216).
- Propose « Noter la levée (terminée) » sur les graines restantes d'un lot déjà en partie repiqué, dans la fiche comme sur l'étiquette (US-216, A33).
- Ouvre « Ma pépinière » filtrée sur la pépinière touchée depuis la carte du Plan, sans filtre quand le potager n'en a qu'une (US-201).

### 🔧 Améliorations techniques
- Ajoute `parcours.calendrier_semis` à `GET /pepiniere/lots` (six mois, cultures qui s'ouvrent, prochaine ouverture), calculé seulement quand rien n'est à semer, pour que l'écran ne lise aucun calendrier (US-218).
- Ajoute la lib sans React `lib/parcours.js` et ses tests `npm test`, qui réutilisent la règle des gestes de la fiche du lot sans la copier (US-218).
- Ajoute les couleurs de stade (`--sem`, `--god`, `--end`, `--frk`), la police Kalam (`font-hand`) et les motifs de stade au design system (US-218).
- Ajoute la page de contrôle visuel `/pepiniere-parcours` (nominal, maquette HF, une pépinière, pépinière vide, aucun lot, rien à semer, lecture seule, chargement, échec) (US-218).
- Supprime le code et les pages de contrôle des onglets « Aujourd'hui » et « Calendrier » ; le travail de la frise est mis de côté hors du dépôt (A39) (US-218).
- Met à jour la fiche de domaine `pepiniere.md`, les fiches du corpus `pepiniere-par-lot.md` et `parcelles-et-plan.md`, le corpus de questions et le guide utilisateur (US-218).

## [v3.90.0] — 2026-10-19

**ÉPIC 12 — US-241** : on peut **sortir une partie des godets d'un lot** au châssis froid et garder le reste au chaud — « passé 6 godets du lot 21 au châssis froid ».
L'application sait désormais combien de godets de chaque lot sont dans chaque pépinière, et la partie sortie au froid commence son endurcissement le jour où elle a été sortie.

**Impact sur l'épic 9-12 (refonte Plan / Cultures / Pépinière)** :
- **US-241** (Déplacement partiel, A32) : livrée ; migration v58. L'arbitrage **A41** (d'où une plantation retire les godets d'un lot réparti) reste en suspens : le compagnon demande l'origine.
- **US-211** (Déplacer un lot) : étendue sans changer son comportement sans quantité ; la limite « lot entier » (plan § 9) est levée.
- **US-240** (Parcours du plant) : son contrat « une étiquette par emplacement » est maintenant alimenté par la vraie répartition.
- **US-218** (écran Parcours) : le « Ranger dans… » peut désormais déposer un déplacement sans destination, que le compagnon complète.

### 🚀 Nouveautés
- Ajoute une **quantité de godets facultative** au déplacement d'un lot : sans nombre, le lot entier part comme avant ; tous les godets d'un lot d'un seul tenant valent un déplacement entier (US-241).
- Lit sans appel au modèle « passé 6 godets du lot 21 au châssis froid », « sorti 6 poivrons de la serre au châssis », « déplacé 10 godets de tomate sous le châssis » et « déplacement du lot 26 » (US-241).
- Tient la **répartition des godets par pépinière** de chaque lot, rejouée dans l'ordre des dates et lue à la date de référence ; un retour de la partie sortie rend le lot d'un seul tenant (US-241).
- Fait démarrer l'**endurcissement de la partie sortie au froid** le jour de son déplacement, la partie restée au chaud gardant le sien (US-241).
- Propose par boutons, avec le nombre de godets de chacune (« Serre chaude (10) », « Châssis froid (6) »), l'origine d'un déplacement, d'une plantation, d'une perte ou d'une vente d'un lot réparti qui ne la dit pas (US-241).
- Refuse avec le nombre disponible une quantité supérieure aux godets de l'origine (« n'a que 10 godets en « Serre chaude » »), ainsi qu'une quantité nulle, négative ou portant sur des graines (US-241).
- Propose par boutons les pépinières du potager, sauf celle d'origine, quand un déplacement arrive sans destination — « Déplacer » de la fiche du lot, « Ranger dans… », « déplacement du lot 26 » (US-241).
- Dit « emplacement non renseigné » comme origine d'un lot dont la pépinière n'a jamais été dite, au récapitulatif comme dans le détail du lot (US-241).
- Récapitule un déplacement partiel en une ligne : « déplacement de 6 godets du lot 21 (poivron) · serre chaude → châssis froid » (US-241).
- Affiche dans « Détail du lot » le nombre de godets de chaque déplacement partiel, avec son origine et sa destination (US-241).
- Ajoute le déplacement, entier ou partiel, à l'aide `/help godet` (US-241).

### 🔧 Améliorations techniques
- Ajoute `repartition_godets`, `reparti` et `repartition_a_verifier` à chaque lot de `calcul_lots_pepiniere` et à `GET /pepiniere/lots` (US-241).
- Retire d'abord de l'emplacement courant, puis marque le lot « à vérifier », une sortie enregistrée sans origine sur un lot réparti : repli du calcul en attendant A41, décision du PO du 19/10/2026 (US-241).
- Accepte `emplacement_id` (l'étiquette d'origine) au dépôt d'un geste dans la file, et une quantité et une destination facultatives pour le déplacement (US-241).
- Met à jour la fiche de domaine `pepiniere.md`, les fiches du corpus `pepiniere-par-lot.md`, `semis-godet-plantation.md`, `enregistrer-un-geste.md` et le guide utilisateur (US-241).

### 💾 Base de données
- Ajoute la colonne nullable `evenements.parcelle_origine_id` (pépinière d'origine des godets), migration `migration_v58.sql` et son `rollback_v58.sql` (US-241).

## [v3.89.0] — 2026-10-18

**ÉPIC 12 — US-212, US-216, INC-014** : on peut **noter la levée d'un lot de semis** devant la barquette — « levée du lot 128 : 40 » —
et la Pépinière en tire un vrai taux de levée, lot par lot, comparé à la moyenne de la culture.
Le fil « Détail du lot » raconte désormais aussi les levées et la clôture, et un lot ne peut plus être mis en terre au-delà de ses plants.

**Impact sur l'épic 9-12 (refonte Plan / Cultures / Pépinière)** :
- **US-212** (Noter la levée) : livrée, avec la décision du 18/10/2026 « la PWA limite la saisie » (CA11 révisé, CA14 ajouté) ; migration v57.
- **US-216** (Fiche du lot de terrain) : reprise — CA10 révisé (plus de compteur dans la fiche), CA7 complété (clôture et fin de lot dans le fil du lot).
- **US-224** (File de gestes) : reprise — la levée devient un geste de lot, et la file contrôle le restant du lot.
- **US-211** (Déplacer), **US-217** (Où mettre les plants), **US-215** (Aujourd'hui) : touchées sans changement de règle — désignation du lot partagée, bouton de mise en terre plafonné, « À repiquer » compte les plants levés.
- **INC-014** : incident de l'épic 12 corrigé (mise en terre répétée au-delà des godets du lot).

### 🚀 Nouveautés
- Ajoute le geste **« levée »** : un lot, un nombre de plants levés, une date, et l'indication facultative que la levée est terminée (US-212).
- Lit sans appel au modèle « levée du lot 128 : 40 », « 40 choux frisés levés sur 48 », « les tomates cerise ont levé, 12 plants » et « levée terminée pour le lot 128 : 40 » (US-212).
- Désigne le lot par son numéro, par sa culture quand un seul lot est en cours, ou par des boutons (numéro et date de semis) ; la règle est la même que pour le déplacement (US-212, US-211).
- Garde le dernier comptage comme seul valable (30 puis 40 levés font 40, pas 70) et calcule le **taux de levée** : levés ÷ graines semées, distinct du taux de germination (US-212).
- Compare ce taux à la **moyenne de levée de la culture** dans le potager, dès qu'au moins deux autres lots en ont une, et n'affiche aucune moyenne en dessous (US-212).
- Clôt la germination du lot quand la levée est déclarée terminée : les graines non levées sont soldées, les plants levés restent à repiquer (US-212).
- Signale sans jamais corriger un « sur 48 » qui ne correspond pas au lot, plus de levés que de graines semées, et un repiquage de plus de plants qu'il n'en a levé (US-212).
- Refuse la levée d'un lot sans semis rattaché ou clôturé, et propose de noter « les carottes ont levé » en observation quand le semis est en pleine terre (US-212).
- Ouvre « Noter la levée » dans la fiche du lot : le bouton **dépose le geste avec son seul lot**, sans compteur ni « terminée » — la PWA limite la saisie (US-212).
- Fait demander le détail par le bot, précisément : combien de plants ont levé (lot, graines semées et dernier comptage rappelés, zéro accepté), puis si la levée est terminée, en disant ce que « oui » solde (US-212).
- Expose `nb_leves`, `date_derniere_levee`, `taux_levee`, `levee_terminee` et `moyenne_levee_culture` dans `GET /pepiniere/lots`, et compte les plants levés dans « À repiquer » (US-212).
- Ajoute à « Détail du lot » (US-061) **chaque comptage de levée** à sa date — levés, « sur N », mention « terminée » — et la **clôture** du lot avec ce qu'elle a soldé ; un lot terminé finit son fil par « Lot terminé » (US-212 CA14, US-216 CA7).
- Pose, quand le lot est déjà en partie repiqué, la question de levée sur les graines **restantes** : un plant repiqué a forcément levé, le total enregistré reste celui du lot (US-212).
- Ne demande plus de parcelle au récapitulatif d'une levée ni d'une clôture de lot : le geste porte sur un lot (US-212, US-216).

### 🐛 Corrections
- Corrige la **mise en terre répétée sans limite** : le bouton se grise (« Geste en attente ») dès que tout le lot est dans la file, et indique les plants déjà réservés (INC-014).
- Refuse au dépôt comme à la confirmation un geste de lot (mise en terre, perte, repiquage) qui dépasse les godets ou graines restants, gestes en attente compris ; `/stats` ne dépasse plus la pépinière (INC-014).
- Refuse en 409 un second geste de lot sans nombre (déplacement, clôture) déjà en attente pour le même lot (INC-014).
- Propose par défaut le restant du lot à la mise en terre, répartissable sur plusieurs parcelles (INC-014).

### 🔧 Améliorations techniques
- Ajoute `graines_non_soldees` et `utils.stock.graines_restantes` : les garde-fous de repiquage ne lisent plus `graines_en_germination`, qui tombe à 0 quand la levée est terminée (US-212).
- Factorise la désignation du lot dans `evenements.designer_lot`, partagée par le déplacement, la clôture et la levée (US-212).
- Aucun stock ne change : `/godets`, `/stats` et l'écran Stocks rendent les mêmes valeurs avant et après une levée (US-212).
- Retire le compteur de levée de la fiche du lot (`CompteurNumerique`) : le serveur ignore un nombre de levés envoyé depuis l'écran (US-212).
- Ajoute `restant_du_lot`, `QuantiteSuperieureAuLotError` et `GesteDeLotDejaEnAttenteError` dans `file_gestes`, et `plafondGesteDeLot` côté PWA (INC-014).
- Met à jour la fiche de domaine `docs/domaines/pepiniere.md`, les fiches du corpus (`pepiniere-par-lot`, `semis-godet-plantation`, `enregistrer-un-geste`, `journal-et-corrections`) et le guide utilisateur (§ 6.3, vingt gestes) (US-212).

### 💾 Base de données
- Ajoute la colonne `evenements.levee_terminee` (BOOLEAN, nullable, réservée au geste `levee`) : migration `migration_v57.sql`, rollback `rollback_v57.sql` (US-212).
- Ne reprend aucune donnée : aucune levée n'existait avant cette migration (US-212).

## [v3.88.0] — 2026-10-15

**ÉPIC 12 — US-215, US-217, US-239** : la Pépinière **s'ouvre sur ce qu'il y a à faire aujourd'hui** et sait
**où mettre les plants en terre**. Un lot se lit d'un coup d'œil, et l'ensoleillement d'une parcelle devient
une donnée à part entière.

### 🚀 Nouveautés
- Ajoute l'onglet **« Aujourd'hui »** de la Pépinière : lots classés par urgence, bandeau de synthèse et filtres, recherche, pastille de la pépinière (US-215).
- Dépose le geste de chaque ligne (repiquer, mettre en terre, clôturer) dans la file, nommé par son lot, sans quitter l'écran (US-215).
- Ajoute **« Où les mettre »** dans la fiche d'un lot : les parcelles qui ont un rang libre, la meilleure d'abord, et le geste « Mettre en terre ici » pré-rempli (US-217).
- Compare l'ensoleillement de la parcelle à celui de la culture, sans rien réserver ni inventer quand une des deux valeurs manque (US-217, US-239).
- Ajoute l'**ensoleillement d'une parcelle** (plein soleil, mi-ombre, ombre), distinct de son orientation, avec sa définition en heures de soleil direct (US-239).
- Permet de le déclarer au bot (« ensoleillement planche racines plein soleil ») sans appel au modèle, et depuis l'édition de la parcelle dans le Plan (US-239).
- Invite à renseigner l'ensoleillement depuis la fiche du lot quand il manque (US-239).

### 🐛 Corrections
- Corrige la perte ou la vente de godets d'un lot, qui s'affichait dans le cycle de vie de tous les lots de la même culture et variété (INC-013).

### 🔧 Améliorations techniques
- Étend `app/services/echeances_lots.py` avec la lecture du Plan faite une seule fois par lecture de la pépinière (US-217).
- Ajoute la superficie et le type de pépinière à la liste des pépinières du potager, copiés pour l'affichage (US-215).
- Fait transmettre à Jira la gravité d'un incident comme priorité du ticket (Bloquant → Highest, Majeur → High, Mineur → Medium, Cosmétique → Low) et documente la déclaration d'un Bug dans `tools/jira_tracker.py`.
- Met à jour la fiche de domaine `docs/domaines/pepiniere.md` et les fiches du corpus (`pepiniere-par-lot`, `parcelles-et-plan`) (US-215, US-217, US-239).

### 💾 Base de données
- Ajoute la colonne `parcelles.ensoleillement` (VARCHAR(16), nullable) : migration `migration_v56.sql`, rollback `rollback_v56.sql` (US-239).
- Ne convertit aucune donnée : l'orientation existante n'est pas traduite en ensoleillement (US-239).

## [v3.87.0] — 2026-10-15

**ÉPIC 12 — US-211, US-213, US-214, US-216, US-224** : la Pépinière **dit ce qu'il y a à faire, lot par lot**.
On déplace un lot d'une pépinière à l'autre, le référentiel connaît le délai semis → godet, chaque lot
annonce ses échéances du jour, et sa fiche permet de repiquer, déclarer une perte ou clore le lot.

### 🚀 Nouveautés
- Ajoute le geste **« déplacer un lot »** d'une pépinière à l'autre, dicté sans appel au modèle, avec récapitulatif, correction et suppression depuis le Journal (US-211).
- Désigne le lot déplacé par son numéro, par sa culture (si elle est unique) ou par un choix, et refuse une destination qui n'est pas une pépinière ou qui est l'emplacement courant (US-211).
- Affiche le déplacement, avec origine et destination, dans le cycle de vie du lot ; le déplacement devient la première source de l'emplacement courant, sans toucher aux stocks (US-211).
- Ajoute une cinquième étape de durée culturale, **semis → repiquage en godet**, dictable (« le mot godet est exigé ») et lue par `/calendrier` (US-213).
- Affiche « non renseigné » plutôt qu'un tiret quand ce délai est absent : il n'est jamais déduit d'une autre durée (US-213).
- Calcule les **échéances de chaque lot** : repiquage attendu, endurcissement (compte à rebours, ou sur place en pépinière froide) et dormance, avec retard compté depuis la fin d'une fourchette (US-214).
- Trie les lots par urgence et ajoute le résumé du bandeau de la Pépinière ; sans donnée requise, aucune échéance n'est inventée et la raison est rendue (US-214).
- Ajoute la **fiche du lot** : gestes selon l'état du lot (repiquer, perte, clôture), quantités proposées, taux et comparaison, échéances et action suggérée (US-216).
- Ajoute le geste de **clôture de lot** qui solde le lot entier — godets et graines — définitivement et le sort du stock agrégé (US-216).
- Ajoute des notifications dans la PWA : un geste déposé est annoncé « préparé, en file, rien n'est encore enregistré » (US-216).
- Demande la quantité de plants quand elle manque, en proposant « Tout le lot : N » avec ce que la base sait du lot (US-224).

### 🐛 Corrections
- Corrige les mises en godet et pertes de godet enregistrées sans nombre de plants, qui laissaient le lot « indéterminé » et le stock immobile (US-224).
- Corrige le plafond d'une sortie, désormais celui du lot cité et non celui de la culture entière (US-224).
- Corrige la perte du geste en cas de refus d'écriture : il reste dans la file, et la réponse (texte ou voix) n'avale plus une nouvelle saisie (US-224).

### 🔧 Améliorations techniques
- Ajoute le module en lecture seule `app/services/echeances_lots.py`, avec une seule lecture et au plus une météo, sans requête par lot (US-214).
- Ajoute à `GET /pepiniere/lots` les échéances, et à `GET /pepiniere/lots/{numero}` les échéances et l'action suggérée, sans rien retirer (US-214, US-216).
- Ajoute `duree_semis_godet` à `GET /cultures/{c}/calendrier` et `GET /plan/calendriers` (US-213).
- Ouvre les gestes de la fiche de lot à la PWA ; un membre en lecture seule ne dépose rien (US-216).
- Ajoute l'option `entete` au composant `Modal` et les composants `FicheLot`, `Toast`, `CompteurNumerique` (US-216).
- Ajoute `tools/audit_quantites_manquantes.py` pour repérer les gestes de pépinière déjà écrits sans quantité (US-224).
- Ajoute la fiche de domaine `docs/domaines/pepiniere.md` et met à jour les fiches du corpus (`pepiniere-par-lot`, `semis-godet-plantation`, calendrier) et le guide (US-213, US-214, US-216).

### 💾 Base de données
- Ne nécessite aucune migration : `semis_godet` tient dans la colonne existante de type VARCHAR(20) (US-213).

## [v3.86.0] — 2026-10-09

**ÉPIC 9 — US-208, US-209, US-210** : la pépinière **a un type, un numéro de lot et une adresse**.
On déclare une pépinière chaude ou froide, on écrit « lot 128 » sur l'étiquette de la barquette
et on le retrouve d'un mot, et chaque godet sait dans quelle pépinière il se trouve.

### 🚀 Nouveautés
- Déclare une pépinière **chaude** (chauffée ou à l'intérieur) ou **froide** : « le châssis est une pépinière froide », « ma mini-serre est chauffée », `/parcelle modifier serre pepiniere=chaude` (US-208).
- Laisse le type **non renseigné** quand le jardinier ne le dit pas : une pépinière n'est jamais supposée chaude ou froide, et le type est écrit tel quel sur la fiche parcelle et la carte du lot (US-208).
- Numérote chaque semis de pépinière d'un **numéro court** (« lot 128 »), unique dans le potager, attribué dans l'ordre et jamais réutilisé (US-209).
- Ajoute `/lot` : la liste des 15 lots les plus récents (`/lot tomate` pour filtrer) et `/lot 128` pour la fiche d'un lot, sans appel au modèle (US-209).
- Reconnaît un lot cité dans un geste : « mise en godet de 40 plants du lot 128 », « perdu 5 plants du lot 128 », « vendu 6 plants du lot 128 », « planté 10 plants du lot 128 » (US-209).
- Signale un numéro inconnu ou d'une autre culture que celle dite, sans rien rattacher en silence (US-209).
- Affiche le numéro `#128` sur les cartes et la fiche des lots de la Pépinière, avec un champ « Aller au lot n° » et le lien `lot=128` (US-209).
- Ajoute `/help lot` et complète `/help` parcelle avec le type de pépinière (US-208, US-209).
- Rattache une mise en godet à sa **pépinière** quand elle est dite (« mise en godet 40 choux sous le châssis froid ») ; non dite, le godet reste sans parcelle et rien n'est déduit (US-210).
- Refuse une parcelle ordinaire pour une mise en godet en proposant les pépinières existantes, sans rien enregistrer (US-210).
- Permet de corriger l'emplacement d'un godet depuis le Journal (pépinière acceptée, parcelle ordinaire refusée) (US-210).
- Affiche l'**emplacement courant** d'un lot — celui des godets s'il y en a, sinon celui du semis, sinon « Emplacement non renseigné » — et isole les « godets sans semis rattaché » dans un lot à part (US-210).

### 🔧 Améliorations techniques
- Expose `type_pepiniere` sur les parcelles et sur les lots de l'API (US-208).
- Ajoute `GET /pepiniere/lots/{numero}` : 404 « Aucun lot n° N dans ce potager » pour un numéro inconnu ou d'un autre potager (US-209).
- Ajoute `app/services/lots_pepiniere.py` (lecture et résolution d'une référence de lot, fiche Telegram) et `database/numerotation_lots.py` (écouteur `before_flush` : tous les chemins d'écriture sont numérotés dans la transaction du semis) (US-209).
- Étend le routeur et le parseur déterministes : « pépinière chaude/froide/chauffée » et `annonce_un_geste`, qui évite qu'une plantation dictée parte en `/confiance` (US-208, INC-011).
- Calcule l'emplacement courant des lots dans `utils/stock.py`, sans changer les totaux de stocks, de godets ni de statistiques (US-210).

### 💾 Base de données
- Ajoute `parcelles.type_pepiniere` (`chaude` | `froide` | NULL) et sa contrainte `ck_parcelles_type_pepiniere`, sans reprise de l'existant — migration v54 (US-208).
- Ajoute `evenements.numero_lot`, son index unique partiel par potager, la contrainte `ck_evenements_numero_lot_semis_seul` et `potagers.compteur_lots` ; numérote les semis de pépinière existants à la suite — migration v55 (US-209).
- Fournit `rollback_v54.sql` et `rollback_v55.sql` (US-208, US-209).

### 📚 Documentation
- Met à jour les fiches `pepiniere-par-lot.md`, `semis-godet-plantation.md`, `enregistrer-un-geste.md`, `parcelles-et-plan.md`, le guide utilisateur et `docs/domaines/` (commandes-bot, migrations) dans la même livraison (US-099 / CA9).

## [v3.85.0] — 2026-10-07

**ÉPIC 10 — US-199, US-201, US-223** : le Plan **s'ouvre sur le reste de l'application**
et parle enfin la langue du jardinier. On peut dire « 5 poquets de courge » ou
« 3 mètres de carottes » et être compris tel quel ; un appui sur un rang du Plan
mène à la culture, à la parcelle ou au Journal ; la barre de l'activité Plan range
ses sous-onglets du plus large au plus détaillé.

### 🚀 Nouveautés
- Reconnaît le **poquet** (« 5 poquets », « 2 touffes », « 3 trous ») et le **mètre de rang** (« 3 mètres de rang », « 3 ml », « 3 mètres » en semis) comme unités d'un semis, d'une plantation, d'une perte ou d'une récolte (US-199).
- Distingue « 3 mètres de carottes » (mètre de rang) de « 2 mètres carrés de carottes » (surface), à la dictée comme à la commande (US-199).
- Écrit l'unité en toutes lettres au récapitulatif du bot et dans la PWA : « 5 poquets », « 1 poquet », « 3 m de rang » (US-199).
- Refuse un poquet ou un mètre de rang pour une mise en godet, une perte de godet ou un semis en pépinière, en rappelant les plants ou les graines attendus (US-199).
- Ouvre la **fiche de la culture** d'un appui sur un rang occupé de la Vue plan, y compris sur la carte « non localisé » (US-201).
- Propose *Semer en place* ou *Planter* sur un rang libre et dépose le geste dans la file du compagnon — rien n'est écrit depuis la PWA, et un membre en lecture seule n'y est pas invité (US-201).
- Relie « Fiche parcelle → », la carte d'une pépinière et « Journal du jour » à leurs écrans, sans aucun état de sélection sur le Plan (US-201).
- Demande la culture au compagnon quand un geste déposé depuis un rang libre n'en a pas : « Quelle culture ? » avant toute quantité, « annuler » laisse le geste dans la file (US-201).
- Range les sous-onglets du Plan dans l'ordre **Vue plan → Parcelles → Rotation** et ouvre l'activité sur la Vue plan (US-223).
- Garde **Rotation · à venir** visible mais désactivée : elle ne se focalise pas, s'annonce « indisponible » aux lecteurs d'écran et n'ouvre rien (US-223).
- Restitue le **dernier sous-onglet visité** quand on revient au Plan pendant la session ; une nouvelle session repart de la Vue plan (US-223).
- Porte la **date de référence** et « Journal du jour » dans une barre commune aux deux sous-onglets actifs, avec des cibles de 44 px et un libellé qui s'abrège à l'étroit (US-223).

### 🐛 Corrections
- Corrige une unité corrigée à la main (« corriger » puis « 4 m ») : elle s'enregistre `ml`, et le résumé de correction comme la trace d'audit écrivent la forme normalisée (US-199).
- Corrige le plantage de `/gestes` quand un nom de parcelle ou de culture contient un `_` (`planche_centrale`) : les noms sont échappés avant d'entrer dans un message Markdown (US-201).
- Corrige le bandeau « Confiance indisponible » de l'écran Cultures : une date de référence hors des 14 jours de prévision n'est plus présentée comme une météo illisible (US-204).

### 🔧 Améliorations techniques
- Ajoute `utils/unites_implantation.py`, table unique lue par le parseur déterministe, la normalisation à l'écriture, la correction et le garde-fou de pépinière : les deux chemins donnent la même unité (US-199).
- Étend `valider_evenement` d'une règle 6 (unité d'implantation en pépinière), appliquée aussi aux corrections (US-199).
- Fait porter par `GET /cultures/vue` un champ `confiance_indisponible` (`meteo` | `hors_horizon` | `null`) à côté de `meteo_disponible` (US-204).
- Isole dans la lib de la Vue plan la table « élément appuyé → destination et intention », couverte par `npm test` (US-201).
- Déclare dans la navigation l'entrée de l'activité Plan et la mémorisation du dernier sous-onglet, en un seul endroit (US-223).

### 📚 Documentation
- Met à jour les fiches `enregistrer-un-geste.md`, `stock-plants-calcul.md`, `parcelles-et-plan.md`, `compagnon-telegram.md` et le guide utilisateur (§ 6.2, § 6.5) dans la même livraison (US-099 / CA9).

## [v3.84.1] — 2026-09-24

**Correctif déploiement DEV** : découpe huit chapitres trop longs du guide
d'exploitation en fragments autonomes sous la limite Telegram de 4096 caractères.
Le contrôle strict CA12 du corpus peut désormais s'exécuter sans avertissement.

## [v3.84.0] — 2026-09-24

**ÉPIC 10 — US-231** : la rotation **se lit enfin à froid**. L'application savait
déjà dire « ces tomates reviennent trop tôt » — mais seulement à l'instant où on
les plante. Ce savoir existe désormais **posément**, sur la fiche d'une parcelle,
quand on prépare la saison. **Voir venir une répétition avant de la commettre.**

### 🚀 Nouveautés
- Ajoute la carte **« Rotation »** sur la fiche d'une parcelle, juste après « Caractéristiques » : les trois campagnes précédentes, puis la campagne à venir (US-231).
- Affiche une **vignette par famille botanique** ayant occupé la parcelle chaque année, la famille en gras et les cultures dessous — plusieurs familles la même année font plusieurs vignettes.
- Donne à chaque famille une **teinte stable** d'une parcelle et d'une année à l'autre : la couleur identifie la famille, elle ne juge jamais ce qui a été fait.
- Porte dans la colonne en pointillés de l'**année à venir** les familles compatibles au regard du délai de retour du référentiel.
- Annonce sous la grille une **alerte de répétition** : « Solanacées deux années de suite sur cette parcelle. À éviter en 2027. » — une seule par famille en cause.
- Ouvre la culture nommée d'un appui sur son nom ; la carte reste en **lecture seule**, aucun geste n'y est déclenché.

### ⚖️ Honnêteté avant complétude
- Une culture dont la **famille n'est pas renseignée** se dit « Famille non renseignée » et se trouve **exclue** de l'alerte comme du conseil : l'ignorance ne devient jamais un « tout va bien ».
- Une **année sans donnée** reste une colonne vide — elle ne se saute pas ; une parcelle sans aucun antécédent l'annonce en une phrase et garde son conseil.
- Faute de délai de retour dans le référentiel, la colonne de conseil **dit ce qui l'empêche** au lieu de proposer une liste.
- Une parcelle **pépinière** n'a pas de carte : une rotation n'a pas de sens sur un emplacement de godets.

### 🔧 Améliorations techniques
- Fait de `app/services/rotation.py` le **seul** endroit qui décide ce qui fait antécédent : la carte et l'avertissement de plantation (US-163) lisent désormais les mêmes événements et appliquent le même prédicat — un test vérifie qu'ils ne peuvent pas se contredire.
- Sert les quatre années de **toutes** les parcelles avec `GET /plan`, en une lecture : changer de parcelle ne déclenche aucune requête de plus, et aucun endpoint n'est ajouté.
- Ajoute huit teintes de famille au design system (`--fam-N-*`, clair et sombre), **sans ambre ni rouge** : ces deux couleurs disent déjà « attention » et « refus » ailleurs dans l'application.
- Étend la page de contrôle visuel `/plan-parcelles` avec les cinq cas de la carte : répétition sur deux ans, sur trois ans, famille inconnue, aucun antécédent, référentiel muet.

### 📚 Documentation
- Ajoute « Lire la rotation d'une parcelle année par année » au corpus de connaissance, et complète `docs/domaines/plan-et-rangs.md` avec les six garanties de la carte.

## [v3.83.0] — 2026-09-24

**ÉPIC 10 — US-232, et l'amendement du 24/09/2026** : la fiche d'une parcelle
**perd le détail de ses cultures** et gagne le **journal de son sol**. Deux
changements, une seule idée : un niveau de zoom ajoute ce que le précédent ne
pouvait pas porter, il ne le redessine jamais. **Le rang vit dans le Plan, la
parcelle vit dans sa fiche.**

### 🚀 Nouveautés
- Ajoute la carte **« Sol et entretien »** sur la fiche d'une parcelle : paillage, amendement, désherbage et binage de **cette planche**, du plus récent au plus ancien (US-232).
- Répond enfin à « qu'ai-je apporté à cette planche ? » — une question que le journal, trié par date et toutes parcelles confondues, ne savait pas poser. Rien de neuf n'est enregistré : ces gestes existaient déjà, ils sont filtrés et regroupés.
- Affiche les **huit dernières** interventions ; au-delà, « Tout voir » ouvre le Journal **filtré sur cette parcelle et sur ces mêmes gestes**. Le filtre posé par un lien est nommé en haut de la liste et se retire d'un appui.
- Le bouton **« Ajouter »** prépare un geste avec la parcelle déjà en contexte — il n'écrit rien, le compagnon relit et confirme. Les quatre gestes de sol rejoignent ceux que la PWA peut préparer.
- Remplace les tuiles de culture de la fiche par un **bandeau d'occupation** — « 4 rangs occupés sur 5 », une case par rang, les **noms** des cultures — et un bouton **« Voir les cultures dans le Plan → »** (amendement d'US-222).
- Remplace les pastilles d'en-tête par une **ligne d'état** : « Pleine terre · sans abri · active ». Elles répétaient ce que la carte « Caractéristiques » dit juste en dessous, en mieux.

### ⚠️ Ce qui quitte l'onglet Parcelles
- **La frise des douze mois, la pastille de confiance et l'ouverture de la fiche calendrier depuis une tuile ne sont plus atteignables depuis cet écran.** Elles restent dans la Vue plan, dans Stocks et sur le Dashboard, et reviendront sur la fiche d'une culture (US-206, US-207). Régression assumée, annoncée par l'amendement.
- Les **rangs libres actionnables** quittent la fiche : « Semer en place » et « Planter » se proposent sur la Vue plan, là où le rang est dessiné.

### 🔧 Améliorations techniques
- L'onglet Parcelles ne fait plus qu'**une seule lecture** (`GET /plan`) : les appels au calendrier cultural et à la confiance ne servaient que les tuiles, ils sont retirés.
- Le journal du sol est servi **avec le plan**, en une requête pour toutes les parcelles : changer de parcelle ne déclenche aucune lecture de plus.
- La liste des gestes tenus pour « sol et entretien » vit **à un seul endroit**, dans le domaine (`evenements.GESTES_SOL`) : la carte et le filtre du Journal la reçoivent tous les deux du serveur, ils ne peuvent pas diverger.
- Supprime `tuilesDeParcelle()` et `numerosTexte()`, sans consommateur, et avec eux les deux tests de réconciliation des deux niveaux : il n'existe plus deux dessins d'un rang à garantir identiques, il n'en existe qu'un.

### 📚 Documentation
- Réécrit « Ouvrir une parcelle : l'onglet Parcelles » et ajoute « Retrouver ce qu'on a apporté au sol d'une parcelle » au corpus de connaissance, avec les deux catégories de la maquette que l'application **ne sait pas encore** enregistrer : engrais vert et travail du sol.
- Complète `docs/domaines/plan-et-rangs.md` : pourquoi les tuiles partent, et les trois garanties du journal du sol.

## [v3.82.0] — 2026-09-24

**ÉPIC 10 — US-230** : la carte **« Caractéristiques »** d'une parcelle devient
**modifiable sur place**. US-229 nommait ce qui manque et s'arrêtait là : le
seul chemin de correction restait la phrase dite au compagnon, une phrase par
champ. Un jardinier qui découvrait quatre champs vides sur une planche devait en
dicter quatre. Un bouton bascule désormais la même carte en saisie, un second
appui enregistre — et le compagnon reste exactement aussi capable qu'avant.

### 🚀 Nouveautés
- **« Modifier »** bascule la carte en édition **sur place** : mêmes champs, même ordre, même place. Ni fenêtre, ni page à part. « Annuler » restaure les valeurs d'origine sans rien envoyer (US-230).
- Ajoute la route d'écriture `PATCH /parcelles/{id}`, réservée au rôle qui crée déjà une parcelle. Tout part en **un seul enregistrement**, et **seuls les champs réellement touchés** sont transmis : deux personnes qui corrigent la même parcelle au même moment n'écrasent chacune que ce qu'elles ont modifié.
- Rend le **type de sol** et le **statut** (active / inactive) modifiables — depuis le web comme depuis le compagnon, qui les apprend au passage. Le type de sol prend un vocabulaire : argileux, limoneux, sableux, humifère, calcaire.
- Ajoute à chaque liste un choix **« Non renseigné »** qui **efface** vraiment la valeur. Ce n'est ni « Non », ni « Aucun » : le silence ne devient jamais une déclaration.
- Annonce avant d'enregistrer ce qu'une bascule entraîne ailleurs : passer une parcelle en **pépinière** la sort du calcul des semis en pleine terre ; la passer en **inactive** repasse ses gestes en « Non localisé ».

### 🛠️ Corrections et garde-fous
- Une valeur hors borne reçoit **le même refus, mot pour mot, que le compagnon** — y compris envoyée sans passer par le formulaire. Les `min`/`max` des champs sont un confort de frappe, jamais la règle : elle vit au point d'écriture, et lui seul.
- Le message de refus se place **sous le champ fautif** : les autres corrections restent à l'écran, et la carte reste en édition. Rien n'est écrit tant qu'une valeur est refusée.
- La **largeur** ne se saisit pas : sa case dit « Calculée : superficie ÷ longueur », et elle se recalcule à l'enregistrement. Une largeur invraisemblable est signalée, jamais corrigée d'office.
- Échec réseau pendant l'enregistrement : la saisie est conservée, l'erreur est dite, une relance est proposée — et rien n'a été écrit à moitié. Quitter l'onglet en cours d'édition demande confirmation.
- Un membre en **lecture seule** ne voit pas le bouton « Modifier » : il n'est pas grisé, il n'est pas là.
- Les listes fermées (abri, type de sol) sont **servies par le serveur** avec le plan : l'écran les rend, il ne les définit pas. L'exposition reste une proposition, et une valeur déjà enregistrée hors liste n'est jamais perdue.
- Corrige la page de contrôle visuel de l'onglet Parcelles, dont le scénario « lecture seule » ne changeait pas réellement de rôle — elle ne vérifiait donc rien.

### 📐 Conception
- **La maquette `Parcelle - Fiche.html` retire le détail des cultures de la fiche d'une parcelle** : bandeau « N rangs occupés sur M » et bouton « Voir les cultures dans le Plan → » à la place des tuiles, de la frise et des rangs libres. Le rang vit dans le Plan, la parcelle vit dans sa fiche. Les US de l'épic 10 sont amendées en conséquence (US-222 porte l'amendement de référence ; US-201, US-227, US-228, US-229, US-231, US-232 le répercutent).
- **Ce retrait n'est pas livré ici** : la frise des douze mois et la pastille de confiance n'existent nulle part ailleurs tant qu'US-206 et US-207 ne le sont pas. L'ordre de livraison est inscrit dans l'amendement.

### 📚 Documentation
- Corpus : `parcelles-et-plan.md` gagne « Corriger les caractéristiques d'une parcelle depuis le web » et cesse de dire que rangs et longueur ne se saisissent pas depuis l'application.
- `docs/domaines/plan-et-rangs.md` documente le second chemin d'écriture et les six garanties qui le tiennent.

## [v3.81.0] — 2026-09-24

**ÉPIC 10 — US-229** : la fiche d'une parcelle gagne sa carte
**« Caractéristiques »**. Tout ce que l'application sait d'une planche s'y lit
d'un coup d'œil — et surtout, **ce qu'elle n'en sait pas y est nommé** au lieu
d'être masqué. C'est enfin là qu'on comprend pourquoi la Vue plan affiche
« — » au lieu d'un compte de rangs, ou pourquoi la confiance avant un semis
reste basse.

### 🚀 Nouveautés
- Ajoute la carte **« Caractéristiques »** sous l'en-tête d'une parcelle : nom, superficie, longueur, largeur déduite, nombre de rangs, exposition, type de sol, abri, paillage, pépinière et statut (US-229).
- Affiche un champ jamais renseigné en **état manquant** — cadre en pointillés et « Non renseigné » écrit en toutes lettres : il n'est ni masqué, ni réduit à un tiret, ni rempli d'une valeur de repli.
- Distingue **« Non renseigné » de « Non »** pour le paillage et l'abri : déclarer qu'on ne paille pas dit quelque chose, ne l'avoir jamais dit ne dit rien.
- Signale dans la liste de gauche, par une **pastille discrète « Informations à compléter »**, les parcelles auxquelles il manque une caractéristique.
- Propose sous la grille la **phrase à dire au compagnon**, bâtie avec le nom réel de la parcelle et ciblée sur le champ manquant quand il n'y en a qu'un, avec un bouton de copie.
- Retire longueur, largeur et nombre de rangs de la carte d'une **pépinière** : ces trois champs n'ont pas de sens pour elle, et leur absence ne la signale donc pas comme incomplète.
- Rend la carte entière d'une parcelle **inactive**, dont le statut le dit : une parcelle inactive n'est pas une parcelle cassée.

### 🐛 Corrections
- Corrige la pastille de paillage de l'en-tête de parcelle, qui affichait « Paillage true » : la colonne est un booléen, elle se lit désormais « Paillage oui » ou « Paillage non », et disparaît quand la question n'a jamais été posée (US-181).

### 🔧 Améliorations techniques
- Ajoute `type_sol` (US-058) et `actif` (US-009) à la réponse de `GET /plan` : la carte se nourrit de la lecture **déjà faite** par l'onglet, changer de parcelle ne déclenche toujours aucune requête.
- La largeur reste déduite par `utils.parcelles.largeur_deduite` et par elle seule — aucune division n'est réécrite côté frontend, et elle n'est jamais présentée comme une valeur déclarée (US-225).

### 💾 Base de données
- **Aucune migration** : les onze champs de la carte existent tous déjà sur `parcelles`.

### 🧪 Tests
- Nouveau `tests/test_us229_fiche_parcelle_caracteristiques.py` : les champs servis par `GET /plan`, l'absence de tout endpoint de fiche, la largeur déduite à un seul endroit, l'absence de migration et le bouton « Modifier » désactivé.
- Étend `frontend/src/lib/planParcelles.test.js` : ordre des champs, parcelle complète sans aucun manque, parcelle dont tout manque, silence distingué de « Non », largeur incohérente signalée sans être corrigée, pépinière, parcelle inactive, phrase compagnon.

### 📚 Documentation
- Nouvelle section de corpus « Voir et compléter les caractéristiques d'une parcelle » (`parcelles-et-plan.md`) et section « La fiche d'une parcelle et ses caractéristiques » dans `docs/domaines/plan-et-rangs.md`.

### ⏭️ À suivre
- L'édition de ces mêmes champs depuis le web fait l'objet d'**US-230** : d'ici là, le bouton « Modifier » est visible mais désactivé, et les caractéristiques se déclarent au compagnon.

## [v3.80.0] — 2026-09-24

**ÉPIC 10 — US-222** : l'onglet **Parcelles** devient le **niveau 2 du zoom
d'information**. En ouvrant une planche, on y retrouve exactement les rangs que la
Vue plan vient de montrer — mêmes numéros, mêmes traits, mêmes places prises et
restantes —, agrandis, avec ce que la carte ne pouvait pas porter : exposition,
abri, paillage, frise des douze mois, confiance et observations.

### 🚀 Nouveautés
- La tuile d'une culture porte désormais **son numéro de rang et sa piste** : c'est le dessin de la Vue plan repris tel quel, en plus grand, jamais un second dessin. Une culture posée sur deux rangs reste une seule tuile, ses numéros annoncés ensemble (« Rangs 3 et 4 »).
- **Les rangs libres sont actionnables depuis la fiche de parcelle** : *Semer en place* et *Planter* y préparent le geste sur cette parcelle et ce rang, et le déposent dans la file du compagnon — rien n'est enregistré sans confirmation.
- L'en-tête du détail gagne la **longueur de rang et la largeur déduite** (US-225), l'**abri et le paillage** (US-181), et le lien **« ← Voir dans la Vue plan »** qui remonte d'un niveau sur cette parcelle.
- Une parcelle **pépinière** dit son type et ses lots et renvoie vers la Pépinière ; une parcelle **sans nombre de rangs** garde ses cultures dessinées et porte la phrase à dire au compagnon ; une parcelle **libre** propose son premier rang.
- Sur téléphone, la liste des parcelles se replie en **sélecteur horizontal** de pastilles : la parcelle choisie reste visible, sans écran de retour.

### ⚠️ Changement visible
- **Le pourcentage d'occupation de la surface disparaît de l'écran Plan** — sa ligne, son infobulle, sa barre et son code couleur vert / ambre / rouge (arbitrage A20). Ce qui le remplace : l'**occupation en rangs**, partout — « 4/5 » dans la liste, « 4 rangs occupés sur 5 » dans le détail. Les deux ne mesuraient pas la même chose, et c'est le compte en rangs qui dit où il reste de la place. La superficie en m² reste affichée. Dans le Plan, la couleur ne dit plus que la phase d'une culture ; seule une parcelle en dépassement garde une teinte d'alerte.

### 🧪 Tests
- Nouveau `frontend/src/lib/planParcelles.test.js` : la **réconciliation des deux niveaux** (un rang porte les mêmes places et la même longueur dans la Vue plan et dans l'onglet Parcelles, avec et sans longueur déclarée), culture sur un ou deux rangs, surface, poquets, parcelle sans nombre de rangs, dépassement, pépinière, parcelle libre.
- Page de contrôle visuel `/vue-parcelles`, sur le modèle de `/vue-plan` : plan complet, lecture seule, aucune parcelle, échec de lecture, thème sombre.
- Répare au passage trois tests du corpus de connaissance dont les ancres de fragments avaient été décalées par les livraisons précédentes.

### 📚 Documentation
- `data/connaissance/doc_app/parcelles-et-plan.md` : nouvelle section « Ouvrir une parcelle : l'onglet Parcelles », et retrait des deux mentions du pourcentage d'occupation en surface (US-099 / CA9).
- `ANALYSE_REFONTE_UI_WEB_2026.md` §5.10 : les CA2, CA5 et CA12 d'US-060 sont déclarés remplacés par cette US, son CA7 étendu.

## [v3.79.1] — 2026-09-24

### 🐛 Corrections
- Corrige l'absence des récoltes en pièces (plants) d'une culture végétative dans l'historique des récoltes de la vue Stocks : elles n'apparaissaient nulle part alors que le stock les avait bien déduites (INC-008).
- Corrige l'acceptation sans contrôle d'une récolte destructive supérieure au stock réellement en place : une récolte de 50 salades pouvait être enregistrée alors qu'il n'en restait que 23, faussant ensuite le stock et le plan (INC-009).

## [v3.79.0] — 2026-09-24

**Sécurisation API REST PWA** : l'API publique applique maintenant les règles
de défense en profondeur prévues pour limiter l'exploration et l'automatisation
des endpoints d'authentification.

### 🔐 Sécurité
- Désactive Swagger, ReDoc et le schéma OpenAPI en production (`APP_ENV=prod`), tout en les conservant en dev/test.
- Durcit le rate limiting applicatif : `POST /auth/register` est limité à 3 inscriptions/heure, `POST /auth/login` à 10 tentatives/minute, `POST /auth/refresh` à 30 appels/minute et le renvoi de vérification à 2 demandes/heure.
- Lit l'IP réelle via `X-Forwarded-For` uniquement lorsque la requête arrive d'un proxy explicitement fiable (`API_TRUSTED_PROXY_IPS`), afin d'éviter le contournement par en-tête forgé.
- Ajoute un honeypot d'inscription (`website`) : les bots qui le remplissent reçoivent une réponse neutre, sans création de compte ni envoi d'e-mail.

### 🧪 Tests
- Ajoute des tests de non-régression sur l'IP forwardée fiable/non fiable, le rate limit de refresh et le honeypot d'inscription.

## [v3.78.0] — 2026-09-23

**ÉPIC 10 — US-227** : un rang cesse d'être un trait, il devient une **piste de places**.
Maintenant que la parcelle dit sa longueur (US-225) et que le référentiel dit l'écart
entre deux pieds (US-226), le plan sait combien de pieds tiennent sur un rang — et
combien il en reste. Il le dit sans jamais corriger une quantité dictée, et se tait
franchement quand une des deux mesures manque.

### 🚀 Nouveautés

**Savoir ce qu'il reste de place sur un rang (US-227)**
- Compte les **places d'un rang** — longueur de la parcelle ÷ espacement de la culture : une planche de 12 m et des tomates tous les 50 cm donnent 24 places, 9 prises, 15 restantes (US-227 / R10)
- Se tait dans trois cas seulement, et le dit clairement : parcelle sans longueur (aucun de ses rangs n'est alors chiffré), culture sans espacement connu, semis au mètre carré — jamais une moyenne, jamais l'espacement d'une culture voisine (US-227 / R11)
- Compte une place par **individu posé** : un plant, une graine, un poquet — un poquet de trois graines occupe une place, pas trois (US-227 / R12)
- **Signale** un rang surchargé sans rien corriger : 26 pieds sur 22 places affichent 22 prises, 0 restante et 4 de dépassement, la quantité déclarée restant celle qui a été dite (US-227 / R14)
- Mesure un **semis en ligne** en mètres, pas en places : part du rang semée, mètres restants, et son propre dépassement quand la ligne est plus longue que le rang (US-227 / R15)
- Donne à un **rang libre** sa longueur et une capacité d'exemple **nommée** (« 24 tomates »), prise sur une culture réellement présente dans la parcelle — jamais sur un espacement par défaut (US-227 / R16)
- Ajoute aux totaux du plan le nombre de **parcelles sans longueur**, et rien d'autre : il n'existe ni total de places ni pourcentage de remplissage, ni par rang, ni par parcelle, ni en pied de vue — l'occupation se mesure en rangs, comme avant (US-227 / R17, CA4)

### 🔧 Améliorations techniques
- Greffe le calcul sur la lecture unique d'US-198 : `GET /plan` passe à la répartition l'index de fiches culture qu'il avait déjà lu, les places ne coûtent donc **aucune requête supplémentaire**, quel que soit le nombre de parcelles (US-227 / CA1, CA6)
- Laisse intacts l'occupation, le stock, les projections, la confiance et tous les champs d'US-198 : un test compare les réponses avec et sans les places (US-227 / CA7)
- Complète `docs/domaines/plan-et-rangs.md` et la fiche d'aide du jardinier : la formule, ses trois cas d'échec, et pourquoi une place n'est ni un taux d'occupation ni une promesse — 24 tomates sur un rang, personne ne les plante (US-227 / CA9)

## [v3.77.0] — 2026-09-23

**ÉPIC 10 — US-225 & US-226** : le rang cesse d'être un trait dont la longueur ne veut
rien dire. Une parcelle peut désormais dire **combien elle mesure**, et l'application
sait lire dans le référentiel **la distance entre deux pieds sur un rang** — les deux
ingrédients qui manquaient pour compter des places. Ni l'une ni l'autre n'invente quoi
que ce soit : ce qui n'est pas dit reste « non renseigné ».

### 🚀 Nouveautés

**Dire combien mesure une parcelle (US-225)**
- Ajoute la **longueur** d'une parcelle, de 0,5 à 200 mètres : la longueur *utile*, celle où l'on plante, allées et bordures exclues (US-225 / CA1)
- Accepte `/parcelle modifier <nom> longueur=12`, `longueur=12,5` comme `longueur=12.5`, et `longueur=aucune` pour revenir à « non renseignée » ; une valeur refusée laisse la précédente intacte (US-225 / CA2)
- Reconnaît la déclaration **en une phrase**, sans consommer de jeton : « la parcelle centrale fait 12 mètres de long », « la parcelle nord mesure 8 m », « parcelle-centrale a des rangs de 12 m » (US-225 / CA3)
- Distingue la déclaration du geste : « semé 3 mètres de carottes dans la parcelle nord » reste un semis et ne touche pas à la longueur de la parcelle (US-225 / CA4)
- Dit la longueur dans `/parcelle lister`, ou « longueur non renseignée » — comme le nombre de rangs, son silence se lirait « zéro mètre » (US-225 / CA5)
- Expose la longueur au plan, avec la **largeur qui s'en déduit** (superficie ÷ longueur) : une largeur ne se déclare jamais, elle n'est qu'un repère de cohérence (US-225 / CA6)
- Accepte une longueur incohérente avec la superficie et la **signale** sans jamais corriger la valeur dite : le jardinier seul sait laquelle des deux est fausse (US-225 / CA7)
- Prévient **dans la confirmation même** qu'une parcelle de 5 m² déclarée longue de 100 m ferait 5 cm de large : c'est le seul moment où le jardinier a la valeur sous les yeux, et la faute de frappe partait jusque-là sans un mot dans le compte des places (US-225 / CA7)

**Savoir combien de pieds tiennent sur un rang (US-226)**
- Dérive du référentiel l'**espacement sur le rang** d'une culture, en centimètres : la fiche note « 110 × 135 cm », le premier nombre est la distance entre deux pieds, le second l'écart entre rangs (US-226 / CA1)
- Lit toutes les formes de cette chaîne — séparateur, espaces, virgule décimale — et la valeur unique (« 50 cm ») ; ce qui est vide, illisible ou hors de 1 à 400 cm donne **« non renseigné »**, jamais une moyenne ni l'espacement d'une culture voisine (US-226 / CA2)
- Expose cet espacement sur chaque ligne de culture du plan, sans rien retirer ni renommer de ce qui s'affichait déjà (US-226 / CA4)
- Respecte la **fiche personnalisée** d'un potager, qui prime sur la fiche partagée ; une variété partage l'espacement de sa culture, sauf à avoir sa propre fiche (US-226 / CA6, CA7)
- Ajoute `tools/controler_espacements.py`, qui dit où porter l'effort de saisie : il ne liste que les cultures **réellement présentes dans les potagers**, et ne modifie rien (US-226 / CA8)

### 🔧 Améliorations techniques
- Regroupe la lecture des fiches culture du plan dans `app/services/plan.attributs_par_culture()` : surface au sol et espacement sortent de la **même** requête, la dérivation ne coûte aucune lecture de plus (US-226 / CA5)
- Journalise en avertissement, une fois par culture et par lecture, un espacement qui contredit de plus de 10 % la surface au sol de sa fiche : c'est une anomalie de référentiel, pas une erreur d'exécution (US-226 / CA3)
- Corrige au passage les règles de superficie dictée, qui écrivaient une valeur sur une **question** : « est-ce que la parcelle nord mesure 8 m ? » interrogeait et enregistrait à la fois

### 💾 Base de données
- Ajoute `parcelles.longueur_m` (`NUMERIC(5,1)` nullable, contrainte 0,5 à 200) — migration `v53`, rollback fourni, **aucun backfill** : la longueur ne se déduit jamais de la superficie
- N'ajoute **aucune colonne de largeur** : elle se déduit à la lecture et n'est jamais réinjectée dans un calcul
- N'ajoute aucune colonne pour l'espacement : US-226 lit la chaîne existante de `culture_config`

## [v3.76.0] — 2026-09-21

**ÉPIC 9 — US-224** : les gestes lancés depuis l'application ne se perdent plus. Ils
s'accumulent dans une **file d'attente** qui tient trois jours, et le compagnon invite à
les traiter quand le jardinier est disponible — au lieu d'un laissez-passer de quinze
minutes qu'une hésitation suffisait à brûler.

### 🚀 Nouveautés

**La file de gestes en attente**
- Dépose désormais les gestes lancés depuis un écran dans une **file d'attente** au lieu d'ouvrir un lien à usage unique : rien n'est enregistré, et rien n'est perdu (US-224 / CA1)
- Garde un geste en attente **trois jours**, chacun avec sa propre échéance : confirmer un geste ne prolonge jamais les autres, et un geste déposé le troisième jour n'est pas emporté par la purge de ceux du premier (US-224 / CA3)
- Signale un geste identique déjà en attente **sans le refuser** : semer deux fois la même chose le même jour est un cas réel (US-224 / CA4)
- Rend le lien reçu depuis l'application **réutilisable tant que le geste l'est** : le rouvrir redonne le même geste au lieu de répondre « déjà utilisé » (US-224 / CA11)

**Ce que le compagnon présente**
- Présente la file en **deux niveaux** : d'abord le nombre de gestes en attente et le détail des trois premiers, avec deux boutons qui n'enregistrent rien — commencer, ou couper les rappels — puis le récapitulatif habituel du geste, précédé de sa position (US-224 / CA5, CA6)
- Remplace « Annuler » par **trois issues nommées sans ambiguïté** : *Confirmer*, *Plus tard* (le geste reste en file, et on le dit) et *Abandonner ce geste* (US-224 / CA7)
- Ne retire un geste de la file qu'à la **confirmation ou à l'abandon explicite** : un délai de confirmation dépassé, une conversation refermée ou un rappel ignoré le laissent en attente (US-224 / CA8)
- Enchaîne les gestes sans redemander le contexte : après chaque confirmation, ce qui reste est annoncé et le suivant est proposé — et l'on peut s'arrêter à tout moment (US-224 / CA9)
- Ajoute la commande **`/gestes`**, dictable, pour rouvrir sa file sans dépendre d'un rappel (US-224 / CA10)
- Groupe la file par potager quand elle en couvre plusieurs, et bascule sur le potager du geste en le disant (US-224 / CA13)
- Refuse **en clair, avec son motif**, un geste dont le contexte a disparu — parcelle supprimée, potager archivé ou quitté, rôle devenu lecteur — et le retire de la file plutôt que de le laisser échouer à chaque reprise (US-224 / CA12)

**Être rappelé sans être harcelé**
- Envoie **une seule invitation** au premier geste déposé sur une file vide : préparer quatre gestes à la suite n'envoie pas quatre messages (US-224 / CA14)
- Relance ensuite **une fois par demi-journée**, sur deux créneaux (matin, fin d'après-midi) et jamais à l'heure du dépôt, chaque rappel remplaçant le précédent au lieu d'empiler des bulles identiques (US-224 / CA15, CA20)
- Arrête les rappels **au bout de trois jours**, et remet ce compteur à zéro à la moindre activité sur la file — sans jamais rallonger la vie d'un geste (US-224 / CA16, CA19)
- Annonce **quatre heures avant** la purge d'un geste qu'il va être vidé, en le nommant, puis dit à la purge ce qui a été vidé et ce que cela décrivait : rien ne disparaît en silence (US-224 / CA17, CA18)
- Permet de **couper les rappels sans vider la file** : les gestes restent, les sollicitations cessent, et le réglage se défait aussi facilement (US-224 / CA20)

**Dans l'application**
- Laisse désormais **déposer un geste sans compagnon activé** : la file se remplit, et l'application invite à activer le compagnon pour pouvoir confirmer — on prépare sa journée d'abord, on active une fois (US-224 / CA21)
- Affiche **en permanence, sur tous les écrans, le nombre de gestes en attente**, relu une fois au retour sur l'onglet et jamais par interrogation périodique (US-224 / CA22)
- Permet de **consulter la file et d'en retirer un geste** depuis l'application ; la confirmation, elle, reste au compagnon (US-224 / CA23)
- Signale un geste **vidé faute de confirmation** jusqu'à ce qu'on l'ait vu, même si la notification Telegram s'est perdue en chemin (US-224 / CA18)

**La date du geste**
- Conserve la **date du dépôt** sur un geste confirmé trois jours plus tard : c'est le jour où l'on était au potager qui compte, et le récapitulatif l'affiche avant qu'on valide (US-224 / CA25)
- Maintient la règle « jamais dans le futur » au moment du dépôt ; la file sert à confirmer plus tard ce qui a été fait, pas à programmer un geste à venir (US-224 / CA26)

### 🔧 Améliorations techniques
- Apprend à l'envoi sortant du compagnon à poster un **clavier** et à **remplacer** un message déjà envoyé : sans cela, toute invitation dégénérait en « envoyez /gestes pour les traiter » (US-224 / CA5, CA20)
- Sépare la file (`app/services/file_gestes.py`) de sa cadence de relance (`app/services/relances_file.py`) : deux sujets, deux règles d'arrêt, et les mélanger les rendait illisibles
- Ajoute un rendez-vous **horaire** du bot pour l'avertissement, la purge et les relances — l'échéance des quatre heures dépend du dépôt de chaque geste, pas d'un créneau fixe
- Renomme `app/services/intentions_geste.py` → `file_gestes.py` et `app/bot/geste_prerempli.py` → `app/bot/file_gestes.py` : un laissez-passer et une file ne portent pas le même nom
- Met à jour les fiches `compagnon-telegram.md` et `enregistrer-un-geste.md` du corpus dans la même livraison (US-099 / CA9), ainsi que les fiches de domaine `commandes-bot.md` et `migrations.md` (US-224 / CA27)

### 💾 Base de données
- Ajoute `migration_v51.sql` (et son rollback) : `gestes_intentions` gagne `etat`, `motif_refus` et `avertissement_le`, et `consomme_le` devient `traite_le` — ce n'est plus « ce lien a servi » mais « ce geste est sorti de la file »
- Crée `files_gestes_reglages` : une ligne par compte pour la coupure des rappels, la dernière invitation, la dernière relance et le message à remplacer
- Laisse la politique RLS de `gestes_intentions` inchangée : le bot arme `app.potager_id` sur le potager du geste avant chaque écriture, plutôt que de relâcher le contrôle

### ⚠️ Breaking changes
- Un lien de geste d'US-196 n'est plus reconnu comme tel : les gestes déjà ouverts sont marqués abandonnés par la migration, avec leur motif — ils n'avaient de toute façon rien écrit

## [v3.75.0] — 2026-09-21

**ÉPIC 9 — Socle commun Plan, Cultures, Pépinière** (US-194, US-195, US-196) : les trois
briques que les épics 10 à 12 réutiliseront — le mot qui dit où en est une culture, la
navigation qui emporte son contexte d'un écran à l'autre, et le bouton qui transforme une
consultation en geste enregistré.

### 🚀 Nouveautés

**La phase du moment d'une culture (US-194)**
- Ajoute à chaque culture en place sa **phase** — *semée*, *en place* ou *en récolte* — lisible du même mot sur tous les écrans, avec la date depuis laquelle elle dure et le nombre de séries concernées (US-194 / CA1, CA5, CA6)
- Donne une phase à **toute** culture en place, même sans calendrier de référence : une récolte notée fait « en récolte », une plantation fait « en place », un semis fait « semée » (US-194 / CA2)
- Laisse un semis dont le délai de levée est inconnu en « semée » jusqu'à sa première récolte — le dernier geste connu, jamais une levée supposée (US-194 / CA2, CA11)
- Ajoute la pastille de phase et sa légende au design system, lisibles en niveaux de gris grâce au mot et accordées aux couleurs de la frise, mode sombre compris (US-194 / CA9, CA10)

**Passer d'un écran à l'autre sans se reperdre (US-195)**
- Permet à un écran d'en ouvrir un autre **sur ce qu'il désigne** — la bonne parcelle, le bon lot, le journal du bon jour — au lieu de rouvrir un écran vide (US-195 / CA1, CA2)
- Ouvre l'écran normalement avec un message court quand la chose désignée n'existe plus, jamais sur une erreur ni un écran vide, et porte le focus clavier sur ce qui est désigné en l'annonçant aux lecteurs d'écran (US-195 / CA3, CA4)
- Accepte une adresse du type `/?vue=pepiniere&lot=128` : lue une fois au démarrage, appliquée, puis retirée de la barre d'adresse — recharger ne la rejoue pas (US-195 / CA5)
- Conserve le lien à travers la connexion : un jardinier déconnecté qui l'ouvre se connecte, puis arrive sur ce qu'il visait ; si le lien nomme un autre de ses potagers, la bascule est faite **et dite** (US-195 / CA6, CA7)
- Rend un écran quitté puis rouvert dans son **état exact** — onglet, recherche, tri, filtre, sélection, défilement —, y compris après avoir ouvert puis fermé une fiche ; deux fiches peuvent s'empiler, Échap ne ferme que la plus haute (US-195 / CA8, CA9)

**Préparer un geste dans l'application, le confirmer au compagnon (US-196)**
- Ajoute le **bouton d'enregistrement de la fiche calendrier** : « Semer en pépinière », « Semer en place » ou « Planter » ouvre le compagnon Telegram sur un récapitulatif déjà rempli — culture, parcelle, date — qu'il reste à confirmer (US-196 / CA13)
- Prépare le geste **sans rien écrire** : la parcelle, la quantité ou toute autre information manquante est demandée par le compagnon, dans son flux habituel, et rien n'est enregistré avant « Confirmer » (US-196 / CA5)
- Propose à côté du bouton la **phrase équivalente à dicter**, copiable en un appui, pour qui préfère parler à son potager (US-196 / CA9)
- Ouvre l'**activation du compagnon** d'abord quand le compte n'y est pas encore relié, puis reprend le geste là où il en était (US-196 / CA10)
- Garde le bouton **actif hors de la période conseillée** : le niveau de confiance conseille, il n'interdit pas (US-196 / CA15)
- Ne date **jamais un geste dans le futur** : une date de référence à venir est ramenée au jour, et le bouton l'annonce avant qu'on appuie (US-196 / CA14)
- Bascule sur le potager du geste, et le dit, quand il diffère du potager actif du compagnon — jamais d'écriture silencieuse ailleurs (US-196 / CA7)
- Refuse en clair un lien expiré, déjà utilisé, ouvert depuis un autre compte, ou d'un potager qu'on a quitté, en invitant à relancer depuis l'application (US-196 / CA6)
- Relit l'écran **une seule fois** au retour sur l'onglet, pour que le geste confirmé y apparaisse sans rafraîchir à la main et sans interrogation périodique (US-196 / CA12)
- Masque tout bouton d'action pour un membre en lecture seule (US-196 / CA11)

### 🔧 Améliorations techniques
- Calcule la phase en **une seule fonction** de `app/services/recalage_calendrier.py`, exposée par `GET /plan` (`phase`, `phase_depuis`, `nb_series`) ; aucun champ existant n'est retiré, et rien côté front ne la recalcule (US-194 / CA1, CA6)
- Laisse stocks, projections et niveaux de confiance strictement inchangés, vérifié par test sur `GET /plan/calendriers`, `GET /godets` et `GET /stats` (US-194 / CA8)
- Ajoute le contexte de navigation et la mémoire de session des écrans **sans introduire de routeur** : le bouton Retour du navigateur garde son comportement, et la dette est notée dans `ANALYSE_REFONTE_UI_WEB_2026.md` (US-195 / CA10, CA12)
- Isole la lecture, la validation et la consommation d'une intention de navigation dans `frontend/src/lib/intentions.js`, couverte par `npm test` (US-195 / CA11)
- Ajoute `POST /gestes/intentions`, qui valide et dépose un geste pré-parsé **sans écrire aucun événement** : action du référentiel et ouverte à la PWA, parcelle et lot du potager consulté, rôle éditeur minimum (US-196 / CA1, CA2)
- Fait de `/start <code>` un point d'entrée à deux payloads, distingués par le seul préfixe du code ; un code de liaison (US-045, US-091) garde intégralement son traitement (US-196 / CA6)
- Réutilise le chemin du bouton « Enregistrer » d'US-179 — `saisie._parse_and_save` avec un item pré-parsé — plutôt que d'ouvrir un second chemin d'écriture ; coût en jetons inchangé (US-196 / CA5)
- Mutualise bouton, préparation, phrase à dicter et détour d'activation dans un seul composant, `BoutonGeste`, destiné à tous les boutons d'action des épics 9 à 12 (US-196 / CA9)
- Vérifie par test que chaque gabarit de phrase proposé est reconnu par le parseur déterministe, sans appel au modèle (US-196 / CA9)
- Relit dans la même livraison `parcelles-et-plan.md` (US-194 / CA11) puis `compagnon-telegram.md`, `enregistrer-un-geste.md` et `calendrier-et-zone-climatique.md`, et retire de `docs/domaines/calendrier-cultural.md` la mention « pas de bouton d'enregistrement », devenue fausse (US-196 / CA16)

### 💾 Base de données
- Ajoute la table `gestes_intentions` (code opaque à usage unique, compte, potager, geste pré-parsé, expiration à 15 minutes), sous RLS par potager, avec purge des intentions périmées — `migration_v50.sql` et son rollback (US-196 / CA3, CA4)
- Aucune migration pour US-194 ni US-195 : la phase se calcule à la lecture, la navigation ne persiste rien

## [v3.74.0] — 2026-09-20

### 🚀 Nouveautés
- Permet à un propriétaire de **changer le rôle d'un membre** depuis « Paramètres du potager › Membres » — corriger un lecteur en éditeur, nommer un autre propriétaire ou se rétrograder soi-même —, avec effet immédiat et sans reconnexion (US-085 / CA1, CA2, CA6, CA9)
- Demande une confirmation avant de nommer un propriétaire ou de se rétrograder, en rappelant ce que ce rôle permet : archiver, supprimer le potager, gérer les membres (US-085 / CA7)
- Informe par Telegram le membre dont le rôle change, avec son nouveau rôle et ce qu'il lui permet (US-085 / CA8)
- Garantit qu'un potager garde toujours au moins un propriétaire : le dernier ne peut être ni rétrogradé, ni retiré, ni partir, et le refus dit quoi faire — désigner un autre propriétaire, ou archiver puis supprimer (US-085 / CA3, CA4 ; US-086 / CA2)
- Permet à tout membre de **quitter un potager** depuis la zone sensible des paramètres, avec une confirmation qui rappelle qu'il faudra une nouvelle invitation ; ses événements, parcelles et photos restent au potager (US-086 / CA1, CA3, CA5, CA6)
- Coupe l'accès de l'ancien membre aussitôt et le ramène sur un autre de ses potagers, ou vers le parcours de création et d'adhésion sans écran d'erreur ; prévient les propriétaires liés à Telegram du départ (US-086 / CA4, CA7, CA8)
- Ajoute la commande Telegram **`/rejoindre <code>`** : rejoindre un potager avec un code d'invitation sans ouvrir l'application, quelle que soit la casse du code (US-087 / CA1, CA3, CA7)
- Confirme le potager rejoint et le rôle obtenu ; ne le rend actif que si l'on n'en avait aucun, sinon renvoie vers `/potager` — jamais de bascule silencieuse (US-087 / CA4, CA6)
- Répond par un message distinct à un code inconnu, expiré, déjà utilisé ou d'un potager dont on est déjà membre, et prévient les propriétaires liés à Telegram de l'arrivée (US-087 / CA5, CA8)
- Mentionne `/rejoindre` dans `/help` et dans le menu natif Telegram, à côté de `/potager` et `/lier` (US-087 / CA10)

### 🔧 Améliorations techniques
- Ajoute `PATCH /potagers/{id}/membres/{user_id}` (rôle) et `POST /potagers/{id}/quitter`, et fait répondre 409 au retrait du dernier propriétaire (US-085 / CA1 ; US-086 / CA1)
- Pose la règle « au moins un propriétaire » en une seule fonction, `_garantir_un_owner_restant`, appelée par le changement de rôle, le retrait et le départ ; elle verrouille les lignes des owners (`SELECT … FOR UPDATE`) pour que deux rétrogradations simultanées ne laissent pas un potager orphelin (US-085 / CA4)
- Factorise la suppression d'appartenance et l'invalidation du potager actif entre `retirer_membre` et `quitter_potager` (US-086)
- Documente que `potager_membres.role` fait seul foi pour les droits, `Potager.proprietaire_id` restant le créateur d'origine (US-085)
- Laisse le garde de liaison exiger un chat relié sans exiger de potager pour `/rejoindre`, qui sert justement à en obtenir un (US-087 / CA1)
- Étend `RoleSelect` d'une variante `compact` (ligne de liste, container query) et la notification de cycle de vie d'un filtre de rôles destinataires (US-085 / CA9 ; US-086 / CA7)
- Exclut `/rejoindre` de l'interpréteur de commandes : un code ne se dicte pas (US-087)

### 📚 Documentation
- Relit la fiche « Partager un potager et répartir les rôles » : le rôle n'est plus figé à l'invitation, trois sections s'ajoutent (rejoindre depuis Telegram, changer de rôle, quitter) avec neuf questions de mesure (US-085, US-086, US-087 ; US-099 / CA9)

## [v3.73.0] — 2026-09-20

### 🚀 Nouveautés
- Ajoute à chaque parcelle un **abri** (aucun, voile, châssis, tunnel, serre) et un **paillage** (oui / non), distincts de « non renseigné » et de la pépinière (US-181 / CA1)
- Permet de les déclarer au bot par `/parcelle modifier serre abri=serre paillage=oui` ou par une phrase — « la parcelle 2 est sous serre », « rang 3 paillé », « la parcelle 2 est sans abri » —, sans appel au modèle ; « j'ai mis un voile sur le rang 3 hier » et les questions restent hors déclaration (US-181 / CA2)
- Fait peser l'abri sur la confiance : une serre ou un tunnel rendent sans objet la dernière gelée, le gel annoncé et les nuits fraîches ; un châssis ou un voile, le seul gel annoncé ; un paillage, les seules nuits fraîches (US-181 / CA4)
- Dit en clair dans le motif que la parcelle a compté — « Gel annoncé le 3 avril — parcelle sous serre, règle sans objet » (US-181 / CA5)
- Garde la période conseillée intacte : une plantation de janvier sous serre reste hors fenêtre (US-181 / CA6)
- Expose `abri` et `paillage` dans `GET /plan` et `POST /parcelles` (US-181 / CA3, lecture seule)

### 🔧 Améliorations techniques
- Tient la table de modulation à un seul endroit du moteur, à côté des pondérations d'US-178 (`REGLES_ACQUISES_PAR_ABRI`, `REGLES_ACQUISES_PAR_PAILLAGE`), corrigeable là (US-181 / CA4)
- Ajoute deux règles à la grammaire déterministe de l'interpréteur de commandes (`parcelle_abri`, `parcelle_abri_imperatif`, `parcelle_paillage`) et refuse « est-ce que… » comme déclaration (US-181 / CA2)

### 💾 Base de données
- Ajoute `parcelles.abri` (VARCHAR nullable) et `parcelles.paillage` (BOOLEAN nullable), sans reprise de l'existant — migration v49 et `rollback_v49.sql` (US-181 / CA7)

### 📚 Documentation
- Relit la fiche d'aide des parcelles et celle du niveau de confiance (US-181 / CA9, US-099 / CA9)

### ⚠️ Reste à livrer
- L'édition depuis l'écran de paramètres de la PWA (CA3) est reportée : aucun endpoint de modification de parcelle n'existe encore

## [v3.72.0] — 2026-09-18

### 🚀 Nouveautés
- Ajoute la **fiche calendrier d'une culture**, toutes variétés confondues : semer ou planter, séries déjà en terre et frise des douze mois, réunis en un seul endroit (US-183)
- Ouvre cette fiche depuis la frise d'une tuile du Plan, en amenant sous les yeux la série de cette parcelle (US-183 / CA2)
- Affiche sur chaque tuile du Plan le niveau de confiance du geste le mieux noté, **même hors saison**, comme la maquette gelée : en septembre, toutes les tomates se taisaient et la fiche restait introuvable ; « pas de calendrier » quand la zone n'en a aucun (US-180 / CA1, US-183 / CA2)
- Ouvre cette fiche depuis l'écran Stocks par une puce sous le nom de chaque culture — les étoiles de la semaine, « pas de calendrier » ou « calendrier » —, soldant l'absence de calendrier sur cet écran ; le détail des récoltes garde son propre lien (US-183 / CA1)
- Propose dans « Semer ou planter » les seuls gestes que le calendrier de la zone connaît, pré-positionné sur le mieux noté à la date consultée, avec la période conseillée, le niveau et ses règles, et la récolte attendue en fourchette (US-183 / CA4, CA5)
- Liste dans « Déjà en terre » chaque série, la plus ancienne en tête : origine, levée et première récolte attendues, reste à courir, écart d'une récolte dépassée, ou tirets et raison quand rien ne peut être projeté (US-183 / CA8, CA9)
- Recale la frise de la fiche sur la plus ancienne série en terre, conseillée sinon, et nomme ce qu'elle montre (US-183 / CA11)
- Invite à localiser le potager depuis la fiche quand les règles météo restent indéterminées, par la modale existante (US-183 / CA7)
- Affiche la fiche en feuille plein écran sur mobile, en modale centrée sur tablette et en panneau latéral sur ordinateur, fermée au clavier par Échap (US-183 / CA3, CA15)

### 🔧 Améliorations techniques
- Ajoute `actions` à `GET /plan/confiances/candidates` : tous les gestes qui ont une fenêtre, tirés de la même évaluation que les candidates de la tuile — la tuile et la fiche ne peuvent pas afficher deux niveaux différents (US-183 / CA4)
- Ajoute `parcelle_nom` aux projections de `GET /plan/calendriers`, lu en une requête pour toutes les tuiles (US-183 / CA8)
- Limite la fiche à deux lectures au plus, zéro depuis le Plan qui lui passe ce qu'il a déjà chargé (US-183 / CA13)
- Ajoute au `Modal` partagé les dispositions `adaptative` et `basse`, rétrocompatibles, et la fermeture par Échap pour toutes les fenêtres (US-183 / CA3, CA15)
- Ajoute la page de contrôle visuel `/fiche-calendrier`, qui rejoue les quatre états de la maquette gelée avec des réponses simulées (US-183 / CA18)

### 📚 Documentation
- Ajoute à la fiche d'aide du calendrier l'ouverture et la lecture de la fiche calendrier d'une culture (US-183 / CA17, US-099 / CA9)
- Solde dans `ANALYSE_REFONTE_UI_WEB_2026.md` §5.11 l'écart « absence de calendrier sur Stocks » (US-183 / CA17)

## [v3.71.0] — 2026-09-18

### 🚀 Nouveautés
- Affiche sur chaque tuile de culture de l'écran Plan, à droite de la ligne « famille · durée », une **pastille de 1 à 3 étoiles** avec son niveau en toutes lettres (faible, moyenne, élevée), dès qu'un semis ou une plantation tombe dans la période conseillée ou à un mois d'elle (US-180 / CA1)
- Affiche le geste le mieux noté quand deux sont possibles le même mois, et tranche une égalité par la règle de priorité des phases déjà utilisée par la frise (US-180 / CA2)
- Recalcule l'indicateur quand la date de référence recule ou avance, sans toucher aux périodes conseillées de la frise (US-180 / CA4)
- Ouvre au toucher de la pastille « Pourquoi ce niveau ? » : les règles qui ont coûté des points, les autres dépliables sous « Voir les 5 règles », chacune avec ses points et son motif (US-180 / CA5)
- Dit « pas de calendrier » sur la tuile d'une culture sans aucune période pour la zone, et n'affiche rien quand il n'y a simplement rien à semer ni à planter en ce moment (US-180 / CA3)
- Expose les étoiles aux lecteurs d'écran sous forme écrite (« confiance deux sur trois ») et ne confie le niveau à aucune couleur (US-180 / CA8)

### 🔧 Améliorations techniques
- Ajoute `GET /plan/confiances/candidates` : les gestes possibles de toutes les cultures de l'écran en **un appel et une seule lecture météo**, jamais une requête par tuile (US-180 / CA6)
- Ajoute le bloc « règle de confiance » au design system (`BlocConfiance`, `Etoiles`, `PastilleConfiance`), porté depuis la maquette gelée du 18/09/2026 et partagé avec la fiche calendrier d'une culture (US-180, US-183)
- Laisse l'écran Plan entièrement utilisable quand le niveau de confiance ne peut pas être lu : frises, familles, quantités et durées s'affichent, aucun repli n'est inventé (US-180 / CA7)
- Garde la règle de priorité des phases à un seul endroit — celui de la frise — un test l'interdisant au moteur de confiance (US-180 / CA2)
- Ajoute la pastille, la puce et le bloc de règles à la page de contrôle visuel du design system, vérifiés à 375 px, 768 px et 1280 px

### 📚 Documentation
- Complète la fiche d'aide du calendrier avec la lecture des étoiles sur l'écran Plan, la mention « pas de calendrier » et « Pourquoi ce niveau ? » (US-180 / CA10, US-099 / CA9)

## [v3.70.0] — 2026-09-17

### 🚀 Nouveautés
- Répond au bot à « je peux semer des haricots ce week-end ? », « c'est le moment de planter les tomates ? » ou « je sème les carottes ce week-end ou j'attends ? » par un niveau de **1 à 3 étoiles** et les raisons qui l'expliquent, sans consommer un seul jeton (US-179 / CA1, CA2)
- Affiche la réponse dans l'ordre où elle se lit — culture · geste · zone, les étoiles, ce qui joue en faveur, puis contre, puis ce qui n'est pas connu, puis la récolte attendue en fourchette (US-179 / CA4)
- Comprend la date de la question en **regardant vers l'avenir** : « ce week-end » est le samedi qui vient, comme « samedi », « demain », « dans dix jours » ou « le 20 mai » ; sans date, la réponse porte sur aujourd'hui (US-179 / CA1)
- Demande la filière en un seul appui quand la culture se sème aussi bien en pépinière qu'en pleine terre, et ne demande rien quand elle ne se sème que d'une façon ; une parcelle pépinière nommée impose le semis à l'abri (US-179 / CA3)
- Propose sous la réponse d'**enregistrer le semis ou la plantation** à la date demandée, filière et parcelle déjà remplies, ou de reposer la même question dix jours plus tard (US-179 / CA6)
- Dit qu'aucun niveau n'est possible et comment compléter le calendrier quand la culture n'a aucune période connue pour la zone, plutôt que d'estimer (US-179 / CA5)
- Calcule ce niveau par cinq règles déterministes — fenêtre conseillée de la zone, dernière gelée moyenne, gel annoncé sur quinze jours, fraîcheur des nuits, saison de récolte restante — chacune nommant ses points et son motif (US-178 / CA1, CA6)
- Plafonne le niveau et affiche le motif quand une donnée manque : sans météo la troisième étoile est hors d'atteinte, et une sensibilité au gel inconnue ne rapporte aucun point (US-178 / CA5)
- Ajoute la commande `/confiance <culture> <semis|pepiniere|pleine_terre|plantation> [date] [parcelle]` pour poser la même question au clavier (US-179)

### 🐛 Corrections
- Corrige la règle « saison restante » du niveau de confiance, qui récompensait le retard : comparée à la seule fin de la fenêtre de récolte, elle reportait la saison d'un an dès que ce mois était passé, offrant onze mois de marge à la culture la plus hors saison. Le même haricot semé le 19 septembre gagnait la règle en zone océanique et la perdait en zone montagnarde ; elle teste désormais l'appartenance à la saison de récolte (US-178 / CA1)
- Distingue dans la réponse « récolte attendue après la fin de saison conseillée » de « saison de récolte déjà passée : la prochaine ouvre en juillet » — deux situations qui ne se corrigent pas de la même façon (US-178 / CA6)
- Traite les fenêtres de récolte qui enjambent le 31 décembre (« novembre → février »), encore ouvertes en janvier bien qu'ayant commencé l'année précédente (US-178)
- Empêche qu'une date déjà passée dite avec son année (« je peux semer des carottes le 10 avril 2026 ? » demandé après cette date) ne se retrouve absorbée dans le nom de la culture : la question rejoint désormais le routeur existant plutôt que d'évaluer en silence une culture au nom erroné à la date du jour (US-179 / CA13)

### 🔧 Améliorations techniques
- Ajoute `app/services/confiance_semis.py` : barèmes, seuils d'étoiles (≥ 75 ★★★, ≥ 45 ★★) et dernière gelée moyenne par zone vivent dans un seul bloc « Barème », comme des décisions produit corrigeables en diff git (US-178 / CA3)
- Expose `GET /cultures/{culture}/confiance` et `GET /plan/confiances` (lecture groupée, une seule lecture météo pour tout l'écran) (US-178 / CA9, CA10)
- Ajoute quatre règles d'interprétation qui n'acceptent **jamais un verbe de semis nu** : sans modalité (« je peux », « c'est le moment », « ou j'attends ? »), la phrase reste une saisie, qui est le geste le plus fréquent du bot (US-179 / CA2)
- Fait s'effacer le garde « demande de procédure » d'US-172 devant ces seules questions : « peut-on semer des haricots ? » n'est pas « comment semer des haricots ? » (US-179 / CA2)
- Ajoute `interpreteur_commandes._ARBITRAGES`, table écrite des paires de commandes qui lisent légitimement la même phrase : « je peux semer des tomates sur la planche nord ? » reçoit la confiance et non la rotation, qui garde `/rotation` et sa formulation explicite (US-179)
- Ouvre un mode `futur=True` dans `utils/date_utils` — jusqu'ici toute la grammaire datait le passé, un geste déjà fait ; sans ce mode, aucun appelant existant ne change de comportement (US-179 / CA1)
- Enchaîne l'enregistrement sur le flux existant avec un item pré-parsé, sans créer de second chemin d'écriture ni consommer de jeton : confirmation, avertissements de rotation et demande de parcelle restent ceux du flux habituel (US-179 / CA6, CA7)
- Étend `tests/corpus/us172_commandes.csv` de 25 formulations de la question et 6 phrases hors périmètre proches ; au 17/09/2026 : **100 % de reconnaissance, 0 faux positif**, 100 % sans appel modèle (US-179 / CA8)
- Ajoute à la fiche d'aide `calendrier-et-zone-climatique.md` les sections « Savoir si c'est le moment de semer ou de planter » et « Sur quoi repose le niveau d'étoiles avant de semer », avec leurs questions de mesure (US-179 / CA11, US-099 / CA9)

## [v3.69.0] — 2026-09-16

### 🚀 Nouveautés
- Déduit la zone **montagnarde** d'un potager localisé au-dessus de 700 m, quelles que soient sa latitude et sa longitude : Briançon, Chamonix ou Pontarlier ne lisent plus le calendrier océanique (US-193 / CA4)
- Revoit les limites entre océanique, continental et méditerranéen sur un tableau de 22 villes de référence : Reims et Troyes passent en continental, Montélimar en méditerranéen (US-193 / CA5)
- Conserve l'altitude de la ville choisie à la création et à la modification du potager, sans rien saisir de plus ; changer de ville met à jour ensemble coordonnées et altitude (US-193 / CA1, CA2)
- Affiche l'altitude retenue avec la zone déduite, au bot comme sur l'écran Plan (« montagnard (déduite de la localisation, 1 326 m) »), et rappelle `/calendrier zone montagnard` quand l'altitude est inconnue (US-193 / CA7, CA8)
- Précise « (choix du jardinier) » quand la zone a été choisie ; ce choix prime toujours sur l'altitude (US-193 / CA6)

### 🔧 Améliorations techniques
- Ajoute le réglage `CALENDRIER_SEUIL_MONTAGNARD_M` (700 par défaut), modifiable sans redéploiement (US-193 / CA4)
- Ajoute `utils/altitude.py` (API d'élévation Open-Meteo, par lots de 100, jamais bloquant) et `tools/renseigner_altitude_potagers.py`, lancé après les migrations en dev, en prod et par `update_dev.ps1` pour les potagers déjà localisés (US-193 / CA3)
- Expose `altitude` dans `GET /potagers`, `GET`/`PATCH /potagers/{id}` et `zone_altitude` dans `GET /plan/calendriers` ; `POST`/`PATCH /potagers` l'acceptent (US-193 / CA1)
- Met à jour la fiche `calendrier-et-zone-climatique.md` du corpus de fonctionnement (US-193 / CA10)

### 💾 Base de données
- Ajoute la colonne `potagers.altitude` (migration_v48, rollback_v48) ; la zone choisie par un jardinier n'est jamais modifiée (US-193 / CA11)
## [v3.68.0] — 2026-09-16

### 🚀 Nouveautés
- Étend la prévision météo du potager de 5 à **14 jours** (température minimale, maximale et temps attendu, avec l'horizon de chaque jour), pour que les conseils de semis et de plantation voient une gelée annoncée la semaine suivante (US-182 / CA1)
- Garde le widget météo servi quand Open-Meteo ne répond pas, à partir de la prévision du jour déjà lue, en indiquant son ancienneté ; sans prévision du jour, l'erreur reste affichée comme avant (US-182 / CA5)

### 🔧 Améliorations techniques
- Ajoute le service `app/services/previsions_meteo.py` : cache en mémoire par localisation arrondie, fuseau et jour, valable une heure (`DUREE_VALIDITE_CACHE`, seule déclaration), partagé entre potagers et membres au même endroit (US-182 / CA2, CA3)
- Ajoute une lecture groupée de plusieurs localisations ou potagers qui n'interroge Open-Meteo qu'une fois pour toutes celles absentes du cache, prête pour le moteur de confiance (US-182 / CA4, US-178)
- Distingue trois issues de lecture — disponible (avec source et âge de la donnée), indisponible, localisation manquante — sans jamais présenter une prévision d'un autre jour comme celle du jour (US-182 / CA5, CA6)
- Journalise chaque appel Open-Meteo sur une ligne structurée (localisation arrondie à ~1 km, jour, issue, durée), échecs en erreur avec leur motif (US-182 / CA7)
- Branche `GET /meteo` sur le cache et ajoute `previsions_etendues`, `age_donnees_secondes` et `source_donnees` à sa réponse, sans retirer ni renommer aucune clé ; le job de 5 h et `/meteo` Telegram restent hors cache (US-182 / CA8)
- Vide le cache météo avant chaque test (`tests/conftest.py`) pour qu'une prévision mise en cache par un test ne soit jamais servie au suivant

## [v3.67.0] — 2026-09-16

### 🔧 Améliorations techniques
- Découpe le bot Telegram monolithique (`bot.py`, 7 000 lignes) en package `app/bot/` de 22 modules par domaine (saisie, godets, pertes, notes, correction, commandes, interprétation, application…), sans changement de comportement
- Ajoute une façade `app.bot` qui expose tous les noms et propage les remplacements d'attributs aux sous-modules, pour que les tests existants continuent de patcher `bot.SessionLocal` ou `bot._do_save_items` sans réécriture
- Déplace l'API dans `app/api/main.py` et la configuration dans `app/config.py` ; `.env.{APP_ENV}` est désormais aussi cherché à la racine du dépôt quand le répertoire courant ne le contient pas
- Range `update_dev.ps1` et `deploy.sh` dans `scripts/`, les vérificateurs Jira dans `tools/`, et retire de la racine `bot_meteo_patch.py`, `config.py.example` et `.coverage` (artefacts de tests désormais ignorés par git)
- Allège `CLAUDE.md` racine de 20 000 à environ 2 400 jetons : les notes de conception par domaine vivent dans `docs/domaines/` (lues à la demande) et des `CLAUDE.md` de sous-dossiers (`app/bot`, `app/services`, `data`, `frontend`, `tests`) sont chargés seulement quand on y travaille
- Ajoute aux agents Developer, QA, Orchestrateur, Analyste-Incident et Patch Notes Writer une section « Efficacité de contexte » (chercher avant de lire, tests ciblés, diffs par fichier)
- Aligne `scripts/deploy.sh` (repli manuel) sur les services réels `potager-prod` / `potager-prod-bot` et le dépôt `assistant-potager`

### ⚠️ Breaking changes
- Le bot se lance par `python -m app.bot` et l'API par `uvicorn app.api.main:app` : les unités systemd de `infra/` sont mises à jour et réinstallées par les workflows de déploiement, aucune action manuelle sur les serveurs
- Le hook git `post-merge` et la documentation appellent `.\scripts\update_dev.ps1` ; tout script local qui invoquait `update_dev.ps1` à la racine doit être adapté
- Un test qui lisait le source de `bot.py` par chemin doit concaténer `bot_module._SOUS_MODULES` ; un patch sur `main.X` devient `app.api.main.X`, sur `config.X` devient `app.config.X`

## [v3.66.0] — 2026-09-16

### 🚀 Nouveautés
- Projette la première récolte d'un **plant acheté** ou d'une culture plantée sans semis connu (ail, fraisier) depuis sa date réelle de plantation : une tomate plantée le 10 mai affiche « 1re récolte attendue entre le 9 et le 29 juillet » sur l'écran Plan (US-177 / CA7)
- Ajoute au calendrier cultural un quatrième délai, **plantation → première récolte**, affiché par `/calendrier <culture>` pour les seules cultures qui se plantent et servi par `GET /cultures/{culture}/calendrier` (US-177 / CA1, CA3, CA6)
- Pré-remplit ce délai pour 8 cultures depuis Wind River Greens — tomate, poivron, aubergine, thym, ail, échalote, pomme de terre, framboise — là où la source compte depuis la plantation, sans jamais le déduire du délai de repiquage (US-177 / CA2)
- Permet de le corriger pour son seul potager avec `/calendrier duree tomate plantation-recolte 60-80`, correction qu'aucun rejeu de l'import n'écrase (US-177 / CA4)
- Comprend la dictée « délai entre la plantation et la récolte des tomates : 60 à 80 jours » sans la confondre avec le délai avant plantation ni avec une période de plantation (US-177 / CA5)

### 🔧 Améliorations techniques
- Écrit la priorité semis / plantation à un seul endroit, `recalage_calendrier.ancrer_serie` : le semis reste la référence dès qu'il existe, et un semis sans délai n'emprunte jamais celui de la plantation (US-177 / CA8)
- Ajoute la quatrième étape au gabarit `calendrier_redaction_interne.json`, livrée vide, et documente sa provenance dans `wind_river_greens/SOURCE.md` (US-177 / CA2)
- Met à jour la fiche d'aide `calendrier-et-zone-climatique.md`, qui annonçait qu'un plant acheté n'était jamais projeté (US-099 / CA9)

### 💾 Base de données
- Ajoute l'étape `plantation_recolte` à `duree_culturale` sans migration : la colonne `etape` n'a pas de contrainte de vocabulaire (arbitrage de migration_v46) et le nom tient dans son `VARCHAR(20)` (US-177)

## [v3.65.0] — 2026-09-15

### 🚀 Nouveautés
- Recale sur l'écran Plan la frise d'une culture déjà semée sur sa date réelle de semis : levée et première récolte attendues se calculent depuis ce semis et les durées du référentiel, plus depuis la période conseillée (US-070 / CA1, CA2)
- Retrouve l'origine d'une culture plantée par le chaînage semis → godet → plantation, et avance ou retarde la récolte attendue quand la plantation sort du délai de repiquage conseillé (US-070 / CA1, CA4)
- Affiche à côté de la famille le nombre de jours avant la première récolte attendue, en fourchette quand le délai en est une, et « récolte attendue il y a N jours, aucune récolte notée » quand elle est dépassée (US-070 / CA3, CA12)
- Ajoute à la frise l'état « en croissance », entre la levée et la première récolte, dans une teinte réservée cerclée de vert et nommé dans la légende dès qu'une tuile l'affiche (US-070 / CA7)
- Bascule sur le réel dès qu'une récolte est notée : récolte terminale pour une culture végétative, étalée jusqu'à la fin de la période conseillée pour une reproductrice (US-070 / CA5, CA6)
- Suit le plus ancien de plusieurs semis d'une même culture dans la parcelle, signale les autres séries sans jamais faire de moyenne, et rappelle ce qui reste de la période de semis pour en lancer une autre (US-070 / CA9, CA10)
- Replace toute la projection à la date de référence choisie, événements postérieurs ignorés (US-070 / CA8)

### 🔧 Améliorations techniques
- Ajoute `app/services/recalage_calendrier.py`, seul point de projection, en lecture seule : aucun événement, stock ni statistique n'est modifié (US-070 / CA13)
- Enrichit `GET /plan/calendriers` d'un paramètre `date_ref` et d'un bloc `projections` par parcelle × culture × variété, sans changer les champs existants (US-070)
- Étend `MonthStrip` d'une propriété `croissance` et `MonthStripLegend` d'`avecCroissance`, rétrocompatibles pour les autres écrans (US-070)
- Met à jour la fiche d'aide `calendrier-et-zone-climatique.md` d'une section « Savoir où en est une culture déjà semée », et le corpus de mesure de deux questions (US-099 / CA9)

### ⚠️ Breaking changes
- Ne recale pas, et garde donc la frise conseillée, pour une plantation sans semis retrouvé, un semis sans filière connue ou une culture sans durée semis → récolte chiffrée — c'est le cas de la tomate et du poivron tant qu'US-177 n'est pas livrée

## [v3.64.0] — 2026-09-15

### 🚀 Nouveautés
- Affiche sur l'écran Plan le **calendrier réel de ton potager** : la frise de chaque culture lit désormais les périodes de sa zone climatique et tient compte des corrections faites au bot, visibles au prochain chargement de l'écran (US-176 / CA1, CA2)
- Distingue sur la frise les quatre phases du référentiel — **semis en pépinière, semis en pleine terre, plantation, récolte** — chacune dans sa couleur, et affiche la durée semis → première récolte en fourchette (« 70 à 90 jours ») ou en tiret (US-176 / CA3, CA4)
- Tranche par une règle unique quand deux phases tombent le même mois (le concombre, semé en place ou planté en mai) : la couleur montre le geste le plus avancé, et le libellé du mois nomme toutes ses phases (US-176 / CA3bis)
- Ajoute au calendrier cultural une **période de plantation** par zone climatique, lue dans Wind River Greens pour 16 cultures (tomate, poivron, aubergine, choux, cucurbitacées, aromatiques, capucine, fraise) et jamais déduite du semis en pépinière : `/calendrier fenetre tomate plantation mai-juin` la corrige, et `/calendrier tomate` l'affiche, vide comprise (US-068 / CA17 à CA24, CA27)
- Comprend la plantation à la dictée, tranchée par la valeur : « plantation des poireaux : juin-juillet » corrige la période, « délai avant plantation des tomates : 42 à 56 jours » corrige le délai — une phrase dont la valeur ne tranche pas n'est pas devinée (US-068 / CA29)
- Nomme sur la tuile un itinéraire autre que « standard » (« culture d'hiver ») plutôt que de fusionner plusieurs calendriers (US-176 / CA5)
- Indique une seule fois, sous les cultures, la zone climatique retenue et son origine — choisie, déduite de la localisation ou par défaut — avec la commande pour la changer, ainsi que l'attribution de la source du calendrier (US-176 / CA8, CA9)
- Garde la famille botanique affichée même pour une culture sans calendrier (US-176 / CA7)

### ⚠️ Breaking changes
- Remplace la bande « plantation » générique de la table provisoire par celle du référentiel : sans période de plantation connue pour la zone (courgette, poireau, laitue, ail…), aucun mois n'est coloré en plantation (US-176 / CA3)
- Change la couleur du **semis en pleine terre** (violet) : le vert revient à la plantation, comme sur la maquette (US-176 / CA3bis)
- Laisse **neutres** les frises des cultures sans calendrier pour la zone du potager (ail, échalote, pomme de terre, fraise, framboise, épinard, céleri…) que la table provisoire couvrait : aucune période n'est inventée, elles se complètent au bot avec `/calendrier fenetre` (US-176 / CA6)

### 🔧 Améliorations techniques
- Ajoute `GET /plan/calendriers?culture=…` et `calendrier_cultural.calendriers_du_plan` : le calendrier de toutes les cultures de l'écran en une seule lecture groupée, attendue avant l'affichage pour éviter tout clignotement (US-176 / CA11)
- Garde l'écran Plan utilisable si cette lecture échoue : parcelles, cultures et familles s'affichent, les frises passent en mode dégradé sans valeur de repli (US-176 / CA12)
- Supprime la table de calendrier provisoire de `frontend/src/lib/calendrier.js`, soldée par US-176 et non par US-068 comme annoncé ; `ANALYSE_REFONTE_UI_WEB_2026.md` §5.10 et le CA11 d'US-060 sont mis à jour (US-176 / CA13)
- Fait évoluer `MonthStrip` de façon rétrocompatible (props `pepiniere` / `pleineTerre` / `plantation`, légende `variante="referentiel"` dérivée de `PHASES_REFERENTIEL`) : l'aperçu du design system s'affiche à l'identique (US-176 / CA14)
- Ajoute à la fiche d'aide `calendrier-et-zone-climatique.md` une section sur la frise de l'écran Plan, avec deux questions de mesure, puis la plantation et la règle de priorité (US-176 / CA15, US-068 / CA30, US-099 / CA9)
- Lit `outdoor_transplant_*` dans l'adaptateur Wind River Greens avec les règles de rejet transposées et un signalement, sans correction, des plantations incohérentes avec le semis et le délai de repiquage ; manifeste régénéré : 336 fenêtres dont 64 de plantation (US-068 / CA21 à CA24, CA26)
- Étend le gabarit `calendrier_redaction_interne.json` à 106 cultures, avec une case `plantation` par zone, toujours livré vide (US-068 / CA25)
- Aucune migration : `fenetre_culturale.phase` accueille la quatrième phase telle quelle ; en production, rejouer `python tools/importer_referentiel.py data/referentiel/wind_river_attributs.json` (US-068 / CA17)

## [v3.63.0] — 2026-09-14

### 🚀 Nouveautés
- Retient la **filière de chaque semis** — en pépinière, hors sol pour être repiqué, ou directement en pleine terre — dès qu'elle est dite : « semé 50 graines de tomate cerise en pépinière », « semé des carottes en place », « semis direct de haricots » (US-069 / CA1, CA2)
- **Propose** la filière la plus probable quand la phrase ne la dit pas — parcelle déclarée pépinière, ou calendrier de la culture qui ne connaît qu'une seule façon de la semer — et l'adopte d'un seul appui sur « Confirmer » ; un bouton la remplace par l'autre ou enregistre « sans préciser », dans le même geste (US-069 / CA3)
- Enregistre un semis **sans filière** plutôt que de le ranger au hasard quand rien ne permet de trancher, et ne pose aucune question sur une dictée de plusieurs gestes (US-069 / CA3, CA9)
- Permet de **corriger la filière après coup** depuis `/corriger` : « non, c'était en pépinière » se lit sans appel au modèle, et reste donc possible quand l'IA est indisponible (US-069 / CA4)
- Ajoute à `/stats` un bloc **« Semis par filière »** pour la saison : trois totaux par culture — en pépinière, en pleine terre, et sans contexte, ce dernier affiché plutôt que passé sous silence (US-069 / CA6)

### 🔧 Améliorations techniques
- Centralise la reconnaissance, la proposition, le décompte et la fenêtre applicable dans `app/services/contexte_semis.py` ; `fenetre_conseillee` rend la fenêtre de semis du calendrier qui correspond à la filière, sans jamais emprunter celle de l'autre — c'est l'ancrage qu'utilisera le recalage d'US-070 (US-069 / CA7)
- Lit la filière dans la grammaire déterministe : « semé 50 graines de tomate en pépinière » s'enregistre toujours à zéro jeton, au lieu de repartir au modèle pour deux mots non attribués (US-069 / CA2, US-094)
- Garantit l'absence de régression sur le stock : la filière ne pilote **aucun** calcul, qui continue de dépendre de la parcelle déclarée pépinière — un test compare le stock avec et sans filière renseignée (US-069 / CA8)
- Ajoute la clé `semis_par_contexte` à `GET /stats`, sans modifier aucune clé existante (US-069 / CA6)
- Met à jour les fiches d'aide `semis-godet-plantation.md`, `statistiques-et-bilans.md` et `journal-et-corrections.md`, avec deux questions de mesure servies par la nouvelle section (US-069, US-099 / CA9)
- Supprime l'ancienne US non numérotée `US_Distinguer_semis_pepiniere_pleine_terre.md`, remplacée par US-069

### 💾 Base de données
- `migration_v47.sql` — ajoute `evenements.contexte_semis` (nullable) avec une contrainte « seul un semis en porte un », et reprend l'existant sans supposition : un semis suivi d'une mise en godet chaînée devient « pépinière », tous les autres restent sans contexte, jamais présumés en pleine terre. Rejouable, n'écrase aucune correction ; la requête de reprise est exécutée telle quelle par les tests. Rollback : `rollback_v47.sql` (US-069 / CA1, CA5)

## [v3.62.0] — 2026-09-13

### 🚀 Nouveautés
- Ajoute le **calendrier cultural** d'une culture : mois conseillés pour semer en pépinière, semer en pleine terre et récolter, plus les délais de levée, de première récolte et de repiquage — lu à zéro jeton avec `/calendrier <culture>` (US-068)
- Distingue **plusieurs itinéraires** pour une même culture (« culture précoce », « culture d'hiver »), chacun avec ses périodes et ses délais ; une culture sans itinéraire nommé en porte un implicite, sans aucune saisie exigée (US-068 / CA1)
- Décline les périodes par **zone climatique** (océanique, continental, méditerranéen, montagnard) et garde les délais communs à toutes les zones, parce qu'ils tiennent à la plante et non au climat (US-068 / CA6)
- Propose la zone du potager **d'après sa localisation**, sans jamais supposer « montagnard » faute d'altitude, et la laisse choisir au jardinier — `/calendrier zone méditerranéen`, ou `auto` pour revenir à la localisation. La réponse dit toujours si la zone est choisie, déduite ou appliquée par défaut (US-068 / CA7, CA8)
- Permet de **corriger une période ou un délai depuis le bot**, en rappelant l'ancienne et la nouvelle valeur ; la correction ne vaut que pour le potager où elle est faite (US-068 / CA10, CA11)
- Rend le calendrier **dictable** : « quand semer les tomates ? », « passe mon potager en zone méditerranéenne », « délai de levée des carottes : 14 à 21 jours » — alors que « quand ai-je semé les tomates ? » reste une question sur le journal du potager (US-068, US-172)
- Expose `GET /cultures/{culture}/calendrier` et la zone climatique dans `GET/PATCH /potagers`, forme de lecture qu'utiliseront l'écran Plan, le recalage sur les semis réels et la vue Cultures (US-068, US-060, US-070)

### 🔧 Améliorations techniques
- N'invente **jamais** une période ni un délai : aucune fenêtre empruntée à une zone voisine, aucune durée moyenne, aucune date calculée — sans donnée, la frise reste vide et la durée s'affiche « — » (US-068 / CA4, CA13)
- Pré-remplit les **durées** depuis Wind River Greens (CC BY 4.0, déjà au socle) par règles fermées : levée, récolte **seulement en semis en place** (la source compte depuis la plantation pour ce qui est élevé à l'abri), repiquage depuis la consigne de mise à l'abri — 12 durées sur 8 cultures, l'ail et la blette écartés avec leur motif (US-068 / CA9)
- Pré-remplit les **fenêtres** de semis et de récolte depuis le calendrier de la même source (`planting_calendar.csv`, identique au tag `v1.0.0`) — 272 fenêtres et 45 durées sur **32 cultures** de la configuration (salade comprise, qui reçoit le calendrier de la laitue) et 4 zones. La source étant en zones USDA, chaque zone climatique lit la zone USDA dont le printemps démarre au même moment (océanique ← 7, continental ← 6, méditerranéen ← 8, montagnard ← 4) : une correspondance **déclarée et à valider**, pas une équivalence de rusticité (US-068 / CA9)
- Écarte ce que ce calendrier ne permet pas d'affirmer, par six règles fermées : il est un gabarit par catégorie et ne connaît que le printemps, se contredit sur l'ail (planté à l'automne selon ses propres fiches, semé en mars-mai selon son calendrier), met le fenouil en pépinière quand ses fiches disent « semis direct », et produit des récoltes « de décembre à novembre » — rejetées comme artefacts. Restent sans calendrier, à compléter au bot : ce qui se plante (ail, échalote, pomme de terre, fraise, framboise), ce que la source décrit par moins de trois variétés (mâche, épinard, roquette, blette, céleri…) et ce qu'elle ne contient pas (fève, asperge, rhubarbe) (US-068 / CA9, CA13)
- Signale au compte rendu les dix calendriers **incomplets** — choux, radis, navet, laitue, poireau… — dont les fiches mêmes de la source mentionnent un semis de fin d'été ou d'automne que son calendrier ignore (US-068 / CA9)
- Livre le gabarit de rédaction interne **vide** (`calendrier_redaction_interne.json`) pour ce que la source ne couvre pas : les calendriers de semis du commerce sont des œuvres protégées, et aucun chiffre agronomique n'est produit par un modèle de langage (US-068 / CA9)
- Garantit **par construction** qu'un import n'écrase aucune correction : l'import n'écrit que le calendrier partagé, une correction crée une copie propre au potager qui le remplace pour lui seul (US-068 / CA9, CA11)
- Ajoute au corpus « fonctionnement de l'application » la fiche `calendrier-et-zone-climatique.md` et le domaine d'aide `/help calendrier`, avec 8 questions de mesure servies en tête ; la question témoin « sans fiche » devient « c'est quoi la lune rousse ? », « calendrier » étant désormais couvert (US-068, US-099 / CA9)
- Couvre la purge d'un potager supprimé : ses calendriers personnalisés partent avec lui, le calendrier partagé n'est pas touché (US-068, US-084)
- Trace les trois nouvelles tables dans le registre des sources, pour qu'une source retirée se liste en une requête (US-068, US-166 / CA4)

### 💾 Base de données
- `migration_v46.sql` — crée `itineraire_cultural`, `fenetre_culturale` (une par itinéraire, zone et phase, au mois) et `duree_culturale` (en jours ou mention libre, CHECK « l'un ou l'autre »), toutes trois sous RLS avec la convention `potager_id NULL = partagé`, et ajoute `potagers.zone_climatique` (nullable, choix du jardinier seulement). Aucune ligne de calendrier semée, aucun backfill de zone. Vérifiée sur PostgreSQL : application, rollback et rejeu idempotent. Rollback : `rollback_v46.sql` (US-068)

## [v3.61.0] — 2026-09-10

### 🚀 Nouveautés
- Propose des **pistes quand tu décris ce que tu vois**, avec tes mots : « mes pieds de tomates ont des taches marron sur les feuilles du bas qui remontent » reçoit deux ou trois hypothèses ordonnées au lieu d'un silence ou d'une généralité (US-165)
- Formule toujours une piste comme une **évocation, jamais comme une certitude** — « cela peut évoquer », jamais « c'est ». C'est le risque le plus élevé de tout l'épic : un jardinier qui traite sur une suspicion fausse a perdu plus que si l'application s'était tue (US-165 / CA4)
- Ne propose que ce qui **attaque réellement cette culture** : un mildiou de la pomme de terre n'est jamais proposé sur une carotte, et « des traits orange qui partent en poussière » évoque la rouille des alliacées sur l'ail, celle du haricot sur le haricot, celle de l'asperge sur l'asperge — un seul symptôme, trois pistes différentes (US-165 / CA3, CA14)
- Dit **honnêtement qu'elle ne sait pas** plutôt que de rapprocher au hasard, et distingue trois ignorances qu'il serait trompeur de confondre : la culture qu'elle ne connaît pas, le symptôme qu'elle ne reconnaît pas, et le symptôme reconnu dont aucune piste n'est rattachée à cette culture (US-165 / CA8)
- Annonce qu'une piste est **seule** quand le référentiel n'en connaît qu'une : une hypothèse unique se lit comme une conclusion, quelle que soit la prudence de la formulation qui l'entoure (US-165 / CA5)
- Ne consomme **aucun jeton** : le pré-diagnostic est une recherche plein texte suivie de jointures, mesurée à 3 ms. Le modèle n'intervient qu'à l'étage au-dessus, pour le diagnostic multi-facteurs qui reste à venir (US-165 / CA9)
- Livre **44 symptômes** dérivés des fiches d'agronomie déjà versionnées, avec pour chacun les deux registres — celui du jardinier (« poudre blanche », « cul noir », « des bestioles ») et celui de l'agronome (« oïdium », « nécrose apicale », « puceron ») (US-165 / CA1)

### 🔧 Améliorations techniques
- **Mesure du CA11, sur le référentiel réellement livré** : 19/19 des entrées du périmètre v1 trouvent la bonne piste dans les trois premières (18 en première position), et 25/25 des entrées hors périmètre reçoivent un refus explicite ou une piste juste — jamais un rapprochement forcé. Les deux assiettes sont mesurées SÉPARÉMENT : les confondre plafonnerait mécaniquement le taux sous les 80 % et ferait échouer l'US pour une raison de découpage (US-165 / CA11, CA12)
- **Au-dessus du seuil, la question du moteur vectoriel reste donc fermée.** L'arbitrage de l'US se vérifie : le problème n'était pas la faiblesse de la recherche lexicale, c'était que les fiches sont écrites en vocabulaire technique et les questions posées en vocabulaire courant. Écrire les deux dans la colonne de synonymes coûte quelques minutes par symptôme, là où le vectoriel coûte une infrastructure (US-165 / CA13)
- Le poids d'une piste **ne sort jamais du service** : `Piste` ne porte aucun champ de plausibilité, et c'est cette absence — pas une consigne de rendu — qui empêche qu'un pourcentage soit un jour affiché comme une probabilité mesurée (US-165 / CA2)
- La formulation prudente vit à **un seul endroit** (`prediagnostic.FORMULE_EVOCATION`), concaténée par les gabarits : une prudence répartie sur plusieurs textes s'érode à la première reformulation, et un test refuse toute tournure affirmative dans les 44 réponses du corpus (US-165 / CA4)
- Le score de la recherche lexicale est désormais **partagé** avec le socle de connaissance (`connaissance.score_lexical`) au lieu d'être réécrit. La première version, propre à cette US, punissait exactement ce que le CA1 demande d'encourager : une liste de synonymes riche faisait chuter le score, et « mes tomates ont le cul noir » passait sous le seuil alors que le symptôme portait « cul noir » en toutes lettres (US-165 / CA9)
- La question d'INVENTAIRE (« qu'est-ce qui attaque mes poireaux ») garde la priorité sur la DESCRIPTION (« mes tomates ont des taches marron »), par l'ordre des familles et non par une seconde liste de motifs. Prix connu et mesuré : deux formulations du corpus reçoivent l'inventaire plutôt qu'un pré-diagnostic, aucune du périmètre v1 (US-165, US-173)
- La garde d'exécution du catalogue couvre les deux nouvelles tables : une lecture sans filtre `potager_id` est refusée **à l'exécution**, pas signalée en revue de code (US-165, US-096 / CA11)
- Aucune fiche du corpus `doc_app` ne devient fausse : aucune des treize ne décrit ce qui se passe quand un symptôme est décrit, la table de relecture d'US-099 a été parcourue avant livraison (US-165, US-099 / CA9)
- Ajoute `python tools/mesurer_prediagnostic.py`, qui publie les deux assiettes, la latence et le cas de désambiguïsation — et rappelle de lui-même que la mesure SQLite ne décide de rien tant qu'elle n'a pas été rejouée contre PostgreSQL (US-165 / CA13)

### 💾 Base de données
- `migration_v45.sql` — crée `symptome` (libellé, organe, synonymes, vecteur plein texte avec index GIN) et `symptome_bioagresseur` (arête pondérée), toutes deux sous RLS. **Aucune colonne de culture sur le symptôme** : un symptôme n'appartient à aucune culture, c'est le croisement avec `culture_bioagresseur` qui décide de la piste — une colonne `culture_id` aurait dupliqué chaque symptôme par culture et rendu la désambiguïsation du CA14 structurellement impossible. Aucune colonne de produit ni de dosage non plus, même garantie que `migration_v43`. Rollback : `rollback_v45.sql` (US-165 / CA1, CA2, CA7)
- Ajoute les blocs `symptomes` et `symptomes_bioagresseurs` au manifeste de référentiel, et `data/referentiel/symptomes_redaction_interne.json` : 23 identités qui manquaient (surtout des causes abiotiques, que les sources phytosanitaires ne recensent pas et qui sont pourtant la moitié de ce que voit un amateur), 74 arêtes de culture, 44 symptômes et 103 suspicions pondérées (US-165)

## [v3.60.0] — 2026-09-09

### 🚀 Nouveautés
- Rend **toutes** les notes écrites sur une culture ou une parcelle, de la plus récente à la plus ancienne, quand la question la nomme : « qu'avais-je noté sur mes tomates ? » lit le carnet exactement, à zéro jeton et sans appel au modèle. Cette question ne demandait aucune ressemblance — elle demandait tout ce qui avait été écrit (US-141)
- Présente un **carnet volumineux par repères de temps** plutôt que par un défilement : par année quand les notes s'étalent sur plusieurs, par saison du jardin quand elles tiennent dans une seule, suivis des plus récentes citées en entier. Les saisons sont celles du potager — mars-mai, juin-août, sept-nov, déc-fév — et non les trimestres du calendrier (US-141)
- Ouvre une période en la nommant dans la question : « mes notes sur la tomate en 2025 », « qu'avais-je noté sur les courges ce printemps ? ». La réponse propose elle-même la période la plus fournie, dans une formulation qu'elle sait relire (US-141)

### 🐛 Corrections
- N'affiche plus **une seule note quand trois répondaient**. Relevé le 09/09/2026 sur le potager 1 : « qu'avais je noté sur mes tomates ? » retrouvait bien les trois notes attendues (evenement-472, 355 et 363 ; score 0,733 ; issue=servi) et n'en montrait qu'une — la restitution ne gardait qu'un bloc par registre, et les deux autres étaient trouvées puis jetées. Une note trouvée puis tue est pire qu'une note non trouvée : le jardinier en conclut qu'il n'avait rien écrit (US-141 / CA5)
- « comment ajouter une note ? » n'ouvre plus la saisie guidée à la place d'une réponse. Relevé le 09/09/2026 : le mot-clé de déclenchement du flux (« ajouter une note ») matchait aussi bien dans la question que dans la commande, sans distinguer l'une de l'autre — même défaut, corrigé au même titre, que celui déjà refermé sur les commandes dictées (US-172 / CA2) (US-038)

### 🔧 Améliorations techniques
- Le périmètre de « ce qu'est une note » reste défini au seul endroit qui l'indexe (`memoire_potager.est_memorisable`) : le nouveau chemin SQL l'importe au lieu de le réécrire, et un test compare les deux inventaires. Deux définitions divergentes feraient différer la liste et la recherche sur le même carnet, sans qu'aucune ne paraisse fausse (US-141)
- Le motif de rappel du routeur est désormais **partagé** avec le catalogue de réponses chiffrées au lieu d'y être recopié : deux définitions de « question de rappel » produiraient une question routée vers un catalogue qui ne la reconnaîtrait plus, donc une cascade qui tourne à vide sans rien dans le journal pour le dire (US-141)
- Le corps d'une note ne traverse plus le remplissage de gabarit, qui renormalisait sa ponctuation — une note vaut par ce qu'elle dit exactement (US-141)
- Le texte libre d'une note est échappé avant d'atteindre Telegram : un `*` ou un `[` dans une note faisait échouer le rendu, donc perdait la réponse entière et pas seulement sa mise en forme (US-141)

## [v3.59.0] — 2026-09-08

### 🚀 Nouveautés
- Pilote **toute l'application en une phrase** : « crée la parcelle PlancheTomate », « la serre est une pépinière », « montre-moi le bilan des tomates », « passe sur le potager de la maison » sont comprises et exécutées, sans avoir à retenir la commande exacte, l'ordre de ses arguments ni le vocabulaire attendu pour ses valeurs (US-172)
- Couvre les **24 commandes du bot** : 18 sont dictables (31 formes avec leurs sous-commandes), 1 est un alias de sa cible canonique, et 5 sont écartées sur une décision motivée — `/ask`, `/start`, `/lier`, `/delier`, `/version` restent pleinement utilisables à la main (US-172 / CA7, CA8)
- Distingue **vouloir faire de demander comment faire** : « comment supprimer une parcelle ? » reçoit une explication du socle de connaissance, « supprime la parcelle du fond » agit. Répondre par une notice à quelqu'un qui vient de demander l'action était la non-réponse la plus agaçante du compagnon (US-172 / CA2)
- Relit **toute valeur chiffrée avant de l'écrire**, en chiffres et en toutes lettres avec son unité : « profondeur 1 » et « profondeur 10 » ne s'entendent pas à la dictée, et la seconde écrirait une donnée fausse dans un référentiel partagé (US-172 / CA11)
- Complète un argument manquant au lieu d'échouer : « note une association entre la carotte et l'aneth » enchaîne sur les valeurs possibles en boutons, plutôt que de renvoyer un message d'usage (US-172 / CA13)
- Propose de **créer la parcelle manquante dans la foulée du geste** : « j'ai planté 3 pieds de tomate sur PlancheTomate » propose de créer la planche et d'enregistrer la plantation, sans faire redicter la phrase (US-172 / CA19)
- Accepte `/potager <nom>` pour basculer directement sur un potager nommé — la commande tapée strictement équivalente à « passe sur le potager de la maison », sans quoi la phrase aurait dû réimplémenter la bascule (US-172 / CA9)
- Reconnaît **100 % des 109 formulations du corpus sans aucun appel au modèle**, donc à zéro jeton : le modèle n'intervient qu'en repli, et sous contrainte fermée (US-172 / CA3, CA16, CA17)

### 🐛 Corrections
- Ne prend plus « supprimer la parcelle nord » pour « annuler ma dernière saisie » : le raccourci par mot-clé effaçait le dernier événement enregistré, ce qui n'était ni ce que le jardinier avait demandé, ni réparable d'un geste (US-172 / CA16)
- Refuse d'exécuter une commande destructrice sur un **nom approchant** : « supprime la parcelle planche nord-est » ne supprime pas « Planche Nord ». Le rapprochement à deux lettres près est le bon comportement pour rattacher un geste, le mauvais pour supprimer — le nom voisin est désormais proposé, jamais substitué (US-172 / CA12)
- Répond enfin à une **question dictée** au lieu d'y obéir : « comment supprimer une parcelle ? » était lue par le canal vocal comme l'intent SUPPRIMER, et le bot proposait d'effacer le dernier geste enregistré. Ce canal était resté sur les seuls intents de `parse_message`, qui ne connaissent ni le socle de connaissance ni la mémoire du potager — la même phrase TAPÉE recevait pourtant l'explication depuis US-170 (US-172 / CA2, CA5)
- Permet de **recréer une parcelle supprimée** : son nom restait en base (la suppression est logique, pour que les gestes passés gardent trace du lieu), ce qui bloquait la recréation — pendant que `/plan` et `/parcelle lister`, qui filtrent les parcelles actives, ne la montraient plus. La planche était à la fois invisible et incréable, sans un message pour l'expliquer. La recréer la remet en service ; ses anciens gestes restent « non localisés », comme la suppression l'avait décidé (US-172, US-009)
- Ne colle plus un morceau de la superficie au nom dicté : « crée la parcelle planche tomate 12 m² » donnait le nom « planche tomate 12 ». Le nom est désormais lu comme ce qui **précède** la première annotation, par ses bornes et non par une longueur calculée sur une chaîne déjà modifiée (US-172)
- Ne coupe plus une superficie sur sa **virgule décimale** : « 8,5 m² » était découpé en deux annotations et enregistré comme 5 m². Une valeur fausse écrite sans que rien ne le signale, exactement ce que la relecture du CA11 doit empêcher (US-172 / CA11)
- Renonce à trancher, et laisse le modèle lire la phrase, quand une direction est collée à une superficie — « planche tomate sud 12 m² » : rien ne dit si « sud » ferme le nom ou annonce l'exposition, et « Planche Sud » est un nom de parcelle courant. Isolée par une virgule ou présentée par un mot (« exposée sud »), elle ne pose plus de question et reste traitée sans jeton (US-172 / CA3, CA4)
- Refuse une action d'écriture à un membre en **lecture seule** sur `/parcelle`, `/culture`, `/association` et `/bioagresseur` : ces commandes n'appelaient aucun garde de rôle, et un lecteur pouvait renommer ou supprimer une parcelle. Le garde est posé dans le handler, donc traversé par la commande tapée comme par la commande dictée (US-172 / CA14, US-047)

### 🔧 Améliorations techniques
- Dérive le catalogue de l'interpréteur des commandes **réellement enregistrées** par le bot, à côté de celui du menu d'US-171 : il n'existe pas de seconde liste de commandes tenue à la main (US-172 / CA6)
- Arme un **test de parité** qui échoue tant qu'une commande ajoutée au bot n'est ni dictable, ni alias, ni exclue et motivée — et tant qu'une commande dictable ne déclare pas la forme de ses arguments, leur unité et leur vocabulaire fermé. C'est ce test, et non la vigilance, qui empêche l'écart de se recreuser (US-172 / CA7)
- Lit les vocabulaires fermés aux services qui les **valident déjà** plutôt que de les recopier : l'interpréteur ne peut pas proposer une valeur que le point d'écriture refuserait, et une valeur ajoutée devient dictable sans une ligne de plus (US-172 / CA6)
- Exécute une commande dictée via le handler **retrouvé par introspection**, garde de liaison compris : même service, mêmes contrôles, mêmes messages, mêmes claviers. Aucune table de correspondance nom → fonction, qui divergerait au premier renommage (US-172 / CA9, CA14)
- Contraint le repli modèle à trois refus sans tolérance : commande hors catalogue, valeur hors vocabulaire fermé, argument absent de la phrase. Le dernier est ce qui empêche une parcelle que personne n'a nommée d'être proposée à la suppression (US-172 / CA4)
- Expose l'étage des RÈGLES du routeur seul (`routeur.classer_par_regles`) pour le canal vocal : consulter la cascade entière y aurait coûté un appel de classification sur tout ce que les règles ne tranchent pas, alors que `parse_message` classe et parse déjà en un seul appel. Une règle qui tranche évite l'erreur, une règle qui se tait laisse la main — « supprime ma dernière saisie » continue donc d'annuler le dernier geste (US-172 / CA5, CA22)
- Ajoute un garde d'**ouverture interrogative** sur les règles qui lisent une phrase déclarative pour écrire : sans lui, « qu'est-ce qui attaque mes poireaux ? » — servie par gabarit à zéro jeton depuis US-173 — se transformait en écriture au référentiel (US-172 / CA22)
- Conserve le signe moins d'une valeur dictée : le trait d'union est ramené à une espace pour que « montre-moi » et « montre moi » se comportent à l'identique, ce qui transformait « -2 °C » en « 2 °C » au référentiel partagé (US-172 / CA11)
- Réutilise la résolution de dates d'US-094 pour « le plan au 1er mai » : aucune seconde règle de datation dans le projet (US-172)
- Journalise chaque interprétation — nature, commande, sous-commande, origine, confiance, latence, issue — dans les colonnes d'observabilité de routage. C'est `issue_interpretation` qui dira quelles formulations le jardinier refuse ou abandonne, donc lesquelles enrichir ensuite (US-172 / CA18)
- Verse au corpus `doc_app` ce que cette US rend faux ou incomplet : deux sections neuves sur le pilotage par la phrase et sur ce qui est relu avant écriture, et la mention de la dictée dans les procédures de renommage, de suppression, de déclaration de pépinière et de correction (US-172, US-099 / CA9)

### 💾 Base de données
- `migration_v44.sql` — ajoute `commande_interpretee` et `issue_interpretation` à `routage_logs`, nullables et idempotentes. Détourner `issue_savoir` pour y loger l'issue d'une validation de commande aurait rendu illisibles deux mesures à la fois, celle du socle de connaissance et celle de l'interpréteur. Rollback : `rollback_v44.sql` (US-172 / CA18)

## [v3.58.0] — 2026-09-08

### 🚀 Nouveautés
- Se souvient de **ton** potager : les observations et notes libres écrites au fil des saisons se retrouvent en langage naturel — « qu'avais-je noté sur la parcelle nord l'an dernier ? » — au lieu de se chercher par filtre et par date (US-141)
- Restitue une note avec sa **date** et sa **parcelle**, puis son texte entre guillemets, tel qu'il a été écrit : jamais reformulé, jamais résumé. Un résumé produit par un modèle ferait perdre à la note sa valeur de preuve, qui est toute sa raison d'être (US-141 / CA5)
- Distingue explicitement les deux registres quand une réponse mêle les deux : « ce que tu avais noté » d'un côté, « en général » de l'autre, jamais fondus en une phrase — les confondre reviendrait à faire dire au jardinier ce qu'il n'a pas dit (US-141 / CA6)
- Indexe une note **à l'instant où elle est enregistrée** : aucune action du jardinier, aucun délai, aucune commande à lancer (US-141 / CA2)
- Ne consomme **aucun jeton** en lecture : retrouver et citer une note est une citation, pas une génération (US-141 / CA7)
- Reconnaît la question de mémoire pour ce qu'elle est — « qu'avais-je noté sur… », « que disait ma note sur… », « mes notes sur… » —, y compris **dictée sans point d'interrogation**, où elle s'enregistrait sinon dans le journal : « noter » est une variante du geste « observation » (US-141 / CA5)

### 🐛 Corrections
- N'indexe plus les **bulletins météo quotidiens** dans la mémoire du potager : le job météo enregistre son relevé comme une observation, techniquement une note mais que personne n'a écrite. Sur une base réelle, ils étaient largement majoritaires et noyaient les vraies notes sous des relevés de température (US-141)
- Cherche une question de mémoire **dans la mémoire seule**, et non dans tout le corpus : « qu'ai-je noté sur les tomates ? » rendait trois fiches d'agronomie sur la tomate et pas une seule note. Le corpus général est bien plus vaste que la mémoire d'un potager, et bien plus riche du vocabulaire même de la question — il remporte le classement à tous les coups, et aucun réglage de score n'y change rien (US-141 / CA5)
- Reconnaît « qu'est-ce que j'ai noté ? » — le passé composé, et non le plus-que-parfait — sans capter pour autant « j'ai noté que le sol est sec », qui reste une saisie. Les mots sont les mêmes : seule l'ouverture interrogative les sépare, comme pour les questions dictées d'US-173 (US-141 / CA5)
- Ne mémorise plus, et ne sert plus, de réponse figée pour une question de mémoire : « je ne trouve aucune note enregistrée » avait été mémorisé en savoir **partagé entre tous les potagers** et servi ensuite à coût nul, sans qu'aucune recherche n'ait lieu — y compris aux potagers qui avaient des notes. Les entrées déjà écrites cessent d'être servies et expirent d'elles-mêmes (US-141 / CA9)

### 🔧 Améliorations techniques
- Pose l'isolation de la mémoire comme propriété de la **requête** et non des seules données : la famille `memoire_potager` est exclue de la clause de savoir partagé, et n'est servie que sur l'égalité du potager courant. Un fragment de cette famille resterait inatteignable même s'il naissait un jour sans potager (US-141 / CA8)
- Refuse à l'écriture tout document de mémoire sans potager, au seul point d'écriture de la table — l'invariant vaut donc de tout chemin d'écriture, y compris de ceux qui n'existent pas encore (US-141 / CA1)
- Branche l'indexation là où l'invalidation de cache est déjà branchée, et nulle part ailleurs : il n'existe qu'un seul endroit dans l'application où « une observation vient de changer » (US-141)
- Fait qu'un échec d'indexation ne fasse jamais échouer l'enregistrement d'une note : perdre une note serait irréparable, perdre son index ne coûte qu'une reprise (US-141)
- Retire de la mémoire toute note supprimée, corrigée, ou qui cesse d'être une note — et réindexe celles dont la parcelle a été renommée, déplacée ou supprimée : aucune mémoire orpheline ne survit à la donnée dont elle dérive (US-141 / CA11)
- Ajoute `tools/indexer_memoire_potager.py`, reprise initiale rejouable et sans doublon des notes déjà enregistrées, à lancer **une fois** après le déploiement (`--dry-run` pour voir sans écrire, `--potager` pour n'en traiter qu'un). L'idempotence tient à l'identité stable du document, pas à une précaution de l'outil (US-141 / CA3)
- Permet à l'invalidation du cache de réponses de s'inscrire dans une transaction d'écriture en cours plutôt que de commiter d'elle-même — commiter à mi-chemin validerait une écriture que l'appelant n'a pas fini de composer (US-141, US-095 / CA10)
- Aiguille les questions de mémoire vers l'étage du savoir plutôt que vers l'étage des données : elles portaient souvent un marqueur de donnée (« sur la parcelle »), partaient à l'agrégat SQL, et la mémoire — pourtant indexée et isolée — restait injoignable depuis Telegram. L'étage des données n'a aucune famille capable de rendre un texte libre (US-141 / CA5)
- Reconnaît la question de mémoire par la RENCONTRE d'un nom d'écrit (note, remarque, observation) et d'une marque de rappel (possessif, interrogatif, « avais-je », « précédente ») plutôt que par une liste de locutions figées : « quelle note précédente avais-je sur ce potager ? », relevée en usage, en séparait le verbe et le nom par un adjectif et échappait à toute liste plate (US-141 / CA5)
- Pose le scope d'isolation PostgreSQL **potager par potager** dans la reprise initiale : les tables de connaissance sont sous RLS, et une reprise multi-potagers sans changement de scope échouait dès le second — invisible en test SQLite, fatale en production (US-141 / CA3, US-043)
- N'expose plus au jardinier le vocabulaire interne du prompt : le modèle répondait « aucune « MÉMOIRE DU POTAGER » ne m'a été fournie », lui montrant un rouage qui ne le concerne pas (US-141 / CA6)
- Indexe avec chaque note le **registre du rappel** — « noté », « écrit », « l'an dernier », « carnet » —, au poids du titre et sans jamais l'afficher : ces mots ne sont par construction jamais dans la note, et sans eux la question passait sous le seuil de confiance et descendait se faire reformuler, payant des jetons pour dégrader une citation exacte (US-141 / CA5, CA7)
- Vérifie plutôt que suppose les trois comportements que l'existant couvrait déjà : un membre parti perd l'accès à la mémoire par le seul filtre de potager courant, la purge d'un potager emporte sa mémoire, et un potager archivé la garde consultable en lecture seule (US-141 / CA10, CA12, CA13)

### 📚 Corpus de connaissance
- Complète la fiche « Noter une observation au potager » de trois sections — retrouver une note ancienne, ce que la mémoire garde et ce qu'elle ne garde pas, et la distinction des deux registres — sans quoi le corpus décrirait une application qui n'existe plus. Mesure du corpus de fonctionnement portée à 65 questions : 65/65 dans les trois premiers résultats, dont 58 en tête (US-141, US-099 / CA9)

## [v3.57.0] — 2026-09-07

### 🚀 Nouveautés
- Sait enfin répondre à « qu'est-ce qu'ils ont ? » : vingt fiches d'agronomie couvrent les **dix cultures réellement suivies** — tomate, haricot, courgette, chou, carotte, concombre, cornichon, poivron, ail, blette — avec leurs maladies, leurs ravageurs et leurs troubles décrits par le symptôme observable, puis les gestes d'entretien, de récolte et de conservation (US-140)
- Retrouve la bonne fiche à partir des **mots du jardinier** et non du nom de la maladie : « le cul noir », « de la poudre blanche », « des taches marron qui remontent », « deux ou trois jambes » ramènent la section qui répond. Mesuré sur 66 questions écrites au style dicté : 66 dans les trois premiers résultats, dont 64 en tête (US-140 / CA6, CA11)
- Accompagne désormais toute réponse tirée d'une fiche **non encore relue par un jardinier** d'une réserve explicite, en toutes lettres : le niveau de confiance était jusqu'ici un engagement interne dont rien ne parvenait au jardinier (US-140 / CA8)
- Présente les causes possibles **par ordre de probabilité** au lieu d'affirmer : « l'excès d'eau est plus probable qu'une carence », jamais « tes courgettes ont trop d'eau ». La consigne vaut pour les fiches comme pour l'étage qui rédige (US-140 / CA9)
- Ne donne aucun dosage ni produit de traitement, ni dans les fiches ni dans les réponses rédigées : l'assistant conseille la conduite de culture, il n'est pas conseiller en traitement (US-140 / CA10)

### 🔧 Améliorations techniques
- Refuse à l'ingestion tout document dont la **licence n'est pas établie ou sort du socle** — CC-BY-SA en tête — avant la moindre écriture, et sans dérogation. Le socle n'est pas redéfini pour l'occasion : c'est celui du registre des sources, déjà opposé aux imports du référentiel structuré (US-140 / CA2, CA3)
- Rend la relecture **exécutable** plutôt que promise : `tools/controler_corpus_agronomie.py` oppose au corpus les refus que l'US énonçait en prose — aucun chiffre, aucune date, aucune durée, aucune association ni rotation, aucun dosage, une tournure d'hypothèse dans chaque section de diagnostic. Il tourne au déploiement, avant l'ingestion, sur les quatre chemins (US-140 / CA7, CA7bis, CA9, CA10, CA13)
- Affiche l'attribution du registre des sources aussi sur les réponses **réécrites** par l'étage de raisonnement, pas seulement sur celles servies mot pour mot : une réponse rédigée à partir d'une fiche en est une œuvre dérivée (US-140 / CA4)
- Impose un plan de fiche identique pour toutes — deux thèmes par culture, portés par le nom du fichier, et trois lignes de métadonnée par section — sans quoi le découpage en fragments devient irrégulier et le classement avec lui (US-140 / CA13 c)
- Consigne la mesure et sa conséquence : au-dessus du seuil, la question de la **recherche sémantique** reste fermée. Enrichir le vocabulaire des sections coûte quelques minutes par fiche et rend le moteur vectoriel inutile à ce stade (US-140 / CA12)

### 🐛 Corrections
- Rétablit quatre corpus de mesure déplacés par erreur dans `tests/corpus/doc_app/`, où ils étaient invisibles des tests qui les lisent : 72 tests d'US-094 et d'US-098 échouaient sur des fichiers pourtant présents dans le dépôt. Le dossier dupliquait par ailleurs à l'identique le corpus de `data/connaissance/doc_app/`

## [v3.56.0] — 2026-09-07

### 🚀 Nouveautés
- Répond enfin à « qu'est-ce qui attaque mes poireaux ? » avec les mots du jardinier, depuis le référentiel et **sans consulter de modèle** : ni pour classer la question, ni pour y répondre. Jusqu'ici la question partait deux fois au modèle, qui répondait de ses connaissances générales en ignorant les arêtes du potager (US-173)
- Comprend les trois façons de poser la question — le ravageur (« qu'est-ce qui attaque »), la maladie (« quelles maladies sur »), l'anticipation (« à quoi dois-je m'attendre ») — et le vocabulaire des deux registres : nuisibles, parasites, bestioles, bioagresseurs (US-173 / CA2)
- Affiche dans la fiche d'une culture ce qui est susceptible de l'attaquer : `/fiche tomate` porte désormais une rubrique « À surveiller », les plus fréquents d'abord (US-174)
- Distingue trois situations là où une seule réponse aurait menti : la liste, l'absence d'information sur une culture connue du référentiel, et l'absence de fiche pour une culture pourtant cultivée ici. Dans les trois cas, l'application ne conclut jamais que la culture n'est pas exposée (US-173 / CA7)

### 🐛 Corrections
- Ne transforme plus une question dictée en événement de journal. « qu'est-ce qui attaque mes poireaux », dicté **sans point d'interrogation** — ce que produit la transcription vocale — était classé comme une action et enregistré, parce que « attaque » est une variante du geste « observation ». Le seul garde-fou était le « ? » final, absent à la voix ; l'ouverture interrogative en est un second (US-173 / CA3)

### 🔧 Améliorations techniques
- Étend le catalogue de réponses chiffrées au **référentiel partagé**, et plus seulement aux événements du potager : c'est la première famille de ce type, et c'est ce qui court-circuite le modèle jusque dans la classification (US-173 / CA1)
- Isole la résolution de culture des bioagresseurs : la lecture filtre désormais `culture_config` sur le potager en base plutôt qu'en mémoire — une fiche personnalisée par un autre potager ne résout plus la culture de qui interroge, et la garde de lecture seule accepte la requête (US-173 / CA8)
- Rend la fiche courte **consciente du potager** qui la demande, pour que le bioagresseur déclaré localement par un jardinier ne fuie jamais vers un autre potager. Famille, délai de retour, attributs et description restent partagés et rendus à l'identique (US-174 / CA6, CA7)
- Borne la rubrique à cinq bioagresseurs, les plus fréquents d'abord, et annonce combien restent : une culture en porte parfois quinze, et la fiche courte doit tenir sur un écran de téléphone (US-174 / CA4)
- N'affiche la période de risque que lorsqu'elle est renseignée : « non renseignée » répété cinq fois noierait la rubrique (US-173 / CA6, US-174 / CA2)
- Ajoute un corpus de mesure versionné — seize formulations reconnues, sept phrases voisines à ne pas capter, avec et sans ponctuation — et le couperet qui va avec : zéro question enregistrée comme événement (US-173 / CA13, CA14)

## [v3.55.0] — 2026-09-06

### 🚀 Nouveautés
- Sait enfin ce qui attaque chaque culture, et le dit en une requête sans consulter de modèle : `/bioagresseur lister poireau` restitue la liste ordonnée par fréquence, avec la période de risque et la source (US-162)
- Permet à un jardinier de déclarer *son* bioagresseur local et de le rattacher à une culture, sans que cette saisie ne vaille pour les autres potagers ni ne soit jamais promue au partagé (US-162 / CA3)
- Répond « je n'ai pas l'information » plutôt que rien quand une culture n'a aucun bioagresseur rattaché, et dit explicitement que cela ne signifie pas qu'elle n'est pas exposée : l'absence de lien n'est pas une absence de risque (US-162 / CA12)
- Liste les bioagresseurs connus mais rattachés à aucune culture (`/bioagresseur orphelins`) — la liste de travail de la revue, plutôt qu'un silence qui se lit comme une couverture complète (US-162 / CA12)
- Ne donne aucun dosage ni recommandation d'emploi d'un produit phytosanitaire, et ne le doit pas à une consigne de rédaction : il n'existe aucune colonne où en stocker un (US-162 / CA10)

### 🔧 Améliorations techniques
- Publie le **taux d'appariement** des libellés de culture d'une source à chaque import, avec son verdict face au seuil de 70 % : c'est cette mesure, et non une intention, qui décide si l'import automatique vaut encore la saisie directe sur les dix cultures du périmètre (US-162 / CA8)
- N'applique jamais un rapprochement obtenu par nom vernaculaire seul — « laitue » pour « salade », « haricot grimpant » pour « haricot » — sans revue humaine déclarée dans le manifeste versionné : un drapeau relu en diff git, pas un seuil de similarité qui trancherait seul (US-162 / CA9)
- Distingue « ne rien mesurer » de « mesurer zéro » : un manifeste sans rattachement ne déclenche pas le verdict d'échec d'appariement (US-162 / CA8)
- Importe bioagresseurs et arêtes par le manifeste existant, sans second mécanisme : deux blocs de plus, le même contrôle de licence, la même idempotence, et une saisie du jardinier qui survit à tout rejeu hebdomadaire (US-162 / CA5)
- Consigne les conditions d'utilisation de `data.eppo.int` — préalable bloquant de l'US — dans `data/referentiel/eppo/SOURCE.md` : la « EPPO Codes Open Data Licence » autorise explicitement la reprise en base et l'usage commercial, sans clause de partage à l'identique. Le repli « codes saisis à la main » n'a pas lieu d'être (US-162 / CA7)
- Recompose la date de dernier téléchargement dans l'attribution EPPO au lieu de la figer : la licence l'exige, et une date en dur mentirait dès le premier rejeu (US-162 / CA7)
- Range les limaces et les nématodes dans leur propre catégorie : le vocabulaire livré n'en avait pas, et les forçait en « insecte » — la limace est le premier ravageur du potager amateur, l'erreur se voyait. Aucune migration : `categorie` n'a jamais porté de contrainte en base, précisément pour rester révisable (US-162 / CA1)
- Ajoute la commande `/bioagresseur` au menu natif Telegram, dérivée des handlers comme les autres (US-171)

### 💾 Base de données
- Ajoute `migration_v43.sql` : tables `bioagresseur` (identité, code EPPO, catégorie) et `culture_bioagresseur` (arête, fréquence, période de risque), leurs index d'unicité **partiels** — le partagé est unique, le local reste libre — et leurs politiques RLS (US-162)
- Ajoute la source `eppo` au registre de traçabilité, avec sa licence et son attribution ; les deux nouvelles tables entrent dans `donnees_derivees`, qui répond en une requête à « que faut-il retirer si cette source devient litigieuse ? » (US-162 / CA4)
- Ajoute `rollback_v43.sql`, qui ne retire la source `eppo` que si plus rien n'en dérive

## [v3.54.0] — 2026-09-04

### 🚀 Nouveautés
- Sait désormais expliquer sa propre application, avec les mots du jardinier et sans consulter de modèle : treize fiches couvrent le calcul du stock, le parcours d'un plant du semis à la plantation, la pépinière lot par lot, les parcelles et le plan d'occupation, le journal et ses corrections, le cycle de vie d'un potager, le partage et les rôles, l'activation du compagnon Telegram, les bilans, les notes et la rotation (US-099)
- Répond enfin à la question la plus prévisible de l'application — « pourquoi mon stock de tomates ne baisse pas quand je récolte ? » — en distinguant ce qui consomme un pied de ce qui n'en consomme pas. Une réponse fausse à cet endroit faisait douter de tout le stock (US-099 / CA4)
- Distingue « comment est calculé mon stock ? » de « quel est mon stock ? » : la première demande une règle, la seconde un chiffre. Les deux phrases partagent leurs mots, pas leur intention — la première recevait jusqu'ici un agrégat en guise d'explication, sans que le corpus soit seulement consulté (US-099 / CA8)
- Cite la fiche dont la réponse est tirée, et ne coûte aucun jeton : le texte servi est celui, relu et versionné, du dépôt (US-099 / CA8)
- Ajoute `python tools/controler_aide_corpus.py`, qui échoue en intégration continue dès qu'un domaine annoncé par `/help` n'a plus de fiche : un jardinier à qui l'aide annonce un domaine et à qui l'assistant répond « je ne sais pas » perd confiance dans les deux à la fois (US-099 / CA7)

### 🔧 Améliorations techniques
- Ingère le corpus **au déploiement**, dans les deux workflows GitHub (dev et prod) juste après les migrations et avant le redémarrage des services, contrôle de cohérence compris : l'ingestion est idempotente, donc la rejouer ne coûte rien, et une fiche corrigée dans le dépôt ne peut plus rester fausse en production (US-099 / CA10)
- Retire de l'index les fiches supprimées du dépôt (`--elaguer`) : c'est ainsi qu'on retire un contenu devenu faux, et sans cela une fiche supprimée aurait continué d'être servie indéfiniment, sans que rien ne le signale (US-099 / CA9)
- Inscrit dans la définition de terminé du projet qu'une évolution rendant une fiche fausse impose sa mise à jour dans la même livraison, et rend la règle applicable : `data/connaissance/doc_app/README.md` porte la table « je touche à ceci, donc je relis cette fiche », et le test échoue tant qu'une fiche n'y figure pas (US-099 / CA9)
- Dérive le sommaire des mots-clés de `/help` de la liste des domaines contrôlés, au lieu de la recopier à la main : une liste recopiée divergerait, et le contrôle porterait alors sur une liste que le jardinier ne voit pas (US-099 / CA7)
- Mesure le corpus plutôt que de l'affirmer : 60 questions de fonctionnement versionnées, dont la bonne section sort 60 fois sur 60 dans les trois premiers résultats et 53 fois en tête. La mesure qui conditionne l'activation en production reste à rejouer contre PostgreSQL (US-099 / CA11)
- Vérifie qu'aucun nom de table, de fonction ni numéro d'US n'apparaît dans un texte servi : ce texte part tel quel dans un message au jardinier, source d'affichage comprise (US-099 / CA3)
- Contrôle que chaque fragment indexé répond à une question réellement formulée : un fragment que personne n'a su mettre en question a été écrit depuis le plan de l'application, pas depuis le jardinier (US-099 / CA2)

## [v3.53.0] — 2026-09-04

### 🚀 Nouveautés
- Retrouve désormais une fiche par les mots que le jardinier emploie réellement : chaque section déclare ses formulations équivalentes (« cul noir » aussi bien que « nécrose apicale »), indexées au poids d'un titre. Sur 24 fiches et 19 questions réellement dictées, mesuré contre PostgreSQL, le bon passage sort en tête 17 fois sur 19 et figure dans les trois premiers 19 fois sur 19 — contre 3 sur 12 avant ce travail, sans un changement de moteur de recherche (US-098)
- Retrouve une fiche que le jardinier tape **sans accents**, comme sur un clavier mobile : « quand recolter mes carottes ? » servait une réponse sur les carottes fourchues, là où la même question accentuée trouvait la bonne section. PostgreSQL lemmatise mais ne replie pas les accents — « récolter » et « recolter » y étaient deux mots sans rapport. Le défaut touchait les mots les plus courants du potager : récolter, éclaircir, flétrir, arroser, semer, oïdium, développé (US-098)

### 🐛 Corrections
- Ne sert plus au jardinier les annotations de rédaction d'une fiche : le message commençait par « **Intention :** diagnostic / **Organes concernés :** fruit / **On parle aussi de :**… » avant d'en venir à la réponse
- Ne répond plus par la section « Sources et licence » d'une fiche, ni par son titre de tête recopié : un fragment sur trois n'était pas du contenu, et ils sortaient avec assez de confiance pour être servis comme faisant autorité
- Accepte les conventions d'écriture d'une fiche relue par un humain — valeurs entre guillemets, blocs en liste (`sources:`, `index_terms:`) — au lieu de refuser le fichier entier sur la première ligne venue
- N'inflate plus le classement d'une section dont les alias répètent le nom de la culture : « ver carotte ; galeries carotte ; mouche de la carotte » triplait son poids sur un mot que le titre du document porte déjà sur tous les fragments de la fiche, et cette seule section remportait « comment éclaircir » comme « quand récolter »
- Dit enfin pourquoi une réponse n'a pas été servie telle quelle : le journal annonçait « savoir insuffisant (score=0.93) » alors que 0.93 est excellent et que la vraie cause était une fiche déclarée non relue — deux situations qui n'appellent pas le même travail
- Mémorise de nouveau les réponses de savoir courantes : le contrôle anti-fuite cherchait les noms propres du potager **au milieu des mots**, si bien qu'une variété nommée « verte » se reconnaissait dans « une racine ou*verte* », « serre » dans « plantules *serre*es » et « autre » dans « d'*autre*s insectes ». Sur le corpus agronomique, 23 fragments sur 96 tombaient sous ce couperet : la moindre réponse qui les reprenait était refusée au cache et repayait un appel modèle complet à chaque fois qu'on reposait la question (US-095 / CA8)
- N'utilise plus comme témoin de fuite les valeurs génériques du champ libre `variete` — « autre », « blanc », « cerise », « variété non précisée », « récolte de 2025 ». Ce sont des mots français ordinaires, pas des noms que seul ce potager emploie : les retenir ne protégeait rien et interdisait de mémoriser le savoir le plus banal (US-095 / CA8)
- Indique de nouveau d'où vient une réponse construite sur le corpus : sur le chemin où le modèle REDIGE à partir des passages trouvés, la mention d'origine disparaissait — seule la réponse servie mot pour mot en portait une. La réponse se termine désormais par « _D'après : … _ ». Ce n'est pas qu'un confort de lecture : `referentiel_source` porte des licences à attribution obligatoire à l'affichage (CC BY 4.0), qui couvrent aussi les œuvres dérivées — et une réponse rédigée à partir du texte en est une (US-098 / CA7)
- Mémorise de nouveau les réponses dérivées d'une fiche au titre de section un peu long : `questions_cache.fragment_id` était borné à 120 caractères (dimensionné avant qu'aucun fragment n'existe) alors qu'une référence de fragment n'a pas de borne. 19 des 96 fragments du premier corpus réel la dépassaient — la mémorisation échouait sur un DataError rattrapé, donc invisible, et la question repayait un appel modèle complet à chaque fois qu'on la reposait (US-098 / CA11)
- Nomme TOUS les passages retenus dans la ligne de journal `SAVOIR`, au lieu de n'en donner que le nombre : un `passages=3` muet se lit comme un échec de recherche alors que la bonne section est là. Les nommer tous, et pas seulement celui de tête : les trois partent ensemble dans le prompt, et la réponse se construit souvent sur le deuxième et le troisième — nommer le seul premier envoie relire la mauvaise fiche

### 🔧 Améliorations techniques
- Ajoute `docs/PLAN_TEST_MANUEL_CASCADE_ROUTAGE.md` : comment provoquer délibérément chacun des états de `routage_logs` depuis le bot, en douze messages, avec les couples nature/origine vérifiés contre la base et les deux cas qui ne se devinent pas — l'homonymie de `origine=cache` entre deux caches distincts, et `etage=savoir` inatteignable tant qu'aucune fiche n'est relue (US-097/US-098)
- Aligne PostgreSQL sur le repli SQLite des tests, qui retirait déjà les accents : les deux moteurs divergeaient en silence, et toute mesure locale était systématiquement optimiste sur les termes accentués. Une mesure en test redevient prédictive de la production (US-098)
- N'indexe pas les termes déclarés au niveau du document : la décision est mesurée et non de principe — ils pèsent identiquement sur toutes les sections d'une fiche, donc ils diluent exactement ce que les alias de section discriminent. Ils gardent leur valeur d'index de relecture dans le fichier (US-098)
- Accepte `niveau_confiance: a-valider` comme l'état normal d'une fiche pas encore relue phrase par phrase, replié sur `indicatif` : elle descend en contexte vers le raisonnement au lieu d'être servie mot pour mot (US-098)
- Sépare ce qui pèse à l'index de ce qui s'affiche : les alias vivent dans le vecteur de recherche, jamais dans le texte restitué — sans schéma nouveau, ils se réécrivent à chaque réingestion (US-098)
- Corrige un exemple faux : `french_stem` ne rapproche pas « mildious » de « mildiou » — le stemmer ne traite pas ce pluriel, et l'exemple laissait croire à une couverture qui n'existe pas. Un pluriel irrégulier se déclare comme n'importe quel autre alias (US-098)
- Documente le format de fiche mesuré dans `data/connaissance/README.md` et le runbook d'alimentation, avec les chiffres qui justifient chaque règle plutôt que des principes (US-098)

### 💾 Base de données
- Complète `migration_v42.sql` (non encore déployée) : elle crée aussi la configuration de recherche `french_sans_accent`, dérivée de `french` avec le dictionnaire `unaccent`, et vérifie son effet — `to_tsvector('french_sans_accent', 'récolter recolter')` doit rendre un seul lexème. Aucune table, aucune colonne, aucun index ajouté ; le rollback l'emporte (US-098)
- ⚠️ Sur une base où le socle est **déjà** installé, appliquer cette version demande de vider `knowledge_chunks` / `knowledge_documents` avant de réingérer : les vecteurs existants ont été écrits avec l'ancienne configuration, et l'empreinte des fichiers n'ayant pas changé, l'outil les déclarerait « inchangés ». Sans perte — le dépôt est la source, la base l'index (US-098)

## [v3.52.0] — 2026-09-03

### 🚀 Nouveautés
- Ajoute un socle de connaissance interrogeable en recherche plein texte française : une question de savoir consulte désormais un corpus écrit et relu **avant** tout appel de modèle, et le passage trouvé est servi mot pour mot, à coût nul (US-098)
- Fait descendre les passages trouvés vers l'étage de raisonnement quand la confiance est insuffisante, au lieu de les jeter : une recherche à demi concluante enrichit la réponse plutôt que de la remplacer (US-098)
- Ne sert jamais telle quelle une fiche qui se déclare elle-même incertaine (`indicatif`) — elle descend en contexte, où le raisonnement peut la nuancer (US-098)
- Ajoute `python tools/ingerer_connaissance.py`, qui projette les fiches Markdown versionnées du dépôt vers l'index de recherche : idempotent, rejouable, sans appel réseau ni appel de modèle (US-098)
- Ajoute `python tools/mesurer_corpus_savoir.py`, qui mesure sur 42 questions réelles si le bon fragment sort dans les trois premiers résultats, et à quelle latence (US-098)
- Publie sur `/admin/savoir/lacunes` les questions auxquelles la base de connaissance ne répond pas : c'est cette liste qui dira quoi écrire dans les corpus à venir (US-098)

### 🔧 Améliorations techniques
- Livre le contenant sans le contenu : `data/connaissance/` ne contient aucune fiche, elles arrivent avec US-099 (fonctionnement de l'application), US-140 (agronomie) et US-141 (mémoire du potager) — tant que rien n'est ingéré, l'étage est inerte et la cascade se comporte exactement comme avant (US-098)
- Porte le filtre d'isolation inter-potagers par la fonction de recherche elle-même plutôt que par ses appelants, et le vérifie statiquement : aucun module du dépôt ne peut interroger la table sans lui (US-098)
- Rattache un fragment à sa culture par référence et non par libellé — renommer une culture depuis le bot n'orpheline aucun fragment, là où un libellé texte aurait rejoué l'erreur corrigée par `migration_v12` (US-098)
- Invalide toutes les réponses mémorisées d'une fiche dès qu'elle est corrigée, y compris celles dont la section n'a pas été renommée : c'est justement la correction la plus fréquente (US-098)
- Signale à l'ingestion les fragments qui n'ont pas de sens seuls — trop courts, ou ouverts par un pronom de reprise — plutôt que de les indexer en silence (US-098)
- Journalise le score et l'issue de chaque recherche de savoir dans `routage_logs`, pour que « à quoi la base ne répond-elle pas ? » soit une requête et non une lecture de fichiers de logs (US-098)
- Rappelle dans son propre rapport de mesure qu'une mesure sur SQLite ne vaut pas décision d'activation en production : le score de PostgreSQL n'est pas sur la même échelle, et le seuil de confiance doit y être réétalonné (US-098)
- Ajoute l'interrupteur `RAG_ACTIF` pour couper l'étage du savoir en production sans redéploiement (US-098)

### 💾 Base de données
- Ajoute `migration_v42.sql` : tables `knowledge_documents` et `knowledge_chunks`, index GIN en dictionnaire français explicite, isolation RLS sur les deux tables, et colonnes `score_savoir` / `issue_savoir` sur `routage_logs` — rollback documenté dans `rollback_v42.sql` (US-098)
- Crée la colonne d'embedding vide et volontairement inutilisée, sans extension ni dépendance nouvelle : elle évite de rouvrir cette table le jour où la recherche sémantique sera décidée (US-098)
- Emporte la connaissance privée d'un potager dans sa purge physique ; le savoir global, qui n'appartient à personne, n'est jamais touché (US-098)

## [v3.51.0] — 2026-09-02

### 🚀 Nouveautés
- Répond désormais à « quelles parcelles contiennent des solanacées ? » en croisant le référentiel des familles botaniques avec l'occupation réelle des parcelles — sans aucun appel de modèle, donc sans coût ni latence (US-067/US-096)
- Répond aussi à la question inverse, « sur quelles parcelles je trouve des tomates ? » — l'association parcelle ↔ culture était déjà acquise (c'est celle du plan), il ne manquait que de savoir la lire dans ce sens (US-096)
- Reconnaît la famille citée quelle que soit la forme : nom français ou nom scientifique (« Solanaceae »), singulier ou pluriel, avec ou sans ponctuation — la dictée vocale ne produit ni accord ni point d'interrogation fiables (US-096)

### 🐛 Corrections
- Corrige une réponse fausse d'apparence juste : une question qu'aucune famille du catalogue ne reconnaissait repartait à l'agent SQL, qui servait un classement « Top cultures — observation » exact mais totalement hors sujet, et avec assez d'assurance pour empêcher la cascade de remonter d'un étage (constaté le 02/09/2026)
- Corrige le même défaut sur « sur quelles parcelles je trouve des tomates ? », à qui l'agent SQL répondait par la liste des observations faites sur les tomates — la bonne culture, un geste que personne n'avait mentionné (constaté le 02/09/2026)
- L'agent SQL ne prête plus à une question un geste qu'elle ne cite pas, partout où ce geste dicte la forme de la réponse — le classement de cultures comme l'historique d'un geste : l'extraction d'intention choisit dans un vocabulaire fermé et rend toujours un geste, y compris pour une question qui n'en parle pas. Là où le geste désigne seulement quel chiffre est demandé (« total fraise ? »), l'inférence reste retenue

### 🔧 Améliorations techniques
- Distingue deux absences que la même phrase confondait : une famille dont aucune fiche culture n'est rattachée est une non-réponse qui rend la main à la cascade, là où une famille rattachée mais absente des parcelles est une réponse chiffrée légitime
- Mutualise le motif qui disqualifie les questions de savoir (« pourquoi », « comment », « que faire ») entre les familles volontairement larges du catalogue — deux copies auraient divergé au premier ajout

## [v3.50.0] — 2026-09-02

### 🚀 Nouveautés
- Avertit désormais, juste après l'enregistrement d'une plantation ou d'un semis, d'un conflit de rotation avec l'historique réel de la parcelle ou d'une association défavorable avec une culture déjà en place cette même campagne — sur le bot comme sur l'interface web (US-167)
- Dit explicitement « je n'ai pas d'antécédent sur cette parcelle » ou « évaluation indisponible » plutôt que de rester silencieux, chaque fois qu'elle n'a pas de quoi conclure à l'absence de conflit (US-167)
- Distingue, comme pour la consultation à la demande, une association défavorable établie d'une association seulement déconseillée par la pratique traditionnelle (US-167)

### 🔧 Améliorations techniques
- N'avertit jamais quand il n'y a positivement rien à signaler (délai de rotation respecté), ni pour une culture totalement inconnue du référentiel, ni pour une parcelle non identifiée — l'enregistrement n'est jamais bloqué par cet avertissement (US-167)
- Réutilise tel quel le calcul de rotation d'US-163 sans le réécrire, et n'appelle jamais de modèle de langage sur ce chemin (US-167)

### 🐛 Corrections
- Corrige un avertissement de rotation qui se déclenchait à tort dès la toute première plantation d'une culture sur une parcelle sans aucun antécédent réel, en se citant lui-même comme conflit (US-167)

## [v3.49.0] — 2026-09-02

### 🚀 Nouveautés
- Ajoute le menu de commandes natif Telegram : le bouton « Menu », à gauche de la zone de saisie, liste désormais les 20 commandes du bot, chacune avec sa phrase d'aide en français (US-171)
- Retire le clavier de raccourcis permanent qui occupait le bas de l'écran — y compris chez les jardiniers qui l'avaient déjà affiché, un clavier Telegram persistant côté client tant que son retrait n'est pas demandé (US-171)
- Oriente `/start` et `/help` vers le menu comme chemin d'accès aux commandes (US-171)

### 🔧 Améliorations techniques
- Dérive le menu des commandes réellement enregistrées par le bot plutôt que d'une liste tenue à la main : une commande ajoutée y entre au redémarrage suivant, aucune commande retirée n'y subsiste (US-171)
- Concentre en un seul endroit les trois décisions du menu — ce qui en est écarté (`/version`, `/delier`, `/tts`), dans quel ordre métier les lignes se lisent, avec quelle phrase d'aide (`app/services/menu_commandes.py`) (US-171)
- Écarte `/tts` du menu au profit de `/tts_on` et `/tts_off` : une entrée de menu doit agir en un clic, or `/tts` ne fait qu'afficher l'état puis renvoyer vers ces deux commandes (US-171)
- Laisse strictement inchangés les claviers contextuels de validation — confirmation d'événement, choix de variété, catégories de note, dissociation (US-171)
- Ne fait jamais échouer le démarrage du bot si Telegram refuse la déclaration du menu : l'échec est journalisé, le service démarre (US-171)

## [v3.48.0] — 2026-09-02

### 🚀 Nouveautés
- Pré-remplit 113 associations de cultures depuis Wind River Greens (CC BY 4.0) — traduites en français et curées, dans les dix cultures du périmètre initial (US-163)

### 🔧 Améliorations techniques
- Amende l'arbitrage « associations saisies, pas importées » d'US-163 : une source déjà au socle en CC BY 4.0 peut désormais aussi les alimenter, après curation humaine — la saisie au bot reste le chemin premier, et une correction du jardinier n'est jamais réécrite par un rejeu d'import (US-163)
- Écarte 65 compagnons hors du périmètre d'un potager (ornementales, arbres) qu'aucune culture ni famille de ce référentiel n'a vocation à recevoir, 4 motifs recyclés d'une autre plante et 1 auto-association relevés par l'audit du 01/09/2026, et démasque une contradiction que deux libellés distincts pour un même compagnon laissaient passer (US-163)
- Rattache un compagnon générique (« herbes aromatiques », origan, sauge) à sa famille botanique plutôt qu'à une espèce précise absente du référentiel — une famille reste un fait défendable là où une espèce le serait moins (US-163)
- Un manifeste d'import unique porte désormais attributs de conduite et associations pour une même source : une commande, un rapport de couverture (US-163)

## [v3.47.0] — 2026-09-02

### 🚀 Nouveautés
- Ajoute `/association lister <culture>` et `/association saisir <cultureA> <cultureB> <favorable|defavorable|neutre> <etabli|traditionnel> <motif>` : les associations entre cultures se saisissent et se corrigent depuis le bot, jamais depuis un import (US-163)
- Ajoute `/rotation <parcelle> <culture>` : un conflit de rotation se calcule désormais depuis l'historique réel d'une parcelle, la famille botanique de chaque culture qui y est passée et le délai de retour de cette famille — jamais rédigé (US-163)
- Distingue à l'affichage une association établie d'une association seulement traditionnelle : « défavorable » pour l'une, « déconseillé par la pratique traditionnelle » pour l'autre (US-163)
- Restitue une association saisie au niveau d'une famille botanique pour toutes les cultures qui s'y rattachent, sans avoir à la ressaisir pour chacune (US-163)
- Indique explicitement l'absence d'antécédent sur une parcelle ou l'indisponibilité d'une évaluation (famille sans délai de retour connu) — jamais interprété comme l'absence de conflit (US-163)

### 🔧 Améliorations techniques
- Lit une association dans les deux sens quelle que soit son orientation de saisie, et met à jour la ligne existante plutôt que d'en créer une seconde en cas de correction dans l'autre sens (US-163)
- Exclut les bulletins météo automatiques et toute culture inconnue du référentiel (culture fantôme) de l'historique de rotation, pour ne jamais les traiter comme un antécédent établi (US-163)
- Raisonne à la campagne (l'année), jamais au jour près, ce qui protège le calcul d'une date imparfaite sans perdre en justesse (US-163)
- N'appelle jamais de modèle de langage sur les deux chemins — saisie/lecture d'association et évaluation de rotation (US-163)
- Ajoute `python tools/mesurer_rotation.py` pour vérifier le temps de réponse de la requête de rotation sur la base réellement configurée, avant tout câblage dans un chemin automatique (US-163)

### 💾 Base de données
- Ajoute `association_culture` : une arête orientée entre deux cultures et/ou familles botaniques, avec nature, motif, niveau de preuve et source obligatoire (migration `migration_v41.sql`, rollback fourni) (US-163)
- Ajoute un index composite sur `evenements(parcelle_id, date)` pour l'historique de rotation par campagne (US-163)

## [v3.46.0] — 2026-09-02

### 🚀 Nouveautés
- `/fiche <culture>` affiche désormais la description agronomique de la culture quand elle est renseignée en base, et l'indique explicitement comme incomplète sinon (US-164)

## [v3.45.0] — 2026-09-02

### 🚀 Nouveautés
- Ajoute `/fiche <culture>` : restitue en un seul message la famille botanique, le délai de retour et les quatre caractéristiques de conduite d'une culture, en zéro jeton et zéro appel réseau (US-164)
- Signale explicitement l'absence de fiche sur une culture inconnue du référentiel, sans jamais en proposer une voisine (US-164)

### 🔧 Améliorations techniques
- Compose la fiche par gabarit depuis la donnée déjà en base (familles, attributs agronomiques) : aucun texte de fiche n'est stocké rédigé, une correction du référentiel s'y répercute aussitôt (US-164)
- Affiche la mention de source avec la réponse quand une caractéristique ou une famille en dérive une, dédupliquée entre les deux (US-164)

## [v3.44.0] — 2026-09-01

### 🚀 Nouveautés
- Ajoute quatre caractéristiques de conduite à chaque culture — exposition, besoin en eau, profondeur de semis et rusticité minimale — restituées telles quelles, sans jamais passer par l'IA (US-161)
- Ajoute `/culture attributs <culture>` pour consulter ces caractéristiques et leur source, en zéro jeton (US-161)
- Ajoute `/culture exposition|eau|profondeur|rusticite <culture> <valeur>` pour corriger une caractéristique depuis le bot, sans livraison ni intervention en base ; la commande confirme l'ancienne et la nouvelle valeur (US-161)
- Affiche « non renseigné » pour toute caractéristique inconnue : l'application ne devine jamais, ne moyenne jamais et ne complète jamais par un modèle de langage (US-161)

### 🔧 Améliorations techniques
- Restreint l'exposition à « plein soleil / mi-ombre / ombre » et le besoin en eau à « faible / moyen / élevé » : une valeur hors de ces listes est refusée et la caractéristique conserve sa valeur précédente, condition pour que la future vue Cultures puisse filtrer et trier (US-161)
- Accepte les variantes de saisie — casse, accents, tirets, virgule décimale — mais n'enregistre jamais que la valeur canonique (US-161)
- Fait primer toute correction du jardinier sur les reprises d'import : rejouer l'import du référentiel ne réécrit jamais une valeur saisie à la main, et le compte rendu la signale comme préservée (US-161)
- Trace l'origine caractéristique par caractéristique, et non ligne par ligne : corriger la profondeur de semis n'empêche pas l'import de continuer à rafraîchir l'exposition (US-161)
- Limite le pré-remplissage aux dix cultures du périmètre initial et interdit toute création de fiche culture, pour ne pas peupler les écrans de cultures jamais cultivées (US-161)
- Refuse à l'import une valeur hors vocabulaire sans abandonner le reste de la ligne : un fichier source partiellement fautif enrichit ce qu'il peut (US-161)
- Étend la requête de retrait d'une source (`--derive-de`) aux quatre nouvelles caractéristiques (US-161)
- Ajoute `data/referentiel/attributs_redaction_interne.json`, gabarit versionné à remplir à la main : les caractéristiques rédigées par le projet s'importent par le même script que les sources ouvertes, sans second mécanisme (US-161)
- Autorise un manifeste d'origine interne à échapper au contrôle de licence, qui n'a de sens que pour du contenu tiers — la porte reste fermée à toute source externe qui s'annoncerait interne, et un fichier interne ne peut ni se donner une autre licence ni une autre attribution (US-161)

### 🚀 Nouveautés
- Pré-remplit l'exposition et le besoin en eau de 9 des 10 cultures du périmètre depuis le jeu de données Wind River Greens (CC BY 4.0), sans qu'aucune valeur ne soit inventée (US-161)
- Ajoute `python tools/adapter_wind_river.py`, qui traduit les CSV de cette source en manifeste d'import — l'adaptation ne touche jamais la base, l'import ne connaît jamais le format d'une source (US-161)

### 🐛 Corrections
- Corrige l'échec de `/culture attributs` sur une culture dont les valeurs sont importées : le code technique de la source était affiché en italique et Telegram refusait le message (US-161)

### 🔧 Améliorations techniques
- Élargit le socle de licences importables à `CC BY 4.0` : contrairement au partage à l'identique, l'attribution simple ne contamine pas le corpus, et la mention est déjà affichée avec la réponse — CC-BY-SA reste refusé (US-161)
- N'agrège une valeur de cultivar vers une culture que sur consensus mesuré — au moins 80 % d'accord sur au moins 3 cultivars — et laisse « non renseigné » sinon, avec le motif du refus au compte rendu (US-161)
- Écarte explicitement la rusticité (`usda_zone_min` décrit la pérennité, pas la culture), la profondeur de semis (absente de la source) et le calendrier (zones USDA nord-américaines, qui relèvent d'US-068) (US-161)
- Extrait 217 associations de cultures dans un fichier séparé du manifeste d'import, explicitement marqué comme non révisé : un manifeste ne porte que ce qui s'importe, et cette extraction attend la relecture d'US-163 (US-161)
- Documente dans ce fichier les quatre défauts relevés à l'audit — libellés doublonnés, contradiction masquée, motifs décrivant une autre plante, auto-association — pour qu'il ne puisse pas être pris pour de la donnée validée (US-161)
- Sépare poivrons et piments, concombres et cornichons à l'appariement : la catégorie source les confond, et un piment n'a pas la conduite d'un poivron (US-161)
- Versionne un extrait de 276 cultivars pinné sur la release `v1.0.0` plutôt que la branche amont, qui se rafraîchit chaque mois (US-161)

### 💾 Base de données
- Ajoute `culture_config.exposition`, `besoin_eau`, `profondeur_semis_cm` et `rusticite_min_c`, toutes nullables, ainsi qu'une colonne d'origine par caractéristique (migration `migration_v39.sql`, rollback fourni) (US-161)
- N'écrit aucune valeur à la migration : aucune caractéristique n'est semée, aucune fiche culture n'est créée (US-161)
- Ajoute Wind River Greens au registre des sources avec son attribution CC BY exacte (migration `migration_v40.sql`, rollback fourni — qui efface aussi les valeurs dérivées, aucune donnée ne survivant à son origine) (US-161)
- N'introduit ni date, ni fenêtre de semis, ni durée — ces données restent au référentiel calendrier (US-068) — ni aucune relation entre cultures, qui relève d'US-162 et d'US-163 (US-161)


## [v3.43.0] — 2026-09-01

### 🚀 Nouveautés
- Ajoute un registre des sources du référentiel : chaque donnée de connaissance sait désormais d'où elle vient, sous quelle licence et avec quelle mention à afficher (US-166)
- Ajoute la commande `python tools/importer_referentiel.py` qui importe le référentiel structuré hors ligne, sans aucun appel réseau, et publie le rapport de couverture qui pilote la suite de l'ÉPIC 6 (US-166)
- Ajoute le rapport de couverture : cultures couvertes, non couvertes, configurées mais jamais utilisées, cultures suspectes issues d'un échec de parsing, synonymes probables à relire et taux d'appariement automatique (US-166)
- Ajoute `--derive-de <source>` pour lister en une requête tout ce qui dérive d'une source, préalable au retrait propre d'une source dont la licence poserait problème (US-166)

### 🔧 Améliorations techniques
- Refuse à la porte tout import dont la licence n'est pas celle d'une source du socle — CC0 (Wikidata) ou Licence Ouverte 2.0 (E-Phy / ANSES) — sans rien créer, licence absente comprise (US-166)
- Rend l'import rejouable sans dommage : relancé sur une version mise à jour de la source, il n'écrit que les valeurs absentes ou celles qu'il avait lui-même écrites, et conserve toute correction du jardinier (US-166)
- Interdit à l'import de créer une fiche culture : il enrichit les cultures déjà dictées, jamais un catalogue de cultures fantômes (US-166)
- Exclut les bulletins météo automatiques de toutes les statistiques du rapport, soit 30 % des événements enregistrés (US-166)
- Trace les corrections de famille et de délai de retour saisies au bot comme des données d'origine `saisie_manuelle`, protégées de tout import ultérieur (US-166)
- Ajoute `data/referentiel/wikidata_familles.json`, extrait taxonomique versionné dans le dépôt : les données sources sont récupérées et rejouées hors ligne, jamais téléchargées à l'exécution (US-166)

### 💾 Base de données
- Ajoute la table `referentiel_source` — code, licence, attribution, URL, date du dernier import, indicateurs `partageable` et `importee` (migration `migration_v38.sql`, rollback fourni) (US-166)
- Ajoute `familles_botaniques.nom_scientifique` et `familles_botaniques.source_id`, ainsi que `culture_config.famille_source_id`, pour rattacher chaque donnée du référentiel à son origine (US-166)
- Rattache à l'origine « rédaction interne » tout ce que la migration précédente avait semé, afin qu'aucune donnée du référentiel ne reste sans origine dès la livraison (US-166)

## [v3.42.0] — 2026-08-31

### 🚀 Nouveautés
- Enregistre la famille botanique de chaque culture en base, corrigeable depuis le bot sans attendre une nouvelle version de l'application (US-067)
- Ajoute `/culture famille <culture> <famille>` pour corriger ou renseigner la famille d'une culture, et `/culture delai_retour <famille> <années>` pour corriger le délai de retour recommandé d'une famille entière en une seule commande (US-067)

### 🐛 Corrections
- Corrige le regroupement de l'écran Pépinière pour pâtisson, petit pois, pois gourmand et haricot grimpant, qui tombaient jusqu'ici dans « Autres » faute d'appariement exact sur un nom composé (US-067)

### 🔧 Améliorations techniques
- Supprime la table de familles botaniques figée côté frontend (`frontend/src/lib/familles.js`) : les écrans Pépinière, Stocks et Plan lisent désormais la famille exposée par l'API (US-067)
- Résout la famille d'une culture indépendamment de la casse et des accents, cohérent avec la normalisation déjà appliquée aux noms de culture ailleurs dans l'application (US-067)
- Applique une correction de famille ou de délai de retour à toutes les fiches culture_config partageant le même nom, y compris entre potagers différents — la famille botanique est un fait, pas une préférence de jardinier (US-067)

### 💾 Base de données
- Ajoute la table de référence `familles_botaniques` (libellé + délai de retour recommandé en années, nullable) et la colonne `culture_config.famille_id` (migration `migration_v37.sql`, rollback fourni) (US-067)
- Pré-remplit la famille des cultures déjà connues à la livraison, sans jamais écraser une correction déjà saisie (US-067)

## [v3.41.0] — 2026-08-30

### 🚀 Nouveautés
- Les questions déjà posées reçoivent une réponse immédiate, servie sans aucun appel à l'IA, et impossible à distinguer d'une réponse fraîche (US-095)
- Une réponse mémorisée sur les données du potager ne peut jamais être périmée : seule la façon d'y répondre est retenue, les chiffres sont recalculés à chaque fois (US-095)
- Enregistrer, corriger ou supprimer un évènement efface immédiatement les réponses mémorisées que ce geste contredit — demander son stock, récolter, puis redemander donne bien le nouveau stock (US-095)
- Les réponses de connaissance générale (profondeur de semis, maladies…) sont mémorisées une fois et partagées entre tous les potagers (US-095)

### 🔧 Améliorations techniques
- Ajoute l'étage 0bis de la cascade de réponses (`app/services/cache_questions.py`), consulté avant toute classification et à coût nul en jetons (US-095)
- Mémorise une réponse par question et non par formulation : « ma production de concombre » et « quel est ma production de concombre » partagent la même entrée, ce qui borne la table à quelques centaines de lignes par potager (US-095)
- Refuse de mémoriser en savoir partagé une réponse où le modèle avoue ne pas savoir, ou une question ancrée dans le temps — ni l'une ni l'autre n'est du savoir général (US-095)
- Refuse à l'écriture toute réponse partagée qui citerait un nom de parcelle ou une variété d'un potager, et vérifie l'absence de fuite inter-potagers par test (US-095)
- Déclare, pour chaque famille de question chiffrée, les natures de donnée dont elle dérive — support de l'invalidation ciblée (US-095)
- Branche l'invalidation en un point unique, la couche services d'écriture des évènements : ni le bot ni l'API ne la connaissent (US-095)
- Écarte les réponses périmées à la lecture et les nettoie au fil de l'eau, sans ajouter de tâche planifiée ; borne le nombre d'entrées par potager (US-095)
- Expose le taux de service depuis le cache et son écart à l'hypothèse de 40 % du document d'architecture, publié tel quel plutôt qu'affirmé (US-095)
- Distingue dans les métriques le cache de réponses du cache de classification, qui ne mesuraient pas la même chose (US-095)

### 💾 Base de données
- Ajoute la table `questions_cache` et le modèle `QuestionCache`, clefée sur l'aiguillage de la question pour les réponses sur données et sur la phrase pour le savoir général (migration `migration_v36.sql`, rollback fourni) (US-095)
- La purge définitive d'un potager efface désormais aussi ses entrées de cache (US-095)

## [v3.40.0] — 2026-08-26

### 🚀 Nouveautés
- Répond désormais aux questions sur ses propres chiffres (récolte totale d'une culture, dernière récolte/semis, stock courant, pieds actifs, rendement de la saison, contenu de la pépinière, parcelles libres, occupation d'une parcelle) sans passer par l'IA, avec une réponse exacte et immédiate (US-096)
- Reconnaît ces questions quelle que soit leur formulation exacte (fautes de frappe, tournures elliptiques, dictée vocale) grâce au même catalogue qui produit la réponse (US-096)

### 🔧 Améliorations techniques
- Ajoute un catalogue fermé d'agrégations SQL en lecture seule, avec délai maximal et vérification systématique de l'isolation par potager à l'exécution — aucune requête composée librement par l'IA n'est possible (US-096)
- Le routeur de questions (US-093) consulte ce catalogue comme une règle supplémentaire, avant tout appel au modèle, pour aiguiller ces questions à coût nul (US-096)
- Mesure la part des questions sur les données résolues sans aucun appel au modèle, exposée dans les métriques de routage (US-096)
- Une liste tronquée dans une réponse (ex. pépinière de plus de 25 lots) annonce désormais explicitement combien d'éléments manquent, au lieu de laisser croire à une liste complète
- Corrige une lecture répétée (N+1) du nom de parcelle sur l'écran pépinière

## [v3.39.0] — 2026-08-26

### 🚀 Nouveautés
- Les questions posées au bot sont désormais aiguillées vers la bonne source de réponse (données du potager, connaissance générale, ou les deux) avant tout appel à l'IA, pour une réponse plus rapide sur les formulations les plus fréquentes (US-093)
- Une question sur une donnée absente du potager (ex. une récolte jamais enregistrée) n'est plus laissée sans réponse : elle est désormais réessayée automatiquement via un raisonnement plus général (US-093)

### 🔧 Améliorations techniques
- Ajoute un cache de classification des questions (24h, en mémoire) qui évite de rappeler l'IA pour une question déjà posée (US-093)
- Mesure le taux de bon aiguillage sur un corpus de plus de 100 questions réelles et journalise chaque décision de routage (nature, origine, confiance, latence) (US-093)

## [v3.38.0] — 2026-08-24

### 🚀 Nouveautés
- Ajoute l'écran d'activation du compagnon de terrain Telegram en un seul geste (deep-link + QR code) à l'issue de la création du premier potager (US-091)
- `/start <code>` sur Telegram active directement le compagnon et accueille le jardinier en nommant son potager, sans passer par `/lier` (US-091)
- Ajoute un bandeau de relance au tableau de bord tant que le compagnon Telegram n'est pas activé (US-091)
- Réécrit les intitulés Telegram du menu Compte et des modales associées : « activer/désactiver son compagnon » plutôt que « connecter/relier Telegram » (US-091)

### 🐛 Corrections
- Corrige `/start` (sans code) qui affichait toujours le nombre d'événements du potager #1 par défaut au lieu de celui réellement actif du jardinier lié (US-091)
- Corrige le bouton d'activation qui remplaçait l'onglet de l'application par la page Telegram, faisant perdre la session en cours, au lieu de l'ouvrir dans un nouvel onglet (US-091)
- Retire le connecteur « Continuer avec Telegram » de l'écran de connexion, resté désactivé et promettant une activation qui n'aura finalement jamais lieu (US-091 / CA19)

### 🔧 Améliorations techniques
- Limite la génération de codes de liaison Telegram à 5 par heure et par compte (US-091)
- Journalise chaque liaison Telegram réussie (compte, chat, horodatage) pour l'auditabilité, sans jamais écrire le code lui-même (US-091)
- Résout le nom public du bot Telegram depuis son token via l'API Telegram plutôt qu'une variable d'environnement à synchroniser à la main entre dev et prod (US-091)

## [v3.37.1] — 2026-08-21

### 🐛 Corrections
- Retire « Gérer les membres » du menu Compte, redondant avec l'onglet Membres de l'écran Paramètres du potager qui affiche déjà la même liste (US-082)

### 🔧 Améliorations techniques
- Aligne le menu potager sur la maquette 2026 : regroupe « Créer un potager » et « Paramètres du potager » juste après la liste, déplace « Rejoindre un potager » et « Corbeille » dans un bandeau de liens en pied de menu (US-081, US-084)
- Remplace la modale « Rejoindre un potager » par un formulaire réduit à sa saisie de code, focus automatique, sans plus afficher la liste des potagers (US-048)
- Restructure l'écran Paramètres du potager en navigation à onglets (Identité, Membres, Zone sensible) — colonne latérale en desktop, onglets horizontaux en dessous de 640px via container query (US-082)
- Supprime `PotagerSelector.jsx`, dernier composant du menu potager resté hors du design system (Lot D), devenu inutile une fois son point d'entrée « Tous mes potagers » retiré

### ⚠️ Breaking changes
- Retire l'entrée « Tous mes potagers » du menu potager : la liste des potagers, déjà visible en tête du même menu, en faisait un doublon

## [v3.36.1] — 2026-08-20

### 🔧 Améliorations techniques
- Clôture la dette d'alias de couleurs `--g-*` sur le périmètre du Lot B : les quatre écrans (Plan, Pépinière, Stocks, Journal) et les six composants transverses d'US-059 étaient déjà propres, désormais vérifié par test automatisé (US-064)
- Documente nommément dans `index.css` et `tailwind.config.js` les trois derniers fichiers qui retiennent le bloc d'alias (`Stats.jsx`, `PotagerSelector.jsx`, `VerifyEmail.jsx`) ainsi que la condition de sa suppression, portée par le Lot D (US-064)
- Retire les dernières références à l'alias de la page de contrôle visuel `/design-system` (US-064)

## [v3.36.0] — 2026-08-18

### 🚀 Nouveautés
- Refond l'écran Journal en une véritable liste : les interventions sont groupées par journée, chaque jour formant une carte dont les lignes se lisent à la suite (US-063)
- Rédige chaque intervention en une phrase lisible — « Récolte de 1,2 kg de courgette Jaune », « Plantation de 3 pieds d'aubergine » — au lieu de champs juxtaposés, en omettant ce qui n'est pas renseigné plutôt qu'en affichant des tirets (US-063)
- Affiche enfin la quantité des lots godet, qui apparaissaient jusqu'ici sans aucun compte (US-063)
- Remplace les pastilles de filtre par un menu d'actions à icônes colorées reprenant les 9 catégories de la maquette : Récoltes, Semis, Lots godet, Plantations, Arrosages, Ventes, Pertes, Entretien, Notes (US-063)
- Regroupe sous une même entrée de filtre les actions qui vont ensemble : « Pertes » couvre pertes au jardin et en godet, « Entretien » couvre désherbage, paillage, fertilisation, traitement, taille et tuteurage (US-063)
- Ajoute l'export CSV et JSON des interventions affichées, généré côté navigateur sans appel serveur supplémentaire (US-063)
- Remplace le sélecteur de période à deux dates par un filtre sur une date précise (US-063)

### 🔧 Améliorations techniques
- Ajoute `IconSelect` au design system : liste déroulante dont chaque option porte l'icône et la teinte de ce qu'elle désigne, pour les filtres dont les valeurs ont déjà une identité visuelle à l'écran (US-063)
- Permet à `GET /historique` de filtrer sur plusieurs types d'action à la fois (`action=perte,perte_godet`) — une valeur seule se comporte exactement comme avant ; sans cela, un filtre de catégorie aurait faussé la pagination, calculée côté serveur (US-063)
- Expose `nb_plants_godets` dans `GET /historique` : une mise en godet ne renseigne pas `quantite`, son compte ne vit que dans ce champ (US-063)
- Isole la composition de la phrase et le regroupement par jour dans `frontend/src/lib/journal.js`, testables sans rendu React (US-063)
- Renomme la vue `Historique.jsx` en `Journal.jsx`, dernier reliquat du renommage « Historique → Journal » (US-063)
- Supprime les derniers alias de couleurs `--g-*` de l'écran Journal, dont la couleur d'arrosage écrite en dur et sa table de correspondance dédiée au thème sombre, désormais inutiles (US-063)

### ⚠️ Breaking changes
- Le sélecteur de date de référence ne s'applique plus à l'écran Journal, qui a désormais son propre filtre de date ; il continue de s'appliquer normalement au Tableau de bord, aux Stocks et à la Pépinière (US-063)

## [v3.35.0] — 2026-08-18

### 🚀 Nouveautés
- Ajoute un assistant en 4 étapes pour créer son premier potager juste après l'inscription : nom et commune, première parcelle (nature, nom, surface, exposition, type de sol), sélection de cultures courantes, puis récapitulatif avant validation (US-058)
- Permet de rejoindre un potager existant par code d'invitation directement depuis l'assistant, sans terminer les étapes restantes (US-058)

### 🔧 Améliorations techniques
- Ajoute `POST /parcelles`, première porte d'entrée HTTP pour créer une parcelle — jusqu'ici réservée au bot Telegram (US-058)
- Étend `utils/parcelles.py::create_parcelle` pour accepter `est_pepiniere` et `type_sol` dès la création, en plus de `update_parcelle` (US-058)

### 💾 Base de données
- Ajoute la colonne `type_sol` sur `parcelles`, informative (`migrations/migration_v28.sql`) (US-058)

## [v3.34.0] — 2026-08-17

### 🚀 Nouveautés
- Ajoute un module de recherche de ville pour localiser un potager, à la création ou depuis « Modifier le potager » (US-074)
- Ajoute une météo web personnalisée sur la localisation réelle du potager actif, au lieu d'un point fixe partagé par tous (US-075)
- Ajoute le widget météo sur l'écran Vue d'ensemble du Tableau de bord : ville, température, ressenti, prévision 5 jours, avec une invitation à localiser le potager quand c'est nécessaire (US-076)
- Ajoute un bouton « Personnaliser l'affichage » pour choisir quels widgets du Tableau de bord restent visibles, mémorisé par appareil (US-077)
- Ajoute au widget météo le lever et le coucher du soleil du jour, ainsi qu'un conseil potager du jour (arrosage, gel, vent…), avec un texte dépliable quand le conseil est long (US-078)
- Précise les libellés « Humidité » et « Vent » sur la carte météo, au lieu de valeurs juxtaposées sans étiquette (US-078)

### 🔧 Améliorations techniques
- Ajoute `PATCH /potagers/{id}` (owner) pour corriger nom, ville ou localisation d'un potager déjà créé (US-074)
- Généralise `fetch_meteo()` (`utils/meteo.py`) avec des paramètres `lat`/`lon`/`timezone` optionnels, sans changer le comportement du job météo quotidien ni de `/meteo` Telegram (US-075)
- Ajoute `GET /meteo`, distinct de `GET /meteo/history`, exposant la météo du jour et 5 jours de prévision pour le potager actif (US-075)
- Stocke le choix des widgets affichés du Tableau de bord côté navigateur (`localStorage`) plutôt qu'en base, sans synchronisation entre appareils (US-077)

### 💾 Base de données
- Ajoute la colonne `ville` sur `potagers` (`migrations/migration_v26.sql`) (US-074)

## [v3.33.0] — 2026-08-16

### 🚀 Nouveautés
- Fusionne les trois sections de l'écran Stocks (au potager / semis pleine terre / pépinière) en une seule liste groupée par famille botanique, l'état devenant un badge par ligne (US-072, US-073)
- Détaille chaque ligne par variété plutôt que par culture seule, avec la liste réelle des parcelles où elle se trouve (US-072)
- Ajoute à l'écran Stocks des chips de filtre par famille, un rail alphabétique secondaire et un filtre par origine (Pépinière / Pied acheté / Semis pleine terre / Non localisé) (US-073)
- Ajoute l'export CSV et JSON des lignes actuellement visibles de l'écran Stocks, généré côté navigateur sans appel serveur supplémentaire (US-073)
- Ajoute sur chaque ligne un lien « N récolte(s) » ouvrant une modale du détail chronologique des récoltes pesées de cette variété, avec le total cumulé (US-073)
- Ajoute un bandeau de 4 métriques en tête de l'écran Stocks : unités au potager, godets à replanter, kilogrammes récoltés sur la saison, unités perdues (US-073)
- Bascule l'écran Stocks entre vue tableau (grand écran) et cartes empilées (petit écran) via container query, conformément à la règle « Responsive frontend » de `CLAUDE.md` (US-073)

### 🔧 Améliorations techniques
- Ajoute `GET /stats/varietes`, nouvelle agrégation en lecture seule par couple culture + variété toutes cultures et tous états confondus, sans modifier les endpoints existants `/stats` et `/godets` (US-072)
- Ajoute `utils/stock.py::calcul_stock_varietes`, qui généralise `calcul_stock_par_variete` — jusqu'ici limitée à une culture à la fois et réservée au bot Telegram — à l'ensemble d'un potager en un seul appel, avec la liste réelle des parcelles par variété (US-072)
- Rend caduques US-062 et US-071, remplacées par US-072 (données) et US-073 (écran) suite au gel de la nouvelle maquette Stocks du 15/08/2026 (US-072, US-073)

## [v3.32.0] — 2026-08-13

### 🚀 Nouveautés
- Refond l'écran Plan sur le modèle de la maquette 2026 : la liste des parcelles d'un côté, le détail de celle qui est sélectionnée de l'autre, au lieu d'une longue colonne de cartes à faire défiler (US-060)
- Affiche chaque parcelle en ligne compacte — épingle colorée par le taux d'occupation, nom, nombre de cultures, surface et pourcentage — pour comparer la charge de toutes ses parcelles d'un coup d'œil (US-060)
- Donne à la parcelle sélectionnée une fiche dédiée : superficie, exposition, occupation de la surface avec son infobulle et sa jauge (US-060)
- Transforme chaque culture en tuile portant sa famille botanique, sa durée de culture et son calendrier des douze mois, semis / plantation / récolte (US-060)
- Suit la date de référence sur le calendrier des cultures : reculer l'écran au 15 mars met mars en évidence sur les frises, et non le mois du jour (US-060)
- Affiche la quantité de chaque culture avec son unité de saisie : une carotte semée sur 2 m² reste en m², jamais convertie en nombre de plants (US-060)
- Répartit les tuiles de culture sur une à trois colonnes selon la place disponible, et empile liste et détail sur téléphone sans écran intermédiaire ni bouton retour (US-060)

### 🐛 Corrections
- Corrige le filtre par culture de l'écran Plan : une parcelle retrouvée par son nom affiche de nouveau toutes ses cultures au lieu d'apparaître vide (US-060)
- Omet la pastille d'exposition d'une parcelle dont la valeur enregistrée est la chaîne « NULL », au lieu d'afficher « Exposition NULL » (US-060)

### 🔧 Améliorations techniques
- Migre l'écran Plan vers les tokens sémantiques de la palette 2026 : ses 29 alias `--g-*` ont disparu, il reste 93 occurrences sur le périmètre du Lot B (Stocks, Journal) (US-060)
- Ajoute `frontend/src/lib/calendrier.js`, table de calendrier cultural provisoire — valeurs conseillées génériques, mode dégradé sans aucune valeur inventée pour une culture inconnue — en attendant le référentiel en base de l'`EPIC_CALENDRIER_CULTURAL` (US-060)
- Ajoute le paramètre `moisCourant` à `MonthStrip`, avec repli sur le mois courant pour les écrans qui ne le fournissent pas, et en extrait la légende des trois phases (`MonthStripLegend`) (US-060)
- Isole les règles d'affichage du Plan dans `frontend/src/lib/plan.js`, couvertes par `npm test` (`node --test`) : sélection, filtre, unités, mois de référence et métadonnées horticoles (US-060)
- Fait dépendre la bascule liste/détail et la grille de tuiles de la largeur du conteneur (`@container`, seuils 900 / 640 / 1400 px de la maquette) et non d'un breakpoint d'écran, conformément à la règle « Responsive frontend » de `CLAUDE.md` (US-060)
- Documente au §5.10 de `docs/ANALYSE_REFONTE_UI_WEB_2026.md` les écarts assumés avec la maquette et la dette de calendrier ouverte, et solde l'incohérence de chiffrage d'US-060 (5 → 8 points) (US-060)

## [v3.31.1] — 2026-08-12

### 🐛 Corrections
- Corrige des lots marqués « germination indéterminée » alors que leur taux était en réalité définitif : quand le cumul des graines soldées atteint déjà le nombre semé, plus aucune graine ne peut rester à lever, et un « sur N graines » manquant ne change rien à cette conclusion (US-065)

### 🔧 Améliorations techniques
- Supprime le libellé « Réussite N % » de l'écran Pépinière : un lot n'affiche plus que son taux de germination, comme la maquette de référence — les deux libellés portaient la même valeur (US-061)
- Cale la largeur des fiches de lot sur la règle de la maquette (230 px minimum, autant de colonnes que la largeur en contient) : cinq fiches s'alignent sur un écran de 1440 px, et une rangée incomplète n'élargit plus les cartes qu'elle contient (US-061)

## [v3.31.0] — 2026-08-12

### 🚀 Nouveautés
- Refond l'écran Pépinière sur le modèle de la maquette 2026 : une carte par lot de semis, avec sa frise des trois stades Germination → Godet → Terre, le stade courant mis en avant (US-061)
- Affiche une carte par lot de semis, identifiée par sa date de semis et son ancienneté en jours, les godets sans semis rattaché formant une carte explicitement libellée comme telle (US-061)
- Nomme la phase du lot plutôt que de répéter un chiffre : « Germination 70 % » tant qu'il reste des graines à lever, « Réussite 70 % » une fois la valeur définitive (US-061)
- Signale une germination indéterminée comme une information manquante, et non comme un stade en cours, quand le nombre de graines d'origine n'a pas été déclaré (US-061)
- Décompose chaque lot sous sa frise — graines semées, plants obtenus, mis en terre, vendus, perdus — de sorte que l'écart à 100 % soit toujours explicable (US-061)
- Rend visible sur la carte une incohérence de saisie — plus de plants obtenus que de graines semées — au lieu de la borner en silence à 100 % (US-061)
- Regroupe les lots par famille botanique, en sections repliables, et ajoute un tri par date de semis ou par culture (US-061)
- Répartit les cartes sur deux à quatre colonnes selon la largeur disponible, au lieu de les étirer sur toute la largeur (US-061)
- Ouvre le détail du cycle de vie dans la fenêtre modale de l'application, ciblé sur le lot de la carte ouverte et non sur l'ensemble d'une culture (US-061)

### 🔧 Améliorations techniques
- Migre l'écran Pépinière vers les tokens sémantiques de la palette 2026 : les 80 alias `--g-*` qu'il portait, le plus gros volume du lot, ont disparu (US-061)
- Branche l'écran sur `GET /pepiniere/lots` (US-065), `GET /godets` restant la lecture agrégée des écrans Stocks et Statistiques et du bot (US-061)
- Ajoute `GroupHead` et `useGroups` au design system, portés depuis la maquette pour les sections repliables par famille (US-061)
- Ajoute `frontend/src/lib/familles.js`, table de familles botaniques provisoire en attendant le schéma étendu de `CultureConfig` du Lot E (US-061)
- Isole les règles des stades dans `frontend/src/lib/pepiniere.js`, couvertes par `npm test` (`node --test`, sans dépendance supplémentaire) — le déroulé de référence de l'US y est vérifié valeur par valeur (US-061)
- Fait dépendre la bascule multi-colonnes et le repli de la barre de filtres de la largeur du conteneur (`@container`) et non d'un breakpoint d'écran, conformément à la règle « Responsive frontend » de `CLAUDE.md` (US-061)

## [v3.30.0] — 2026-08-12

### 🚀 Nouveautés
- Suit la pépinière lot de semis par lot de semis : deux semis échelonnés d'une même variété apparaissent séparément, chacun avec son avancement et son état de germination — en cours, close, ou indéterminée (US-065)
- Demande sur quel lot porte un repiquage lorsque plusieurs lots ont encore des graines en germination, au lieu de n'en rattacher aucun en silence
- Réclame le nombre de graines d'origine d'une mise en godet quand il manque, en rappelant le lot concerné et ses graines restantes (US-066)
- Permet de passer outre cette question en une action explicite, l'avancement du lot restant alors indéterminé plutôt que faussé par une valeur inventée (US-066)
- Permet de consulter le détail du cycle de vie d'un lot précis, et plus seulement d'un couple culture + variété (US-065)

### 🐛 Corrections
- Corrige le solde anticipé du semis parent, jusqu'ici réputé entièrement consommé dès le premier repiquage : un repiquage échelonné ne fait plus sauter l'avancement du lot à sa valeur finale (US-065)
- Signale une incohérence de saisie lorsqu'un lot cumule plus de plants obtenus que de graines semées, cas qu'aucun contrôle ne voyait jusqu'ici (US-065)
- Refuse une mise en godet qui solderait plus de graines qu'il n'en reste sur son lot — le garde-fou existant ne comparait qu'un lot de godet à lui-même, jamais le cumul
- Refuse une mise en godet lorsque des lots de semis existent mais qu'aucun ne peut la porter, au lieu de l'enregistrer sans rattachement et sans rien signaler
- Refuse une mise en godet dont le lot reste indéterminé alors que plusieurs sont possibles, plutôt que d'en choisir un au hasard
- Corrige le rattachement d'un godet à un semis de pleine terre, qui ne produit jamais de plants en godet
- Corrige la proposition de lots d'une autre variété à un repiquage explicitement déclaré sans variété
- Corrige l'unité d'un semis dicté sans unité (« semis de 50 choux »), enregistré en pieds au lieu de graines parce que le modèle en inventait une (US-037)

### 🔧 Améliorations techniques
- Ajoute `GET /pepiniere/lots`, lecture par lot qui s'ajoute à `GET /godets` sans en changer le contrat : écrans Stocks et Statistiques et statistiques du bot strictement inchangés (US-065)
- Ajoute les paramètres `semis_id` et `sans_semis_rattache` à `GET /godets/detail`, sans toucher à son comportement agrégé par défaut (US-065)
- Ajoute `calcul_lots_pepiniere()`, `lots_candidats_mise_en_godet()` et `lot_pepiniere_par_semis()` à `utils/stock.py`, avec leurs enveloppes tenant (US-065)
- Vérifie que l'unité d'un semis figure réellement dans le texte dicté avant de la retenir, sur le modèle du garde-fou anti-hallucination de culture (US-011 bis)
- Branche l'interception des réponses en attente dans `handle_voice`, qui n'en lisait aucune — les flux de clarification n'étaient jusqu'ici utilisables qu'au clavier (US-066)
- Aucune migration nécessaire : `nb_graines_semees` et `origine_graines_id` existaient déjà, seul leur usage change (US-065, US-066)

## [v3.29.0] — 2026-08-12

### 🚀 Nouveautés
- Uniformise l'apparence des éléments communs aux écrans Plan, Pépinière, Stocks et Journal : le sélecteur de date de référence et le filtre par culture ont désormais la même hauteur et le même dessin partout, et le bandeau de métriques reprend les tuiles de statistique du reste de l'application (US-059)
- Détache visuellement le panneau d'observations de la carte qui le porte, jusqu'ici fondu dans le fond en thème clair (US-059)

### 🔧 Améliorations techniques
- Migre les six composants transverses de consultation (`DateRefPicker`, `CultureFilter`, `MetricStrip`, `Observations`, `LoadingSkeleton`, `ApiError`) vers les tokens sémantiques de la palette 2026 — plus aucun alias `--g-*` parmi eux (US-059)
- Réduit `CultureFilter` à un habillage de `SearchField` et `MetricStrip` à un agencement de tuiles `Stat`, au lieu de redéfinir leur propre style (US-059)
- Ajoute la prop `bg` à `Card` et les props `tone` / `valueColor` à `Stat`, pour couvrir la carte imbriquée et le chiffre coloré sans surcharge de classes au résultat dépendant de l'ordre du CSS généré (US-059)
- Fait réagir le bandeau de métriques et le panneau d'observations à la largeur de leur conteneur (`@container`) et non à celle de l'écran, conformément à la règle « Responsive frontend » de `CLAUDE.md` (US-059)
- Ajoute les six composants transverses à la page de contrôle visuel `/design-system`, jusqu'ici limitée aux composants de `components/ui/` (US-059)

## [v3.28.0] — 2026-08-11

### 🚀 Nouveautés
- Permet de dissocier le chat Telegram depuis le menu Compte de l'application web, sans passer par la commande `/delier` — utile quand on n'a plus accès au chat lié (téléphone changé, compte Telegram perdu, liaison sur le mauvais chat) (US-050)

### 🔧 Améliorations techniques
- Ajoute `api.delierTelegram()` et le composant `DelierTelegram`, qui appellent l'endpoint `POST /auth/lien/delier` déjà existant côté serveur (US-050)

## [v3.27.0] — 2026-08-11

### 🚀 Nouveautés
- Refond l'écran de connexion et d'inscription : panneau de présentation à gauche sur grand écran, formulaire seul sous 900 px, thème clair/sombre conservé (US-056)
- Ajoute un champ Nom à l'inscription (US-056)
- Affiche trois connecteurs de connexion sociale (Google, Facebook, Telegram) sur l'écran de connexion, encore désactivés (« Bientôt disponible ») (US-056)
- Permet de réinitialiser un mot de passe oublié via un lien envoyé par e-mail, valable 1 heure (US-057)

### 🐛 Corrections
- Corrige le fond des écrans « Lien invalide » (vérification d'e-mail, réinitialisation de mot de passe) et « Aucun potager », qui ne couvrait qu'une colonne étroite au centre au lieu de toute la page (US-056/US-057)
- Corrige la vérification d'e-mail : un lien pré-chargé automatiquement par un client mail ou un scanner anti-virus avant le clic réel de l'utilisateur affichait à tort « lien invalide » alors que le compte venait d'être vérifié — la vérification est désormais idempotente (US-044)
- Corrige le message « compte créé, vérifiez vos e-mails » qui n'apparaissait jamais après une inscription réussie (US-056)
- Corrige la création de potager, qui pouvait se déclencher deux fois (double potager créé) en l'absence de garde contre une double soumission du formulaire (US-046)
- Corrige le menu déroulant de rôle (« Inviter un membre ») qui pouvait être coupé par la modale lorsqu'il s'ouvrait vers le bas sans assez de place (US-055)

### 🔧 Améliorations techniques
- Ajoute le composant réutilisable `Field` (champ de formulaire avec libellé et affichage/masquage du mot de passe) dans `components/ui/` (US-056)
- Ajoute `POST /auth/mot-de-passe-oublie` et `POST /auth/reinitialiser-mot-de-passe`, en réutilisant l'infrastructure d'envoi Brevo et le schéma de token à usage unique de la vérification d'e-mail (US-057)
- Remplace la liste déroulante générique du rôle invité par `RoleSelect` (icône + description par rôle), portée depuis la maquette 2026 ; `Pop` gagne une option `placement="above"` pour s'ouvrir vers le haut (US-055)

### 💾 Base de données
- Ajoute les colonnes `reset_mdp_token_hash`, `reset_mdp_token_expire_le`, `reset_mdp_token_utilise_le` sur `users` (`migration_v25.sql`) (US-057)

## [v3.26.0] — 2026-08-11

### 🚀 Nouveautés
- Refond l'interface web autour d'une navigation à deux niveaux : les six sections (Tableau de bord, Plan, Cultures, Pépinière, Stocks, Journal) passent dans le bandeau haut sur grand écran, et basculent en barre d'onglets basse sous 900 px (US-053)
- Ajoute des tuiles de sous-navigation sous le titre de page pour le Tableau de bord (Vue d'ensemble / Statistiques) et le Plan (Parcelles / Vue plan / Rotation) (US-053)
- Ajoute un en-tête de page avec titre et description sur chaque écran, absent jusqu'ici (US-053)
- Ouvre l'application sur le Tableau de bord plutôt que sur le Plan ; Cultures, Vue plan et Rotation annoncent explicitement leur arrivée prochaine plutôt que d'être des liens morts (US-053)
- Transforme le nom du potager en menu déroulant listant vos potagers avec leur rôle, leur nombre de parcelles et de membres, suivi de « Rejoindre un potager » et « Tous mes potagers » (US-054)
- Adopte une palette verte unifiée, déclinée en thème clair et sombre (US-052)
- Renomme « Historique » en « Journal » dans l'interface web, en cohérence avec le vocabulaire du bot Telegram (US-053)

### 🐛 Corrections
- Corrige le menu « Plus » de la barre d'onglets : un premier clic sur un autre onglet ne faisait que refermer le menu au lieu de changer de section (US-053)
- Corrige les règles d'adaptation des composants, qui n'étaient pas compilées et restaient donc sans effet — le bandeau d'information, les cartes et les tuiles de statistiques ne se réagençaient jamais dans un conteneur étroit (US-052)
- Corrige la barre de progression, invisible dès qu'une couleur explicite lui était passée (US-052)

### 🔧 Améliorations techniques
- Ajoute `frontend/src/components/ui/` : 13 composants réutilisables (Card, Btn, Badge, Stat, ProgressBar, MonthStrip, SearchField, Select, TileNav, InfoBanner, Tip, Placeholder, Pop), jusqu'ici dupliqués vue par vue (US-052)
- Ajoute le plugin `@tailwindcss/container-queries` et la convention associée, gravée dans `CLAUDE.md` : breakpoints d'écran réservés à la structure de page, container queries par défaut pour tout composant réutilisable (US-052)
- Ajoute `compter_parcelles_par_potager` et `compter_membres_par_potager` dans `app/services/potager_actif.py`, en requêtes groupées pour éviter un N+1, et expose `nb_parcelles` / `nb_membres` sur `GET /potagers` (US-054)
- Conserve temporairement les anciens tokens `--g-*` en alias vers la nouvelle palette, le temps que chaque écran soit migré — dette suivie dans `docs/ANALYSE_REFONTE_UI_WEB_2026.md` (US-052)
- Charge les pages de contrôle visuel `/design-system` et `/shell` à la demande : importées systématiquement, leurs données de démonstration remplaçaient les vrais potagers de l'utilisateur dans l'application (US-054)

### ⚠️ Breaking changes
- Aucun pour les utilisateurs. Côté frontend, `TopBar` et `BottomNav` changent de signature (`view` / `onGo` au lieu de `title` / `active` / `onChange`) et la contrainte `max-w-md` disparaît : les écrans non encore refondus s'étirent sur toute la largeur en desktop jusqu'à leur reprise

## [v3.25.1] — 2026-08-08

### 🐛 Corrections
- Corrige le plan d'occupation des parcelles (dashboard) qui pouvait afficher un stock à zéro sur plusieurs parcelles alors que le stock réel restait positif (`/stats` Telegram) — une perte avec variété était déduite intégralement de CHAQUE parcelle portant cette variété au lieu d'être répartie au prorata de la quantité plantée sur chacune (ex : perte de 10 basilics sur une parcelle faisait disparaître à tort 10 basilics sur une autre parcelle non touchée)

## [v3.25.0] — 2026-07-31

### 🚀 Nouveautés
- À l'inscription, un e-mail de vérification est désormais envoyé (via l'API Brevo) avec un lien unique valable 24h (US-044)
- La connexion est refusée tant que l'e-mail du compte n'est pas vérifié (403 `EMAIL_NOT_VERIFIED`) ; les comptes déjà inscrits avant cette version restent utilisables sans action de leur part (US-044)
- Un utilisateur peut redemander l'e-mail de vérification si besoin, sans révéler si le compte existe ou est déjà vérifié (US-044)

### 🔧 Améliorations techniques
- Ajoute `app/services/email.py` : envoi via l'API HTTPS Brevo, avec mode dégradé (lien loggé) si `BREVO_API_KEY` n'est pas configurée — pas de SMTP sortant auto-hébergé (le port 25 est bloqué par défaut sur Hetzner Cloud) (US-044)
- Ajoute `demarrer_verification_email`, `verifier_email`, `renvoyer_verification_email` dans `app/services/auth.py`, sur le même principe d'usage unique que les codes de liaison Telegram (US-045) (US-044)
- Ajoute les endpoints `GET /auth/verify-email` et `POST /auth/resend-verification` (US-044)

### 💾 Base de données
- Ajoute `users.verification_token_hash`, `verification_token_expire_le`, `verification_token_utilise_le` (`migration_v24.sql`, rollback `rollback_v24.sql`) ; les comptes web déjà inscrits sont réputés vérifiés (backfill) (US-044)

## [v3.24.1] — 2026-07-25

### 🐛 Corrections
- Corrige la création de parcelle dans un potager quand une autre parcelle du même nom existe déjà dans un potager différent (ex. "planche-tomate" dans deux potagers) : la contrainte d'unicité en base était globale alors que la logique applicative vérifie déjà les doublons potager par potager

### 💾 Base de données
- `migration_v23.sql` / `rollback_v23.sql` : remplace la contrainte `UNIQUE(nom_normalise)` sur `parcelles` par `UNIQUE(potager_id, nom_normalise)`

## [v3.24.0] — 2026-07-25

### 🚀 Nouveautés
- Un utilisateur connecté peut créer un potager depuis la PWA (nom + localisation) — il en devient automatiquement `owner` et ce potager devient son potager actif (US-048)
- Un `owner` peut inviter un membre par code à usage unique (rôle `editor` ou `lecteur` proposé) ; la personne invitée rejoint le potager en acceptant ce code, même si elle vient tout juste de s'inscrire (US-048)
- Un `owner` peut consulter la liste des membres de son potager et en retirer un à tout moment ; le membre retiré perd l'accès immédiatement — son potager actif est invalidé s'il pointait vers ce potager (US-048)
- Le parcours complet (inscription → création ou adhésion à un potager → liaison Telegram → première saisie) est désormais réalisable de bout en bout sans intervention manuelle en base de données, ce qui referme l'ÉPIC 2 — Identité & accès (US-048)

### 🔧 Améliorations techniques
- Ajoute `app/services/potagers.py` : `creer_potager`, `creer_invitation`, `accepter_invitation`, `lister_membres`, `retirer_membre` — invitations générées sur le même principe que les codes de liaison Telegram (US-045), TTL 7 jours (US-048)
- Ajoute les endpoints `POST /potagers`, `POST /potagers/{id}/invitations`, `POST /invitations/{code}/accepter`, `GET /potagers/{id}/membres`, `DELETE /potagers/{id}/membres/{membre_user_id}` (US-048)
- Ajoute `potager_actif.role_utilisateur()` (variante publique de la résolution de rôle) pour construire un `TenantContext` ciblé sur un potager précis, indépendamment du potager actif de l'appelant (US-048)
- La garde de rôle `owner` (US-047, `require_role`) protège la création d'invitation et le retrait de membre — jamais de logique de comparaison de rôle dupliquée (US-048)
- PWA : écran "aucun potager" complété avec les formulaires de création et d'adhésion par code ; ajoute la modale de gestion des membres (invitation + retrait), visible uniquement pour les owners (US-048)

### 💾 Base de données
- Ajoute la table `invitations` (`migration_v22.sql`, rollback `rollback_v22.sql`) : code à usage unique, potager cible, rôle proposé, TTL, horodatage d'utilisation (US-048)

## [v3.23.0] — 2026-07-22

### 🚀 Nouveautés
- Ajoute la dissociation self-service d'un chat Telegram : depuis l'application web (paramètres de compte) ou via la commande `/delier` sur Telegram (avec confirmation explicite avant exécution), sans plus dépendre d'une intervention manuelle en base de données (US-050)
- Une fois dissocié, le chat peut immédiatement être relié à nouveau — au même compte ou à un autre — via un nouveau code généré depuis la PWA (US-050)

### 🔧 Améliorations techniques
- Ajoute `delier_chat_id` dans `app/services/liaison_telegram.py`, symétrique de `lier_chat_id` — aucune donnée métier (événements, parcelles, appartenance aux potagers) n'est touchée, seul le lien `telegram_chat_id ↔ user_id` est rompu (US-050)
- Ajoute l'endpoint `POST /auth/lien/delier`, protégé par l'identité seule (`get_current_user`) — comme `POST /auth/lien/generer-code`, reste utilisable même sans potager (US-050)
- `bot.py` : la commande `/delier` et sa confirmation restent volontairement hors du garde de rôle potager (US-047) et du garde de liaison standard (US-045) — c'est une action d'identité, pas une action potager (US-050)
- Toute dissociation est journalisée (log structuré `potager`) pour traçabilité support (US-050)

## [v3.22.1] — 2026-07-22

### 🐛 Corrections
- Corrige une fuite d'isolation multi-tenant critique : le garde-fou "culture jamais plantée" (US-049) ne filtrait jamais par potager — une culture plantée dans **n'importe quel autre potager** de la base neutralisait le garde-fou partout, permettant d'enregistrer une récolte sur une culture jamais introduite dans le potager courant (`culture_deja_plantee`, `cultures_connues`, `varietes_connues` dans `utils/culture_resolve.py`)
- Corrige le même défaut de scoping sur la résolution automatique des noms de culture/variété (`resolve_culture`/`resolve_variete`), qui pouvait suggérer des noms appartenant à un autre potager

## [v3.22.0] — 2026-07-22

### 🚀 Nouveautés
- Un membre `lecteur` d'un potager partagé ne peut plus enregistrer, corriger ni supprimer d'événement — il garde un accès complet à la consultation (stats, historique, `/ask`) (US-047)
- Un lecteur qui dicte une action reçoit immédiatement un message expliquant qu'il n'a pas les droits nécessaires, sans qu'aucun appel au parsing Groq ne soit déclenché (US-047)
- Un membre `editor` peut saisir, corriger et supprimer des événements comme un `owner`, mais reste bloqué sur la gestion des membres et des paramètres du potager (réservée à l'`owner`) (US-047)

### 🔧 Améliorations techniques
- Ajoute `app/services/permissions.py` : garde de rôle unique (`require_role`), matrice `lecteur < editor < owner` définie une seule fois, réutilisée par la couche services et par bot.py/main.py — jamais dupliquée (US-047)
- Toutes les fonctions d'écriture de `app/services/evenements.py` (création, correction, suppression, déplacement d'événements) vérifient désormais le rôle avant d'agir, en défense en profondeur (US-047)
- `bot.py` et `main.py` (`POST /parse`, `POST /voice`) appliquent le garde avant tout appel de parsing LLM, pour éviter la consommation de tokens Groq sur une action refusée (US-047)
- Une tentative d'action non autorisée est journalisée (log structuré `potager`) sans jamais remonter d'exception non gérée à l'utilisateur (US-047)

## [v3.21.0] — 2026-07-20

### 🚀 Nouveautés
- Ajoute la sélection et le changement de potager actif : un utilisateur membre d'un seul potager y est rattaché automatiquement, un utilisateur membre de plusieurs potagers choisit via la commande `/potager` (Telegram, boutons inline) ou le sélecteur de la barre du haut sur la PWA (US-046)
- Le choix du potager actif est immédiat et mémorisé durablement — plus besoin de le refaire à chaque session (US-046)
- Un compte qui n'appartient encore à aucun potager reçoit un message clair l'invitant à en créer un ou à en rejoindre un, aussi bien sur Telegram que sur la PWA (US-046)

### 🔧 Améliorations techniques
- Ajoute `app/services/potager_actif.py` : résolution du potager actif réel (`users.potager_actif_id` + `potager_membres`), remplace la valeur `DEFAULT_POTAGER_ID` figée en dur utilisée depuis US-040 (US-046)
- `bot.py` : le `TenantContext` résolu par le garde de liaison (US-045) est désormais réellement utilisé pour chaque lecture/écriture (potager réel, plus potager #1 pour tout le monde) — voir `app/services/context.current_context()` (US-046)
- `main.py` : sépare la dépendance FastAPI d'authentification en deux — `get_current_user` (identité seule, pour les endpoints qui n'ont pas besoin de potager, ex. génération de code de liaison Telegram) et `get_current_user_ctx` (identité + potager actif réel, pour tous les endpoints métier) (US-046)
- Ajoute `GET /potagers` et `POST /potagers/{id}/activer` (US-046)

### 💾 Base de données
- Ajoute `migrations/migration_v21.sql` (+ rollback) : colonne `users.potager_actif_id` (US-046)

### ⚠️ Breaking changes
- Deux comptes distincts membres de potagers différents ne partagent plus les mêmes données — jusqu'ici, tous les comptes lisaient/écrivaient dans le même potager #1 quelle que soit leur identité réelle (US-046)

## [v3.20.0] — 2026-07-20

### 🚀 Nouveautés
- Ajoute la liaison d'un chat Telegram à un compte web via un code à usage unique (6 caractères, valable 10 minutes) : génération depuis la PWA (icône ✉️ dans la barre du haut), saisie côté bot via `/lier CODE` ou en envoyant simplement le code (US-045)
- Un chat Telegram non relié reçoit désormais un message d'accueil expliquant la marche à suivre, au lieu d'être traité anonymement (US-045)

### 🔧 Améliorations techniques
- Ajoute `app/services/liaison_telegram.py` : génération de code (alphabet sans caractères ambigus), validation (code inconnu, expiré, déjà utilisé, chat déjà lié à un autre compte) (US-045)
- `bot.py` : la garde de liaison s'exécute en tout premier dans `handle_voice`, `handle_text`, **et sur chacune des commandes slash métier** (`/plan`, `/stats`, `/historique`, `/parcelle`, `/vendre`, `/corriger`, `/note`, `/meteo`, `/tts*`, `/version`...) — un chat non relié ne déclenche plus aucun appel Groq ni aucune lecture de données, quel que soit le point d'entrée utilisé ; seules `/start`, `/help` et `/lier` restent accessibles pour permettre l'onboarding (US-045)
- L'enregistrement des commandes passe désormais par un point d'entrée unique (`_enregistrer_commande`) qui applique le garde automatiquement, pour qu'une future commande ne puisse pas y échapper par oubli (US-045)
- Ajoute l'endpoint `POST /auth/lien/generer-code` (protégé par l'authentification web) et la commande `/lier` côté bot (US-045)

### 🐛 Corrections
- Corrige le décompte du TTL affiché sur la modale "Relier Telegram" qui indiquait systématiquement "Code expiré" dès la génération — le serveur renvoyait une heure d'expiration UTC sans indication de fuseau, que le navigateur interprétait à tort comme une heure locale (US-045)
- Corrige l'angle mort détecté en test manuel : un chat Telegram non relié pouvait consulter les parcelles et autres données via les commandes slash (ex. `/parcelle lister`), le garde initial ne couvrant que les messages vocaux/texte libre (US-045)

### 💾 Base de données
- Ajoute `migrations/migration_v20.sql` (+ rollback) : table `liaisons_telegram` (US-045)

### ⚠️ Breaking changes
- Un chat Telegram non relié à un compte web ne peut plus interagir avec le bot d'aucune façon (vocal, texte, ou commande slash métier) — il doit d'abord s'inscrire sur la PWA (US-044) puis se relier via `/lier` (US-045)

## [v3.19.0] — 2026-07-20

### 🚀 Nouveautés
- Ajoute la création de compte et la connexion par e-mail / mot de passe sur la PWA, avec écran dédié affiché tant qu'aucune session n'est active (US-044)
- La session reste active sans redemander le mot de passe : un token expiré déclenche un rafraîchissement automatique et transparent (US-044)

### 🔧 Améliorations techniques
- Ajoute `app/services/auth.py` : hachage des mots de passe (argon2), émission et vérification des JWT (access 15 min / refresh 30 jours) (US-044)
- Tous les endpoints métier de l'API (`/parse`, `/ask`, `/stats`, `/historique`, `/cultures`, `/plan`, `/godets`, etc.) exigent désormais un token JWT valide, sauf `/health` (US-044)
- Ajoute un rate-limit sur `/auth/login` et `/auth/register` pour limiter le brute-force (US-044)
- `frontend/src/lib/api.js` gère le stockage du token et rejoue automatiquement une requête après un rafraîchissement de session réussi (US-044)

### 💾 Base de données
- Ajoute `migrations/migration_v19.sql` (+ rollback) : colonnes `mot_de_passe_hash` et `email_verifie` sur `users` (US-044)

### ⚠️ Breaking changes
- La PWA et tout appelant de l'API doivent désormais s'authentifier (en-tête `Authorization: Bearer <token>`) pour accéder aux endpoints métier — un appel sans token valide renvoie `401` (US-044)

## [v3.18.1] — 2026-07-19

### 🐛 Corrections
- Corrige l'enregistrement possible d'une récolte (ou perte, arrosage...) sur une culture jamais semée ni plantée dans le potager — le garde-fou ajouté ne s'appliquait qu'aux messages parsés en un seul événement, et Groq segmente régulièrement une phrase citant plusieurs cultures ("cueilli 2 kilos de cerise, tomates, nord") en plusieurs événements dans la même réponse, ce qui laissait passer les cultures inconnues (US-049)
- Corrige l'enregistrement silencieux d'une récolte sur une parcelle où la culture/variété citée n'a jamais été plantée — la parcelle incohérente est désormais traitée comme non renseignée et redéterminée automatiquement (US-049, suite du correctif terrain)

### 🔧 Améliorations techniques
- Ajoute un point de validation unique et non contournable (`valider_evenement`) dans `app/services/evenements.py`, appelé par chacune des fonctions qui créent ou modifient un événement (création directe, confirmation, godet, observation, perte, correction manuelle), au lieu de contrôles dispersés côté `bot.py` propres à un seul chemin d'écriture (US-049)
- `bot.py` et `main.py` réutilisent cette validation unique pour l'expérience utilisateur (blocage avant confirmation, message explicite) au lieu de dupliquer la règle — élimine le risque de divergence entre deux implémentations du même contrôle ; `POST /parse` et `POST /voice` renvoient désormais `400` avec message explicite (au lieu de `500` générique) sur ce cas (US-049)

## [v3.18.0] — 2026-07-17

### 🔧 Améliorations techniques
- Ajoute une seconde ligne de défense contre les fuites de données entre potagers, au niveau PostgreSQL lui-même (Row-Level Security) — indépendante du scoping applicatif : même un futur bug de service qui oublierait un filtre `potager_id` ne pourrait plus exposer les données d'un autre potager (US-043)
- `database/db.py` arme automatiquement le contexte tenant (`SET LOCAL app.potager_id`) à l'ouverture de chaque requête entrante (bot Telegram, API FastAPI) à partir du `TenantContext` courant — une session sans ce contexte échoue explicitement plutôt que de renvoyer silencieusement aucune donnée (US-043)

### 💾 Base de données
- Ajoute `migrations/migration_v18.sql` (+ rollback) : crée le rôle applicatif non-superuser `app_user` (distinct du rôle admin des migrations/sauvegardes) et active Row-Level Security avec policies d'isolation par `potager_id` sur `evenements`, `parcelles`, `culture_config` (US-043)

### ⚠️ Breaking changes
- `DATABASE_URL` doit être reconfiguré pour utiliser `app_user` (et non plus le rôle admin) après application de `migration_v18.sql`, sans quoi la protection RLS reste inactive pour l'application — voir CLAUDE.md § « Rôle applicatif app_user » (US-043)

## [v3.17.0] — 2026-07-17

### 🔧 Améliorations techniques
- Toutes les fonctions de `app/services/` (événements, parcelles, stats, stock, plan) filtrent désormais systématiquement par `potager_id` — aucune donnée d'un potager ne peut plus apparaître dans les réponses adressées à un autre potager (US-042)
- `services.questions.repondre_question()` (mode `/ask`) applique une fenêtre glissante de 12 mois et une limite de 100 événements, et logue le nombre réel de tokens Groq consommés à chaque appel (cible < 1500, contre ~5000 avant l'agent SQL) (US-042)
- `llm/sql_agent.QueryAgent` accepte désormais un `potager_id` et scope toutes ses requêtes en conséquence (US-042)
- `utils/stock.py` et `utils/parcelles.py` acceptent un paramètre `potager_id` optionnel sur chacune de leurs fonctions de lecture — utilisé systématiquement par la couche services, sans impact sur les usages directs existants (US-042)

### 💾 Base de données
- Ajoute `migrations/migration_v17.sql` (+ rollback) : passe `potager_id` en `NOT NULL` sur `evenements` et `parcelles` une fois le backfill vérifié complet ; `culture_config.potager_id` reste volontairement nullable (fiches globales partagées entre potagers) (US-042)

### ⚠️ Breaking changes
- Aucun changement de comportement pour l'utilisateur final tant qu'un seul potager existe (potager #1) — le scoping devient significatif dès qu'un second potager sera créé (US-110/US-112)

## [v3.16.0] — 2026-07-16

### 🔧 Améliorations techniques
- Extrait toute la logique métier (événements, stats, stock, plan, questions) dans une nouvelle couche `app/services/`, appelée désormais par `bot.py` et `main.py` à la place de leurs propres accès directs à la base — l'isolation par potager à venir se codera à un seul endroit par fonction au lieu d'être dupliquée entre le bot et l'API (US-041)
- `POST /ask` et la branche `INTERROGER` de `POST /voice` (PWA) répondent désormais via l'agent SQL déjà utilisé côté Telegram (`services.questions.repondre_question`) au lieu d'envoyer tout l'historique brut au LLM — réponse plus rapide et coût Groq réduit sur ces deux points d'entrée (US-041)
- Supprime la duplication de l'héritage `type_organe_recolte` dans `POST /parse` (le même lookup `CultureConfig` était exécuté deux fois de suite)

## [v3.15.0] — 2026-07-12

### 🔧 Améliorations techniques
- Pose le socle de données multi-tenant (`users`, `potagers`, `potager_membres`) — chaque table métier (`evenements`, `parcelles`, `culture_config`) porte désormais une colonne `potager_id` optionnelle, sans aucun changement de comportement du bot ni de la PWA (US-040)

### 💾 Base de données
- Ajoute les tables `users`, `potagers`, `potager_membres` et la colonne `potager_id` sur `evenements`, `parcelles`, `culture_config` (migration_v16, rollback_v16) — préparation à l'isolation des données entre jardins, aucune donnée existante impactée (US-040)

## [v3.14.0] — 2026-07-10

### 🚀 Nouveautés
- Ajoute la commande `/note` pour consigner rapidement une observation de terrain (état sanitaire, arrosage, paillage, remarque générale) — l'assistant guide la saisie en demandant les informations pertinentes selon la catégorie choisie ; aussi accessible en dictant "je veux noter une observation" (US-038)
- Un récapitulatif s'affiche avant tout enregistrement, avec boutons Confirmer/Annuler (US-038)
- Affiche les observations dictées au bot directement dans le dashboard : une icône bulle de dialogue apparaît sur la parcelle (Plan) ou sur la culture (Stocks) selon que la note est localisée ou non, avec un aperçu dépliable au clic, paginé par blocs de 3 et un badge indiquant le nombre de notes (plafonné à "10+") (US-039)
- Une note liée à une culture et une variété précises, mais sans parcelle indiquée, est automatiquement rattachée à la bonne parcelle dans Plan si cette culture/variété n'y est actuellement cultivée qu'à un seul endroit ; sinon elle reste sur l'agrégat Stocks (US-039)
- Un seul panneau d'observations reste ouvert à la fois par écran — en ouvrir un nouveau referme automatiquement le précédent ; zone de clic de l'icône élargie pour un usage confortable au smartphone (US-039)

### 🐛 Corrections
- Corrige une hallucination Groq qui pouvait inventer une culture inexistante dans le texte dicté (ex : "paillage parcelle X" enregistré avec culture "ail" alors qu'aucun légume n'était mentionné) — toute culture extraite est désormais retirée si elle n'apparaît pas réellement dans le message (US-011)
- Corrige la culture/variété d'une note qui ne retrouvait pas le nom exact déjà utilisé en base (ex : "nain" dicté au lieu de "vert nain Contender") — la saisie est désormais rapprochée des valeurs déjà connues (correspondance exacte, proche, ou par mot-clé) avant enregistrement (US-038)
- Corrige l'API des observations qui retournait un texte nettoyé de sa catégorie — `GET /observations` renvoie maintenant le `commentaire` brut (préfixe `[Catégorie]` inclus), sans interprétation (US-039)

### 🔧 Améliorations techniques
- Les notes sont enregistrées comme un événement `observation` classique, sans ajout de colonne au modèle de données — la catégorie est conservée en préfixe du commentaire (US-038)
- Nouvel endpoint `GET /observations`, et `GET /plan` / `GET /stats` enrichis d'indicateurs `has_observations` / `nb_observations` (US-039)

## [v3.13.0] — 2026-07-09

### 🚀 Nouveautés
- Ajoute un statut "pépinière" sur une parcelle (`/parcelle modifier <nom> pepiniere=true`) — une serre ou un carré dédié aux semis en godet peut désormais être rattaché à un vrai lieu sans être compté comme une culture en pleine terre (US-037)
- Affiche le marqueur "🌱 pépinière" dans `/parcelle lister` pour repérer d'un coup d'œil les parcelles exclues du calcul de stock en terre

### 🐛 Corrections
- Corrige le stock affiché dans "Stocks cultures" qui pouvait montrer un total de graines déjà consommées en godet (ex : "75 graines") à la place du nombre réel de plants en terre, quand ces graines avaient été semées sur une parcelle réelle de type serre/pépinière
- Corrige le doublon d'affichage d'une même culture sous deux lignes distinctes ("Pépinière" et "Semis pleine terre") dans le dashboard Stocks

### 💾 Base de données
- Ajoute la colonne `parcelles.est_pepiniere` (migration_v15) — la parcelle "Non localisé" est automatiquement marquée pépinière lors de la migration

## [v3.12.0] — 2026-07-07

### 🚀 Nouveautés
- Ajoute la surface (m²) comme unité de semis à part entière, en plus des graines et des pieds — dicter "semé 2 m² de haricots à la volée" enregistre la surface telle quelle, sans jamais la convertir en nombre de pieds ou de graines (US-037)
- Le stock d'une culture est désormais alimenté directement par un semis en pleine terre (lié à une parcelle), même sans mise en godet ni plantation explicite — pour les cultures reproductives (haricot, petit pois...), les récoltes n'en décrémentent plus le stock de pieds actifs (US-037)
- Si la culture semée est inconnue, le bot demande maintenant si elle est végétative ou reproductive avant d'enregistrer, plutôt que de sauvegarder un événement sans classification agronomique (US-037)

### 🐛 Corrections
- Corrige la perte silencieuse de la quantité dictée lors d'un semis en m² — l'unité non reconnue faisait retomber sur "graines" en effaçant la valeur numérique (US-037)
- Corrige le calcul de surface occupée d'une parcelle (`/plan`) qui multipliait à tort un semis exprimé en m² par l'empreinte au pied de la culture, au lieu de compter la surface directement (US-037)
- Corrige l'affichage `/stats` et dashboard qui tronquait une surface fractionnaire (ex : 1.5 m²) en entier (US-037)

## [v3.11.0] — 2026-06-22

### 🚀 Nouveautés
- Ajoute le suivi du rendement en poids pour les cultures végétatives récoltées en pieds (salade, betterave, carotte...) — dicter "récolté 2 betteraves 250g" enregistre à la fois le nombre de pieds (stock) et le poids (rendement) (US-036)
- Le bot demande désormais combien de pieds ont été récoltés si seul un poids est dicté pour une culture végétative, plutôt que de risquer une déduction de stock erronée (US-036)
- Le graphique Rendements du dashboard et `/stats <culture>` (Telegram, détail par variété) affichent ce rendement cumulé pour les cultures végétatives pesées, comme pour les reproductrices (US-036)

### 🔧 Améliorations techniques
- Sépare dans `utils/stock.py` les récoltes en deux pools indépendants — "pièces" (déduction de stock) et "poids" (rendement) — pour toute culture, évitant tout mélange entre les deux quel que soit le type d'organe (US-036)

## [v3.10.0] — 2026-06-18

### 🚀 Nouveautés
- Ajoute un graphique météo SVG dans l'onglet Statistiques — températures min/max par barre dégradée ambre→bleu + précipitations en barres bleues
- Ajoute 4 KPI au-dessus du graphique : pic max°, creux min°, cumul pluie (mm), nombre de jours de pluie sur la période
- Ajoute un sélecteur de période 7 / 14 / 30 jours avec appel dynamique à `GET /meteo/history?days=N` (Open-Meteo Archive, zéro token Groq)

### 🐛 Corrections
- Corrige le sélecteur de date de référence (`DateRefPicker`) inopérant sur Chrome et Firefox desktop — utilise désormais `showPicker()` avec fallback `.click()`
- Corrige le scroll horizontal du graphique météo sur desktop — la molette convertit le scroll vertical en défilement horizontal (listener natif `{ passive: false }`)

### 🔧 Améliorations techniques
- Ajoute `api.meteoHistory(days)` dans `api.js` — centralisé avec les autres appels REST
- Ajoute les variables CSS `--g-rain`, `--g-rain-dim`, `--g-rain-line` en mode clair et sombre pour les couleurs météo précipitations

## [v3.9.1] — 2026-06-10

### 🐛 Corrections
- Corrige la vente de plants après sélection de variété par menu inline — `_vendu_variete_cb` appelait `_parse_and_save` (qui utilise `update.message`, `None` en contexte callback) au lieu de `_save_perte_item` (qui utilise `update.effective_message`, compatible callback)

## [v3.9.0] — 2026-06-10

### 🚀 Nouveautés
- Aligne les filtres date et culture côte à côte sur une seule ligne dans les vues Plan, Pépinière et Stocks — présentation compacte conforme à la maquette "filtre combiné"
- Affiche un badge ambre "X pied(s) vendu(s)" sur chaque carte pépinière quand des ventes ont été enregistrées
- Ajoute un bandeau récapitulatif en bas de la pépinière indiquant le total de pieds vendus sur la saison
- Affiche les ventes (🏷️) dans la timeline du panneau de détail d'une culture en pépinière

### 🔧 Améliorations techniques
- `DateRefPicker` et `CultureFilter` acceptent une prop `className` pour permettre leur intégration en mode inline sans casser les usages existants
- Endpoint `GET /godets/detail` retourne désormais un tableau `ventes` (id, date, quantite) en plus des semis, godets et plantations

## [v3.8.0] — 2026-06-10

### 🚀 Nouveautés
- Ajoute un sélecteur de date de référence `DateRefPicker` dans le header de chaque vue — permet de consulter l'état du potager à une date passée (US-031)
- La date de référence est **globale** : choisie sur un écran, elle persiste sur tous les autres sans resaisie (React Context + localStorage)
- Bouton amber visible quand une date passée est active ; clic `×` pour revenir à "Aujourd'hui"
- Ajoute un filtre culture harmonisé (`CultureFilter`) sur les vues Plan, Stocks et Pépinière — même composant, même placement, indépendant par écran (non persisté)
- La vue Historique respecte la date de référence globale comme borne haute (prioritaire sur le filtre `to` local)

### 🔧 Améliorations techniques
- Nouveau `AppContext` React (`context/AppContext.jsx`) — expose `dateRef`/`setDateRef`, persisté en `localStorage(potager_date_ref)`
- `api.js` — `plan()`, `stats()`, `godets()` acceptent un paramètre `dateRef` optionnel transmis comme `?date_ref=`
- Tous les `useEffect` de chargement dépendent maintenant de `[refresh, dateRef]` — refetch automatique à chaque changement de date
- Build React prod vérifié (✓ 2323 modules, 0 erreur)

## [v3.7.2] — 2026-06-10

### 🐛 Corrections
- Corrige le flux `vendu` qui demandait une parcelle (les ventes de pépinière n'ont pas de parcelle) — `vendu` et `perte_godet` sont maintenant exclus du bloc de sélection de parcelle (US-021)
- Ajoute la disambiguation de variété pour `vendu` : auto-remplie si une seule variété en godet, menu inline `🪴 variété (N en godet)` si plusieurs — identique au comportement de `récolte`

## [v3.7.1] — 2026-06-10

### 🐛 Corrections
- Corrige l'affichage "0 plants" dans `/plan` pour les cultures récemment plantées en petite quantité — la distribution proportionnelle des pertes sans variété produisait un arrondi bas (`int(0.56) = 0`) ; utilise désormais `round()` (`round(0.56) = 1`)
- Étend la disambiguation de variété avant confirmation aux actions `perte` sans contexte godet : auto-remplissage si une seule variété active au jardin, menu inline si plusieurs (comportement identique à `récolte`)

## [v3.7.0] — 2026-06-10

### 🚀 Nouveautés
- Ajoute un paramètre `date_ref` optionnel (YYYY-MM-DD) sur les endpoints `GET /stats`, `GET /plan`, `GET /godets` et `GET /historique` — reconstitue l'état du potager à une date passée (US-030)
- Ajoute le support des dates dans les commandes Telegram `/plan 01/05/2025` et `/stats tomate 2025-05-01` — affiche une bannière 📅 quand une date passée est active (US-030)
- Retourne `date_ref_effective` dans chaque réponse d'endpoint — indique la date réellement utilisée pour le calcul

### 🔧 Améliorations techniques
- Ajoute `_cutoff_dt()` dans `utils/stock.py` — helper de borne temporelle partagé par toutes les fonctions de calcul
- Propage `date_ref` dans 6 fonctions de calcul : `calcul_stock_cultures`, `calcul_semis`, `calcul_semis_par_culture`, `calcul_stock_par_variete`, `calcul_godets`, `calcul_godets_par_culture`
- Propage `date_ref` dans `calcul_occupation_parcelles` — le calcul d'âge J+ est relatif à la date de référence et non à aujourd'hui
- Ajoute `_parse_date_arg()` et `_looks_like_date()` dans `bot.py` — parsing robuste JJ/MM/AAAA et YYYY-MM-DD avec détection d'erreur de format (US-030 CA14)
- Ajoute 17 tests dans `tests/test_us030_date_reference.py` couvrant CA1-CA16 (17/17 verts)

## [v3.6.0] — 2026-06-09

### 🚀 Nouveautés
- Ajoute un panneau de détail (bottom sheet) sur chaque carte pépinière affichant la timeline complète semis → lot(s) godet → plantation (US-029)
- Ajoute l'endpoint `GET /godets/detail?culture=X&variete=Y` retournant les événements liés par `origine_graines_id` et `source_evenement_ids`

### 🐛 Corrections
- Corrige le taux de réussite pépinière qui pouvait dépasser 100% quand `nb_graines_semees` était renseigné sur un événement `mise_en_godet` — le calcul remonte désormais au semis parent via `origine_graines_id`

### 🔧 Améliorations techniques
- Redesign complet de la vue Pépinière : ArcCounter SVG circulaire (vert/ambre/rouge), strip 3 métriques, badge taux coloré, zone commentaire contextuelle et alerte verte pour les cultures entièrement plantées
- Ajoute `api.godetsDetail()` côté client pour alimenter le panneau de détail

## [v3.5.0] — 2026-06-08

### 🚀 Nouveautés
- Ajoute le chaînage complet du cycle de vie semis → godet → plantation via la colonne `source_evenement_ids` (US-029)
- Hérite automatiquement la variété du godet lors d'une plantation sans variété précisée, si une seule variété est active en pépinière (US-029 CA5)
- Lie automatiquement chaque mise en godet à son semis parent via `origine_graines_id` (US-029 CA3/CA4)

### 🐛 Corrections
- Corrige le bug CA6/CA6-reverse qui annulait mutuellement la déduction des stocks godet, causant un affichage de stock erroné (US-029 CA10)

### 🔧 Améliorations techniques
- Ajoute `_find_plantation_sources()` dans `utils/stock.py` : résolution FIFO multi-lots avec allocation sur les godets les plus anciens (US-029 CA7/CA8)
- Ajoute 12 tests dans `tests/test_us029_chainagecomplet.py` couvrant CA1/CA5/CA7/CA8/CA9/CA10 (12/12 verts)
- Ajoute `mise_en_godet` et `perte` dans le mapping `_normalize_action_search` et le prompt LLM du mode /corriger

### 💾 Base de données
- Ajoute la colonne `source_evenement_ids TEXT NULL` sur la table `evenements` (migration_v14.sql)
- Rétroalimente `source_evenement_ids` et `variete` pour les plantations historiques sans variété dont la culture a une variété unique en godet

## [v3.4.0] — 2026-06-06

### 🚀 Nouveautés
- Ajoute la vue Pépinière complète : 2 tuiles résumé (total plants + taux germination moyen), carte compacte par variété avec grand chiffre coloré (vert/orange/rouge) + barre de stock résiduel (US-026)
- Encart "Tout planté ✓" listant les cultures entièrement transplantées en parcelle (US-026 CA5)

### 🔧 Améliorations techniques
- Refactore `GET /godets` — utilise `calcul_godets()` au lieu du scan événement par événement ; retourne `{en_attente, tout_plante, total}` (US-026)
- Ajoute param `include_epuises: bool` à `calcul_godets()` pour exposer les godets à stock=0 (US-026 CA4/CA5)
- Ajoute 10 tests de contrat dans `tests/test_us026_pepiniere_frontend.py` couvrant CA1–CA6 (10/10 verts)
- Met à jour `tests/test_us023_frontend_api.py::test_us023_ca3` au nouveau format `/godets`
- Met à jour `tests/test_us_mise_en_godet.py` CA7/CA8 au nouveau format `en_attente` / `tout_plante`

## [v3.3.0] — 2026-06-05

### 🚀 Nouveautés
- Ajoute la vue Historique complète : chips filtres action défilants, filtre texte culture, sélecteur période from/to, pagination chevrons (US-027)
- Enrichit `GET /historique` : pagination offset/limit, filtres from/to date, format `{total, evenements}` avec `type_action` (US-027)

### 🔧 Améliorations techniques
- Ajoute `joinedload(Evenement.parcelle_rel)` sur `/historique` pour éviter N+1 queries
- Ajoute 9 tests de contrat dans `tests/test_us027_historique_frontend.py` couvrant CA1–CA7 (9/9 verts)
- Ajoute les scénarios Gherkin dans `backlog/US-027_historique-evenements-frontend.md`

## [v3.2.0] — 2026-06-05

### 🚀 Nouveautés
- Ajoute la vue Stocks cultures complète : deux sections végétatif/reproducteur, résumé en 3 tuiles, filtre de recherche en temps réel (US-025)
- Ajoute le graphe comparatif semis/récolte/perte (Recharts BarChart groupé, limité à 10 cultures) (US-025)

### 🔧 Améliorations techniques
- Ajoute 8 tests de contrat dans `tests/test_us025_stocks_frontend.py` couvrant CA1–CA6 (8/8 verts)
- Ajoute les scénarios Gherkin manquants dans `backlog/US-025_stocks-cultures-frontend.md`

## [v3.1.0] — 2026-06-05

### 🚀 Nouveautés
- Ajoute la vue Plan du dashboard : carte par parcelle avec cultures, badges végétatif/reproducteur, barre d'occupation (US-024)
- Ajoute l'endpoint `GET /plan` sur FastAPI : liste parcelles actives + cultures en cours + occupation_pct

### 🔧 Améliorations techniques
- Ajoute `api.plan()` dans le client API frontend
- Ajoute 8 tests contrat `tests/test_us024_plan_frontend.py` couvrant CA1–CA6 + edge (8/8 verts)

## [v3.0.0] — 2026-06-05

### 🚀 Nouveautés
- Ajoute le dashboard frontend React/Vite — 5 vues (Plan, Stocks, Pépinière, Historique, Stats) accessibles depuis le navigateur sans passer par Telegram (US-023)
- Ajoute le client API centralisé `frontend/src/lib/api.js` — tous les appels FastAPI configurables via `VITE_API_URL` (dev via tunnel SSH, prod via domaine)
- Ajoute le middleware CORS sur FastAPI — autorise les origines Netlify et dev local Vite (localhost:3000, localhost:5173)

### 🔧 Améliorations techniques
- Crée le socle frontend : Vite + React 18 + Tailwind CSS + Lucide React + Recharts
- Ajoute les composants génériques `LoadingSkeleton` et `ApiError` réutilisables dans toutes les vues
- Ajoute la bottom tab bar mobile-first (5 onglets, couleur #1D9E75) et le toggle dark/light persisté en localStorage
- Ajoute 8 tests de contrat API dans `tests/test_us023_frontend_api.py` couvrant CA1–CA6 + edge

### ⚠️ Breaking changes
- Incrémente la version en MAJOR (2.x → 3.0) : ajout d'un frontend complet constitue une évolution majeure du produit

## [v2.27.0] — 2026-06-04

### 🚀 Nouveautés
- Déduit les plants placés en pleine terre du stock de godets pépinière par variété (US-022) : `stock_godet = Σ repiqués − Σ plantés`
- Complète la chaîne de traçabilité `semis → godet → plantation` initiée par US-017

### 🔧 Améliorations techniques
- Enrichit `calcul_godets_par_culture()` dans `utils/stock.py` : ajoute les champs `nb_plantes`, `stock_residuel_godet` et filtre automatiquement les variétés à stock nul (CA4)
- Rattache automatiquement une plantation sans variété à la variété unique en godet ; log WARNING si plusieurs variétés (CA6)
- Met à jour l'affichage section `🪴 Pépinière` dans `/stats <culture>` : affiche le stock résiduel avec détail `(X repiqués · Y plantés)` (CA3)
- Ajoute 10 tests unitaires dans `tests/test_us022_deduction_godet_plantation.py` couvrant CA1–CA7

## [v2.26.0] — 2026-05-08

### 🚀 Nouveautés — PWA Voice Assistant (iPhone)
- Ajoute le endpoint `POST /voice` : blob audio MediaRecorder → Groq Whisper → classification intent → parse/ask → JSON `{ reponse, intent, texte, recap, session_id }`
- Remplace Web Speech API (non disponible en PWA iOS) par **MediaRecorder** côté client — compatible iOS Safari 14.3+ et Android Chrome
- Détection automatique du format audio : `audio/webm;codecs=opus` (Chrome/Android) ou `audio/mp4` (iOS Safari)
- Sessions conversationnelles in-memory (multi-tours) : les 5 derniers échanges sont conservés par `session_id` (UUID persisté en `localStorage`)
- Synthèse vocale iOS : réponse lue par `SpeechSynthesis` immédiatement après la réponse serveur
- Mode **écoute automatique** (toggle) : le micro reprend automatiquement après la lecture de la réponse
- Ajout `apple-touch-icon` et `theme-color` pour l'installation sur l'écran d'accueil iPhone

### 🔧 Améliorations techniques
- Ajoute `transcribe_audio()` dans `llm/groq_client.py` — transcription Whisper côté serveur (Groq)
- Ajoute `classify_intent_pwa()` dans `llm/groq_client.py` — classification ACTION/INTERROGER via Groq (~8 tokens de sortie)
- Ajoute `python-multipart>=0.0.9` dans `requirements.txt` (requis pour `UploadFile` FastAPI)
- Crée `static/sw.js` — service worker basique (cache-first sur assets statiques, réseau sur API)
- Met à jour `static/manifest.json` : `lang`, `purpose: maskable`, `shortcuts`
- Crée `static/icon.png` — icône 192×192 verte (#2d6a4f) pour l'écran d'accueil
- Ajoute un bandeau d'avertissement micro si `getUserMedia` est refusé (guidage iOS Réglages)

## [v2.25.0] — 2026-05-01

### 🚀 Nouveautés
- Flux conversationnel DEPLACER (US-007) : réassocier une culture à une nouvelle parcelle en un seul échange
- Détection vocale et textuelle des phrases "associer/déplacer/rattacher/changer parcelle + culture" (CA1, CA10)
- Si plusieurs variétés détectées : demande de sélection (CA4) ; variété unique → saut direct (CA3)
- Liste des parcelles avec occupation actuelle (🟢 Libre / 📍 occupée) via `calcul_occupation_parcelles` (CA5)
- Parcelle inconnue acceptée sans erreur : créée automatiquement à la confirmation (CA6)
- Récapitulatif avant confirmation : culture, variété, parcelle cible, nb plantations concernées (CA7)
- UPDATE groupé uniquement sur les événements `plantation` + trace `[DÉPL YYYY-MM-DD] parcelle: ancienne → nouvelle` dans `texte_original` (CA8)
- Culture non détectée → mode `depl_culture_ask` avec demande explicite (CA11)
- Annulable à tout moment ("annuler" / "menu" / "retour") avec reset complet de l'état (CA9)

### 🔧 Améliorations techniques
- Ajoute `DEPLACER` à `INTENTS` et au prompt `_CLASSIFY_PROMPT` avec 8 exemples vocaux
- Ajoute `MODES_DEPLACER` set et bypass dans `handle_voice` / `handle_text` (identique au pattern `MODES_CORR`)
- Ajoute `_is_deplacer_request()` et `_extract_culture_deplacer()` (regex, 0 token Groq pour les cas nominaux)
- Ajoute fonctions `_depl_start()`, `_depl_variete_select()`, `_depl_show_parcelles()`, `_depl_parcelle_select()`, `_depl_confirm()`, `_depl_reset()`
- Ajoute 14 tests unitaires dans `tests/test_us007_reassocier_culture.py` couvrant CA1–CA11

## [v2.24.0] — 2026-04-27

### 🚀 Nouveautés
- Sélection guidée de parcelle dans le flux de confirmation (US-021 CA8–CA12) : si aucune parcelle n'est détectée, un menu inline liste toutes les parcelles actives + bouton "📍 Sans parcelle"
- Résumé mis à jour avec la parcelle choisie avant les boutons ✅ Confirmer / ❌ Annuler (CA9)
- Choix "Sans parcelle" → enregistrement avec `parcelle_id = NULL` (CA10)
- Si aucune parcelle active en base → confirmation directe sans menu intermédiaire (CA11)
- Le TTL de 60 s s'applique à l'ensemble du flux, y compris pendant la sélection de parcelle (CA12)

### 🔧 Améliorations techniques
- `_build_action_summary()` affiche "❓ non détectée" quand la parcelle manque et que le menu est affiché (`_parcelle_demandee` flag)
- `_parse_and_save()` insère l'étape de sélection de parcelle avant la confirmation finale (CA8/CA11)
- `_action_confirm_cb()` gère trois phases : sélection parcelle → confirmation → sauvegarde, annulation valide à tout moment
- Ajoute 5 tests unitaires CA8–CA12 dans `tests/test_us021_confirmation_enregistrement.py` (14 tests au total)

## [v2.23.0] — 2026-04-27

### 🚀 Nouveautés
- Ajoute `/parcelle supprimer <nom>` — soft-delete avec boutons inline ✅/❌ (US-009)
- Réaffecte atomiquement tous les événements liés en *Non localisé* (`parcelle_id = NULL`) lors de la suppression
- Affiche "Non localisé" dans `/historique` pour les événements sans parcelle (CA8)

### 🔧 Améliorations techniques
- Ajoute `supprimer_parcelle()` dans `utils/parcelles.py` — opération atomique (réaffectation + soft-delete en un seul commit)
- Ajoute callback `_parcelle_suppr_cb()` pour gérer les boutons `parcelle_suppr_confirm:<id>` et `parcelle_suppr_cancel`
- Enregistre `CallbackQueryHandler(_parcelle_suppr_cb, pattern=r"^parcelle_suppr_")` dans `main()`
- Ajoute 9 tests unitaires dans `tests/test_us009_supprimer_parcelle.py`

## [v2.22.0] — 2026-04-27

### 🚀 Nouveautés
- Ajoute une étape de confirmation avant tout enregistrement d'action en base (US-021) : résumé lisible + boutons ✅ Confirmer / ❌ Annuler
- Annulation automatique après 60 s d'inactivité (CA4/CA5) — aucune sauvegarde parasite
- Les intents interrogation, stats et historique restent exécutés directement, sans confirmation (CA6)

### 🔧 Améliorations techniques
- Extrait la logique de sauvegarde DB dans `_do_save_items()` — réutilisable par le callback de confirmation
- Ajoute `_ACTION_PENDING` dict et `_ACTION_TIMEOUT = 60` pour la state machine de confirmation par user_id
- Ajoute `_build_action_summary()` pour construire le résumé lisible (1 ou N actions)
- Ajoute callback handler `_action_confirm_cb()` enregistré sur le pattern `^action_`
- Ajoute 9 tests unitaires dans `tests/test_us021_confirmation_enregistrement.py`

## [v2.21.0] — 2026-04-24

### 🚀 Nouveautés
- Ajoute la sélection assistée de variété lors d'une mise en godet ambiguë (US-019) :
  - CA1 : plusieurs variétés en pépinière → menu inline avec boutons par variété et stock restant
  - CA2 : une seule variété en stock → confirmation automatique pré-remplie
  - CA3 : aucun semis actif pour la culture → avertissement + choix d'enregistrer quand même ou annuler
  - CA4 : variété déjà précisée dans la commande → court-circuit, sauvegarde directe inchangée
  - CA5 : timeout 60 s → annulation automatique du pending avec message utilisateur

### 🐛 Corrections
- Corrige les assertions `🌱 *Stock plants actuel :*` dans les tests bot (section renommée en v2.20)
- Corrige l'assertion emoji `📅` dans test_us_stats_detail_variete (code utilise `🗓️`)

### 🔧 Améliorations techniques
- Ajoute `_GODET_PENDING` dict (state machine par user_id) et timeout `_GODET_TIMEOUT = 60`
- Ajoute helper `_save_godet_item()` pour factoriser la sauvegarde godet post-sélection
- Ajoute callback handler `_godet_variete_cb()` pour gérer les réponses inline (godet_var, godet_confirm, godet_cancel, godet_force)
- Enregistre `CallbackQueryHandler(_godet_variete_cb, pattern=r"^godet_")` dans `main()`
- Ajoute 8 tests unitaires dans `tests/test_us019_godet_selection_variete.py`

## [v2.20.0] — 2026-04-24

### 🚀 Nouveautés
- Ajoute la section `🪴 Pépinière` dans `/stats <culture>` — affiche les plants en godet par variété avec taux de réussite et date (US-018)
- Affiche le stock résiduel de semis par variété dans `/stats <culture>` — "X en godet · Y restantes" (US-017)
- Affiche le stock résiduel de semis dans `/stats` global — compteur de plants restants après mise en godet (US-017)

### 🐛 Corrections
- Corrige la sémantique `mise_en_godet` dans le prompt LLM : "mise en godet de 10 graines" est désormais interprété comme 10 plants repiqués et non des graines brutes (US-016)
- Corrige le récapitulatif de mise en godet : libellés "Plants repiqués" et "Graines en barquette d'origine" (US-016)
- Corrige le calcul du stock semis : la déduction utilise désormais `nb_plants_godets` (plants repiqués) et non `nb_graines_semees` (barquette d'origine) (US-017)

### 🔧 Améliorations techniques
- Renomme la clé `graines_en_godet` en `plants_en_godet` dans `calcul_semis()` pour cohérence sémantique
- Ajoute `calcul_godets_par_culture()` dans `utils/stock.py` pour agréger les godets par variété d'une culture
- Enrichit `calcul_semis_par_culture()` avec les champs `plants_en_godet` et `stock_residuel` par variété

## [v2.19.0] — 2026-04-21

### 🚀 Nouveautés
- Ajoute la section `🌱 Semis en cours` dans `/stats [culture]` — tous les semis de la culture sont visibles avec variété en gras, quantité et date (US-014)
- Ajoute `calcul_semis_par_culture()` dans `utils/stock.py` pour requêter les semis par culture et variété (US-014)
- Ajoute la règle d'exécution des agents dans `CLAUDE.md` — lecture obligatoire du fichier `.agent.md` avant toute action (process)

### 🐛 Corrections
- Corrige la sauvegarde silencieuse d'événements avec `action=None` : la validation bloque désormais tout JSON sans action et reroute vers le flux interrogation (US-011)
- Corrige `classify_intent()` : "affiche", "montre", "détail" classifiés INTERROGER/STATS même sans "?" en fin de phrase (US-010)
- Corrige `/stats [culture]` : une culture avec uniquement des semis (sans plantation) est maintenant affichée au lieu de "Aucune donnée" (US-014)

### 🔧 Améliorations techniques
- Améliore la présentation `/stats [culture]` : dates et récoltes sur une seule ligne, `(planté X, perdu Y)` affiché uniquement en cas de perte réelle (US-014)
- Améliore `_extract_stats_culture()` : reconnaît "affiche le détail de X", "montre le détail sur X", "infos sur X", "détail X" → route vers `/stats [culture]` (US-010)
- Remplace `📅` par `🗓️` dans les affichages de dates (présentation)
- Renforce l'Orchestrateur-US : lecture obligatoire de chaque fichier sous-agent avant exécution, confirmation d'étape requise (process)

### 🧪 Tests
- Ajoute `tests/test_us014_stats_semis.py` — 15 cas CA1→CA7 couvrant semis, non-régression plantations et isolation cultures (US-014)

## [v2.18.0] — 2026-04-21

### 🐛 Corrections
- Corrige l'affichage erroné des récoltes dans la section Semis de `/stats` : les récoltes appartiennent toujours aux plantations, jamais aux semis (US-014)
- Les itinéraires culturaux décalés (semis lancés après des plants déjà en production) sont maintenant correctement représentés sans double-comptage (US-014)

### 🚀 Nouveautés
- `/stats [culture]` : les semis sont désormais visibles dans le bloc variété correspondant avec quantité et date (`🌱 20 graines semées · 📅 20 avr`) (US-014)
- `/stats [culture]` : les semis sans plantation correspondante sont listés dans une section dédiée "Semis sans plantation correspondante" (US-014)
- `/stats [culture]` : une culture avec uniquement des semis (pas encore de plantation) est maintenant affichée (plus de "Aucune donnée") (US-014)
- Nouvelle fonction `calcul_semis_par_culture(db, culture)` dans `utils/stock.py` (US-014)

### 🧪 Tests
- Ajout de `tests/test_us014_stats_semis.py` — 15 cas couvrant CA1→CA7 + non-régression (US-014)

## [v2.17.0] — 2026-04-20

### 🚀 Nouveautés
- Ajoute l'agent SQL `llm/sql_agent.py` pour répondre aux questions analytiques sans appel Groq (US-012)
- Ajoute `extract_intent_query()` dans `groq_client.py` — extraction d'intent question en ~100 tokens (US-012)
- Ajoute `utils/validation.py` — validation post-parsing Python pur avec whitelist d'actions canoniques (US-011)

### 🐛 Corrections
- Corrige les fausses entrées créées quand une question passe dans `_parse_and_save()` : la validation US-011 filtre les hallucinations Groq avant toute sauvegarde (US-011)
- Corrige le mode interrogation qui consommait ~5 000 tokens Groq par question : désormais ~100 tokens via SQL agent (US-012)

### 🔧 Améliorations techniques
- Refactorise `_ask_question()` dans `bot.py` : supprime l'appel à `repondre_question()` et `build_question_context()`, remplace par `extract_intent_query()` + `query_agent_answer()` (US-012)
- Ajoute la validation `validate_parsed_action()` dans `_parse_and_save()` après `_normalize_items()` avec log WARNING sur chaque rejet (US-011)
- Ajoute 27 tests dans `tests/test_us011_validation.py` et `tests/test_us012_sql_agent.py`

## [v2.16.0] — 2026-04-20

### 🚀 Nouveautés
- Améliore la classification d'intention pour distinguer questions et actions potager (US-010)
- Ajoute 13 tests unitaires couvrant CA1–CA6, edge cases et erreur API dans `tests/test_us010_classify_intent.py`

### 🐛 Corrections
- Corrige la classification erronée de questions en ACTION : "Combien de tomates ?" n'est plus enregistré comme action (US-010)

### 🔧 Améliorations techniques
- Enrichit `_CLASSIFY_PROMPT` avec 30+ exemples explicites (questions vs actions) et deux règles de priorité absolue
- Ajoute des contre-exemples ❌ inline dans le prompt pour réduire les faux positifs ACTION sur les questions

## [v2.15.0] — 2026-04-16

### 🚀 Nouveautés
- Ajoute la commande `/version` au bot Telegram : affiche le numéro de version, le SHA git court du commit courant et l'environnement actif (`APP_ENV`) (US-008)
- Ajoute le fichier `VERSION` à la racine du projet comme source de vérité unique pour la version sémantique

### 🔧 Améliorations techniques
- `GET /health` lit désormais la version depuis le fichier `VERSION` au lieu de la valeur codée en dur `"2.0-groq"`
- `FastAPI(version=...)` utilise également le fichier `VERSION`
- Fonctions utilitaires `_lire_version()` et `_lire_git_sha()` avec gestion défensive (fichier absent → `"inconnue"`, git indisponible → `"inconnu"`)
- Ajoute `/version` dans la liste des commandes affichée par `/help`
- Ajoute 10 tests couvrant les CA1 à CA6 dans `tests/test_us008_version_command.py`

## [v2.14.1] — 2026-04-16

### 🐛 Corrections
- Corrige le crash de `/corriger` (`DetachedInstanceError`) causé par la migration v12 : `e.parcelle` déclenchait un lazy load SQLAlchemy après fermeture de session dans `_corr_start`, `_corr_search`, `_corr_select` et `_corr_confirm`
- Corrige l'affichage de `1504 kg` au lieu de `5.5 kg` dans `/stats` : les récoltes en unités mixtes (kg/g) étaient additionnées sans normalisation dans `calcul_stock_cultures`
- Corrige les récoltes sans variété ignorées dans `/stats [culture]` : elles sont désormais rattachées à la variété plantée quand une seule variété existe, ou affichées sous "Variété non précisée" sinon

### 🔧 Améliorations techniques
- Ajoute `selectinload(Evenement.parcelle_rel)` dans `_find_candidates` pour charger la relation en session avant fermeture
- Extrait la logique de normalisation d'unités (`_to_g` / `_best_unite`) dans `calcul_stock_cultures`, cohérente avec `calcul_semis`
- Met à jour `CLAUDE.md` avec la liste complète des commandes Telegram (17 commandes slash, claviers inline, intents vocaux, flux correction)

## [v2.14.0] — 2026-04-13

### 🚀 Nouveautés
- Ajoute `/parcelle renommer <ancien> <nouveau>` pour renommer une parcelle et propager le changement sur tous les événements liés (US-006)

### 🔧 Améliorations techniques
- Ajoute `rename_parcelle` dans `utils/parcelles.py` avec propagation atomique sur les événements associés
- Met à jour `_HELP_PARCELLE`, `USAGE` et les imports dans `bot.py`
- Ajoute 26 tests couvrant les cas CA1 à CA9 dans `tests/test_us_006_renommer_parcelle.py`

## [v2.13.0] — 2026-04-11

### 🚀 Nouveautés
- Ajoute l'aide contextuelle par mot-clé : `/help parcelle`, `/help semis`, `/help godet`, `/help recolte`, `/help stock`, `/help stats` (US_Aide_contextuelle_par_commande)
- Enrichit `/help` sans argument d'une section "Aide ciblée" listant les thèmes disponibles ; mot-clé inconnu → liste des mots-clés valides (US_Aide_contextuelle_par_commande)
- Ajoute `/parcelle modifier [nom] clé=valeur...` pour mettre à jour exposition, superficie ou ordre d'une parcelle existante (US_Plan_occupation_parcelles)
- Ajoute `/parcelle lister` et son alias `/parcelles` pour lister toutes les parcelles (US_Plan_occupation_parcelles)
- Enrichit `/parcelle ajouter` pour accepter `[exposition]` et `[superficie]` en paramètres positionnels (US_Plan_occupation_parcelles)

### 🔧 Améliorations techniques
- Ajoute `update_parcelle` dans `utils/parcelles.py` avec validation des champs via `_CHAMPS_MODIFIER`, lève `LookupError` si parcelle introuvable et `ValueError` si paramètre inconnu
- Ajoute les constantes statiques `_HELP_PARCELLE`, `_HELP_SEMIS`, `_HELP_GODET`, `_HELP_RECOLTE`, `_HELP_STOCK`, `_HELP_STATS`, `_HELP_CONTEXTUEL` dans `bot.py`
- Transmet `exposition` et `superficie_m2` depuis le handler `parcelle_confirm` lors de la confirmation de création

## [v2.12.0] — 2026-04-11

### 🚀 Nouveautés
- Ajoute `/plan` : vue globale du potager par parcelle avec cultures actives, âge J+ de chaque culture et alertes ⚠️ récolte imminente (végétatif ≥ 45 j, reproducteur ≥ 90 j) (US_Plan_occupation_parcelles #18)
- Ajoute `/plan [nom]` : vue détaillée d'une parcelle spécifique, insensible à la casse
- Ajoute `/parcelle ajouter [nom]` : création de parcelle avec refus sur doublon exact et demande de confirmation si variante proche (distance Levenshtein ≤ 2)
- Signale les parcelles libres avec 🟢 et regroupe les cultures sans parcelle dans "Non localisé"
- Reconnaît les commandes vocales "plan du potager" et "plan parcelle [nom]" et les route vers `/plan`

### 🔧 Améliorations techniques
- Ajoute `utils/parcelles.py` : `normalize_parcelle_name`, `levenshtein_distance`, `find_doublon`, `create_parcelle`, `get_all_parcelles`, `calcul_occupation_parcelles`
- Ajoute `cmd_plan`, `cmd_parcelle`, `_extract_plan_parcelle()` et les handlers `/plan` et `/parcelle` dans `bot.py`

### 💾 Base de données
- Ajoute le modèle SQLAlchemy `Parcelle` dans `database/models.py` (colonne `nom_normalise` UNIQUE)
- Ajoute `migration_v10.sql` : création de la table `parcelles` avec prépopulation depuis `evenements`

## [v2.11.0] — 2026-04-09

### 🚀 Nouveautés
- Ajoute `/stats [culture]` : affiche le détail par variété avec nombre de plants, quantité récoltée et période (date plantation → dernière récolte ou "en cours") (US_Stats_detail_par_variete)
- Ajoute un hint en pied de `/stats` : "Pour le détail d'une variété : /stats [culture]"
- Groupe les plants sans variété renseignée sous "Variété non précisée"
- Retourne "Aucune donnée pour [culture]" si la culture est inconnue
- Reconnaît la commande vocale "stats [culture]" et la redirige vers `/stats [culture]`

### 🔧 Améliorations techniques
- Ajoute `calcul_stock_par_variete(db, culture)` et `format_variete_bloc_telegram(v)` dans `utils/stock.py`
- Ajoute `_extract_stats_culture(texte)` dans `bot.py` pour l'extraction de la culture depuis une commande vocale (CA8)
- Modifie `cmd_stats` pour brancher sur le détail variété quand un argument culture est fourni
- Insensible à la casse pour le nom de la culture

## [v2.10.0] — 2026-04-08

### 🚀 Nouveautés
- Ajoute l'enregistrement d'une mise en godet avec calcul automatique du taux de réussite de germination (nb_plants_godets / nb_graines_semees) (US_Enregistrer_mise_en_godet)

### 🔧 Améliorations techniques
- Ajoute `mise_en_godet` dans `ACTION_MAP` avec ses synonymes vocaux et dans le prompt d'intention du bot
- Ajoute les champs `nb_graines_semees` et `nb_plants_godets` dans le schéma JSON Groq et l'exemple Gherkin du `PARSE_PROMPT`
- Spécialise `_build_recap` pour afficher le taux de réussite uniquement pour `mise_en_godet`
- Isole `mise_en_godet` du domaine stock actif : ne modifie pas `calcul_stock_cultures`

### 💾 Base de données
- Ajoute `migration_v7.sql` : colonnes `nb_graines_semees INTEGER` et `nb_plants_godets INTEGER` (nullable) sur la table `evenements`
- Ajoute les colonnes `nb_graines_semees` et `nb_plants_godets` dans le modèle SQLAlchemy `Evenement`

## [v2.9.0] — 2026-04-07

### 🚀 Nouveautés
- Ajoute la commande `/help` : aide en ligne synthétique en français, optimisée mobile, message unique ≤ 4096 chars (commandes, actions, mots-clés navigation, exemples de questions), sans appel Groq (US_Commande_help_aide_mobile)
- Ajoute la mention `📖 Tapez /help pour l'aide en ligne.` dans le message de bienvenue `/start`

## [v2.8.2] — 2026-04-03

### 🐛 Corrections
- Corrige `calcul_semis` dans `utils/stock.py` : l'agrégation des récoltes écrasait les entrées précédentes au lieu de les accumuler quand une même culture avait des récoltes en unités différentes (ex : 1.0 kg puis 500 g pour les carottes) — la carotte passe de "500.0 g récoltés (1 fois)" à "1.5 kg récoltés (2 fois)"

### 🔧 Améliorations techniques
- Normalise les unités de récolte en grammes lors de l'addition (kg→g, g→g), puis restitue dans l'unité la plus lisible (kg si ≥ 1000 g, sinon g)

## [v2.8.1] — 2026-04-03

### 🐛 Corrections
- Corrige `calcul_semis` dans `utils/stock.py` : le GROUP BY sur `(culture, unite)` causait un sous-comptage des semis quand une même culture avait des enregistrements avec des unités différentes (ex : NULL et 'graines') — radis passait de 1 à 3 semis (valeur réelle)

## [v2.8.0] — 2026-04-03

### 🚀 Nouveautés
- Ajoute la synthèse des semis dans les statistiques Telegram, classés par type de récolte (végétatif / reproducteur) avec les récoltes déjà réalisées (US_Afficher_synthese_semis_dans_stats)
- Supprime le compteur "Total : X événements" de l'en-tête des statistiques

### 🔧 Améliorations techniques
- Ajoute la fonction `calcul_semis` dans `utils/stock.py` pour agréger les semis et les croiser avec les récoltes existantes

## [v2.7.0] — 2026-04-03

### 🚀 Nouveautés
- Ajoute `update_dev.ps1` : script PowerShell de mise à jour automatique de l'environnement de développement (pip + migrations SQL)
- Ajoute `.githooks/post-merge` : hook git qui déclenche `update_dev.ps1` automatiquement après chaque `git pull` si `requirements.txt` ou les migrations changent

### 🐛 Corrections
- Corrige `migration_v6.sql` : suppression du double `ON CONFLICT` invalide en PostgreSQL qui empêchait l'insertion des 46 nouvelles cultures
- Corrige `update_dev.ps1` : ajout de `-v ON_ERROR_STOP=1` sur psql pour détecter les vraies erreurs SQL (les NOTICE ne bloquent plus le script)

### 🔧 Améliorations techniques
- Ajoute `.migrations_applied` au `.gitignore` (fichier de suivi local des migrations déjà jouées en dev)

## [v2.5.0] — 2026-04-03

### 🚀 Nouveautés
- Ajoute un bouton « Corriger » dans le menu Telegram pour accéder directement au mode modification (US-011)

## [v2.6.0] — 2026-04-03

### 🗃️ Données
- Ajout de la migration_v6.sql : insertion de 46 nouvelles cultures Île-de-France (ids 100-145) dans la table culture_config. Les cultures existantes (1-90) ne sont pas modifiées. Script idempotent (ON CONFLICT DO NOTHING).

# Patch — Déploiement automatisé Scaleway (US-005)

**Version :** v2.4.0 — 2 avril 2026  
**Fichiers créés :** `deploy.sh`, `.github/workflows/deploy.yml`, `infra/potager.service`, `tests/test_us005_deploiement.py`  
**Migrations SQL :** aucune

---

## Contexte

Mise en place du pipeline de déploiement automatisé sur serveur Scaleway (Ubuntu 22.04).
Deux modes disponibles : script manuel `deploy.sh` et workflow GitHub Actions déclenché sur push `main`.

---

## Évolutions réalisées

- `deploy.sh` : script SSH en 5 étapes (sync git → pip install → migrations SQL → restart systemd → smoke test)
- `.github/workflows/deploy.yml` : workflow GitHub Actions équivalent, déclenché sur push main ou manuellement
- `infra/potager.service` : unit systemd avec `Restart=on-failure`, `EnvironmentFile=.env.prod`, `APP_ENV=prod`
- Aucun secret transmis par les scripts — tous injectés via `.env.prod` côté serveur ou GitHub Secrets

## Tests

```
tests/test_us005_deploiement.py — 18/18 PASSED
```

---

# Patch — Gestion des environnements dev/prod (US-004)

**Version :** v2.3.0 — 2 avril 2026  
**Fichiers modifiés :** `config.py`, `.gitignore`, `tests/conftest.py`  
**Fichiers créés :** `.env.example`, `tests/test_us004_config_env.py`  
**Migrations SQL :** aucune

---

## Contexte

Séparation des environnements dev (local) et production (Scaleway) avec fichiers `.env` dédiés.
Correction de la vulnérabilité OWASP A02 : suppression des tokens Telegram et credentials PostgreSQL hardcodés.

---

## Évolutions réalisées

- `config.py` : charge `.env.dev` ou `.env.prod` selon la variable `APP_ENV` — plus aucune valeur hardcodée
- `.gitignore` : ajout de `.env.dev` et `.env.prod` — suppression de `config.py` (désormais versionnable)
- `.env.example` : template public avec placeholders pour onboarding nouveaux développeurs
- `tests/conftest.py` : initialisation des vars d'environnement de test avant les imports

## Tests

```
tests/test_us004_config_env.py — 8/8 PASSED
```

---

# Patch — Classification agronomique des cultures (végétatif vs reproducteur)

**Version :** v2.2.0 — 31 mars 2026  
**Fichiers modifiés :** `database/models.py`, `migrations/migration_v5.sql`, `main.py`, `tests/test_api.py`, `llm/rag.py`  
**Migrations SQL :** migration_v5.sql

---

## Contexte

Ajout de la classification agronomique fondamentale distinguant les cultures selon leur organe récolté (végétatif vs reproducteur) pour des calculs de rendement scientifiquement corrects.

---

## Évolutions réalisées

### 1. Modèle de données agronomique (`database/models.py`)
- Ajout colonne `type_organe_recolte` à la table `evenements` (valeurs : végétatif | reproducteur | null)
- Création modèle `CultureConfig` pour classifier les cultures classiques

### 2. Migration de base de données (`migrations/migration_v5.sql`)
- Ajout colonne `type_organe_recolte` à `evenements`
- Création table `culture_config` avec index de performance
- Seed de 20+ cultures avec descriptions agronomiques (salade→végétatif, tomate→reproducteur)
- Rétropopulation automatique des événements existants

### 3. API REST étendue (`main.py`)
- Nouvel endpoint `GET /cultures` retournant liste des cultures avec type et description
- Héritage automatique du type lors du parsing vocal (`POST /parse`)

### 4. Module RAG (`llm/rag.py`)
- Création du module pour l'indexation RAG (Retrieval-Augmented Generation)

### 5. Tests API complets (`tests/test_api.py`)
- Tests pour l'endpoint `/cultures`
- Tests d'héritage automatique du type lors du parsing
- Tests de gestion des cultures inconnues

---

## Impact

- **Classification agronomique** : Base de données prête pour calculs de rendement différenciés
- **API enrichie** : Exposition des cultures configurées pour interfaces tierces
- **Données rétropopulées** : Événements historiques automatiquement classés
- **Fondation US suivantes** : Prêt pour adaptation du calcul de stock et affichage différencié
- **Tests complets** : Couverture des nouveaux endpoints et logique métier

---

# Patch — Correction calcul stock réel avec récoltes

**Version :** v2.1.0 — 30 mars 2026  
**Fichiers modifiés :** `bot.py`, `llm/groq_client.py`, `tests/test_bot.py`, `tests/conftest.py`  
**Migrations SQL :** aucune

---

## Contexte

Correction d'un bug où le calcul du stock réel ne prenait pas en compte les récoltes, affichant un stock incorrectement élevé.

---

## Évolutions réalisées

### 1. Mise à jour de `llm/groq_client.py`
- Ajout des récoltes dans la `REGLE CALCUL STOCK REEL` du `QUERY_PROMPT`.
- Nouveau calcul : stock réel = plantations - pertes - récoltes.
- Exemple d'affichage explicite incluant les récoltes.

### 2. Modification de `bot.py`
- Calcul des `recoltes_dict` dans `cmd_stats()`.
- Mise à jour du calcul du stock réel pour soustraire les récoltes.
- Affichage enrichi : "(planté X, perdu Y, récolté Z)" selon les valeurs présentes.

### 3. Amélioration des tests unitaires
- Ajout de test pour le cas plantations + pertes + récoltes.
- Refactorisation des tests existants pour utiliser les fixtures pytest.
- Nettoyage automatique de la base de données entre tests.

---

## Impact

- **Calcul correct** : Stock réel prend désormais en compte les récoltes.
- **Affichage précis** : /stats montre le détail complet (planté, perdu, récolté).
- **Fiabilité accrue** : Tests couvrent tous les scénarios de calcul de stock.
- **Maintenance facilitée** : Fixtures de test améliorées pour éviter les interférences.

---

# Patch — Fonctionnalité perte de plants

**Version :** feature — 30 mars 2026  
**Fichiers modifiés :** `utils/actions.py`, `llm/groq_client.py`, `bot.py`, `tests/` (nouveau)  
**Migrations SQL :** aucune

---

## Contexte

Ajout de la fonctionnalité de signalement des pertes de plants (gel, maladie, ravageur) avec recalcul automatique du stock réel.

---

## Évolutions réalisées

### 1. Extension de `utils/actions.py`
- Ajout de l'action canonique `perte` dans `ACTION_MAP` avec synonymes (perdu, mort, arraché, crevé...).
- Mise à jour des variants pour les actions existantes (paillé, fertilisé, etc.).

### 2. Mise à jour de `llm/groq_client.py`
- Ajout de `perte` dans `INTENT_PROMPT`, `PARSE_PROMPT` et `QUERY_PROMPT`.
- Ajout d'exemple de parsing pour "J'ai perdu 3 plants de tomates à cause du gel".
- Règle de calcul stock réel dans `QUERY_PROMPT` (plantations - pertes).

### 3. Modification de `bot.py`
- Ajout de mots-clés pour `perte` dans `ACTION_KEYWORDS`.
- Ajout de `perte` dans `_CLASSIFY_PROMPT`.
- Modification de `cmd_stats()` pour calculer stock réel avec détail (planté X, perdu Y).

### 4. Création de tests unitaires
- `tests/test_actions.py` : Tests pour `normalize_action` et `ACTION_MAP`.
- `tests/test_groq.py` : Tests pour parsing et questions (mocks).
- `tests/test_bot.py` : Tests pour `cmd_stats` avec DB de test.
- `requirements.txt` : Ajout de `pytest` et `pytest-asyncio`.

---

## Impact

- **Nouveau type d'action** : "perte" pour signaler les pertes de plants.
- **Calcul automatique** : Stock réel = plantations totales - pertes totales.
- **Affichage enrichi** : /stats montre "X plants (planté Y, perdu Z)".
- **Questions analytiques** : Support des questions sur stock restant.
- **Tests** : Couverture pour validation des fonctionnalités.

---

# Patch — Optimisation orchestrateur IA pour questions analytiques

**Version :** feature — 26 mars 2026  
**Fichiers modifiés :** `utils/ia_orchestrator.py` (nouveau), `bot.py`, `BACKLOG.md` (nouveau)  
**Migrations SQL :** aucune

---

## Contexte

Les questions analytiques (`/ask`) envoyaient l'intégralité de l'historique potager en JSON à Groq, causant :
- Consommation excessive de tokens.
- Risques de dépassement de quota.
- Bruit contextuel pour le LLM.
- Manque de traçabilité du trafic sortant.

---

## Évolutions réalisées

### 1. Création de `utils/ia_orchestrator.py`
- **Fonction `extract_question_intent`** : Extraction d'intention (action, culture, filtres temporels) à partir de la question.
- **Fonction `fetch_filtered_events`** : Requête DB ciblée avec filtres SQL (au lieu de `SELECT *`).
- **Fonction `build_reduced_context`** : Construction d'un JSON limité à 50 événements max.
- **Fonction `build_question_context`** : Orchestrateur complet question → contexte réduit.

### 2. Modification de `bot.py`
- Remplacement du dump complet par `build_question_context(db, question)`.
- Ajout de logs pour mesurer le trafic sortant (taille JSON, tokens estimés ~4 chars/token).
- Gestion des cas sans données pertinentes.

### 3. Logs professionnels ajoutés
- **Orchestrateur** : Intention extraite, événements récupérés, taille contexte.
- **LLM** : Taille appel et réponse pour suivi quota.
- Format structuré avec emojis pour filtrage (ex. `grep "ORCHESTRATOR"`).

### 4. Création de `BACKLOG.md`
- Liste des tâches prioritaires pour tests unitaires, sécurité, et améliorations futures.

---

## Impact

- **Réduction tokens** : Contexte limité vs historique complet (ex. 50 événements au lieu de 1000+).
- **Traçabilité** : Logs détaillés pour mesurer correspondance quota Groq.
- **Performance** : Requêtes DB plus rapides et ciblées.
- **Sécurité** : Moins de données sensibles transmises.

---

## Tests recommandés

- Poser des questions variées (`/ask "Combien de tomates ?"`, `/ask "Dernier arrosage courgettes ?"`, `/ask "Fenouils cette année ?"`).
- Vérifier les logs pour volume transmis.
- Mesurer tokens consommés via dashboard Groq.

---

# Patch — Fix garde sauvegarde (bug latent)

**Version :** hotfix — 25 mars 2026  
**Fichiers modifiés :** `app/bot.py`  
**Migrations SQL :** aucune

---

## Problème

Toute phrase envoyée au bot — même dénuée de sens potager — était
**enregistrée en base** dès que Groq renvoyait une valeur dans le champ
`commentaire`.

Exemples observés en test :
- `"météo du jour"` → id=139, action=None, culture=None
- `"acheter du jour"` → id=140, action=None, culture=None
- `"acheter lapin ce jour"` → id=141, action=None, culture=None
- `"je veux acheter un lapin aujourd'hui et pour toujours"` → id=142

### Cause racine

La condition de garde dans `_parse_and_save()` et `_parse_multi()`
incluait `commentaire` dans la liste des champs "utiles" :

```python
# AVANT — bugué
useful_fields = [first.get(k) for k in (
    "action","culture","quantite","traitement",
    "duree_minutes","parcelle","rang","variete","commentaire"  # ← commentaire inclus
)]
if all(v is None for v in useful_fields):
    # bloquer
```

Groq place systématiquement le résidu textuel dans `commentaire`,
donc `all(v is None)` n'était **jamais `True`**.
La garde ne bloquait rien.

Ce bug était présent depuis l'origine — les tests du 25 mars l'ont
mis en évidence pour la première fois avec des phrases hors contexte.

---

## Fix

Remplacement de la condition dans les deux fonctions par un test
**positif** : exiger qu'au moins `action` **ou** `culture` **ou**
`quantite` soit présent.

### `_parse_multi()` — ligne ~611

```python
# AVANT
useful = [first.get(k) for k in ("action","culture","quantite","traitement","duree_minutes","parcelle","rang","variete","commentaire")]
if all(v is None for v in useful):
    log.warning(f"  [{i}] JSON vide ignoré pour : {ligne}")
    continue

# APRÈS
if not (first.get("action") or first.get("culture") or first.get("quantite")):
    log.warning(f"  [{i}] JSON sans action ni culture — ignoré : {ligne}")
    continue
```

### `_parse_and_save()` — ligne ~696

```python
# AVANT
useful_fields = [first.get(k) for k in (
    "action","culture","quantite","traitement",
    "duree_minutes","parcelle","rang","variete","commentaire"
)]
if all(v is None for v in useful_fields):
    log.warning("⚠️  JSON VIDE       : phrase non reconnue comme action, pas de sauvegarde")

# APRÈS
if not (first.get("action") or first.get("culture") or first.get("quantite")):
    log.warning("⚠️  JSON SANS ACTION NI CULTURE : phrase non reconnue, pas de sauvegarde")
```

---

## Nettoyage base de données

Les enregistrements parasites créés lors des tests sont à supprimer
manuellement :

```sql
-- Supprimer les entrées parasites du 25 mars
DELETE FROM evenements WHERE id IN (139, 140, 141, 142);

-- Vérification générale : détecter d'éventuels autres parasites
SELECT id, date::date, commentaire, texte_original
FROM evenements
WHERE type_action IS NULL AND culture IS NULL
ORDER BY id DESC;

-- Nettoyage global si nécessaire (à adapter selon résultats)
-- DELETE FROM evenements WHERE type_action IS NULL AND culture IS NULL;
```
```

---

## Comportement attendu après fix

| Phrase envoyée | Avant | Après |
|----------------|-------|-------|
| `"météo du jour"` | Sauvegardé en base (parasite) | Message d'incompréhension, pas de sauvegarde |
| `"acheter un lapin"` | Sauvegardé en base (parasite) | Message d'incompréhension, pas de sauvegarde |
| `"récolté 2 kg de tomates"` | Sauvegardé ✅ | Sauvegardé ✅ |
| `"arrosage carré sud 20 min"` | Sauvegardé ✅ | Sauvegardé ✅ |

Log console attendu pour une phrase rejetée :
```
HH:MM:SS │ WARNING │ ⚠️  JSON SANS ACTION NI CULTURE : phrase non reconnue, pas de sauvegarde
```

---

## Backlog connexe

Ce patch ne couvre pas l'asymétrie suivante, à traiter séparément :
- Les messages **texte** ne passent pas par `classify_intent()`, contrairement
  aux messages **vocaux**. "Météo du jour" en texte ne bénéficie pas du
  routage intelligent vers `INTERROGER`. À corriger dans une prochaine itération.

---

*Assistant Potager — hotfix 25 mars 2026*
