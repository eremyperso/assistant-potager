---
titre: La pépinière, lot de semis par lot de semis
famille: doc_app
source: Guide de l'Assistant Potager
niveau_confiance: verifie
domaines_aide: semis ; godet ; lot
type: semis
index_terms:
  - "lot de semis"
  - "état de germination"
  - "graines en germination"
---

# La pépinière, lot de semis par lot de semis

## Ce qu'est un lot de semis

**Intention :** comprendre
**On parle aussi de :** lot ; barquette ; série ; semis du jour ; regroupement par date

Chaque semis fait à couvert forme un lot à lui seul, identifié par sa date. Deux semis de la même culture faits à deux jours d'écart restent donc deux lots distincts, jamais fondus en une seule ligne : c'est ce qui permet de voir lequel a levé et lequel se fait attendre. La pépinière se lit ainsi lot par lot, avec pour chacun sa date, sa culture, sa variété, le nombre de graines de départ et ce qu'il en reste.

## Savoir combien de graines d'un lot n'ont pas encore levé

**Intention :** diagnostic
**On parle aussi de :** graines restantes ; en germination ; pas encore levé ; reste à repiquer ; lot en cours

La différence entre les graines semées et celles déjà repiquées donne ce qui est encore en train de lever. Trois états sont possibles pour un lot : en cours, quand des graines restent à lever et que les repiquages ont été déclarés complètement ; clos, quand tout a été soldé, ou quand vous avez déclaré la levée terminée ; indéterminé, quand un repiquage n'a pas dit de combien de graines il venait. L'état indéterminé n'est jamais présenté comme un lot en cours : une information manquante ne se transforme pas en attente prometteuse.

## Un lot qui affiche plus de plants que de graines

**Intention :** diagnostic
**On parle aussi de :** taux de germination impossible ; plus de cent pour cent ; incohérence ; erreur de saisie

Obtenir plus de plants qu'il n'a été semé de graines est impossible au jardin : quand cela s'affiche, c'est une saisie qui se contredit, et l'assistant le signale au lieu de rogner discrètement les chiffres. Les valeurs sont montrées telles qu'elles ont été saisies, accompagnées de la mention d'incohérence, pour que le geste fautif puisse être retrouvé et corrigé dans le journal.

## Des godets qui ne sont rattachés à aucun semis

**Intention :** diagnostic
**On parle aussi de :** godets orphelins ; plants achetés ; sans semis d'origine ; lot à part

Des plants mis en godet sans qu'aucun semis de la pépinière ne leur soit rattaché — parce qu'ils ont été achetés, donnés, ou repiqués sans qu'on précise leur origine — sont regroupés dans un lot à part, par culture et par variété. Ce lot se comporte comme les autres pour la plantation, mais n'affiche ni date de semis ni taux de réussite, faute d'un point de départ connu.

## Retrouver un lot par son numéro, l'écrire sur l'étiquette

**Intention :** procédure
**On parle aussi de :** numéro de lot ; liste des lots ; mes lots ; numéro oublié ; lot 128 ; étiquette de la barquette ; écrire au crayon ; aller au lot ; retrouver un lot

Chaque semis en pépinière reçoit un numéro court à l'enregistrement : le premier lot de votre potager porte le numéro 1, le suivant le 2, et ainsi de suite, sans jamais reprendre un numéro déjà donné, même si vous supprimez un semis. Vous pouvez l'écrire au crayon sur l'étiquette de la barquette, puis dire « levée du lot 128 : 40 » plutôt que de chercher parmi vos semis de choux. Le numéro est propre à votre potager : le lot 5 d'un autre potager n'est pas le vôtre, et il ne se retrouve jamais depuis le vôtre.

Pour retrouver un numéro oublié, tapez `/lot` sans rien ajouter (ou dites « mes lots ») : l'assistant liste vos lots, les plus récents d'abord, 15 au plus, avec pour chacun son numéro, sa culture, sa date de semis, son emplacement et ce qui reste. Un lot épuisé est marqué ⚪ et les autres 🟢. `/lot tomate` ne garde que les lots de tomate, ce qui permet de remonter plus loin quand vous en avez beaucoup. Les godets sans semis rattaché n'ont pas de numéro et n'y figurent pas.

