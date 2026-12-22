# Carnet de travail

Tableau de bord du porteur (L'ESSENTIEL uniquement, 60 lignes au plus). Détail par US : `CARNET_AGENT.md`. Règle dans `CLAUDE.md`, section
« Carnet de travail ».

Marques : `[ ]` à faire · `[~]` en cours · `[x]` fait · `[?]` à vérifier ou à décider · 💡 pense-bête, plus tard.

Dernière mise à jour : **22/12/2026**.

---

# L'ESSENTIEL

> Se lit sans rien ouvrir d'autre. Le détail est dans `CARNET_AGENT.md`.
> Classement : **🔴 bloquant** = une suite ou une livraison attend · **🟠 à décider** = seul le porteur peut trancher ·
> **🟡 à vérifier** = un essai à l'écran ou sur Telegram · **⚪ plus tard**.

## Où on en est

| Sujet | État | Prochain pas |
|---|---|---|
| **Bilan de saison** (US-363→375, US-377) | US-364 à 372 et 377 commitées (v3.160.0), non poussées ; US-373 (signaux et conseils) faite et testée le 22/12 (v3.161.0), non commitée | Relire les signaux sur vos données et `/bilan` sur Telegram, puis commiter et pousser |
| **Compagnon, porte G2** (EPIC 20) | Pas franchie : utile ≈ 80 %, aboutit ≈ 77 % (bornes basses, mesure incomplète) | 40 phrases prêtes chez le porteur (ne pas les déposer avant la mesure finale) ; accord de coût pour finir la notation puis mesurer |
| **Corriger / annuler** (US-345) | Rustines retirées ; défauts connus, rien ne sera corrigé avant US-345 | Plus tard : écrire 20 à 30 façons de corriger (ne bloque pas G2) |
| **Calendrier par variété** (US-376) | Livré et poussé (v3.152.0) | Rien |
| **Potager Découverte** (bêta-testeurs) | Cadré | Valider le tableau du jeu de données |
| **Vidéo promo** | Film 16:9 rendu, à relire | Écoute, crédits, droits des logos |
| **Écrans de Pilotage** (administration) | Audit du 22/12 : 12/20, 14 constats ; gabarit commun, vrais tableaux, écrans allégés et textes clarifiés, contrastes, couleurs, tailles d'écran, clavier et pannes faits (les 14 constats traités), finitions faites, commité le 22/12 (non poussé) | Relire à l'écran sur les vraies données, sur un vrai téléphone aussi, puis un nouvel audit (détail dans le carnet agent) |
| **Agents Claude (`@agent-…`)** | Sept agents déplacés dans `.claude/agents/`, références mises à jour | Recharger VS Code et vérifier que `@` les liste ; trancher les pistes d'amélioration |

## 🔴 Bloquants

- **Porte G2** : la mesure finale attend votre accord de coût (volume annoncé avant). Les 40 phrases sont prêtes, chez vous.

## 🟠 À décider par vous

1. Seuils « à clore » de 30/60 jours à confirmer (les vivaces sont tranchées : US-377 validée le 18/12).
2. Compagnon : qui lit la phrase en premier (modèle ou règles) ? Détermine un réglage.
3. Bouton « Annuler » sur les lignes du Journal : oui ou non ?
4. Accord de coût : finir la notation (32 dialogues, ≈ 0,07 $) et rejuger les 48 appels refusés.
5. Référentiel : tomate océanique « mai » (garder ?) ; 13 cultures sans fenêtre de plantation ; supprimer les fichiers Wind River inutilisés.
6. Potager Découverte : valider le tableau, le rôle des testeurs, le rattachement à la première connexion.
7. Agents : faire jouer la QA par un vrai sous-agent (contexte vierge, jugement indépendant du développeur) ? Et VERSION : le hook la bumpe sur `main` après commit, l'agent Patch Notes aussi (double incrément possible).
8. Clôture d'un lot depuis la conversation : l'agent répond « je corrige » sans rien faire. Prévu (avec US-345) ou à interdire de dire ?
9. « Bilan des tomates » écrit en toutes lettres sur Telegram ouvre encore les statistiques, pas le nouveau bilan : retirer cette ancienne règle ?
10. Météo d'une autre ville : livrée mais sans US ni Jira : en créer un, puis PATCH_NOTES, VERSION et commit ?
11. Signaux du bilan : pas de bouton « Corriger la date » ni « Clore la culture » sur la carte (la maquette les montre ; à faire avec US-374). Sur ordinateur, « Passer en revue » ne change rien à l'écran tant que la clôture assistée n'existe pas : gardé ainsi ?

## 🟡 À vérifier à l'écran

- Bilan, comparer et accès (US-370, US-371) : vu sur un jeu d'essai (ordinateur, 375 et 768 px pour la comparaison) ; restent vos données, le mode sombre, le bouton « Voir le bilan » après une fin de culture dans Gaston et dans Telegram (jamais joué à l'écran).
- `/bilan` et `/bilan pâtisson` sur Telegram, et « le bilan de mes pâtissons » à Gaston (jamais joués en réel).
- Telegram : rejouer `/corriger` puis « fin de culture aubergine » (après redémarrage du bot).
- Plan / Parcours : revalider US-362 (lots dormants, clôture du lot 9).
- Vue Saison et carte bilan (US-368, US-369) : bureau, mobile et tablette vus ; reste le mode sombre, la saison 2025 et la fiche d'un lot de la Pépinière (même en-tête), sur vos données.
- « Comparer les saisons » : tableau regroupé par culture, à déplier par variété (votre choix du 22/12), vu au bureau ; reste à voir sur mobile et en mode sombre.
- Comparateur : une ligne regroupant plusieurs parcelles n’ouvre qu’une seule des cultures ; correction à choisir (défaut vu le 22/12).
- Fiche d’une culture et carte bilan : tous les lots d’origine sont listés depuis le 22/12, à voir à l’écran (API à relancer).
- Tomates cerise du 2 septembre (venaient du lot 23) : correction en base à passer si pas fait. Répartition des lots validée par le porteur sur potager vierge (3 tests) le 22/12. Restent : mention « Achat » pour des plants sans lot, lot saisi après coup non repris par la fiche, phrase « modifier la serre en pépinière froide » non comprise.
- Dev : « Noter » n'ouvre plus le micro tout seul (v3.148.1).
- Signaux du bilan (US-373) : vus sur un jeu d'essai ; restent vos données, le conseil formulé par Gaston (jamais joué avec le vrai modèle) et les messages spontanés sur Telegram.
- PWA : carte à boutons d'US-364 (cas avec question).
- Plan : le bouton « Voir les lots » du Mot de Gaston garde-t-il son filtre ? Corpus à réingérer sur la base locale (US-362).
- Dev : une dictée non voulue est partie seule ; des bulles « aiguillé vers geste » s'affichent dans le fil (texte interne ?).
- VS Code : après rechargement de la fenêtre, taper `@agent-` doit lister `orchestrateur-us-jira`, `developer`, `qa-tester`, `personna-po`, `patch-notes`, `suivi-us-jira`, `analyste-incident` (à vérifier).

## ⚪ Plus tard

retouche des écrans avec Impeccable · plan mobile · supprimer le cadre « Aujourd'hui au potager » devenu inutile.

> **État du dépôt** : branche `epic-22-bilan-de-saison` ; commité jusqu’à la v3.160.0, non poussé ; US-373 (v3.161.0) non commitée ; hors dépôt : la maquette locale `maquette front/maquette-saison-epic 22/` (≈ 10 Mo) et un dossier `docs/jira/`, à décider.

---

> Détail par US (réservé à Claude, non lu en entier) : [CARNET_AGENT.md](CARNET_AGENT.md). Archives : `CARNET_HISTORIQUE.md`.
