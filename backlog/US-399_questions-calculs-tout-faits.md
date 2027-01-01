**ID :** US-399
**Titre :** Répondre aux questions et aux bilans avec les chiffres calculés par l'application
**Épic :** ÉPIC 24 — Un seul lecteur

**Story :**
En tant que jardinier
Je veux demander avec mes mots ce qui reste en terre, ce que j'ai récolté ou le bilan de ma saison
Afin d'avoir une réponse juste, sans connaître de commande

**Contexte fonctionnel :**
Au 3e passage, les six questions de fin de saison ont échoué (étapes 130 à 135) : « rien d'enregistré » alors que des cultures étaient en place, questions prises pour des gestes, bilan additionné par le modèle avec 25 kg de tomates au lieu de 33. Dans le même temps, `/bilan` donnait les bons poids. Les bons calculs existent ; le bot n'y a pas accès quand on lui parle (audit, cause C8).

Depuis l'US-396, le moteur reconnaît une question mais la remet à l'ancienne chaîne de réponse. Cette US la remplace : le modèle choisit ce qu'il faut consulter, l'application calcule, le modèle formule.

**Critères d'acceptance :**

*Comprendre la question*
- [ ] CA1 : Toute question libre posée sur Telegram, écrite ou vocale, est comprise par le même modèle que les gestes. Aucun mot de la phrase ne décide du chemin
- [ ] CA2 : Une question qui dépend de la précédente est comprise d'après la conversation (« et pour les courgettes ? »)
- [ ] CA3 : Une question n'écrit rien, ne produit aucune carte et ne touche pas à une demande en préparation
- [ ] CA4 : Un message qui contient un geste et une question reçoit la carte du geste **et** la réponse

*Répondre juste*
- [ ] CA5 : Le bot sait dire : ce qui est en place et où, ce qui reste en pépinière, les récoltes, pertes, ventes et dons, l'historique d'une culture, le bilan de la saison et celui d'une culture
- [ ] CA6 : Ces réponses acceptent une culture, une variété, une parcelle, un type de geste, une période et un lot
- [ ] CA7 : Tout total, nombre, poids ou date de la réponse vient d'un calcul de l'application. Le modèle n'additionne, ne convertit et n'estime rien
- [ ] CA8 : Pour la même demande, la réponse donne les mêmes chiffres que `/stats`, `/bilan` et les écrans de la PWA
- [ ] CA9 : Le rendement de la saison et les pieds actifs sont donnés séparément. **Végétatif** : les pieds récoltés ne sont plus en place ; si le reste n'est pas sûr, la culture est « en récolte », avec son cumul par unité. **Reproducteur**, semé en place ou planté : les récoltes se cumulent et les pieds restent jusqu'à une perte ou une fin de culture
- [ ] CA10 : Ventes et dons de plants sont comptés séparément, puis ensemble si la question porte sur les deux
- [ ] CA11 : Une correction de geste est prise en compte ; un geste annulé ne compte plus

*Répondre honnêtement*
- [ ] CA12 : « Rien d'enregistré » n'est dit qu'après une vraie recherche restée vide. La réponse précise alors ce qui a été cherché
- [ ] CA13 : Une liste raccourcie le dit et renvoie vers la commande ou l'écran qui la montre en entier. Un total porte toujours sur la liste complète
- [ ] CA14 : Si le modèle ou un calcul ne répond pas, le bot le dit et n'improvise aucun chiffre
- [ ] CA15 : La réponse est courte : elle répond d'abord à la question, sans commentaire sur des cultures non demandées

*Le reste ne régresse pas*
- [ ] CA16 : Les conseils de jardinage, la météo, le calendrier et le mode d'emploi gardent leurs réponses actuelles. Les commandes et les boutons fonctionnent comme avant

*Prouver*
- [ ] CA17 : Des tests à modèle factice vérifient que chaque chiffre des réponses vient d'un calcul, avec des phrases inventées
- [ ] CA18 : Avec l'accord écrit du porteur, et après `--dry-run`, un essai sur le vrai modèle joue des questions en lecture seule sur un potager rempli. Le rapport porte son commit et compte les réponses **justes**, **incomplètes** et **contenant un chiffre faux**
- [ ] CA19 : **ARRÊT** s'il reste un seul chiffre faux : le porteur décide de la suite. Aucune règle ni aucun contrôle sur les mots n'est ajouté entre-temps
- [ ] CA20 : La fiche `statistiques-et-bilans.md`, `/help` et le guide décrivent les questions possibles avec des exemples à dire. La réingestion du corpus est signalée au porteur

**Question ouverte (porteur) :**
Un bilan de culture tait aujourd'hui les récoltes qui ne sont rattachées à aucune culture (13 kg de tomates affichés, 18 au carnet). Afficher le total **et** ce qui n'est pas rattaché, ou garder l'affichage actuel ? Recommandation : afficher les deux. Tant que ce n'est pas tranché, le calcul du bilan ne change pas ; cela peut faire différer CA8 entre un total de récoltes et un bilan de culture, pour d'anciens gestes.

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : analyse, consultation, interaction Telegram
- Migration BDD requise : non
- Dépendances : US-396, US-397, US-398 ; US-366 et US-372 (bilans déjà calculés)
- **Absorbe l'US-388** (épic 23) : ses lectures sont reprises ici pour Telegram ; la PWA les reçoit par l'US-401
- Règle aussi le point du carnet sur un bilan de culture demandé en toutes lettres, qui ouvrait les statistiques
- L'audit prévient (§ 9) : le 25/12, sans contrôle du code, 25 passages sur 330 étaient fautifs, contre 2 avec. D'où CA7, CA18 et CA19
- Volume et coût de CA18 : à annoncer par `--dry-run`, non estimés ici
- Hors périmètre : PWA (US-401), fiabilité du mode d'emploi (chantier distinct, après l'US-401), nouveaux calculs ou nouveaux écrans
- Modèle / effort conseillé : **Sonnet 5.6, `medium`** ; ni Opus ni Fable requis

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Scenario: ce qui est encore en place
  Given 12 céleris plantés dont 5 récoltés, et des fèves semées en pleine terre sans quantité
  When le jardinier demande ce qu'il a encore au jardin
  Then la réponse cite 7 céleris et les fèves en place, avec leurs parcelles
  And aucun nombre de pieds n'est donné pour les fèves

Scenario: rendement cumulé d'une culture reproductrice
  Given 30 pieds de haricots, avec une récolte de 800 g puis une de 500 g
  When le jardinier demande combien il en a récolté
  Then la réponse donne 1,3 kg
  And les 30 pieds sont toujours dits en place

Scenario: question qui suit la précédente
  Given le bot vient de donner le bilan des aubergines
  When le jardinier demande la même chose pour les poivrons
  Then il reçoit le bilan des poivrons, identique à celui de la commande "/bilan"

Scenario: une question ne dérange pas une demande en préparation
  Given une plantation attend l'accord du jardinier
  When il demande ce qu'il reste en pépinière
  Then il reçoit la réponse
  And la plantation attend toujours son accord
```

**Labels :** `us`, `compagnon`, `telegram`, `consultation`, `bilan-saison`
