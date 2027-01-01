**ID :** US-387
**Titre :** Gérer son suivi personnel et ses potagers avec Gaston
**Épic :** ÉPIC 23 — Gaston autonome *(nom à valider)*

**Story :**
En tant que jardinier
Je veux demander à Gaston mes rappels, mon carnet, mes réglages, mes gestes en attente ou un changement de potager
Afin de tout régler dans la même conversation, sans ouvrir Telegram

**Contexte fonctionnel :**
Lignes du tableau de parité (US-380) : **S2, S3, S5 à S7** (S4 : US-391). US-345 apporte déjà « retiens que… » et « rappelle-moi… » (ligne S1). Cette US couvre le reste. Une partie existe en écran dans la PWA : Gaston doit pouvoir le faire aussi, sans créer un second réglage.

Les règles communes R1 à R8 d'US-380 s'appliquent.

**Critères d'acceptance :**
- [ ] CA1 : **Rappels** : Gaston liste les rappels à venir et permet d'en annuler un au bouton
- [ ] CA2 : **Carnet du compagnon** : Gaston montre ce qu'il a retenu, permet de changer les objectifs et le niveau, et d'effacer un point ou tout le carnet. L'effacement se confirme au bouton et ne touche jamais les gestes du potager
- [ ] CA3 : **Profil** : prénom, ton et messages spontanés (thèmes, silence, heure du point du matin) se lisent et se changent par Gaston, avec les mêmes valeurs que sur Telegram
- [ ] CA4 *(repris par US-391, à ne pas refaire ici)* : **Gestes en attente** : Gaston présente la file, puis chaque geste avec « Confirmer », « Plus tard » et « Abandonner ». Le geste garde la date de son dépôt ; il est écrit une seule fois, même s'il est aussi confirmé sur Telegram
- [ ] CA5 *(repris par US-391)* : Quand la file couvre plusieurs potagers, chaque geste s'enregistre dans le sien, et Gaston le nomme
- [ ] CA6 : **Changer de potager** : Gaston propose les potagers accessibles, change le potager actif et le dit. Une proposition préparée avant le changement ne s'exécute jamais dans un autre potager que le sien
- [ ] CA7 : **Rejoindre un potager** : le code d'invitation saisi dans la conversation est accepté, avec les mêmes réponses que Telegram (inconnu, expiré, déjà utilisé, déjà membre). Le code n'est ni répété dans une réponse ni gardé dans la mémoire de la conversation
- [ ] CA8 : **Voix** : Gaston dit si la lecture à voix haute est active et propose de la changer, avec le réglage « Voix » existant de la PWA. La différence avec Telegram (lecture après une dictée seulement) est dite, pas masquée
- [ ] CA9 : Un changement fait par Gaston se voit dans l'écran correspondant, et l'inverse
- [ ] CA10 : Pour lier ou délier Telegram, Gaston ouvre l'écran existant du compte. Pour ce que Telegram ne fait pas non plus (inviter un membre, archiver ou supprimer un potager), il indique l'écran, sans carte
- [ ] CA11 : Corpus `doc_app`, aide et guide mis à jour, en particulier `compagnon-telegram.md` (section « Enregistrer sans passer par la conversation »), `messages-spontanes.md` et `potager-partage-et-roles.md`
- [ ] CA type : Le rendu correspond visuellement à l'écran de Gaston de référence (US-357) à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : consultation, enregistrement
- Migration BDD requise : non
- Dépendances : US-380 ; US-344 ; **US-345** (carnet et rappels) ; US-381 à US-383 pour confirmer les gestes de la file
- La confirmation d'un geste de la file suit les règles du cycle de vie d'US-381 et US-383, selon que la culture est végétative ou reproductrice
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — plusieurs petits domaines, attention au potager visé

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Scénario: Confirmer un geste en attente
  Given une plantation déposée hier attend dans ma file
  When je demande à Gaston mes gestes en attente
  Then il me présente la plantation avec "Confirmer", "Plus tard" et "Abandonner"
  When je confirme
  Then la plantation est au carnet à la date d'hier
  And elle n'est plus dans la file, ni ici ni sur Telegram

Scénario: Changer de potager avec une proposition ouverte
  Given Gaston me propose une récolte dans le potager "Maison"
  When je passe sur le potager "Parents"
  Then la récolte n'est jamais enregistrée dans "Parents"
```

**Labels :** `us`, `compagnon`, `pwa`, `rappels`, `profil`, `potager`
