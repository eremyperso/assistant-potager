# US-376 — Un calendrier propre à une variété

**Demande du porteur (13/12/2026)** : la variété doit être gérée avec la culture, dans sa fiche de détail et dans
son calendrier ; le format du référentiel accepte un champ `variete`. Abroge « une conduite, jamais une variété »
(US-068 / CA1).

**En tant que** jardinier, **je veux** que chaque variété puisse avoir son calendrier **afin que** les périodes
affichées et les conseils correspondent à ce que je cultive.

## Critères d'acceptation
- CA1 — Le manifeste accepte `variete` (facultatif) sur `cultures_calendriers` ; deux variétés d'une culture ne
  s'écrasent pas ; le rejeu ne crée aucun doublon.
- CA2 — Sans variété, la lecture est identique à avant.
- CA3 — Une variété sans calendrier lit celui de sa culture, et l'écran le dit.
- CA4 — Une variété avec calendrier prend ses fenêtres en bloc ; ses durées manquantes sont celles de la culture.
- CA5 — La fiche culture permet de choisir la variété et affiche son calendrier et sa confiance de semis.
- CA6 — Recalage du plan, lots de pépinière et rappels suivent la variété du geste.
- CA7 — `/calendrier <culture> <variété>` lit et corrige la variété, pour le potager seulement.

## Hors périmètre
Bande « bon moment pour semer », veilleur, écran Cultures, frise conseillée des tuiles et `/semer` restent par
culture. Aucune donnée de variété nouvelle n'est produite : les variétés qui étaient saisies comme cultures au
référentiel y ont été redécoupées (14/12, valeurs inchangées). La reprise des cultures et gestes déjà en base sous
l'ancien nom n'en fait pas partie.
