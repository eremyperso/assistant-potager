# Étude : un LLM plus récent suffit-il à libérer Gaston ?

*26/12/2026, code lu à v3.164.5 (e559394). Six agents d'étude, constats clés revérifiés dans le code. Aucun appel aux
clés du projet, aucune écriture au carnet. Rédigée par Claude : un des modèles comparés est de la même famille, d'où la
recommandation d'un essai noté à l'aveugle.*

## Réponse

Un modèle plus récent aiderait, mais **pas seul**. Trois freins sont dans l'application, pas dans le modèle :

1. le code remplace ou coupe une bonne partie de ce que le modèle écrit ;
2. Gaston n'a pas les outils pour faire ce que l'application sait faire ;
3. il ne sait pas quel écran est ouvert et ne pilote pas la PWA.

## 1. Le bridage (vérifié dans `app/services/compagnon/boucle.py`)

- **Consigne** : environ 4 000 caractères, une vingtaine de phrases sur 31 portent une interdiction. « Simplement et
  court », « aucun conseil général », « réponds à sa question, puis arrête-toi ». Rien sur la chaleur ni la relance.
- **Textes remplacés** (`_composer`, l. 717-745) : dès que la réponse touche une carte, l'arrosage, les tâches, la saison, les
  semis ou le stock, le texte du modèle est jeté au profit d'un bloc écrit par le code. Pour le bilan, seule une courte
  introduction sans chiffre survit.
- **Textes coupés** (`reponses_ecrites.py`) : tout ce qui suit « conseil général », les phrases chiffrées sans source, les
  questions du modèle quand l'application propose un complément.
- **Contexte perdu** : l'écran, la parcelle ou le rang ouverts sont enregistrés mais jamais transmis au modèle. Le prénom et
  le registre non plus.
- **Telegram** : encore l'ancien moteur (US-346).

À garder : confirmation avant toute écriture, refus des doses et produits, contrôle des chiffres. Le 25/12, sans le code,
25 passages fautifs sur 330 ; avec, 2.

## 2. La couverture des fonctions

| | Fonctions | Couvertes | Partielles | Absentes |
|---|---|---|---|---|
| Lire | 18 | 12 | 3 | 3 |
| Faire | 26 | 5 | 5 | 16 |
| **Total** | **44** | **17 (39 %)** | 8 | 19 |

Découpage en 44 fonctions fait pour cette étude : un ordre de grandeur. « Couvert » veut dire qu'un outil existe.

- **Gestes** : 8 types sur 22. Manquent désherber, pailler, tailler, amender, traiter, la levée…
- **Absents** : corriger ou annuler un geste, renommer une parcelle, rappels, clore ou déplacer un lot.
- **Le connecteur MCP a plus d'outils que Gaston** : commandes de parcelle et corrections lui sont retirées
  (`CAPACITES_ECARTEES`), en attente d'US-344 et US-345.
- **PWA** : aucune action d'interface, seulement des liens qui rechargent la page. Lien Statistiques ignoré ; lien vers une
  parcelle sans effet (nom envoyé, numéro attendu) : les deux réparés le même jour, non commités. Aucune US trouvée pour un vrai pilotage de l'interface.

## 3. Ce que disent les mesures passées

- Le plus gros gain à protocole égal vient de l'architecture : 21/16 % à 43/40 % (utile / aboutit) le 23/11, même modèle.
- Mistral Large 4 dans la même boucle, le 09/12 : 82/76 % contre 79/76 % pour Small 4. Pas de gain net, mais raisonnement
  mal réglé et consigne écrite pour Small 4.
- **Aucun modèle d'une autre famille n'a jamais tourné dans la boucle de Gaston.**
- **Le naturel n'est pas noté** : la consigne du juge dit « Tu ne juges ni le style ni la longueur » (`juge.py:46`). Les
  écritures sont hors des 110 cas. Les 88 % ne contredisent donc pas le ressenti du porteur.

## 4. Essai du 26/12 : mêmes outils, sans la surcouche

Une conversation de 7 messages, sur le vrai carnet, par le connecteur MCP, lecture seule. Un seul passage : un indice, pas
une mesure. Gaston actuel n'a pas joué cette conversation (appel payant).

