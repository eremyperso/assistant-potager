---
titre: Le stock de plants et son calcul
famille: doc_app
source: Guide de l'Assistant Potager
niveau_confiance: verifie
domaines_aide: stock
index_terms:
  - "comment est calculé mon stock"
  - "unité dominante"
  - "date de référence"
---

# Le stock de plants et son calcul

## Comment le stock d'une culture est calculé

**Intention :** comprendre
**On parle aussi de :** d'où vient ce chiffre ; inventaire des pieds ; combien il me reste ; compteur ; solde ; comptage automatique

Le stock ne se saisit jamais à la main : il se déduit des gestes enregistrés. L'assistant part de ce qui a été mis en terre, retire ce qui a été déclaré perdu ou terminé (une fin de culture retire tout ce qui restait sur sa parcelle), et retire aussi les récoltes dites en pieds lorsque récolter arrache le pied. Une récolte en bottes ou au poids ne dit pas combien de pieds sont partis : le nombre n'est alors plus affiché, la culture est dite « en récolte » avec ce qui a été ramassé. Aucun inventaire n'est donc à tenir à jour, et il n'existe pas de bouton pour corriger un stock directement. Corriger le geste fautif dans le journal suffit : le chiffre se recalcule à chaque consultation, à partir de la liste des gestes et d'elle seule. Les pieds terminés et les pieds perdus quittent le stock de la même façon, mais sont comptés à part : une culture menée à son terme n'est pas une perte.

## Ce qu'une plantation ajoute au stock

**Intention :** comprendre
**On parle aussi de :** mise en terre ; pieds plantés ; rangs ; combien de pieds compte une plantation

Une plantation ajoute la quantité annoncée, multipliée par le nombre de rangs quand un rang a été précisé : six poivrons plantés en deux rangs comptent pour douze pieds. Un semis fait directement dans une parcelle de plein champ compte lui aussi comme une plantation, sans conversion d'aucune sorte : des mètres carrés restent des mètres carrés, des graines restent des graines, et personne ne devine combien de pieds sortiront d'un mètre carré semé. Un semis en pleine terre noté sans quantité est « en place », sans aucun nombre affiché ; des pieds dits au semis (vingt pieds de betterave) sont le stock de départ.

## Pourquoi un semis en barquette ne compte pas encore dans le stock

**Intention :** diagnostic
**On parle aussi de :** graines semées ; plateau ; barquette ; sous serre ; pas encore en terre ; semis invisible au jardin

Un semis démarré à couvert — sans parcelle indiquée, ou dans une parcelle déclarée serre ou pépinière — n'alimente pas le stock de la culture : rien n'est encore en terre au jardin. Ces graines vivent dans la pépinière, puis dans les godets, et rejoignent le stock au moment de la plantation, pas avant. Un semis rattaché à une vraie parcelle de plein champ, lui, entre au stock immédiatement, puisqu'il est bel et bien en place.

## Pourquoi le total affiché ignore une partie de mes saisies

**Intention :** diagnostic
**On parle aussi de :** unités mélangées ; grammes et pieds ; total qui semble faux ; chiffre incohérent ; mètres carrés

Deux unités différentes pour une même culture ne s'additionnent jamais : cent graines et deux mètres carrés ne font pas cent deux de quoi que ce soit. Lorsqu'une culture a été saisie tantôt d'une façon, tantôt d'une autre, seule l'unité la plus représentée est comptée dans le total ; les autres en sont exclues plutôt que converties au jugé. Reprendre les gestes concernés pour les ramener à une même unité rétablit un total juste. Le poquet et le mètre de rang sont des unités à part entière : un poquet n'est jamais compté en plants ni en graines, un mètre de rang jamais en mètres carrés. Trois poquets de courge et deux plants de courge ne font donc pas cinq, et une perte de deux poquets se retire des poquets. Une récolte pesée en kilos d'une culture semée en poquets s'ajoute au rendement sans changer le nombre de poquets.

## Consulter le potager tel qu'il était à une date passée

**Intention :** procédure
**On parle aussi de :** date de référence ; remonter le temps ; état au premier mai ; comparer deux moments de la saison

Une date de référence peut être donnée pour arrêter le calcul à ce jour-là. Le stock, la pépinière et les bilans ne tiennent alors compte que des gestes enregistrés jusqu'à cette date, celle du geste et non celle de la saisie. C'est ce qui permet de comparer deux moments de la saison sans rien effacer, et de retrouver l'état exact du jardin le jour d'une plantation ancienne.

## Faire défiler les dates avec la réglette

**Intention :** procédure
**On parle aussi de :** réglette ; règle des temps ; curseur de date ; faire défiler les semaines ; voir mon potager d'avant ; parcourir l'historique du potager ; la règle à côté de la date

Dans l'application web, le bouton de date de la barre d'outils (il affiche « Aujourd'hui ») ouvre la réglette juste en dessous, dans toutes les vues sauf le tableau de bord ; quand on regarde un autre jour, il passe en ambre avec la date courte, par exemple « 12 nov. ». On la glisse au doigt ou à la souris (elle continue sur son élan), on touche un jour ou un mois pour y sauter, ou on avance d'un jour avec les flèches du clavier, d'une semaine avec Maj. L'écran ne se recalcule que lorsque la réglette s'arrête, jamais pendant le glissé. Elle couvre les vingt-quatre derniers mois et ne va pas au-delà du jour même : un jour à venir ne se consulte pas. Le bouton « Aujourd'hui » de la réglette ramène au présent, et la réglette se retrouve sur tous les écrans qui portent le bouton de date.

## Me reste-t-il des graines dans mes sachets ?

**Intention :** explication
**On parle aussi de :** réserve de graines ; stock de semences ; sachets de graines ; graines gardées ; graines épuisées ; à racheter

L'application ne tient pas de stock de graines : elle ne sait pas ce qu'il reste dans vos sachets, seulement ce que vous avez semé. Des graines semées ne sont plus une réserve, même si elles n'ont pas encore levé. À cette question, le compagnon le dit, puis propose de lister les semis pas encore levés.

Dans l'onglet Semer de la Pépinière, « graines en stock » veut dire que la culture est en cours dans votre potager, avec un stock supérieur à zéro ; « Graines épuisées : à racheter », que la culture y a été notée mais qu'il n'en reste rien aujourd'hui. Ces mentions viennent de vos cultures, jamais d'un compte de sachets : regardez les vôtres avant de racheter.
