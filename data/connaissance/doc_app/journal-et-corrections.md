---
titre: Relire et corriger le journal du potager
famille: doc_app
source: Guide de l'Assistant Potager
niveau_confiance: verifie
index_terms:
  - "journal"
  - "corriger une saisie"
  - "export"
---

# Relire et corriger le journal du potager

## Retrouver quand un geste a été fait

**Intention :** procédure
**On parle aussi de :** journal ; historique ; carnet ; quand ai-je semé ; retrouver une date ; mes dernières actions

Le journal liste tout ce qui a été enregistré, du plus récent au plus ancien, groupé par journée (le nom du jour est en capitales). Dans une journée, les gestes restent chacun sur une ligne, et les notes du jour sont regroupées en « 3 notes » : la première s'affiche à la main avec sa culture et sa parcelle, les notes sans texte sont seulement comptées (« 1 sans texte ») et « + 1 autre » déplie les suivantes. Un bandeau de Gaston résume la semaine (« Cette semaine : 1 récolte (1,2 kg), 1 paillage et 6 notes »). Il se parcourt page par page, trente lignes à la fois, se cherche par culture, parcelle ou mot de la note, et se filtre par type de geste ou par jour ; il suit la date choisie sur la réglette. Depuis le compagnon de terrain, une demande directe — « quand ai-je planté les courgettes ? » — évite d'avoir à faire défiler quoi que ce soit.

Toucher un geste ouvre la fiche de **sa** culture de la saison : une récolte de pâtisson faite sur la planche centrale ouvre le pâtisson de la planche centrale, même terminé, jamais celui d'une autre parcelle.

Le compagnon répond aussi, en une phrase et sans appel au modèle, aux questions de compte et de période posées au carnet : combien de fois un geste a été fait (« combien de fois j'ai arrosé les tomates ce mois-ci »), la liste des occurrences d'un type de geste (« quels traitements ai-je faits sur les tomates »), ou ce qui s'est fait sur une période (« qu'ai-je fait hier », « cette semaine », « le 4 mars »). Sans période citée, le compte porte sur la saison en cours et le récapitulatif sur les sept derniers jours : la réponse le dit. Une période sans geste reçoit la réponse « rien d'enregistré ». Au-delà de quinze gestes, la réponse résume par type de geste et renvoie vers l'historique de l'application.

Le journal s'ouvre aussi **déjà filtré** depuis un autre écran : le lien « Tout voir » de la carte « Sol et entretien » d'une parcelle l'ouvre sur cette planche et sur ses seuls gestes de sol. Le filtre posé par un lien est alors **nommé en haut de la liste** — « Filtré sur la parcelle planche du nord et les gestes de sol et d'entretien » — et se retire d'un appui : une liste plus courte ne reste jamais inexpliquée.

## Corriger un geste mal compris

**Intention :** procédure
**On parle aussi de :** rectifier ; modifier une saisie ; erreur de transcription ; mauvaise culture ; mauvaise quantité

Un geste enregistré de travers se corrige sans avoir à le supprimer puis à le ressaisir. Il suffit de décrire ce qu'on veut reprendre — le dernier geste, ou la mise en godet de fèves du vingt juillet — pour que l'assistant propose les enregistrements correspondants, puis de choisir le champ à changer. La correction porte sur ce seul champ, et tous les calculs qui en dépendent, stock compris, s'ajustent aussitôt. La filière d'un semis se corrige de la même façon : « non, c'était en pépinière » suffit. Le déplacement d'un lot se corrige aussi — vers une autre pépinière — et se supprime : le lot retrouve alors son emplacement d'avant. De même, une levée notée se corrige (un autre nombre de levés) et se supprime : le lot retrouve son comptage précédent, ou aucun. Le parcours de correction s'ouvre aussi en le disant — « je me suis trompé sur ma dernière saisie » — mais il ne corrige jamais seul : il pose les mêmes questions que si on l'avait ouvert à la main, parce qu'une donnée déjà validée une fois mérite le même soin que sa saisie. Pour un geste qu'on vient d'enregistrer, il est plus court de dire directement ce qui était faux (voir plus bas, « Corriger ou annuler d'une phrase ce qui vient d'être enregistré »).

