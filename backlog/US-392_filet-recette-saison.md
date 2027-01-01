**ID :** US-392
**Titre :** Compléter la fiche de recette de la saison 2026 là où elle laisse passer des erreurs
**Épic :** ÉPIC 24 — Un seul lecteur *(nom à valider)*

**Story :**
En tant qu'administrateur
Je veux une fiche de recette qui compare tout ce qui compte dans un geste
Afin qu'une réponse comptée juste le soit vraiment

**Contexte fonctionnel :**
L'essai de lecture du 30/12/2026 a déjà comparé le geste, la culture, la quantité, l'unité, la date, la parcelle et le semis visé, sur les 135 messages puis sur 49 reformulations. Il reste des angles morts :
- **Le texte des notes n'est pas comparé.** À l'étape 110, le jardinier dit avoir récolté 12 pieds ; Mistral note « 12 pieds restants » et l'étape est comptée juste.
- **Le nombre de pieds dit avec un poids n'est pas attendu** (étapes 74, 76, 77, 90, 96, 110, 112). Il finit dans la note, donc hors du stock.
- **Certaines étapes admettent une question**, mais la fiche ne dit pas lesquelles.

**Critères d'acceptance :**
- [x] CA1 : Quand le jardinier dit un poids **et** un nombre (pieds, têtes, bottes) pour une culture dont la récolte arrache le pied, l'attendu porte le **nombre** ; le poids n'est pas exigé, et son absence n'est pas une faute (US-402, CA7, décision du porteur du 30/12). Les cultures reproductrices et vivaces attendent les deux. Une valeur écrite seulement dans la note ne compte pas comme notée
- [x] CA1 bis : Les totaux de la fiche de recette suivent CA1 : **76,5 kg** au lieu de 107 (carottes 2,5 au lieu de 11 ; pommes de terre et betteraves 0 au lieu de 18 et 4), et les cumuls à partir de l'étape 74 sont recalculés. L'objectif « au moins 100 kg » est retiré ou réécrit
- [x] CA2 : Une note qui contredit la phrase ou contient un chiffre non dit est signalée « à relire » dans le rapport. Elle n'est plus comptée juste en silence
- [ ] CA3 : L'attendu dit, étape par étape, si une question est acceptable et laquelle. Cas à trancher : 56 et 59 (plants en place ou en godet ?), 65 (quelles salades ?), 88 (quelles tomates ?), 113 (variété des 4 kg)
- [ ] CA4 : Le porteur tranche les attendus encore ouverts : 65 (7 salades = 1 batavia et 6 feuilles de chêne, proposé), 97 (« 3 tomates » : quantité ou simple note), 114 (« des vertes comprises » : simple note, proposé), 127 (une observation par culture, ou une seule)
- [x] CA5 : L'attendu suit la décision du 29/12 : une récolte au-delà du stock, ou sur un stock inconnu, est notée et signalée. Un sachet n'est jamais converti en nombre de graines ou de pieds
- [x] CA6 : L'essai de lecture et le rejeu complet (`tools/rejouer_saison.py`) utilisent les mêmes attendus. Une étape jugée fausse par l'un ne peut pas être juste pour l'autre sur la même donnée
- [x] CA7 : Les réponses déjà enregistrées le 30/12 sont renotées avec la fiche complétée, sans nouvel appel. Le rapport montre l'ancien et le nouveau score côte à côte
- [ ] CA8 : Un **nouveau** jeu d'au moins 40 reformulations est écrit par le porteur ou un proche, et rangé hors du dépôt. Claude ne le lit pas, ne le copie pas et ne le cite pas ; l'outil ne rend que des numéros d'étape et des résultats par type de geste
- [x] CA9 : `--verifier` est vert, sans aucun appel à un modèle

*Nouvelles règles de récolte (US-402)*
- [x] CA10 : **Les 135 messages ne changent pas**, pour rester comparables aux passages déjà joués. Seul l'attendu change
- [x] CA11 : La consigne « Combien de pieds ? » disparaît de la fiche de recette, ainsi que « répondre au nombre de pieds : 18 » à l'étape 66. Si Gaston pose encore cette question, l'étape n'est plus juste
- [x] CA12 : L'attendu dit ce que voit le jardinier après chaque récolte d'une culture végétative : un reste sûr (pommes de terre, 15 pieds après l'étape 76 ; poireaux, 22 à l'étape 130) ou « en récolte » avec le cumul par unité (radis, épinards, carottes, betteraves, mâche)
- [x] CA13 : Le refus connu de l'étape 33 (2 bottes de radis) disparaît. Aux étapes 75, 78 et 125, le jardinier déclare finie une culture que le stock a déjà soldée : Gaston répond qu'elle était déjà terminée et depuis quand (23 juin, 5 juillet, 18 novembre), sans erreur et sans rien écrire en double (décision du porteur, 30/12/2026). Vérifié le 30/12 : l'application le fait aux trois étapes
- [x] CA13 bis : Quand une récolte comptée vide le stock (étape 77), Gaston annonce « culture terminée ». Une récolte sans variété n'en reçoit aucune d'office
- [x] CA14 : Le bouton « C'était la dernière » est ignoré pendant la saison : la fin est toujours dite dans un message. Il n'est pas proposé quand le message annonce déjà la fin (étapes 110 et 118)
- [x] CA15 : L'état du potager envoyé au modèle suit la même règle : un reste seulement s'il est sûr, sinon « en récolte » et le cumul
- [x] CA16 : Un court scénario complémentaire, joué dans un potager vide, couvre ce que la saison ne montre pas : kilos seuls sur une culture installée en pieds ; pieds puis kilos ; récolte supérieure au reste connu ; perte sur un reste inconnu ; appui sur « C'était la dernière » ; culture « à clore » après 30 jours, puis remise « en récolte »

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : analyse
- Migration BDD requise : non
- Dépendances : US-402 pour jouer CA11 à CA14 et CA16 dans l'application ; l'attendu peut s'écrire avant. À la charge du porteur : CA3, CA4 et les phrases de CA8
- Végétatif (carotte, betterave, salade) : les pieds récoltés sortent du stock, d'où CA1 ; dit avec un nombre, le poids n'entre pas dans les kilos récoltés. Reproducteur (tomate, haricot) : le poids s'ajoute au rendement, le nombre de pieds ne change pas
- Le jeu du 30/12 a servi : il ne prouve plus rien pour une fiche ou une consigne modifiée ensuite
- Fiche à mettre à jour : `docs/domaines/evaluation-compagnon.md` (l'essai de lecture n'y figure pas)
- Modèle / effort conseillé : **Sonnet 5.6, `medium`**

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Given l'attendu d'une étape est une récolte de 2 kg et de 12 pieds de betterave
When la lecture porte 2 kg et la note « 12 pieds restants »
Then l'étape n'est pas comptée juste
And le rapport nomme l'écart : nombre de pieds absent, note à relire
```

**Labels :** `us`, `evaluation`, `compagnon`