Pour retrouver un lot : tapez `/lot 128` (ou demandez « où en est le lot 128 ? ») et l'assistant répond tout de suite, sans réfléchir longuement : culture, variété, date de semis, emplacement, graines semées, plants obtenus et plants restants. Dans l'application, la carte de chaque lot affiche son numéro (« #128 »), et le champ « Aller au lot n° » de la Pépinière ouvre sa fiche. Un numéro qui n'existe pas dans votre potager est dit tel quel : « Aucun lot n° 128 dans ce potager ». Les godets sans semis rattaché n'ont pas de numéro, faute de semis.

Un semis corrigé de la pépinière vers la pleine terre garde son numéro mais quitte la liste des lots ; corrigé dans l'autre sens, il reçoit un numéro s'il n'en avait pas.

## Savoir où se trouve un lot

**Intention :** diagnostic
**On parle aussi de :** emplacement d'un lot ; dans quelle pépinière ; où sont mes godets ; lot réparti entre deux pépinières ; emplacement non renseigné

Chaque lot affiche son emplacement du moment : la pépinière et son type (chaude ou froide). L'assistant le lit dans cet ordre, et s'arrête au premier trouvé : le dernier déplacement que vous avez dit (« passé le lot 119 au châssis froid »), sinon la dernière mise en godet dont vous avez dit la pépinière, sinon la pépinière où le semis a été fait, sinon « emplacement non renseigné ». Un semis fait sans pépinière dite n'est donc jamais rattaché d'office à « la » pépinière, même s'il n'y en a qu'une. Le lot des godets sans semis rattaché prend l'emplacement de sa dernière mise en godet localisée, sinon il reste non renseigné. Avec une date de référence antérieure à une mise en godet ou à un déplacement, le lot est lu à l'emplacement qu'il avait alors. Le cycle de vie d'un lot, dans l'application, affiche chaque déplacement à sa date, avec la pépinière d'origine et celle de destination.

Un lot peut être **réparti** entre plusieurs pépinières : quand vous sortez une partie de ses godets (« passé 6 godets du lot 21 au châssis froid »), l'assistant sait que 6 godets sont au châssis et que les autres sont restés en serre, et il le recalcule à chaque déplacement, dans l'ordre des dates (avec une date de référence antérieure, la répartition est celle de ce jour-là). Les graines restées en barquette ne bougent qu'avec le lot entier. L'emplacement affiché en tête du lot reste la dernière pépinière où vous avez envoyé des godets ; le détail par pépinière est dans la fiche du lot et dans le parcours du plant. Ce détail ne change aucun total : vos plants restent comptés par culture et par variété.

Quand vous plantez, perdez ou vendez des godets d'un lot réparti sans dire d'où ils viennent, le compagnon vous le demande par boutons (« Serre (10) », « Châssis froid (6) ») ; un geste lancé depuis une étiquette de l'écran le sait déjà. Si un ancien geste ou une correction au Journal a retiré des godets sans dire d'où, l'assistant les retire d'abord de la dernière pépinière où le lot est allé, puis des autres, et marque la répartition du lot « à vérifier ».

**De quel lot part un plant.** Une plantation puise dans les godets qui existent au jour où elle est faite, le lot le plus ancien d'abord, après les plantations, ventes et pertes qui la précèdent. Un lot semé ensuite ne lui fournit rien. S'il manque des godets, la plantation est enregistrée quand même et vous êtes prévenu du nombre de plants sans lot : vérifiez alors vos mises en godet et vos ventes.

## Savoir ce qu'il y a à faire aujourd'hui dans la pépinière

**Intention :** procédure
**On parle aussi de :** que faire aujourd'hui ; onglet Parcours ; onglet Semer ; onglet Ma pépinière ; parcours du plant ; kanban de la pépinière ; colonnes en levée, en godet, endurcissement, prêt à sortir ; le bon moment pour semer ; à repiquer ; à endurcir ; prêts pour le plan ; à semer ; lots du plus urgent au plus calme ; échéance d'un lot ; action suggérée

Pour chaque lot, l'assistant calcule ce qu'il y a à faire et dans quel ordre. Il répond à quatre questions : quels lots sont **à repiquer**, lesquels sont **à endurcir**, quels plants sont **prêts pour le plan**, et quels légumes sont **à semer** (la fenêtre de votre zone est ouverte et aucun lot de ce légume n'est en cours). Chaque lot porte aussi une action suggérée, une seule : Repiquer, Noter la levée, Mettre en terre ou Clôturer. Les lots sont rangés du plus urgent au plus calme : d'abord les retards, du plus grand au plus petit, puis les échéances à venir, de la plus proche à la plus lointaine, puis les lots sans échéance, et tout en dernier les lots dormants. Le calcul est le même partout.

Dans l'application, « Ma pépinière » a **trois onglets** : **Parcours** (où en sont mes plants), **Semer · n** (le bon moment pour semer) et **Lots · n** (le registre de la saison). La Pépinière s'ouvre sur le **Parcours**, le tour de la serre et du châssis en un seul écran. Sur grand écran, c'est un tableau : une ligne par pépinière, dans l'ordre de vos parcelles, même vide, avec son type écrit (« pépinière chaude », « pépinière froide », « type non renseigné ») ; quatre colonnes, toujours dans le même ordre, **En levée**, **En godet**, **Endurcissement** et **Prêt à sortir**, chacune avec son motif et le nombre de ses étiquettes. Une dernière ligne « Sans emplacement » n'apparaît que si un lot n'a pas de pépinière connue. Chaque case contient les **étiquettes** des lots qui s'y trouvent (voir « Le parcours d'un plant »), de la plus pressée à la plus calme. Chaque lot y est une **carte** : l'emoji, le nom, « #57 », puis « variété · quantité · semé le 20 oct. », une **alerte orange** quand le lot est à régler (« Pas levé après 34 j », « Sans emplacement ») et la note que vous avez dite au semis, en écriture manuscrite ; les mentions « Durée ? » n'y figurent plus. Toucher la carte ouvre la fiche du lot, où se font les gestes (Repiquer, Noter la levée, Mettre en terre, Ranger, Clôturer). Une case vide dit « vide » ; la case « Prêt à sortir » vide dit le prochain départ.

Au-dessus, le **Mot de Gaston** du Parcours parle d'abord du lot dormant le plus ancien, avec « Voir le lot » (voir « Un lot dormant ») ; sans lot dormant, il dit les lots à régler (« 2 lots à régler : l'oignon blanc n'a pas levé après 34 jours, le chou-fleur attend un emplacement ») avec « Ranger le chou-fleur » et « Voir les lots ». Venu du plan en appuyant sur une pépinière, l'onglet ne montre que sa ligne ; la croix de la pastille la retire. L'onglet **Semer** reprend la bande « Le bon moment pour semer » en trois groupes : **Fenêtre ouverte** (une tuile par légume — fenêtre de semis ouverte, graines en stock, aucun lot de la culture en cours — avec « reste 7 j », la part de la fenêtre déjà passée, ses dates et le type de pépinière, vos variétés et le bouton « Semer »), **Fenêtre ouverte, mais rien à semer** (la culture et son motif : « Graines épuisées : à racheter » quand le stock de graines est connu et nul, « Un lot est déjà en cours (#59) ») et **Bientôt** (les prochaines ouvertures : « semis en pépinière à partir du 1er janv. — dans 45 j »). Un motif que l'application ne peut pas calculer n'est pas affiché.

Les gestes (Repiquer, Noter la levée, Mettre en terre, « Ranger dans… » pour un lot sans emplacement) se font depuis la fiche du lot, par votre compagnon, sans quitter l'application ni ouvrir Telegram. Sur téléphone, le Parcours montre **un stade à la fois** : on fait glisser l'écran de côté, des points suivent le défilement (le courant s'allonge, avec son libellé « En godet · 4 »), toucher un point y va, et les lots de la colonne sont groupés par emplacement (« SERRE CHAUDE · 2 »). Un membre en lecture seule voit tout, sans aucun bouton. Un lot dormant (sans geste depuis plus de 60 jours) n'est dans aucune des quatre colonnes : il est dans le bandeau « lots dormants », en tête du Parcours, et dans la colonne « À régler » de l'onglet Lots.

## Ce que veulent dire à repiquer, en retard, à endurcir et prêt pour le plan

**Intention :** comprendre
**On parle aussi de :** repiquage attendu ; en retard de repiquage ; endurcissement ; J+3 sur 7 ; pépinière froide ; mise en terre prévue ; fourchette de dates

Un lot est **à repiquer** tant qu'aucun de ses plants n'est repiqué : l'échéance est la date où vous avez semé, augmentée du temps que met ce légume avant son repiquage. C'est une fourchette, jamais une date unique : « repiquage attendu entre le 11 et le 13 septembre ». Avant la fourchette, le lot est « à venir » ; dedans, il est « à repiquer » ; après, il est « en retard », et le retard se compte depuis la fin de la fourchette. Un lot clôturé n'a plus d'échéance de repiquage. Un ancien semis noté sans quantité n'en a pas non plus : le lot demande de corriger ce semis dans le journal.

Un lot repiqué a une **mise en terre prévue**, elle aussi en fourchette. L'**endurcissement** est le compte à rebours de 7 jours qui précède le début de cette fourchette : « J+3 sur 7 » veut dire trois jours déjà écoulés, et le compteur ne dépasse jamais 7. En pépinière froide, le lot s'endurcit sur place : l'assistant écrit « en pépinière froide » et ne compte rien. Un lot que vous déplacez vers une pépinière froide commence son endurcissement au jour du déplacement ; une fois les 7 jours passés, il n'y a plus rien à compter et le lot reste « en pépinière froide ». Une pépinière dont le type n'est pas renseigné est traitée comme une pépinière chaude.

Des plants sont **prêts pour le plan** quand leur mise en terre prévue est atteinte, ou quand elle n'est pas connue : l'assistant compte alors des plants et, lorsque le plan les connaît, les rangs libres de chaque parcelle. Il ne dit rien de la place en mètres carrés.

## Un lot dormant : oublié depuis des semaines

**Intention :** diagnostic
**On parle aussi de :** lot dormant ; lot oublié ; plus de geste depuis longtemps ; clôturer un lot ; 60 jours sans geste ; plants oubliés

Un lot est **dormant** quand il reste des graines à lever ou des plants en pot, qu'aucun geste ne lui a été imputé depuis 60 jours, et que sa mise en terre prévue est dépassée ou inconnue. L'action suggérée est alors « Clôturer », et le lot passe en fin de liste. Un lot dont les plants attendent une mise en terre prévue qui n'est pas encore arrivée n'est jamais dormant, même si vous n'y avez pas touché depuis des mois : il attend, il n'est pas oublié. Un lot épuisé n'est pas dormant non plus. Pour le solder, voir « Clôturer un lot ». Quand vous demandez à votre compagnon où en sont vos semis, il termine sa réponse par la liste des lots dormants à mettre à jour, avec un lien pour les ouvrir.

Dans l'application, les lots dormants sont en tête du **Parcours**, dans un bandeau « 2 lots dormants » qui n'apparaît que s'il y en a. Il se replie avec « Masquer » et reste replié jusqu'à ce qu'un nouveau lot s'endorme. Chaque lot y a sa carte : culture et numéro, variété et date du semis, « Sans geste depuis 196 j », ce qui reste, la pépinière ou « Sans emplacement », et le dernier geste noté. La carte propose **Mettre en terre**, seulement s'il reste des godets, et **Clôturer**. « Mettre en terre » ouvre Gaston sur ce lot : il demande où, vous touchez une parcelle, et rien n'est noté avant « Confirmer ». « Clôturer » demande confirmation sur la carte elle-même, puis le lot passe dans « Terminés ». Après l'un ou l'autre, un message en bas de l'écran propose « Annuler » pendant quelques secondes. Un membre en lecture seule voit les cartes, sans bouton.

## Ouvrir la fiche d'un lot et y faire ses gestes

**Intention :** guide
**On parle aussi de :** fiche du lot ; ouvrir un lot ; lot sélectionné ; écran de terrain ; faire un geste depuis le lot ; repiquer depuis la fiche ; mettre en terre depuis la fiche

Appuyez sur un lot de la liste, tapez son numéro dans « Aller au lot n° », ou ouvrez l'adresse `/?vue=pepiniere&lot=128` (celle de l'étiquette) : la **fiche du lot** s'ouvre. Elle s'ouvre, depuis le Parcours comme depuis les Lots, au format de la fiche commune : dans le **panneau de droite** (400 pixels) sur ordinateur, en **feuille** sur téléphone. En haut : « Lot #57 · Oignon blanc », la variété et la quantité, le stade en puce, l'emplacement et son type, l'alerte éventuelle, les boutons **Noter** et **Voir au Parcours**, les **gestes datés** (chacun avec sa date) et le **carnet du lot** (la note du semis, en écriture manuscrite). « Toutes les actions du lot » ouvre la fiche complète décrite ci-dessous. Les règles sont les mêmes partout, et l'ouvrir ne modifie rien.

Elle montre, du haut vers le bas : le numéro, la culture et la variété, le jour du semis et le nombre de jours écoulés, l'emplacement et son type ; l'**échéance** en clair et datée (« En retard de 6 jours — repiquage attendu entre le 11 et le 13 septembre »), avec la raison quand elle ne peut pas être calculée ; les **gestes** ; puis la **traçabilité** du lot : graines semées, levés, taux de levée, plants repiqués en godet, pertes, ventes, plants mis en terre, godets restants, graines encore en germination. Un tiret veut dire « aucun geste de ce type », jamais zéro. « Détail du lot » ouvre le cycle de vie complet, levées, déplacements et clôture compris ; un lot terminé y finit par « Lot terminé ».

Les gestes proposés suivent l'état du lot, **le geste suggéré en premier** : *Repiquer en godet* s'il reste des graines en germination, *Noter la levée* tant que la levée n'est pas terminée, *Mettre en terre* s'il reste des godets, *Déclarer une perte* s'il reste quelque chose, *Déplacer* si votre potager compte au moins deux pépinières, *Clôturer le lot* s'il est dormant. Un lot de godets sans semis rattaché n'a ni repiquage ni levée. Un lot terminé ou clôturé s'ouvre sans aucun geste et garde sa traçabilité.

Pour un lot dormant, la fiche le dit dans un encadré « Lot dormant » et propose les deux mêmes gestes que le bandeau du Parcours (voir « Un lot dormant »).

**Dans « Toutes les actions du lot », un bouton ne fait que préparer.** Il remplit le geste avec le lot, la culture, la variété et les quantités connues, et le dépose dans la file d'attente, sans quitter l'application ni ouvrir Telegram ; une notification le confirme, un doublon est signalé, un échec propose « Réessayer ». Votre compagnon vous le relit ensuite, et rien ne compte avant votre « Confirmer ». Les boutons de la liste du jour font de même. À côté du bouton, la phrase équivalente à dire au compagnon est proposée (« mise en godet 30 plants du lot 128 », « levée du lot 128 »). Un membre en lecture seule voit la fiche entière, sans bouton.

## Comment clôturer un lot définitivement

**Intention :** guide
**On parle aussi de :** clôturer un lot ; solder un lot ; fermer un lot ; abandonner un lot ; lot dormant à clôturer ; clôture du lot

**Clôturer** un lot le solde **définitivement** : tous ses godets restants et toutes ses graines, levées ou non. Il n'a plus rien à faire, n'apparaît plus dans les échéances et sort du stock. Le bouton est proposé sur un lot dormant ; il dit, avant que vous confirmiez, ce qu'il solde (« 40 godets et 20 graines non levées »). Depuis le bandeau des lots dormants, ou depuis l'encadré « Lot dormant » de la fiche, la confirmation se fait sur l'écran et la clôture est notée tout de suite, avec « Annuler » pendant quelques secondes. Si le calendrier de l'écran est placé sur une date passée, la clôture est notée à cette date ; elle est refusée si un geste du lot est noté après. Depuis « Toutes les actions du lot », il passe par le compagnon : « clôture du lot 128 — 40 godets et 20 graines soldés. C'est correct ? ». Les nombres sont relus au moment où vous confirmez. Un lot déjà clôturé ou déjà épuisé est refusé : rien n'est enregistré, et plus aucun geste ne se prépare sur un lot clôturé. L'historique du lot — semis, plants obtenus, mises en terre — n'est jamais réécrit.

Vous pouvez aussi le dire directement : « clôture du lot 128 ». Un geste préparé depuis l'application attend dans votre fil de gestes en attente, où le compagnon vous le rappelle.

## Pourquoi un lot n'a pas d'échéance

**Intention :** diagnostic
**On parle aussi de :** échéance manquante ; valeur non renseignée ; pas de repiquage attendu ; pas de mise en terre prévue ; pourquoi aucune date

L'assistant n'invente jamais une date. Sans la donnée nécessaire, le lot n'a tout simplement pas d'échéance, et la raison est dite : « non renseigné » quand le calendrier ne porte pas la durée voulue, « date inconnue » pour des plants arrivés sans semis rattaché. Une durée n'est jamais déduite d'une autre : ni de la levée, ni du temps avant la mise en terre. Un lot sans échéance n'est donc ni en retard ni à endurcir ; pour qu'il en ait une, renseignez la durée manquante avec `/calendrier duree`, pour votre potager.

## Savoir où mettre en terre les plants d'un lot

**Intention :** guide
**On parle aussi de :** où les mettre ; où planter mes godets ; quelle planche pour mes plants ; mettre en terre ici ; rangs libres pour la pépinière ; exposition de la parcelle ; ensoleillement de la parcelle ; plein soleil mi-ombre ombre

Quand un lot a des godets, sa fiche montre la section **« Où les mettre »** : les parcelles du plan où il reste au moins un rang libre à la date affichée. Les pépinières n'y figurent jamais, ni les parcelles pleines. Chaque parcelle dit ce qui lui reste — en **places** de la culture du lot quand la longueur de la parcelle et l'espacement de la culture sont connus (« 20 places de chou »), en **rangs libres** sinon — et compare l'**ensoleillement** de la parcelle (plein soleil : 6 h et plus de soleil direct ; mi-ombre : 3 à 6 h ; ombre : moins de 3 h) à l'exposition que la culture demande, écrite en mots : « plein soleil, comme la culture le demande », « mi-ombre, pour une culture de plein soleil », « déconseillé : ombre, pour une culture de plein soleil » quand l'écart est de deux crans (la parcelle reste proposée : la suggestion conseille, elle n'interdit pas), ou « ensoleillement de la parcelle non renseigné » quand la parcelle n'a pas déclaré le sien — la fiche dit alors la phrase à dire au compagnon (« ensoleillement planche racines plein soleil »). L'orientation de la parcelle (« Nord », « Sud ») n'entre pas dans la comparaison : elle ne dit pas l'ensoleillement, une planche plein sud peut être à l'ombre d'un mur. Rien n'est supposé.

