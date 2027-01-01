# Protocole Impeccable — retravailler un écran issu de Claude Design

*Établi le 12/12/2026 à partir de la [documentation de l'éditeur](https://impeccable.style/docs/) et du skill installé
(version 4.13.8, `.claude/skills/impeccable/`). La documentation ne parle pas de Claude Design : tout ce qui concerne la
maquette est notre adaptation, signalée « (projet) ».*

## Principes

1. **Affiner n'est pas refondre.** Une retouche garde l'identité, le comportement, les textes et tout ce qui est hors
   périmètre. Pour changer de direction visuelle, le dire explicitement (« redesign »).
2. **Le diagnostic ne corrige rien.** `critique` et `audit` produisent un rapport ; les autres commandes modifient le code.
3. **La demande prime.** Ce qui est figé (maquette, palette, polices) est respecté, à condition de le nommer.
4. **(projet)** La référence d'un écran est la maquette `docs/EPIC 21 - SOCLE COMMUN DES VUES/maquette/`, avec
   `PRODUCT.md` et `DESIGN.md`. Un écart voulu avec la maquette est une décision du porteur, notée au carnet.

## A. Préparation (une fois)

| Étape | Commande | État au 12/12 |
|---|---|---|
| Contexte produit | `/impeccable init` | Fait (`PRODUCT.md`), retouches à commiter |
| Système visuel lu dans le code | `/impeccable document` | Fait (`DESIGN.md`), à relire, retouches à commiter |
| Contrôle automatique à chaque édition | `/impeccable hooks on` | Actif |
| Vérifier que le contrôle tourne | `/impeccable doctor` | À lancer une fois |

À la relecture de `DESIGN.md`, retirer toute règle tirée d'un seul écran ou d'un accident. Ne pas éditer
`.impeccable/design.json` à la main. On ne relance `document` que si le système visuel a changé ou avant une refonte.

**(projet)** Le contraste de `--txt3` (≈ 3:1, sous le AA) touche tous les écrans : le corriger **une fois**, au niveau du
jeton, avant de passer les écrans un par un.

## B. Boucle par écran

Un écran par session (`/clear` entre deux), un écran = un composant ou une vue nommée.

| # | Action | Commande | Modifie le code | Qui décide |
|---|---|---|---|---|
| 0 | Partir propre : travail précédent commité, serveur de dev lancé | — | non | — |
| 1 | Diagnostiquer | `/impeccable critique <écran>` | non | — |
| 2 | Trier : retenir les P0 et P1, écarter ce qui contredit une décision | — | non | **porteur** |
| 3 | Seulement si la structure ou le parcours change : cadrer | `/impeccable shape <écran>` | non | **porteur** valide le brief |
| 4 | Corriger (tableau C) | commande ciblée, ou le brief validé | oui | — |
| 5 | Finir | `/impeccable polish <écran>` | oui | — |
| 6 | Cas limites : texte long, liste vide, erreur réseau, double envoi | `/impeccable harden <écran>` | oui | — |
| 7 | Contrôler accessibilité, mobile, thèmes, performance | `/impeccable audit <écran>`, corriger, relancer | non | — |
| 8 | Recetter et livrer (liste D) | — | — | **porteur** |

**Deux pièges.**
- `polish` reprend les constats de la dernière `critique` **seulement si le fichier visé n'a pas changé d'un octet
  depuis**. Après les étapes 3-4, ces constats sont considérés comme clos : lui redonner dans la demande les points
  restants, ou relancer `critique`.
- Après une grosse modification, relancer `critique` pour comparer la note. Les anciens constats ne valent plus.

`critique` lance deux sous-agents (revue de design, et détecteur + navigateur) : c'est l'étape la plus coûteuse, une fois
au début et une fois à la fin suffisent.

## C. Quelle commande pour quel constat

| Constat | Commande |
|---|---|
| Alignements, espacements, détails, états incomplets | `polish` |
| Structure, hiérarchie, rythme | `layout` |
| Lisibilité du texte | `typeset` |
| Écran trop chargé | `distill` |
| Libellés, messages d'erreur, consignes | `clarify` |
| Trop fade / trop voyant | `bolder` / `quieter` |
| Autre taille d'écran ou appareil | `adapt` |
| Lenteur | `optimize` |
| Écran vide, premier usage | `onboard` |
| Motif répété sur plusieurs écrans | `extract` |
| Essayer des variantes d'un élément dans le navigateur | `live` ou `generate` (écrit dans le source à l'acceptation) |
| Je ne sais pas | `/impeccable` seul : il propose et attend |

## Comment formuler la demande

Nommer **l'écran**, **le résultat voulu** et **ce qui ne doit pas bouger**.

> `/impeccable polish le Journal mobile. Fidèle à la maquette Socle commun. Ne pas toucher aux couleurs d'étape,
> aux libellés ni au bouton Noter.`

## D. Terminé quand (projet)

- [ ] Vérifié à 375/390 px et 1440 px, en clair et en sombre
- [ ] Comparé à la maquette ; écarts voulus notés au carnet
- [ ] Plus de P0 ni P1 ouverts (ou reportés explicitement)
- [ ] Tests front verts hors échecs connus ; diff relu
- [ ] Fiche `data/connaissance/doc_app/` relue si le comportement change (US-099)
- [ ] Carnet à jour ; commit sur accord

## E. Application immédiate : Plan mobile

`critique` (11/12 : 22/40, 2 P0, 5 P1), `shape` et le code de l'esquisse A sont faits, non commités. Reste :

1. Vérifier que la feuille de suivi (fiche du rang) offre « Noter » sur le rang.
2. Relire la fiche `doc_app` du Plan ; recette sur le vrai Plan ; commit.
3. `/impeccable critique le Plan sur mobile` (le fichier a changé, les constats du 11/12 ne servent plus à `polish`).
4. `polish`, puis `audit`.

## Ordre proposé pour la suite (à décider)

1. Jeton `--txt3`.
2. Écran de Gaston (central dans `PRODUCT.md`, chemin de « Noter »).
3. Tableau de bord, puis Cultures, Pépinière, Stocks, Journal.
4. Annexes : connexion, onboarding, paramètres.
