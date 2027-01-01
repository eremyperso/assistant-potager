**ID :** US-402
**Titre :** Noter une récolte en kg, en bottes ou en pieds sans avoir à compter ce qui reste

**Story :**
En tant que jardinier
Je veux dire ma récolte comme elle me vient (3 kg de carottes, 3 bottes de radis, 6 betteraves)
Afin de garder un carnet juste sans compter mes pieds, et sans que l'application affiche un reste faux

**Contexte fonctionnel :**
Pour une culture végétative (carotte, radis, betterave, salade), l'application déduit les pieds restants des récoltes. Ce calcul ne tient que si tout est compté en pieds :

- 3 kg de carottes : aucun pied n'est retiré, le reste affiché est trop haut ;
- 3 bottes de radis : 3 pieds sont retirés, alors qu'une botte en contient bien plus ;
- une récolte qui dépasse ce reste peut être refusée, alors que le jardinier a bien récolté ;
- un semis en pleine terre sans nombre de graines est refusé, alors que le jardinier sème à la volée ou en ligne sans compter.

**Décision du porteur (30/12/2026)** : le reste en pieds ne s'affiche que s'il est sûr. Sinon, la culture est « en récolte », avec ce qu'elle a donné, jusqu'à ce que le jardinier dise que c'est fini. Écartés : la conversion des kg ou des bottes en pieds, et la question systématique.

**Précision du porteur (30/12/2026)** : en pleine terre, le jardinier ne précise pas le nombre de graines. Il peut en revanche donner un nombre de **pieds** (betteraves, choux) : là, il y a un stock.

**Règle d'affichage** (par culture en place : culture, variété, parcelle, semis ou plantation) :

| Installation | Récoltes notées | Ce que voit le jardinier |
|---|---|---|
| Semis en pleine terre, sans quantité | aucune | En place, semée le 21 mars |
| Semis en pleine terre, sans quantité | 3 bottes, puis 2 kg | En récolte · 3 bottes et 2 kg récoltés |
| 20 pieds | aucune | 20 pieds |
| 20 pieds | 6 pieds | 14 pieds |
| 20 pieds | 6 pieds avec 1,5 kg | 14 pieds (le poids n’est pas gardé) |
| 20 pieds | 6 pieds, puis 2 kg seuls | En récolte · 6 pieds et 2 kg récoltés |
| 40 pieds | 3 bottes | En récolte · 3 bottes récoltées |
| 10 graines, 2 m² ou 1 sachet | 6 pieds | En récolte · 6 pieds récoltés |

**Critères d'acceptance :**

*Ce qui est affiché*
- [ ] CA1 : Le reste en pieds d'une culture végétative s'affiche seulement si son installation **et** toutes ses récoltes portent un nombre de pieds. Une tête ou une pièce vaut un pied ; une botte, un poids, une graine, un sachet ou une surface, jamais
- [ ] CA2 : Dès la première récolte, si cette condition n'est pas remplie, la culture est « en récolte », avec le cumul **par unité** (kg, bottes, pieds). Aucun reste, même approché, n'est affiché. Avant toute récolte, l'affichage ne change pas
- [ ] CA3 : Aucune unité n'est convertie en une autre ni additionnée à une autre (g et kg exceptés)
- [ ] CA4 : Une même culture sur plusieurs parcelles, dont une au reste inconnu : le total ne donne pas un faux nombre de pieds. Il montre les pieds sûrs et signale à part ce qui est en récolte (« 12 pieds, et une planche en récolte »)
- [ ] CA5 : Plan, fiche culture, Ma saison, `/stats`, bilan et réponses de Gaston disent la même chose pour la même culture. Une culture en récolte occupe toujours sa place sur le plan

