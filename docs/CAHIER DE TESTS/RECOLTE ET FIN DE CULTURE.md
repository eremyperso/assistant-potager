# Cahier de tests — Récolte et fin de culture

US-320, règle E10 / CA13. Établi le 16/12/2026.

## La règle en une phrase

Une récolte est refusée si **sa date** est postérieure à la fin de culture **sur sa parcelle**, sans replantation
ni nouveau semis entre les deux.

> **Attention au jour même.** Une récolte datée du jour de la fin de culture est **acceptée** (on ramasse en
> arrachant). Si tu plantes, termines et récoltes le même jour, comme pour le test #698, ça passera toujours.
> C'est pour ça que les fins de culture ci-dessous sont datées du **10 décembre**.

## Partie 1 — À jouer toi-même

Environ 15 minutes. Les étapes s'enchaînent, à faire dans l'ordre. Prends une culture que tu n'as pas déjà dans
ce potager (ici : concombre). Quand la colonne dit « puis Annuler », ne confirme pas : ça garde la base propre
pour l'étape suivante. Redémarre le bot et l'API avant de commencer.

### Préparation

| | À envoyer |
|---|---|
| ☐ | `/parcelle ajouter essai sud` |
| ☐ | `/parcelle ajouter essai nord` |
| ☐ | `planté 3 concombres parcelle essai sud le 1er novembre` → Confirmer |
| ☐ | `planté 3 concombres parcelle essai nord le 1er novembre` → Confirmer |

### A. Deux parcelles, rien de terminé

| | N° | À envoyer sur Telegram | Résultat attendu |
|---|---|---|---|
| ☐ | M1 | `récolté 1 kg de concombres` | « Dans quelle parcelle ? » avec **essai sud et essai nord**. Puis Annuler |
| ☐ | M2 | La même phrase dans **Gaston** (PWA) | Il demande sur quelle parcelle, en citant les deux |

### B. On termine essai sud, essai nord continue

| | N° | À envoyer sur Telegram | Résultat attendu |
|---|---|---|---|
| ☐ | M3 | `culture terminée pour les concombres de essai sud le 10 décembre` | Fin de culture proposée, datée du 10. **Confirmer** |
| ☐ | M4 | `récolté 1 kg de concombres` | **Aucune question** : récapitulatif directement sur essai nord. Puis Annuler |
| ☐ | M5 | La même phrase dans **Gaston** | Proposition directement sur essai nord. Puis Annuler |
| ☐ | M6 | `récolté 1 kg de concombres parcelle essai sud` | **Refus** : terminée sur essai sud depuis le 10/12, encore en place sur essai nord. Pas de bascule automatique sur essai nord |
| ☐ | M7 | `récolté 1 kg de concombres parcelle essai sud le 11 décembre` | **Refus** (lendemain de la fin) |
| ☐ | M8 | `récolté 1 kg de concombres parcelle essai sud le 10 décembre` | **Accepté** (jour de la fin). Puis Annuler |
| ☐ | M9 | `récolté 1 kg de concombres le 5 décembre` | La question revient avec **les deux** parcelles : le 5, les deux étaient en place. Puis Annuler |
| ☐ | M10 | `récolté 1 kg de concombres parcelle essai sud le 5 décembre` | **Accepté** (saisie en retard). Cette fois **Confirmer** : elle sert au test suivant |

### C. Contourner par une correction

| | N° | À faire | Résultat attendu |
|---|---|---|---|
| ☐ | M11 | `/corriger`, choisir la récolte de M10, passer sa date au **12 décembre** | **Refus**. La récolte reste au 5 décembre |

### D. Tout est terminé

| | N° | À envoyer sur Telegram | Résultat attendu |
|---|---|---|---|
| ☐ | M12 | `culture terminée pour les concombres de essai nord le 10 décembre` | Fin de culture proposée. **Confirmer** |
| ☐ | M13 | `récolté 1 kg de concombres` | **Refus** : terminée partout depuis le 10/12. Aucune liste de parcelles |
| ☐ | M14 | `récolté des concombres` | **Refus tout de suite**, sans te demander « Quelle quantité ? » avant |
| ☐ | M15 | `récolté 1 kg de concombres` dans **Gaston** | **Refus**, même motif, aucune carte à confirmer |

### E. Nouvelle saison sur la même parcelle

| | N° | À envoyer sur Telegram | Résultat attendu |
|---|---|---|---|
| ☐ | M16 | `planté 2 concombres parcelle essai sud le 14 décembre` | Plantation. **Confirmer** |
| ☐ | M17 | `récolté 1 kg de concombres` | **Accepté**, directement sur essai sud (essai nord est toujours terminée). Puis Annuler |
| ☐ | M18 | `récolté 1 kg de concombres parcelle essai sud le 12 décembre` | **Refus** : le 12, l'ancienne culture était finie et la nouvelle pas encore plantée |

### F. Deux variétés sur la même parcelle

| | N° | À envoyer sur Telegram | Résultat attendu |
|---|---|---|---|
| ☐ | M19 | `planté 3 poivrons doux parcelle essai nord le 1er novembre` puis `planté 3 poivrons corne parcelle essai nord le 1er novembre` | Deux plantations. Confirmer chacune |
| ☐ | M20 | `culture terminée pour les poivrons doux de essai nord le 10 décembre` | Fin de culture des doux **seulement** (vérifie la variété sur le récapitulatif). Confirmer |
| ☐ | M21 | `récolté 1 kg de poivrons doux parcelle essai nord` | **Refus** |
| ☐ | M22 | `récolté 1 kg de poivrons corne parcelle essai nord` | **Accepté**. Puis Annuler |

