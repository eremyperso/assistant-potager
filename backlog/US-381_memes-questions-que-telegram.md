**ID :** US-381
**Titre :** Poser dans la PWA les mêmes questions que Telegram avant de noter un geste
**Épic :** ÉPIC 23 — Gaston autonome *(nom à valider)*

**Story :**
En tant que jardinier
Je veux que Gaston me demande la parcelle, la variété ou le nombre de pieds quand il le faut, avec des choix à toucher
Afin que mon carnet soit aussi juste depuis la PWA que depuis Telegram

**Contexte fonctionnel :**
Lignes du tableau de parité (US-380) : **G1, G2, Q1 à Q6**. Écarts 1, 2, 3, 8, 12, 13 et 14 de l'inventaire du 27/11, plus la variété d'une perte (écart 4). Cet inventaire a vieilli en partie : la fin de culture et la question de parcelle pour une récolte ou une perte existent désormais. Chaque écart est revérifié avant de développer.

Les règles communes R1 à R8 d'US-380 s'appliquent.

**Critères d'acceptance :**
- [ ] CA1 : **Parcelle** : la culture est en place à un seul endroit, la parcelle est remplie d'office et visible sur la carte ; à plusieurs endroits, Gaston propose ces parcelles ; nulle part, il propose toutes les parcelles. « Sans parcelle » est offert dans les mêmes cas que sur Telegram
- [ ] CA2 : **Culture absente de la parcelle citée** : Gaston dit « Aucune trace de X sur Y » et propose les parcelles où elle se trouve, au lieu d'un simple refus
- [ ] CA3 : **Variété** : une seule variété en place est remplie d'office ; plusieurs sont proposées au choix, pour une récolte comme pour une perte
- [ ] CA4 : **Culture végétative** (laitue, carotte…) : une récolte donnée en poids déclenche « combien de pieds ? » ; les pieds arrachés sortent du stock
- [ ] CA5 : **Culture reproductrice** (haricot semé en pleine terre, tomate plantée…) : la question des pieds n'est pas posée. La première récolte puis les suivantes s'ajoutent au rendement de la saison, sans changer le nombre de pieds actifs
- [ ] CA6 : **Fin de vie** : seule une perte ou une fin de culture réduit les pieds d'une culture reproductrice ; la fin de culture par Gaston donne le même résultat au carnet que sur Telegram
- [ ] CA7 : **Semis initial** : quantité manquante ou culture non dite, Gaston pose la question. Pour une culture inconnue, il demande si elle est végétative ou reproductrice, sans renvoyer vers Telegram
- [ ] CA8 : **Parcelle inexistante** : Gaston propose les noms proches, puis « Créer et enregistrer ». La carte montre alors la création et le geste ; rien n'est créé avant confirmation
- [ ] CA9 : Les choix s'affichent en boutons dans la PWA et se donnent aussi en répondant par une phrase. Une réponse ne fait pas perdre le reste du geste déjà compris
- [ ] CA10 : Une question sans réponse n'écrit rien ; le jardinier peut l'abandonner ou parler d'autre chose
- [ ] CA11 : Pour un même geste et un même potager, Telegram et Gaston posent les mêmes questions, offrent les mêmes choix et écrivent le même enregistrement (vérifié par des tests communs). Telegram ne change pas
- [ ] CA12 : Corpus `doc_app`, aide et guide mis à jour, en particulier la fiche `enregistrer-un-geste.md`
- [ ] CA type : Le rendu correspond visuellement à l'écran de Gaston de référence (US-357) à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement
- Migration BDD requise : non
- Dépendances : US-380 ; US-344 (carte et confirmation par le nouveau moteur)
- Le lieu d'une perte (« au potager ou en pépinière ? ») et le choix d'un lot sont dans US-383
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — règles existantes à partager sans changer Telegram

**Estimation :** 8 points

**Scénario Gherkin :**
```gherkin
Scénario: Récolte d'une culture reproductrice sur deux parcelles
  Given des haricots semés en pleine terre sont en place sur "Nord" et "Sud"
  When je dis à Gaston "j'ai cueilli 800 g de haricots"
  Then il me propose "Nord" et "Sud"
  When je touche "Nord" et je confirme
  Then 800 g s'ajoutent au rendement de la saison
  And le nombre de pieds actifs ne change pas

Scénario: Deuxième cueillette sur les mêmes pieds
  Given 800 g de haricots sont déjà récoltés sur "Nord"
  When je note 500 g de plus sur "Nord"
  Then le rendement de la saison est de 1,3 kg
  And le nombre de pieds actifs ne change toujours pas

Scénario: Récolte pesée d'une culture végétative
  Given 20 carottes sont en place sur "Est"
  When je dis "récolté 1 kg de carottes"
  Then Gaston demande combien de pieds
  When je réponds "8" et je confirme
  Then il reste 12 pieds de carotte sur "Est"

Scénario: Fin de vie des pieds
  Given des haricots sont en place sur "Nord"
  When je note la fin de culture et je confirme
  Then les pieds ne sont plus actifs
  And le rendement de la saison est conservé
```

**Labels :** `us`, `compagnon`, `pwa`, `enregistrement`, `cycle-de-vie`