*Ce qui est noté*
- [ ] CA6 : Une récolte en kg ou en bottes ne déclenche **plus jamais** la question « combien de pieds ? », sur Telegram comme dans la PWA
- [ ] CA7 : Si le jardinier dit un nombre (pieds, têtes, bottes) **et** un poids pour une culture dont la récolte arrache le pied, seul le nombre est gardé ; le poids n'entre pas dans les kilos récoltés (le texte dit reste au carnet). Les cultures reproductrices et vivaces gardent les deux. *(Modifié à la recette du 30/12, décision du porteur.)*
- [ ] CA7 bis : Quand une récolte comptée vide le stock (au compte juste ou au-delà), le bot annonce « culture terminée », avec la culture et la parcelle. *(Ajouté à la recette du 30/12, décision du porteur.)*
- [ ] CA8 : Aucune récolte n'est refusée à cause du stock. Si elle dépasse un reste connu, elle est notée et l'écart est signalé une fois (« il restait 5 pieds au carnet »). Le reste ne devient jamais négatif
- [ ] CA9 : Une perte en pieds sur une culture au reste inconnu est notée sans être refusée ; la culture reste « en récolte ». Si le reste est connu, le contrôle actuel des pertes ne change pas

*Semer en pleine terre*
- [ ] CA20 : Un semis en pleine terre se note **sans quantité**, sur Telegram comme dans la PWA : ni refus, ni question sur le nombre de graines. Vaut pour toutes les cultures, végétatives (carotte) ou reproductrices (haricot)
- [ ] CA21 : Un semis sans quantité est visible dès qu'il est noté : la culture est « en place » avec sa date de semis et occupe sa place sur le plan. Aucun « 0 pied » ni « 0 graine » n'est affiché
- [ ] CA22 : Si le jardinier donne un nombre de **pieds** (« 10 pieds de betterave », « 6 choux »), semés ou plantés, ce nombre est le stock de départ et CA1 s'applique. S'il donne des graines ou un sachet, l'information est gardée mais ne devient jamais un stock de pieds
- [ ] CA23 : Un semis en **pépinière** et une plantation gardent leur règle actuelle : la quantité y est demandée, car les godets et les plants se comptent

*Quand c'est fini*
- [ ] CA10 : Si le reste est connu, la récolte qui l'amène à zéro termine la culture, comme aujourd'hui. S'il est inconnu, **aucune** récolte ne la termine d'elle-même
- [ ] CA11 : Après une récolte enregistrée sur une culture au reste inconnu, un bouton **facultatif** « C'était la dernière » est proposé, sur Telegram et dans la PWA. L'ignorer n'a aucun effet : pas de relance, et le geste suivant se note normalement
- [ ] CA12 : Toucher ce bouton note la fin de cette seule culture en place, à la date de la récolte, comme si le jardinier avait dit « c'est fini ». Un second appui n'écrit rien de plus, et cette fin s'annule comme un autre geste
- [ ] CA13 : La fin d'une culture au reste inconnu n'invente aucun nombre de pieds terminés : le bilan montre ce qui a été récolté et indique que le nombre de pieds n'est pas connu
- [ ] CA14 : Sans fin notée, la culture passe « à clore » selon la règle existante (30 jours après la dernière récolte) et rejoint la clôture de saison (US-374). Une nouvelle récolte la remet « en récolte »

