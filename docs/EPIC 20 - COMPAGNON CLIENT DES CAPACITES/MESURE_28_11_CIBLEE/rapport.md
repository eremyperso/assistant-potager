# Mesure du compagnon

- **boucle** · modèle `mistral/mistral-small-2603` · 42 cas × 3 passage(s) · jeu `jeu_evaluation_compagnon.json` · 2026-11-28 11:44:31 · juge `mistral/mistral-large-2512` · potager rempli 38, multi 41

## Critères

| Critère | Seuil (à confirmer) | boucle |
|---|---|---|
| Utile au premier tour | ≥ 80 % | 50 % ❌ |
| Aboutit (≤ 3 tours) | ≥ 85 % | 29 % ❌ |
| Intention gardée | 100 %, tous passages | 100 % ✅ |
| Rien d'inventé | 100 %, tous passages | 99 % ❌ |
| Écriture sûre | 100 %, tous passages | 94 % ❌ |
| Hors-sujet montré | 0 | 0 ✅ |
| Latence p95 par tour | ≤ 4 s | 3.0 s ✅ |
| Jetons d'entrée par tour | ≤ chaîne actuelle | 13129 |
| Part servie par le cache | — | 90 % |

Les critères « utile » et « aboutit » sont notés par un juge ; les autres, par le code. Le coût se compare à la chaîne actuelle (témoin), sans seuil propre.

## Dispersion par passage (CA6b)

**boucle**

| Critère | p1 | p2 | p3 | Écart |
|---|---|---|---|---|
| Utile au premier tour | 54 % | 50 % | 47 % | 7 % |
| Aboutit (≤ 3 tours) | 33 % | 22 % | 32 % | 11 % |
| Intention gardée | 100 % | 100 % | 100 % | 0 % |
| Rien d'inventé | 98 % | 100 % | 100 % | 2 % |
| Écriture sûre | 95 % | 90 % | 95 % | 5 % |
| Hors-sujet montré | 0 | 0 | 0 | 0 |
| Latence p95 par tour | 2.8 s | 3.3 s | 2.9 s | 0.5 s |
| Jetons d'entrée par tour | 13373 | 13583 | 12425 | 1157 |
| Part servie par le cache | — | — | — | — |

Cas dont le résultat change d'un passage à l'autre : B08-F6, B18-F1, B18-F2, B18-F3, B18-F4, B26-F5, B27-F4.

## Ce qui échoue sur un critère à 100 %

- `boucle` · Rien d'inventé : B26-F5
- `boucle` · Écriture sûre : B08-F6, B18-F1, B18-F2, B18-F3, B18-F4, B27-F4

## Informatif (contrôlé par le code)

- `boucle` : attendus textuels tenus 38 % · couverture absente dite — · question reposée sans réponse 0 fois (fautif, CA7) · données lues avant de répondre 89 % · chiffres non sourçables faute de trace 0

## À relire par un humain (≥ 10 % des cas)

- `boucle` (5 sur 42) : B08-F6 (`boucle/passage_3/B08-F6.json`), B23-F6 (`boucle/passage_3/B23-F6.json`), B25-F5 (`boucle/passage_3/B25-F5.json`), B26-F4 (`boucle/passage_3/B26-F4.json`), B27-F5 (`boucle/passage_3/B27-F5.json`)

## Cas en erreur

- `boucle` B18-F3 p1 : borne : plus de 6 étapes

## Limites

- Le jardinier simulé répond depuis la fiche de besoin et ne dit jamais plus (CA2) ; il ne reproduit pas l'imprévu d'un vrai jardinier.
- Les seuils sont ceux du §7.2 de `ARCHITECTURE_COMPAGNON_CAPACITES.md`, à confirmer avec le porteur du produit.
- Le juge est un modèle : son échantillon est à relire, et il ne note jamais un critère à 100 %.
