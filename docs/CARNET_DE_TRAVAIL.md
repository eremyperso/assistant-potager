# Carnet de travail

Tableau de bord du porteur (L'ESSENTIEL uniquement, 60 lignes au plus). Détail par US : `CARNET_AGENT.md`. Règle dans `CLAUDE.md`, section
« Carnet de travail ».

Marques : `[ ]` à faire · `[~]` en cours · `[x]` fait · `[?]` à vérifier ou à décider · 💡 pense-bête, plus tard.

Dernière mise à jour : **23/12/2026**.

---

# L'ESSENTIEL

> Se lit sans rien ouvrir d'autre. Le détail est dans `CARNET_AGENT.md`.
> Classement : **🔴 bloquant** = une suite ou une livraison attend · **🟠 à décider** = seul le porteur peut trancher ·
> **🟡 à vérifier** = un essai à l'écran ou sur Telegram · **⚪ plus tard**.

## Où on en est

| Sujet | État | Prochain pas |
|---|---|---|
| **Bilan de saison** (US-363→375, US-377, US-378) | US-363 à 378 fusionnées dans `dev` et déployées le 23/12 | Recette sur le serveur de dev ; Gaston ne restitue pas la documentation (voir 🔴) |
| **Compagnon, porte G2** (EPIC 20) | Pas franchie : relecture faite, vous acceptez 6 réponses sur 20 | Corriger, revalider les attendus, puis mesurer avec votre accord ; 40 phrases à garder chez vous |
| **Calendrier par variété** (US-376) | Livré et poussé (v3.152.0) | Rien |
| **Potager Découverte** (bêta-testeurs) | Cadré | Valider le tableau du jeu de données |
| **Écrans de Pilotage** (administration) | Audit du 22/12 : 12/20, 14 constats ; gabarit commun, vrais tableaux, écrans allégés et textes clarifiés, contrastes, couleurs, tailles d'écran, clavier et pannes faits (les 14 constats traités), finitions faites, commité le 22/12 (non poussé) | Relire à l'écran sur les vraies données, sur un vrai téléphone aussi, puis un nouvel audit (détail dans le carnet agent) |

## 🔴 Bloquants

- **Bilan de saison absent de la PWA sur le serveur de dev** (23/12) : Gaston propose une note à la place. Cause probable : le nouveau moteur du compagnon n'est pas activé dans la configuration du serveur (à vérifier). Réglage à faire avant la recette, et aussi en production avant d'y livrer.
- **Gaston n'est pas fiable sur le mode d'emploi** (essais du 23/12) : PWA 0 réponse juste sur 5, avec des inventions ; Telegram 0 sur 3, mauvaise section recopiée en entier. Méthode retenue : comme l'épic 20 (jeu de scénarios, mesure, diagnostic, correction, nouvelle mesure). Prochain pas : cadrage et premier jeu de questions ; vos questions à ajouter.

- **Compagnon, correction d'un geste déjà noté** (constaté le 23/12, pâtisson : deux entrées en base) : il ne sait pas corriger et crée un **second** geste en disant « je corrige ». Version jugée non recevable par le porteur. Décision attendue : avancer l'US-345.
- **Porte G2** : corrections commitées et mesurées en ciblé (24/12) : mesure incomplète, et le nouveau texte hors saison fait préparer des cartes pour des gestes non faits ; texte à revoir avec vous.

## 🟠 À décider par vous

1. Seuils « à clore » de 30/60 jours à confirmer (les vivaces sont tranchées : US-377 validée le 18/12).
2. Compagnon : qui lit la phrase en premier (modèle ou règles) ? Détermine un réglage.
3. Potager Découverte : valider le tableau, le rôle des testeurs, le rattachement à la première connexion.
4. Clôture d'un lot depuis la conversation : l'agent répond « je corrige » sans rien faire. Prévu (avec US-345) ou à interdire de dire ?
5. « Bilan des tomates » écrit en toutes lettres sur Telegram ouvre encore les statistiques, pas le nouveau bilan : retirer cette ancienne règle ?

## 🟡 À vérifier à l'écran

- Graines : le compagnon dit qu'aucun stock n'est tenu, mais l'onglet Semer parle de « graines en stock » et « épuisées » : lequel est juste ?
- Telegram : rejouer `/corriger` puis « fin de culture aubergine » (après redémarrage du bot).
- Plan / Parcours : revalider US-362 (lots dormants, clôture du lot 9).
- Plan : le bouton « Voir les lots » du Mot de Gaston garde-t-il son filtre ? Corpus à réingérer sur la base locale (US-362).

## ⚪ Plus tard

retouche des écrans avec Impeccable · plan mobile · supprimer le cadre « Aujourd'hui au potager » devenu inutile.

> **État du dépôt** : épic 22 fusionné dans `dev` (PR #209, commit 440f593) et déployé avec succès sur le serveur de dev le 23/12 (v3.163.2) ; production non touchée.

---

> Détail par US (réservé à Claude, non lu en entier) : [CARNET_AGENT.md](CARNET_AGENT.md). Archives : `CARNET_HISTORIQUE.md`.
