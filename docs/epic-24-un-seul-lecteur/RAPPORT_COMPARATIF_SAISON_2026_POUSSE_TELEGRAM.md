# Rapport : une saison complète rejouée sur Pousse+ et sur Telegram

Rejeux et analyse du 27/12/2026.

## 1. L'essentiel

**Telegram enregistre de vraies données de culture, ce que Pousse+ ne fait pas. Mais il comprend beaucoup moins bien les phrases, et il se trompe parfois sans le dire.**

- **Pousse+** (application La Main Verte) comprend presque tout, puis range chaque geste dans une note de texte. Après la création des parcelles, il n'enregistre aucun geste structuré.
- **Telegram** réussit 41 étapes sur 135, 55 après reformulation ou question, et en échoue 39. Les 107 kg récoltés sont exacts en base ; les stocks et la pépinière, non.
- **Un seul défaut explique un tiers des échecs de Telegram :** « 1 sachet » est enregistré « 1 graine », ce qui bloque ensuite les récoltes.
- **Gaston, dans la PWA, n'a pas été joué.** Ce rapport ne dit rien de lui.

## 2. Ce qui a été testé

| | Pousse+ | Telegram |
|---|---|---|
| Scénario | 135 messages, février à novembre 2026, avec fautes | Le même |
| Potager | « Démo Pousse », vide au départ | « Jardin des Antilles », vide au départ |
| Outil | Compagnon « Pousse », version d'essai | Bot `potager2026_pc`, en local |
| Joué par | Claude, dans Chrome | Claude, sur Telegram |
| Vérifié sur | Dialogues et une capture du carnet | Dialogues **et base `potager_dev`** (événements 805 à 931) |

Scénario : [SCENARIO_SAISON_2026_TELEGRAM_GASTON.md](SCENARIO_SAISON_2026_TELEGRAM_GASTON.md).

Notation : ✅ conforme · 🟠 conforme après reformulation ou question imprévue · ❌ échec.

## 3. Comparatif

| Critère | Pousse+ | Telegram | Avantage |
|---|---|---|---|
| Traité du premier message | environ 122 / 135 | 41 / 135 | Pousse+ |
| Vrai geste enregistré (étapes 11 à 129, hors « annule ») | 0 / 118 | 84 / 118, dont 51 après reformulation ou question | **Telegram** |
| Créer les parcelles | 9, sans notion de pépinière | 9, avec pépinières chaude et froide | **Telegram** |
| Date du geste | Jour du rejeu sur les notes vues, vraie date dans le texte | Vraie date, sauf 6 lignes sur 127 | **Telegram** |
| Récoltes pesées | Du texte | 107 kg exacts, par culture | **Telegram** |
| Semis, levées, godets | Du texte | Lots numérotés, stock final faux | **Telegram** |
| Voiles | Notés | Aucun enregistré comme protection | Pousse+ |
| Fins de culture | Du texte | 9 lignes en base, plusieurs manquent | **Telegram** |
| Correction 4 → 3 kg | Oui | Oui, du premier coup | Égalité |
| « Annule » | Compris | Propose de changer la date des choux ; rien d'écrit | Pousse+ |
| Bilan de saison | Juste | Faux : 18 kg de tomates au lieu de 37 | Pousse+ |
| « Que reste-t-il en terre ? » | Juste | « Rien d'enregistré » | Pousse+ |

Les scores bruts des deux relevés **ne se comparent pas** : le 🟠 de Pousse+ (125 étapes) désigne surtout des gestes écrits en note libre, celui de Telegram des gestes enregistrés après reformulation.

## 4. Pousse+ en détail

**Ce qui marche**
- Fautes, dates et gestes multiples compris, presque sans question.
- Une seule carte, un seul « Oui ».
- Totaux justes à la demande : 37 kg de tomates, 10 plants vendus ou donnés, 22 poireaux restants.

**Ce qui ne va pas**
- **Notes au lieu de gestes :** ni lot, ni stock, ni plantation sur le plan. Le bilan est recalculé par le modèle, qui relit les notes à chaque question.
- **Date fausse :** toutes les notes visibles sur la capture portent le 27 décembre. La vraie date n'est que dans le texte.
- **Étiquettes peu fiables :** un semis de fèves est étiqueté « Courge », à cause du nom de la planche.
- **Notes perdues sans avertissement (15, 16) :** écrire avant de cliquer « Oui » fait disparaître la carte.
- **Deux messages sans réponse (29, 54)**, quand un membre de l'équipe de l'éditeur a écrit dans le fil.
- **Mauvais potager cité (131).**
- **Confidentialité :** l'éditeur peut lire les conversations.

## 5. Telegram : le relevé recoupé avec la base

Le relevé donnait 42 ✅, 52 🟠, 41 ❌. La base corrige quatre étapes, ce qui donne **41 ✅, 55 🟠, 39 ❌**.

| Étape | Noté | En base | Devient |
|---|:-:|---|:-:|
| 32, arrosage | ❌ | Les 2 parcelles sont écrites ; seul l'affichage montre « ? » | 🟠 |
| 46, tomates vers le châssis | ❌ | Les 2 lots y sont | 🟠 |
| 102, annulation | ❌ | Rien n'est écrit, comme attendu | 🟠 |
| 58, vente de 4 courgettes | ✅ | Vente notée, mais non déduite des godets | ❌ |