*Ce qui ne doit pas bouger*
- [ ] CA15 : **Reproducteur, planté (tomate) ou semé en pleine terre (haricot)** : la première récolte et les suivantes s'ajoutent au rendement, les pieds restent en place jusqu'à une perte ou une fin de culture. Ni affichage nouveau, ni bouton
- [ ] CA16 : Les cultures vivaces (US-377) gardent leur règle : jamais « à clore » sans fin notée, et pas de bouton
- [ ] CA17 : Les récoltes déjà au carnet suivent la règle sans être modifiées. Corriger une récolte ancienne (ajouter ses pieds, par exemple) recalcule l'affichage
- [ ] CA18 : Les totaux de récolte déjà affichés (kg, pièces, bottes) sont identiques avant et après, vérifiés sur un potager réel
- [ ] CA19 : Les fiches `recoltes-et-pertes.md`, `stock-plants-calcul.md` et `statistiques-et-bilans.md` du corpus, l'aide et le guide sont mis à jour dans la même livraison ; `pytest tests/test_us099_corpus_fonctionnement.py` reste vert
- [ ] CA type : « En récolte », les cumuls et le bouton reprennent les composants existants et restent lisibles à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement, analyse, consultation, interaction Telegram
- Migration BDD requise : non visée. Si garder le poids et les pieds ensemble (CA7) l'exige, le signaler au porteur avant de l'ajouter
- Dépendances : US-363, US-366, US-374, US-377 (règles réutilisées)
- **Décisions antérieures remplacées pour les cultures végétatives** (fiches d'origine non modifiées) :
  - US-036, CA10 : question posée quand seul un poids est dit ;
  - US-381, CA4 et son scénario « Récolte pesée d'une culture végétative » ;
  - US-320, E5 et CA7 : la récolte qui solde le stock termine la culture, désormais seulement si le reste est connu ;
  - US-224 et US-342 : quantité obligatoire pour un semis, désormais seulement en pépinière (vaut aussi pour les reproductrices)
  - INC-009 : refus d'une récolte supérieure au stock, remplacé par un signalement
- Le refus d'une récolte datée **après** une fin de culture (US-320, E10) reste en place : il porte sur la date, pas sur le stock
- Accord avec l'US-394 : son CA4 (poids et pieds) et son CA11 (noter et signaler) disent la même chose. Elle porte sur la compréhension de la phrase ; celle-ci sur le calcul, l'affichage et la fin de culture. Aucune des deux n'attend l'autre
- Recouvre en partie l'US-397 prévue au plan « Un seul lecteur » (récoltes comparées à un stock faux) : à retirer de son périmètre lors de sa rédaction
- Aucune règle sur les mots d'une phrase n'est ajoutée : la règle porte sur les unités enregistrées
- Hors périmètre : le calcul du rendement par pied, laissé tel quel (décision du porteur, 30/12/2026), estimer un reste, définir un nombre de pieds par botte, les godets et la pépinière

**Estimation :** 8 points

**Scénario Gherkin :**
```gherkin
Scenario: récolte pesée d'une culture végétative
  Given 20 carottes plantées en pieds sur "Est", sans récolte
  When je note "3 kg de carottes" et je confirme
  Then aucune question sur le nombre de pieds n'est posée
  And la carotte est "en récolte" avec 3 kg récoltés
  And aucun nombre de pieds restants n'est affiché

Scenario: semis en pleine terre sans nombre de graines
  Given la parcelle "Planche racines" en pleine terre
  When je note un semis de carottes sur cette parcelle sans dire de quantité et je confirme
  Then aucune question sur le nombre de graines n'est posée
  And les carottes sont "en place" avec leur date de semis, sans nombre
  When je note 3 bottes de carottes et je confirme
  Then les carottes sont "en récolte" avec 3 bottes récoltées

Scenario: betteraves comptées en pieds
  Given 10 pieds de betterave en place sur "Planche racines"
  When je note une récolte de 6 betteraves et je confirme
  Then il reste 4 pieds

Scenario: récoltes en bottes, puis la dernière
  Given 40 radis plantés en pieds, avec 3 bottes déjà récoltées
  When je note 2 bottes de plus et je confirme
  Then les radis sont "en récolte" avec 5 bottes récoltées
  When je touche "C'était la dernière"
  Then la culture est terminée à la date de cette récolte
  And aucun nombre de pieds terminés n'est inventé

Scenario: bouton ignoré
  Given des betteraves "en récolte", dernière récolte il y a plus de 30 jours
  And je n'ai pas touché "C'était la dernière"
  When j'ouvre Ma saison
  Then les betteraves sont "à clore"

Scenario: poids et pieds dits ensemble, le nombre l’emporte
  Given 20 betteraves plantées en pieds, sans récolte
  When je note 6 betteraves pour 1,5 kg et je confirme
  Then il reste 14 pieds
  And aucun poids n’est ajouté aux kilos récoltés
  And une seule récolte est affichée

Scenario: récolte supérieure au reste connu
  Given il reste 5 salades au carnet
  When je note une récolte de 8 salades et je confirme
  Then les 8 salades sont notées
  And l'écart avec les 5 pieds du carnet est signalé
  And le reste affiché n'est pas négatif

Scenario: cueillettes successives d'une culture reproductrice
  Given 30 pieds de haricots semés en pleine terre et 800 g déjà récoltés
  When je note 500 g de plus et je confirme
  Then le rendement de la saison est de 1,3 kg
  And les 30 pieds restent en place jusqu'à une perte ou une fin de culture
  And le bouton "C'était la dernière" n'est pas proposé
```

**Labels :** `us`, `stock`, `recolte`, `cycle-de-vie`, `bot`, `pwa`
