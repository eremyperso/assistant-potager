# admin — PWA d'administration « Pilotage » (Vite + React)

Application **distincte** de celle des jardiniers (`frontend/`), réservée à `ADMIN_EMAIL`, installable
sur téléphone. Elle lit les routes `/admin/pilotage/...` (voir `docs/domaines/pilotage-llm.md`).

```powershell
cd admin
npm install        # une seule fois ; installer AUSSI frontend/ (sa config Tailwind est étendue ici)
npm run dev        # http://localhost:3001/pilotage/ — API via VITE_API_URL (défaut http://localhost:8001)
npm test           # node --test : formats, périodes, filtres, client, service worker, contrat de la vue
npm run build      # génère admin/dist, servi par l'API sous /pilotage/ (app/api/main.py)
```

Sans `admin/dist`, l'API ne sert rien sous `/pilotage/`. Toute modification exige `npm run build`
pour être visible via l'API ; `npm run dev` suffit pour itérer.

## Règles

- **Servie sous `/pilotage/` uniquement** : `vite.config.js` fixe `base: '/pilotage/'`, le manifeste
  (`public/manifest.webmanifest`) et le service worker (`public/sw.js`) n'ont pas d'autre portée. Les
  routes du jardinier et `/admin/...` ne changent pas.
- **Rien du jardinier n'est importé** : ni composant, ni vue, ni contexte de `frontend/src`. Sont
  *partagés* — par fichier, jamais copiés — la configuration Tailwind (`tailwind.config.js` étend
  `../frontend/tailwind.config.js`) et les jetons de l'identité visuelle (`src/index.css` importe
  `frontend/src/index.css` et `brand.css`). Le paquet du frontend ne contient, lui, aucun module d'ici
  (`tests/test_us311_pwa_administration.py`).
- **Connexion existante** : mêmes routes `/auth/...`, mêmes clés `localStorage` que le jardinier
  (`lib/client.js`). L'accès se décide sur `GET /auth/me` (champ `administrateur`) : un compte qui n'est
  pas l'administrateur voit « Accès réservé » et n'envoie **aucune** requête `/admin/...`.
- **Aucune réponse `/admin/...` en cache ni sur l'appareil** : le service worker ne met en cache que la
  coquille (`strategie()` de `sw.js`, testée) ; les dernières valeurs ne vivent qu'en mémoire
  (`hooks/useDonnees.js`). Hors ligne, l'application s'ouvre et dit qu'elle n'a pas de données.
- **Filtres dans l'adresse** : période, provenance, canal, modèle dans la requête (`lib/filtres.js`),
  vue dans le fragment (`#/consommation`). Un défaut n'apparaît pas dans l'adresse. La liste et la fiche ouverte de
  « Potagers et jardiniers » y sont aussi, par numéro : `#/potagers/12`, `#/potagers/jardiniers/7` (`lib/navigation.js`).
  Changer de lieu ajoute une étape à l'historique (« précédent » marche) ; changer un filtre n'en ajoute pas.
- **Pannes** : une requête est abandonnée après 30 s (`DELAI_MS`) ; seul un refus du jeton déconnecte, jamais un serveur
  coupé ou en erreur. `GardeFou` entoure la vue : une erreur d'affichage laisse la navigation en place.
- **Commandes** : 34 px de haut à la souris (listes, boutons, `Segments`), alignées entre elles ; un seul sélecteur à segments
  (`Segments`, tailles `normal`, `serre`, `plein`) et un seul encart ambre (`Avis`). Toute commande a un survol, au
  pointeur fin seulement (`hoverOnlyWhenSupported`) ; ne jamais retirer l'anneau de focus d'un champ sans le remplacer.