### Récoltes pesées

| Culture | Attendu (kg) | En base (kg) |
|---|--:|--:|
| Tomates | 37 | 37 |
| Courgettes | 22 | 22 |
| Pommes de terre | 18 | 18 |
| Carottes | 11 | 11 |
| Concombres | 7 | 7 |
| Haricots verts | 5 | 5 |
| Betteraves | 4 | 4 |
| Poivrons | 3 | 3 |
| **Total** | **107** | **107** |
| Mâche (bonus) | 0,6 | 0,6 |
| Épinards (bonus) | 0,8 | **0** |

### Les 39 échecs par cause

| Cause | Nombre | Étapes |
|---|--:|---|
| « 1 sachet » enregistré « 1 graine », et ses suites | **13** | 18, 24, 33, 35, 49, 66, 74, 84, 90, 96, 103, 110, 112 |
| Voiles | 6 | 20, 29, 68, 98, 122, 126 |
| Questions et bilans | 5 | 130, 131, 133, 134, 135 |
| Fins de culture non reconnues | 5 | 50, 51, 75, 78, 118 |
| Dates fausses et leurs suites | 3 | 43, 58, 127 |
| Lots non clôturés | 2 | 92, 93 |
| Cas isolés | 5 | 11 (gelée), 38 (désherbage), 47 (épinards), 65 (salades), 117 (chou perdu) |

Pour les étapes 66, 74, 90, 96, 110 et 112, le poids est bien enregistré ; c'est le retrait des pieds qui est refusé.

### Les étapes à reformuler
- **18 messages courts sans verbe**, comme « courgettes 3 kg », ne sont pas enregistrés tels quels. Avec « récolté 3 kg de courgettes », ils passent.
- **Le bot répond souvent « Je note ce geste pour toi ? » sans proposer de carte.** À l'étape 11, répondre « oui » n'a rien donné.

## 6. Les erreurs silencieuses de Telegram

Ce sont les plus graves : le jardinier n'est pas averti.

**37 plants fantômes en pépinière, au lieu de 0**

| Culture | Godets restants | Pourquoi |
|---|--:|---|
| Basilic | 12 | 6 plantés non déduits, 6 jamais clôturés |
| Courgette | 8 | 4 plantées non déduites ; 4 vendues avant la date (fausse) des godets |
| Poivron | 6 | 6 plantés non déduits |
| Tomate cerise | 6 | Lot jamais clôturé |
| Concombre | 5 | 4 plantés non déduits ; 1 perdu avant la date (fausse) des godets |

Les plantations non déduites suivent une règle documentée : sans variété ni numéro de lot, l'application ne retire rien des godets. Le rôle de la fausse date est l'explication la plus probable ; elle n'a pas été vérifiée dans le code.

**Six lignes mal datées**

| Étape | Geste | Date attendue | Date en base |
|---|---|---|---|
| 43 | Godets de courgettes et de concombres (2 lignes) | 02/05 | 27/12 |
| 96 | 3 kg de carottes | 08/08 | **26/08**, absent du relevé |
| 127 | Observations après le gel (3 lignes) | 28/11 | 25/12 |

**Autres écarts**
- **Cultures finies encore sur le plan :** 7 salades, radis, épinards, carottes, betteraves.
- **Sens changé (61) :** « les tomates ont bien repris » est devenu « plantes bien réparties ».
- **Lignes « 0 plants » en trop** pour les carottes et la mâche (118, 123).
- **Oïdium non noté (109).**

## 7. Conclusions

1. **La base de données n'est pas à refaire.** Elle contient les bonnes récoltes ; ce sont les bilans qui les relisent mal.
2. **Le point faible est la conversation**, pour comprendre comme pour répondre.
3. **L'erreur silencieuse est la plus grave.** Une phrase incomprise se voit, une mauvaise date ou un godet fantôme non.
4. **Pousse+ montre qu'un échange simple suffit :** un message, une carte, un « Oui ». Mais sa tâche est plus facile : écrire une note demande peu de contrôles, tenir un stock juste en demande. Sa réussite ne prouve donc pas que nos contrôles sont inutiles.
5. **L'objectif à viser :** la facilité de conversation de Pousse+, avec nos données structurées.

Aucune correction n'est décidée : l'orientation revient au porteur.

## 8. Limites

- **Un seul passage par application.** Un autre rejeu peut donner un autre résultat : plus tôt dans la journée, un autre bot Telegram avait mal compris les étapes 1, 2 et 6, réussies ici.
- **Le score de Telegram est flatteur.** Les reformulations viennent de Claude, qui connaît les bons mots ; un jardinier occasionnel aurait sans doute abandonné plus tôt.
- **Pousse+ n'a pas été vérifié en base.** Le « environ 122 » est compté à partir des observations du rejeu.
- **Le scénario a ses défauts :** l'étape 75 clôt des salades déjà épuisées si tout s'est bien passé. Sur Telegram, il en restait 6, car la récolte de l'étape 65 avait été refusée.
- **Non testés sur Pousse+ :** l'export, les filtres en détail et l'état à une date passée.
