# gaston-mode-emploi

maj : 24/12/2026 · branche : aucune dédiée · US : petit épic à part, à cadrer

## Objectif
Gaston répond juste aux questions sur le mode d'emploi, sur la PWA et sur Telegram.

## État
- Constat (23/12) : PWA 0/5 (inventions, contraire de la fiche sur « décocher »), Telegram 0/3 (mauvaise section
  recopiée en entier). `/bilan …` marche ; « bilan pâtisson cette année » part vers `/stats` → « Aucune donnée »
  (cause non cherchée), et `/help bilan` conseille ces phrases.
- Recherche (lecture seule, `potager_dev`) : sections à jour en base ; bonne section 2e, 3e ou absente des 6 ; scores
  0,88-0,96, toujours « servi » ; longues sections devant. Mode Support : même classement.
- Non vérifié : 3 réponses PWA sans source, documentation sans doute non consultée (à voir dans les journaux).

## Décisions (porteur)
- 23/12 — démarche comme l'épic 20, en petit épic à part.

## Démarche
1. Jeu de scénarios : section attendue, faits à dire et à ne jamais dire ; questions d'autres personnes, avec une
   partie réservée non lue.
2. Mesure de la recherche sur la vraie base (gratuite).
3. Mesure des réponses (payante : accord écrit, volume et prix annoncés).
4. Diagnostic : non consultée, mauvaise section, invention, trop long.
5. Correction, puis remesure.

## Pièges
- US-375 et US-099 vérifient la recherche sur SQLite, qui ne classe pas comme PostgreSQL.
- Les 8 questions du 23/12 sont un contrôle, pas une preuve. Aucune règle sur une phrase.
- « récolté » dans une question restreint la recherche aux fiches de récolte (la section « récolté cette année » vit
  donc dans `recoltes-et-pertes.md`).

## Pistes, à départager par la mesure
Classement (titre, mots rares), « En bref » par section, consultation obligatoire de la doc, « je ne trouve pas ».

## Prochaine étape
Cadrage et jeu v1, sans développement ni appel payant (à lancer par le porteur, qui a des questions à ajouter).

## À lire pour reprendre
- `docs/domaines/socle-connaissance.md` · `llm/rag.py` et `app/services/connaissance.py` (chercher avant de lire)
