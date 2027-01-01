# bilan-de-saison

maj : 24/12/2026 · branche : epic-22-bilan-de-saison · US : EPIC 22 (US-363→375, 377, 378)

## Objectif
Le jardinier voit et clôt le bilan de chaque culture par saison (vue Saison, `/bilan`, Gaston).

## État
- Fait : US-363 à 378 fusionnées dans `dev`, déployées sur le serveur de dev le 23/12 (v3.163.2). Production non touchée.
- En cours : recette sur le serveur de dev (bloquée, voir L'ESSENTIEL).
- Non vérifié : clôture et message de novembre avec le vrai modèle et sur Telegram ; mode sombre ; `migration_v84` sur
  la base de dev locale (sans elle, vue Saison en erreur).
- Tickets : Jira à jour non vérifié (US-375 sans ticket).

## Décisions (porteur)
- 13/12 — D1-D8 de l'audit retenues telles quelles.
- 18/12 — vivaces : statut propre `vivace`.
- 20/12 — la maquette locale fait foi ; carnet de la carte bilan replié à l'ouverture ; rang retiré de la vue.
- 23/12 — « Encore en place » retiré (usine à gaz) ; la maquette le montre encore.

## À décider (porteur)
- 26/12 — **Récoltes et pertes non rattachées tues** (diagnostic fait, rien codé, accord attendu) : `lire_tuiles` ne donne
  une récolte à une culture que si la parcelle ET la variété concordent. `synthese()` le dit pour l'année
  (`recolte_sans_culture`, lu par `/bilan`), mais ni le bilan d'une culture ou d'une parcelle (`bilan_reponse.repondre`),
  ni la vue Saison (code jamais lu par le frontend) ; les pertes non rattachées ne sont dites nulle part. Tomate,
  potager 1 du serveur de dev : 18 kg au carnet, 13 au bilan. Proposé : dire le total et lister l'écart, sans rien
  rattacher d'office.
- Seuils « à clore » 30/60 j ; seuils des signaux (60 j, 30 %, 14 j, 20 %) non mesurés.
- « bilan des tomates » (Telegram) ouvre `/stats` : retirer cette règle ? (test US-172)
- Corriger l'occupation des semis en pleine terre (pertes, récoltes) ? Change le Plan.
- 2e récolte d'une végétative absente de la fiche culture (seul le bilan la compte) : corriger ?
- « Noter une récolte », « Fin de culture », « Autre geste » ouvrent Gaston à l'identique : préremplir ?

## Pièges
- Sans `COMPAGNON_MOTEUR=capacites`, la PWA reste sur l'ancien moteur, sans bilan (à régler aussi en prod).
- `_ligne_exacte` écrit la fin sans quantité quand le plan ne compte aucun pied.
- Une fin retire toute la ligne ; la revue refuse si elle porte une culture non cochée ou en cours.
- Dépaqueter la maquette HTML et comparer à l'écran avant de conclure.

## Restes
- `bilan_saison.comparaison` : `culture_id = cultures[0].id` par ligne, à corriger.
- Référentiel à réimporter en dev (`tools/importer_referentiel.py`) pour la mention vivace.
- Base de dev : `clotures_ecartees` à supprimer à la main ; reproducteurs d'avant US-320 jamais clos ?
- Code mort dans `stocksSocle.js` ; « écran Stocks » reste dans les guides, dont les deux copies divergent.

## Prochaine étape
Activer le moteur sur le serveur de dev, puis recette (vue Saison, scénarios R1-R9).

## À lire pour reprendre
- [Recette US-367](../EPIC%2022%20-%20BILAN%20DE%20SAISON/RECETTE_US367.md) · `docs/domaines/calendrier-cultural.md` § Bilan
- Détail d'origine : [archive](../CARNET_HISTORIQUE.md#migration-contextes-2412), sections « ÉPIC 22 » et « US-375 »
