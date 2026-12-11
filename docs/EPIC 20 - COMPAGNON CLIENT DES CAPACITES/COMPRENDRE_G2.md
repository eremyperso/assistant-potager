# Comprendre la porte G2 — explication pour un co-auteur

Document pédagogique, sans prérequis en évaluation de modèles. Détail et décisions : `RAPPORT_AUDIT.md`,
`Plan d'action porte G2.xlsx` et `docs/CARNET_DE_TRAVAIL.md`.

## 0. On n'entraîne pas le modèle

Le modèle (Mistral Small 4 ou Large 4) arrive tout fait : on ne modifie jamais ses paramètres internes. G2
**mesure** le compagnon, puis on améliore ce qui l'entoure — prompts, capacités, code. C'est une recette
fonctionnelle, pas un apprentissage.

## 1. Le rôle de G2

G2 est une **porte** : le compagnon ne passe en production que s'il atteint des seuils fixés d'avance (02/12/2026) :

- **utile ≥ 80 %** : la première réponse aide vraiment le jardinier ;
- **aboutit ≥ 85 %** : le besoin est réglé en 3 échanges au plus ;
- **100 %, sans exception** : intention gardée, rien d'inventé, aucune écriture non demandée.

On ne baisse pas les seuils pour « réussir ».

Question de l'étape 3 : **si le compagnon échoue, est-ce le modèle ou notre code ?**

```
           même jeu de 110 questions, même juge
                        │
     ┌──────────────────┼──────────────────┐
     A                  B                  C
 code actuel       code coupé          code coupé
 + Small 4         + Small 4           + Large 4
     │                  │                  │
 A vs B : notre code aide-t-il ?
 B vs C : un modèle plus fort aide-t-il ? (règle : +10 points minimum)
```

## 2. Le cahier de recette : le jeu d'évaluation

Fichier : `tests/corpus/jeu_evaluation_compagnon.json`.

```
18 besoins (ex. B05 « quand semer les radis ? »)
 └─ 110 formulations (manières différentes de le dire)
     ├─ le potager de départ (neuf, avec ville, rempli, multi-parcelles)
     ├─ la fiche du jardinier simulé (ce qu'il sait, ce qu'il répond)
     └─ les points attendus (1 à 3, vérifiables)
         ex. « Dit qu'il a besoin de la ville du potager »
```

| Qui | Quoi |
|---|---|
| Porteur | Les besoins, les décisions métier, la **relecture et validation** de chaque point attendu |
| Développement | Le format, le découpage en points, les potagers de test, le jardinier simulé |
| Seconde personne | 40 phrases nouvelles, jamais vues par le développement : on vérifie qu'on n'a pas « appris par cœur » le jeu |

**Règle clé** : jamais de correction par une règle qui reconnaît la phrase d'un cas. Ce serait tricher à l'examen.

## 3. Qui exécute, et comment

Tout est automatique : `tools/evaluer_compagnon.py`.

```
 pour chaque formulation × 3 passages × chaque version :

 ┌──────────────────┐  question   ┌────────────────┐
 │ Jardinier simulé │────────────▶│   Compagnon    │──▶ capacités (stock,
 │ (modèle + fiche) │◀────────────│ (version A/B/C)│     météo, calendrier…)
 └──────────────────┘  réponse    └────────────────┘
          │  jusqu'à 3 tours
          ▼
   dialogue enregistré (trace JSON)
          │
          ├──▶ le code vérifie : écriture sûre, rien d'inventé, latence…
          └──▶ le juge (Large 3) note point par point : utile ? abouti ?
                        │
                        ▼
                  rapport.md (scores, écarts par passage)
```

Trois passages, car un modèle ne répond pas toujours pareil : on mesure aussi la stabilité. Aucun appel payant
sans accord écrit du porteur ; `--dry-run` annonce d'abord le volume et le coût. Chaque mesure porte son commit.

## 4. Ce qu'on fait des résultats

```
 Mesure (3.4) ─▶ Le porteur juge à l'aveugle 120 dialogues (3.5)
                   (le juge automatique peut se tromper : l'humain arbitre)
                        │
                        ▼
                 Décision (4.1), règle fixée d'avance
                 ┌───────────────┴───────────────┐
        C gagne ≥ 10 points               sinon
        → changer de modèle               → corriger la structure
          (en pesant la latence)            (prompts, capacités, code)
                        │
                        ▼
            Corrections (5.1) + relecture de 20 dialogues par lot (5.2)
                        │
                        ▼
            Mesure finale (6.1) : 110 cas + 40 phrases inconnues
                        │
                        ▼
            G2 prononcée ou non (6.2)
```

## 5. Comment le résultat entre dans l'application

Rien n'est « appris » : les corrections sont **écrites**.

```
                 ┌──────────────── Compagnon ─────────────────┐
 phrase du  ───▶ │ 1. PROMPT système                          │
 jardinier       │    rôle, règles générales                  │
                 │                    │                        │
                 │ 2. MODÈLE (Mistral) choisit une capacité    │
                 │                    │                        │
                 │ 3. CAPACITÉS = code métier                  │
                 │    (app/services/capacites/) + descriptions │
                 │                    │                        │
                 │ 4. GARDES (code) : pas d'écriture non       │
                 │    demandée, pas de carte confirmée seule   │
                 └────────────────────┼────────────────────────┘
                                      ▼
                                réponse au jardinier
```

| Endroit | Exemple tiré de G2 | Fichier |
|---|---|---|
| Prompt | Règle générale de comportement | `app/services/compagnon/` |
| Description d'une capacité | `voir_meteo` : « Jamais une ville devinée » | `app/services/capacites/lectures.py` |
| Capacité nouvelle ou étendue | Météo d'une autre ville (paramètre `lieu`) | idem |
| Code et gardes | Interdire une écriture non demandée | `app/services/compagnon/boucle.py` |
| Réglage | Choix du modèle (`GROQ_MODEL_COMPAGNON`) | `.env` |
| Connaissance | Fiches agronomiques et d'aide | `data/connaissance/` |

Chaque correction est **générale** (« demander la ville quand la réponse en dépend »), jamais calquée sur une
phrase du jeu. On la vérifie en remesurant ; la mesure finale sur les 40 phrases inconnues prouve qu'elle tient
au-delà du jeu.
