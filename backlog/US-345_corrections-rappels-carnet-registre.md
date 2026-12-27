**ID :** US-345
**Titre :** Porter corrections, annulations, rappels et carnet dans le registre de capacités
**Épic :** ÉPIC 23 — Gaston autonome *(nom à valider ; rattachée le 27/12/2026, auparavant ÉPIC 20 — Compagnon client des capacités)*

**Story :**
En tant que jardinier
Je veux pouvoir dire au compagnon à capacités « retiens que… », « rappelle-moi… », « corrige ce que tu as fait » ou « annule »
Afin de garder avec le nouveau moteur tout ce que l'agent actuel sait déjà faire

**Contexte fonctionnel :**
Lot 3, §4.2 de `ARCHITECTURE_COMPAGNON_CAPACITES.md`. Les capacités `retenir_carnet`, `programmer_rappel`, `corriger_action` et `annuler_action` existent dans l'agent actuel (US-262, US-265, US-268) mais pas dans le registre. Elles y sont portées comme des propositions, selon les règles R1 à R5 d'US-338, et deviennent aussi disponibles pour le MCP si leur portée le permet.

**Critères d'acceptance :**
- [ ] CA1 : `retenir_carnet` propose une note de carnet ; elle s'écrit à la confirmation
- [ ] CA2 : `programmer_rappel` propose un rappel avec date et texte ; une date absente ou ambiguë est demandée, jamais inventée
- [ ] CA3 : `corriger_action` et `annuler_action` s'appuient sur les actions menées (`actions_menees`) ; seules les actions corrigeables ou annulables sont proposées ; une annulation destructrice ne se confirme qu'au bouton
- [ ] CA4 : Le registre expose ces capacités au MCP seulement si le test de parité et la portée MCP le permettent ; sinon la limite est documentée
- [ ] CA5 : Parité mesurée avec l'agent actuel sur les cas correspondants du jeu d'évaluation, avec accord sur le passage réel

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement
- Migration BDD requise : non
- Dépendances : US-344 ; US-262, US-265, US-268 ; US-337 pour la mesure
- Modèle / effort conseillé : **Sonnet 5.5, `medium`**

**Estimation :** 3 points

**Scénario Gherkin :**
```gherkin
Given le compagnon vient d'enregistrer un semis de 20 radis sur la planche nord
When le jardinier dit "non, c'était 12"
Then le compagnon propose de corriger la quantité du semis à 12
And la correction ne s'applique qu'après confirmation
```

**Labels GitHub :** `us`, `sprint-X`, `compagnon`, `enregistrement`

---

## Cadrage du 17/12/2026 — corrections et annulations

**Constat (recette du 17/12).** Dans l'agent actuel, le code lit la phrase quatre fois : une regex décide si l'outil d'annulation est offert, des regex repassent sur la cible choisie par le modèle, des relances et un filet rattrapent ou remplacent le modèle. Chaque reformulation ouvre un nouveau cas. Porter ce fonctionnement à l'identique dans le registre reproduirait le défaut : la « parité » de CA5 ne suffit pas.

**Partage des rôles.** Le modèle comprend la phrase et désigne la cible. Le code vérifie la cible et les droits, et ne lit jamais la phrase.

**Critères ajoutés :**
- [ ] CA6 : les capacités de correction et d'annulation sont offertes à chaque tour où le jardinier a au moins un geste modifiable, quelle que soit sa formulation
- [ ] CA7 : le modèle reçoit les gestes modifiables (identifiant, type, culture, variété, parcelle, quantité, date) et désigne la cible par son identifiant ; s'il hésite, il pose une question
- [ ] CA8 : le code contrôle seulement : le geste existe, appartient au potager, le rôle le permet, les champs sont valides, le geste n'a pas de suites bloquantes. Aucune regex, liste de verbes ou racine de mots sur la phrase
- [ ] CA9 : la carte nomme en clair le geste visé (type, culture, parcelle, date) ; rien n'est écrit sans le bouton
- [ ] CA10 : un geste saisi en plusieurs lignes (fin de culture de plusieurs variétés) se désigne et s'annule en entier
- [ ] CA11 : acceptation sur 20 à 30 phrases écrites par le porteur, non lues avant la mesure. Seuils proposés, à valider : 0 carte visant un autre geste que celui voulu ; 85 % de bonne carte ou de question utile
- [ ] CA12 : au retrait de l'ancien moteur (US-347), disparaissent avec lui : `demande_une_annulation`, `_RACINES_GESTE`, `nommees`, `designer`, `filet`, `geste_a_ecarter`, `correction_sans_appel`

**Découpage proposé :**

| Lot | Contenu | Points | Modèle | Effort |
|---|---|---|---|---|
| 345a | Correction + annulation (CA3, CA6 à CA10) | 5 | Sonnet 5.5 | medium |
| 345b | Rappels + carnet + portée MCP (CA1, CA2, CA4) | 2 | Sonnet 5.5 | low |
| 345c | Mesure sur les phrases du porteur (CA5, CA11), appels payants sur accord | 1 | Sonnet 5.5 | low |

Production : 345a, puis 345c, puis 345b. Ni Opus ni Fable requis.

**Décision du porteur (17/12/2026) :** US-345 reste après les tests G2 et sera implémentée en entier à ce moment-là. Pas de correctif intermédiaire, pas de regex.

**Décision du porteur (27/12/2026), remplace celle du 17/12 :** US-345 rejoint l'épic 23 et n'attend plus la fin des tests G2. Son démarrage reste soumis au GO du porteur.