| | Haiku | Sonnet |
|---|---|---|
| Fil et corrections (« non, avant-hier, plutôt douze ») | tenus | tenus |
| Recul sur les données | conseille de cueillir des tomates fin décembre | « je les imagine finis, dis-moi ce qui est debout » |
| Tomates de l'année | 13 kg (le bilan) | 18 kg (le carnet), et signale l'écart |
| « Résume en une phrase » | liste reprise en une phrase | une vraie phrase |

Freins venus des outils, pour les deux : aucun potager actif, liste « à faire » encombrée de rappels d'avril, carnet noyé
par la météo, peu d'agronomie trouvée, pas de « quoi de neuf depuis telle date », 30 appels par minute au connecteur.

**Défaut de données trouvé** : le bilan 2026 des tomates (Cormeilles) affiche 13 kg, le carnet en porte 18. Manquent 3 kg
notés sans parcelle et 2 kg de cerise notés sur une autre parcelle que leur plantation, sans avertissement.

## 5. Les modèles (prix en $ par million de jetons)

| Modèle | Entrée / cache / sortie | Outils, test indépendant | 1er mot | Remarque |
|---|---|---|---|---|
| Mistral Small 4 (actuel) | 0,15 / — / 0,60 | 0,6 % (avec raisonnement) | 1,5 s (sans raisonnement) | stable, Europe |
| Mistral 5 Nano | 0,105 / 0,0125 / 0,30 | 75 % à l'effort maximal | 27 s à cet effort | **préversion** |
| Claude Haiku 5.5 | 0,10 / 0,01 / 0,50 | 26 % (effort bas) | 5,2 s | |
| **Claude Sonnet 5.6** | 2 / 0,10 / 10 | 74 % (bas) | 6,5 s | pas d'Europe en API directe |
| **GPT-6.2 Sol** | 2 / 0,10 / 10 | 53 % (bas) | 1,6 s | Europe sur demande |
| Gemini Helium | 1,50 / 0,075 / 7,50 | 61 % (bas) | 3,5 s | Europe non garantie |

Test : AutomationBench (Artificial Analysis), tâches de bureautique, sans doute en anglais. Vérifiés à la source : prix de
Sonnet, de Small 4 et de Nano. Les lignes OpenAI et Google viennent d'un résumé automatique des pages officielles.

- **Mistral 5 Nano** : en préversion publique. Les conditions Mistral (§4.3) présentent les modèles en préversion comme
  destinés aux tests, réservés à un usage professionnel, avec entraînement sur les données et sans refus possible. Que
  « Public Preview » relève de cette clause est très probable, à confirmer. À éviter avec de vrais testeurs.
- **Coût** pour un usager très actif (300 messages par mois) : Small 4, moins de 1,50 $ ; Sonnet ou Sol, environ 6 à 18 $
  selon le cache et le raisonnement (hypothèse : 3 appels par message).
- **Attente** : un message fait 2 à 3 appels. Sans affichage au fil de l'eau (absent aujourd'hui), Sonnet paraîtrait lent :
  Small 4 répond en 1,4 s en médiane.

## 6. Recommandation

1. **Un mode « libre » de Gaston, derrière un interrupteur** : consigne courte et positive ; les blocs calculés deviennent des
   données que le modèle raconte ; écran et profil transmis ; conseils généraux permis s'ils sont annoncés comme tels.
   Restent : confirmation des écritures, pas de doses, contrôle des chiffres.
2. **Un essai à l'aveugle** : une douzaine de conversations neuves, écrites par le porteur ou un proche, dont des gestes et
   des demandes d'écran. Gaston actuel, puis le mode libre avec Small 4, Sonnet 5.6 et GPT-6.2 Sol. Le porteur note sans
   savoir qui parle. Le bras « libre + Small 4 » dit la part du modèle et celle de la surcouche. Ordre de grandeur : 5 à 10 $.
3. **Ensuite, les mains** : US-344 et US-345, les 14 types de gestes manquants, puis de vraies actions dans la PWA (ouvrir,
   filtrer, sélectionner, préremplir) et l'affichage au fil de l'eau. US-346 pour Telegram.

## 7. Décisions antérieures que cela remet en cause

- « Compagnon = Mistral 5 Nano » (26/12).
- « Aucun conseil général », complément « sans chiffres, après accord » (23/12).
- US-344 et US-345 seulement après la porte G2 (17/12).
- La porte G2 elle-même : elle ne note pas le naturel.

## Non vérifié

Qualité d'un modèle Claude, OpenAI ou Google dans la boucle de Gaston ; attente réelle depuis la France ; réglages du serveur
de production.
