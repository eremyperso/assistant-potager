# Recette US-402 sur Telegram : récolter sans compter

Avant de commencer : redémarrer le bot, puis créer une parcelle vide (« crée la parcelle essai de 10 m2 »).
Confirmer chaque carte. Vérifier avec `/plan` ou `/stats`. Marquer ✅, 🟠 (réussi après reformulation) ou ❌.
Si le bot comprend mal la phrase (mauvaise culture, mauvais geste), le noter à part : ce n'est pas l'US-402.

## A. Semis en pleine terre sans quantité

| # | Message | Attendu | Résultat |
|---|---|---|---|
| 1 | j'ai semé des carottes sur la parcelle essai | Aucune question sur les graines ; carottes « en place » avec la date, sans « 0 » | ✅ |
| 2 | récolté 3 bottes de carottes | Aucune question ; « en récolte · 3 bottes » ; bouton « C'était la dernière » | ✅ après correction (variété ajoutée d’office, « poquets ») |
| 3 | récolté 2 kg de carottes | « en récolte · 3 bottes et 2 kg » ; bouton | ✅ |
| 4 | toucher « C'était la dernière », puis une seconde fois | Fin notée une seule fois ; carottes sorties du plan | ✅ |
| 5 | fin de culture des carottes sur la parcelle essai de | « déjà terminée depuis le… », rien d'écrit | ✅ |

## B. Stock compté en pieds

| # | Message | Attendu | Résultat |
|---|---|---|---|
| 6 | planté 10 pieds de betterave sur la parcelle essai | 10 pieds | ✅ |
| 7 | récolté 4 têtes de betterave | Il reste 6 pieds ; pas de bouton | ✅ |
| 8 | récolté 2 betteraves pour 800 g | Carte « 2 » sans poids ; il reste 4 pieds | ✅ après changement de règle (le nombre l’emporte) |
| 9 | /corriger, supprimer l’ancienne récolte du n° 8, Oui | La confirmation montre **deux** lignes (ancienne écriture) ; les deux partent ; il reste 6 pieds. Puis rejouer le n° 8 | ✅ les deux anciennes lignes sont parties (vérifié en base) |
| 10 | récolté 12 betteraves | Acceptée ; « il restait 4 pieds au carnet » ; jamais de reste négatif ; culture terminée | ✅ sortie du plan ; annonce « culture terminée » ajoutée à sa demande (non revue à l’écran) |

## C. Mélange de pieds et d'autres unités

| # | Message | Attendu | Résultat |
|---|---|---|---|
| 11 | semé 20 pieds de radis sur la parcelle essai, puis récolté 5 radis | Il reste 15 pieds | ⏭️ écarté par le porteur (non joué) |
| 12 | récolté une botte de radis | « en récolte · 5 pieds et 1 botte » ; bouton | ⏭️ écarté par le porteur (non joué) |
| 13 | ne pas toucher le bouton ; arrosé la parcelle essai | Arrosage noté normalement, aucune relance | ⏭️ écarté par le porteur (non joué) |
| 14 | semé 10 graines de panais sur la parcelle essai, puis récolté 6 panais | « en récolte · 6 pieds », **pas** « il reste 4 » | ⏭️ écarté par le porteur (non joué) |
| 15 | semé un sachet de navets sur la parcelle essai, puis récolté 1 kg de navets | « en récolte · 1 kg » ; bouton | ✅ |

## D. Pertes

| # | Message | Attendu | Résultat |
|---|---|---|---|
| 16 | perdu 5 navets | Acceptée, navets toujours « en récolte » | ✅ |
| 17 | planté 6 salades sur la parcelle essai, puis perdu 8 salades | Refusée : 6 seulement | ✅ |
| 18 | perdu 2 salades | Il reste 4 pieds | ⏭️ non fait |

## E. Ce qui ne doit pas changer

| # | Message | Attendu | Résultat |
|---|---|---|---|
| 19 | semé des haricots sur la parcelle essai, puis deux fois : récolté 500 g de haricots | Semis sans question ; 1 kg au total ; **pas** de bouton | ⏭️ non fait |
| 20 | planté des tomates sur la parcelle essai | Demande « combien de plants ? » | ⏭️ non fait |
| 21 | semé des poireaux en pépinière | Demande la quantité | ⏭️ non fait |

## F. Variantes

| # | Message | Attendu | Résultat |
|---|---|---|---|
| 22 | en vocal : « j'ai ramassé 3 kilos de carottes, 35 pieds » (après un nouveau semis de carottes) | Les deux valeurs gardées, aucune question | ⏭️ non fait |
| 23 | créer la parcelle « essai2 » et y planter 12 betteraves ; puis planté 5 betteraves sur essai et récolté 1 kg de betteraves sur essai | Au total : 12 pieds sûrs, et une planche « en récolte » (pas 17) | ⏭️ non fait |
| 24 | /corriger une récolte en kg et dire « c'était 8 pieds » | L'affichage se recalcule | ⏭️ non fait |
| 25 | /stats puis /bilan | Même information que /plan pour chaque culture | ⏭️ non fait |

## À voir aussi dans l'application (Journal)

- Contrôle « une seule ligne » pour une récolte écrite en deux fois : **non vu**, l’ancienne a été supprimée au n° 9 ; les nouvelles n’ont qu’une ligne.
