# Dialogues — promo 1 min 30 (v2, 29/11/2026, à valider)

Tutoiement. Trois voix (décision du porteur, 29/11 : « narrateur + échanges ») :

- **Narrateur** — voix off marketing, comme dans Clino : rythme soutenu, phrases-bénéfices. Porte le film.
- **Camille** (le jardinier) et **Gaston** (le compagnon) — quatre courtes répliques **dans l'app**, qui
  prouvent que ça marche vraiment.

≈ 230 mots pour 90 s : à resserrer après la mesure des voix si le débit est trop vif.
Les nombres sont écrits comme ils doivent être dits.

| # | Chapitre | Voix | Réplique | Texte à l'écran |
|---|---|---|---|---|
| 0 | Accroche | Narrateur | Des applis de potager, il y en a plein. Des cases, des menus, tout à remplir à la main. Les bons gestes, c'est l'inverse : un compagnon qui t'écoute. | « Les autres te demandent. » / « Lui, il t'**écoute**. » |
| 1 | Première connexion | Narrateur | Dès la première connexion, un guide en quatre étapes crée ton potager : son nom, ta première parcelle, tes cultures. | « Premier **potager** » |
| 2a | Parcelles et plan | Camille | Crée une planche de quatre mètres sur un mètre vingt. | — |
| 2b | | Gaston | C'est préparé. Tu confirmes ? | — |
| 2c | | Narrateur | Puis, sur ton ordinateur, tu poses chaque parcelle sur le plan de ton potager. | « Ton **plan** » |
| 3 | Semis, godets, plantation | Narrateur | Semis, godets, repiquage, mise en terre : ta pépinière se suit lot par lot, et ton compagnon te dit quoi faire, et quand. | « Du **godet** au potager » |
| 4 | Suivi et notes | Narrateur | Chaque culture avance d'étape en étape sur ton plan. Une observation ? Dis-la : elle est rangée, et retrouvée la saison suivante. | « Il se **souvient** » |
| 5a | Au potager | Narrateur | Au potager, les mains dans la terre ? Un message vocal suffit. | « Dicte, il **note** » |
| 5b | | Camille | Arrosé la planche trois, récolté un kilo de radis. | — |
| 5c | | Gaston | C'est noté ! | — |
| 6 | Le soir, le bilan | Narrateur | Le soir, fais le point avec lui : ce que tu as fait, ce que tu as récolté. Et s'il gèle jeudi, il te prévient avant. | « 4 kg » ; notification de gel |
| 7 | Rapports depuis ton assistant IA | Narrateur | Tu utilises un assistant IA ? Connecte-le à ton potager, et obtiens tes rapports en une question. | « Ton assistant IA, **connecté** » |
| 8 | De partout | Narrateur | Sur ton téléphone, ton ordinateur ou dans Telegram : ton potager te suit partout. | « **Partout** avec toi » |
| 9 | À plusieurs | Narrateur | Et à plusieurs, c'est encore mieux : chacun son rôle, un seul carnet pour toute la famille. | « Propriétaire · Éditeur · Lecteur » |
| 10 | Accroche finale | Narrateur | Les bons gestes. Désormais, tu ne jardines plus seul. Cultive autrement, et chaque saison un peu mieux. | logotype + « Désormais, tu ne jardines plus seul. » |

Mot en **gras** dans le texte à l'écran = mot-clé en pilule verte (style Clino).

## Pour la génération des voix (porteur)

- **Un fichier par ligne du tableau**, nommé par son numéro et sa voix : `00_narrateur.wav`,
  `02a_camille.wav`, `02b_gaston.wav`… (15 fichiers : 11 narrateur, 2 Camille, 2 Gaston).
- WAV, 48 kHz (24 kHz accepté), mono ; 0,2 à 0,3 s de silence au début et à la fin ; pas de musique.
- Dire le texte exactement comme écrit : il sert aussi aux sous-titres. Signaler tout mot changé.
- Ton :
  - **Narrateur** : voix off publicitaire, énergique et chaleureuse, sourire dans la voix, attaque nette
    des phrases ; le chapitre 10 plus posé, presque confidentiel sur « tu ne jardines plus seul ».
  - **Gaston** : la voix de l'app (Voxtral voice_592, comme au 60 s) si tu veux qu'on la reconnaisse.
  - **Camille** : naturel, comme on parle à son téléphone au jardin (5b dehors, un peu pressé).
- Les durées mesurées donneront le tempo du storyboard : la trame de `01_scenario/SCENARIO.md` se
  recalera dessus.
