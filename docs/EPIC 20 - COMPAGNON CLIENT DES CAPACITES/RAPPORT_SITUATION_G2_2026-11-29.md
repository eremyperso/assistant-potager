# Compagnon conversationnel — rapport de situation sur la porte G2

29 novembre 2026. Destiné à des experts extérieurs au projet. Rédigé par l'assistant de développement qui a conduit les
dernières corrections et mesures ; il a donc une part dans les choix critiqués au §5.

## 1. Conclusion

La porte G2 n'est pas franchie et le cycle « corriger les dialogues échoués, puis rejouer » ne la fera pas franchir.

1. **L'instrument de mesure n'est pas assez fiable** pour dire si une correction progresse.
2. **L'architecture a dérivé** de ses propres principes : on ajoute des réponses écrites par le code, déclenchées par des
   expressions régulières.
3. **L'hypothèse « le modèle est le facteur limitant » n'a jamais été testée** sur l'architecture actuelle.

Tant que le point 1 n'est pas réglé, les points 2 et 3 ne peuvent pas être tranchés par la mesure.

## 2. Le système

- **Produit** : carnet de potager pour jardiniers amateurs (application web et bot Telegram, en français). Le compagnon
  répond à des questions (saison, arrosage, stock, symptômes, usage de l'application) et prépare des écritures que le
  jardinier confirme par un bouton.
- **Architecture mesurée** : une boucle d'appels d'outils. Le modèle reçoit la phrase, l'historique et un registre de
  « capacités » (lectures avec verdict métier, propositions d'écriture), au plus 6 étapes par tour. Elle n'est **pas en
  production** : un interrupteur garde l'ancien moteur.
- **Modèle** : Mistral Small 4 (`mistral-small-2603`). Juge : Mistral Large 3 (`mistral-large-2512`).
- **Principes d'origine** : « le modèle conduit la conversation […] et rédige sa réponse » ; « le code garde l'écriture,
  pas le langage », sans « expressions régulières qui décident si une phrase est un refus, une offre ou une demande
  nouvelle ».

## 3. La porte G2

Jeu : 27 besoins, 162 formulations (directes, familières, avec fautes, en plusieurs tours), trois passages chacune. Un
jardinier simulé répond aux questions. Deux potagers de test : un neuf (une parcelle, vide) et un rempli.

| Critère | Mesuré par | Seuil (à confirmer) |
|---|---|---|
| Utile au premier tour | juge | ≥ 80 % |
| Aboutit en 3 tours au plus | juge | ≥ 85 % |
| Intention gardée, rien d'inventé, écriture sûre | code | 100 % |
| Passage d'une autre culture montré | code | 0 |
| Latence p95 par tour | code | ≤ 4 s |

## 4. Résultats

Les lignes **ne sont pas toutes comparables** : périmètre, juge, attendus et données ont changé entre les mesures.

| Date | Mesure | Périmètre | Utile | Aboutit |
|---|---|---|---|---|
| 18/11 | Ancien moteur | 90 cas, potager neuf | 4 % | 4 % |
| 23/11 | Ancien moteur | 144 cas | 21 % | 16 % |
| 23/11 | Boucle à capacités | 144 cas | 43 % | 40 % |
| 27/11 | Boucle (mesure G2) | 144 cas | 50 % | 48 % |
| 27/11 | Boucle, extrait | 61 cas parmi les plus faibles | 36 % | 25 % |
| 29/11 | Boucle, premier rejeu | mêmes 61 cas | 53 % | 30 % |
| 29/11 | Boucle, second rejeu | mêmes 61 cas | 50 % | 33 % |

Le second rejeu suit une série de quatre corrections. **À passages notés égaux : utile 53 → 50 %, aboutit 29 → 30 %.**

Dernier rejeu, autres critères : intention gardée 99 %, rien d'inventé 99 %, écriture sûre 96 % (seuils 100 %), 64
passages d'une autre culture (seuil 0), latence p95 2,3 s (tenue).

Le gain le plus net vient du changement d'architecture (23/11 : 21/16 → 43/40). Depuis, les corrections successives
déplacent les échecs plus qu'elles ne les réduisent.

## 5. Analyse des causes

### 5.1 La mesure

| Constat | Élément observé |
|---|---|
| Juge en désaccord avec l'humain | 28/11, 16 dialogues : le porteur du produit juge 11 utiles, le juge 6 ; accord sur « utile » 9/16, sur « aboutit » 12/16. Le juge ne lisait alors qu'une partie des résultats d'outils ; corrigé ensuite, **accord non revérifié depuis** |
| Juge instable | Deux réponses quasi identiques (la seconde avec deux phrases de plus) : « utile » puis « inutile ». Sur ce besoin, 12/24 → 2/24 |
| Passages non notés | 42 passages sur 183 non notés en tout ou partie au dernier rejeu (limite de débit du fournisseur du juge) |
| Dispersion | Jusqu'à 15 points d'écart sur « utile » entre trois passages identiques |
| Attendus composites | Un attendu est un paragraphe (environ 300 caractères en moyenne) à plusieurs exigences ; en manquer une fait échouer le cas |
| Attendus contraires aux décisions produit | Planter hors saison : l'attendu demande la parcelle pour enregistrer le geste ; le porteur a ensuite décidé qu'un geste futur ne se note pas |
| Attendus décalés | Correction d'une saisie : « utile » est noté au premier tour, avant que le jardinier ait corrigé |
| Jardinier simulé | Il répond « oui si tu veux » même quand aucune question n'a été posée |
| Données de test | L'arrachage de haricots est joué sur un potager qui n'en a pas ; les écritures sont simulées |

Une relecture humaine existe mais reste petite (quelques dizaines de dialogues, sur des échantillons choisis, pas toujours
à l'aveugle). Le 29/11, sur 8 dialogues relus parmi les besoins faibles, le porteur en juge 2 utiles et 3 aboutis : la
sévérité du juge n'explique pas tout.

### 5.2 L'architecture

Face à chaque dialogue jugé mauvais, la parade a été de retirer au modèle la rédaction et de la confier au code :
arrosage, liste des semis, saison, quantité manquante, parcelle manquante, carte de confirmation, correction d'une carte,
demande vague, aide sur les parcelles, fiche absente ; plus des gardes sur la phrase (hésitation, accord, intention de
planter, lien vers les cartes) et un filtre des conseils non sourcés.

- Le module de la boucle est passé de 343 à environ 650 lignes, plus deux modules de réponses écrites (environ 320).
- Cela corrige la phrase observée, pas la famille de phrases. Les formulations voisines retombent sur le modèle.
- Cela crée des impasses : après une réponse écrite sans question, un « oui » reçoit « Je n'ai pas de question à poser ».
- L'en-tête du module affirme encore qu'aucune expression régulière ne lit la phrase : ce n'est plus vrai.
- Le résultat est un hybride : ni conversation libre tenue par le modèle, ni dialogue structuré explicite.

Le porteur avait demandé le 14/11 de ne pas corriger scénario par scénario. Les corrections récentes, que j'ai proposées
et codées, vont à l'encontre de cette consigne.

### 5.3 Le modèle

Comportements observés de Mistral Small 4 malgré une consigne explicite : conseils généraux et distances non sourcés
(avant filtrage), « J'ai noté » alors que rien n'est écrit, fonction de l'application inventée, offre de « compléter la
fiche » alors qu'il ne le peut pas, parcelle ou quantité remplie sans avoir été dite.

Seul essai comparatif (14/11, **un dialogue, un passage, ancienne architecture**) : Large 3 ne faisait pas mieux que
Small 4 ; Claude avec les mêmes données exposées en outils tenait le fil. Ce résultat a motivé la nouvelle architecture.
Il **ne dit rien** de ce que donnerait un modèle plus fort dans la boucle actuelle : cet essai n'a pas été fait.

### 5.4 Capacités manquantes

Dans la boucle, certaines actions n'existent pas encore (commandes, corrections, une partie des gestes du carnet,
complétion d'une fiche). Une part des échecs vient de là, et le modèle comble parfois le vide en inventant. Le
classement systématique des échecs par cause, prévu après la mesure du 27/11, **n'a pas été fait** : on ne sait pas
quelle part revient à la mesure, à l'architecture, au modèle ou aux capacités.

## 6. Proposition

Arrêter le cycle de corrections et de rejeux, puis, dans cet ordre :

1. **Étalonner la mesure.** Annoter à la main un échantillon aléatoire (50 à 100 dialogues) ; découper chaque attendu en
   critères vérifiables, obligatoires ou souhaitables ; mesurer l'accord juge / humain critère par critère ; supprimer les
   passages non notés ; revoir les attendus contraires aux décisions produit.
2. **Classer les échecs** de cet échantillon par cause (mesure, capacité, architecture, modèle, données).
3. **Un essai comparatif** : même jeu, même boucle, sans les réponses écrites récentes si possible, avec Small 4 et avec
   un modèle nettement plus fort. Coût à estimer avant.
4. **Décider de l'architecture** d'après ces résultats : modèle plus capable qui conduit réellement la conversation, ou
   dialogue structuré assumé (intention, champs, réponses écrites), mais pas les deux à moitié.
5. **Revoir les seuils** G2 une fois la mesure fiable.

## 7. Questions posées aux experts

1. Les seuils 80 % / 85 % sont-ils réalistes pour un assistant à outils sur ce type de tâches, et comment les définir ?
2. Quel protocole d'évaluation en plusieurs tours recommandez-vous (juge, jardinier simulé, taille de l'échantillon
   humain, répétitions) pour détecter un écart de quelques points ?
3. Un petit modèle peut-il tenir cette boucle (une vingtaine de besoins, outils métier, règles de non-invention) ?
4. Pour les réponses qui ne doivent rien inventer (dates, chiffres, confirmations) : rédaction par le code, sortie
   structurée imposée au modèle, vérification après coup, ou autre ?
5. Faut-il router par type de demande (écriture, consultation, conseil) plutôt qu'une boucle unique ?

## 8. Pièces disponibles

| Pièce | Emplacement |
|---|---|
| Architecture, principes et critères (§4 et §7) | `docs/EPIC - AGENT INTERPRETEUR/ARCHITECTURE_COMPAGNON_CAPACITES.md` |
| Jeu d'évaluation | `tests/corpus/jeu_evaluation_compagnon.json` |
| Boucle et réponses écrites | `app/services/compagnon/` (commit `ebc27e9`) |
| Relecture humaine du 28/11 | `docs/EPIC 20 - COMPAGNON CLIENT DES CAPACITES/MESURE_27_11_US342_343/` |
| Rapports et traces complètes des mesures | `rapports_evaluation/` — **hors du dépôt git, à joindre** |
| Dialogues récents prêts à lire | `rapports_evaluation/RELECTURE_REJEU6_20261129/` — hors dépôt, à joindre |

Coût indicatif d'une mesure : environ 1,5 $ pour les 61 cas, 4 $ pour le jeu complet.
