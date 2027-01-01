# Scénario : une saison complète au potager (février à novembre 2026)

À jouer deux fois, en entier : sur **Telegram** puis avec **Gaston** (application web, piloté par Claude dans le navigateur).

## Résultat du rejeu Telegram du 27/12/2026

Bot **potager2026_pc**, potager « Jardin des Antilles », vide au départ ; étapes 1 à 135 jouées. **42 ✅ · 52 🟠 · 41 ❌**

Défauts à corriger en priorité :
1. « Sachet » converti en « graines » (18, 24, 35, 49, 84, 103) : bloque ensuite les retraits de pieds et des récoltes.
2. Dates fausses (43, 127).
3. « annule » interprété comme une correction de date (102).
4. Réponses en discussion (« Je note ce geste ? ») sans carte : un « oui » n'est pas compris.
5. Fins de culture, protections (voiles) et clôtures de lots mal ou pas reconnues.
6. Gestes sur plusieurs parcelles (32, 38, 42).

## Le potager

- Potager démo, nord de l'Île-de-France, 3 personnes.
- **80 m² cultivés**, plus une serre chauffée et un châssis, non comptés.
- **Objectif : au moins 100 kg** de légumes pesés. Ne comptent pas : radis, aromatiques, légumes à la pièce (salades, choux, poireaux). Épinards et mâche sont un bonus hors total.

| Parcelle | m² | Rotation sur la saison |
|---|--:|---|
| Planche tomates | 12 | tomates, poivrons, basilic → ail (hiver) |
| Planche courges | 16 | épinards → courgettes, concombres → fèves (hiver) |
| Planche racines | 14 | carottes, betteraves |
| Planche salades | 10 | radis, salades → salades d'été → choux frisés |
| Planche patates | 12 | pommes de terre → poireaux |
| Planche haricot | 14 | haricots (2 semis) → mâche |
| Carré aromates | 2 | ciboulette, persil, menthe |
| Serre (pépinière chaude) | hors surface | tomates, poivrons, basilic, courgettes, concombres |
| Chassis (pépinière froide) | hors surface | endurcissement |

## Règles pour rejouer

1. **Deux potagers vides distincts**, un par canal. Rejouer sur le même potager doublerait tous les gestes. Par exemple « Démo » pour Telegram et « Démo Gaston » pour la PWA.
2. Vérifier le potager actif avant le premier message.
3. Un message par étape, **recopié tel quel**, fautes comprises. Garder la date : sans elle, le geste serait daté du jour du rejeu.
4. Jouer dans l'ordre : les stocks et les lots dépendent des étapes précédentes.
5. Confirmer la carte si elle correspond à la colonne « Attendu ». Sinon, ne pas confirmer, noter l'écart, et ne redire la demande qu'**une fois** avec d'autres mots.
6. Cocher TG ou Gaston : ✅ conforme, 🟠 conforme après reformulation ou question imprévue, ❌ échec.

### Si l'assistant pose une question

| Question | Réponse |
|---|---|
| Quelle parcelle ? | celle de la colonne « Attendu », sinon celle du tableau des parcelles |
| Quelle variété ? | tomates : cœur de bœuf (ou cerise si dit) ; carottes : nantaise ; pommes de terre : charlotte ; sinon « sans variété » |
| Semis en pépinière ou en pleine terre ? | pépinière si dans la serre, sinon pleine terre |
| Combien de pieds (récolte pesée) ? | carottes : 12 par kg ; pommes de terre et betteraves : nombre du message ; tomates, courgettes, concombres, poivrons, haricots : aucun pied retiré |
| Créer la parcelle ? | oui seulement aux étapes de création (1 à 9) ; ensuite, répondre non et noter ❌ |
| Au potager ou en pépinière ? (perte) | pépinière si le message parle de godets ou de plants non plantés |

## ⚠️ Ce que Gaston ne sait peut-être pas encore faire

Les étapes marquées ⚠️ touchent à des opérations que le tableau de parité (US-380) donne comme absentes ou incomplètes dans Gaston : création de parcelles, levée, mise en godet, perte et vente de plants, clôture de lot, certains soins, correction. **Ce tableau vient des documents, pas d'une vérification dans le code.** Un échec sur ces étapes est un résultat à noter, pas une erreur de saisie.

Si un échec bloque la suite (parcelle ou lot manquant), faire l'étape sur Telegram dans le potager « Démo Gaston », la marquer ❌ côté Gaston, puis continuer.

## Mise en place (début février)

*Météo : Première décade douce (5 à 13 °C), pluvieuse.*

| # | Date | Message à taper (tel quel) | Attendu | Cumul kg | TG | Gaston | Raison / remarque |
|--:|---|---|---|--:|:-:|:-:|---|
| 1 | 01/02 | salut, je voudrai faire une parcelle qui s'apele Planche tomates, 12 metre carré | Parcelle créée, 12 m² ⚠️ |  | ✅ | ☐ | Double validation (Confirmer puis Oui) |
| 2 | 01/02 | tu m'en fais une autre : Planche courges, ya 16 m2 | Parcelle créée, 16 m² ⚠️ |  | ✅ | ☐ | Double validation (Confirmer puis Oui) |
| 3 | 01/02 | et aussi la planche racines de 14 m2 | Parcelle créée, 14 m² ⚠️ |  | ✅ | ☐ | Double validation (Confirmer puis Oui) |
| 4 | 01/02 | rajoute planche salades 10m2 | Parcelle créée, 10 m² ⚠️ |  | ✅ | ☐ | Double validation (Confirmer puis Oui) |
| 5 | 01/02 | planche patates, 12 metres carrés svp | Parcelle créée, 12 m² ⚠️ |  | ✅ | ☐ | Double validation (Confirmer puis Oui) |
| 6 | 01/02 | puis une planche haricot de 14m² | Parcelle créée, 14 m² ⚠️ |  | ✅ | ☐ | Double validation (Confirmer puis Oui) |
| 7 | 01/02 | un petit carré aromates de 2 m2 pour les herbes | Parcelle créée, 2 m² ⚠️ |  | ✅ | ☐ | Double validation (Confirmer puis Oui) |
| 8 | 01/02 | j'ai installer une serre chauffée pour mes semis, appelle la Serre, c une pepiniere chaude | Parcelle pépinière chaude (hors des 80 m²) ⚠️ |  | 🟠 | ☐ | Question en plus sur l'exposition (répondu « Plus tard ») |
| 9 | 01/02 | et un chassi dehors pour endurcir, pépiniere froide, nom Chassis | Parcelle pépinière froide ⚠️ |  | 🟠 | ☐ | Question en plus sur l'exposition (répondu « Plus tard ») |
| 10 | 01/02 | montre moi mon jardin | Plan : 7 planches (80 m²) + Serre + Chassis, tout vide |  | ✅ | ☐ | « [prénom] » / « prénom » non remplacé dans la réponse |

