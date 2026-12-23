**ID :** US-369
**Titre :** Afficher la carte bilan d'une culture et son carnet complet
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux, pour une culture de la saison, une carte qui raconte son parcours, ce qu'elle a donné et ce qui manque à son histoire
Afin de juger ce qui a marché et de m'en souvenir la saison prochaine

**Contexte fonctionnel :**
Lot 2 de l'ÉPIC 22, niveaux 2 et 3 des trois niveaux de lecture. Audit § 5.6 (« La carte bilan d'une culture »). La carte vit dans le panneau partagé (feuille sur mobile, panneau droit sur ordinateur) et s'ouvre depuis plusieurs écrans (US-368, US-371) : container queries obligatoires.
Le niveau 3 réutilise `CarnetCulture` (US-355), sans filtre de parcelle erroné (US-365).

**Critères d'acceptance :**
- [ ] CA1 : En-tête : culture, variété, parcelle, lien vers le lot (« Lot n° 11 › ») quand il y en a un, statut
- [ ] CA2 : Frise des étapes datées (semé, planté, 1re récolte, terminé), lue dans les étapes validées (US-320), sans règle nouvelle
- [ ] CA3 : Entonnoir de pépinière quand la culture vient d'un lot : « 18 graines → 16 godets → 7 plantés (4 ici, 3 parcelle 17) → 9 perdus en pépinière » ; absent pour un semis direct ou un plant acheté
- [ ] CA4 : Récolte : kg, pièces et bottes à part, nombre de récoltes, rendement par pied, par m² ou par mètre de rang quand le dénominateur est connu, durée de la plantation (ou du semis) à la 1re récolte et à la fin
- [ ] CA5 : Les données manquantes et les rattachements devinés sont dits en clair (« récolte rattachée par la parcelle », « fin non notée ») ; les signaux d'US-373 s'affichent dans un encart dédié quand ils existent
- [ ] CA6 : « Carnet (n gestes) › » ouvre le carnet complet de cette culture de saison ; chaque geste ouvre le Journal sur son jour ; la parcelle s'ouvre au Plan à la date de la culture (règle des temps)
- [ ] CA7 : Cas de rendu couverts : végétatif récolté d'un coup, reproducteur à récoltes multiples, semis direct en pleine terre, plant acheté, culture en cours, culture à clore
- [ ] CA type : Le rendu correspond visuellement à la **maquette Claude Design de l'ÉPIC 22** (carte bilan et carnet) à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : consultation (PWA)
- Migration BDD requise : non
- Dépendances : US-367 ; **maquette Claude Design de la carte bilan validée** ; US-355 (panneau partagé, carnet), US-365
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — un composant de lecture réutilisé dans plusieurs contextes, d'après maquette ; ni Opus ni Fable ne sont requis

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Given le pâtisson de la planche centrale, terminé, issu du lot n° 11
When le jardinier ouvre sa carte bilan
Then il voit "Semé 1 avr — Planté 6 juin — 1re récolte 14 août — Terminé 13 déc"
And "18 graines → 16 godets → 7 plantés (4 ici, 3 parcelle 17) → 9 perdus en pépinière"
And "2 kg · 1 récolte · 0,5 kg par pied"
When il touche "Carnet (9 gestes)"
Then le carnet liste la récolte de 2 kg et la note "un vrai régal farci"
```

**Labels GitHub :** `us`, `frontend`, `pwa`, `saison`, `fiche`, `bilan-saison`
