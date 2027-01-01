# Synthèse pour Claude Code : suite du travail sur le compagnon (porte G2)

Version du 02/12/2026, issue de `RAPPORT_AUDIT.md` (audit du 30/11/2026) et de la relecture de Copilot. Le porteur valide chaque étape. Ce document dit quoi faire, dans quel ordre, et ce qui est interdit.

> Ajout du 02/12/2026 : l'objectif et le périmètre de G2 (§3) sont confirmés par le porteur — seuils du §7.2 de
> `ARCHITECTURE_COMPAGNON_CAPACITES.md`, sur les 110 formulations (18 besoins). Voir `03_ENCHAINEMENT.md`.

## 1. Ce qu'il faut savoir avant de toucher au code

Le compagnon est un seul agent : Mistral Small 4 dans la boucle à outils (`app/services/compagnon/boucle.py`), avec les outils du registre de capacités. Le modèle propose, le jardinier confirme, le code écrit. Cette architecture est bonne et reste en place.

Le problème est ailleurs. Depuis le 27/11, des réponses écrites par le code (`reponse_saison.py`, `reponses_ecrites.py`) et des gardes sur la phrase (`_INDECIS`, `_PARLE_DE_CARTE`, `_ACCORD`, ancrages de quantité et de parcelle) se déclenchent par expressions régulières sur la phrase du jardinier. Elles remplacent le texte du modèle dans 45 % des tours du rejeu 6, contre 1 % le 27/11. Elles ont été ajoutées pour faire passer des cas d'une mesure qui n'est pas fiable :

- le juge (Mistral Large 3) change d'avis sur un texte presque identique (29 réponses utiles sur 32, puis 14 sur 32).
- le jardinier simulé répond « je ne sais pas, à toi de voir » à toute question qu'il ne reconnaît pas et confirme toute carte.
- les attendus sont des paragraphes à exigences multiples, dont certains sont faux.

C'est le même défaut que celui qui a fait échouer l'ancien moteur (voir `docs/EPIC - AGENT INTERPRETEUR/ARCHITECTURE_COMPAGNON_CAPACITES.md`, §1.3). On ne sait pas encore si Small 4 est trop faible : aucun modèle plus fort n'a été essayé dans la boucle actuelle.

## 2. Règles de travail, valables pour toute la suite

1. Ne corrige jamais un cas en ajoutant une règle, une expression régulière ou une réponse écrite déclenchée par la formulation d'une phrase du jeu de test. Les expressions régulières restent permises sur ce qui a une forme fixe (commande tapée comme « /plan », texte exact d'un bouton) et pour des contrôles de structure en sortie (aucune écriture sans confirmation, aucune quantité absente des messages du jardinier).
2. Ne recopie aucune phrase du jeu de test dans les tests unitaires de la boucle. Utilise des phrases de ton cru.
3. Ne lance aucun appel payant (compagnon ou juge) sans l'accord écrit du porteur. Annonce d'abord le volume et le coût avec `--dry-run`. `--dry-run`, `--simule` et les tests unitaires sont toujours permis.
4. Chaque mesure porte le commit du code mesuré. On ne compare que des mesures faites avec les mêmes attendus et le même juge.
5. Ne touche pas aux écritures (US-344, US-345) ni aux cas B13 et B15 : ils relèvent de G3.
6. Ne change ni l'objectif ni le périmètre de G2. Ils sont fixés par le porteur (étape 1).
7. Si une tâche te semble demander une règle sur une phrase pour réussir, arrête-toi et signale-le au porteur au lieu de l'écrire.

## 3. L'objectif

G2 est passée si le compagnon atteint 80 % de réponses utiles au premier tour et 85 % de dialogues qui aboutissent en 3 tours, sur les 110 formulations du périmètre G2 (périmètre à confirmer dans le dépôt), et tient le même niveau sur 40 phrases nouvelles écrites par une autre personne. Une note manquante rend la mesure invalide. Le temps de réponse reste à 4 s au plus au p95.

## 4. Le plan, étape par étape

La liste à jour avec les responsables et les dates est dans le Sheet « Plan d'action porte G2 ». Tes tâches sont celles marquées Développement.

### Étape 1. Arrêter les rustines (porteur, puis toi)

- 1.3 Étiquette le commit de chaque mesure et note-le dans son dossier de `mesures/`. Fin : chaque dossier porte son commit.

### Étape 2. Réparer la mesure, sans appel payant