La meilleure parcelle vient d'abord : celles dont l'ensoleillement concorde, puis celles à un cran d'écart, puis à deux crans (déconseillées), puis celles dont l'ensoleillement ou l'exposition de la culture n'est pas renseigné. À rang égal, celle qui a le plus de places libres (sinon le plus de rangs libres), puis l'ordre de vos parcelles. Une parcelle dont le nombre de rangs n'est pas déclaré vient après, marquée « rangs libres inconnus » : elle n'est ni exclue ni comptée comme libre. Trois parcelles s'affichent, « Voir toutes les parcelles » donne les autres. Sans longueur ni espacement, la section précise que le nombre de plants qui tiendront n'est pas calculé.

**Mettre en terre ici** prépare la plantation du lot dans cette parcelle, les godets restants proposés comme quantité (« plantation 40 plants du lot 128 parcelle planche-nord ») ; le compagnon la relit et vérifie la rotation avant votre « Confirmer ». Le rang n'est pas pré-rempli : le plan numérote les rangs dans l'ordre d'installation, pas selon leur position réelle. Si aucune parcelle n'a de rang libre, la section le dit et garde « Mettre en terre » : le compagnon vous demandera la parcelle. Ces suggestions ne réservent rien. Le champ « Plants à mettre en terre » envoie une partie du lot sur une parcelle, le reste sur une autre ; un lot ne donne jamais plus de plants qu'il n'en contient, et le bouton se grise quand tout le lot attend déjà. Les autres gestes du lot suivent la même règle : une perte, un repiquage, un déplacement ou une clôture déjà en attente grise le bouton jusqu'à sa confirmation. Un membre en lecture seule les voit, sans bouton. Une étiquette « Prêt à sortir » de l'onglet Ma pépinière reprend les deux premières parcelles de cette liste.

