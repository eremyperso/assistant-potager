**ID :** US-374
**Titre :** Clore les cultures oubliées en une confirmation (clôture de saison assistée)
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux que l'application me liste les cultures dont je n'ai pas noté la fin, me propose une date pour chacune et les clôture en une confirmation
Afin que mon bilan ne reste pas plein de cultures « en cours » qui n'existent plus

**Contexte fonctionnel :**
Lot 3 de l'ÉPIC 22. Audit § 5.8. **Décision D8 (13/12)** : la clôture est proposée **une fois** à tous les potagers existants, au premier affichage de la vue Saison. Les cultures plantées avant US-320 (12/11/2026) n'ont jamais eu de fin de culture, et une fin s'oublie facilement.
Les fins sont écrites par le chemin de confirmation existant et rattachées à leur culture de saison (US-364).

**Critères d'acceptance :**
- [ ] CA1 : Depuis le filtre « À clore » de la vue Saison, le Mot de Gaston ou Gaston (« fais le point sur ma saison »), un parcours liste les cultures à clore avec leur dernier geste
- [ ] CA2 : Pour chacune, une date proposée : la dernière récolte, sinon le dernier geste ; modifiable avant confirmation
- [ ] CA3 : Le jardinier clôt une culture, plusieurs cochées, ou toutes, **en une confirmation** ; il peut en écarter une (« encore en place »), qui ne lui est plus proposée tant qu'un nouveau geste ne la fait pas revenir
- [ ] CA4 : Chaque clôture écrit une `fin_culture` datée, rattachée à sa culture de saison ; une culture végétative entièrement récoltée peut aussi être déclarée « récoltée » plutôt que « finie », sans fausser les pieds terminés (US-363)
- [ ] CA5 : Un signal « fin notée tard » (US-373) propose « Corriger la date » : la date de la fin existante est modifiée par le chemin de correction des gestes existant **[à vérifier : correction de date disponible dans la PWA]**
- [ ] CA6 : **D8** : au premier affichage de la vue Saison, si des cultures sont à clore, la clôture est proposée une fois par potager. Le fait d'avoir proposé est mémorisé sans migration si un réglage existant le permet ; sinon le besoin est remonté au porteur avant d'en ajouter une
- [ ] CA7 : Gaston peut lancer le parcours de lui-même à partir de novembre, par le veilleur (US-373, `COMPAGNON_PROACTIF`)
- [ ] CA8 : Couverture des cycles de vie : végétatif récolté d'un coup (fin à la dernière récolte), reproducteur à récoltes multiples, reproducteur semé en pleine terre, culture sans aucune récolte (fin au dernier geste)
- [ ] CA9 : Corpus `doc_app` : `recoltes-et-pertes.md` (ou fiche dédiée) décrit la clôture de saison ; test US-099 vert
- [ ] CA type : Le rendu correspond visuellement à la **maquette Claude Design de l'ÉPIC 22** (parcours de clôture) à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement, consultation (PWA), compagnon
- Migration BDD requise : non visée (voir CA6)
- Dépendances : US-364, US-368, US-373 ; **maquette Claude Design du parcours de clôture validée**
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — écriture par lot via le chemin de confirmation existant ; ni Opus ni Fable ne sont requis

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Given le pâtisson de la parcelle 17, planté le 10/06, n'a aucun geste depuis
And la salade "batavia" de la bordure, dernière récolte le 20/09, n'a pas de fin notée
When le jardinier ouvre la vue Saison pour la première fois
Then l'application propose de passer en revue 2 cultures à clore
When il garde les dates proposées et confirme
Then deux fins de culture sont écrites au 10/06 et au 20/09
And les deux cultures passent en "Terminées"
```

**Labels GitHub :** `us`, `frontend`, `pwa`, `saison`, `compagnon`, `evenements`, `bilan-saison`
