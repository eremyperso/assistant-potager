# Épic 24 : un seul lecteur — tests de la saison 2026 (27/12/2026)

Un même scénario de 135 gestes, joué sur plusieurs outils.

## Où on en est

| Essai | Résultat (✅ / 🟠 / ❌) | État |
|---|---|---|
| Telegram, 1er passage (messages reformulés par Claude) | 41 / 55 / 39, recoupé en base | terminé |
| Telegram, 2e passage (joué à la main) | 49 / 3 / 27 sur 79 étapes | arrêté : faussé, le potager n'était pas vide |
| Telegram, 3e passage (à la main, Potager de recette) | 64 / 21 / 50 sur 135 étapes, dont 6 ❌ non jouées | **terminé le 29/12/2026** |
| Pousse+ (La Main Verte) | seules les créations de parcelles aboutissent | terminé |
| Gaston dans la PWA | non joué : jugé trop limité par le porteur | |
| Rejeu automatique de Gaston avec un juge | simulé sans modèle seulement | en attente d'accord (payant) |

## Fichiers

- [Le scénario](SCENARIO_SAISON_2026_TELEGRAM_GASTON.md) : les 135 messages et leurs attendus.
- [Le rapport comparatif](RAPPORT_COMPARATIF_SAISON_2026_POUSSE_TELEGRAM.md) : Telegram 1er passage et Pousse+.
- [Le 2e passage, faussé](SCENARIO_SAISON_2026_resultats_telegram_manuel.md)
- [Le 3e passage, en cours](SCENARIO_SAISON_2026_resultats_telegram_manuel_passage3_potager33.md)
- [Un bilan de saison d'un autre système](BILAN_EXEMPLE_AUTRE_SYSTEME.md), commenté : exemple pour Gaston.
- `telegram-passage-1/` : [relevé](telegram-passage-1/releve_resultats.md) et [dialogues](telegram-passage-1/echanges_telegram_potager2026_pc.md).
- `gaston/` : [essais de création de parcelle](gaston/echanges_gaston_jardin_des_antilles.md).
- `pousse-plus/` : [dialogues](<pousse-plus/Sauvegarde dialogues Pousse plus.md>), [relevé](<pousse-plus/SCENARIO SAISON 2026 TELEGRAM POUSSE PLUS.md>) et captures.

## Restés ailleurs

Outil de rejeu automatique : `tools/rejouer_saison.py`, mode d'emploi dans `docs/domaines/evaluation-compagnon.md`, reprise dans
`docs/contextes/rejeu-saison-gaston.md`. Ses sorties simulées sont dans `rapports_evaluation/`.

Les prénoms sont masqués dans les copies des dialogues Telegram et Gaston ; les originaux sont intacts.