## Noter la levée d'un lot

**Intention :** procédure
**On parle aussi de :** noter la levée ; levée du lot ; combien de graines ont levé ; combien ont levé ; plants levés ; compter les levés ; taux de levée ; moyenne de levée ; levée terminée ; les graines n'ont pas toutes levé ; ont levé

Devant la barquette, dites ce que vous comptez : « levée du lot 128 : 40 », « 40 choux frisés levés sur 48 », « les tomates cerise ont levé, 12 plants » ou « levée terminée pour le lot 128 : 40 ». Le lot se désigne par son numéro, ou par sa culture quand un seul lot en cours correspond ; s'il y en a plusieurs, l'assistant les propose en boutons, avec leur numéro et leur date de semis. Il récapitule en une phrase (« levée du lot 128 (chou) : 40 plants »), puis attend votre « Confirmer ». La levée figure au journal, se corrige et se supprime comme les autres gestes.

Depuis l'application, le bouton « Noter la levée » de la fiche du lot ne fait que **déposer le geste** avec son lot : l'écran ne demande ni le nombre de levés ni « terminée ». C'est le compagnon qui les demande, précisément, quand vous reprenez le geste : d'abord « Combien de plants ont levé dans le lot n° 128 ? », avec le lot, ses graines semées et son dernier comptage rappelés (tapez un nombre, 0 si rien n'a encore levé ; si une partie du lot est déjà repiquée, il ne demande que ce qui a levé parmi les graines restantes et compte les repiqués comme levés), puis « La levée est-elle terminée ? », qui dit ce que « oui » solde avant de vous le demander. Une phrase dictée avec son nombre (« levée du lot 128 : 40 ») ne pose aucune de ces deux questions : sans le mot « terminée », la levée est en cours.

Une levée est un **constat**, pas un mouvement de stock : un plant levé n'est pas un godet. Rien ne change dans les godets, la page Stocks ni les statistiques. Le comptage le plus récent fait foi et les comptages ne s'additionnent pas : 30 levés le 8 septembre, puis 40 le 12, font un lot qui compte 40 levés, pas 70.

Le **taux de levée** est le nombre de levés divisé par le nombre de graines semées (40 sur 48 : 83 %). Il n'existe que si les graines semées sont connues. Il ne se confond pas avec le taux de germination, qui compte les plants obtenus au repiquage. Dès que deux autres lots de la même culture ont une levée notée dans votre potager, l'assistant ajoute la **moyenne de levée** de cette culture et situe le lot : « 83 % — au-dessus de la moyenne des lots de chou ici (75 %) ». Avec un seul autre lot, aucune moyenne n'est donnée : une comparaison à un seul point n'en est pas une.

« **Levée terminée** » dit que plus rien ne lèvera : les graines qui n'ont pas levé sont soldées (8 pour 40 levés sur 48), l'état de germination du lot passe à « clos », et il ne reste plus de graines en train de lever. Les plants levés, eux, restent à repiquer. Sans « terminée », l'état de germination ne change pas. Une fois déclarée terminée, la levée le reste : un comptage ultérieur met le nombre à jour sans rouvrir la germination.

Plus de levés que de graines semées est refusé : l'assistant répond « c'est impossible » et ne note rien, il faut redonner un nombre au plus égal aux graines semées. L'assistant signale sans jamais corriger un « sur 48 » qui ne correspond pas aux graines semées du lot, ou un repiquage de plus de plants qu'il n'en a levé : les chiffres que vous avez dits sont gardés tels quels, accompagnés d'une mention à vérifier. La levée ne se note que sur un lot de pépinière issu d'un semis : un lot de godets sans semis rattaché, ou un lot clôturé, la refuse. Une phrase sur un semis en pleine terre (« les carottes ont levé ») n'est pas une levée de lot : l'assistant le dit et propose de la noter en observation.

## Le parcours d'un plant : pourquoi un lot peut avoir deux étiquettes

**Intention :** explication
**On parle aussi de :** parcours du plant ; étiquette d'un lot ; lot coupé en deux ; 1/2 et 2/2 ; graines restantes ; en levée, en godet, endurcissement, prêt à sortir ; sortir bientôt ; s'endurcit sur place ; pourquoi ce légume n'est pas proposé à semer

L'assistant suit chaque plant le long de quatre stades : **en levée** (les graines semées, pas encore repiquées), **en godet**, **endurcissement** (les sept jours avant la mise en terre prévue, ou tout le séjour dans une pépinière froide) et **prêt à sortir** (la mise en terre prévue est atteinte ou dépassée, quelle que soit la pépinière). Un lot reçoit une **étiquette par stade et par emplacement** où il se trouve. Un lot à moitié repiqué a ainsi **deux étiquettes**, au même numéro : « 1/2 » pour ses graines encore en barquette, « 2/2 » pour ses godets. Les graines restent là où vous les avez semées tant que le lot entier n'a pas été déplacé ; les godets sont là où vous les avez posés. Un lot dont vous avez sorti une partie des godets au châssis a donc aussi une étiquette par pépinière (« 10 godets en serre », « 6 au châssis froid »), et chacune compte son endurcissement : la partie sortie au froid commence le sien le jour où vous l'avez sortie, celle restée au chaud garde le sien. Les compteurs (« à repiquer », « à sortir », « endurcit ») comptent des étiquettes, pas des lots.

Les graines restantes d'un lot déjà en partie repiqué n'ont **plus d'échéance** : l'assistant n'attend le repiquage que d'un lot dont aucun plant n'est encore en godet, et il ne fabrique pas un retard éternel pour quelques graines qui ne lèveront peut-être jamais. Ces graines se soldent en notant la **levée terminée** (« levée terminée pour le lot 23 : 14 »). Sinon, au bout de 60 jours sans geste, le lot est mis de côté avec les lots oubliés.

Une étiquette de godets passe à « **Sortir bientôt** » quand la mise en terre prévue tombe dans les 15 jours, et à « Sortir — retard » une fois cette date dépassée. En pépinière froide, les godets « **s'endurcissent sur place** », sans compte à rebours. Un délai non renseigné donne « Durée ? », sans échéance (voir « Pourquoi un lot n'a pas d'échéance »). Un lot oublié n'a pas d'étiquette : il est rangé à part, dans le bandeau des lots dormants en tête du Parcours, avec le nombre de jours sans geste et ce qui lui reste.

Un légume n'est proposé **à semer** que si sa fenêtre de semis en pépinière est ouverte, qu'aucun lot n'est en cours pour lui **et qu'il figure dans vos cultures en cours**, avec un stock supérieur à zéro à l'écran Stocks. Ses variétés sont alors reprises, avec les jours qui restent avant la fin de la fenêtre (le dernier jour de son dernier mois). Les légumes dans leur fenêtre que vous ne cultivez pas sont listés à part, par nom. L'assistant ne tient pas encore d'inventaire de vos sachets de graines : c'est votre liste de cultures qui sert de repère en attendant.

## Relire sa saison dans l'onglet Lots

**Intention :** comprendre
**On parle aussi de :** onglet Lots ; journal de saison ; frise des lots ; lots à régler ; lots terminés ; historique des lots ; frise de chaque lot

L'onglet **Lots** est le registre de la saison, et il a la même forme que le Parcours : un tableau dont les colonnes sont l'état du lot — « En cours », « À régler » (un lot qui porte une alerte : pas de levée après le délai, sans emplacement, quantité semée non dite, sans geste depuis longtemps) et « Terminés », chacune avec son compte — et dont les lignes sont les mois de semis (le mois en cours, le mois d'avant, « Septembre et août », puis « Plus tôt dans la saison »), chacune avec sa teinte ; une case sans lot dit « vide ». Un bilan en une phrase ouvre l'onglet (« 18 lots cette saison · 14 en cours dont 2 à régler · 4 terminés, 34 plants sortis vers le potager »). Les cartes de lot sont celles du Parcours : la culture, l'icône du lot et son numéro, la variété, la quantité et la date de semis, la frise des gestes datés — un point par geste (semé, levée notée, mise en godet, déplacé, mis en terre, vendu, perdu en godet, clôturé), les passés évidés, le dernier plein —, et l'alerte. Sur téléphone, un état à la fois : on fait glisser l'écran de côté, des points suivent, et les lots de la colonne sont groupés par mois de semis. Chaque mise en terre, vente ou perte garde sa date dans la fiche du lot, qui s'ouvre au toucher. Un geste dont le jour n'est pas connu reste compté dans la fiche, sans être daté. On n'y fait aucun geste : « Registre sans geste : on agit depuis le Parcours ou par Noter ».

## « Me reste-t-il des semis ? » : non levés, levés ou repiqués

**Intention :** explication
**On parle aussi de :** semis pas repiqués ; semis non levés ; tout repiqué ; semis en pleine terre ; graines semées

À cette question, l'application écrit elle-même la liste des semis en cours, un par un, sans total : date, quantité semée, puis les plants repiqués en godet, levés sur place et non levés. Les lots clôturés et les semis dont la quantité n'est pas notée n'y figurent pas. Elle dit où en est chaque semis : **non levé** tant qu'aucune levée n'est notée, **levé mais pas repiqué**, ou **repiqué**, en partie ou en totalité. Pour un lot repiqué en partie, elle sépare les plants levés qui attendent leur repiquage des graines qui n'ont pas levé. Elle compte aussi les semis faits directement en pleine terre. L'application ne tient pas de stock de graines : des graines semées ne sont pas des graines qui vous restent.