- **Recharger sans vider** : changer un réglage propre à la vue (« Ventiler par », type d'appel) garde l'écran, le défilement
  et le focus. Ce réglage n'entre pas dans la `cle` de `useDonnees` ; la vue le relit dans les données reçues, pour ne jamais
  nommer une ventilation qui n'est pas encore arrivée. Un filtre de la barre, lui, repart de zéro.
- **Clavier** : une fenêtre est un `<dialog>` natif ouvert par `showModal()` et fermé dans `useLayoutEffect`. Quand
  l'élément actif disparaît (fiche ouverte, retour à la liste), la vue dit où va le focus. Une commande en cours est
  `aria-disabled`, pas `disabled`, pour ne pas perdre le focus.
- **Chiffres** : toute arithmétique est côté API. `lib/consommation.js` ne fait que des écarts, des
  regroupements « Autres » (cinq séries, puis « Autres ») et la mise en forme française (`lib/format.js` :
  « 1 204 », « 68,4 % », « 0,042 € », « 0,0004 € »).
- **Maquette de référence (US-318, Claude Design)** : projet « Pilotage - PWA administration » — coquille,
  vue Consommation, vue Seuils, 375 / 768 / 1280 px, clair et sombre. Écart voulu depuis : plus d'heure de lecture dans le bandeau. Navigation dans le bandeau dès 900 px
  (`nav:`), barre basse en dessous ; barre d'outils (période, filtres, « mis à jour à… », rafraîchir) sous le
  bandeau ; seuil de page `tab` (600 px) : 3 colonnes de chiffres et tableaux au lieu de cartes.
- **Jamais la couleur seule** : un écart défavorable porte une flèche et le mot « défavorable » ; une pastille
  d'alerte porte son nombre. Les séries sont des **alias** des teintes de l'application (`--serie-1..5` =
  bleu, vert, violet, sable, encre ; `--serie-autres` = gris), même ordre dans la légende, l'empilement et
  le tableau ; au-delà de cinq, « Autres ». **Seul jeton ajouté à l'identité : `--brand-soft-strong`** (la part
  servie par le cache), dans `src/index.css`.
- **Une couleur, un sens** (`lib/couleurs.js`) : les issues ont la couleur de leur sens (`--issue-*` : succès vert,
  quota ambre, erreur rouge, délai violet, voix refusée bleu) ; un modèle, un type d'appel ou un canal n'a jamais
  l'ambre ni le rouge, et sa teinte vient de son nom, pas de son rang. Dans `src/index.css`, seuls des alias (`var`)
  ou des mélanges de jetons (`color-mix`), jamais une valeur nouvelle.
- **Contraste** : tout texte à 4,5:1 au moins, clair et sombre. `txt3`, `text-red` et `text-amber` ne servent pas à du
  texte : `text-txt2`, `text-[var(--texte-rouge)]`, `text-[var(--texte-ambre)]`. Sur un aplat, `text-bg` (rouge) ou
  `text-surface` (vert), jamais `text-white`. Pas d'opacité sur un texte.
- **Responsive** : breakpoints Tailwind (`nav:`, 900 px) pour la page seulement ; seuil `tab:` (600 px) ; container queries
  (`@container`, `@lg:`) pour tout composant. Utilisable à 360 px, sans défilement horizontal. Le bandeau n'a que les
  noms des vues de 900 à 1099 px, icônes et noms complets dès 1100 px. Téléphone tenu en largeur (480 px de haut au
  plus) : bandeau et barre basse compacts. `marge-sure` écarte le contenu de l'encoche.
- **Au doigt** (`pointer: coarse`, `src/index.css`) : tout `button`, `select`, `input` fait 44 px, par une règle
  unique ; ne rien ajouter dans les composants. Un lien dans une phrase ou un interrupteur porte `cible-etendue` : sa
  zone sensible grandit, pas son dessin. À la souris, 24 px au moins.
