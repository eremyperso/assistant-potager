# Carnet de travail

Tableau de bord du porteur (L'ESSENTIEL uniquement, 60 lignes au plus). Détail par US : `CARNET_AGENT.md`. Règle dans `CLAUDE.md`, section
« Carnet de travail ».

Marques : `[ ]` à faire · `[~]` en cours · `[x]` fait · `[?]` à vérifier ou à décider · 💡 pense-bête, plus tard.

Dernière mise à jour : **20/12/2026**.

---

# L'ESSENTIEL

> Se lit sans rien ouvrir d'autre. Le détail est dans `CARNET_AGENT.md`.
> Classement : **🔴 bloquant** = une suite ou une livraison attend · **🟠 à décider** = seul le porteur peut trancher ·
> **🟡 à vérifier** = un essai à l'écran ou sur Telegram · **⚪ plus tard**.

## Où on en est

| Sujet | État | Prochain pas |
|---|---|---|
| **Bilan de saison** (US-363→375, US-377) | US-364, 365, 366, 377 livrées ; US-367 (routes), US-368 (vue Saison) et US-369 (carte bilan, carnet dans la carte) écrites, non commitées ; US-368 GO avec réserves, Jira PIA-354 et PIA-355 en Revue | Votre regard à l'écran sur la vue Saison et la carte bilan, refaite à la maquette et corrigée selon vos retours le 20/12 (bureau et 375 vus ; tablette, mode sombre et fiche d'un lot à voir) ; US-370 et US-371 ensuite |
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
9. Météo d'une autre ville : livrée mais sans US ni Jira : en créer un, puis PATCH_NOTES, VERSION et commit ?

## 🟡 À vérifier à l'écran

- Telegram : rejouer `/corriger` puis « fin de culture aubergine » (après redémarrage du bot).
- Plan / Parcours : revalider US-362 (lots dormants, clôture du lot 9).
- Vue Saison (US-368) : à regarder à l'écran sur vos données (375, 768, 1280 px, saison en cours et 2025) ; mon contrôle automatique sur une base jetée ne remplace pas votre œil.
- Dev : « Noter » n'ouvre plus le micro tout seul (v3.148.1).
- PWA : carte à boutons d'US-364 (cas avec question).
- Plan : le bouton « Voir les lots » du Mot de Gaston garde-t-il son filtre ? Corpus à réingérer sur la base locale (US-362).
- Dev : une dictée non voulue est partie seule ; des bulles « aiguillé vers geste » s'affichent dans le fil (texte interne ?).
- VS Code : après rechargement de la fenêtre, taper `@agent-` doit lister `orchestrateur-us-jira`, `developer`, `qa-tester`, `personna-po`, `patch-notes`, `suivi-us-jira`, `analyste-incident` (à vérifier).

## ⚪ Plus tard

Recette à la main d'US-367 (la vue Saison existe : à faire à l'écran) · retouche des écrans avec Impeccable · plan mobile · supprimer le cadre « Aujourd'hui au potager » devenu inutile.

> **État du dépôt** : US-367, US-368 et US-369 (v3.156.0 à v3.158.0) commitées le 20/12, non poussées ; US-366 (4539dc9) non poussée ; déplacement des agents (`.github/agents/` → `.claude/agents/`) non commité ; ce carnet, `data/brouillons/` et `COMPAGNON_CONFIGURATION.md` non commités.

---

> Détail par US (réservé à Claude, non lu en entier) : [CARNET_AGENT.md](CARNET_AGENT.md). Archives : `CARNET_HISTORIQUE.md`.