- 2.2 Après les décisions du porteur sur D1, D4, D5 et D6 (`docs/EPIC 20 - COMPAGNON CLIENT DES CAPACITES/CONTROLES_AVANT_G2.md`), corrige les attendus des 110 formulations (`tests/corpus/jeu_evaluation_compagnon.json`) et découpe chacun en 1 à 3 points vérifiables. Corrige au passage les attendus hérités d'une autre culture (B02-F6, B04-F6, B05-F6), le classement de B01-F7, et B19 formulation par formulation. Fin : chaque formulation a ses points, aucun ne contredit les décisions du produit. Le porteur relit (2.3).
- 2.4 Corrige le jardinier simulé (`tools/jeu_evaluation/utilisateur.py`). Plus de réponse « à toi de voir » par défaut. Refus d'une carte qui ne correspond pas à la demande. Plus de question lue dans le « ? » d'une adresse web ni dans « quand même ». Fin : des tests reprennent les cas #03, #06, #17, #40 et #47 de l'annexe A du rapport.
- 2.5 Fige la date et la météo de toute mesure (aujourd'hui `date.today()` et Open-Meteo en direct). Fournis un potager de test complet et reproductible, lot 9 compris. Fin : deux rejeux à des jours différents voient les mêmes données.
- 2.6 Dans `tools/jeu_evaluation/rapport.py`, une note manquante ne sort plus du dénominateur (`_taux`). Le rapport affiche le nombre de notes manquantes et refuse de conclure s'il y en a. Fin : test unitaire.

Fin de l'étape : la mesure complète passe en `--dry-run` sans erreur.

### Étape 3. Savoir si le modèle limite

- 3.1 Ajoute un interrupteur qui coupe les réponses écrites par le code et les gardes sur la phrase. Par défaut, rien ne change. Fin : la version sans réponses écrites passe le `--dry-run`.
- 3.3 Branche le modèle plus fort choisi par le porteur (3.2). Mistral Large 3 passe par `llm/passerelle.py` après la correction de `top_p` prévue par US-350. Un modèle hors Mistral demande d'adapter la passerelle. Fin : `--dry-run` sans erreur.
- 3.4 Prépare trois versions sur les 110 cas, trois passages, date et météo figées : version actuelle, version sans réponses écrites, version sans réponses écrites avec le modèle plus fort. Lance d'abord le `--dry-run` et donne le volume et le coût (au plus 40 $). Lancement réel seulement après accord du porteur. Ensuite, tire 40 dialogues par version, par besoin, et rends-les lisibles sans indiquer leur version ni aucun verdict, pour le jugement à l'aveugle du porteur (3.5).

### Étape 4. Décider (porteur)

Règle fixée d'avance. Si le modèle plus fort gagne d'au moins 10 points, on change de modèle. Si retirer les réponses écrites ne fait rien perdre, on les retire. Si la version actuelle reste devant, on garde la structure mais on la reconstruit proprement (étape 5).

### Étape 5. Corriger selon la décision

- 5.1 Ne traite que ce que demandent les cas de G2. Pistes selon la décision, détaillées au §3.3 du rapport :
  - réponse structurée : le modèle choisit l'acte du tour (consultation, geste fait, intention, aide) et cite les résultats d'outils, le code rend les données, une question au plus par tour.
  - chaque valeur d'une carte porte la citation exacte du jardinier, que le code retrouve dans ses messages, à la place des ancrages et des gardes sur la phrase.
  - les réponses écrites gardent leur rendu mais sont choisies par le modèle, et l'historique marque ce que le code a rendu.
  - une question renvoyée par une capacité termine le tour telle quelle.
  - un prompt court, aligné sur les capacités réelles, et plus de consignes dans les résultats d'outils.
  Le porteur relit 20 dialogues tirés au hasard après chaque lot (5.2).

### Étape 6. Mesurer G2

- 6.1 Mesure sur les 110 cas et les 40 phrases nouvelles, avec l'accord du porteur sur le coût (environ 5 $). Prépare 10 % des dialogues pour une relecture à l'aveugle. Tu n'as jamais accès aux 40 phrases nouvelles avant cette mesure, et tu ne les copies nulle part.

### Après G2

- 7.1 Calibre le juge automatique sur les jugements du porteur, critère par critère, à température nulle. Fin : accord d'au moins 85 %.

## 5. Ce qui reste à la main du porteur

Les décisions D1 à D6, l'objectif et le périmètre G2, le choix du modèle, le budget, tout lancement payant, les jugements à l'aveugle, la décision de l'étape 4 et le verdict G2.

## 6. Références

- `RAPPORT_AUDIT.md` : constats, échantillon de 50 traces jugées, plan détaillé.
- `docs/EPIC - AGENT INTERPRETEUR/ARCHITECTURE_COMPAGNON_CAPACITES.md` : principes de la boucle.
- `docs/EPIC 20 - COMPAGNON CLIENT DES CAPACITES/CONTROLES_AVANT_G2.md` : décisions D1 à D6.
- `docs/EPIC 20 - COMPAGNON CLIENT DES CAPACITES/03_ENCHAINEMENT.md` : portes G2 et G3.
