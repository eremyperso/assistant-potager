**ID :** US-379
**Titre :** Copier une réponse de Gaston ou toute la conversation affichée

**Story :**
En tant que jardinier
Je veux copier d'un geste une réponse de Gaston, ou toute la conversation que j'ai sous les yeux
Afin de la garder dans mes notes ou de l'envoyer à quelqu'un sans la retaper ni la sélectionner au doigt

**Contexte fonctionnel :**
Le panneau du compagnon (PWA, US-271, refondu par US-357) ne propose aucune copie. Le porteur attend le symbole de copie habituel des assistants IA.
Arbitrages du porteur : « tout le dialogue » désigne **ce qui est affiché dans le panneau**, pas l'historique conservé ; la sortie se fait par le **presse-papiers seulement**, sans fichier ni menu de partage.

**Critères d'acceptance :**

*Copie d'une réponse*
- [ ] CA1 : Chaque réponse de Gaston qui porte un texte affiche un symbole de copie sous la bulle : réponses du tour en cours, réponses reprises à l'ouverture du panneau et messages spontanés compris. Les bulles du jardinier, les messages d'erreur et les textes d'accueil ou d'ouverture n'en ont pas
- [ ] CA2 : Toucher le symbole copie le texte entier de cette réponse, paragraphes et listes conservés, suivi de la ligne « Sources : … » quand la réponse en affiche une. Ni les boutons (Écouter, Approfondir, avis, choix proposés) ni leurs libellés ne sont copiés
- [ ] CA3 : La réussite est signalée brièvement (le symbole devient une coche et « Copié » est annoncé, environ 2 secondes), sans ajouter de message au fil de la conversation

*Copie de la conversation*
- [ ] CA4 : Une action « Copier la conversation » est disponible dans l'en-tête du panneau, avec un libellé accessible. Elle est inactive quand le panneau n'affiche aucun message (accueil seul)
- [ ] CA5 : La copie contient ce qui est affiché au moment du geste, dans l'ordre de l'écran : phrases du jardinier, réponses de Gaston (avec leurs sources) et messages spontanés. Elle n'interroge pas l'historique conservé : après « Recommencer » ou une conversation close, seul ce qui reste à l'écran est copié
- [ ] CA6 : Chaque intervention est précédée de « Moi » ou de « Gaston », avec la date et l'heure quand elles sont connues (rien n'est inventé sinon), et séparée de la suivante par une ligne vide
- [ ] CA7 : Une carte « À enregistrer » affichée figure dans la copie avec une ligne par proposition et son état (en attente, confirmée, abandonnée, en échec), de sorte qu'un texte copié ne laisse jamais croire qu'un geste seulement proposé a été enregistré

*Comportement commun*
- [ ] CA8 : Le texte collé est du texte simple, lisible dans une application de notes, un courriel ou une messagerie : sans balises ni symboles de mise en forme propres à l'interface. Un lien vers un écran de l'application est rendu par son libellé
- [ ] CA9 : Si le presse-papiers est indisponible ou refusé, le jardinier en est averti en français et aucun « Copié » n'est affiché
- [ ] CA10 : Copier ne modifie rien : aucune écriture au carnet, aucune proposition confirmée ou abandonnée, aucun appel à un modèle, et la conversation reste inchangée
- [ ] CA11 : Sur mobile, les deux actions ont une cible tactile d'au moins 44 px et l'en-tête reste lisible à 375 px avec ses autres boutons (Support, Recommencer, Fermer) ; elles sont utilisables au clavier sur ordinateur
- [ ] CA12 : La fiche du corpus sur les réponses et la mémoire du compagnon décrit les deux actions et leur limite (seul ce qui est affiché est copié)
- [ ] CA type : Le rendu est cohérent avec l'écran de Gaston d'US-357 à 375px/768px/desktop (la maquette de référence ne montre pas ces actions)

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : interaction (compagnon PWA) | consultation
- Migration BDD requise : non
- Dépendances : US-271 (panneau compagnon), US-357 (écran de Gaston refondu)
- Hors périmètre : export en fichier, menu de partage du téléphone, copie de l'historique conservé au-delà de ce qui est affiché, bot Telegram (la copie y est déjà native)

**Estimation :** 3 points

**Scénario Gherkin :**
```gherkin
Given le panneau de Gaston affiche deux questions du jardinier et deux réponses
When le jardinier touche le symbole de copie sous la seconde réponse
Then le presse-papiers contient le texte de cette seule réponse
And le symbole devient une coche et "Copié" est annoncé

When il touche "Copier la conversation"
Then le presse-papiers contient les quatre messages dans l'ordre, chacun précédé de "Moi" ou "Gaston"

Given une carte "À enregistrer" est affichée et n'a pas été confirmée
When le jardinier copie la conversation
Then la proposition figure dans le texte avec la mention "en attente"
And rien n'est écrit au carnet

Given le presse-papiers est refusé par le navigateur
When le jardinier touche un symbole de copie
Then un message indique que la copie a échoué
And "Copié" n'est pas affiché
```

**Labels :** `us`, `frontend`, `pwa`, `compagnon`
