**ID :** US-364
**Titre :** Rattacher à l'écriture une récolte, une perte, une fin ou une note à sa culture, et demander quand c'est ambigu
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux que chaque récolte, perte, fin de culture ou note soit rattachée à la bonne culture dès que je la note
Afin que le bilan de chaque culture soit juste au cas par cas, et pas seulement en moyenne

**Contexte fonctionnel :**
Lot 0 de l'ÉPIC 22. Audit § 3.4 et § 5.3 ; **décision D3 (13/12) : option A + B**, rattachement écrit au geste, sans migration, et calcul actuel pour le passé.
Seule la chaîne semis → godet → plantation est écrite aujourd'hui. Tout ce qui suit la plantation est rapproché après coup par parcelle, nom, variété et date : une récolte sans parcelle n'est rattachée que si la culture n'est en place que sur une parcelle, une récolte sans variété est répartie au prorata, deux séries successives sur une même ligne se départagent par la date.
Le lien s'écrit dans la colonne existante `source_evenement_ids`, avec l'identifiant de la culture de saison (l'id de son geste d'origine, comme `serie_id`). Le patron est celui du lot réparti sur plusieurs parcelles (US-241, `controler_origine_sortie`).

**Critères d'acceptance :**
- [ ] CA1 : À l'écriture d'une `recolte`, d'une `perte` ou d'une `fin_culture`, le service des gestes résout la culture de saison concernée et l'écrit dans `source_evenement_ids`. Un seul chemin d'écriture pour la PWA, le bot, Gaston et les propositions MCP (aucune logique dans les handlers)
- [ ] CA2 : **Rattachement sans question** quand une seule culture en place correspond (culture + parcelle, ou culture seule présente sur une seule parcelle, ou variété qui départage)
- [ ] CA3 : **Question par boutons** quand plusieurs cultures correspondent (même culture sur deux parcelles, deux variétés sans variété dite, deux séries successives sur la même ligne) : « Quels pâtissons ? » → *Planche centrale · 4 pieds* / *Parcelle 17 · 3 pieds*. Même rendu au bot et dans Gaston ; la réponse au bouton écrit le geste rattaché
- [ ] CA4 : Les soins (arrosage, paillage, taille…) et les observations sont rattachés quand ils nomment une culture sans ambiguïté ; **jamais de question pour eux** : ambigus, ils restent sans lien et le calcul actuel s'applique
- [ ] CA5 : Couverture des cycles de vie : végétatif (récolte qui arrache les pieds), reproducteur planté (1re puis N-ième récolte sur la même série), reproducteur semé en pleine terre, fin de vie (fin de culture puis perte totale)
- [ ] CA6 : La lecture se fie d'abord au lien écrit, puis aux règles actuelles pour les gestes sans lien. Un geste rattaché par règle est marqué comme tel (« rattaché par la parcelle ») pour qu'US-366 puisse le dire
- [ ] CA7 : `source_evenement_ids` garde son sens actuel pour la plantation (« 12;15 » vers les godets) ; aucun lien existant n'est réécrit, aucune migration
- [ ] CA8 : Règles G2 : aucune expression régulière sur une phrase, aucune phrase du jeu d'évaluation dans les tests ; la remesure du compagnon, si elle est jugée nécessaire, attend l'accord écrit du porteur
- [ ] CA9 : Corpus `doc_app` : `recoltes-et-pertes.md` décrit la question « Quels … ? » ; test US-099 vert

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement, interaction Telegram, compagnon PWA, MCP
- Migration BDD requise : non (colonne existante)
- Dépendances : US-241 (patron de la question d'origine) ; à rapprocher des règles G2 sur les écritures (US-344, US-345), sans y toucher
- Maquette : non requise (boutons de choix déjà en usage pour les lots)
- Modèle / effort conseillé : **Opus 5.5, `high`** — règles de rattachement et de série sur le chemin d'écriture, partagé par quatre canaux ; une erreur fausse les bilans sans bruit. Fable n'est pas requis

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Given des pâtissons "année 2024" en place sur la planche centrale (4 pieds) et sur la parcelle 17 (3 pieds)
When le jardinier dicte "j'ai récolté 2 kg de pâtissons"
Then l'application demande "Quels pâtissons ?" avec deux boutons
When il touche "Planche centrale · 4 pieds"
Then la récolte est enregistrée et rattachée à la culture de la planche centrale

Given des tomates en place sur une seule parcelle
When le jardinier note une récolte de 1,5 kg de tomates sans parcelle
Then la récolte est rattachée sans question à ces tomates
```

**Labels GitHub :** `us`, `evenements`, `bot`, `compagnon`, `mcp`, `bilan-saison`
