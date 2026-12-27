# gaston-autonome

maj : 27/12/2026 · branche : epic-23-gaston-autonome · US : 344, 345, 380 → 391

## Objectif
Gaston (PWA) traite tous les gestes, créations et corrections sans renvoyer vers Telegram ; MCP étendu (demande du porteur, 26/12).

## État
- US-380 → 391 rédigées le 27/12 (63 points), non commitées ; dans Jira (PIA-367 → 378, sans épic parent ; 344/345 = PIA-327/328, épic PIA-335), vérifié le 27/12. Parité Telegram / Gaston : US-380 (à revérifier dans le code).
- US-344 codée. QA du 27/12 : NO-GO (4 défauts), corrigés le même jour ; `tests/test_us344_qa.py` 49/49. PAS de second verdict
  QA ; suite complète non relancée depuis la correction.
- US-344, limite connue (Telegram a la même) : « oui, mais hier », autre culture ou nombre en lettres, si le modèle comprend « oui »,
  écrit l'ancienne valeur. Relance du modèle quand il répond sans outil : un appel de plus par carte, à valider.
- CA6 (vrai modèle) non mesuré ; mesures G2 SUSPENDUES par le porteur le 27/12 (bloqué) : n'en proposer aucune.
- Scénario de saison (135 étapes, à jouer sur Telegram puis Gaston, deux potagers) écrit le 27/12 ; le porteur le gère de son côté, ne pas le relancer :
  `docs/TESTS SAISON 2026/SCENARIO_SAISON_2026_TELEGRAM_GASTON.md`. Joué : Telegram 1 à 9 (1, 2, 6 prises pour une modification) ;
  concurrent Pousse+ en entier (tout compris, mais notes libres sans lot ni stock).
- Oubli du cadrage trouvé le 27/12 : les boutons de geste des écrans (`BoutonGeste.jsx`, `POST /gestes/intentions`) déposent
  dans une file que seul Telegram confirme. US-391 rédigée le 27/12.

- Vus le 26/12 sur le serveur dev (Nano, réponses écrites coupées), hors des US ou à y rattacher :
  · déplacer un lot (US-383, CA6) : aucun moyen aujourd'hui ; bouton « Ranger dans… » absent avec une seule pépinière
    (« Déplacer » en exige deux ; la carte du Parcours ne garde que deux boutons), fiche `doc_app` à corriger ;
  · Telegram : « passé le lot3 dans ma serre » mène à `/deplacer`, où « Annuler » est lu comme un nom de culture ;
  · fenêtre Gaston : gras et liens Markdown affichés bruts.

## Décisions (du porteur)
- 27/12 — CA3 d'US-344 réécrit : validation dans le canal de la demande, pas de copie Telegram → PWA.
- 27/12 — Telegram est la référence : toute opération faite depuis Telegram se fait de la même manière avec Gaston.
  Donc « déplacer une culture » = `/deplacer` (rattachement, pas de transplantation datée) ; correction sans limite d'âge.
- 27/12 — US-344 puis US-345 développées sans attendre la fin de G2 (remplace la décision du 17/12), sur cette branche ;
  ARRÊT après US-345 pour essai à l'écran par le porteur, avant toute suite.
- 27/12 — DÉFINITIF : plus aucun passage par Telegram pour une action ou un geste demandé dans la PWA (R9 d'US-380, US-391).
- 27/12 — ATTENDRE SON GO avant toute suite d'implémentation (US-345 comprise).

- 27/12 — US-344 et US-345 rattachées à l'épic 23 (fiches à jour ; tickets Jira non modifiés).

## Essais US-344 du 27/12 (local, Small 4) : non concluants
- Rien d'écrit sans accord. KO : 4 réponses vides (cause inconnue, voir journal API) ; « la planche culture » : parcelle retirée
  comme « non dite » (`boucle.py`, ancrage), question jamais reposée.

## Proposé, sans réponse
- Ordre 345 → 381 → 382, 383 → 391, avec l'arrêt pour essai après 391 plutôt qu'après 345.

## Hypothèses à valider (porteur)
- Assistants externes : suppression au bouton dans la PWA · suppression d'un geste
  qui a des suites refusée (plus strict que Telegram).

## Pièges
- Modifications antérieures non commitées (G2, juge, carnet, liens) : empreinte des fichiers
  suivis dans `refs/sauvegarde/avant-epic-23`. Ne pas les mêler aux commits de l'épic.
- Commit seulement sur accord ; mesures sur le vrai modèle payantes, sur accord écrit.

## Ordre proposé
344 → 345 → 380 → 381 → 382, 383 → 391 → ARRÊT → 384 → 385, 386, 387, 388 → 389 (MCP) → 390 (recette).

## Prochaine étape
**27/12, porteur : on ne corrige RIEN, il constate. Jugement : moteur « totalement corrompu » (trop de gardes, relances et
réécritures, plus rien de naturel). Attendre sa décision d'orientation (voir aussi `compagnon-libre`).**
Porteur : essais à l'écran d'US-344 (liste du 27/12, en local, Small 4 : Nano retiré de `.env.dev`, essais : Gaston déforme « aucune trace », répond vide ; « le mois dernier » en note ; « planche de 5m sur 5m » KO sur Telegram aussi en Small 4 : `validation.py` refuse 25 m² « non dit » ; aussi : « ajoute une planche » → plantation sans culture, nom « Planche A de », renommage inversé ; corrections à décider ; à revoir : la question « comment t'appeler ? » s'intercale). Attendre le GO ; ensuite second
contrôle QA d'US-344, puis l'ordre ci-dessus.

## À lire pour reprendre
- `docs/EPIC 20…/ECARTS_GESTES_TELEGRAM_PWA.md` · `docs/EPIC 16…/ETUDE_MCP_POTAGER.md` (limites L5, L7)
