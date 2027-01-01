# ecrans-de-pilotage

maj : 24/12/2026 · branche : epic-22-bilan-de-saison · US : aucune (retouche Impeccable de `admin/`)

## Objectif
Relever le 12/20 de l'audit du 22/12 (accessibilité, performance, thème, responsive, intégrité).

## État
- Fait et commité (22/12) : layout, distill, clarify, colorize, adapt, harden, polish ; les 14 constats traités.
  Règles dans `admin/CLAUDE.md`.
- Non vérifié : écrans sur vraies données, vrai téléphone ; fiches potager et jardinier jamais vues à l'audit.
- 4 tests US-316 échouent depuis le 17/11 (date figée dans le test), sans lien avec les écrans.

## Décisions
- À conserver : écart jamais signalé par la couleur seule, un tableau par graphique, aucun défilement horizontal de
  page, pannes d'API expliquées.

## Pièges
- La pastille n'est lue que dans un onglet visible.
- `frontend/` non touché : son `--txt3` (3,05:1) reste faible dans l'application des jardiniers.

## Prochaine étape
Relire à l'écran, puis `/impeccable audit` sur « écrans de pilotage (admin/) » ; à part, `/impeccable doctor`.

## À lire pour reprendre
- `admin/CLAUDE.md` · `docs/domaines/pilotage-llm.md`
- Rapport : `.impeccable/audit/2026-12-22T09-29-01Z__admin-src.md` (ignoré par git, sur ce PC seulement)
