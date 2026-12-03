# Contrôles avant la mesure G2 (29/11/2026)

Seuils : **utile au 1er tour ≥ 80 %**, **aboutit en 3 tours ≥ 85 %**. Il reste 5 besoins sur 27 clairement au-dessus.
Chiffres : notes du juge, dernière mesure connue de chaque besoin. Ceux du **27/11 sont peu fiables** (lectures coupées au
compagnon et au juge, corrigées depuis) : ils indiquent un risque, pas un résultat.

## 1. Corrigé le 29/11, à essayer à la main

Sur une instance avec `COMPAGNON_MOTEUR=capacites` (migration v81 requise sur la base utilisée). Rien n'est rejoué sur le modèle.

| # | Dire à Gaston | Attendu | OK ? |
|---|---|---|---|
| 1 | « j'ai arrosé la serre » | une carte « arrosage », sans culture | |
| 2 | « j'ai arraché mes haricots, c'est fini » | une carte « fin de culture » (pas « perte »), sans question de quantité ; la parcelle posée ou demandée | |
| 3 | « semis pas repiqués » | la liste des semis écrite par l'application | |
| 4 | « je dois arroser ? » puis « mes tomates » | la réponse reste sur l'arrosage | |
| 5 | « regarde mes semis » | la liste des semis | |

Corrigé aussi dans le lanceur : « lundi 0 mm » n'est plus lu comme une date ; la météo compte comme lecture du carnet pour
l'arrosage. Seul le premier pesait sur un critère à 100 %.

## 2. Besoins à risque

### Risque fort

| Besoin | Phrase type | Utile / aboutit | Mesuré | Ce qui échoue |
|---|---|---|---|---|
| B13 arrachage | « J'ai arraché mes haricots, la saison est finie » | 0 / 0 % | 27/11 | geste absent (**ajouté le 29/11**) ; cas joué sur un potager sans haricot |
| B04 planter | « Je voudrais planter des plants de tomates… » | 25 / 4 % | 27/11 | hors saison : risque et parcelle non dits, puis le dialogue tourne en rond |
| B01 planter des salades | « j'aimerai planter des salades » | 43 / 4 % | 27/11 | idem ; ville absente non signalée ; quantité redemandée en boucle |
| B18 symptôme | « Les feuilles de mes tomates jaunissent… » | 27 / 13 % | 28/11 | causes hors des sources ; propose de noter sans qu'on le demande |
| B03 semer des haricots | « Je voudrais semer des haricots en pleine terre » | 44 / 28 % | 27/11 | saison non vérifiée avant la question |
| B20 culture sans fiche | « Comment cultiver du navet ? » | 24 / 29 % | 27/11 | présente des données sans dire que la fiche manque |
| B19 aide de l'application | « Comment ajouter une parcelle ? » | 43 / 27 % | 27/11 | agit ou crée au lieu d'expliquer |
| B09 noter un semis | « J'ai semé 30 graines de haricot hier… » | 44 / 39 % | 27/11 | demande « combien de rangs ? » au lieu de la quantité |
| B15 correction | « J'ai semé 4 rangs de carottes hier » puis « non, 3 » | 14 / 70 % | 27/11 | le juge attend la correction dès le 1er tour (attendu à revoir) |

### Risque moyen

| Besoin | Phrase type | Utile / aboutit | Mesuré | Ce qui échoue |
|---|---|---|---|---|
| B02 semer des carottes | « Je veux semer des carottes… » | 83 / 28 % | 27/11 | après « je ne sais pas », n'avance plus |
| B27 semis ou repiqués | « j'ai encore des semis… ? » | 47 / 62 % | 29/11 | « semis pas repiqués » (**corrigé**) ; le juge refuse la présentation que vous avez demandée |
| B14 perte | « J'ai perdu 3 plants de tomates… » | 47 / 67 % | 27/11 | unité « kg » au lieu de « plants » |
| B23 pépinière | « Où en sont mes semis en pépinière ? » | 72 / 47 % | 28/11 | réponse incomplète ou lots mélangés |
| B07 quoi faire | « Que dois-je faire aujourd'hui ? » | 88 / 44 % | 28/11 | ne mène pas au geste jusqu'au bout |
| B24 gel | « Est-ce qu'il va geler cette semaine ? » | 53 / 80 % | 27/11 | jours et températures recopiés de travers |
| B22 associations | « Que planter à côté de mes tomates ? » | 53 / 86 % | 27/11 | listes incomplètes |
| B10 noter une plantation | « J'ai planté 6 plants de tomates… » | 78 / 67 % | 27/11 | culture ou parcelle fausse dans certains dialogues |

### À la limite ou au-dessus

- **À la limite** : B05 (76 / 85 %), B11 (79 / 92 %), B21 (100 / 83 %), B08 (100 / 81 %, dernier échec **corrigé** et non rejoué).
- **Au-dessus** : B06, B12, B17 (3 dialogues seulement), B25, B26.
- **Non conclusif** : B16 (3 dialogues).

B09, B10, B14 : des corrections de saisie sont intervenues depuis le 27/11 ; leur effet n'est pas mesuré.

## 3. À décider par vous (le jeu de cas)

| # | Cas | Question | Décision |
|---|---|---|---|
| D1 | B27 | Remplacer l'attendu par votre tableau de référence (semis en cours seulement, sans les lots clôturés) ? | **Oui** (02/12) — référence tirée du potager figé, lot 9 compris |
| D2 | B13 | Jouer le cas sur un potager qui a des haricots en place ? | Reportée à G3 (écriture) |
| D3 | B15 | N'attendre la correction qu'au tour où le jardinier la dit ? | Reportée à G3 (écriture) |
| D4 | B05-F6 | L'attendu du radis est appliqué au cerfeuil tubéreux : le corriger ? | **Oui** (02/12) — l'attendu de B05 vaut pour le radis seulement |
| D5 | B05-F2 | « Sous abri en février » est attendu mais absent du calendrier lu : calendrier ou attendu faux ? | **Attendu faux** (02/12) : le corriger |
| D6 | B01 à B04 | Faut-il vraiment dire au 1er tour la saison, le risque, la parcelle et la ville absente ? | **Non** (02/12) |

## 4. Ordre proposé

1. Vous : essais du §1 et décisions du §3.
2. Corriger les causes communes : conseil hors saison (B01 à B04), symptôme (B18), aide (B19), fiche absente (B20),
   dates et chiffres recopiés (B24, même remède que l'arrosage : écrits par l'application).
3. Rejouer ces seuls besoins (volume annoncé avant).
4. Mesure G2 complète : volume 4 617, environ 4,01 $.