- Tout `import.meta.env` vit dans `src/config.js` : les modules de `src/lib/` restent testables sous Node.
- Ajouter une vue : la déclarer dans `lib/navigation.js`, l'ajouter à `VUES_LIVREES` dans `App.jsx`. Les
  vues non livrées s'ouvrent sur `VueEnAttente`. Livrées : Consommation, Coût (US-313), Fiabilité (US-314),
  Dérives (US-315), Potagers et jardiniers (US-319), Seuils (US-316 : seule vue qui écrit — `client.modifier`, PATCH — et qui n'a ni période ni filtres, seulement l'heure de lecture et Rafraîchir). Une vue = `views/X.jsx` (chargement par `useDonnees` + `CadreVue`) + `lib/x.js` (mise en forme,
  testée) ; les composants de la maquette (`ChiffreCle`, `Graphique`, `TableauDonnees`, `CarteGraphique`,
  `GrilleChaleur`, `Segments`) ne prennent que des propriétés additionnelles, jamais de variante visuelle.
- **Une information, un seul endroit** : l'heure de lecture est dans la barre d'outils ; la ligne `RappelPerimetre` (prop
  `lecture` du gabarit) porte la mention indispensable, le périmètre et, repliées sous « Comment lire », les définitions
  et règles de calcul. Pas de sous-titre qui répète la période, le filtre ou les colonnes. Une période sans appel le dit
  une fois (graphique vide) et ne montre pas ses tableaux ; un tableau vide tient en une ligne. Une mention vraie de
  toutes les lignes se dit une fois au-dessus ; un échantillon faible est un astérisque sur l'effectif (`effectif`,
  `noteFaible`). Les potagers et jardiniers sans appel sont repliés sous le tableau.
- **Une notion, un mot** (`lib/vocabulaire.js`) : « médiane » (jamais P50), « Succès / Quota / Erreur / Délai dépassé / Voix
  refusée », « favorable / défavorable », « Serveur injoignable ». Types d'appel et modèles gardent leur identifiant, celui des
  journaux, et s'écrivent à chasse fixe comme les versions ; ils sont expliqués sous « Comment lire ». Un petit coût n'est jamais écrit comme nul (`euro`) ; une absence
  de mesure est « — » partout (`null` dans la série), pas 0 ; un tableau qui écarte les appels audio le dit (« Total hors audio »).
  Une panne dit ce qui a échoué et quoi faire.
- **Un seul gabarit d'analyse** (`GabaritAnalyse`) : périmètre et avertissements, chiffres clés, graphique, tableaux,
  détail. Une vue remplit des emplacements, elle ne choisit pas leur ordre. Toute carte passe par `Carte` (titre `h2`),
  les chiffres par `ChiffresCles`, les tableaux par `TableauDonnees`. `Paire` met deux cartes côte à côte : graphiques et
  tableaux de quatre colonnes au plus ; un tableau plus large prend toute la largeur.
- Dans un tableau, `texte: true` aligne la colonne à gauche (mots, dates) ; les nombres restent à droite. Un canal
  s'écrit toujours avec `libelleCanal` (`lib/canaux.js`).
- Un tableau passe en cartes sous un seuil de **container query** qui dépend de son nombre de colonnes
  (`TableauDonnees`) : 7 colonnes et plus ne tiennent pas à 768 px ; dès 900 px, tout tableau en pleine largeur est un tableau.

## Contrat avec l'API

`src/lib/fixtures/{consommation,cout,fiabilite,derives}_fixe.json` sont les réponses réelles des routes sur un jeu de données fixe.
`tests/test_us312_contrat_consommation.py` et `tests/test_us313_315_contrat_vues.py` vérifient que l'API les rend
à l'identique ; les `*.test.js` vérifient que l'écran en tire les mêmes chiffres. Après un changement voulu de
l'API : `REGENERER_FIXTURE_US312=1 pytest tests/test_us312_contrat_consommation.py` ou
`REGENERER_FIXTURE_US313_315=1 pytest tests/test_us313_315_contrat_vues.py`.

## Validation visuelle

Auto-contrôle à 375 / 768 / 1280 px avant de déclarer terminé (Chrome headless via CDP si l'extension
n'est pas connectée) ; la validation finale est du QA.
