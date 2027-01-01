# Carnet de travail

Tableau de bord du porteur (L'ESSENTIEL uniquement, 60 lignes au plus). Détail par chantier : `contextes/`. Règle dans `CLAUDE.md`, section
« Carnet de travail et contextes ».
Marques : `[ ]` à faire · `[~]` en cours · `[x]` fait · `[?]` à vérifier ou à décider · 💡 pense-bête, plus tard.

Dernière mise à jour : **01/01/2027**.

---
# L'ESSENTIEL
> Se lit sans rien ouvrir d'autre. Le détail est dans `docs/contextes/`.
> Classement : **🔴 bloquant** = une suite ou une livraison attend · **🟠 à décider** = seul le porteur peut trancher ·
> **🟡 à vérifier** = un essai à l'écran ou sur Telegram · **⚪ plus tard**.

## Où on en est
Ordre de travail des épics 24, 23 et 20, **validé le 01/01** : [PLAN_D_ORGANISATION.md](PLAN_D_ORGANISATION.md).

| Sujet | État | Prochain pas |
|---|---|---|
| **1. Un seul lecteur** (épic 24) | **Chantier actif.** Telegram : US-394, 395 et 396 commitées et poussées sur la branche (v3.167.0), validées sur 5 essais, vocal corrigé. PWA : rien de branché. Dernière saison à la main (29/12, ancien moteur) : 64 réussies, 21 après reformulation, 50 échecs | Mettre à jour les réglages du serveur de dev, fusionner dans `dev`, puis rédiger et développer US-397, 398, 399, 400, 401 (aucune n'est rédigée) |
| **2. Gaston autonome** (épic 23) | **En attente.** 14 US dans Jira, dont 4 absorbées par l'épic 24 et une (388) par l'US-399. US-344 codée sur l'ancien moteur, refusée au contrôle, corrigée, non recontrôlée. Acquis : plus aucun passage par Telegram pour une action demandée dans la PWA | Reprendre après l'US-401, en commençant par l'US-380 réduite puis les boutons des écrans (US-391) |
| **3. Compagnon, porte G2** (épic 20) | **En attente.** Mesures suspendues le 27/12. Dernière mesure (25/12) : utile 88 %, aboutit 88 %, 2 passages fautifs sur 330. Elle note le moteur actuel de la PWA, que l'épic 24 doit remplacer | Porte fermée sous cette forme (votre décision du 01/01) ; réutiliser les cas de questions après l'US-401 |
| **Bilan de saison** (US-363→375, US-377, US-378) | US-363 à 378 fusionnées dans `dev` et déployées le 23/12 | Recette sur le serveur de dev ; Gaston ne restitue pas la documentation (voir 🔴) |
| **Sauvegarde du contexte des sessions** | Commande `/contexte` essayée ; carnet agent remplacé le 24/12 par un fichier par chantier ; commité le 27/12, mais la commande reste sur ce PC (dossier ignoré par git) | Décider si la commande doit aussi être commitée |
| **Copier les réponses de Gaston** (US-379) | Rédigée le 24/12 : symbole de copie par réponse et « Copier la conversation » (ce qui est à l'écran) ; dans Jira (PIA-366), pas de code | La faire développer |
| **Récolter sans compter** (US-402) | Recettée sur Telegram et commitée le 30/12 (v3.165.0), poussée sur la branche : « en récolte » dès qu'une récolte est en kilos ou en bottes, bouton « C'était la dernière », semis en pleine terre sans quantité, dépassement noté et signalé. Totaux récoltés inchangés sur vos 8 potagers de développement | Essais 1 à 10 et 15 à 17 réussis, les autres non faits à votre demande ; reste à réingérer l’aide, puis pousser quand vous le demanderez |
| **Potager Découverte** (bêta-testeurs) | Cadré | Valider le tableau du jeu de données |
| **Vidéo « Mouvement iPhone »** | Troisième version rendue et contrôlée le 25/12 : 29,8 s, iPhone remodélisés, nouvelle introduction, fin avec Telegram et connecteur MCP  ; gardée sur ce PC seulement, hors de git (votre décision du 27/12) | Choisir le fond parmi trois essais (le blanc est jugé trop neutre ; voix et son plus tard) ; décider si « 100 % compatible » reste avant la recette du connecteur (reprendre : `video-test`) |
| **Écrans de Pilotage** (administration) | Audit du 22/12 : 12/20, 14 constats ; gabarit commun, vrais tableaux, écrans allégés et textes clarifiés, contrastes, couleurs, tailles d'écran, clavier et pannes faits (les 14 constats traités), finitions faites, commité le 22/12 | Relire à l'écran sur les vraies données, sur un vrai téléphone aussi, puis un nouvel audit (reprendre : `ecrans-de-pilotage`) |

## 🔴 Bloquants

- **Bilan de saison absent de la PWA sur le serveur de dev** (23/12) : Gaston propose une note à la place. Cause probable : le nouveau moteur du compagnon n'est pas activé dans la configuration du serveur (à vérifier). Réglage à faire avant la recette, et aussi en production avant d'y livrer.
- **Gaston n'est pas fiable sur le mode d'emploi** (essais du 23/12) : PWA 0 réponse juste sur 5, avec des inventions ; Telegram 0 sur 3, mauvaise section recopiée en entier. Méthode retenue : comme l'épic 20 (jeu de scénarios, mesure, diagnostic, correction, nouvelle mesure). Prochain pas : cadrage et premier jeu de questions ; vos questions à ajouter.
- **Compagnon, correction d'un geste déjà noté** (constaté le 23/12, pâtisson : deux entrées en base) : il ne sait pas corriger et crée un **second** geste en disant « je corrige ». Version jugée non recevable par le porteur. Prévu après la porte G2 : US-344 puis US-345.
- **Serveur de dev, avant toute fusion** : ses réglages doivent passer aux nouveaux noms (`IA_…`), sinon l'application ne démarre plus.

## 🟠 À décider par vous

1. Rien sur les épics 20, 23 et 24 : plan validé le 01/01. Le mode « libre » et le choix du modèle attendent l'US-401.
2. **Bilan d'une culture** : il tait les récoltes et pertes non rattachées (tomates : 13 kg affichés, 18 au carnet) ; accord attendu pour afficher le total et la liste. Et seuils « à clore » de 30/60 jours à confirmer (les vivaces sont tranchées : US-377 validée le 18/12). **Récolte impossible acceptée** (27/12) : 800 g de tomates notés un mois après le semis, sans plantation ; le geste est au Journal mais dans aucun carnet de culture. Refuser, ou avertir et laisser confirmer ?
3. Compagnon : qui lit la phrase en premier (modèle ou règles) ? Détermine un réglage.
4. Potager Découverte : valider le tableau, le rôle des testeurs, le rattachement à la première connexion.
5. Clôture d'un lot depuis la conversation : l'agent répond « je corrige » sans rien faire. Prévu (avec US-345) ou à interdire de dire ? De même, « annuler un geste » mène au Journal, qui n'a pas de bouton : indiquer `/corriger` sur Telegram (petit), ajouter un bouton (une US) ou attendre US-345 ? Les liens vers Statistiques et vers une parcelle sont réparés, commités le 27/12.
6. « Bilan des tomates » écrit en toutes lettres sur Telegram ouvre encore les statistiques, pas le nouveau bilan : retirer cette ancienne règle ?

## 🟡 À vérifier à l'écran

- PWA, compagnon : carte corrigée puis abandonnée, puis « semis » + la culture ; et « semis léger » à « combien de graines ? » (redemander la quantité seulement).
- Telegram : un « approfondir », passé sur Mistral Large 4 (jamais essayé).
- Graines : le compagnon dit qu'aucun stock n'est tenu, mais l'onglet Semer parle de « graines en stock » et « épuisées » : lequel est juste ?
- Telegram : rejouer `/corriger` puis « fin de culture aubergine » (après redémarrage du bot).
- Plan / Parcours : revalider US-362 (lots dormants, clôture du lot 9).
- Plan : le bouton « Voir les lots » du Mot de Gaston garde-t-il son filtre ? Corpus à réingérer sur la base locale (US-362). Et une variété remise dans la même parcelle d'une année sur l'autre y additionne ses rangs (défaut, vu sur une base fictive).

## ⚪ Plus tard
retouche des écrans avec Impeccable · plan mobile · supprimer le cadre « Aujourd'hui au potager » devenu inutile.

> **État du dépôt** : épic 22 fusionné dans `dev` (PR #209, commit 440f593) et déployé avec succès sur le serveur de dev le 23/12 (v3.163.2) ; production non touchée.
> Détail par chantier (réservé à Claude) : [contextes/](contextes/). Archives : [CARNET_HISTORIQUE.md](CARNET_HISTORIQUE.md).
