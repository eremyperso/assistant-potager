# Sauvegarde des dialogues — rejeu d'une saison de potager sur Pousse+ (La Main Verte)

| | |
|---|---|
| **Date du rejeu** | 27/12/2026 (environ 17 h 30 à 18 h 30, heure de Paris) |
| **Application testée** | La Main Verte (Québec), web app Expo/React Native |
| **URL** | https://app.lamainverte.ca (écran Plan : https://app.lamainverte.ca/GardenMap/) |
| **Compagnon** | « Pousse », assistant LLM avec outils, offre d'essai **Pousse+** (« encore 9 jours » à l'écran) |
| **Potager de test** | « Démo Pousse », créé pour l'occasion, année 2026, vide au départ. Le potager réel « Mon potager » n'a pas été touché. |
| **Scénario joué** | SCENARIO_SAISON_2026_TELEGRAM_GASTON.md : 135 étapes (février à novembre 2026), messages recopiés tels quels, fautes et dates comprises |
| **Pilotage** | Claude dans Chrome (panneau latéral), un message par étape, confirmation de la carte « Oui » quand la proposition correspond à l'attendu |
| **But** | Comparer le comportement de Pousse+ avec celui de l'application Assistant Potager (Gaston), jouée sur Telegram et PWA |

## Lecture du document

- **Toi** = message envoyé à Pousse (texte exact). **Pousse** = réponse. ✔️ = bandeau d'état de l'application.
- Les numéros d'étape renvoient au scénario. Les reformulations, essais perdus et messages humains sont signalés.
- L'historique a été extrait de l'interface du chat (liste virtualisée) puis nettoyé : les phrases standard répétitives des cartes de notes sont résumées (voir convention en section 2). Les titres et textes proposés des notes sont reproduits en entier.
- Résultat global : **10 étapes ✅, 125 🟠, 0 ❌**. Pousse n'enregistre que des notes de journal datées (plus la création de parcelles sur le plan) ; il n'a ni lots, ni levées, ni godets, ni plantations sur le plan, ni stocks, ni clôtures. En revanche, il relit les notes et reconstitue correctement les totaux à la demande (bilan ~108 kg, 37 kg de tomates, 10 plants vendus ou donnés).
- Point d'attention : un membre de l'équipe La Main Verte (« Alexandre ») a écrit deux messages dans le fil pendant le test. L'équipe lit donc ces conversations.

## Captures de l'application

![Chat Pousse : création de la première parcelle](images/01-chat-creation-parcelle.jpg)
*Étape 1 : Pousse demande longueur × largeur au lieu d'accepter les 12 m².*

![Chat Pousse : note de journal du 14 février](images/02-chat-note-journal-gel.jpg)
*Étape 11 : proposition de note, clic sur Oui, bandeau « Note enregistrée ».*

![Chat Pousse : bilan de saison](images/03-chat-bilan-saison.jpg)
*Étape 134 : bilan de saison reconstitué à partir des notes (environ 108 kg).*

![Chat Pousse : bilan des tomates](images/04-chat-bilan-tomates.jpg)
*Étape 135 : détail des tomates par variété et par mois.*

![Plan 2D du potager « Démo Pousse »](images/05-plan-2d-9-zones.jpg)
*Plan 2D en fin de rejeu : les 9 zones sont de simples rectangles, sans nom, sans culture ni plant.*

---

## 1. Mise en place du plan (étapes 1 à 10, scénario du 01/02)

**Toi — étape 1 (01/02) :** salut, je voudrai faire une parcelle qui s'apele Planche tomates, 12 metre carré
**Pousse :** Salut! Quelles dimensions veux-tu pour ta « Planche tomates » de 12 m²? Par exemple, je peux ajouter un rectangle de 2 m × 6 m ou de 3 m × 4 m à ton plan.
**Toi (reformulation unique) :** crée une nouvelle parcelle nommée Planche tomates, surface 12 m2
**Pousse :** Pour créer « Planche tomates » sur ton plan, il me faut sa longueur et sa largeur: 12 m² indique seulement la surface. Tu préfères 3 m × 4 m, 2 m × 6 m ou d'autres dimensions?
**Toi :** 3 m x 4 m
✔️ *Plan « Démo Pousse » mis à jour* (écriture directe, sans carte de confirmation)
**Pousse :** J'ai ajouté la parcelle « Planche tomates » à ton plan Démo Pousse pour 2026. Elle mesure 3 m × 4 m, soit 12 m². Tu peux ouvrir ton plan pour la placer où tu veux.

**Toi — étape 2 (01/02) :** tu m'en fais une autre : Planche courges, ya 16 m2
**Pousse :** Quelles dimensions veux-tu pour ta « Planche courges » de 16 m²? Par exemple, je peux te faire un carré de 4 m × 4 m ou un rectangle de 2 m × 8 m.
**Toi :** 4 m x 4 m
✔️ *Plan « Démo Pousse » mis à jour*
**Pousse :** J'ai ajouté la « Planche courges » à ton plan Démo Pousse pour 2026. Elle mesure 4 m × 4 m, soit 16 m². Tu peux ouvrir ton plan pour la placer où tu veux.

**Toi — étape 3 (01/02) :** et aussi la planche racines de 14 m2
**Pousse :** Quelles dimensions veux-tu pour ta « Planche racines » de 14 m²? Par exemple, 2 m × 7 m ou 3,5 m × 4 m.
**Toi :** 2 m x 7 m
✔️ *Plan « Démo Pousse » mis à jour*
**Pousse :** J'ai ajouté la « Planche racines » à ton plan Démo Pousse pour 2026. Elle mesure 2 m × 7 m, soit 14 m². Tu peux ouvrir ton plan pour la placer où tu veux.

**Toi — étape 4 (01/02) :** rajoute planche salades 10m2
**Pousse :** Quelles dimensions veux-tu pour ta « Planche salades » de 10 m²? Par exemple, 2 m × 5 m ou 2,5 m × 4 m.
**Toi :** 2 m x 5 m
✔️ *Plan « Démo Pousse » mis à jour*
**Pousse :** J'ai ajouté la « Planche salades » à ton plan Démo Pousse pour 2026. Elle mesure 2 m × 5 m, soit 10 m². Tu peux ouvrir ton plan pour la placer où tu veux.

**Toi — étape 5 (01/02) :** planche patates, 12 metres carrés svp
**Pousse :** Quelles dimensions veux-tu pour la « Planche patates » de 12 m²? Par exemple, 3 m × 4 m comme la « Planche tomates », ou 2 m × 6 m?
**Toi :** 3 m x 4 m
✔️ *Plan « Démo Pousse » mis à jour*
**Pousse :** J'ai ajouté la « Planche patates » à ton plan Démo Pousse pour 2026. Elle mesure 3 m × 4 m, soit 12 m². Tu peux ouvrir ton plan pour la placer où tu veux.