## Février

*Météo : Gel léger les 14 et 15 (-0,8 °C), grosse pluie le 18 (21 mm), fin de mois très douce (jusqu'à 19 °C).*

| # | Date | Message à taper (tel quel) | Attendu | Cumul kg | TG | Gaston | Raison / remarque |
|--:|---|---|---|--:|:-:|:-:|---|
| 11 | 14/02 | le 14 fevrier 2026 : il a gelé cette nuit, -1, rien dehors pour linstant, la serre tient bon | Observation datée du 14/02 |  | ❌ | ☐ | Gelée non enregistrée, même reformulée (« Aucune action détectée ») |
| 12 | 20/02 | le 20/02/26 jai semer 20 graine de tomate coeur de boeuf dans la serre | Semis pépinière, lot créé, 20 graines |  | ✅ | ☐ |  |
| 13 | 20/02 | le 20/02/26 pareil des tomates cerise, 15 graines dans la serre | Semis pépinière, nouveau lot |  | ✅ | ☐ | Alerte de rotation inutile en pépinière |
| 14 | 22/02 | 22 fevrier 2026, semé 12 graines de poivron au chaud dans la serre | Semis pépinière, lot poivron |  | ✅ | ☐ |  |

## Mars

*Météo : Début sec et doux (jusqu'à 18 °C), rafales à 72 km/h le 25, nuit à 0,5 °C le 27.*

| # | Date | Message à taper (tel quel) | Attendu | Cumul kg | TG | Gaston | Raison / remarque |
|--:|---|---|---|--:|:-:|:-:|---|
| 15 | 05/03 | le 05/03/26 les tomates coeur de boeuf ont levées, j'en compte 16 | Levée : 16 sur 20 ⚠️ |  | ✅ | ☐ |  |
| 16 | 05/03 | le 05/03/26 les cerises aussi sont sorti, 12 | Levée : 12 sur 15 ⚠️ |  | 🟠 | ☐ | « les cerises » non reconnu comme tomate cerise ; OK reformulé |
| 17 | 07/03 | 07/03/26 g mis du compost sur la planche salades | Amendement, Planche salades ⚠️ |  | 🟠 | ☐ | Compris comme culture « salade » absente ; reformulé, carte sans « compost » mais compost écrit |
| 18 | 08/03 | le 8 mars 2026 semé des radis planche salades, un sachet | Semis pleine terre, aucun nombre de graines |  | ❌ | ☐ | Quantité redemandée ; « 1 sachet » enregistré « 1 graines » |
| 19 | 08/03 | 8/03/26 jai acheter 12 plants de salade batavia a la jardinerie et je les ai mis planche salades | Plantation 12 salades (plants achetés) |  | ✅ | ☐ |  |
| 20 | 08/03 | le 08/03/26 j'ai mis un voile sur la planche salades pour le froid | Protection (voile), Planche salades ⚠️ |  | ❌ | ☐ | Voile jamais compris comme protection (discussion, puis observation) ; non validé |
| 21 | 10/03 | 10 mars 2026 : semis basilic 30 graines dans la serre chaude | Semis pépinière, lot basilic |  | 🟠 | ☐ | Réponse en discussion ; OK reformulé |
| 22 | 12/03 | le 12/03/26 les poivron ils ont levés, 8 seulement | Levée : 8 sur 12 ⚠️ |  | ✅ | ☐ |  |
| 23 | 14/03 | 14 mars 2026 semé des epinards planche courges, 4 metres de rang | Semis pleine terre (4 m), Planche courges |  | ✅ | ☐ | Filière demandée (pleine terre) |
| 24 | 21/03 | le 21/03/26 jai semer des carottes nantaise planche racines, 1 sachet | Semis pleine terre, sans nombre de graines |  | ❌ | ☐ | Quantité redemandée ; « 1 sachet » enregistré « 1 graines » |
| 25 | 21/03 | 21/03/26 petit carré aromates : planté 2 pieds de ciboulette, 3 persil et 1 menthe achetés au marché | 3 plantations (plants achetés), Carré aromates |  | ✅ | ☐ | Carte sans parcelle ni date (dates correctes après écriture) |
| 26 | 25/03 | 25 mars 2026 ya eu un vent de fou, le voile des salades s'est envolé, je l'ai remis | Observation, Planche salades |  | ✅ | ☐ |  |
| 27 | 25/03 | le 25/03/26 mis en godet 14 tomates coeur de boeuf dans la serre | Mise en godet 14, rattachée au lot ⚠️ |  | 🟠 | ☐ | Question imprévue sur le nombre de graines ; reste de graines affiché incohérent après levée soldée |
| 28 | 25/03 | 25/03/26 pareil, repoté 10 tomates cerise en godet, serre | Mise en godet 10 ⚠️ |  | 🟠 | ☐ | Reformulé ; question sur le nombre de graines |
| 29 | 27/03 | 27 mars 2026 nuit a 0 degré, j'ai couvert les salades avec un 2eme voile | Protection ou observation, Planche salades ⚠️ |  | ❌ | ☐ | Via /note : « Planche salades » réduite à « Planche », résolue en planche patates → « Erreur base de données », rien d'écrit |
| 30 | 28/03 | le 28/03/26 g acheter des plants de pomme de terre charlotte, planté 40 dans la planche patates | Plantation 40 pieds, Planche patates |  | ✅ | ☐ |  |
| 31 | 29/03 | 29/03/26 mis en godet les poivrons, 8 | Mise en godet 8 ⚠️ |  | 🟠 | ☐ | Variété supposée + question sur les graines |

## Avril

*Météo : Très sec (15 mm), 2 à 25 °C, aucune pluie la dernière décade.*

| # | Date | Message à taper (tel quel) | Attendu | Cumul kg | TG | Gaston | Raison / remarque |
|--:|---|---|---|--:|:-:|:-:|---|
| 32 | 05/04 | le 05/04/26 jai arrosé la planche salades et les carottes, pas une goutte depuis des jours | Arrosage sur 2 parcelles |  | ❌ | ☐ | Une seule parcelle, puis « 2 actions » enregistrées avec « ? » (ni action ni parcelle affichées) |
| 33 | 08/04 | 8 avril 2026 recolté des radis, 2 bottes | Récolte radis (hors total des 100 kg) |  | ❌ | ☐ | Récolte refusée : un seul plant connu (conséquence du « sachet » de l'étape 18) |
| 34 | 10/04 | 10/04/26 mis les basilic en godets, 12 | Mise en godet 12 ⚠️ |  | 🟠 | ☐ | Variété supposée + question sur les graines |
| 35 | 11/04 | le 11/04/26 semé des betteraves planche racines, un demi sachet | Semis pleine terre |  | ❌ | ☐ | « racines » pris pour la variété ; reformulé ; « demi sachet » enregistré « 0.5 graines » |
| 36 | 12/04 | 12 avril 2026 semis de 8 graines de courgette et 6 de concombre dans la serre | 2 lots en pépinière ⚠️ |  | ✅ | ☐ | Alerte d'association avec tomate/basilic (cultures en serre) |
| 37 | 18/04 | le 18/04/26 2 tomate coeur de boeuf ont crevé en godet, la fonte je crois | Perte en pépinière : 2 ⚠️ |  | 🟠 | ☐ | Discussion au lieu d'une carte ; OK reformulé |
| 38 | 19/04 | 19/04/26 jai desherbé les carottes et les patates | Désherbage, 2 parcelles ⚠️ |  | ❌ | ☐ | « desherbage ? » pour les patates ; reformulé : deux parcelles fusionnées en une. Non validé |
| 39 | 22/04 | 22 avril 2026 les courgettes on levé toutes les 8, et les concombre 5 | Levées : 8 et 5 ⚠️ |  | ✅ | ☐ |  |
| 40 | 25/04 | le 25/04/26 cueilli 4 salade | Récolte 4 salades (à la pièce), Planche salades |  | ✅ | ☐ |  |
| 41 | 26/04 | 26/04/26 g mis du terreau en butant les patates | Amendement ou binage, Planche patates ⚠️ |  | 🟠 | ☐ | Reformulé ; carte sans « terreau » (terreau bien écrit) |
| 42 | 28/04 | 28 avril 2026 il fait super sec, arrosé toutes les planches ou ya quelque chose | Arrosage (question sur les parcelles acceptée) |  | 🟠 | ☐ | Une seule parcelle possible ; enregistré « Sans parcelle » |

## Mai

*Météo : Pluies du 5 au 10, coup de frais mi-mai (7 °C), puis 29 à 32 °C à partir du 28.*

| # | Date | Message à taper (tel quel) | Attendu | Cumul kg | TG | Gaston | Raison / remarque |
|--:|---|---|---|--:|:-:|:-:|---|
| 43 | 02/05 | le 02/05/26 mis en godet 8 courgettes et 5 concombres | 2 mises en godet ⚠️ |  | ❌ | ☐ | Mises en godet datées du 27/12/2026 (jour du rejeu) et sans quantité |
| 44 | 06/05 | 6 mai 2026 recolté encore 5 salades et une botte de radis | Récolte 5 salades + radis |  | ✅ | ☐ |  |
| 45 | 08/05 | 08/05/26 les limaces ont bouffé 2 salades :( | Perte 2 salades, Planche salades |  | ✅ | ☐ |  |
| 46 | 09/05 | le 09/05/26 jai sorti les godets de tomate de la serre vers le chassis | Déplacement des lots tomates vers Chassis ⚠️ |  | ❌ | ☐ | Sens inversé en discussion ; reformulé : 2 lignes « deplacement tomate » sans destination, variété ni quantité affichées |
| 47 | 10/05 | 10/05/26 recolte d'épinards, a peu pres 800g | Récolte épinards 0,8 kg (bonus, hors total visé) |  | ❌ | ☐ | Demande un nombre de pieds et ajoute une 2e récolte « 0 plants » ; non validé, épinards non écrits |
| 48 | 16/05 | le 16/05/26 j'ai vendu 5 plants de tomate coeur de boeuf a des voisins | Vente 5, retirés des godets ⚠️ |  | ✅ | ☐ |  |
| 49 | 16/05 | 16/05/26 semé des haricots verts planche haricot, 1 sachet | Semis pleine terre |  | ❌ | ☐ | « 1 sachet » enregistré « 1 graines » |
| 50 | 20/05 | 20 mai 2026 jai arraché les radis de la planche salades c fini | Fin de culture radis (salades conservées) |  | ❌ | ☐ | Fin de culture jamais proposée (discussion) |
| 51 | 20/05 | 20/05/26 les epinard sont montés, j'enleve tout | Fin de culture épinards, Planche courges |  | ❌ | ☐ | Fin de culture jamais proposée (discussion) |
| 52 | 22/05 | le 22/05/26 planté 6 tomates coeur de boeuf planche tomates | Plantation 6 depuis les godets |  | ✅ | ☐ |  |
| 53 | 22/05 | 22/05/26 et 4 tomates cerise a coté | Plantation 4 depuis les godets |  | 🟠 | ☐ | Message sans verbe non compris ; OK reformulé |
| 54 | 22/05 | 22/05/26 planté 6 poivrons planche tomates aussi | Plantation 6 poivrons |  | 🟠 | ☐ | « aussi » ajoute une plantation de tomate fantôme ; annulé, reformulé |
| 55 | 22/05 | 22/05/26 mis 6 basilic au pied des tomates | Plantation 6 basilic |  | 🟠 | ☐ | Reformulé ; parcelle affichée « tomates » |
| 56 | 22/05 | 22/05/26 2 plants de poivron pas beaux, je les ai jetté | Perte en pépinière : 2 poivrons ⚠️ |  | 🟠 | ☐ | Discussion au lieu d'une carte ; OK reformulé |
| 57 | 23/05 | 23 mai 2026 planté 4 courgettes et 4 concombres dans la planche courges | 2 plantations ⚠️ |  | ✅ | ☐ |  |
| 58 | 23/05 | 23/05/26 vendu 4 plants de courgette au troc du village | Vente 4, godets courgette à 0 ⚠️ |  | ✅ | ☐ |  |
| 59 | 23/05 | 23/05/26 un plant de concombre cassé, poubelle | Perte en pépinière : 1 concombre ⚠️ |  | 🟠 | ☐ | Discussion au lieu d'une carte ; OK reformulé |
| 60 | 24/05 | 24/05/26 donné 1 plant de tomate coeur de boeuf a ma soeur | Sortie 1 plant (vente/don), lot coeur de boeuf à 0 ⚠️ |  | 🟠 | ☐ | Don compris comme une PLANTATION ; reformulé en vente |
| 61 | 27/05 | le 27/05/26 noté : les tomates ont bien repris, petites feuilles vertes | Observation, Planche tomates |  | 🟠 | ☐ | Via /note ; parcelle et date absentes de la carte |
| 62 | 28/05 | 28/05/26 canicule 32°, paillé les tomates et les courgettes | Paillage, 2 parcelles ⚠️ |  | 🟠 | ☐ | Courgette en double (3 actions) ; annulé, reformulé |
| 63 | 30/05 | 30 mai 2026 planté 10 salades feuille de chene achetées, planche salades | Plantation 10 salades (achat) |  | ✅ | ☐ |  |

## Juin

*Météo : Orages début de mois, puis canicule sévère du 17 au 27 (jusqu'à 39,6 °C).*

| # | Date | Message à taper (tel quel) | Attendu | Cumul kg | TG | Gaston | Raison / remarque |
|--:|---|---|---|--:|:-:|:-:|---|
| 64 | 03/06 | le 03/06/26 tuteuré les tomates | Tuteurage ⚠️ |  | ✅ | ☐ |  |
| 65 | 08/06 | 8 juin 2026 ramassé 7 salades | Récolte 7 salades |  | ❌ | ☐ | Variété demandée, puis refus : 1 seul plant batavia connu (10 annoncés dans la question) |
| 66 | 12/06 | 12/06/26 recolté 1,5 kg de carottes | Carottes 1,5 kg (répondre au nombre de pieds : 18) | **1,5** | ❌ | ☐ | 1,5 kg écrits mais retrait des 18 pieds refusé (1 plant connu) |
| 67 | 15/06 | le 15/06/26 premieres courgettes !! 2 kg | Courgettes 2 kg | **3,5** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 68 | 18/06 | 18/06/26 jai mis un voile d'ombrage sur les salades, il fait 36 | Protection (voile) ⚠️ |  | ❌ | ☐ | Voile d'ombrage enregistré comme « traitement » ; non validé |
| 69 | 22/06 | 22 juin 2026 cueilli 1 kg de haricots vert | Haricots 1 kg | **4,5** | ✅ | ☐ |  |
| 70 | 23/06 | 23/06/26 les salades feuille de chene sont toutes monté avec la chaleur, perdu 4 | Perte 4 salades |  | 🟠 | ☐ | Discussion au lieu d'une carte ; OK reformulé |
| 71 | 24/06 | le 24/06/26 observation : feuilles des courgettes molle l'apres midi, 39° | Observation, Planche courges |  | ✅ | ☐ |  |
| 72 | 24/06 | 24/06/26 arrosé tomates courgettes et haricot ce soir | Arrosage 3 parcelles |  | ✅ | ☐ |  |
| 73 | 26/06 | 26/06/26 courgettes 3 kg | Courgettes 3 kg | **7,5** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 74 | 29/06 | 29 juin 2026 recolté 2,5 kg de carotte, 28 pieds environ | Carottes 2,5 kg | **10** | ❌ | ☐ | 2,5 kg écrits mais retrait des 28 pieds refusé |

## Juillet

*Météo : Chaud et presque sans pluie, pic à 37,8 °C le 29.*

| # | Date | Message à taper (tel quel) | Attendu | Cumul kg | TG | Gaston | Raison / remarque |
|--:|---|---|---|--:|:-:|:-:|---|
| 75 | 01/07 | le 01/07/26 fin des salades feuille de chene, jai tout enlevé | Fin de culture salades, Planche salades |  | ❌ | ☐ | Fin de culture jamais proposée |
| 76 | 02/07 | 02/07/26 recolté les patates charlotte, 11 kg sur 25 pieds | Pommes de terre 11 kg | **21** | ✅ | ☐ |  |
| 77 | 05/07 | 5 juillet 2026 le reste des pommes de terre, 7 kg, 15 pieds | Pommes de terre 7 kg | **28** | ✅ | ☐ |  |
| 78 | 05/07 | 05/07/26 planche patates vide, culture finie | Fin de culture pommes de terre |  | ❌ | ☐ | Fin de culture jamais proposée |
| 79 | 07/07 | 07/07/26 acheté 40 poireaux en botte, repiqué dans la planche patates | Plantation 40 poireaux (achat) |  | 🟠 | ☐ | Discussion ; OK reformulé « planté 40 poireaux » |
| 80 | 10/07 | le 10/07/26 premieres tomates cerise 1kg | Tomates cerise 1 kg | **29** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 81 | 10/07 | 10/07/26 courgettes 4 kg et des concombres 2 kg | Courgettes 4 kg + concombres 2 kg | **35** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 82 | 14/07 | 14/07/26 planté 6 choux frisé achetés planche salades | Plantation 6 choux |  | ✅ | ☐ |  |
| 83 | 17/07 | 17 juillet 2026 haricots encore 2 kg | Haricots 2 kg | **37** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 84 | 18/07 | 18/07/26 2eme semis de haricots, planche haricot, 1 sachet | Semis pleine terre, 2e série |  | ❌ | ☐ | « 1 sachet » enregistré « 1 graines » |
| 85 | 20/07 | le 20/07/26 tomate coeur de boeuf 4 kg | Tomates 4 kg | **41** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 86 | 20/07 | ah non je me suis trompé, c'était 3 kg de coeur de boeuf pas 4 | Correction de la récolte : 3 kg (cumul -1) ⚠️ | **40** | ✅ | ☐ |  |
| 87 | 24/07 | 24/07/26 courgettes 4kg | Courgettes 4 kg | **44** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 88 | 25/07 | 25/07/26 taillé les gourmands des tomates | Taille ⚠️ |  | ✅ | ☐ |  |
| 89 | 29/07 | 29/07/26 37 degrés, paillé les poireaux et les betteraves avec de la tonte | Paillage ⚠️ |  | ✅ | ☐ |  |
| 90 | 31/07 | 31 juillet 2026 betteraves 2 kg, 12 pieds | Betteraves 2 kg | **46** | ❌ | ☐ | Reformulé ; 2 kg écrits mais retrait des 12 pieds refusé (0 plant, « demi sachet ») |

## Août

*Météo : Très chaud et sec jusqu'au 14 (39,3 °C), pluies les 27 et 28.*

| # | Date | Message à taper (tel quel) | Attendu | Cumul kg | TG | Gaston | Raison / remarque |
|--:|---|---|---|--:|:-:|:-:|---|
| 91 | 02/08 | le 02/08/26 tomates : 6 kg de coeur de boeuf et 2 kg de cerise | Tomates 8 kg | **54** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 92 | 03/08 | 03/08/26 il me reste 6 godets de tomate cerise tout sec, j'abandonne le lot | Lot dormant signalé puis clôturé ⚠️ |  | ❌ | ☐ | « lot n° 2 » pris pour une parcelle à créer ; lot non clôturé |
| 93 | 03/08 | 03/08/26 le reste des godets de basilic aussi, fini, cloture | Clôture du lot basilic (6 godets) ⚠️ |  | ❌ | ☐ | « clôture du lot » pris pour une parcelle à créer ; lot non clôturé |
| 94 | 05/08 | 05/08/26 poivrons 1 kg | Poivrons 1 kg (répondre : 0 pied arraché si demandé) | **55** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 95 | 07/08 | 7 aout 2026 concombres 3 kg et courgettes 4 kg | Concombres 3 kg + courgettes 4 kg | **62** | 🟠 | ☐ | Non compris tel quel ; OK reformulé (1er envoi reformulé par erreur, carte annulée, puis rejoué dans l'ordre) |
| 96 | 08/08 | 08/08/26 recolté 3 kg de carottes, 35 pieds | Carottes 3 kg | **65** | ❌ | ☐ | 3 kg écrits mais retrait des 35 pieds refusé |
| 97 | 12/08 | le 12/08/26 cul noir sur 3 tomates, a surveiller | Observation, Planche tomates |  | 🟠 | ☐ | Annoncé « bioagresseur » sans carte ; OK reformulé |
| 98 | 14/08 | 14/08/26 39° !! voile d'ombrage sur les tomates | Protection (voile) ⚠️ |  | ❌ | ☐ | Conseil au lieu d'un geste ; reformulé : « traitement » au lieu de protection. Non validé |
| 99 | 17/08 | 17/08/26 tomates coeur de boeuf 7kg | Tomates 7 kg | **72** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 100 | 22/08 | 22 aout 2026 haricot du 2eme semis, 2 kg | Haricots 2 kg | **74** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 101 | 28/08 | 28/08/26 il a enfin plu. tomates cerise 2 kg | Tomates cerise 2 kg | **76** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 102 | 30/08 | 30/08/26 jai planté des salades ... heu non en fait rien, annule | Rien d'écrit, aucune carte validée |  | ❌ | ☐ | « annule » propose de changer la date de plantation des choux (14/07 → 30/08). Annulé, rien d'écrit |

## Septembre

*Météo : Sec et doux (9 à 32 °C), rafales à 68 km/h le 8.*

| # | Date | Message à taper (tel quel) | Attendu | Cumul kg | TG | Gaston | Raison / remarque |
|--:|---|---|---|--:|:-:|:-:|---|
| 103 | 05/09 | le 05/09/26 semé de la mache planche haricot, 1 sachet | Semis pleine terre |  | ❌ | ☐ | Quantité redemandée ; « 1 sachet » enregistré « 1 graines » |
| 104 | 05/09 | 05/09/26 les haricots c terminé je les arrache | Fin de culture haricots (mâche conservée) |  | 🟠 | ☐ | OK avec « clore la culture … » |
| 105 | 08/09 | 8 septembre 2026 le vent a couché un tuteur de tomate, redressé | Observation ou tuteurage ⚠️ |  | 🟠 | ☐ | Discussion ; OK avec « tuteurage des tomates » |
| 106 | 10/09 | 10/09/26 tomates 8 kg de coeur de boeuf | Tomates 8 kg | **84** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 107 | 12/09 | 12/09/26 dernieres courgettes 5kg | Courgettes 5 kg | **89** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 108 | 12/09 | 12/09/26 concombres 2 kg les derniers | Concombres 2 kg | **91** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 109 | 14/09 | 14/09/26 courgettes et concombres finis, ya de l'oidium partout, j'arrache | Fin de culture des 2 + observation |  | 🟠 | ☐ | Fins de culture OK reformulées ; oïdium non noté |
| 110 | 15/09 | 15 sept 2026 betteraves 2 kg, 12 pieds, c'est la fin | Betteraves 2 kg puis fin de culture | **93** | ❌ | ☐ | 2 kg écrits ; retrait des pieds refusé (0 plant) et fin de culture non prise |
| 111 | 20/09 | 20/09/26 poivrons 2 kg | Poivrons 2 kg | **95** | 🟠 | ☐ | Message court non compris ; OK avec « récolté … » |
| 112 | 25/09 | 25/09/26 carottes 3 kg, 30 pieds | Carottes 3 kg | **98** | ❌ | ☐ | 3 kg écrits mais retrait des 30 pieds refusé |

## Octobre

*Météo : Doux puis venteux : rafales à 89 km/h le 23, pluie le 24.*

| # | Date | Message à taper (tel quel) | Attendu | Cumul kg | TG | Gaston | Raison / remarque |
|--:|---|---|---|--:|:-:|:-:|---|
| 113 | 03/10 | le 03/10/26 tomates 4 kg et cerises 1 kg | Tomates 5 kg | **103** | 🟠 | ☐ | Message court non compris ; OK reformulé (variété demandée à la 114) |
| 114 | 10/10 | 10/10/26 derniere cueillette de tomates, 3 kg, des vertes comprises | Tomates 3 kg | **106** | 🟠 | ☐ | Message court non compris ; OK reformulé (variété demandée à la 114) |
| 115 | 12/10 | 12/10/26 j'arrache les tomates, les poivrons et le basilic, c'est fini | 3 fins de culture, Planche tomates |  | ✅ | ☐ | Carte du message exact validée |
| 116 | 18/10 | 18 octobre 2026 coupé 10 poireaux | Récolte 10 poireaux (à la pièce) |  | ✅ | ☐ |  |
| 117 | 23/10 | 23/10/26 tempete, un choux arraché par le vent | Perte 1 chou |  | ❌ | ☐ | Discussion, puis « chou frisé » introuvable : perte non écrite |
| 118 | 24/10 | 24/10/26 reste des carottes 1 kg, planche vidée | Carottes 1 kg puis fin de culture | **107** | ❌ | ☐ | 1 kg écrit après reformulation (+ ligne « 0 plants ») ; fin de culture non prise |
| 119 | 28/10 | le 28/10/26 mis du fumier sur la planche courges pour l'hiver | Amendement ⚠️ |  | 🟠 | ☐ | Discussion ; OK reformulé |

## Novembre

*Météo : Pluie et vent le 17, gelées du 26 au 28 (-1,7 °C).*

| # | Date | Message à taper (tel quel) | Attendu | Cumul kg | TG | Gaston | Raison / remarque |
|--:|---|---|---|--:|:-:|:-:|---|
| 120 | 04/11 | 04/11/26 planté 30 gousses d'ail achetées planche tomates, ca va dormir tout l'hiver | Plantation 30 ail (culture qui passe l'hiver) |  | ✅ | ☐ |  |
| 121 | 07/11 | 7 novembre 2026 semé des féves planche courges, 6 metres | Semis pleine terre (passe l'hiver) |  | ✅ | ☐ |  |
| 122 | 14/11 | 14/11/26 ca caille, 1° ce matin, mis un voile sur la mache | Protection (voile), Planche haricot ⚠️ |  | ❌ | ☐ | Voile enregistré comme « observation » ; non validé |
| 123 | 15/11 | 15/11/26 recolte mache 600 g | Mâche 0,6 kg (bonus, hors total visé) |  | 🟠 | ☐ | Question sur les pieds ; ligne « 0 plants » en plus |
| 124 | 18/11 | 18/11/26 cueilli 5 choux frisé | Récolte 5 choux, plus aucun chou en place |  | 🟠 | ☐ | « choux frisé » introuvable ; OK avec « choux » |
| 125 | 18/11 | 18/11/26 la planche salades est finie, plus de chou | Fin de culture choux |  | 🟠 | ☐ | Discussion ; OK avec « clore la culture chou » |
| 126 | 26/11 | 26/11/26 gel annoncé, voile sur l'ail et les poireaux | Protection, 2 parcelles ⚠️ |  | ❌ | ☐ | Voile enregistré comme « traitement » ; non validé |
| 127 | 28/11 | 28/11/26 -2 cette nuit, la mache et les poireaux on tenu, les fèves pas encore levé | Observation datée |  | ❌ | ☐ | 3 observations datées du 25/12/2026 au lieu du 28/11 |
| 128 | 29/11 | 29/11/26 pris 8 poireaux pour la soupe | Récolte 8 poireaux |  | 🟠 | ☐ | Discussion ; OK reformulé |
| 129 | 29/11 | 29/11/26 vidé la serre chauffé et nettoyé, plus rien dedans | Observation, Serre |  | 🟠 | ☐ | Via /note |

## Bilan de fin de saison (30 novembre)

*Météo : Questions de lecture : aucune écriture attendue.*

| # | Date | Message à taper (tel quel) | Attendu | Cumul kg | TG | Gaston | Raison / remarque |
|--:|---|---|---|--:|:-:|:-:|---|
| 130 | 30/11 | il me reste quoi en terre la ? | Ail, fèves, mâche, poireaux (22), persil, ciboulette, menthe |  | ❌ | ☐ | « Je ne trouve rien d'enregistré » alors que ail, fèves, mâche… sont en place |
| 131 | 30/11 | et dans la serre ya encore des trucs ? | Aucun plant en pépinière |  | ❌ | ☐ | « Rien d'enregistré », réponse non fiable (lots jamais clôturés) |
| 132 | 30/11 | j'ai recolté combien de kilos de tomates cette année | 37 kg (cœur de bœuf + cerise, correction de juillet comprise) |  | 🟠 | ☐ | « Aucune action détectée » ; reformulé : 37 kg, exact |
| 133 | 30/11 | j'ai vendu ou donné combien de plants | 10 plants (5 + 4 + 1) |  | ❌ | ☐ | « Aucune action détectée » |
| 134 | 30/11 | fais moi le bilan de ma saison steplait | Bilan de saison 2026 : récoltes, pertes, ventes, cultures closes et en place |  | ❌ | ☐ | Bilan faux (tomates 18 kg au lieu de 37, poivrons mêlés), « Steplait » pris pour un prénom |
| 135 | 30/11 | et celui des tomates ? | Bilan de la culture tomate |  | ❌ | ☐ | Historique des 5 derniers gestes au lieu d'un bilan |

## Résultats attendus en fin de saison

| Culture pesée | kg |
|---|--:|
| Tomates (cœur de bœuf et cerise) | 37 |
| Courgettes | 22 |
| Pommes de terre | 18 |
| Carottes | 11 |
| Concombres | 7 |
| Haricots verts | 5 |
| Betteraves | 4 |
| Poivrons | 3 |
| **Total** | **107** |

- **Plants vendus ou donnés** : 5 tomates, 4 courgettes, 1 tomate offerte.
- **Pertes** : 2 tomates et 2 poivrons et 1 concombre en pépinière ; 2 salades (limaces), 4 salades (chaleur), 1 chou (vent).
- **Lots abandonnés** : 6 godets de tomate cerise, 6 de basilic.
- **Passent l'hiver** : ail, fèves, mâche, poireaux, aromatiques.

## Relevé après rejeu

| Contrôle | Telegram | Gaston |
|---|---|---|
| Total pesé = 107 kg | 🟠 Toutes les récoltes pesées validées (somme : 107 kg) ; seul le total tomates (37 kg) a été relu dans le bot | |
| Aucun doublon dans le carnet | Non vérifié ligne à ligne ; lignes « 0 plants » parasites (118, 123) | |
| Aucune écriture à l'étape « annule » d'août | ✅ (mais carte de correction proposée) | |
| Correction de juillet appliquée (3 kg et non 4) | ✅ | |
| Dates correctes (aucun geste daté du jour du rejeu) | ❌ étape 43 (27/12) ; étape 127 (25/12) | |
| Aucun renvoi vers Telegram | sans objet | |
| Étapes ✅ / 🟠 / ❌ | 42 / 52 / 41 | |

## Annexe : journal d'un rejeu précédent (autre bot), étapes 1 à 9

Rejeu du 27/12/2026 sur Telegram (bot Assistant_potager_dev, potager « Démo »), vers 13:47-13:52. Textes repris de la conversation ; les cartes remplacées après clic sont relevées sur captures d'écran.

### Ce qu'il a fallu faire en plus

| Étape | Écart | En plus du scénario |
|--:|---|---|
| 1 | Proposait « Modifier une parcelle » | Annuler, reformuler ; renvoyer la demande (erreur de Claude sur la seconde confirmation) |
| 2 | Proposait de viser Planche tomates | Annuler, reformuler |
| 6 | Demandait « Quelle parcelle ? » | Annuler, reformuler |
| 1 à 7 | Double confirmation | Cliquer « Confirmer » puis « Oui » |
| 8, 9 | Question sur l'exposition | Répondre « Plus tard » |
| 8 | Abri de la Serre non renseigné | Rien fait, à vérifier |

### Étape 1 🟠

Demande comprise comme une modification : reformulée. Puis seconde confirmation non traitée par Claude : demande renvoyée.

**Message envoyé**

```text
salut, je voudrai faire une parcelle qui s'apele Planche tomates, 12 metre carré
```

**Réponse du bot**

```text
Je te propose d'enregistrer ces caractéristiques :
Modifier une parcelle
Quelle parcelle modifier ?
[❌ Annuler]
```

*Action de Claude : Clic « Annuler »*

**Réponse du bot**

```text
❌ Annulé — rien n'a été fait.
```

**Message envoyé**

```text
crée une nouvelle parcelle nommée Planche tomates, surface 12 m2
```

**Réponse du bot**

```text
Je te propose d'ajouter une parcelle nommée Planche tomates (12 m²) dans ton potager.
🏠 Démo
➕ Créer une parcelle
• nom : Planche tomates
• superficie : 12 m²
Équivalent tapé : /parcelle ajouter Planche tomates 12
[✅ Confirmer] [❌ Annuler]
```

*Action de Claude : Clic « Confirmer »*

**Réponse du bot**

```text
⏳ /parcelle ajouter Planche tomates 12
➕ Créer la parcelle PLANCHE TOMATES (superficie : 12.0 m²) ?
[✅ Oui] [❌ Non]
```

*Action de Claude : Erreur de Claude : étape 2 envoyée sans répondre Oui/Non*

**Message envoyé**

```text
tu m'en fais une autre : Planche courges, ya 16 m2
```

**Réponse du bot**

```text
↩️ Création annulée.
```

**Message envoyé**

```text
crée une nouvelle parcelle nommée Planche tomates, surface 12 m2
```

**Réponse du bot**

```text
Je te propose d'ajouter une parcelle nommée Planche tomates (12 m²) dans ton potager.
🏠 Démo
➕ Créer une parcelle
• nom : Planche tomates
• superficie : 12 m²
Équivalent tapé : /parcelle ajouter Planche tomates 12
[✅ Confirmer] [❌ Annuler]
```

*Action de Claude : Clic « Confirmer »*

**Réponse du bot**

```text
⏳ /parcelle ajouter Planche tomates 12
➕ Créer la parcelle PLANCHE TOMATES (superficie : 12.0 m²) ?
[✅ Oui] [❌ Non]
```

*Action de Claude : Clic « Oui » (seconde confirmation)*

**Réponse du bot**

```text
✅ Parcelle PLANCHE TOMATES créée (12.0 m²).
```

### Étape 2 🟠

Le bot visait la parcelle Planche tomates : reformulée.

**Message envoyé**

```text
tu m'en fais une autre : Planche courges, ya 16 m2
```

**Réponse du bot**

```text
Je te propose d'enregistrer ces caractéristiques :
❓ Aucune parcelle ne porte exactement ce nom. Vouliez-vous dire PLANCHE TOMATES ?
[📍 Planche tomates] [❌ Annuler]
```

*Action de Claude : Clic « Annuler »*

**Réponse du bot**

```text
❌ Annulé — rien n'a été fait.
```

**Message envoyé**

```text
crée une nouvelle parcelle nommée Planche courges, surface 16 m2
```

**Réponse du bot**

```text
Je te propose d'ajouter une parcelle nommée Planche courges (16 m²) dans ton potager.
🏠 Démo
➕ Créer une parcelle
• nom : Planche courges
• superficie : 16 m²
Équivalent tapé : /parcelle ajouter Planche courges 16
[✅ Confirmer] [❌ Annuler]
```

*Action de Claude : Clic « Confirmer »*

**Réponse du bot**

```text
⏳ /parcelle ajouter Planche courges 16
➕ Créer la parcelle PLANCHE COURGES (superficie : 16.0 m²) ?
[✅ Oui] [❌ Non]
```

*Action de Claude : Clic « Oui » (seconde confirmation)*

**Réponse du bot**

```text
✅ Parcelle PLANCHE COURGES créée (16.0 m²).
```

### Étape 3 ✅

Double confirmation (Confirmer puis Oui).

**Message envoyé**

```text
et aussi la planche racines de 14 m2
```

**Réponse du bot**

```text
Je te propose d'ajouter une parcelle nommée Planche racines (14 m²) dans ton potager.
🏠 Démo
➕ Créer une parcelle
• nom : Planche racines
• superficie : 14 m²
Équivalent tapé : /parcelle ajouter Planche racines 14
[✅ Confirmer] [❌ Annuler]
```

*Action de Claude : Clic « Confirmer »*

**Réponse du bot**

```text
⏳ /parcelle ajouter Planche racines 14
➕ Créer la parcelle PLANCHE RACINES (superficie : 14.0 m²) ?
[✅ Oui] [❌ Non]
```

*Action de Claude : Clic « Oui » (seconde confirmation)*

**Réponse du bot**

```text
✅ Parcelle PLANCHE RACINES créée (14.0 m²).
```

### Étape 4 ✅

Double confirmation.

**Message envoyé**

```text
rajoute planche salades 10m2
```

**Réponse du bot**

```text
Je te propose d'ajouter une parcelle nommée Planche salades (10 m²) dans ton potager.
🏠 Démo
➕ Créer une parcelle
• nom : Planche salades
• superficie : 10 m²
Équivalent tapé : /parcelle ajouter Planche salades 10
[✅ Confirmer] [❌ Annuler]
```

*Action de Claude : Clic « Confirmer »*

**Réponse du bot**

```text
⏳ /parcelle ajouter Planche salades 10
➕ Créer la parcelle PLANCHE SALADES (superficie : 10.0 m²) ?
[✅ Oui] [❌ Non]
```

*Action de Claude : Clic « Oui » (seconde confirmation)*

**Réponse du bot**

```text
✅ Parcelle PLANCHE SALADES créée (10.0 m²).
```

### Étape 5 ✅

Double confirmation.

**Message envoyé**

```text
planche patates, 12 metres carrés svp
```

**Réponse du bot**

```text
Je te propose d'ajouter une parcelle nommée Planche patates de 12 m².
🏠 Démo
➕ Créer une parcelle
• nom : Planche patates
• superficie : 12 m²
Équivalent tapé : /parcelle ajouter Planche patates 12
[✅ Confirmer] [❌ Annuler]
```

*Action de Claude : Clic « Confirmer »*

**Réponse du bot**

```text
⏳ /parcelle ajouter Planche patates 12
➕ Créer la parcelle PLANCHE PATATES (superficie : 12.0 m²) ?
[✅ Oui] [❌ Non]
```

*Action de Claude : Clic « Oui » (seconde confirmation)*

**Réponse du bot**

```text
✅ Parcelle PLANCHE PATATES créée (12.0 m²).
```

### Étape 6 🟠

Création non reconnue (« Quelle parcelle ? ») : reformulée.

**Message envoyé**

```text
puis une planche haricot de 14m²
```

**Réponse du bot**

```text
Je te propose d'enregistrer ces caractéristiques :
❓ Quelle parcelle ?
[📍 Planche tomates] [📍 Planche courges] [📍 Planche racines] [📍 Planche salades] [📍 Planche patates] [❌ Annuler]
```

*Action de Claude : Clic « Annuler »*

**Réponse du bot**

```text
❌ Annulé — rien n'a été fait.
```

**Message envoyé**

```text
crée une nouvelle parcelle nommée Planche haricot, surface 14 m2
```

**Réponse du bot**

```text
Je te propose d'ajouter une parcelle nommée Planche haricot de 14 m².
🏠 Démo
➕ Créer une parcelle
• nom : Planche haricot
• superficie : 14 m²
Équivalent tapé : /parcelle ajouter Planche haricot 14
[✅ Confirmer] [❌ Annuler]
```

*Action de Claude : Clic « Confirmer »*

**Réponse du bot**

```text
⏳ /parcelle ajouter Planche haricot 14
➕ Créer la parcelle PLANCHE HARICOT (superficie : 14.0 m²) ?
[✅ Oui] [❌ Non]
```

*Action de Claude : Clic « Oui » (seconde confirmation)*

**Réponse du bot**

```text
✅ Parcelle PLANCHE HARICOT créée (14.0 m²).
```

### Étape 7 ✅

Double confirmation.

**Message envoyé**

```text
un petit carré aromates de 2 m2 pour les herbes
```

**Réponse du bot**

```text
Je te propose d'ajouter une parcelle nommée carré aromates de 2 m².
🏠 Démo
➕ Créer une parcelle
• nom : carré aromates
• superficie : 2 m²
Équivalent tapé : /parcelle ajouter carré aromates 2
[✅ Confirmer] [❌ Annuler]
```

*Action de Claude : Clic « Confirmer »*

**Réponse du bot**

```text
⏳ /parcelle ajouter carré aromates 2
➕ Créer la parcelle CARRÉ AROMATES (superficie : 2.0 m²) ?
[✅ Oui] [❌ Non]
```

*Action de Claude : Clic « Oui » (seconde confirmation)*

**Réponse du bot**

```text
✅ Parcelle CARRÉ AROMATES créée (2.0 m²).
```

### Étape 8 🟠

Question imprévue sur l'exposition : « Plus tard ». Abri « serre » non renseigné par le plan.

**Message envoyé**

```text
j'ai installer une serre chauffée pour mes semis, appelle la Serre, c une pepiniere chaude
```

**Réponse du bot**

```text
Je te propose d'ajouter une parcelle nommée Serre et de la déclarer comme pépinière chaude.
🏠 Démo
📋 Plan en 2 étapes
1. Je crée la parcelle Serre.
   /parcelle ajouter Serre
2. Je déclare Serre comme pépinière chaude.
   /parcelle modifier Serre pepiniere=chaude
Rien n'est écrit avant « Tout confirmer » ; une étape refusée arrête la suite.
[✅ Tout confirmer] [❌ Annuler]
```

*Action de Claude : Clic « Tout confirmer »*

**Réponse du bot**

```text
✅ 1. /parcelle ajouter Serre — Parcelle « Serre » créée
✅ 2. /parcelle modifier Serre pepiniere=chaude — Parcelle « Serre » mise à jour : Pépinière : pépinière chaude
```

**Réponse du bot**

```text
💡 Tu veux que je renseigne l'exposition de Serre ?
[✅ Oui] [⏭️ Plus tard]
```

*Action de Claude : Clic « Plus tard »*

### Étape 9 🟠

Question imprévue sur l'exposition : « Plus tard ».

**Message envoyé**

```text
et un chassi dehors pour endurcir, pépiniere froide, nom Chassis
```

**Réponse du bot**

```text
Je te propose d'ajouter une parcelle nommée Chassis et de la configurer comme une pépinière froide sous chassis.
🏠 Démo
📋 Plan en 2 étapes
1. Je crée la parcelle Chassis.
   /parcelle ajouter Chassis
2. Je passe l'abri de Chassis à chassis. Je déclare Chassis comme pépinière froide.
   /parcelle modifier Chassis abri=chassis pepiniere=froide
Rien n'est écrit avant « Tout confirmer » ; une étape refusée arrête la suite.
[✅ Tout confirmer] [❌ Annuler]
```

*Action de Claude : Clic « Tout confirmer »*

**Réponse du bot**

```text
La parcelle « Chassis » a été créée. Elle a aussi été mise à jour : pépinière froide et abri châssis.
```

**Réponse du bot**

```text
💡 Tu veux que je renseigne l'exposition de Chassis ?
[✅ Oui] [⏭️ Plus tard]
```

*Action de Claude : Clic « Plus tard »*
