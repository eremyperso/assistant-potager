**ID :** US-365
**Titre :** Ouvrir la fiche d'une culture terminée, y compris depuis le Journal
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux que la fiche d'une culture terminée s'ouvre sur cette culture, avec ses étapes et tout son carnet
Afin de retrouver ce qui s'est passé sans tomber sur la même culture encore en place ailleurs

**Contexte fonctionnel :**
Lot 0 de l'ÉPIC 22. Audit § 3.1 (point 5) et § 3.8 (premier point).
Aujourd'hui la fiche commune cherche la culture dans le plan, puis appelle `/plan/suivi`, qui répond 404 si elle n'est plus en place : la fiche affiche « Pas encore placé », ce qui est faux. Depuis le Journal, un geste du pâtisson terminé ouvre le pâtisson **en place sur la parcelle 17**, carnet filtré sur cette autre parcelle : ni la récolte de 2 kg ni la note n'y figurent.
Cette US s'appuie sur la reconstitution des séries existante (365 jours). US-366 l'étendra à toute l'histoire sans changer le contrat.

**Critères d'acceptance :**
- [ ] CA1 : `GET /plan/suivi?serie_id=` rend le suivi d'une culture de saison, en place ou non ; sans `serie_id`, le comportement actuel est inchangé
- [ ] CA2 : Un geste du Journal lié à une culture ouvre la fiche de **sa** culture de saison (par le lien écrit d'US-364, sinon par la série reconstituée), jamais « la même culture ailleurs »
- [ ] CA3 : La fiche d'une culture terminée affiche « Terminée le 13 décembre » à la place de « Pas encore placé », ses étapes validées (US-320) et la parcelle où elle était
- [ ] CA4 : Son carnet liste tous les gestes de cette culture de saison, sans filtre sur une autre parcelle
- [ ] CA5 : Une culture qui n'a jamais été placée garde « Pas encore placé »
- [ ] CA6 : Règle des temps : à une date passée où la culture était en place, la fiche s'affiche comme en cours
- [ ] CA7 : Corpus `doc_app` : `parcelles-et-plan.md` et `journal-et-corrections.md` relues, corrigées si elles décrivent l'ancien comportement ; test US-099 vert
- [ ] CA type : Le rendu reste celui de la fiche commune actuelle à 375px/768px/desktop ; seul l'état « Terminée » est ajouté

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : consultation (PWA)
- Migration BDD requise : non
- Dépendances : US-355 (fiche commune), US-320 (étapes) ; profite d'US-364 sans l'exiger
- Maquette : non requise ; l'état « Terminée » reprend les pièces de la fiche. Le lien « Voir le bilan » vient en US-371, d'après la maquette Claude Design
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — une route élargie et une résolution de sélection corrigée, sans règle nouvelle ; ni Opus ni Fable ne sont requis

**Estimation :** 3 points

**Scénario Gherkin :**
```gherkin
Given le pâtisson de la planche centrale est terminé le 13/12 et un autre pâtisson est en place sur la parcelle 17
When le jardinier touche, dans le Journal, la récolte de 2 kg du 14/08
Then la fiche du pâtisson de la planche centrale s'ouvre
And elle affiche "Terminée le 13 décembre"
And son carnet contient la récolte de 2 kg et la note "un vrai régal farci"
```

**Labels GitHub :** `us`, `frontend`, `pwa`, `fiche`, `journal`, `api`, `bilan-saison`
