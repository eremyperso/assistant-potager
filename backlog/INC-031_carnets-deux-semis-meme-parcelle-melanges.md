**ID :** INC-031
**Titre :** Fiche culture : deux semis de haricots sur la même parcelle mélangent leurs carnets et leurs récoltes
**Type :** Incident
**Priorité :** Majeur

**Signalé le :** 2026-12-29

**Captures :** C:/Users/eremy/AppData/Local/Temp/claude/05dd9c369b0923e8/70ea5dd7-c130-41fd-99db-9be819f37425/images/1.png, C:/Users/eremy/AppData/Local/Temp/claude/05dd9c369b0923e8/70ea5dd7-c130-41fd-99db-9be819f37425/images/2.png

**Reproduction (jeu de test réalisé) :**
PWA (base potager_dev), « Potager de recette » (n° 33), parcelle « planche haricot », étape 100 du passage 3 de la saison 2026.
1. Semis de haricot vert le 16/05/2026 (1 sachet).
2. Récolte de 1 kg le 22/06/2026.
3. Deuxième semis, sans variété : « 18/07/26 2eme semis de haricots, planche haricot, 1 sachet ».
4. Ouvrir la fiche culture de chacun des deux semis.

**Résultat obtenu :**
- Fiche « Haricot » (semis du 18 juillet, sans variété) : « 1,0 kg récoltés en 1 récolte, dernière le 22 juin », donc une récolte
  antérieure à son propre semis. « Carnet · 4 » contient les gestes des deux semis.
- Fiche « Haricot vert » (semis du 16 mai) : « Carnet · 4 » contient aussi un geste en juillet.

Capture 1 (fiche « Haricot ») : levée prévue le 23 juillet, étape Récolte non atteinte, mais 1,0 kg récolté affiché ;
carnet Juillet 1 geste, Juin 1 récolte 1,0 kg et 1 geste, Mai 1 geste.
Capture 2 (fiche « Haricot », variété « vert ») : semis 16 mai, récolte 22 juin, 1 kg ; carnet Juillet 1 geste,
Juin 1 récolte 1,0 kg et 1 geste, Mai 1 geste.

**Résultat attendu (ou : ce qui ne devrait pas se produire) :**
Chaque fiche ne montre que les gestes et les récoltes de son propre semis. La fiche du semis du 18 juillet n'affiche aucune
récolte ; celle du semis du 16 mai n'affiche pas le geste de juillet.

**Analyse grosse maille (premier niveau — pas un diagnostic) :**
- Zone(s) impactée(s) : Frontend (fiche culture) ; API/Backend à vérifier (`GET /historique`).
- Nature probable : régression logique. D'après son commentaire, le carnet est filtré sur la culture et, le cas échéant, sur la
  variété ; aucun filtre par semis n'y est mentionné.
- Fichiers probablement concernés : `frontend/src/lib/ficheCommune.js` (`carnetDeCulture`),
  `frontend/src/components/FicheCommune.jsx` (appel de l'historique), `app/api/main.py` (`/historique`).
- Non constaté, à vérifier : même mélange sur la carte bilan, qui affiche aussi un carnet.
- Corpus de connaissance concerné : à confirmer, selon la correction — `data/connaissance/doc_app/parcelles-et-plan.md` et
  `journal-et-corrections.md` à relire.

**Labels :** incident, frontend