## Supprimer un enregistrement en trop

**Intention :** procédure
**On parle aussi de :** effacer ; annuler une saisie ; doublon ; geste enregistré deux fois

Un geste saisi deux fois, ou qui n'a jamais eu lieu, peut être supprimé depuis la même recherche que la correction. La suppression retire définitivement le geste des calculs : le stock, la pépinière et les bilans se recalculent immédiatement sans lui. Corriger et supprimer demandent d'être au moins éditeur du potager ; un membre en lecture seule peut tout consulter sans rien modifier.

## Emporter le contenu du journal

**Intention :** procédure
**On parle aussi de :** export ; tableur ; télécharger ; sauvegarde ; fichier ; où sont les exports ; menu des trois points ; CSV ; JSON

Les exports ne sont plus en ligne dans la page : ils se trouvent dans le menu « ⋯ » de la barre d'outils, sous « Exporter en CSV » et « Exporter en JSON ». Le Journal et les Stocks en ont un ; le menu exporte la page affichée en tableur ou en fichier de données. L'export reprend exactement ce qui est à l'écran, filtres appliqués, et non l'intégralité du carnet : ce qui est exporté est donc ce qui a été relu.

## Corriger ou annuler d'une phrase ce qui vient d'être enregistré

**Intention :** procédure
**On parle aussi de :** en fait c'était 3 rangs ; annule le dernier semis ; je me suis trompé ; non, c'était des carottes ; rectifier ce que je viens de dire ; annuler mon dernier geste ; corriger sans passer par l'historique

Juste après avoir enregistré un geste, il suffit de dire au compagnon ce qui était faux : « en fait c'était 3 rangs », « oups, c'était 2 plants », « non, des carottes », « annule le dernier semis ». Il comprend que la phrase reprend un geste déjà noté — elle ne crée pas un second semis — et propose la correction avec l'avant et l'après sous les yeux, par exemple « Semis radis : 2 rangs → 3 rangs ». Rien ne change tant que la correction n'est pas confirmée. Une annulation, qui retire le geste du carnet, se confirme uniquement avec le bouton, jamais d'un simple « oui ».

Le compagnon retrouve le geste parmi ce qu'il a fait pour vous ces vingt-quatre dernières heures : « le dernier semis » désigne le plus récent, une culture ou un type de geste cité désigne celui-là, et seul ce que la correction concerne est retenu — « 8 rangs » ne vise ni un arrosage, ni un semis compté en graines, « 2 plants » vise le geste compté en plants. Sans autre indice, c'est le geste des dix dernières minutes. La correction arrive toujours sous forme de carte, avec ses boutons : « oui » la confirme. Une parcelle qu'on vient de créer ou de modifier se corrige de la même façon : après « passe la planche principal à 6 rangs », « en fait c'était 8 rangs » propose « principal — nombre de rangs : 6 → 8 ». Revenir en arrière sur une parcelle demande de dire la valeur à remettre. Quand deux gestes pourraient être visés, il demande lequel en les nommant, plutôt que de choisir à votre place. La nouvelle valeur doit avoir été dite — un nombre, une culture, une parcelle qui existe — et la correction passe par les mêmes contrôles qu'une saisie. Un semis dont des godets sont déjà issus ne s'annule pas d'une phrase : il se retire par le parcours de correction.

Dans les dix minutes qui suivent un geste, une phrase qui commence par « en fait », « finalement », « non » ou « je me suis trompé » est lue comme une correction, même si elle ressemble à un nouveau geste ; au-delà, elle redevient un geste à enregistrer. « Annule… » n'enregistre jamais de geste. Cette correction par une phrase passe par le compagnon conversationnel : quand il n'est pas disponible, le parcours de correction reste le chemin.
