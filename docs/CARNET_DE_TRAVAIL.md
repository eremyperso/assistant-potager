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
| **Bilan de saison** (US-363→375, US-377, US-378) | US-364 à 374, 377 et 378 commitées, non poussées ; US-375 (documentation) livrée et commitée le 23/12 (v3.163.1), sans QA formelle ; corpus réingéré en dev | Gaston ne restitue pas cette documentation (voir 🔴) ; statut Jira d'US-375 à passer |
| **Compagnon, porte G2** (EPIC 20) | Pas franchie : utile ≈ 80 %, aboutit ≈ 77 % (bornes basses, mesure incomplète) | 40 phrases prêtes chez le porteur (ne pas les déposer avant la mesure finale) ; accord de coût pour finir la notation puis mesurer |
| **Calendrier par variété** (US-376) | Livré et poussé (v3.152.0) | Rien |
| **Potager Découverte** (bêta-testeurs) | Cadré | Valider le tableau du jeu de données |
| **Écrans de Pilotage** (administration) | Audit du 22/12 : 12/20, 14 constats ; gabarit commun, vrais tableaux, écrans allégés et textes clarifiés, contrastes, couleurs, tailles d'écran, clavier et pannes faits (les 14 constats traités), finitions faites, commité le 22/12 (non poussé) | Relire à l'écran sur les vraies données, sur un vrai téléphone aussi, puis un nouvel audit (détail dans le carnet agent) |

## 🔴 Bloquants

- **Gaston n'est pas fiable sur le mode d'emploi** (essais du 23/12) : PWA 0 réponse juste sur 5, avec des inventions ; Telegram 0 sur 3, mauvaise section recopiée en entier. Méthode retenue : comme l'épic 20 (jeu de scénarios, mesure, diagnostic, correction, nouvelle mesure). Prochain pas : cadrage et premier jeu de questions ; vos questions à ajouter.

- **Compagnon, correction d'un geste déjà noté** (constaté le 23/12, pâtisson : deux entrées en base) : il ne sait pas corriger et crée un **second** geste en disant « je corrige ». Version jugée non recevable par le porteur. Décision attendue : avancer l'US-345.
- **Porte G2** : la mesure finale attend votre accord de coût (volume annoncé avant). Les 40 phrases sont prêtes, chez vous.

## 🟠 À décider par vous

1. Seuils « à clore » de 30/60 jours à confirmer (les vivaces sont tranchées : US-377 validée le 18/12).
2. Compagnon : qui lit la phrase en premier (modèle ou règles) ? Détermine un réglage.
3. Potager Découverte : valider le tableau, le rôle des testeurs, le rattachement à la première connexion.
4. Clôture d'un lot depuis la conversation : l'agent répond « je corrige » sans rien faire. Prévu (avec US-345) ou à interdire de dire ?
5. « Bilan des tomates » écrit en toutes lettres sur Telegram ouvre encore les statistiques, pas le nouveau bilan : retirer cette ancienne règle ?

## 🟡 À vérifier à l'écran

- Telegram : rejouer `/corriger` puis « fin de culture aubergine » (après redémarrage du bot).
- Plan / Parcours : revalider US-362 (lots dormants, clôture du lot 9).
- Plan : le bouton « Voir les lots » du Mot de Gaston garde-t-il son filtre ? Corpus à réingérer sur la base locale (US-362).

## ⚪ Plus tard

retouche des écrans avec Impeccable · plan mobile · supprimer le cadre « Aujourd'hui au potager » devenu inutile.

> **État du dépôt** : branche `epic-22-bilan-de-saison` ; commité jusqu’à la v3.163.1, non poussé ; correctif « 3 pieds sur 4 » non commité ; hors dépôt : la maquette locale `maquette front/maquette-saison-epic 22/` (≈ 10 Mo) et un dossier `docs/jira/`, à décider.

---

> Détail par US (réservé à Claude, non lu en entier) : [CARNET_AGENT.md](CARNET_AGENT.md). Archives : `CARNET_HISTORIQUE.md`.
