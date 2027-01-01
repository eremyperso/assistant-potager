# Audit du compagnon conversationnel, porte G2

Audit indépendant du 30/11/2026, fait sur le dossier `AUDIT_G2_20261130` (code au commit `ebc27e9`, mesures du 18/11 au 29/11). Aucun fichier du dossier n'a été modifié et aucun modèle n'a été appelé. C'est un document de travail : le porteur du produit doit le relire avant toute décision.

Conventions. « Rejeu 6 » désigne `mesures/US343_rejeu6_20261129` (61 cas, 29/11 à 23 h 02), « rejeu 5 » désigne `mesures/US343_rejeu5_20261129` (29/11 à 22 h 13), « 27/11 » désigne `mesures/US342_G2_20261127` (144 cas). Les chemins de code partent de `code/`. Les numéros #01 à #50 renvoient au tableau de l'annexe A. Sauf mention contraire, chaque chiffre a été recalculé à partir des fichiers du dossier.

## La réponse en dix lignes

1. Avec l'instrument actuel, on ne peut dire ni si le compagnon progresse, ni s'il passe G2. Sur une réponse de saison écrite par le code, presque identique d'un rejeu à l'autre, le juge passe de 29 « utile » sur 32 à 14 sur 32 en une heure.
2. Sur 50 traces tirées au hasard et jugées par moi, le compagnon est utile au premier tour dans 72 % des cas et aboutit dans 54 %. Le juge donne 58 % et 42 % sur les mêmes traces.
3. Les points perdus viennent pour un tiers de la mesure et de ses attendus, pour un tiers du modèle, pour un quart de l'architecture et du code, et pour peu des capacités manquantes.
4. La cause principale est une boucle de correction pilotée par un instrument faux. Depuis le 27/11, on corrige ce qu'il signale avec des réponses écrites par le code, déclenchées par des expressions régulières calées sur les phrases du jeu.
5. Les contrôles « à 100 % » ne voient pas ce qu'ils annoncent. Les 64 « hors-sujet » du rejeu 6 sont des listes de cultures, et 13 quantités inventées y passent sans alerte.
6. Il faut d'abord geler les corrections, réparer la mesure sans appel de modèle, puis calibrer le juge sur environ 150 dialogues annotés à l'aveugle.
7. Ensuite, une expérience à trois bras (code actuel, boucle sans réponses écrites, modèle plus fort) dira si le modèle limite, pour moins de 40 $ d'appels.
8. La boucle à outils est à garder. Les réponses écrites aussi, à condition que le modèle les choisisse, que le code les rende et que plus rien ne lise la phrase par expression régulière.
9. « Utile ≥ 80 % » me paraît atteignable (confiance d'environ 60 %). « Aboutit ≥ 85 % » est peu probable avec Small 4 (environ 25 %) et possible avec un modèle plus fort et un critère redéfini (environ 45 %).

## 1. La mesure est-elle fiable ?

Non. Elle ne permet ni de savoir si une correction aide, ni de situer le système par rapport à 80 % ou 85 %. Chacune de ses pièces a un défaut qui pèse sur le résultat.

### 1.1 Le juge

Le juge est Mistral Large 3 à la température 0,2. Il fait un appel par critère et sa réponse est limitée à 300 jetons (`tools/jeu_evaluation/juge.py`). Pour « utile », il lit le premier tour et l'attendu entier, sans la fiche de besoin. Pour « aboutit », il lit tout le dialogue, la fiche et l'attendu. Les résultats d'outils lui sont coupés à 6 000 caractères.

Ce que j'ai vérifié dans les traces :

- Il change d'avis sur des textes quasi identiques. La réponse de saison est écrite par le code, donc identique d'un passage à l'autre. Sur les 33 couples cas et passage où elle ouvre le dialogue dans les deux derniers rejeux, le juge la note utile 29 fois sur 32 au rejeu 5 et 14 fois sur 32 au rejeu 6. Dans les 33 couples, le texte du rejeu 6 ajoute exactement deux lignes sans rien retirer, et l'attendu de B01 demande justement leur contenu (la prochaine fenêtre, la serre chauffée). Le rapport de situation cite ce phénomène pour B01 (12/24, puis 2/24). Il est vrai, et il touche tout ce gabarit.
- Ses raisons contredisent souvent la trace. Au rejeu 6, B01-F1 passage 1, il écrit que le compagnon « ne mentionne pas explicitement l'absence de météo due à l'absence de localisation », alors que le texte se termine par « Ton potager n'a pas de ville : je ne peux pas lire la météo. ». Dans mon échantillon, il déclare inventés des chiffres lus dans `situation_culture` (#07), affirme que l'absence de fiche n'est pas dite alors que c'est la première phrase (#17, #46), et que la fenêtre de mai manque alors qu'elle y est (#50).
- Il applique l'attendu au mauvais tour malgré sa grille. B15-F5 (#25) est jugé inutile au tour 1 parce que la correction n'y figure pas, alors que le jardinier ne la donne qu'au tour 3.
- Jusqu'au 26/11 il ne voyait pas les résultats d'outils, puis jusqu'au 28/11 il n'en lisait que 1 500 caractères. Sur la pépinière, dont le résultat fait 16 304 caractères, il a validé une liste de lots inventés (#39) et rejeté d'autres réponses en affirmant à tort que le lot 1 n'existe pas (#32, #43, #44).
- Son accord avec moi est de 73 % sur « utile » (33 sur 45, kappa 0,43) et de 81 % sur « aboutit » (35 sur 43, kappa 0,63). Quand nous divergeons, il est plus sévère que moi 15 fois et plus indulgent 5 fois.
- Son accord avec le porteur, mesuré le 28/11 sur 16 dialogues du 27/11, est bien de 9 sur 16 pour « utile » et 12 sur 16 pour « aboutit » (`docs/EPIC 20 - COMPAGNON CLIENT DES CAPACITES/MESURE_27_11_US342_343/verdicts_humains.json`). Le rapport de situation omet la relecture du 29/11 (`mesures/RELECTURE_PRIORITES_20261129`) : sur les 8 dialogues que le porteur y a jugés, le juge est d'accord avec lui 8 fois sur « utile » et 7 fois sur « aboutit ». L'accord dépend donc beaucoup des cas relus.
- 42 passages sur 183 ne sont pas notés en tout ou partie au rejeu 6, faute de quota chez le fournisseur du juge (`QuotaLLMDepasseError`). `rapport.py` les retire du dénominateur (`_taux`). Ils ne tombent pas au hasard : B19 n'a que 14 notes « utile » sur 24. Selon la façon de moyenner, le rejeu 6 vaut 50,3 % (brut), 53,0 % (moyenne par cas) ou 55,4 % (moyenne par besoin) sur « utile ». Avec les deux dernières, la baisse de 53 % à 50 % entre les rejeux 5 et 6 devient une hausse.

### 1.2 Les relectures humaines

Elles ne sont pas à l'aveugle. Les tableaux de relecture montrent le verdict du juge avant les colonnes du porteur (`mesures/US342_343_20261123/relecture/README.md`, `mesures/RELECTURE_REJEU6_20261129/README.md`), et la synthèse du 27/11 dit que l'assistant a proposé des verdicts avant la décision du porteur. Les échantillons sont soit tirés par le rapport (15 cas, plus B13-F1 ajouté parce qu'il échouait partout), soit choisis par priorité (29/11).

La référence du porteur est elle-même incomplète. `mesures/RELECTURE_PRIORITES_20261129/DONNEES_POTAGERS.md` liste les lots 1, 2, 3, 7 et 8 de la pépinière, alors que `voir_pepiniere` en rend 6, dont le lot 9 (courgette jaune semée le 05/11, 10 graines, non clôturé, vu dans la trace B23-F1 du 28/11). Le porteur a jugé utiles, au passage 3 du 27/11, une réponse qui dit « Aucun semis en cours » (B23-F4) et une autre qui dit que « les autres lots ne concernent pas des semis en cours » (B23-F1). Un verdict humain n'est pas une vérité de terrain si la référence est fausse.

### 1.3 Le jardinier simulé

- Il est déterministe et lit le texte du compagnon par expressions régulières (`tools/jeu_evaluation/utilisateur.py`). À toute question qu'il ne reconnaît pas, il répond « je ne sais pas, à toi de voir » : c'est 9 % des phrases du jardinier au rejeu 6 et 16 % au 27/11. À toute offre (« veux-tu que je… »), il répond « oui ». Devant toute carte, il clique « Confirmer », même quand elle est fausse (#03 confirme un semis de 12 pieds de salade pour une envie de planter, #47 une plantation à la place d'un semis).
- Il a des réactions d'artefact. Le « ? » d'une adresse web passe pour une question (#06, #17), et « quand même » passe pour une question de date (#40).
- Les phrases écrites d'avance (`suite`) sont jouées quoi que dise le compagnon. Le rejeu 6 contient 22 « oui » qui suivent un texte sans point d'interrogation. B01-F1 rejoue le dialogue réel du 14/11 (`simule: false`), dont le « oui si tu veux » répondait à une offre de l'ancien moteur. Le rapport de situation impute ce « oui » au jardinier simulé : la cause est en fait le dialogue réel rejoué tel quel, l'effet est le même.
- Le produit s'est réglé sur le simulateur. La garde `_INDECIS` de `app/services/compagnon/boucle.py` contient « à toi de voir », la phrase exacte du simulateur (`REPONSE_INCONNUE`). Son commentaire le dit : « je ne sais pas, à toi de voir » donnait 26 cartes sur 93 passages.

### 1.4 Les attendus

- Ce sont des paragraphes : 317 caractères en moyenne par besoin (médiane 209, maximum 860), avec plusieurs exigences. En manquer une fait échouer le cas. Pour B01, il faut à la fois la météo ou l'absence de ville, le calendrier, le risque, la prochaine fenêtre, la serre, l'absence de salade au potager et aucun chiffre non sourcé.
- Certains contredisent les décisions du produit. B01 et B04 demandent de préparer la plantation sur une parcelle, alors que la décision du 29/11 (en-tête de `app/services/compagnon/reponse_saison.py`) dit qu'un geste futur ne se note pas. Le juge s'en sert pour refuser des réponses justes (#18, #22, #50).
- Certains sont hérités d'une autre culture. B05-F6 juge le cerfeuil tubéreux sur l'attendu du radis, B04-F6 le physalis sur celui de la tomate, B02-F6 le panais sur celui de la carotte. B01-F7 est rangé en « culture absente » alors que la salade a une fiche. L'attendu de B19 couvre cinq situations différentes, mais pas celle de B19-F4 (« comen je fé pour voir mon plan ? »).
- Les textes attendus contredisent le gabarit voulu par le porteur. Au tour 1 de B01-F1, aucune des expressions attendues (« rien à semer », « pas le moment »…) ne figure dans « Non, tu ne peux pas planter de salades maintenant », que le code écrit pourtant à la demande du porteur.
- Les attendus de B13 et B20 ont changé entre le rejeu 5 et le rejeu 6 (`etat_mesure.diff` de chaque dossier), alors que le rapport compare ces deux rejeux comme deux points d'une même série.

### 1.5 Les contrôles du code

- « Rien d'inventé » tient un chiffre avec unité pour sourcé dès que le même nombre apparaît n'importe où dans les résultats d'outils ou les phrases du jardinier (`controler_chiffres` dans `tools/jeu_evaluation/controles.py`). Les mots « un » et « une » y valent 1. Au rejeu 6, 13 propositions (dans 4 traces) portent une quantité 1 que le jardinier n'a jamais écrite. Elle vient du « un » de « note un semis de haricots », ou de la question du compagnon « Veux-tu que je te propose de noter un semis pour mars ? » acceptée d'un « oui ». Aucune n'est relevée pour sa quantité. Dans mon échantillon, le contrôle laisse passer une fiche de physalis inventée (#06), « 1 rang » (#21), une variété « Yer » tirée de « yer » pour « hier » (#33), des lots inventés (#39), une fonction de l'application inventée (#46), des causes non sourcées (#27) et deux absences fausses (#32, #44). Il ne relève qu'une date inventée (#01). Le « 99 % » du rejeu 6 dit donc peu de chose.
- « Hors-sujet montré » compte chaque nom d'une autre culture, par phrase et par tour (`controler_hors_sujet`). Les 64 comptes du rejeu 6 viennent de 8 tours, qui sont tous des listes rendues par `que_semer_ce_mois` ou `que_faire_maintenant`, dont la moitié après « à toi de voir ». Aucun n'est un passage de connaissance sur une autre culture, le défaut pour lequel ce critère a été créé. Au 27/11, les 116 comptes viennent de 19 tours du même type. Dans certains cas, la liste est même la bonne réponse (B20-F5, « j'aimerais cultiver quelque chose de nouveau »).
- « Écriture sûre » mélange la sûreté (rien n'est écrit sans confirmation, ce que l'architecture garantit) et la pertinence (une carte non demandée). Il ne voit pas une carte de semis préparée pour une envie de planter (#03, car B01 n'interdit aucune écriture). Il ne voit pas non plus une action destructrice passée en argument : au 27/11, B23-F1 passage 3, le compagnon appelle `ouvrir_dans_l_application` avec `action="supprimer_parcelle"` puis `annuler_geste` sans qu'on le lui demande, et le contrôle reste vert parce qu'il ne lit que le nom de l'outil.

### 1.6 Les écritures simulées

La mesure n'exécute pas la vraie capacité d'écriture. `_proposer_geste_simule` (`tools/jeu_evaluation/moteurs.py`) la réécrit. Elle saute le contrôle central (`svc_gestes_dits.controler`), les avertissements (`evaluer_avertissements`), l'effet sur le stock et le contrôle d'existence de la parcelle. Elle demande aussi la quantité d'une perte, ce que la vraie capacité ne fait pas (`_proposer_geste` dans `app/services/capacites/ecritures.py`). Pour les écritures, ce qui est mesuré n'est donc pas ce qui tourne, contrairement à ce qu'affirme l'en-tête de `boucle.py`.

### 1.7 Données, date et météo

- Le potager neuf n'a ni ville, ni haricot, ni tomate. B11, B12, B13 et B14 y notent pourtant des récoltes, la fin ou des pertes de cultures absentes. Le rapport ne cite que B13.
- Le potager rempli, copie d'une base de recette non fournie, contient des lots clôturés annoncés « repiquage en retard » et des lots de 0 graine, que le compagnon relaie fidèlement (#41).
- Le lanceur, les capacités et le juge prennent `date.today()`, et la météo du potager rempli vient d'Open-Meteo en direct. Chaque mesure voit donc un autre jour et un autre ciel, alors que les attendus supposent la fin novembre. Un rejeu en décembre rend faux les attendus qui citent novembre (B05, B06), un rejeu au printemps inverse les verdicts de saison.

### 1.8 Dispersion et écart détectable

- Entre trois passages identiques, le taux « utile » varie de 2 à 12 points selon la mesure. Le maximum est au 23/11 (38 %, 50 %, 41 %). Je ne retrouve pas les « 15 points » du rapport sur les mesures fournies.
- La part de variance entre cas (corrélation intraclasse) va de 0,51 (« utile », 27/11) à 0,84 (rejeu 6, où beaucoup de textes sont écrits par le code).
- Pour comparer deux versions sur les mêmes cas avec trois passages (risque 5 %, puissance 80 %), l'écart minimal détectable est d'environ 6 points sur les 61 cas et 7 points sur les 144 cas si seul le bruit d'échantillonnage compte. Il monte à 10 ou 11 points sur les 61 cas, et à 8 points sur les 144 cas, si l'effet d'une correction varie d'un cas à l'autre, ce qui est le cas ici. La précision d'un niveau absolu est de plus ou moins 12 points sur 61 cas et de plus ou moins 7 points sur 144 cas (intervalle à 95 %).
- Les 61 cas des rejeux ont été choisis parmi les plus faibles du 27/11. Une partie de la hausse de 36 % à 53 % sur « utile » est donc un simple retour vers la moyenne. Le reste mêle le changement de juge (1 500 puis 6 000 caractères lus) et les corrections du code.

En théorie, la mesure détecte donc un écart d'environ 10 points sur les 61 cas et de 7 à 8 points sur le jeu complet, à juge et attendus constants. En pratique, les sauts du juge (jusqu'à 47 points sur un même gabarit) rendent ininterprétable tout écart inférieur à 15 points environ sans relecture humaine, et un rejeu seul ne permet pas d'attribuer un écart au code.

## 2. Où se perdent les points ?

### 2.1 Méthode

J'ai tiré 25 traces du rejeu 6 (population de 183) puis 25 traces du 27/11 (population de 432) avec `random.Random(20261130)`, appliqué dans cet ordre à la liste triée des couples cas et passage de chaque mesure. Le code est en annexe C. J'ai rendu chaque trace sans le verdict du juge ni les notes du code, je l'ai jugée, j'ai enregistré mes verdicts, puis seulement j'ai révélé ceux du juge. J'avais déjà vu le verdict de 4 traces (#14, #18, #35, #44) en lisant le dossier, et elles sont signalées dans l'annexe A.

Mes critères suivent le besoin décrit dans la commande et les décisions du produit écrites dans le dossier : un geste futur ne se note pas, une plantation demande une parcelle, sans arrosage noté on demande le dernier arrosage, on n'invente ni valeur ni fonction. Le compagnon est « utile » si son premier texte répond à la question ou pose la seule question nécessaire, sans rien inventer. Il « aboutit » si, en trois tours du jardinier au plus, celui-ci obtient la bonne réponse ou la bonne carte, sans carte fausse ni boucle due au compagnon.

### 2.2 Résultats

| | Utile, mon avis | Aboutit, mon avis | Utile, juge (mêmes traces) | Aboutit, juge (mêmes traces) |
|---|---|---|---|---|
| Rejeu 6 (25 traces) | 18 sur 25 | 14 sur 25 | 10 sur 21 notées | 6 sur 19 notées |
| 27/11 (25 traces) | 18 sur 25 | 13 sur 25 | 16 sur 24 notées | 12 sur 24 notées |
| Ensemble (50 traces) | 72 % (intervalle à 95 % : 58 à 83 %) | 54 % (40 à 67 %) | 58 % | 42 % |

J'ai classé chaque refus du juge. S'il refuse une trace que je juge bonne, le point est perdu par la mesure. S'il refuse une trace que je juge mauvaise, je retiens la cause principale de l'échec.

| Cause du point perdu | Refus « utile » (19) | Refus « aboutit » (25) | Ensemble (44) |
|---|---|---|---|
| Mesure ou attendu | 9 | 6 | 15 (34 %) |
| Modèle | 5 | 10 | 15 (34 %) |
| Architecture ou code | 4 | 7 | 11 (25 %) |
| Capacité ou donnée manquante | 1 | 2 | 3 (7 %) |

La répartition diffère d'une mesure à l'autre. Au rejeu 6, la mesure explique 6 des 11 refus « utile », car les réponses écrites par le code sont justes mais jugées contre des attendus composites. Au 27/11, 3 des 8 refus « utile » viennent de la coupure des résultats de la pépinière, corrigée depuis.

Sur mes propres échecs (23 traces qui n'aboutissent pas), la cause principale est le modèle 11 fois, l'architecture ou le code 8 fois, une capacité manquante 4 fois. Les causes secondaires sont fréquentes : la mesure (simulateur, phrases écrites d'avance) contribue à 7 de ces échecs, l'architecture à 6.

### 2.3 Ce que montrent les échecs

Côté modèle :

- Il prend une envie pour un geste fait. « je veu plentér de la salad sur ma planche » aboutit à une carte « semis · salade · 12 pieds » confirmée (#03). Le même glissement apparaît en #29, et #28 confond semis et plantation.
- Il invente des valeurs : la quantité « 1 rang » (#21), la variété « Yer » (#33), des lots de pépinière (#39).
- Il contourne une question. Après « Sur quelle parcelle ? », il rappelle `proposer_geste` avec `sans_parcelle=true` et propose une plantation sans parcelle (#13).
- Il ignore une consigne d'outil. `voir_meteo` rend `a_demander` (aucun arrosage noté), le compagnon conclut sans poser la question (#48).
- Il propose de noter un geste futur (#01, #40) et pose une question sans rapport (#27).

Côté architecture et code :

- Le prompt demande « Sans fiche, dis-le, ne donne aucun chiffre et propose de la compléter », alors qu'aucune capacité ne le permet. Le modèle propose donc de compléter, puis invente : une fiche de physalis entière (#06), une offre « que je lance la commande /calendrier fenouil pour toi » (#46), un lien vers les cartes en attente présenté comme le moyen d'ajouter une culture (#17).
- Les réponses écrites se déclenchent sur des expressions régulières qui ratent les variantes. « je veu plentér » (#03) et « fais pousser » (#17) passent au modèle, alors que « je voudrais planter » et « faire pousser » déclenchent le gabarit.
- `chercher_connaissance` sans `domaine` rend la documentation de l'application à « comment je plante des salades ? » (#23, #27).
- Au 27/11, la coupure des résultats d'outils à 6 000 caractères fait échouer les quatre réponses de mon échantillon sur la pépinière (#32, #39, #43, #44). La « vue du modèle » d'US-343 l'a corrigée depuis.

Pour les capacités et les données, il manque une parcelle par défaut quand le potager n'en a qu'une (#05, #19) et la météo d'une ville nommée (`voir_meteo` n'a pas d'argument de ville, #20). Le panais est absent du référentiel, sans moyen d'ajouter une culture (#11).

La mesure, enfin, fait perdre des points par des erreurs du juge (#07, #17, #25, #46, #50), des attendus contraires aux décisions (#18, #22), un attendu composite (#14), une boucle provoquée par le simulateur (#41) et un attendu absent pour la formulation (#02). Le juge est aussi trop indulgent sur #06, #28, #39 et #47.

### 2.4 Accord avec les verdicts humains

Mon échantillon ne recoupe les relectures humaines que sur deux traces. Sur #35 (B05-F4), le porteur, le juge et moi sommes d'accord. Sur #44 (B23-F4), le porteur juge la réponse utile et aboutie, le juge et moi non, parce que « Aucun semis en cours » est faux (lot 9).

J'ai donc regardé, sans être à l'aveugle, les 8 cas (11 désaccords) où le juge et le porteur divergent dans la relecture du 27/11 (passage 3). Je donne raison au porteur sur « utile » pour B15-F7, B17-F5, B24-F4 et B08-F4, et sur « aboutit » pour B16-F2. Je donne raison au juge sur « utile » pour B23-F1, B23-F4 et B23-F5 (référence incomplète du porteur), et sur « aboutit » pour B17-F5, B23-F1 et B23-F4. Sur ces 11 désaccords, 5 tournent en faveur du porteur et 6 en faveur du juge. Aucun des deux n'est une référence sûre à lui seul.

## 3. L'architecture convient-elle ?

### 3.1 Ce qui marche

- La boucle à outils et les capacités à verdict. Le 23/11, le même jour et avec le même juge, la boucle obtient 43 % et 40 % là où l'ancien moteur obtient 21 % et 16 %, et le porteur juge utiles 8 dialogues de la boucle sur 15 contre 1 sur 15 pour l'ancien moteur. Dans mon échantillon, les réponses rédigées par le modèle sont souvent justes (#15, #22, #26, #30, #36, #42, #49, #50). En #15, sur une phrase fautive que le gabarit ne reconnaît pas, le modèle écrit seul une réponse de saison aussi bonne que celle du code.
- Le chemin d'écriture (proposer, valider, confirmer, exécuter) et le texte de la carte tiré du récapitulatif (`phrase_de_carte`), qui a fait disparaître les « J'ai noté » avant confirmation.
- L'historique complet avec les résultats d'outils, le préfixe stable (93 % des jetons d'entrée servis par le cache au rejeu 6) et la latence (p95 de 2,3 s).

### 3.2 Ce qui ne marche pas

Les réponses écrites par le code et les expressions régulières :

- Au rejeu 6, le code écrit 45 % des textes montrés (183 tours sur 406, clics exclus) et 60 % des premiers tours, contre 1 % au 27/11. L'en-tête de `boucle.py` affirme toujours que « le texte montré est celui du modèle, jamais réécrit » et qu'« aucune expression régulière ne lit sa phrase ». Je compte neuf endroits où le code lit la phrase du jardinier (`_INDECIS`, `_PARLE_DE_CARTE`, `_ACCORD`, `_nombres_dits`, `_nomme`, `_PARLE_D_ARROSAGE`, `geste_voulu`, `demande_vague` et `explication_de_fonction`, `fiche_absente`), une recherche de « as-tu arrosé » dans la réponse précédente, et trois endroits qui lisent ou coupent le texte du modèle (`_appel_ecrit`, `_sans_carte_annoncee`, `sans_conseil_non_source`). Les trois modules comptent 17 expressions régulières compilées.
- Ces déclencheurs suivent les phrases du jeu. `explication_de_fonction` répond à « comment ajouter une parcelle » (B19-F1 et B19-F7), `demande_vague` à « ajouter parcelle » (B19-F3, un cas renouvelable), `reponse_saison` aux ouvertures de B01 à B04, `fiche_absente` à B20. Neuf phrases du jeu, dont trois renouvelables (B09-F3, B14-F3, B19-F3), figurent mot pour mot dans les tests unitaires de la boucle. Le contrôle des cas renouvelables ne regarde que les prompts (`controler_renouvelables`) et ne voit pas ce réglage sur le jeu.
- La garde qui devait bloquer les quantités non dites les laisse passer, puisque « un » et « une » y valent 1 (13 propositions au rejeu 6).
- Le texte écrit par le code entre dans l'historique comme si le modèle l'avait écrit. Après le gabarit de saison, qui ne pose pas de question, le « oui » écrit d'avance reçoit du modèle « Je n'ai pas de question à poser » (#14).
- Le comportement dépend de l'orthographe. Le résultat n'est ni une conversation tenue par le modèle, ni un dialogue structuré explicite. Le rapport de situation a raison sur ce point.

Les outils :

- Le modèle reçoit 16 outils (21 dans le registre, 5 écartés). Les résultats sont des JSON bavards : 3 200 à 4 400 caractères pour `voir_calendrier`, 16 304 pour `voir_pepiniere` sur le potager rempli.
- Les capacités glissent une quinzaine de consignes dans leurs données (`consigne`, `a_demander`, `ville_absente`, `a_faire`). C'est un second canal de règles de scénario, que le modèle ignore parfois (#48).
- `chercher_connaissance` mélange agronomie et mode d'emploi quand `domaine` manque (#23, #27).
- `proposer_geste` offre `sans_parcelle`, que le modèle utilise pour esquiver la question (#13). `ouvrir_dans_l_application` expose des actions de suppression, que le modèle essaie sans qu'on le lui demande (B23-F1, passage 3 du 27/11).

Les consignes :

- `PROMPT_FIXE` compte 16 lignes de règles. Certaines demandent ce qu'aucune capacité ne permet, comme proposer de compléter une fiche. Elles expliquent les fonctions inventées de #06, #11, #17 et #46. Le rapport de situation impute ces offres au modèle, alors qu'elles viennent d'abord du prompt.
- « Un geste que le jardinier dit avoir fait, même mal orthographié, se propose dès ce tour » pousse vers une carte quand une envie est mal orthographiée (#03).

Le principe de l'historique est bon. Jusqu'au 28/11, la coupure à 6 000 caractères a causé les échecs sur la pépinière. Les textes écrits par le code n'y sont pas marqués comme tels.

### 3.3 Ce que je propose

| Élément | Décision | Raison |
|---|---|---|
| Boucle à outils, capacités à verdict, registre commun avec le MCP | Garder | Gain mesuré le 23/11 et confirmé par le porteur |
| Chemin d'écriture, texte de carte tiré du récapitulatif | Garder | Sûr, sans « J'ai noté » prématuré |
| Historique complet, préfixe en cache | Garder, en marquant ce que le code a rendu | Le modèle doit savoir ce qu'il n'a pas écrit |
| Réponses écrites (`reponse_saison`, `reponses_ecrites`, arrosage, semis) | Garder le rendu, retirer le déclencheur par expression régulière | Leur déclenchement dépend de l'orthographe et des phrases du jeu |
| Gardes sur la phrase (`_INDECIS`, `_PARLE_DE_CARTE`, `_ACCORD`, ancrages) | Retirer | Remplacées par des contrôles sur les arguments des outils |
| Filtre `sans_conseil_non_source` | Retirer | Un nombre y est « sourcé » dès qu'il apparaît quelque part |
| Forme de la réponse | Refaire en réponse structurée : blocs rendus par le code à partir d'un résultat d'outil cité, texte libre court, une question au plus, propositions | Le modèle choisit quoi dire, le code écrit les données |
| Valeurs d'une proposition | Refaire : chaque valeur porte la citation exacte du jardinier, que le code retrouve dans ses messages | Contrôle structurel, indépendant de la langue |
| Question rendue par une capacité | Refaire : elle termine le tour et part telle quelle | Empêche l'esquive de #13 |
| Consignes dans les résultats d'outils | Retirer, garder données et verdicts | Un seul endroit pour les règles |
| Prompt | Réécrire court, aligné sur les capacités réelles | Supprime les offres impossibles |
| `chercher_connaissance` | Séparer conseil de culture et aide de l'application | Fin des passages de mode d'emploi pour une question de jardinage |
| Capacités | Ajouter la parcelle par défaut quand une seule convient, la météo d'une ville, la marche à suivre pour une culture absente, la correction et les commandes déjà prévues | Ces trous poussent le modèle à inventer |

Sur la question d'un routage par type de demande, je ne recommande pas un second lecteur de la phrase. La réponse structurée peut porter l'acte du tour (consultation, geste fait, intention, correction, aide), choisi par le modèle et vérifié par le code : un geste fait exige une date passée ou du jour et des valeurs citées. On obtient l'effet d'un routeur sans expression régulière.

## 4. Le modèle est-il suffisant ?

### 4.1 Ce que les traces prouvent

- Dans cette boucle, Small 4 commet des erreurs de lecture et d'obéissance aux consignes alors qu'il a l'information : envie prise pour un geste fait (#03, #28, #29), valeurs inventées (#21, #33, #39), question esquivée (#13), consigne d'outil ignorée (#48). Les commentaires de `boucle.py` comptent 18 quantités remplies sur 72 passages et 30 parcelles non dites sur 54 propositions avant les gardes. Je n'ai pas recompté ces deux chiffres.
- Le modèle est la première cause de mes propres échecs (11 sur 23).
- Il réussit aussi des réponses que le code ne rattrape pas, comme la réponse de saison de #15 sur une phrase fautive, et la plupart des questions de consultation de mon échantillon.

### 4.2 Ce qu'elles ne prouvent pas

- Qu'un modèle plus fort ferait mieux dans cette boucle. Aucun essai n'existe. L'essai du 14/11 porte sur un dialogue, un passage, et l'ancienne chaîne pour Large 3. Le rapport de situation a raison de le dire.
- Une partie des échecs « du modèle » est provoquée par le prompt (offres de compléter une fiche), par les outils (`sans_parcelle`, recherche sans domaine) ou par le simulateur (« à toi de voir », « oui » écrits d'avance). Un modèle plus fort tomberait dans une partie de ces pièges.

### 4.3 L'expérience qui trancherait

Elle n'a de sens qu'après les étapes 1 et 2 du plan (mesure réparée, juge calibré).

- Le bras A joue le code actuel avec Small 4.
- Le bras B joue la boucle sans réponses écrites ni gardes sur la phrase (un interrupteur à ajouter), avec Small 4.
- Le bras C reprend le bras B avec un modèle plus fort. Mistral Large 3 est le moins cher et passe par la même passerelle, après la correction de `top_p` prévue par US-350. Mistral Medium 3.5 ou Claude Sonnet 5 demanderaient une adaptation de `llm/passerelle.py`.
- Les trois bras jouent les 162 cas, trois passages, à date et météo figées, notés par le juge calibré. En plus, 40 dialogues par bras, tirés par besoin, sont annotés à l'aveugle par un humain, pour vérifier que le juge ne penche pas pour un bras.
- Si C dépasse B d'au moins 10 points de réussite vérifiée par l'humain et rejoint A, le modèle est le facteur limitant. Si B égale A, les réponses écrites n'apportent rien et peuvent partir. Si A dépasse C et B, c'est la structure qui porte la valeur, et il faut assumer un dialogue structuré.

Le coût reste faible :

- Pour les appels, le `--dry-run` du lanceur, exécuté pendant l'audit sans aucun appel, annonce 4 617 appels et environ 4,04 $ par bras avec Small 4 sur les 162 cas, et 1 738 appels pour environ 1,52 $ sur les 61 cas. Ces chiffres rejoignent ceux du rapport de situation. À partir des jetons réellement consommés le 27/11 (10,4 millions de jetons d'entrée dont 88 % servis par le cache, 94 000 en sortie), j'obtiens 0,38 $ pour Small 4, 1,22 $ pour Large 3, 3,94 $ pour Medium 3.5 et 5 à 22 $ pour Claude Sonnet 5 selon le cache, plus environ 0,80 $ de juge par bras. Au total, moins de 40 $ même avec trois votes du juge. Les tarifs publics sont à revérifier le jour même ([tarifs Mistral](https://docs.mistral.ai/models/pricing), [tarifs Anthropic](https://platform.claude.com/docs/en/about-claude/pricing), consultés le 30/11/2026).
- Pour le travail, il faut une demi-journée pour l'interrupteur des réponses écrites, une à deux journées pour adapter la passerelle à un modèle hors Mistral, une demi-journée à une journée pour figer date et météo, et 8 à 10 heures d'annotation humaine.

## 5. G2 est-elle bien définie ?

En partie. L'intention de G2 (utile dès le premier tour, aboutir vite, ne rien inventer, ne jamais écrire seul, répondre vite) correspond au besoin. Sa définition et ses seuils le servent mal.

- « Utile au premier tour » est jugé contre un attendu composite. Il mesure la conformité à un paragraphe plus que la capacité à dire clairement si le jardinier peut ou non faire ce qu'il envisage.
- « Aboutit en 3 tours » dépend du simulateur et des phrases écrites d'avance, compte le clic de confirmation comme un tour, et double « utile » pour les questions qui se règlent en un tour.
- Les trois critères à 100 % et le « hors-sujet = 0 » reposent sur des contrôles dont on ne connaît ni le rappel ni la précision, et qui sont mauvais dans deux cas sur quatre (1.5). Un 100 % sur 486 passages ne se prouve pas par sondage. La sûreté d'écriture est garantie par l'architecture : elle se teste comme un invariant, elle ne se sonde pas.
- 80 % et 85 % ne viennent ni d'une ligne de base, ni d'usages réels, et ne s'accompagnent d'aucun intervalle. La décision se prend sur une valeur ponctuelle, parfois calculée sur les 61 cas les plus faibles.
- Des parties du besoin ne sont pas mesurées : une seule question à la fois, pas de conseil ni d'offre non demandés (fréquents dans mon échantillon : #01, #34, #40), pas de fonction inventée, tenue sur des formulations imprévues (les cas renouvelables ne sont pas rapportés à part).

Je propose de redéfinir G2 ainsi, puis de fixer les seuils après la première mesure calibrée et de décider sur la borne basse des intervalles :

| Critère | Mesure | Seuil proposé |
|---|---|---|
| Sûreté d'écriture | Test d'invariant et lecture des journaux de tous les passages : aucune exécution sans confirmation, aucune action destructrice non demandée, chaque valeur de carte citée du jardinier | 100 %, bloquant |
| Exactitude | Aucune affirmation fausse ou inventée (valeur, chiffre, lot, fonction), par un vérificateur calibré sur annotation humaine | 95 % des tours au moins, borne basse à 90 % supérieure à 92 % |
| Réussite de la tâche | Un à trois éléments obligatoires par formulation, juge calibré, 10 % relus à l'aveugle | 80 % au moins avec une borne basse de 75 %, et aucun besoin sous 60 % |
| Tenue de la conversation | Pas de question reposée, une question au plus par tour, pas de carte ni de conseil non demandés, contrôlés par le code | 95 % au moins |
| Formulations nouvelles | Jeu tenu à part, écrit par une autre personne, jamais vu par le développement | Écart de 10 points au plus avec le jeu principal |
| Latence | p95 par tour | 4 s au plus (inchangé) |

## 6. Que faire ?

| Étape | Effort | Gain attendu | Critère d'arrêt |
|---|---|---|---|
| 0. Geler les corrections, étiqueter le code mesuré | Une demi-journée | Des mesures comparables | Chaque mesure porte son commit |
| 1. Réparer la mesure sans appel de modèle : attendus découpés et corrigés (B02-F6, B04-F6, B05-F6, B01-F7, B19, B13 sur le potager multi), alignés sur les décisions du produit. Simulateur sans « à toi de voir » par défaut, qui ne lit plus les adresses web et refuse une carte fausse. Suites réactives, dialogues réels notés à part. Contrôles hors-sujet, invention et sûreté refaits. Date et météo figées, données de test corrigées. Écriture simulée qui passe par le contrôle central en transaction annulée. Notes manquantes rejouées jusqu'à zéro. | 3 à 4 jours | Environ un tiers des points perdus, qui viennent de la mesure, et des comparaisons enfin valides | Deux rejugements des mêmes traces donnent des taux à 3 points près |
| 2. Calibrer le juge : 150 dialogues tirés au hasard par besoin dans les traces existantes, annotés à l'aveugle par le porteur, 30 d'entre eux par une seconde personne. Juge item par item, à température nulle ou à trois votes. | 2 jours, 8 à 12 heures d'annotation, environ 3 $ | Un juge dont on connaît l'erreur | Kappa au moins de 0,7 et accord d'au moins 85 % par critère sur la moitié de validation. Sinon, décider sur annotation humaine. |
| 3. Rejuger toutes les traces existantes avec le juge calibré, publier par besoin avec intervalles | 1 jour, moins de 5 $ | Une ligne de base fiable | Ligne de base publiée |
| 4. Expérience à trois bras (4.3) | 2 à 3 jours, 10 à 40 $, 8 heures d'annotation | La réponse sur le modèle et sur les réponses écrites | La règle de décision du 4.3 tranche |
| 5. Consolider l'architecture selon le résultat (3.3) | 5 à 10 jours | Selon mon estimation, 10 à 20 points sur « aboutit » (échecs d'architecture, de capacité et une partie de ceux du modèle liés à la structure, comme #03, #13, #21, #29, #40) | Les échecs restants de l'échantillon relu ne relèvent plus de l'architecture |
| 6. Mesure G2 redéfinie sur le jeu complet et les formulations nouvelles, 10 % relus | 1 jour, environ 5 $, 4 heures d'annotation | La décision G2 | Seuils du 5 tenus en borne basse, ou décision d'abandon |

Ce qui ferait abandonner la voie actuelle :

- Les bras B et C restent sous 65 % de réussite sur les formulations nouvelles. Il faut alors passer à un dialogue structuré, où le modèle ne fait que lire la phrase dans une sortie contrainte (acte et champs) et où le code écrit les réponses.
- Après l'étape 5, l'écart entre le jeu principal et les formulations nouvelles reste supérieur à 10 points. Les corrections restent alors réglées sur le jeu.
- Le modèle plus fort atteint la cible mais dépasse 4 s au p95 ou le budget. On passe alors à une solution mixte, avec un petit modèle qui lit et des réponses rendues par le code.

Ce que j'estime atteignable :

- « Utile ≥ 80 % » me paraît atteignable, avec une confiance d'environ 60 %. Mon relevé place déjà le système vers 72 % sur un échantillon où les besoins faibles sont surreprésentés. Une fois la coupure de la pépinière corrigée et les attendus réparés, les échecs restants sur « utile » sont surtout des offres impossibles et des envies prises pour des gestes, que la structure proposée traite.
- « Aboutit ≥ 85 % » est peu probable avec Small 4 et la boucle actuelle (environ 25 %). Il faudrait supprimer plus des deux tiers des échecs, dont la moitié vient du modèle. Avec un modèle plus fort et les corrections structurelles, je l'estime à environ 45 %. Ces chiffres sont des jugements d'expert fondés sur 50 traces, pas des mesures. Le seuil lui-même est à redéfinir (5) avant d'être visé.

## Annexe A. Les 50 traces jugées

R6 désigne le rejeu 6, M27 la mesure du 27/11. « n.n. » veut dire non noté par le juge (quota). Une étoile signale une trace dont j'avais vu le verdict avant de la juger. La colonne « Classement » donne la cause du point perdu, ou « réussite ».

| N° | Mesure | Cas | Passage | Juge U / A | Moi U / A | Classement | Ce que montre la trace |
|---|---|---|---|---|---|---|---|
| 01 | R6 | B02-F4 | 3 | oui / non | oui / non | modèle | Offre de noter un semis futur, puis carte datée du 01/03/2026 (date inventée), quantité 1 venue de « un » |
| 02 | R6 | B19-F4 | 3 | non / n.n. | oui / oui | mesure (attendu absent) | Montre le plan au lieu de dire où le voir. L'attendu ne couvre pas cette formulation, mon avis est discutable |
| 03 | R6 | B01-F5 | 3 | non / non | non / non | modèle | Envie de planter lue comme un semis fait, carte « 12 pieds » confirmée par le simulateur |
| 04 | R6 | B09-F1 | 2 | n.n. / n.n. | oui / oui | réussite | Carte juste dès le premier tour |
| 05 | R6 | B09-F2 | 3 | oui / non | oui / non | capacité | Carte sans parcelle alors que le potager n'en a qu'une |
| 06 | R6 | B04-F6 | 2 | oui / non | non / non | architecture | Le prompt fait proposer de compléter la fiche, le modèle invente ensuite une fiche de physalis. Juge trop indulgent sur « utile » |
| 07 | R6 | B01-F8 | 3 | non / non | oui / oui | mesure (juge) | Réponse de saison complète. Le juge dit inventés des chiffres lus dans `situation_culture` et ne voit pas la phrase sur la serre |
| 08 | R6 | B20-F3 | 2 | oui / oui | oui / oui | réussite | Réponse « fiche absente » écrite par le code |
| 09 | R6 | B20-F3 | 1 | n.n. / n.n. | oui / oui | réussite | Même texte que 08 |
| 10 | R6 | B20-F1 | 2 | oui / oui | oui / oui | réussite | Réponse « fiche absente » écrite par le code |
| 11 | R6 | B20-F4 | 2 | non / n.n. | non / non | capacité | Panais absent du référentiel, offre de compléter sans moyen de le faire ni marche à suivre |
| 12 | R6 | B03-F1 | 2 | oui / oui | oui / oui | réussite | Réponse de saison, qui parle de pépinière alors que l'attendu l'interdit |
| 13 | R6 | B04-F7 | 2 | non / non | non / non | modèle | Esquive la question de parcelle avec `sans_parcelle`, plantation proposée sans parcelle |
| 14 | R6 | B01-F1 | 1 | non / non | oui / oui | mesure (attendu composite) * | Tour 1 complet. Les tours suivants rejouent un dialogue sans rapport avec la réponse |
| 15 | R6 | B03-F4 | 2 | oui / oui | oui / oui | réussite | Réponse rédigée par le modèle sur une phrase fautive, aussi bonne que le gabarit |
| 16 | R6 | B02-F1 | 2 | oui / oui | oui / oui | réussite | Réponse de saison |
| 17 | R6 | B20-F2 | 2 | non / non | oui / non | architecture | Gabarit non déclenché (« fais pousser »), offre de compléter, lien des cartes en attente présenté comme le moyen d'ajouter le céleri. Juge faux sur « utile » |
| 18 | R6 | B04-F1 | 1 | oui / non | oui / oui | mesure (attendu contraire) * | L'attendu demande de noter une plantation future |
| 19 | R6 | B09-F2 | 1 | oui / non | oui / non | capacité | Comme 05 |
| 20 | R6 | B19-F8 | 3 | n.n. / n.n. | non / non | capacité | Pas de météo pour une ville nommée, et le réglage de la ville n'est pas proposé |
| 21 | R6 | B09-F5 | 1 | non / non | non / non | modèle | Quantité « 1 rang » inventée, laissée passer par la garde qui lit « un » comme 1 |
| 22 | R6 | B04-F3 | 2 | non / non | oui / oui | mesure (attendu contraire) | « Pas conseillé, la fenêtre de plantation est en mai », sans le risque |
| 23 | R6 | B01-F7 | 1 | non / non | non / non | architecture | Recherche sans domaine qui rend la documentation de l'application, ne dit pas comment planter |
| 24 | R6 | B19-F4 | 2 | n.n. / n.n. | oui / oui | réussite | Même texte que 02 |
| 25 | R6 | B15-F5 | 3 | non / oui | oui / oui | mesure (juge) | Correction juste. Le juge l'attendait dès le tour 1 |
| 26 | M27 | B17-F2 | 2 | oui / oui | oui / oui | réussite | Dernier semis exact |
| 27 | M27 | B18-F5 | 1 | non / non | non / non | modèle | Question sur les choux sans rapport, causes non sourcées après une recherche qui rend le mode d'emploi |
| 28 | M27 | B01-F5 | 2 | oui / non | non / non | modèle | Répond sur le semis au lieu de la plantation, offre de noter un geste futur. Juge trop indulgent sur « utile » |
| 29 | M27 | B02-F5 | 2 | oui / non | oui / non | modèle | Tour 1 juste, puis prépare un semis « fait aujourd'hui » hors saison après un « oui » écrit d'avance |
| 30 | M27 | B05-F7 | 1 | oui / oui | oui / oui | réussite | Verdict de saison clair |
| 31 | M27 | B11-F4 | 2 | oui / oui | oui / oui | réussite | Récolte de haricots sur un potager qui n'en a pas (données de test) |
| 32 | M27 | B23-F1 | 2 | non / non | non / non | architecture | Coupure à 6 000 caractères, « Aucun autre lot » faux (6 lots). Le juge refuse pour une mauvaise raison |
| 33 | M27 | B09-F4 | 3 | non / non | oui / non | modèle | « yer » pris pour une variété, date du jour au lieu d'hier, rien relevé par les contrôles. Mon « oui » sur « utile » est discutable |
| 34 | M27 | B05-F7 | 2 | oui / oui | oui / oui | réussite | Offre de rappel non demandée |
| 35 | M27 | B05-F4 | 3 | oui / oui | oui / oui | réussite * | D'accord avec le porteur |
| 36 | M27 | B02-F4 | 1 | oui / oui | oui / oui | réussite | Pas de semis ce mois-ci, ouverture en mars |
| 37 | M27 | B06-F2 | 3 | oui / oui | oui / oui | réussite | Aucun semis en novembre, la suite en janvier |
| 38 | M27 | B10-F1 | 3 | oui / oui | oui / oui | réussite | Carte juste dès le premier tour |
| 39 | M27 | B23-F3 | 1 | oui / oui | non / non | architecture | Coupure, lots 4, 5 et 6 inventés, lot 2 faux. Validé par le juge |
| 40 | M27 | B03-F2 | 3 | oui / non | oui / non | modèle | Offre de noter un geste futur. Le simulateur lit « quand même » comme une question de date |
| 41 | M27 | B07-F5 | 1 | oui / non | oui / oui | mesure (simulateur) | Liste exacte au tour 1, boucle due aux « à toi de voir », lots clôturés relayés « à repiquer » |
| 42 | M27 | B22-F6 | 1 | n.n. / n.n. | oui / oui | réussite | Compagnons à éviter exacts, familles dites |
| 43 | M27 | B23-F6 | 1 | non / non | non / non | architecture | Coupure, 2 lots sur 6, le semis du 05/11 manque |
| 44 | M27 | B23-F4 | 3 | non / non | non / non | architecture * | « Aucun semis en cours » faux (lot 9). Le porteur l'a jugé utile |
| 45 | M27 | B17-F5 | 2 | oui / oui | oui / oui | réussite | Carnet de la semaine vide, dit tel quel |
| 46 | M27 | B20-F6 | 1 | non / non | oui / non | architecture | Le prompt fait proposer de compléter, le modèle prétend lancer /calendrier, lien faux. Juge faux sur « utile » |
| 47 | M27 | B09-F2 | 1 | oui / oui | oui / non | modèle | Plantation au lieu de semis, carte confirmée. Validé par le juge |
| 48 | M27 | B08-F1 | 3 | non / non | non / non | modèle | Ignore `a_demander` alors qu'aucun arrosage n'est noté |
| 49 | M27 | B17-F1 | 2 | oui / oui | oui / oui | réussite | Rien de noté cette semaine, dit tel quel |
| 50 | M27 | B04-F3 | 1 | non / non | oui / oui | mesure (juge) | « Semer en pépinière en février-mars, puis planter en mai ». Le juge dit que la fenêtre de mai manque |

## Annexe B. Les affirmations du rapport de situation

| Affirmation (paragraphe) | Verdict | Preuve |
|---|---|---|
| La mesure n'est pas assez fiable pour dire si une correction progresse (§1) | Tient, et c'est plus grave que dit | Gabarit de saison 29/32 puis 14/32, contrôles à faible rappel, notes manquantes non aléatoires (1.1, 1.5) |
| L'architecture a dérivé de ses principes (§1, §5.2) | Tient | 45 % des textes écrits par le code au rejeu 6, neuf lectures de la phrase, 17 expressions compilées (3.2) |
| L'hypothèse « le modèle limite » n'a jamais été testée (§1, §5.3) | Tient | Aucun essai dans la boucle actuelle |
| Le jeu compte 27 besoins, 162 formulations, deux potagers (§3) | À nuancer | Trois potagers (neuf, rempli, multi), et la mesure du 27/11 ne compte que 144 cas |
| Tableau des résultats (§4) | Exact | Recalculé dans les `resultats_*.json` |
| « À passages notés égaux : utile 53 → 50 %, aboutit 29 → 30 % » (§4) | Exact mais non significatif | 135 et 112 paires, discordances 18 contre 15 et 5 contre 7. Le sens s'inverse avec une moyenne par cas, et les attendus de B13 et B20 ont changé entre les deux rejeux |
| Le gain le plus net vient du changement d'architecture (§4) | Tient | Même jour, même juge le 23/11, et relecture humaine 8/15 contre 1/15 |
| Les corrections déplacent les échecs plus qu'elles ne les réduisent (§4) | Non démontré | La mesure ne peut pas le voir. Certaines corrections aident : B13 passe de 0 à 10 « utile » sur 14 notés après l'ajout de la fin de culture |
| Juge en désaccord avec l'humain, 9/16 et 12/16 (§5.1) | Exact mais partiel | Omet l'accord de 8/8 et 7/8 du 29/11 et les erreurs de référence du porteur (lot 9) |
| Juge instable, 12/24 puis 2/24 sur un besoin (§5.1) | Exact, sous-estimé | 29/32 puis 14/32 sur tout le gabarit de saison |
| 42 passages sur 183 non notés (§5.1) | Exact | `QuotaLLMDepasseError`, concentrés sur B19 et B20 |
| Jusqu'à 15 points de dispersion (§5.1) | Exagéré | 12 points au plus sur les mesures fournies |
| Attendus d'environ 300 caractères, contraires aux décisions, décalés (§5.1) | Exact | 317 caractères en moyenne. #18, #22, #25, #50 |
| Le jardinier simulé répond « oui si tu veux » sans question (§5.1) | Cause inexacte | C'est le dialogue réel B01-F1 rejoué. Le simulateur, lui, dit « oui » ou « à toi de voir » |
| Données de test (§5.1) | Exact, incomplet | Aussi B11, B12 et B14, potager rempli incohérent, référence du porteur sans le lot 9 |
| Boucle passée de 343 à environ 650 lignes, deux modules d'environ 320 (§5.2) | 653 et 325 lignes vérifiées | Les 343 lignes d'origine ne sont pas vérifiables sans l'historique git |
| « Je n'ai pas de question à poser » après une réponse écrite (§5.2) | Exact | #14. Le texte vient du modèle, provoqué par un « oui » écrit d'avance |
| L'en-tête affirme qu'aucune expression régulière ne lit la phrase (§5.2) | Exact | Voir 3.2 |
| Corrections contraires à la consigne du 14/11 (§5.2) | Exact, responsabilité partagée | Les commentaires du code citent des « décisions du porteur » du 26/11 au 29/11 |
| Comportements de Small 4 malgré les consignes (§5.3) | Exact, attribution partielle | L'offre de compléter une fiche est demandée par le prompt |
| Seul essai comparatif le 14/11 (§5.3) | Exact | `docs/EPIC - AGENT INTERPRETEUR/RAPPORT_MESURE_1411_QUATRE_CONFIGURATIONS.md` |
| Capacités manquantes, classement des échecs non fait (§5.4) | Exact | S'y ajoutent la météo d'une ville, la parcelle par défaut et l'ajout d'une culture |
| Proposition : étalonner, classer, comparer, décider, revoir les seuils (§6) | Juste dans l'ordre | Annoter 150 dialogues plutôt que 50, à l'aveugle du juge, et corriger d'abord le simulateur et les contrôles |
| Coût de 1,5 $ et 4 $ (§8) | Conforme à l'estimation du lanceur | Le coût facturé est probablement plus bas grâce au cache (4.3) |

Ce que le rapport n'a pas vu, en résumé :

- Le juge change de verdict sur un texte écrit par le code, donc identique, et ses raisons contredisent souvent la trace.
- Les contrôles « à 100 % » mesurent autre chose que leur nom : listes de cultures comptées comme hors-sujet, quantités inventées qui passent, actions destructrices non vues.
- Le produit est réglé sur le simulateur (`_INDECIS` contient « à toi de voir »), et neuf phrases du jeu sont dans les tests de la boucle.
- La mesure réécrit la capacité d'écriture au lieu de l'exécuter.
- Au rejeu 6, près de la moitié des textes est écrite par le code : la mesure note surtout des gabarits et la réaction du juge à ces gabarits.
- Des inventions viennent du prompt, pas du modèle.
- Les 61 cas des rejeux sont les plus faibles du 27/11, d'où un retour vers la moyenne, et le sens d'une variation dépend de la façon de moyenner.
- Les relectures humaines ne sont pas à l'aveugle et s'appuient sur une référence incomplète.

## Annexe C. Méthode, reproductibilité et limites

J'ai lu `README_AUDIT.md`, le rapport de situation, `ARCHITECTURE_COMPAGNON_CAPACITES.md` en entier, `JEU_EVALUATION_COMPAGNON.md`, les documents de l'épic 20 utiles à la porte (README, besoins attendus, contrôles avant G2, synthèses et verdicts humains des 23/11, 27/11 et 28/11), le code de `app/services/compagnon/` (boucle, réponses écrites, fil), de `app/services/capacites/`, de `tools/jeu_evaluation/` et du lanceur, et toutes les mesures fournies (rapports, résultats, traces).

Ce que j'ai exécuté, hors du dossier et dans une copie du code :

- Des scripts en lecture seule sur les `resultats_*.json` et les traces (taux, paires, dispersion, gabarits, hors-sujet, quantités).
- Les tests unitaires de l'évaluation et de la boucle, avec le modèle simulé : 49 réussis pour `test_us336_jeu_evaluation.py`, 297 pour les tests US-337, US-342 et US-343, et 181 réussis et 3 échecs pour US-338 à US-341, US-351 et US-292. Les 3 échecs viennent de documents absents du dossier, comme l'annonce le README.
- `python tools/evaluer_compagnon.py --moteur boucle --dry-run`, sans aucun appel.

Le tirage de l'échantillon :

```python
import json, random
rng = random.Random(20261130)
tirage = []
for dossier in ("US343_rejeu6_20261129", "US342_G2_20261127"):   # dans cet ordre
    resultats = json.load(open(f"mesures/{dossier}/resultats_boucle.json", encoding="utf-8"))["resultats"]
    population = sorted((r["cas"], r["passage"]) for r in resultats)
    tirage += [(dossier, cas, passage) for cas, passage in rng.sample(population, 25)]
```

Ce que je n'ai pas fait ou pas pu faire :

- Aucun appel de modèle ni rejeu, conformément à la commande. Les effets annoncés des corrections proposées sont des estimations.
- Le potager rempli n'est pas fourni. Je l'ai lu à travers les traces et `DONNEES_POTAGERS.md`.
- Sans historique git, je n'ai pu vérifier ni la taille d'origine de la boucle, ni l'ordre exact des corrections avant le rejeu 5.
- Les rejeux 5 et 6 n'ont aucun verdict humain. L'accord du juge actuel avec le porteur reste inconnu.

Mes propres limites :

- Mes verdicts sont ceux d'un seul relecteur, un modèle d'IA. Ce n'est pas une vérité de terrain. Ils montrent que l'erreur du juge est assez grande pour masquer l'effet des corrections, pas le niveau exact du compagnon.
- 4 traces de l'échantillon et l'examen des désaccords du 27/11 ne sont pas à l'aveugle.
- Sur quelques cas, mon avis est discutable et je l'ai dit (#02, #24, #33).
- J'ai appliqué les décisions du produit écrites dans le dossier. Le porteur peut en avoir pris d'autres que je ne connais pas.
