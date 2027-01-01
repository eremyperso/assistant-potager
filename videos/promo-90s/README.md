# Vidéo promo 1 min 30 — « Les bons gestes »

Deuxième film promotionnel de l'Assistant Potager (marque « Les bons gestes », compagnon Gaston),
90 s. Reprend la chaîne de production de `../promo-30s/` (film de 60 s, livré le 29/11/2026), sans le
kit CapCut : **le livrable est le film complet produit par HyperFrames** (voix, sous-titres incrustés,
musique, bruitages).

Suivi : section « Vidéo promo 1 min 30 » de `docs/CARNET_DE_TRAVAIL.md`.

## Chaîne de production

La voix donne le tempo : on n'anime **jamais** avant d'avoir mesuré les voix.

| # | Étape | Dossier | Livrable | Sort de |
|---|---|---|---|---|
| 0 | Brief et arbitrages | `00_brief/` | `BRIEF_PREPARATOIRE.md` tranché | le porteur |
| 1 | Matrice des messages | `01_scenario/` | `MATRICE_MESSAGES.md` (fonctions → temps du film, preuve par fonction) | fonctions vérifiées dans l'app |
| 2 | Scénario | `01_scenario/` | `SCENARIO.md` | matrice validée |
| 3 | Jeu de données | `06_jeu_de_donnees/` | `JEU_DE_DONNEES.md` | scénario |
| 4 | Dialogues | `02_dialogues/` | `DIALOGUES.md` (texte écrit pour l'oreille) | scénario + données |
| 5 | Voix | `03_voix/` | un WAV par séquence, durées mesurées | dialogues figés |
| 6 | Storyboard | `04_storyboard/` | `STORYBOARD.md`, durées = durées des voix | voix mesurées |
| 7 | Planches | `05_planches/` | gravures + écrans, un nœud par élément animé | storyboard |
| 8 | Mouvements | `07_mouvements/` | `MOUVEMENTS.md` (grammaire + indications par plan) | planches |
| 9 | Film HyperFrames | `08_film/` | projet HyperFrames, une scène = une sous-composition, rendu MP4 −14 LUFS | planches + mouvements |
| 10 | Version verticale | `09_vertical/` | 9:16 pour Reels, TikTok, Shorts (si retenue) | film 16:9 validé |

Les étapes 3 et 4 se font ensemble : une réplique cite une donnée, la donnée doit exister.

## Ce qui se reprend du film de 60 s

| Élément | Source | Reprise |
|---|---|---|
| Charte gravure | `../promo-30s/05_planches/STYLE_GRAVURE.md` | telle quelle (sauf décision contraire) |
| Générateur d'écrans | `../promo-30s/05_planches/ecrans/generer_ecrans.py` | importé ou copié, écrans à étendre |
| Générateur du film | `../promo-30s/08_film/outils/construire.py` | modèle (préfixes, styles bornés, calage sur les mots) |
| Voix de Gaston | `../promo-30s/03_voix/` (voice_592, Voxtral) | même voix, nouvelles prises |
| Jeu de données | `../promo-30s/06_jeu_de_donnees/` | potager du Clos, Léa et Yann, si on garde l'univers |

## Conventions

- **Identifiant de plan** : `S01_P01` (séquence, plan) ; tout fichier d'un plan porte cet identifiant.
- **Plateforme** dans chaque ligne du storyboard : `PWA-desktop`, `PWA-mobile`, `Telegram`,
  `Client-LLM`, `Motion` (plan graphique sans interface).
- **Rien n'est promis que l'app ne fait pas** : chaque fonction montrée renvoie à une preuve (US, écran,
  fiche `data/connaissance/doc_app/`) dans la matrice.
- **Données réalistes, jamais réelles** ; aucune adresse affichée.
- Charte : `docs/identite-visuelle/` ; Gaston garde son dessin.
