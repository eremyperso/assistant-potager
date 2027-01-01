# compagnon-libre

maj : 26/12/2026 · branche : aucune dédiée · US : aucune, à cadrer (voisines : US-344, 345, 346)

## Objectif
Un Gaston naturel, qui utilise toutes les fonctions du potager et pilote la PWA (demande du porteur, 26/12).

## État
- Étude faite, rien codé, non commitée : `docs/EPIC 20…/ETUDE_COMPAGNON_LIBRE_2026-12-26.md` (chiffres et preuves).
- Conclusion : un modèle récent aide, mais pas seul. Freins : textes remplacés par le code (`_composer`), outils manquants
  (17 fonctions sur 44), écran ouvert non transmis au modèle.
- Essai d'une conversation par le connecteur MCP, sans surcouche : Sonnet bon, Haiku manque de recul. Indice seulement.

## Décisions (du porteur)
- Aucune encore.

## À décider (porteur)
1. Construire le mode « libre » derrière un interrupteur, puis essai à l'aveugle (5 à 10 $, accord écrit à demander).
2. Données des usagers hors d'Europe acceptées ou non (écarte Sonnet en API directe).
3. Décisions remises en cause : Nano, « aucun conseil général », US-344/345 après G2.

## Pièges
- Mistral 5 Nano est en préversion : entraînement sur les données, sans refus possible (conditions Mistral, §4.3).
- Claude dans la passerelle : `temperature=0` toujours envoyée, refusée ; il faut un adaptateur natif (outils, blocs de
  réflexion à conserver, cache). Le raisonnement compte dans les 1 024 jetons de sortie.
- `COMPAGNON_REPONSES_ECRITES=non` coupe aussi le contrôle des chiffres et laisse une consigne incohérente : ce n'est pas
  le mode libre.
- La grille du juge exclut le style : elle ne peut pas départager sur le naturel.
- Affichage au fil de l'eau : incompatible avec les filtres actuels, qui attendent le texte entier.

## Prochaine étape
Accord du porteur sur le mode libre, puis cadrage en US.

## À lire pour reprendre
- L'étude ci-dessus, §6 · `boucle.py` (`PROMPT_FIXE`, `_composer`, `CAPACITES_ECARTEES`) · `frontend/src/lib/intentions.js`
