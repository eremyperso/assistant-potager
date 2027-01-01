**ID :** US-378
**Titre :** Placer les liens dans la réponse du bilan, dire un résumé complet à voix haute et noter un mot à la clôture
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux que chaque lien du bilan soit sous la partie qu'il concerne, et que la lecture à voix haute donne un résumé entier
Afin d'agir sans chercher en bas de la réponse, et de ne pas entendre un bilan coupé au milieu

Et je veux aussi ajouter un mot à moi quand je clos une culture, afin de retrouver dans son bilan ce que j'en retiens

**Contexte fonctionnel :**
Ajout du 23/12, demandé par le porteur après essai de la clôture de saison (US-374). Aujourd'hui les liens du bilan sont regroupés sous la réponse. La lecture à voix haute s'appuie sur le résumé parlé (US-303), plafonné à 300 caractères (`VOIX_ORAL_MAX_CARACTERES`) : quand le résumé du modèle est refusé ou indisponible, le texte affiché est coupé, ce qui convient mal à un bilan fait de listes **[à vérifier : quel chemin a été emprunté lors des essais, d'après le journal du serveur]**.
Le bilan étant rédigé par l'application, elle peut aussi placer les liens et écrire le résumé parlé à partir des mêmes chiffres.

Second ajout du 23/12 : à la clôture, le texte noté est fixé par l'application (« Récoltée en entier », ou rien). Le geste de fin de culture porte déjà un champ commentaire.

**Critères d'acceptance :**
- [ ] CA1 : Dans le compagnon de la PWA, chaque lien du bilan s'affiche sous la partie concernée : « Ouvrir la saison » sous les cultures, « Passer en revue les cultures à clore » sous « À compléter dans le carnet »
- [ ] CA2 : Chaque ligne de « À regarder » ouvre le bilan de la culture nommée
- [ ] CA3 : Aucun lien n'est répété en bas de la réponse ; une partie absente n'affiche pas son lien
- [ ] CA4 : Les réponses déjà enregistrées dans l'historique restent lisibles, et les liens d'une nouvelle réponse sont toujours là après rechargement **[à vérifier : conservation des liens dans l'historique]**
- [ ] CA5 : La lecture à voix haute d'un bilan de saison dit un résumé **écrit par l'application** (saison, total récolté, meilleure culture, cultures à clore, nombre de points à regarder), sans appel au modèle, sous le plafond, en phrases complètes, terminé par « Le détail est à l'écran. »
- [ ] CA6 : Le résumé parlé couvre les trois formes du bilan : saison entière, une culture ou une parcelle, saison sans donnée ; aucun chiffre absent du bilan affiché
- [ ] CA7 : Pour les autres réponses, un résumé parlé obtenu par coupure se termine par « Le détail est à l'écran. » sans dépasser le plafond ; une carte à confirmer garde sa formule actuelle
- [ ] CA8 : Telegram et les assistants IA (MCP) gardent le texte et les liens actuels
- [ ] CA9 : La fiche `doc_app` du bilan décrit les liens et la lecture à voix haute ; test US-099 vert
- [ ] CA10 : Dans la revue des cultures à clore, chaque ligne cochée propose « Ajouter une note » ; le champ n'apparaît qu'à la demande et reste facultatif
- [ ] CA11 : La note est propre à sa culture et complète le mot automatique sans le remplacer (« Récoltée en entier : radis creux, semer plus tôt ») ; sans mot automatique, la note est écrite seule
- [ ] CA12 : La note s'affiche dans le carnet et la fiche bilan de la culture, et dans le Journal
- [ ] CA13 : Une ligne décochée n'affiche pas le champ et rien n'est enregistré pour elle ; une note trop longue est refusée avec sa limite, sans perdre la saisie
- [ ] CA type : La bulle de réponse reste lisible à 375px/768px/desktop, en clair et en sombre, sans défilement horizontal ; la revue avec le champ de note aussi

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : consultation (PWA), compagnon, voix
- Migration BDD requise : non visée ; à remonter au porteur si la conservation des liens en demande une
- Dépendances : US-303, US-304, US-372, US-374
- Hors périmètre : reformuler les réponses libres de Gaston ; aucune règle déclenchée par la formulation d'une question ; aucun appel payant de mesure
- Maquette : aucune à ce jour ; la référence est la bulle de réponse existante. Le champ de note est à ajouter à la section « Clôture assistée » (Claude Design)
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — texte assemblé par l'application et affichage ; ni Opus ni Fable ne sont requis

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Given la saison 2026 compte 2 cultures sans fin notée
When le jardinier demande à Gaston le bilan de sa saison
Then le lien "Passer en revue les cultures à clore" est sous "À compléter dans le carnet"
And aucun lien n'est répété en bas de la réponse

Given le mode vocal est actif
When le jardinier écoute cette réponse
Then il entend un résumé en phrases complètes, avec les chiffres du bilan
And le résumé se termine par "Le détail est à l'écran."

Given le radis de la parcelle principale est à clore
When le jardinier ajoute la note "radis creux, semer plus tôt" et confirme
Then la fin de culture porte "Récoltée en entier : radis creux, semer plus tôt"
And la note se lit dans la fiche bilan du radis
```

**Labels GitHub :** `us`, `frontend`, `pwa`, `compagnon`, `voix`, `bilan-saison`
