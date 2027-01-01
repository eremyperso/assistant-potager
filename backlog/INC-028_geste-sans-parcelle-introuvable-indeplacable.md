**ID :** INC-028
**Titre :** Geste dicté sans parcelle : aucun choix proposé, puis culture introuvable hors vue Cultures et impossible à déplacer
**Type :** Incident
**Priorité :** Majeur

**Signalé le :** 2026-12-29

**Reproduction (jeu de test réalisé) :**
Bot Telegram en local (dev), potager « Potager de recette » (n° 33), pendant le rejeu de la saison 2026, vers l'étape 25 :
1. Dicter ou écrire un geste sans indiquer de parcelle, puis l'enregistrer.
2. Chercher ensuite la culture dans les différentes vues.
3. Essayer de la déplacer vers une parcelle.

Le message exact envoyé n'a pas été fourni, ni la vue ou la commande utilisée pour le déplacement. Contexte : à l'étape 25, le porteur a dû
reformuler « 21/03/26 petit carré aromates : planté 2 pieds de ciboulette, 3 persil et 1 menthe achetés au marché » en plaçant la
parcelle en fin de phrase. Le lien entre cette première formulation et l'incident n'est pas confirmé.

**Résultat obtenu :**
- Le bot ne propose pas de choisir une parcelle : le geste est enregistré « sans parcelle ».
- Les cultures concernées sont introuvables ensuite, sauf dans la vue Cultures.
- Il est impossible de les déplacer vers une parcelle.

Aucune capture fournie.

**Exemples reproductibles ajoutés le 29/12/2026 (étapes 62, 64 et 72, vérifiés en base) :**
- « 24/06/26 arrosé tomates courgettes et haricot ce soir » : 3 actions annoncées. Courgette et haricot rattachés à leur parcelle ;
  tomate enregistrée sans parcelle ni culture rattachée (événement 1047), et introuvable pour le porteur.
- « 28/05/26 canicule 32°, paillé les tomates et les courgettes » : même résultat pour la tomate (événement 1038).
- « le 03/06/26 tuteuré les tomates », une seule culture : la Planche tomates est bien renseignée (événement 1041).
- Dans les trois cas, deux variétés de tomate étaient en place, toutes deux dans la Planche tomates. L'écart apparaît donc avec
  plusieurs cultures dans un même message ; la cause reste à confirmer.

**Résultat attendu (ou : ce qui ne devrait pas se produire) :**
- Quand la parcelle manque, le bot propose de la choisir avant d'enregistrer.
- Un geste enregistré sans parcelle reste retrouvable et peut être déplacé vers une parcelle.

**Analyse grosse maille (premier niveau — pas un diagnostic) :**
- Zone(s) impactée(s) : Bot Telegram (saisie, déplacement), API/Backend, probablement Frontend (visibilité hors de la vue Cultures).
- Nature probable : à investiguer. Un choix de parcelle avec bouton « Sans parcelle » et une commande `/deplacer` existent déjà dans le code :
  il reste à comprendre pourquoi ils n'ont pas joué ici. À vérifier en premier : le cas d'un message portant plusieurs cultures.
- Fichiers probablement concernés : `app/bot/saisie.py` (choix de parcelle), `app/bot/deplacement.py`, `app/services/evenements.py`
  (`evenements_localises_pour_maj`, `deplacer_evenements`), `app/bot/commandes_plan.py` (rubrique « Non localisé »).
- Corpus de connaissance concerné : oui — `data/connaissance/doc_app/parcelles-et-plan.md` (cultures sans parcelle) et
  `data/connaissance/doc_app/enregistrer-un-geste.md`, à relire et à corriger dans la même livraison si le comportement change.

**Labels :** incident, bot
