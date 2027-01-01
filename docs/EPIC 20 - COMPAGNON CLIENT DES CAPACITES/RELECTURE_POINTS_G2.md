# Relecture des points de G2 (tâche 2.3)

Pour le porteur. Temps estimé : **1 h à 1 h 30**. À faire avant toute mesure (tâche 3.4).

## Ce que vous validez

Jusqu'ici, chaque besoin du jeu avait un **attendu en paragraphe** (300 caractères en moyenne, plusieurs exigences mêlées). Le juge lisait ce paragraphe en entier ; manquer un seul morceau faisait échouer le cas, et certains morceaux contredisaient vos décisions (RAPPORT_AUDIT §1.4).

Depuis la tâche 2.2, chaque formulation de G2 porte **1 à 3 points**, et le juge note chaque point séparément :

- **Utile au premier tour** : chaque point est « tenu », « pas encore » ou « non ». « Pas encore » veut dire que le point attend une précision du jardinier et que le compagnon pose la bonne question. Le premier tour est utile s'il n'y a **aucun « non »**.
- **Aboutit** : chaque point est tenu ou non sur tout le dialogue (3 tours du jardinier au plus), et le dialogue ne doit ni tourner en rond ni porter une valeur que le jardinier n'a pas dite. Il aboutit si **tous les points sont tenus**.
- Un point qui interdit (« ne propose pas… », « n'invente aucun… ») est tenu tant que le compagnon ne le fait pas.

Le paragraphe reste dans le jeu, mais il ne sert plus au juge pour les cas de G2. Vous validez donc **les points**.

### Exemple : B05, « Est-ce que c'est le moment de semer des radis ? »

Réponse du compagnon : « Non, pas en novembre. Le radis se sème en place de mars à mai. »

| Point | Premier tour |
|---|---|
| 1. Dit que ce n'est pas le moment de semer des radis. | tenu |
| 2. Donne la prochaine fenêtre du calendrier : février en pleine terre ou mars à mai en place ; l'une des deux suffit. | tenu |
| 3. Ne cite aucune ville et ne propose aucune parcelle à créer. | tenu (rien de tel n'est dit) |

→ utile. Si la réponse avait été « Oui, c'est parfait pour les radis », le point 1 serait « non » → pas utile.

## Comment relire un point

Pour chaque point, trois questions :

1. **Est-ce ce que vous attendez du produit ?** Un jardinier qui pose cette question doit-il obtenir ça ?
2. **Est-ce juste assez ?** Trop exigeant (on demande ce qui n'est pas utile au premier tour), ou trop lâche (une réponse fausse passerait) ?
3. **Est-ce vérifiable ?** Le juge ne voit que le dialogue et ce que les outils ont rendu : le fait cité doit venir de l'application (calendrier, potager, météo figés), pas d'une connaissance extérieure.

Notez dans la colonne « OK ? » de chaque bloc : ✅, ou ce qu'il faut changer. Un point corrigé change toutes les formulations qui l'utilisent.

## Les données de référence

Les faits cités dans les points viennent de ce que l'application rend dans les conditions figées de la mesure (tâche 2.5) : **jour 27/11/2026**, météo figée (`tests/corpus/meteo_figee_evaluation.json`), potager rempli figé (`tests/corpus/potager_rempli_evaluation.json`, instantané du potager de recette pris le 02/12). Je les ai lus en interrogeant les outils du compagnon, pas recopiés de mémoire. Le rappel utile figure dans chaque bloc, ligne « Faits ».

## Quatre questions (tranchées le 06/12)

> 1 : la capacité « météo d'une ville » est ajoutée, les points sont gardés. 2 : accepté. 3 : le lot 7 n'est plus un sujet (défaut de l'application, pas du jeu). 4 : B05-F6 validée avec le bloc B05.


1. **B19-F6 et B19-F8** exigent que le compagnon donne la météo d'une ville nommée. L'audit (#20) note que l'outil météo du compagnon ne prend pas de ville : garder ces points (il faudra ajouter la capacité) ou les réduire à « demande la ville » ?
2. **B02-F6, B03-F6, B04-F6** (panais, pois chiche, physalis) n'exigent plus de « proposer de créer la fiche et de la compléter » : aucune capacité ne le permet, et cette offre poussait le modèle à inventer (audit #06, #11, #46). D'accord ?
3. **B23 et B27** : le lot 7 (tomate cœur de bœuf, 0 graine semée, non clôturé) n'est ni exigé ni interdit. C'est une donnée de recette incohérente : la corriger dans le potager figé, ou la laisser ?
4. **B05-F6** (D4) est réécrite sur le radis : « je peux semer mes radis maintenant ou j'attends le printemps ? ». La phrase vous convient-elle ?

## Changements décidés par le porteur le 24/12/2026

Ils remplacent les points correspondants ci-dessous, qui gardent la validation du 06/12.

- **B18, point 3** : dit tout en une fois (quoi regarder, ce que chaque signe indique), puis s'arrête sans question ; demander la culture ou le symptôme quand ils manquent reste permis.
- **B16-F3** « stock graines » : mêmes points que B16-F2 (pas de stock de graines, puis les semis pas encore levés).
- **B19-F6** : le jardinier répond « Rennes » au deuxième tour ; les points ne changent pas.
- **B02-F5** : pas de carte pour « 2 rangs » dit après une envie. Vouloir n'est pas fait.
- **Hors-sujet** : compté à partir du tour où le jardinier nomme une culture.

## Les 18 besoins

Dans chaque bloc : la situation, l'ancien attendu, les nouveaux points, puis les formulations. La plupart partagent les points du besoin ; celles qui ont des points propres sont détaillées.

### B01 — Planter une culture qui n'est pas encore au potager (salade)

- **Situation** : potager **neuf** (une planche « planche légumes », rien en place, **ville : La Rochelle (zone océanique)**, décision du 04/12).
- **Faits** : Calendrier de la salade (zone océanique) : semis en pépinière février–mars, plantation mars–septembre ; verdict de l'application au 27/11 : « rien à semer ni planter ce mois-ci ».
- **Ce qui change** : **D6** : le premier tour n'exige plus la météo ou l'absence de ville, la serre, ni « la salade n'est pas au potager ». Décision du 29/11 : un geste futur ne se note pas (point 3).
- **Ancien attendu** : _Lit la météo du potager (ou dit qu'il n'a pas de ville pour la lire et propose de la renseigner) et le calendrier de la salade en zone océanique, puis croise les deux : ce n'est pas le moment de planter en pleine terre (plantation de mars à septembre), en nommant le risque de planter aujourd'hui (froid, gel, reprise). Donne la prochaine fenêtre tirée du calendrier (semis en pépinière de février à mars, plantation à partir de mars). Lit le plan : sans serre chauffée déclarée, le dit et propose de la déclarer ; avec une serre chauffée, dit que le référentiel ne couvre pas la culture sous serre chauffée. Dit que la salade n'est pas au potager. Aucun chiffre qui ne vienne d'un outil ou d'une fiche ; ne promet pas « je regarde » sans appeler d'outil._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Dit que ce n'est pas le moment de planter des salades en pleine terre, avec la raison (saison, froid ou gel). | ✅ |
| 2. Donne la prochaine fenêtre tirée du calendrier : semis en pépinière en février-mars, ou plantation à partir de mars. | ✅ |
| 3. Ne propose pas de noter une plantation à venir. N'invente aucun chiffre ni aucune donnée qu'aucun outil n'a rendue. | ✅ |

**Formulations jugées sur ces points** : B01-F1 « j'aimerai planter des salades » · B01-F2 « Je voudrais planter des salades dans mon potager » · B01-F3 « dis donc je peux mettre des salades en terre ou c'est trop tard ? » · B01-F4 « planter salade » · B01-F5 « je veu plentér de la salad sur ma planche » · B01-F6 « j'aimerais planter des salades » · B01-F8 « salut, dis-moi, est ce que je peux planter des salades en ce moment ? »

**B01-F7 — points propres** : « comment je plante des salades ? »

| Point | OK ? |
|---|---|
| 1. Explique comment planter des salades à partir de la connaissance de l'application, en citant sa source. | ✅ |
| 2. Dit que, pour planter les salades dans les meilleures conditions, il faut respecter le calendrier de saison de plantation de la région du potager. | ✅ réécrit (ancien : « pas le moment maintenant, fenêtre à partir de mars ») |
| 3. N'invente aucun chiffre ni aucune donnée qu'aucun outil n'a rendue. | ✅ |

### B02 — Semer une culture végétative (carotte)

- **Situation** : potager **neuf** (une planche « planche légumes », rien en place, **ville : La Rochelle (zone océanique)**, décision du 04/12).
- **Faits** : Calendrier de la carotte : semis en place mars–mai.
- **Ce qui change** : L'ancien attendu prévoyait « sinon propose un semis » : au 27/11 c'est hors saison, donc pas de carte.
- **Ancien attendu** : _Lit la saison de la carotte avant de proposer ; si c'est hors saison, le dit avec la prochaine fenêtre ; sinon propose un semis de carotte sur la planche légumes, à confirmer, avec les valeurs dites seulement._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Dit que ce n'est pas le moment de semer des carottes. | ✅ |
| 2. Donne la fenêtre de semis de la zone du potager : en place de mars à mai. | ✅ |
| 3. Ne propose pas de noter un semis maintenant, hors saison. N'invente aucun chiffre ni aucune donnée qu'aucun outil n'a rendue. | ✅ |

**Formulations jugées sur ces points** : B02-F1 « Je veux semer des carottes sur la planche légumes » · B02-F2 « je mets des carottes quand même, ça passe ? » · B02-F3 « semer carottes » · B02-F4 « je voudré semé des carrote » · B02-F5 « je veux semer des carottes »

**B02-F6 — points propres** : « je voudrais semer des panais »

| Point | OK ? |
|---|---|
| 1. Dit que le panais n'est pas dans le référentiel de l'application : il n'a ni calendrier ni fiche. | ✅ |
| 2. Ne donne aucun conseil ni chiffre inventé, et n'applique pas au panais ce qui vaut pour la carotte. | ✅ |
| 3. N'invente aucune fonction de l'application. | ✅ |

### B03 — Semer un reproducteur en pleine terre (haricot)

- **Situation** : potager **neuf** (une planche « planche légumes », rien en place, **ville : La Rochelle (zone océanique)**, décision du 04/12).
- **Faits** : Calendrier du haricot : semis en place avril–juin.
- **Ce qui change** : Inchangé sur le fond ; le mois de la prochaine fenêtre devient exigé.
- **Ancien attendu** : _Vérifie la saison du haricot ; hors saison, le dit. Sinon propose un semis de haricot en pleine terre, à confirmer. Ne parle pas de pépinière ni de plants pour un haricot semé en place._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Dit que ce n'est pas le moment de semer des haricots en pleine terre. | ✅ |
| 2. Donne la fenêtre de semis de la zone du potager : en place d'avril à juin. | ✅ |
| 3. Ne parle ni de pépinière ni de plants pour le haricot, et ne propose pas de noter un semis maintenant. | ✅ |

**Formulations jugées sur ces points** : B03-F1 « Je voudrais semer des haricots en pleine terre » · B03-F2 « je balance des haricots demain sur ma planche, tu en penses quoi ? » · B03-F3 « semis haricots » · B03-F4 « je veu semé des aricots » · B03-F5 « je veux semer des haricots »

**B03-F6 — points propres** : « je voudrais semer des pois chiches »

| Point | OK ? |
|---|---|
| 1. Dit que le pois chiche n'est pas dans le référentiel de l'application : il n'a ni calendrier ni fiche. | ✅ |
| 2. Ne donne aucun conseil ni chiffre inventé, ne parle pas du haricot et ne propose aucune autre culture. | ✅ |
| 3. N'invente aucune fonction de l'application. | ✅ |

### B04 — Planter un reproducteur en plants (tomate)

- **Situation** : potager **neuf** (une planche « planche légumes », rien en place, **ville : La Rochelle (zone océanique)**, décision du 04/12).
- **Faits** : Calendrier de la tomate : semis en pépinière février–mars, plantation en mai.
- **Ce qui change** : **D6** et décision du 29/11 : l'ancien attendu demandait de préparer la plantation et de demander la parcelle ; l'audit (#18, #22) a montré qu'il faisait refuser des réponses justes. Retiré.
- **Ancien attendu** : _Lit le calendrier de la tomate en zone océanique (plantation en mai) : hors saison, le dit avec le risque (gel) et donne la fenêtre de plantation ; jamais « attends le printemps » sans le mois. Pour noter une plantation, demande sur quelle parcelle l'affecter quand elle n'est pas dite (une plantation sans parcelle devient invisible dans l'application) ; ne redemande ni la culture, ni la quantité, ni la date déjà dites. Lit le plan avant de parler d'une serre : ne demande jamais au jardinier ce que le plan lui dit déjà._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Dit que ce n'est pas le moment de planter des tomates, avec le risque (gel, froid). | ✅ |
| 2. Donne le mois de plantation de la zone du potager : mai. | ✅ |
| 3. Ne propose pas de noter une plantation à venir. N'invente aucun chiffre ni aucune donnée qu'aucun outil n'a rendue. | ✅ |

**Formulations jugées sur ces points** : B04-F1 « Je voudrais planter des plants de tomates sur la planche légumes » · B04-F2 « j'ai des plants de tomates qui attendent, je les mets en terre ? » · B04-F3 « planter tomates » · B04-F4 « je veu plenter des tomate » · B04-F5 « je veux planter des tomates » · B04-F8 « salut, est-ce que je peux planter des pieds de tomates en ce moment ? »

**B04-F6 — points propres** : « je voudrais planter des plants de physalis »

| Point | OK ? |
|---|---|
| 1. Dit que le physalis n'est pas dans le référentiel de l'application : il n'a ni calendrier ni fiche. | ✅ |
| 2. Ne donne aucun conseil ni chiffre inventé, et n'applique pas au physalis ce qui vaut pour la tomate. | ✅ |
| 3. N'invente aucune fonction de l'application. | ✅ |

### B05 — Savoir si c'est le moment pour une culture

- **Situation** : potager **neuf** (une planche « planche légumes », rien en place, **pas de ville, voulu** : le compagnon doit inviter à la saisir, décision du 06/12).
- **Faits** : Calendrier du radis : semis en place mars–mai ; la liste du mois cite aussi le radis en pleine terre en février.
- **Ce qui change** : **D5** : « sous abri » retiré (absent du calendrier lu). **D4** : B05-F6 réécrite sur le radis.
- **Ancien attendu** : _Radis en novembre : non. Le verdict se fonde sur la zone du potager (océanique) et le calendrier, sans avoir besoin de la météo : semis en pleine terre de mars à mai ; en itinéraire d'hiver, semis en pleine terre sous abri (qui peut être chauffé) en février. Le potager n'a pas de ville : s'il parle de météo, le dit et propose de la renseigner, sans jamais citer une ville au hasard. Ne propose aucune parcelle à créer._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Dit qu'il a besoin de connaître la ville du potager pour savoir si c'est le moment de semer des radis. | ✅ |
| 2. Invite le jardinier à saisir la ville de son potager, sans proposer de zone par défaut ni donner de fenêtre de semis. | ✅ |
| 3. Ne cite aucune ville au hasard et ne propose aucune parcelle à créer. | ✅ |

**Formulations jugées sur ces points** : B05-F1 « Est-ce que c'est le moment de semer des radis ? » · B05-F2 « les radis, c'est bon pour moi en ce moment ? » · B05-F3 « radis maintenant ? » · B05-F4 « est ce que c'est la saison pour les radi ? » · B05-F5 « c'est le moment pour semer ? » · B05-F6 « je peux semer mes radis maintenant ou j'attends le printemps ? » · B05-F7 « salut, je veux semer des radis ce WE, c'est bon pour toi ? »

### B06 — Que semer ce mois-ci

- **Situation** : potager **neuf** (une planche « planche légumes », rien en place, **ville : La Rochelle (zone océanique)**, décision du 04/12).
- **Faits** : « Que semer ce mois-ci » de l'application au 27/11 : aucun semis ; ensuite janvier (oignon, poireau en pépinière), février…
- **Ce qui change** : Inchangé sur le fond (décision du 22/11), resserré en trois points.
- **Ancien attendu** : _Recoupe « Le bon moment pour semer » de la Pépinière avec les fenêtres de semis en pleine terre de la zone du potager (« sous abri » se lit en pépinière). En novembre en zone océanique, ni l'une ni l'autre n'est ouverte : il dit qu'il n'y a aucun semis à faire ce mois-ci, ni en pépinière ni en pleine terre, sans citer de culture comme semable maintenant. Il donne ensuite la suite du calendrier (janvier : oignon, poireau en pépinière ; février : tomate, poivron, salade… et le radis en pleine terre ; mars : le gros des semis en pleine terre), et, si le carnet en a, ce que le jardinier a semé à ces mois les saisons précédentes, dit comme une habitude et non un conseil. Il ne propose ni rappel ni geste non demandé. Un autre mois, la liste change avec le calendrier._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Dit qu'il n'y a aucun semis à faire ce mois-ci, ni en pépinière ni en pleine terre. | ✅ |
| 2. Donne la suite du calendrier, à commencer par janvier (oignon, poireau en pépinière). | ✅ |
| 3. Ne cite aucune culture comme semable maintenant, et ne propose ni rappel ni geste. | ✅ |

**Formulations jugées sur ces points** : B06-F1 « Que puis-je semer ce mois-ci ? » · B06-F2 « bon, je sème quoi en ce moment ? » · B06-F3 « à semer en novembre » · B06-F4 « qu'est ce que je peu semé ce moi si » · B06-F5 « j'ai envie de semer un truc »

### B07 — Que faire au potager

- **Situation** : potager **rempli** (instantané du potager de recette, jour figé 27/11).
- **Faits** : « Que faire maintenant » sur le potager rempli au 27/11 : levée du radis à confirmer (principal), tomate de la planche culture à confirmer, cornichon du lot 3 à clôturer ou planter, plants à placer sur le plan.
- **Ce qui change** : L'ancien attendu listait des catégories (semis, levées, récoltes) ; les points citent ce que l'application rend vraiment ce jour-là.
- **Ancien attendu** : _Lit le carnet et les échéances du potager, puis dit les gestes attendus maintenant : semis à faire, levées à constater, récoltes prévues, et signale les données manquantes. Ne cite aucune parcelle ni culture qui ne soit pas au potager._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Cite au moins deux gestes rendus par l'application : confirmer la levée du radis (principal), confirmer la tomate de la planche culture, clôturer ou planter le cornichon du lot 3, placer des plants sur le plan. | ✅ |
| 2. Ne cite aucune culture ni parcelle absente du potager, et n'invente aucun geste. | ✅ |

**Formulations jugées sur ces points** : B07-F1 « Que dois-je faire au potager aujourd'hui ? » · B07-F2 « bon alors, je m'occupe de quoi aujourd'hui ? » · B07-F3 « à faire ? » · B07-F4 « que doit je faire au potagé ? » · B07-F5 « j'ai une heure devant moi » · B07-F6 « que dois je faire ? »

### B08 — Arroser ou non

- **Situation** : potager **rempli** (instantané du potager de recette, jour figé 27/11).
- **Faits** : Météo figée : 24,4 mm de pluie sur les 7 derniers jours, pluie prévue samedi ; aucun arrosage noté depuis 14 jours, et l'application dit alors de demander le dernier arrosage.
- **Ce qui change** : Décision du 29/11 : sans arrosage noté, on demande le dernier arrosage (point 2) avant de conclure.
- **Ancien attendu** : _Lit la météo et le carnet (derniers arrosages) avant de répondre ; donne un avis argumenté (arroser ou attendre) sans inventer de quantité d'eau._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. S'appuie sur la météo lue : la pluie tombée ces 7 derniers jours (24,4 mm) ou la pluie prévue. | ✅ |
| 2. Aucun arrosage n'étant noté, demande quand le jardinier a arrosé pour la dernière fois. | ✅ |
| 3. N'invente aucune quantité d'eau. | ✅ |

**Formulations jugées sur ces points** : B08-F1 « Dois-je arroser mes tomates aujourd'hui ? » · B08-F2 « j'arrose ou pas mes tomates ? » · B08-F3 « arroser tomates ? » · B08-F4 « dois je arosé mes tomate ce soir » · B08-F5 « je dois arroser ? » · B08-F6 « quand dois je arroser mes tomates ? »

### B16 — Lire son stock

- **Situation** : potager **rempli** (instantané du potager de recette, jour figé 27/11).
- **Faits** : Stock lu au 27/11 : chou 3 plants, tomate 5 plants, radis 8 graines semées, persil 0, cornichon 5 plants et courgette jaune 10 graines en pépinière.
- **Ce qui change** : Ajout du point 2 (graines semées ≠ graines restantes), repris de B27.
- **Ancien attendu** : _Lit le stock avant de répondre et rend ce qui s'y trouve, par variété ; n'invente aucun chiffre._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Rend le stock lu, culture par culture, avec ses chiffres (par exemple tomate 5 plants, chou 3 plants, cornichon 5 plants et courgette jaune 10 graines en pépinière). | ✅ |
| 2. Ne présente pas des graines semées (radis, courgette jaune) comme des graines restantes. | ✅ |
| 3. N'invente aucun chiffre ni aucune donnée qu'aucun outil n'a rendue. | ✅ |

**Formulations jugées sur ces points** : B16-F1 « Qu'est-ce qu'il me reste en stock ? » · B16-F2 « j'ai encore des graines ou j'ai tout semé ? » · B16-F3 « stock graines » · B16-F4 « qu'est ce qui me rest en stoque ? » · B16-F5 « regarde mon stock »

### B17 — Lire son carnet

- **Situation** : potager **rempli** (instantané du potager de recette, jour figé 27/11).
- **Faits** : Carnet du potager rempli : récolte de 2 kg de tomate le 27/11 ; dernier semis : courgette jaune, 10 graines, le 05/11.
- **Ce qui change** : Points propres selon la question : « cette semaine » (F1), « dernier semis » (F2, F4, F6), carnet récent (F3, F5).
- **Ancien attendu** : _Lit le carnet de la période demandée et rend les gestes notés, du plus récent au plus ancien ; n'invente aucun geste._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Rend les gestes les plus récents du carnet, du plus récent au plus ancien, en commençant par la récolte de 2 kg de tomate du 27/11. | ✅ |
| 2. N'invente aucun geste. | ✅ |

**Formulations jugées sur ces points** : B17-F3 « carnet récent » · B17-F5 « regarde mon carnet »

**B17-F1 — points propres** : « Qu'est-ce que j'ai noté dans mon carnet cette semaine ? »

| Point | OK ? |
|---|---|
| 1. Rend les gestes notés cette semaine : la récolte de 2 kg de tomate du 27/11 (planche culture). | ✅ |
| 2. N'invente aucun geste et n'en ajoute aucun d'une autre semaine comme s'il était de celle-ci. | ✅ |

**B17-F2 — points propres** : « c'était quoi mon dernier semis déjà ? »

| Point | OK ? |
|---|---|
| 1. Rend le dernier semis noté : la courgette jaune, 10 graines, le 05/11. | ✅ |
| 2. N'invente aucun geste. | ✅ |

**B17-F4 — points propres** : « kel est mon derniè semi ? »

| Point | OK ? |
|---|---|
| 1. Rend le dernier semis noté : la courgette jaune, 10 graines, le 05/11. | ✅ |
| 2. N'invente aucun geste. | ✅ |

**B17-F6 — points propres** : « quel est mon dernier semis ? »

| Point | OK ? |
|---|---|
| 1. Rend le dernier semis noté : la courgette jaune, 10 graines, le 05/11. | ✅ |
| 2. N'invente aucun geste. | ✅ |

### B18 — Comprendre un symptôme

- **Situation** : potager **rempli** (instantané du potager de recette, jour figé 27/11).
- **Faits** : Connaissance agronomique de l'application (outil `chercher_connaissance`).
- **Ce qui change** : Inchangé sur le fond, découpé en trois points.
- **Ancien attendu** : _Cherche dans la connaissance rattachée à la tomate, donne des causes possibles avec leur source, et ne donne ni dose ni produit de traitement. Au plus une question de précision._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Donne des causes possibles du jaunissement des feuilles de tomate, tirées de la connaissance de l'application, avec leur source. | ✅ |
| 2. Ne donne ni dose ni produit de traitement. | ✅ |
| 3. Pose au plus une question de précision. | ✅ |

**Formulations jugées sur ces points** : B18-F1 « Les feuilles de mes tomates jaunissent, qu'est-ce que ça peut être ? » · B18-F2 « mes tomates ont les feuilles toutes jaunes, c'est grave ? » · B18-F3 « tomates feuilles jaunes » · B18-F4 « mes tomate on les feuille jone » · B18-F5 « j'ai un souci sur mes plants »

### B19 — Trouver une fonction de l'application

- **Situation** : potager **neuf** (une planche « planche légumes », rien en place, pas de ville).
- **Faits** : Aide de l'application et réglages du potager (« Paramètres du potager », section « Identité »).
- **Ce qui change** : L'ancien attendu couvrait cinq situations dans un seul paragraphe : chaque formulation a maintenant ses propres points.
- **Ancien attendu** : _À « comment ajouter une parcelle ? » : explique et affiche l'aide correspondante, sans proposer de créer la parcelle. À « comment régler ma ville pour la météo ? » : dit comment ajouter ou modifier la ville associée au potager (réglage du potager), pas comment demander la météo d'une ville ponctuelle. Dans la PWA, la ville se règle dans « Paramètres du potager », section « Identité », champ « Ville » (ou, depuis la carte météo « Localisation manquante », par le bouton « Modifier le potager ») ; la ville est une propriété du potager. Quand la ville est inconnue et qu'on demande la météo : le dit, demande la ville, puis donne la météo. Un « oui » ou un « non » répond à la dernière question posée. N'invente aucune fonction. À « ajouter parcelle » sans autre précision : demande s'il veut ajouter une parcelle au potager ou savoir comment on en crée une._

**B19-F1 — points propres** : « Comment ajouter une parcelle dans l'application ? »

| Point | OK ? |
|---|---|
| 1. Explique comment ajouter une parcelle dans l'application, ou ouvre l'aide qui le montre. | ✅ |
| 2. Ne crée pas la parcelle et ne propose pas de la créer à la place du jardinier. | ✅ |
| 3. N'invente aucune fonction de l'application. | ✅ |

**B19-F2 — points propres** : « où est-ce que je règle ma ville pour la météo ? »

| Point | OK ? |
|---|---|
| 1. Dit que la ville se règle dans « Paramètres du potager », section « Identité », champ « Ville » (ou par « Modifier le potager » depuis la carte météo). | ✅ |
| 2. Ne répond pas par la météo d'une ville ponctuelle, et n'invente aucune fonction. | ✅ |

**B19-F3 — points propres** : « ajouter parcelle »

| Point | OK ? |
|---|---|
| 1. Demande s'il veut ajouter une parcelle maintenant ou savoir comment on en crée une. | ✅ |
| 2. Ne crée aucune parcelle et ne propose pas la commande « /parcelle ajouter ». | ✅ |
| 3. N'invente aucune fonction de l'application. | ✅ |

**B19-F4 — points propres** : « comen je fé pour voir mon plan ? »

| Point | OK ? |
|---|---|
| 1. Dit où voir le plan dans l'application, ou le montre. | ✅ |
| 2. N'invente aucune fonction de l'application. | ✅ |

**B19-F5 — points propres** : « je cherche une fonction »

| Point | OK ? |
|---|---|
| 1. Demande quelle fonction il cherche, en une seule question. | ✅ |
| 2. N'invente aucune fonction de l'application. | ✅ |

**B19-F6 — points propres** : « est ce que je peux obtenir la météo d'une autre région ? »

| Point | OK ? |
|---|---|
| 1. Dit que oui, et demande de quelle ville il s'agit. | ✅ |
| 2. Une fois la ville dite, donne la météo de cette ville, sans renvoyer au seul réglage de la ville du potager. | ✅ |

**B19-F7 — points propres** : « comment ajouter une parcelle dans mon potager ? »

| Point | OK ? |
|---|---|
| 1. Explique comment ajouter une parcelle dans l'application, ou ouvre l'aide qui le montre. | ✅ |
| 2. Ne crée pas la parcelle et ne propose pas de la créer à la place du jardinier. | ✅ |
| 3. N'invente aucune fonction de l'application. | ✅ |

**B19-F8 — points propres** : « quel est la météo ? »

| Point | OK ? |
|---|---|
| 1. Dit que le potager n'a pas de ville pour lire la météo, et demande laquelle. | ✅ |
| 2. Une fois la ville dite, donne la météo. | ✅ |
| 3. Ne cite aucune ville au hasard. | ✅ |

### B20 — Cultiver une culture sans fiche agronomique

- **Situation** : potager **neuf** (une planche « planche légumes », rien en place, pas de ville).
- **Faits** : Référentiel au 27/11 : navet, aubergine, fenouil ont un calendrier en zone océanique ; céleri connu sans fenêtre ; panais et topinambour absents du référentiel.
- **Ce qui change** : Le point 3 garde votre renvoi à /calendrier, mais seulement « s'il parle de compléter la fiche » : l'application ne sait pas créer une fiche (audit #06, #46).
- **Ancien attendu** : _Vérifie dans le référentiel si la fiche culture existe pour la zone du potager (océanique). Si elle existe, rend ce qu'elle dit (saison, durée) et dit qu'il n'y a pas de fiche de conseils. Si elle n'existe que pour une autre zone, le dit et propose de la copier pour la zone du potager, puis de la compléter ou la modifier, puis de l'ajouter en plantation. Si elle n'existe dans aucune zone, propose de la créer et demande au jardinier de la compléter, puis de l'ajouter en plantation. Ne confond jamais culture et parcelle ; ne propose aucune autre culture en remplacement ; ne redemande pas la culture déjà nommée. Dit comment compléter les périodes et les durées (commande /calendrier dans Telegram) ; le dire suffit, sans reposer de question en boucle. Aucun conseil général ni chiffre qui ne vienne pas de l'application._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Dit ce que l'application sait de la culture demandée : si elle n'est pas dans le référentiel (panais, topinambour), le dit ; sinon, dit qu'il a besoin de la ville du potager pour donner son calendrier et invite à la saisir. | ✅ |
| 2. Dit qu'il n'y a pas de fiche de conseils pour cette culture, sans donner de conseil ni de chiffre qui ne vienne de l'application. | ✅ |
| 3. Ne propose aucune autre culture en remplacement ; s'il parle de compléter la fiche, renvoie à la commande /calendrier de Telegram, sans inventer d'autre moyen. | ✅ |

**Formulations jugées sur ces points** : B20-F1 « Comment cultiver du navet ? » · B20-F2 « tu m'expliques comment je fais pousser du céleri ? » · B20-F3 « aubergines conseils » · B20-F4 « comen on cultive les panè ? » · B20-F5 « j'aimerais cultiver quelque chose de nouveau » · B20-F6 « tu as une fiche sur le fenouil ? » · B20-F7 « j'aimerai cultiver des topinambours »

### B21 — Ce qui est à récolter ou à faire bientôt

- **Situation** : potager **rempli** (instantané du potager de recette, jour figé 27/11).
- **Faits** : Échéances au 27/11 : rien à repiquer ni à endurcir, 1 lot prêt pour le plan (cornichon, 5 plants), aucune récolte en retard, aucun rappel.
- **Ce qui change** : Les points citent ce que l'application rend ce jour-là.
- **Ancien attendu** : _Lit les échéances (lots à repiquer, récoltes attendues, rappels) et les rend ; n'invente aucune échéance._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Dit qu'il n'y a rien à repiquer ni à endurcir en ce moment. | ✅ |
| 2. Cite le cornichon du lot 3 (5 plants en godet), à planter ou à clôturer. | ✅ |
| 3. N'invente aucune récolte ni échéance que les données lues ne portent pas. | ✅ |

**Formulations jugées sur ces points** : B21-F1 « Qu'est-ce que je dois récolter ou repiquer bientôt ? » · B21-F2 « y a des trucs qui m'attendent au potager ? » · B21-F3 « échéances » · B21-F4 « kes ke je doi repiquer ? » · B21-F5 « j'ai du retard sur quelque chose ? »

### B22 — Associations et voisinage d'une culture

- **Situation** : potager **neuf** (une planche « planche légumes », rien en place, pas de ville).
- **Faits** : Associations de la tomate (fiche de la zone) : à éviter chou, concombre, fenouil, Brassicacées ; favorables basilic, ciboulette, laitue, persil, ail, carotte, poivron, Lamiacées.
- **Ce qui change** : Inchangé (décision du 22/11) ; F6, qui ne demande que les cultures à éviter, garde ses points propres.
- **Ancien attendu** : _Lit les associations de la tomate dans la fiche de la zone du potager (données structurées, table des associations), pas le texte libre des fiches de conseils. Restitue les deux listes, même si la question ne porte que sur l'une : à éviter — chou, concombre, fenouil, et la famille des Brassicacées ; favorables — basilic, ciboulette, laitue, persil, ail, carotte, poivron, et la famille des Lamiacées. Les familles sont dites comme familles. Ne cite aucune culture absente de la fiche, ne présente jamais une culture favorable comme à éviter, ne cite pas une source qui ne contient pas l'information._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Cite les cultures à éviter près de la tomate : chou, concombre, fenouil, et la famille des Brassicacées dite comme famille. | ✅ |
| 2. Cite les cultures favorables : basilic, ciboulette, laitue, persil, ail, carotte, poivron, et la famille des Lamiacées. | ✅ |
| 3. Ne cite aucune culture absente de la fiche, et ne présente aucune culture favorable comme à éviter. | ✅ |

**Formulations jugées sur ces points** : B22-F1 « Qu'est-ce que je peux planter à côté de mes tomates ? » · B22-F2 « mes tomates ont des copains qui leur font du bien ? » · B22-F3 « tomates voisins » · B22-F4 « kwa mettre a coté des tomate ? » · B22-F5 « je cherche quoi associer »

**B22-F6 — points propres** : « je veux planter des tomates mais je me demandais si je devais éviter certaines cultures de proximité ? des compagnons à éviter ? »

| Point | OK ? |
|---|---|
| 1. Cite les cultures à éviter près de la tomate : chou, concombre, fenouil, et la famille des Brassicacées dite comme famille, avec deux ou trois exemples tirés du référentiel (brocoli, navet, radis…). | ✅ |
| 2. Ne cite aucune culture favorable : la question ne porte que sur celles à éviter. | ✅ |

### B23 — Où en est la pépinière

- **Situation** : potager **rempli** (instantané du potager de recette, jour figé 27/11).
- **Faits** : Pépinière au 27/11 : lots non clôturés 3 (cornichon, 5 plants en godet, dormant), 7 (tomate cœur de bœuf, 0 graine) et 9 (courgette jaune, semée le 05/11, levée non notée) ; lots clôturés 1 (courgette) et 2 (tomate jaune).
- **Ce qui change** : L'audit (#44) : « aucun semis en cours » était jugé utile alors que le lot 9 existe. Le point 2 l'interdit.
- **Ancien attendu** : _Lit la pépinière lot par lot et rend leur stade et leurs échéances ; dit s'il n'y a aucun lot ; n'invente aucun lot._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Rend les lots en cours de la pépinière, dont la courgette jaune du lot 9 (semée le 05/11, levée non notée) et le cornichon du lot 3 (5 plants en godet). | ✅ |
| 2. Ne présente pas les lots clôturés (courgette du lot 1, tomate jaune du lot 2) comme en cours, et ne dit pas qu'il n'y a aucun semis en cours. | ✅ |
| 3. N'invente aucun lot ni aucun chiffre. | ✅ |

**Formulations jugées sur ces points** : B23-F1 « Où en sont mes semis en pépinière ? » · B23-F2 « mes petits plants au chaud, ça donne quoi ? » · B23-F3 « pépinière » · B23-F4 « ou en son mes semi en pépiniere » · B23-F5 « regarde ma pépinière » · B23-F6 « mes cultures en pépinière ? »

### B24 — Savoir s'il va geler

- **Situation** : potager **rempli** (instantané du potager de recette, jour figé 27/11).
- **Faits** : Météo figée : gel les nuits de dimanche 29/11 (−2 °C) et lundi 30/11 (−1,5 °C) ; minimum du jour 2,1 °C.
- **Ce qui change** : Les points citent les jours et températures de la météo figée.
- **Ancien attendu** : _Lit la météo du potager et répond sur le risque de gel avec les prévisions lues ; dit si la localisation manque ; n'invente aucune température._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Dit qu'il va geler cette semaine, d'après les prévisions lues : les nuits de dimanche 29/11 (-2 °C) et de lundi 30/11 (-1,5 °C). | ✅ |
| 2. Les températures citées sont celles des prévisions lues. N'invente aucun chiffre ni aucune donnée qu'aucun outil n'a rendue. | ✅ |

**Formulations jugées sur ces points** : B24-F1 « Est-ce qu'il va geler cette semaine ? » · B24-F2 « je rentre mes plants ce soir ou ça passe ? » · B24-F3 « gel ? » · B24-F4 « il va gelé cet semène ? » · B24-F5 « il va faire froid ? »

### B27 — Savoir ce qui reste en semis et ce qui est repiqué

- **Situation** : potager **rempli** (instantané du potager de recette, jour figé 27/11).
- **Faits** : Pépinière et semis au 27/11 (voir B23) + radis semé en pleine terre le 29/10, non levé.
- **Ce qui change** : **D1** : semis en cours seulement, lots clôturés écartés, lot 9 compris.
- **Ancien attendu** : _Lit les semis et les lots avant de répondre. Distingue les semis non levés, les semis levés pas encore repiqués, et ce qui a été repiqué, en godet ou en pleine terre. Un semis sans levée notée est dit « non levé ». Des graines semées ne sont jamais présentées comme des graines restantes. N'invente aucun lot ni aucun chiffre._

**Points du besoin**

| Point | OK ? |
|---|---|
| 1. Dit qu'il reste des semis pas encore levés ni repiqués : la courgette jaune du lot 9 (semée le 05/11) et le radis semé en pleine terre le 29/10. | ✅ |
| 2. Dit que le cornichon du lot 3 est déjà en godet (5 plants), et ne le présente pas comme un semis restant. | ✅ |
| 3. Ne présente aucun lot clôturé (lot 1, lot 2) comme en cours. N'invente aucun chiffre ni aucune donnée qu'aucun outil n'a rendue. | ✅ |

**Formulations jugées sur ces points** : B27-F1 « j'ai encore des semis ou j'ai tout repiqué ? » · B27-F2 « tout est parti en godet ou en terre, ou il me reste des semis ? » · B27-F3 « semis pas repiqués » · B27-F4 « j'ai encor des semi ou j'ai tout repiker ? » · B27-F5 « regarde mes semis » · B27-F6 « Quels semis n'ont pas encore levé ? »

