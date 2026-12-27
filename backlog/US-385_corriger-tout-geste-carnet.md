**ID :** US-385
**Titre :** Corriger ou supprimer tout geste du carnet avec Gaston
**Épic :** ÉPIC 23 — Gaston autonome *(nom à valider)*

**Story :**
En tant que jardinier
Je veux demander à Gaston de corriger, supprimer ou rattacher à une autre parcelle n'importe quel geste déjà noté, même ancien
Afin de garder un carnet juste sans ouvrir Telegram et sans créer de doublon

**Contexte fonctionnel :**
Lignes du tableau de parité (US-380) : **C2, C3, C4**. US-345 apporte la correction et l'annulation d'un geste récent (ligne C1). Cette US l'étend à **tout le carnet**, comme `/corriger` sur Telegram : recherche par description, liste de candidats ou dernier geste, puis correction ou suppression.

Elle porte aussi `/deplacer` : rattacher à une autre parcelle les **plantations déjà notées** d'une culture. C'est la correction d'une erreur de saisie, pas une transplantation datée, que Telegram ne sait pas noter.

Les règles communes R1 à R8 d'US-380 s'appliquent.

**Critères d'acceptance :**
- [ ] CA1 : **Retrouver** : Gaston cherche le geste par type, culture, variété, parcelle ou date, sans limite d'ancienneté et pour les 22 types de gestes
- [ ] CA2 : Plusieurs gestes possibles, il les propose avec leur date, culture, parcelle et quantité ; aucun trouvé, il le dit et demande une précision. Il ne choisit jamais au hasard
- [ ] CA3 : **Corriger** : les mêmes champs que sur Telegram peuvent changer. La carte nomme le geste et montre l'avant et l'après
- [ ] CA4 : Une correction **ne crée jamais un second geste**. Si elle n'est pas possible, Gaston le dit et n'annonce pas « je corrige »
- [ ] CA5 : Les contrôles d'une nouvelle saisie s'appliquent à la valeur corrigée ; un refus laisse le geste intact
- [ ] CA6 : **Supprimer** : la carte nomme le geste et ce que sa suppression change ; elle se confirme au bouton
- [ ] CA7 : *(hypothèse H4, à valider)* Un geste qui a des suites (un semis déjà mis en godet, par exemple) n'est pas supprimé : Gaston montre les suites et explique quoi faire d'abord. C'est plus strict que Telegram, où aucun contrôle des suites n'a été vu
- [ ] CA8 : Un geste noté en plusieurs lignes se corrige et se supprime en entier
- [ ] CA9 : **Rattacher** : « mes tomates sont en fait sur la sud » propose de changer la parcelle des plantations notées, pour toutes les variétés ou une seule. La carte dit combien de plantations changent, et la trace du changement est gardée comme sur Telegram
- [ ] CA10 : Si le jardinier parle de pieds réellement déplacés à une date, Gaston dit que ce geste ne se note pas encore. Il ne réécrit pas l'ancienne parcelle à sa place
- [ ] CA11 : **Végétatif** : corriger ou supprimer une récolte recalcule les pieds restants. **Reproducteur** : corriger ou supprimer la première ou la N-ième récolte recalcule le rendement de la saison, sans changer les pieds actifs. Supprimer une perte ou une fin de culture rend les pieds actifs
- [ ] CA12 : Un geste changé ou supprimé entre la carte et la confirmation n'est pas écrasé : Gaston prévient et rien n'est écrit
- [ ] CA13 : Après confirmation, le Journal et les écrans ouverts se mettent à jour
- [ ] CA14 : Corpus `doc_app`, aide et guide mis à jour, en particulier `journal-et-corrections.md`
- [ ] CA type : Le rendu correspond visuellement à l'écran de Gaston de référence (US-357) à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement
- Migration BDD requise : non
- Dépendances : US-380 ; **US-345** (bloquante : désignation d'un geste par son identifiant, sans règle sur la phrase) ; US-383 pour les gestes de pépinière
- Modèle / effort conseillé : **Sonnet 5.5, `high`** — une erreur modifie ou efface l'historique

**Estimation :** 8 points

**Scénario Gherkin :**
```gherkin
Scénario: Corriger un geste ancien
  Given un semis de 20 radis a été noté il y a trois mois sur "Est"
  When je dis à Gaston que ce semis de radis était de 12
  Then la carte indique "Semis radis · Est : 20 → 12"
  When je confirme
  Then le carnet porte un seul semis, de 12

Scénario: Rattacher une culture à la bonne parcelle
  Given 2 plantations de tomate sont notées sur "Nord"
  When je dis "mes tomates sont en fait sur la sud, je me suis trompé"
  Then la carte propose de rattacher 2 plantations à "Sud"
  When je confirme
  Then les tomates sont sur "Sud"
  And aucun nouveau geste de plantation n'est créé

Scénario: Supprimer un geste qui a des suites
  Given un semis de tomate a déjà donné 10 godets
  When je demande à Gaston de supprimer ce semis
  Then il montre la mise en godet qui en dépend
  And rien n'est supprimé

Scénario: Supprimer une récolte de haricots en trop
  Given deux récoltes de haricots de 800 g et 500 g sont notées
  When je supprime la seconde au bouton
  Then le rendement de la saison est de 800 g
  And le nombre de pieds actifs ne change pas
```

**Labels :** `us`, `compagnon`, `pwa`, `corrections`, `journal`
