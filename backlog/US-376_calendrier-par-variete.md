**ID :** US-376
**Titre :** Associer un calendrier propre à une variété

**Story :**
En tant que jardinier
Je veux que chaque variété puisse avoir son calendrier
Afin que les périodes affichées et les conseils correspondent à ce que je cultive

**Contexte fonctionnel :**
Demande du porteur (13/12/2026) : la variété doit être gérée avec la culture, dans sa fiche de détail et dans son calendrier ; le format du référentiel accepte un champ `variete`. Cette US abroge la règle « une conduite, jamais une variété » (US-068 / CA1).

**Critères d'acceptance :**
- [ ] CA1 : Le manifeste accepte `variete` (facultatif) sur `cultures_calendriers` ; deux variétés d'une culture ne s'écrasent pas ; le rejeu ne crée aucun doublon
- [ ] CA2 : Sans variété, la lecture est identique à avant
- [ ] CA3 : Une variété sans calendrier lit celui de sa culture, et l'écran le dit
- [ ] CA4 : Une variété avec calendrier prend ses fenêtres en bloc ; ses durées manquantes sont celles de la culture
- [ ] CA5 : La fiche culture permet de choisir la variété et affiche son calendrier et sa confiance de semis
- [ ] CA6 : Le recalage du plan, les lots de pépinière et les rappels suivent la variété du geste
- [ ] CA7 : `/calendrier <culture> <variété>` lit et corrige la variété, pour le potager seulement

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : consultation, interaction Telegram, enregistrement
- Migration BDD requise : oui (v83, colonnes `variete` et `variete_normalisee` sur `itineraire_cultural`)
- Dépendances : US-068 (règle CA1 abrogée)
- Hors périmètre : la bande « bon moment pour semer », le veilleur, l'écran Cultures, la frise conseillée des tuiles et `/semer` restent par culture. Aucune donnée de variété nouvelle n'est produite : les variétés qui étaient saisies comme cultures au référentiel y ont été redécoupées (14/12, valeurs inchangées). La reprise des cultures et gestes déjà en base sous l'ancien nom n'en fait pas partie.

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Feature: Calendrier propre à une variété

  Scenario: Variété disposant de son calendrier
    Given une culture dont une variété a son propre calendrier
    When le jardinier choisit cette variété sur la fiche de la culture
    Then le calendrier et la confiance de semis de la variété sont affichés
    And les durées que la variété ne précise pas sont celles de la culture

  Scenario: Variété sans calendrier
    Given une variété sans calendrier propre
    When le jardinier consulte son calendrier
    Then le calendrier de la culture est affiché
    And l'écran indique qu'il s'agit de celui de la culture

  Scenario: Correction depuis Telegram
    Given un potager qui cultive une variété
    When le jardinier corrige son calendrier avec /calendrier <culture> <variété>
    Then la correction ne s'applique qu'à ce potager
```

**Labels :** `us`, `calendrier`, `referentiel`
