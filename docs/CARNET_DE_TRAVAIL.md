# Carnet de travail

Tableau de bord du porteur (L'ESSENTIEL uniquement, 60 lignes au plus). Détail par chantier : `contextes/`. Règle dans `CLAUDE.md`, section
« Carnet de travail et contextes ».

Marques : `[ ]` à faire · `[~]` en cours · `[x]` fait · `[?]` à vérifier ou à décider · 💡 pense-bête, plus tard.

Dernière mise à jour : **27/12/2026**.

---
# L'ESSENTIEL
> Se lit sans rien ouvrir d'autre. Le détail est dans `docs/contextes/`.
> Classement : **🔴 bloquant** = une suite ou une livraison attend · **🟠 à décider** = seul le porteur peut trancher ·
> **🟡 à vérifier** = un essai à l'écran ou sur Telegram · **⚪ plus tard**.

## Où on en est

| Sujet | État | Prochain pas |
|---|---|---|
| **Bilan de saison** (US-363→375, US-377, US-378) | US-363 à 378 fusionnées dans `dev` et déployées le 23/12 | Recette sur le serveur de dev ; Gaston ne restitue pas la documentation (voir 🔴) |
| **Compagnon, porte G2** (EPIC 20) | **Mesures suspendues le 27/12 (bloqué).** v3.164.5 commitée, non poussée. Mesurée le 25/12 : utile 88 %, aboutit 88 % (90 % la veille), 2 passages fautifs sur 330. Modèle seul : 78 % et 71 %, 25 fautifs | Mistral 5 Flash essayé comme juge : d'accord avec vos notes une fois sur deux (13 et 16 sur 30), trop sévère. Nouvelle consigne du juge (réussi si le fond est bon) : Large 3 d'accord avec vous 19 et 23 fois sur 30, Flash 14 et 16. Juge gardé : Large 3. Serveur de développement sur Mistral 5 Nano : essais du 26/12 mauvais (réponses vides, carte fausse), retour à Small 4 proposé. Étude du 26/12 : un modèle plus récent aiderait, mais pas seul ; le code réécrit les réponses, il manque des outils et l'écran ouvert n'est pas transmis (reprendre : `compagnon-libre`) |
| **Sauvegarde du contexte des sessions** | Commande `/contexte` essayée ; carnet agent remplacé le 24/12 par un fichier par chantier ; commité le 27/12, mais la commande reste sur ce PC (dossier ignoré par git) | Décider si la commande doit aussi être commitée |
| **Copier les réponses de Gaston** (US-379) | Rédigée le 24/12 : symbole de copie par réponse et « Copier la conversation » (ce qui est à l'écran) ; dans Jira (PIA-366), pas de code | La faire développer |
| **Gaston autonome** (épic 23) | Décision du 27/12, définitive : plus aucun passage par Telegram pour une action demandée dans la PWA. 14 US : 344 et 345, rattachées le 27/12, et 380 à 391 (tous dans Jira). US-344 (noter un geste ou une commande) refusée au contrôle le 27/12, 4 défauts corrigés, second contrôle à faire. Aucun moyen de ranger un lot de pépinière aujourd'hui | **Votre GO est attendu avant toute suite.** Décidé le 27/12 : une carte se valide là où elle est demandée ; la copie de la PWA vers Telegram reste. Essais du 27/12 non convaincants : vous jugez le moteur corrompu par le code qui contrôle et réécrit ; aucune correction, votre décision est attendue. Saison complète rejouée sur Telegram le 27/12 : 41 étapes réussies, 55 après reformulation, 39 échecs (reprendre : `gaston-autonome`, `rejeu-saison-gaston`) |
| **Rejeu de la saison 2026** (135 gestes imposés) | Outil prêt le 27/12, contrôlé sans aucun appel payant, commité le 27/12, non poussé. Gaston sur Small 4, juge Large 3. Même un modèle parfait plafonne vers 73 % : 36 étapes demandent un geste que Gaston ne sait pas faire ou que l'application refuse. Second passage à la main sur Telegram en pause à 74/135 (46 réussies, 3 après reformulation, 25 échecs) ; tout est dans le dossier des tests de la saison 2026 | Reprendre votre passage à l'étape 75 ; votre accord pour un passage automatique (851 appels au plus, environ 1,20 $) ; fermer la session Telegram de test, affichée par erreur (reprendre : `rejeu-saison-gaston`) |
| **Potager Découverte** (bêta-testeurs) | Cadré | Valider le tableau du jeu de données |
| **Vidéo « Mouvement iPhone »** | Troisième version rendue et contrôlée le 25/12 : 29,8 s, iPhone remodélisés, nouvelle introduction, fin avec Telegram et connecteur MCP  ; gardée sur ce PC seulement, hors de git (votre décision du 27/12) | Choisir le fond parmi trois essais (le blanc est jugé trop neutre ; voix et son plus tard) ; décider si « 100 % compatible » reste avant la recette du connecteur (reprendre : `video-test`) |
| **Écrans de Pilotage** (administration) | Audit du 22/12 : 12/20, 14 constats ; gabarit commun, vrais tableaux, écrans allégés et textes clarifiés, contrastes, couleurs, tailles d'écran, clavier et pannes faits (les 14 constats traités), finitions faites, commité le 22/12 | Relire à l'écran sur les vraies données, sur un vrai téléphone aussi, puis un nouvel audit (reprendre : `ecrans-de-pilotage`) |

## 🔴 Bloquants

- **Bilan de saison absent de la PWA sur le serveur de dev** (23/12) : Gaston propose une note à la place. Cause probable : le nouveau moteur du compagnon n'est pas activé dans la configuration du serveur (à vérifier). Réglage à faire avant la recette, et aussi en production avant d'y livrer.
- **Gaston n'est pas fiable sur le mode d'emploi** (essais du 23/12) : PWA 0 réponse juste sur 5, avec des inventions ; Telegram 0 sur 3, mauvaise section recopiée en entier. Méthode retenue : comme l'épic 20 (jeu de scénarios, mesure, diagnostic, correction, nouvelle mesure). Prochain pas : cadrage et premier jeu de questions ; vos questions à ajouter.
- **Compagnon, correction d'un geste déjà noté** (constaté le 23/12, pâtisson : deux entrées en base) : il ne sait pas corriger et crée un **second** geste en disant « je corrige ». Version jugée non recevable par le porteur. Prévu après la porte G2 : US-344 puis US-345.
- **Porte G2 (en suspens depuis le 27/12)** : score global stable depuis le 24/12 (écart dans la variation normale), mais « où en sont mes semis en pépinière ? » mal écrit est compris de travers 3 fois sur 3 ; cause probable, à prouver : nos descriptions d'outils modifiées.

## 🟠 À décider par vous

1. **Gaston plus libre** : construire un mode allégé, puis comparer à l'aveugle Small 4, Sonnet 5.6 et GPT-6.2 Sol (5 à 10 $) ? Mistral 5 Nano est déconseillé avec de vrais testeurs : en préversion, données utilisées pour l'entraînement. Et pour la **porte G2** (en suspens) : la réponse sur les semis en pépinière notée « utile » est-elle voulue ; garder ou non le code qui relit les réponses (proposé : garder).
2. **Bilan d'une culture** : il tait les récoltes et pertes non rattachées (tomates : 13 kg affichés, 18 au carnet) ; accord attendu pour afficher le total et la liste. Et seuils « à clore » de 30/60 jours à confirmer (les vivaces sont tranchées : US-377 validée le 18/12). **Récolte impossible acceptée** (27/12) : 800 g de tomates notés un mois après le semis, sans plantation ; le geste est au Journal mais dans aucun carnet de culture. Refuser, ou avertir et laisser confirmer ?
3. Compagnon : qui lit la phrase en premier (modèle ou règles) ? Détermine un réglage.
4. Potager Découverte : valider le tableau, le rôle des testeurs, le rattachement à la première connexion.
5. Clôture d'un lot depuis la conversation : l'agent répond « je corrige » sans rien faire. Prévu (avec US-345) ou à interdire de dire ? De même, « annuler un geste » mène au Journal, qui n'a pas de bouton : indiquer `/corriger` sur Telegram (petit), ajouter un bouton (une US) ou attendre US-345 ? Les liens vers Statistiques et vers une parcelle sont réparés, commités le 27/12.
6. « Bilan des tomates » écrit en toutes lettres sur Telegram ouvre encore les statistiques, pas le nouveau bilan : retirer cette ancienne règle ?

## 🟡 À vérifier à l'écran

- PWA, compagnon : carte corrigée puis abandonnée, puis « semis » + la culture ; et « semis léger » à « combien de graines ? » (redemander la quantité seulement).
- Graines : le compagnon dit qu'aucun stock n'est tenu, mais l'onglet Semer parle de « graines en stock » et « épuisées » : lequel est juste ?
- Telegram : rejouer `/corriger` puis « fin de culture aubergine » (après redémarrage du bot).
- Plan / Parcours : revalider US-362 (lots dormants, clôture du lot 9).
- Plan : le bouton « Voir les lots » du Mot de Gaston garde-t-il son filtre ? Corpus à réingérer sur la base locale (US-362). Et une variété remise dans la même parcelle d'une année sur l'autre y additionne ses rangs (défaut, vu sur une base fictive).

## ⚪ Plus tard

retouche des écrans avec Impeccable · plan mobile · supprimer le cadre « Aujourd'hui au potager » devenu inutile.

> **État du dépôt** : épic 22 fusionné dans `dev` (PR #209, commit 440f593) et déployé avec succès sur le serveur de dev le 23/12 (v3.163.2) ; production non touchée.

> Détail par chantier (réservé à Claude) : [contextes/](contextes/). Archives : [CARNET_HISTORIQUE.md](CARNET_HISTORIQUE.md).
