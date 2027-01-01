**ID :** INC-029
**Titre :** Menu « Quelle variété récoltez-vous ? » : nombre de plants faux, récoltes déjà faites non déduites
**Type :** Incident
**Priorité :** Mineur

**Signalé le :** 2026-12-29

**Reproduction (jeu de test réalisé) :**
Bot Telegram (dev), potager « Potager de recette » (n° 33), étape 65 du rejeu de la saison 2026.
1. Salade batavia : 12 plants plantés le 08/03/26, récoltes de 4 (25/04) et de 5 (06/05), perte de 2 (08/05).
2. Salade feuille de chêne : 10 plants plantés le 30/05.
3. Envoyer « 8 juin 2026 ramassé 7 salades ».

**Résultat obtenu :**
Le menu de choix de variété propose batavia (10 plants) et feuille de chêne (10 plants).
Le nombre est faux pour la batavia. La récolte elle-même est bien enregistrée.

Aucune capture fournie.

**Résultat attendu (ou : ce qui ne devrait pas se produire) :**
Le menu propose batavia (1 plant, soit 12 plantés - 9 récoltés - 2 perdus) et feuille de chêne (10 plants).

**Analyse grosse maille (premier niveau — pas un diagnostic) :**
- Zone(s) impactée(s) : Bot Telegram (saisie d'une récolte).
- Nature probable : régression logique ou calcul incomplet. Le menu calcule plantés - perdus - terminés, sans les récoltes, alors que
  `stock_actif_variete` est déjà utilisée ailleurs (menu des pertes, `app/services/evenements.py`) et, selon le signalement, donne 1 ici.
- Fichiers probablement concernés : `app/bot/saisie.py` (vers les lignes 685-705 : le filtre des variétés proposées et le libellé des
  boutons utilisent le même calcul), `utils/stock.py` (`stock_actif_variete`).
- À vérifier : une variété entièrement récoltée pourrait, pour la même raison, rester proposée dans le menu (non constaté).
- Corpus de connaissance concerné : non a priori, la correction rétablit le comportement attendu.

**Labels :** incident, bot