### Si un test ne donne pas le résultat attendu

Envoie-moi le numéro (M…) et la capture. Deux causes possibles à distinguer : la phrase a été mal lue (mauvaise
date, mauvaise parcelle ou mauvaise variété **sur le récapitulatif**), ou la règle est fausse (le récapitulatif
est bien lu et le résultat n'est pas le bon). Ces phrases n'ont pas été jouées sur Telegram par moi.

## Partie 2 — Ce qui est vérifié automatiquement

41 cas dans `tests/test_us320_recolte_apres_fin_culture.py`, verts le 16/12/2026, sans modèle de langage ni réseau.
La fin de culture de référence est au 10 juin.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_us320_recolte_apres_fin_culture.py -v
```

| Cas | Situation | Attendu | Manuel |
|---|---|---|---|
| **Dates** | | | |
| C01 | Culture en place, aucune fin | acceptée | |
| C02 | Récolte le jour de la fin | acceptée | M8 |
| C03 | Récolte le lendemain de la fin | refusée | M7 |
| C04 | Récolte six mois après | refusée | |
| C05 | Récolte saisie après, datée d'avant la fin | acceptée | M10 |
| C06 | Plantation et fin le même jour, récolte le lendemain | refusée | |
| **Cycles** | | | |
| C07 | Fin, replantation, récolte ensuite | acceptée | M17 |
| C08 | Récolte datée entre la fin et la replantation | refusée | M18 |
| C09 | Fin et replantation le même jour | acceptée | |
| C10 | Deux cycles terminés | refusée, le message donne la dernière fin | |
| C11 | Semis en pleine terre, puis fin | refusée | |
| C12 | Fin, puis nouveau semis en pleine terre | acceptée | |
| **Parcelles** | | | |
| C13 | Terminée au sud, récolte notée au sud | refusée, le message cite le nord | M6 |
| C14 | Terminée au sud, récolte notée au nord | acceptée | |
| C15 | Terminée au sud, récolte sans parcelle | acceptée | |
| C16 | Terminée partout, récolte sans parcelle | refusée | M13 |
| C17 | Une autre culture sur la planche terminée | acceptée | |
| **Variétés** | | | |
| C18 | Deux variétés, l'une terminée, récolte de celle-là | refusée | M21 |
| C19 | Récolte de l'autre variété | acceptée | M22 |
| C20 | Récolte sans variété dite, une variété encore en place | acceptée | |
| C21 | Récolte sans variété dite, les deux terminées | refusée | |
| **Périmètre** | | | |
| C22 | Culture récoltée par arrachage (navet, en pièces), terminée | refusée avec « terminée », pas « stock insuffisant » | |
| C23 | Fin de culture dans un autre potager | sans effet | |
| C24 | Observation notée après la fin | acceptée | |
| **Autres chemins d'écriture** | | | |
| C25 | Message à plusieurs lignes | refusée | |
| C26 | Enregistrement direct, sans confirmation | refusée | |
| C27 | Correction de la date d'une récolte vers après la fin | refusée, rien ne change | M11 |
| C28 | Correction de la parcelle d'une récolte vers une parcelle terminée | refusée | |
| C29 | Correction de la quantité d'une ancienne récolte déjà fautive (#698) | acceptée | |
| **Telegram** | | | |
| C30 | Deux parcelles en place, pas de parcelle dite | question avec les deux | M1 |
| C31 | Trois parcelles dont une terminée | question avec les deux autres seulement | |
| C32 | Deux parcelles dont une terminée | l'autre est prise d'office | M4 |
| C33 | Deux parcelles dont une terminée, récolte datée d'avant la fin | question avec les deux | M9 |
| C34 | Parcelle terminée citée explicitement | refus, aucune bascule sur une autre | M6 |
| C35 | Terminée partout | refus, aucune question de parcelle | M13 |
| C36 | Terminée, quantité non dite | refus avant « Quelle quantité ? » | M14 |
| **Gaston et assistants IA** | | | |
| C37 | Gaston, deux parcelles en place, pas de parcelle dite | il demande laquelle | M2 |
| C38 | Gaston, deux parcelles dont une terminée | proposition sur l'autre | M5 |
| C39 | Gaston, terminée partout | refus, aucune carte | M15 |
| C40 | Assistant IA (MCP), trois parcelles dont une terminée | question avec les deux autres seulement | |
| C41 | Assistant IA (MCP), récolte datée d'avant la fin | la parcelle terminée reste proposée | |

## Ce que cette règle ne couvre pas

- **Une perte** notée après une fin de culture : bornée par le stock de la culture, mais pas par la date de la fin.
- **Une culture récoltée jusqu'au dernier pied sans fin de culture dite** (elle est « à libérer » sur le plan) : une
  récolte pesée y reste possible. La règle ne se déclenche que sur une fin de culture enregistrée.
- **Les récoltes déjà en base** après une fin de culture ne sont ni signalées ni modifiées.