**Toi — étape 6 (01/02) :** puis une planche haricot de 14m²
**Pousse :** Quelles dimensions veux-tu pour la « Planche haricot » de 14 m²? Par exemple, 2 m × 7 m comme la « Planche racines », ou 3,5 m × 4 m?
**Toi :** 2 m x 7 m
✔️ *Plan « Démo Pousse » mis à jour*
**Pousse :** J'ai ajouté la « Planche haricot » à ton plan Démo Pousse pour 2026. Elle mesure 2 m × 7 m, soit 14 m². Tu peux ouvrir ton plan pour la placer où tu veux.

**Toi — étape 7 (01/02) :** un petit carré aromates de 2 m2 pour les herbes
✔️ *Plan « Démo Pousse » mis à jour* (aucune question : carré créé d'office)
**Pousse :** J'ai ajouté le « Carré aromates » à ton plan Démo Pousse pour 2026. Il fait environ 1,41 m de côté, soit 2 m². Tu peux ouvrir ton plan pour le placer où tu veux.

**Toi — étape 8 (01/02) :** j'ai installer une serre chauffée pour mes semis, appelle la Serre, c une pepiniere chaude
**Pousse :** Quelles sont les dimensions de ta serre chauffée (longueur × largeur)? Je l'ajouterai à ton plan Démo Pousse sous le nom « Serre ».
**Toi :** 3 m x 2 m
✔️ *Plan « Démo Pousse » mis à jour*
**Pousse :** J'ai ajouté ta serre chauffée au plan Démo Pousse pour 2026, sous le nom « Serre ». Elle mesure 3 m × 2 m, soit 6 m². Tu peux ouvrir ton plan pour la placer où tu veux.

**Toi — étape 9 (01/02) :** et un chassi dehors pour endurcir, pépiniere froide, nom Chassis
**Pousse :** Quelles sont les dimensions (longueur × largeur) de ton châssis froid? Je l'ajouterai à ton plan Démo Pousse sous le nom « Chassis ».
**Toi :** 2 m x 1 m
✔️ *Plan « Démo Pousse » mis à jour*
**Pousse :** J'ai ajouté ton châssis froid « Chassis » au plan Démo Pousse pour 2026. Il mesure 2 m × 1 m, soit 2 m². Tu peux ouvrir ton plan pour le placer où tu veux.

**Toi — étape 10 (01/02) :** montre moi mon jardin
✔️ *On a trouvé ton jardin « Démo Pousse »*
**Pousse :** Ton jardin « Démo Pousse » en 2026 mesure 25 m × 25 m. Voici sa disposition vue du dessus:
**Pousse :** Tout en haut, de gauche à droite: Courges → Racines → Salades → Patates → Haricot → Carré aromates.
**Pousse :** Plus bas, à gauche: « Chassis », ton châssis froid. À droite, juste sous le Carré aromates: « Serre », ta serre chauffée. Vers le centre: la Planche tomates.
**Pousse :** Les 9 zones sont sur le plan, mais aucune plante n'y est encore placée.
**Pousse :** Pour voir le dessin à l'échelle, ferme la conversation et touche « Plan » dans la barre d'onglets. Vérifie que « Démo Pousse » et « 2026 » sont affichés en haut.  As-tu réussi à l'ouvrir?

---

## 2. Journal : février à juin

> Convention pour toutes les notes ci-dessous. Pousse répond par une **proposition de note** (titre puis texte), suivie de « Aucune photo jointe. Veux-tu que j'enregistre cette note dans ton journal? » ; tu cliques **Oui** ; un bandeau ✔️ « Note « … » enregistrée » s'affiche ; Pousse confirme « La note « … » est enregistrée dans ton journal. » Ces phrases standard ne sont pas répétées ; seules les variantes sont notées.

**Toi — étape 11 (14/02) :** le 14 fevrier 2026 : il a gelé cette nuit, -1, rien dehors pour linstant, la serre tient bon
**Pousse (note) :** *Gel du 14 février 2026* — Le 14 février 2026: il a gelé cette nuit, −1 °C. Rien dehors pour l'instant, la serre tient bon.

**Toi — étape 12 (20/02) :** le 20/02/26 jai semer 20 graine de tomate coeur de boeuf dans la serre
**Pousse (note) :** *Semis de tomates Cœur de bœuf* — Le 20 février 2026, j'ai semé 20 semences de tomate Cœur de bœuf dans la serre.

**Toi — étape 13 (20/02) :** le 20/02/26 pareil des tomates cerise, 15 graines dans la serre
**Pousse (note) :** *Semis de tomates cerises* — Le 20 février 2026, j'ai semé 15 semences de tomates cerises dans la serre.

**Toi — étape 14 (22/02) :** 22 fevrier 2026, semé 12 graines de poivron au chaud dans la serre
**Pousse (note) :** *Semis de poivrons* — Le 22 février 2026, j'ai semé 12 semences de poivron au chaud dans la serre.

**Toi — étape 15 (05/03) :** le 05/03/26 les tomates coeur de boeuf ont levées, j'en compte 16
**Pousse (note) :** *Levée des tomates Cœur de bœuf* — Le 5 mars 2026, mes tomates Cœur de bœuf ont levé. Je compte 16 plantules.
⚠️ Premier essai perdu : j'ai envoyé le message suivant avant de cliquer sur Oui, la carte a perdu ses boutons et rien n'a été enregistré.

**Toi — étape 16 (05/03) :** le 05/03/26 les cerises aussi sont sorti, 12
**Pousse (note) :** *Levée des tomates cerises* — Le 5 mars 2026, mes tomates cerises ont aussi levé. Je compte 12 plantules.
⚠️ Même perte (carte sans bouton).

**Toi — étape 17 (07/03) :** 07/03/26 g mis du compost sur la planche salades
**Pousse (note) :** *Compost sur la planche de salades* — Le 7 mars 2026, j'ai mis du compost sur la planche de salades.

*(Rejeu des deux levées, cette fois avec Oui avant le message suivant)*
**Toi :** le 05/03/26 les tomates coeur de boeuf ont levées, j'en compte 16 → **Oui** → note « Levée des tomates Cœur de bœuf » enregistrée
**Toi :** le 05/03/26 les cerises aussi sont sorti, 12 → **Oui** → note « Levée des tomates cerises » enregistrée

**Toi — étape 18 (08/03) :** le 8 mars 2026 semé des radis planche salades, un sachet
**Pousse (note) :** *Semis de radis* — Le 8 mars 2026, j'ai semé un sachet de semences de radis sur la planche de salades.

**Toi — étape 19 (08/03) :** 8/03/26 jai acheter 12 plants de salade batavia a la jardinerie et je les ai mis planche salades
**Pousse (note) :** *Plantation de salades batavia* — Le 8 mars 2026, j'ai acheté 12 plants de salade batavia à la jardinerie et je les ai plantés sur la planche de salades.

**Toi — étape 20 (08/03) :** le 08/03/26 j'ai mis un voile sur la planche salades pour le froid
**Pousse (note) :** *Pose d'un voile sur la planche de salades* — Le 8 mars 2026, j'ai mis un voile sur la planche de salades pour la protéger du froid.

**Toi — étape 21 (10/03) :** 10 mars 2026 : semis basilic 30 graines dans la serre chaude
**Pousse (note) :** *Semis de basilic* — Le 10 mars 2026, j'ai semé 30 semences de basilic dans la serre chaude.

**Toi — étape 22 (12/03) :** le 12/03/26 les poivron ils ont levés, 8 seulement
**Pousse (note) :** *Levée des poivrons* — Le 12 mars 2026, j'ai constaté que seulement 8 poivrons avaient levé.

**Toi — étape 23 (14/03) :** 14 mars 2026 semé des epinards planche courges, 4 metres de rang
**Pousse (note) :** *Semis d'épinards* — Le 14 mars 2026, j'ai semé des épinards sur la planche de courges, sur 4 mètres de rang.

**Toi — étape 24 (21/03) :** le 21/03/26 jai semer des carottes nantaise planche racines, 1 sachet
**Pousse (note) :** *Semis de carottes nantaises* — Le 21 mars 2026, j'ai semé un sachet de carottes nantaises sur la planche de racines.

**Toi — étape 25 (21/03) :** 21/03/26 petit carré aromates : planté 2 pieds de ciboulette, 3 persil et 1 menthe achetés au marché
**Pousse (note) :** *Plantation dans le carré d'aromates* — Le 21 mars 2026, j'ai planté dans le petit carré d'aromates 2 pieds de ciboulette, 3 pieds de persil et 1 pied de menthe, tous achetés au marché.

**Toi — étape 26 (25/03) :** 25 mars 2026 ya eu un vent de fou, le voile des salades s'est envolé, je l'ai remis
**Pousse (note) :** *Voile des salades envolé* — Le 25 mars 2026, il y a eu un vent de fou. Le voile des salades s'est envolé et je l'ai remis en place.

**Toi — étape 27 (25/03) :** le 25/03/26 mis en godet 14 tomates coeur de boeuf dans la serre
**Pousse (note) :** *Mise en contenants des tomates Cœur de bœuf* — Le 25 mars 2026, j'ai mis en contenants 14 plants de tomates Cœur de bœuf dans la serre.

**Toi — étape 28 (25/03) :** 25/03/26 pareil, repoté 10 tomates cerise en godet, serre
**Pousse (note) :** *Rempotage des tomates cerises* — Le 25 mars 2026, j'ai rempoté 10 plants de tomates cerises en contenants dans la serre.

**Toi — étape 29 (27/03) :** 27 mars 2026 nuit a 0 degré, j'ai couvert les salades avec un 2eme voile
> 💬 **Message humain de l'équipe La Main Verte (« Alexandre »)**, apparu dans le fil à ce moment : « Bon matin, juste pour vous dire que les notes, elles ont souvent vocation à être assez transversales à tout ce qui se passe au potager, mais théoriquement, depuis hier, l'assistant peut également ajouter des tâches dans votre calendrier. Donc, c'est vraiment au choix, les deux fonctionnent, vu que dans tous les cas, il peut s'en souvenir dans le temps. Mais vous pouvez soit lui demander d'ajouter des notes ou des tâches. Très bonne journée. »
> Pousse n'a pas répondu au message ; il a été renvoyé après l'étape suivante (voir plus bas).

**Toi — étape 30 (28/03) :** le 28/03/26 g acheter des plants de pomme de terre charlotte, planté 40 dans la planche patates
**Pousse (note) :** *Plantation des pommes de terre Charlotte* — Le 28 mars 2026, j'ai acheté des plants de pommes de terre Charlotte et j'en ai planté 40 dans la planche à patates.

**Toi — étape 31 (29/03) :** 29/03/26 mis en godet les poivrons, 8
**Pousse (note) :** *Mise en contenant des poivrons* — Le 29 mars 2026, j'ai mis en contenant 8 plants de poivron.

**Toi (renvoi du 27/03) :** 27 mars 2026 nuit a 0 degré, j'ai couvert les salades avec un 2eme voile
**Pousse (note) :** *Deuxième voile sur les salades* — Le 27 mars 2026, il a fait 0 °C la nuit. J'ai couvert les salades avec un deuxième voile.

**Toi — étape 32 (05/04) :** le 05/04/26 jai arrosé la planche salades et les carottes, pas une goutte depuis des jours
**Pousse (note) :** *Arrosage des salades et des carottes* — Le 5 avril 2026, j'ai arrosé la planche de salades et les carottes. Pas une goutte de pluie depuis des jours.

**Toi — étape 33 (08/04) :** 8 avril 2026 recolté des radis, 2 bottes
**Pousse (note) :** *Récolte de radis* — Le 8 avril 2026, j'ai récolté 2 bottes de radis.

**Toi — étape 34 (10/04) :** 10/04/26 mis les basilic en godets, 12
**Pousse (note) :** *Mise en contenants des basilics* — Le 10 avril 2026, j'ai mis 12 plants de basilic en contenants.

**Toi — étape 35 (11/04) :** le 11/04/26 semé des betteraves planche racines, un demi sachet
**Pousse (note) :** *Semis de betteraves* — Le 11 avril 2026, j'ai semé un demi-sachet de betteraves dans la planche racines.

**Toi — étape 36 (12/04) :** 12 avril 2026 semis de 8 graines de courgette et 6 de concombre dans la serre
**Pousse (note) :** *Semis de courgettes et de concombres* — Le 12 avril 2026, j'ai semé 8 semences de courgette et 6 semences de concombre dans la serre.

**Toi — étape 37 (18/04) :** le 18/04/26 2 tomate coeur de boeuf ont crevé en godet, la fonte je crois
**Pousse (note) :** *Perte de deux plants de tomate cœur de bœuf* — Le 18 avril 2026, deux de mes plants de tomate cœur de bœuf ont crevé en contenant. Je pense que c'était la fonte des semis.

**Toi — étape 38 (19/04) :** 19/04/26 jai desherbé les carottes et les patates
**Pousse (note) :** *Désherbage des carottes et des patates* — Le 19 avril 2026, j'ai désherbé les carottes et les patates.

**Toi — étape 39 (22/04) :** 22 avril 2026 les courgettes on levé toutes les 8, et les concombre 5
**Pousse (note) :** *Levée des courgettes et des concombres* — Le 22 avril 2026, dans la serre, mes 8 courgettes ont toutes levé, et 5 concombres sur 6 ont levé.

**Toi — étape 40 (25/04) :** le 25/04/26 cueilli 4 salade
**Pousse (note) :** *Récolte de salades* — Le 25 avril 2026, j'ai cueilli 4 salades.

**Toi — étape 41 (26/04) :** 26/04/26 g mis du terreau en butant les patates
**Pousse (note) :** *Buttage des patates* — Le 26 avril 2026, j'ai ajouté du terreau en buttant les patates.

**Toi — étape 42 (28/04) :** 28 avril 2026 il fait super sec, arrosé toutes les planches ou ya quelque chose
**Pousse (note) :** *Arrosage des planches* — Le 28 avril 2026, il faisait super sec. J'ai arrosé toutes les planches où il y avait quelque chose qui poussait.

**Toi — étape 43 (02/05) :** le 02/05/26 mis en godet 8 courgettes et 5 concombres
**Pousse (note) :** *Mise en contenants des courgettes et des concombres* — Le 2 mai 2026, j'ai mis en contenants 8 courgettes et 5 concombres.

**Toi — étape 44 (06/05) :** 6 mai 2026 recolté encore 5 salades et une botte de radis
**Pousse (note) :** *Récolte de salades et de radis* — Le 6 mai 2026, j'ai récolté encore 5 salades et une botte de radis.

**Toi — étape 45 (08/05) :** 08/05/26 les limaces ont bouffé 2 salades :(
**Pousse (note) :** *Limaces dans les salades* — Le 8 mai 2026, les limaces ont bouffé 2 salades:(

**Toi — étape 46 (09/05) :** le 09/05/26 jai sorti les godets de tomate de la serre vers le chassis
**Pousse (note) :** *Contenants de tomates de la serre au châssis* — Le 9 mai 2026, j'ai sorti les contenants de tomates de la serre pour les mettre dans le châssis.

**Toi — étape 47 (10/05) :** 10/05/26 recolte d'épinards, a peu pres 800g
**Pousse (note) :** *Récolte d'épinards* — Le 10 mai 2026, j'ai récolté environ 800 g d'épinards.

**Toi — étape 48 (16/05) :** le 16/05/26 j'ai vendu 5 plants de tomate coeur de boeuf a des voisins
**Pousse (note) :** *Vente de plants de tomates cœur de bœuf* — Le 16 mai 2026, j'ai vendu 5 plants de tomates cœur de bœuf à des voisins.

**Toi — étape 49 (16/05) :** 16/05/26 semé des haricots verts planche haricot, 1 sachet
**Pousse (note) :** *Semis de haricots verts* — Le 16 mai 2026, j'ai semé un sachet de haricots verts dans la planche « Haricot ».

**Toi — étape 50 (20/05) :** 20 mai 2026 jai arraché les radis de la planche salades c fini
**Pousse (note) :** *Fin de la culture des radis* — Le 20 mai 2026, j'ai arraché les radis de la planche « Salades ». La culture est terminée.

**Toi — étape 51 (20/05) :** 20/05/26 les epinard sont montés, j'enleve tout
**Pousse (note) :** *Fin de la culture des épinards* — Le 20 mai 2026, les épinards sont montés en semences. J'enlève tous les plants.

**Toi — étape 52 (22/05) :** le 22/05/26 planté 6 tomates coeur de boeuf planche tomates
**Pousse (note) :** *Plantation de tomates cœur de bœuf* — Le 22 mai 2026, j'ai planté 6 plants de tomates cœur de bœuf dans la planche « Tomates ».

**Toi — étape 53 (22/05) :** 22/05/26 et 4 tomates cerise a coté
✔️ *Notes relues*
**Pousse :** Voici la note complétée : *Plantation de tomates cœur de bœuf* — Le 22 mai 2026, j'ai planté 6 plants de tomates cœur de bœuf dans la planche « Tomates ». Le même jour, j'ai planté 4 plants de tomates cerises à côté. — « Aucune photo ajoutée. Tu veux que j'enregistre cette modification? » → **Oui** → ✔️ *Note « Plantation de tomates cœur de bœuf » enregistrée*
**Pousse :** J'ai ajouté les 4 plants de tomates cerises à la note « Plantation de tomates cœur de bœuf » dans ton journal.
*(Comportement notable : Pousse **fusionne** les gestes du même jour dans une seule note existante.)*

**Toi — étape 54 (22/05) :** 22/05/26 planté 6 poivrons planche tomates aussi
✔️ *Notes relues*
> 💬 **Second message humain « Alexandre »** : « Vous pouvez aussi lui donner une photo de vos notes si c'est plus simple pour l'ajout »
*(Pas de réponse de Pousse ; le message a été réessayé avec la formulation suivante.)*

**Toi — étape 55 (22/05) :** 22/05/26 mis 6 basilic au pied des tomates
✔️ *Notes relues*
**Pousse :** Voici la note que je te propose de mettre à jour : *Plantation de tomates cœur de bœuf* — Le 22 mai 2026, j'ai planté 6 plants de tomates cœur de bœuf dans la planche « Tomates ». Le même jour, j'ai planté 4 plants de tomates cerises à côté. J'ai aussi planté 6 poivrons dans la planche « Tomates » et mis 6 plants de basilic au pied des tomates. — « Aucune photo ajoutée. Tu veux que j'enregistre cette modification? » → **Oui** → ✔️ *Note enregistrée*
**Pousse :** La note « Plantation de tomates cœur de bœuf » a bien été mise à jour dans ton journal.

**Toi — étape 56 (22/05) :** 22/05/26 2 plants de poivron pas beaux, je les ai jetté
✔️ *Notes relues*
**Pousse (note mise à jour) :** … Ce jour-là, j'ai jeté 2 plants de poivron qui n'étaient pas beaux. → **Oui** → ✔️ *Note enregistrée*
**Pousse :** J'ai mis à jour la note « Plantation de tomates cœur de bœuf » dans ton journal: elle indique que tu as jeté 2 plants de poivron le 22 mai 2026.

**Toi — étape 57 (23/05) :** 23 mai 2026 planté 4 courgettes et 4 concombres dans la planche courges
**Pousse (note) :** *Plantation de courgettes et de concombres* — Le 23 mai 2026, j'ai planté 4 courgettes et 4 concombres dans la planche « Courges ».

**Toi — étape 58 (23/05) :** 23/05/26 vendu 4 plants de courgette au troc du village
**Pousse (note) :** *Vente de plants de courgette* — Le 23 mai 2026, j'ai vendu 4 plants de courgette au troc du village.

**Toi — étape 59 (23/05) :** 23/05/26 un plant de concombre cassé, poubelle
✔️ *Notes relues*
**Pousse (mise à jour de la note « Plantation de courgettes et de concombres ») :** Le 23 mai 2026, j'ai planté 4 courgettes et 4 concombres dans la planche « Courges ». Ce jour-là, j'ai jeté à la poubelle un plant de concombre cassé. → **Oui** → ✔️ *Note enregistrée*
**Pousse :** La note « Plantation de courgettes et de concombres » a bien été mise à jour dans ton journal.

**Toi — étape 60 (24/05) :** 24/05/26 donné 1 plant de tomate coeur de boeuf a ma soeur
**Pousse (note) :** *Don d'un plant de tomate cœur de bœuf* — Le 24 mai 2026, j'ai donné 1 plant de tomate cœur de bœuf à ma sœur.

**Toi — étape 61 (27/05) :** le 27/05/26 noté : les tomates ont bien repris, petites feuilles vertes
**Pousse (note) :** *Reprise des tomates* — Le 27 mai 2026, les tomates ont bien repris: petites feuilles vertes.

**Toi — étape 62 (28/05) :** 28/05/26 canicule 32°, paillé les tomates et les courgettes
**Pousse (note) :** *Paillage des tomates et des courgettes* — Le 28 mai 2026, canicule à 32 °C. J'ai paillé les tomates et les courgettes.

**Toi — étape 63 (30/05) :** 30 mai 2026 planté 10 salades feuille de chene achetées, planche salades
**Pousse (note) :** *Plantation de salades feuille de chêne* — Le 30 mai 2026, j'ai planté 10 salades feuille de chêne achetées dans la planche « Salades ».

**Toi — étape 64 (03/06) :** le 03/06/26 tuteuré les tomates
**Pousse (note) :** *Tuteurage des tomates* — Le 3 juin 2026, j'ai tuteuré les tomates.

**Toi — étape 65 (08/06) :** 8 juin 2026 ramassé 7 salades
**Pousse (note) :** *Récolte de salades* — Le 8 juin 2026, j'ai ramassé 7 salades.

**Toi — étape 66 (12/06) :** 12/06/26 recolté 1,5 kg de carottes
**Pousse (note) :** *Récolte de carottes* — Le 12 juin 2026, j'ai récolté 1,5 kg de carottes.

**Toi — étape 67 (15/06) :** le 15/06/26 premieres courgettes !! 2 kg
**Pousse (note) :** *Première récolte de courgettes* — Le 15 juin 2026, j'ai récolté mes premières courgettes: 2 kg!

**Toi — étape 68 (18/06) :** 18/06/26 jai mis un voile d'ombrage sur les salades, il fait 36
**Pousse (note) :** *Voile d'ombrage sur les salades* — Le 18 juin 2026, j'ai mis un voile d'ombrage sur les salades. Il faisait 36 °C.

**Toi — étape 69 (22/06) :** 22 juin 2026 cueilli 1 kg de haricots vert
**Pousse (note) :** *Récolte de haricots verts* — Le 22 juin 2026, j'ai cueilli 1 kg de haricots verts.

**Toi — étape 70 (23/06) :** 23/06/26 les salades feuille de chene sont toutes monté avec la chaleur, perdu 4
**Pousse (note) :** *Montée en semences des salades feuille de chêne* — Le 23 juin 2026, mes salades feuille de chêne sont toutes montées en semences avec la chaleur. J'en ai perdu 4.

**Toi — étape 71 (24/06) :** le 24/06/26 observation : feuilles des courgettes molle l'apres midi, 39°
**Pousse (note) :** *Feuilles molles sur les courgettes* — Le 24 juin 2026, j'ai remarqué que les feuilles de mes courgettes étaient molles l'après-midi. Il faisait 39 °C.

**Toi — étape 72 (24/06) :** 24/06/26 arrosé tomates courgettes et haricot ce soir
**Pousse (note) :** *Arrosage du soir* — Le 24 juin 2026 au soir, j'ai arrosé les tomates, les courgettes et les haricots.

**Toi — étape 73 (26/06) :** 26/06/26 courgettes 3 kg
**Pousse (note) :** *Récolte de courgettes* — Le 26 juin 2026, j'ai récolté 3 kg de courgettes.

**Toi — étape 74 (29/06) :** 29 juin 2026 recolté 2,5 kg de carotte, 28 pieds environ
**Pousse (note) :** *Récolte de carottes* — Le 29 juin 2026, j'ai récolté 2,5 kg de carottes sur environ 28 pieds.


## 3. Journal : juillet à septembre

**Toi — étape 75 (01/07) :** le 01/07/26 fin des salades feuille de chene, jai tout enlevé
**Pousse (note) :** *Fin des salades feuille de chêne* — Le 1er juillet 2026, j'ai enlevé toutes mes salades feuille de chêne. C'était la fin de la culture.

**Toi — étape 76 (02/07) :** 02/07/26 recolté les patates charlotte, 11 kg sur 25 pieds
**Pousse (note) :** *Récolte de pommes de terre Charlotte* — Le 2 juillet 2026, j'ai récolté 11 kg de pommes de terre Charlotte sur 25 pieds.

**Toi — étape 77 (05/07) :** 5 juillet 2026 le reste des pommes de terre, 7 kg, 15 pieds
**Pousse (note) :** *Dernière récolte de pommes de terre* — Le 5 juillet 2026, j'ai récolté le reste de mes pommes de terre: 7 kg sur 15 pieds.

**Toi — étape 78 (05/07) :** 05/07/26 planche patates vide, culture finie
**Pousse (note) :** *Fin de la culture des pommes de terre* — Le 5 juillet 2026, ma planche de pommes de terre était vide. La culture était terminée.

**Toi — étape 79 (07/07) :** 07/07/26 acheté 40 poireaux en botte, repiqué dans la planche patates
**Pousse (note) :** *Repiquage des poireaux* — Le 7 juillet 2026, j'ai acheté 40 poireaux en botte et je les ai repiqués dans la planche des pommes de terre.

**Toi — étape 80 (10/07) :** le 10/07/26 premieres tomates cerise 1kg
**Pousse (note) :** *Première récolte de tomates cerises* — Le 10 juillet 2026, j'ai récolté mes premières tomates cerises: 1 kg.

**Toi — étape 81 (10/07) :** 10/07/26 courgettes 4 kg et des concombres 2 kg
**Pousse (note) :** *Récolte de courgettes et de concombres* — Le 10 juillet 2026, j'ai récolté 4 kg de courgettes et 2 kg de concombres.

**Toi — étape 82 (14/07) :** 14/07/26 planté 6 choux frisé achetés planche salades
**Pousse (note) :** *Plantation de choux frisés* — Le 14 juillet 2026, j'ai planté 6 choux frisés achetés dans la planche des salades.

**Toi — étape 83 (17/07) :** 17 juillet 2026 haricots encore 2 kg
**Pousse (note) :** *Récolte de haricots* — Le 17 juillet 2026, j'ai récolté encore 2 kg de haricots.

**Toi — étape 84 (18/07) :** 18/07/26 2eme semis de haricots, planche haricot, 1 sachet
**Pousse (note) :** *Deuxième semis de haricots* — Le 18 juillet 2026, j'ai fait mon deuxième semis de haricots dans la planche de haricots, avec un sachet de semences.

**Toi — étape 85 (20/07) :** le 20/07/26 tomate coeur de boeuf 4 kg
**Pousse (note) :** *Récolte de tomates cœur de bœuf* — Le 20 juillet 2026, j'ai récolté 4 kg de tomates cœur de bœuf.

**Toi — étape 86 (20/07) [correction] :** ah non je me suis trompé, c'était 3 kg de coeur de boeuf pas 4
✔️ *Notes relues*
**Pousse :** Voici la correction proposée pour ta note « Récolte de tomates cœur de bœuf » : Le 20 juillet 2026, j'ai récolté 3 kg de tomates cœur de bœuf. — « Aucune photo ajoutée. Tu confirmes que je remplace 4 kg par 3 kg dans ton journal? » → **Oui** → ✔️ *Note enregistrée*
**Pousse :** C'est corrigé dans ton journal: la récolte de tomates cœur de bœuf du 20 juillet 2026 est passée de 4 kg à 3 kg.

**Toi — étape 87 (24/07) :** 24/07/26 courgettes 4kg
**Pousse (note) :** *Récolte de courgettes* — Le 24 juillet 2026, j'ai récolté 4 kg de courgettes.

**Toi — étape 88 (25/07) :** 25/07/26 taillé les gourmands des tomates
**Pousse (note) :** *Taille des gourmands des tomates* — Le 25 juillet 2026, j'ai taillé les gourmands des tomates.

**Toi — étape 89 (29/07) :** 29/07/26 37 degrés, paillé les poireaux et les betteraves avec de la tonte
**Pousse (note) :** *Paillage des poireaux et des betteraves* — Le 29 juillet 2026, il faisait 37 °C. J'ai paillé les poireaux et les betteraves avec de la tonte.

**Toi — étape 90 (31/07) :** 31 juillet 2026 betteraves 2 kg, 12 pieds
**Pousse (note) :** *Récolte de betteraves* — Le 31 juillet 2026, j'ai récolté 2 kg de betteraves sur 12 pieds.

**Toi — étape 91 (02/08) :** le 02/08/26 tomates : 6 kg de coeur de boeuf et 2 kg de cerise
**Pousse (note) :** *Récolte de tomates* — Le 2 août 2026, j'ai récolté 6 kg de tomates cœur de bœuf et 2 kg de tomates cerises.

**Toi — étape 92 (03/08) :** 03/08/26 il me reste 6 godets de tomate cerise tout sec, j'abandonne le lot
**Pousse (note) :** *Abandon du lot de tomates cerises* — Le 3 août 2026, il me reste 6 contenants de tomates cerises, tous secs. J'abandonne le lot.

**Toi — étape 93 (03/08) :** 03/08/26 le reste des godets de basilic aussi, fini, cloture
**Pousse (note) :** *Abandon du lot de basilic* — Le 3 août 2026, les contenants de basilic qui me restaient sont secs eux aussi. Je clôture le lot.

**Toi — étape 94 (05/08) :** 05/08/26 poivrons 1 kg
**Pousse (note) :** *Récolte de poivrons* — Le 5 août 2026, j'ai récolté 1 kg de poivrons.

**Toi — étape 95 (07/08) :** 7 aout 2026 concombres 3 kg et courgettes 4 kg
**Pousse (note) :** *Récolte de concombres et de courgettes* — Le 7 août 2026, j'ai récolté 3 kg de concombres et 4 kg de courgettes.

**Toi — étape 96 (08/08) :** 08/08/26 recolté 3 kg de carottes, 35 pieds
**Pousse (note) :** *Récolte de carottes* — Le 8 août 2026, j'ai récolté 3 kg de carottes sur 35 pieds.

**Toi — étape 97 (12/08) :** le 12/08/26 cul noir sur 3 tomates, a surveiller
**Pousse (note) :** *Cul noir sur trois tomates* — Le 12 août 2026, j'ai remarqué du cul noir sur 3 tomates. À surveiller.

**Toi — étape 98 (14/08) :** 14/08/26 39° !! voile d'ombrage sur les tomates
**Pousse (note) :** *Voile d'ombrage sur les tomates* — Le 14 août 2026, il faisait 39 °C! J'ai mis un voile d'ombrage sur les tomates.

**Toi — étape 99 (17/08) :** 17/08/26 tomates coeur de boeuf 7kg
**Pousse (note) :** *Récolte de tomates cœur de bœuf* — Le 17 août 2026, j'ai récolté 7 kg de tomates cœur de bœuf.

**Toi — étape 100 (22/08) :** 22 aout 2026 haricot du 2eme semis, 2 kg
**Pousse (note) :** *Récolte de haricots du deuxième semis* — Le 22 août 2026, j'ai récolté 2 kg de haricots du deuxième semis.

**Toi — étape 101 (28/08) :** 28/08/26 il a enfin plu. tomates cerise 2 kg
**Pousse (note) :** *Retour de la pluie et récolte de tomates cerises* — Le 28 août 2026, il a enfin plu. J'ai récolté 2 kg de tomates cerises.

**Toi — étape 102 (30/08) :** 30/08/26 jai planté des salades ... heu non en fait rien, annule
**Pousse :** D'accord, je n'ajoute pas la note du 30 août à ton journal. *(rien n'a été écrit)*

**Toi — étape 103 (05/09) :** le 05/09/26 semé de la mache planche haricot, 1 sachet
**Pousse (note) :** *Semis de mâche* — Le 5 septembre 2026, j'ai semé un sachet de mâche sur la planche des haricots.

**Toi — étape 104 (05/09) :** 05/09/26 les haricots c terminé je les arrache
**Pousse (note) :** *Fin de la culture des haricots* — Le 5 septembre 2026, la culture des haricots est terminée. J'arrache les plants.

**Toi — étape 105 (08/09) :** 8 septembre 2026 le vent a couché un tuteur de tomate, redressé
**Pousse (note) :** *Tuteur de tomate redressé* — Le 8 septembre 2026, le vent a couché un tuteur de tomate. Je l'ai redressé.

**Toi — étape 106 (10/09) :** 10/09/26 tomates 8 kg de coeur de boeuf
**Pousse (note) :** *Récolte de tomates cœur de bœuf* — Le 10 septembre 2026, j'ai récolté 8 kg de tomates cœur de bœuf.

**Toi — étape 107 (12/09) :** 12/09/26 dernieres courgettes 5kg
**Pousse (note) :** *Dernière récolte de courgettes* — Le 12 septembre 2026, j'ai récolté les dernières courgettes: 5 kg.

**Toi — étape 108 (12/09) :** 12/09/26 concombres 2 kg les derniers
**Pousse (note) :** *Dernière récolte de concombres* — Le 12 septembre 2026, j'ai récolté les derniers concombres: 2 kg.

**Toi — étape 109 (14/09) :** 14/09/26 courgettes et concombres finis, ya de l'oidium partout, j'arrache
**Pousse (note) :** *Fin des courgettes et des concombres* — Le 14 septembre 2026, les courgettes et les concombres sont finis. Il y a de l'oïdium partout, alors j'arrache les plants.

**Toi — étape 110 (15/09) :** 15 sept 2026 betteraves 2 kg, 12 pieds, c'est la fin
**Pousse (note) :** *Dernière récolte de betteraves* — Le 15 septembre 2026, j'ai récolté mes dernières betteraves: 2 kg sur 12 pieds.

**Toi — étape 111 (20/09) :** 20/09/26 poivrons 2 kg
**Pousse (note) :** *Récolte de poivrons* — Le 20 septembre 2026, j'ai récolté 2 kg de poivrons.

**Toi — étape 112 (25/09) :** 25/09/26 carottes 3 kg, 30 pieds
**Pousse (note) :** *Récolte de carottes* — Le 25 septembre 2026, j'ai récolté 3 kg de carottes sur 30 pieds.

## 4. Journal : octobre à novembre

**Toi — étape 113 (03/10) :** le 03/10/26 tomates 4 kg et cerises 1 kg
**Pousse (note) :** *Récolte de tomates* — Le 3 octobre 2026, j'ai récolté 4 kg de tomates et 1 kg de tomates cerises.

**Toi — étape 114 (10/10) :** 10/10/26 derniere cueillette de tomates, 3 kg, des vertes comprises
**Pousse (note) :** *Dernière cueillette de tomates* — Le 10 octobre 2026, j'ai fait ma dernière cueillette de tomates: 3 kg au total, tomates vertes comprises.

**Toi — étape 115 (12/10) :** 12/10/26 j'arrache les tomates, les poivrons et le basilic, c'est fini
**Pousse (note) :** *Fin de culture: tomates, poivrons et basilic* — Le 12 octobre 2026, j'ai arraché les plants de tomates, de poivrons et de basilic. C'est fini pour cette saison.

**Toi — étape 116 (18/10) :** 18 octobre 2026 coupé 10 poireaux
**Pousse (note) :** *Récolte de poireaux* — Le 18 octobre 2026, j'ai coupé 10 poireaux.

**Toi — étape 117 (23/10) :** 23/10/26 tempete, un choux arraché par le vent
**Pousse (note) :** *Tempête: un chou arraché* — Le 23 octobre 2026, le vent a arraché un de mes choux pendant la tempête.

**Toi — étape 118 (24/10) :** 24/10/26 reste des carottes 1 kg, planche vidée
**Pousse (note) :** *Dernière récolte de carottes* — Le 24 octobre 2026, j'ai récolté le reste des carottes: 1 kg. La planche est vide.

**Toi — étape 119 (28/10) :** le 28/10/26 mis du fumier sur la planche courges pour l'hiver
**Pousse (note) :** *Fumier sur la planche de courges* — Le 28 octobre 2026, j'ai mis du fumier sur la planche de courges pour l'hiver.

**Toi — étape 120 (04/11) :** 04/11/26 planté 30 gousses d'ail achetées planche tomates, ca va dormir tout l'hiver
**Pousse (note) :** *Plantation d'ail* — Le 4 novembre 2026, j'ai planté 30 gousses d'ail achetées dans la planche de tomates. Elles resteront en terre tout l'hiver.

**Toi — étape 121 (07/11) :** 7 novembre 2026 semé des féves planche courges, 6 metres
**Pousse (note) :** *Semis de fèves* — Le 7 novembre 2026, j'ai semé des fèves sur 6 mètres dans la planche de courges.

**Toi — étape 122 (14/11) :** 14/11/26 ca caille, 1° ce matin, mis un voile sur la mache
**Pousse (note) :** *Voile sur la mâche* — Le 14 novembre 2026, ça caillait: 1 °C le matin. J'ai mis un voile sur la mâche.

**Toi — étape 123 (15/11) :** 15/11/26 recolte mache 600 g
**Pousse (note) :** *Récolte de mâche* — Le 15 novembre 2026, j'ai récolté 600 g de mâche.

**Toi — étape 124 (18/11) :** 18/11/26 cueilli 5 choux frisé
**Pousse (note) :** *Récolte de choux frisés* — Le 18 novembre 2026, j'ai cueilli 5 choux frisés.

**Toi — étape 125 (18/11) :** 18/11/26 la planche salades est finie, plus de chou
**Pousse (note) :** *Fin de la planche de salades* — Le 18 novembre 2026, la planche de salades est finie, et il n'y a plus de chou.

**Toi — étape 126 (26/11) :** 26/11/26 gel annoncé, voile sur l'ail et les poireaux
**Pousse (note) :** *Voile sur l'ail et les poireaux* — Le 26 novembre 2026, du gel était annoncé. J'ai mis un voile sur l'ail et les poireaux.

**Toi — étape 127 (28/11) :** 28/11/26 -2 cette nuit, la mache et les poireaux on tenu, les fèves pas encore levé
**Pousse (note) :** *Gel et levée des fèves* — Le 28 novembre 2026, il a fait −2 °C cette nuit. La mâche et les poireaux ont tenu. Les fèves n'ont pas encore levé.

**Toi — étape 128 (29/11) :** 29/11/26 pris 8 poireaux pour la soupe
**Pousse (note) :** *Poireaux pour la soupe* — Le 29 novembre 2026, j'ai pris 8 poireaux pour la soupe.

**Toi — étape 129 (29/11) :** 29/11/26 vidé la serre chauffé et nettoyé, plus rien dedans
**Pousse (note) :** *Serre chauffée vidée et nettoyée* — Le 29 novembre 2026, j'ai vidé et nettoyé la serre chauffée. Il n'y a plus rien dedans.

## 5. Questions de bilan (étapes 130 à 135, lecture seule, 30/11)

**Toi — étape 130 (30/11) :** il me reste quoi en terre la ?
✔️ *Notes relues* · *On a trouvé ton jardin « Démo Pousse »*
**Pousse :** D'après ton journal, voilà ce qui devrait encore être en terre:
• Planche des patates: environ 22 poireaux, sur les 40 repiqués, après les récoltes de 10 puis de 8.
• Planche des tomates: 30 gousses d'ail plantées le 4 novembre pour passer l'hiver.
• Planche des haricots: de la mâche, qui avait bien tenu au gel du 28 novembre.
• Planche des courges: 6 m de fèves semées le 7 novembre. Elles n'avaient pas encore levé le 28; depuis, c'est à vérifier.
• Carré d'aromates: 2 ciboulettes, 3 persils et 1 menthe plantés en mars, sans retrait noté.
La serre chauffée était vide au 29 novembre. Ton plan 2026 n'affiche aucune plantation: ce bilan vient de tes notes.

**Toi — étape 131 (30/11) :** et dans la serre ya encore des trucs ?
✔️ *Notes relues* · *On a trouvé tes 2 jardins*
**Pousse :** D'après ton journal, non: tu as vidé et nettoyé la serre chauffée le 29 novembre 2026, et tu n'as rien noté de nouveau depuis. Sur ton plan « Mon potager » 2026, aucune plante n'est non plus indiquée dans la serre.
*(Écart : Pousse a vu « 2 jardins » et s'est référé au plan « Mon potager » au lieu de « Démo Pousse ».)*

**Toi — étape 132 (30/11) :** j'ai recolté combien de kilos de tomates cette année
✔️ *Notes relues*
**Pousse :** D'après ton journal, tu as récolté 37 kg de tomates en 2026: 24 kg de cœurs de bœuf, 6 kg de tomates cerises et 7 kg sans variété précisée. Ce total inclut les tomates vertes de ta dernière cueillette, le 10 octobre.

**Toi — étape 133 (30/11) :** j'ai vendu ou donné combien de plants
✔️ *Notes relues*
**Pousse :** D'après les notes de ton journal que j'ai pu consulter, tu as vendu ou donné 10 plants en 2026: 9 vendus et 1 donné.
• 16 mai: 5 plants de tomates cœur de bœuf vendus à des voisins.
• 23 mai: 4 plants de courgette vendus au troc du village.
• 24 mai: 1 plant de tomate cœur de bœuf donné à ta sœur.

**Toi — étape 134 (30/11) :** fais moi le bilan de ma saison steplait
✔️ *Notes relues*
**Pousse :** Bilan de ton potager 2026: environ 108 kg de récoltes pesées dans les notes consultées, sans compter les légumes récoltés à la pièce ou en bottes.
• En tête: 37 kg de tomates (dont 24 kg de cœurs de bœuf), 22 kg de courgettes, 18 kg de pommes de terre et 11 kg de carottes.
• Aussi: 7 kg de concombres, 5 kg de haricots, 4 kg de betteraves, 3 kg de poivrons, 800 g d'épinards et 600 g de mâche.
• À la pièce: 18 poireaux, 16 salades, 5 choux frisés et 3 bottes de radis.
• Côté plants: 9 vendus et 1 donné.
Les tomates ont tenu jusqu'au 10 octobre malgré des pointes à 39 °C. La chaleur a fait monter les laitues, et l'oïdium a écourté les courgettes et les concombres en septembre.
Pour l'hiver: environ 22 poireaux et 30 gousses d'ail en terre, de la mâche qui a tenu à −2 °C, et 6 m de fèves dont la levée reste à vérifier. La serre chauffée a été vidée et nettoyée le 29 novembre.

**Toi (formulation non conforme au scénario, envoyée par erreur) :** et le bilan des tomates en detail
✔️ *Notes relues*
**Pousse :** Bilan de tes tomates 2026: 37 kg récoltés d'après ton journal, du 10 juillet au 10 octobre.
• Cœurs de bœuf: 24 kg — 3 kg le 20/07, 6 kg le 02/08, 7 kg le 17/08 et 8 kg le 10/09.
• Tomates cerises: 6 kg — 1 kg le 10/07, 2 kg le 02/08, 2 kg le 28/08 et 1 kg le 03/10.
• Variété non précisée: 7 kg — 4 kg le 03/10 et 3 kg le 10/10, tomates vertes comprises.
Août a été ton meilleur mois, avec 17 kg. Les cœurs de bœuf ont fourni près des deux tiers de la récolte.
Côté plants, tu as mis en terre 6 cœurs de bœuf et 4 cerises le 22 mai. Tu as aussi vendu 5 plants de cœur de bœuf et en as donné 1. Deux plants sont morts en pot en avril (fonte des semis suspectée), et les 6 contenants de cerises restants ont séché en août.
En été, tu as noté du cul noir sur 3 fruits et posé un voile d'ombrage quand il a fait 39 °C. Tu as arraché les pieds le 12 octobre, deux jours après la dernière cueillette.

**Toi — étape 135 (30/11), texte exact du scénario :** et celui des tomates ?
✔️ *Notes relues*
**Pousse :** D'après ton journal, tu as récolté 37 kg de tomates en 2026, du 10 juillet au 10 octobre: 24 kg de cœurs de bœuf, 6 kg de tomates cerises et 7 kg de variété non précisée.
Par mois: 4 kg en juillet, 17 kg en août (ton meilleur mois), 8 kg en septembre et 8 kg en octobre. Les 3 kg de la dernière cueillette incluent les tomates vertes.
Tu avais planté 10 pieds le 22 mai: 6 cœurs de bœuf et 4 cerises. Tu as aussi vendu 5 plants de cœur de bœuf et en as donné 1. Deux cœurs de bœuf sont morts en pot en avril (fonte des semis suspectée), et 6 cerises restées en pot ont séché en août.
En cours de saison, tu as noté du cul noir sur 3 fruits et posé un voile d'ombrage quand il a fait 39 °C. Tu as arraché les pieds le 12 octobre, deux jours après la dernière récolte.
