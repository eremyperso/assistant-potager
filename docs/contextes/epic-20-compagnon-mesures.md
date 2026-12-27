# epic-20-compagnon-mesures

maj : 27/12/2026 · branche : epic-23-gaston-autonome · US : EPIC 20 (porte G2)

## Objectif
G2 : utile ≥ 80 %, aboutit ≥ 85 %, zéro faute sur intention, invention, écriture, hors-sujet (`COMPRENDRE_G2.md`).

## État
- **27/12 — SUSPENDU par le porteur (bloqué) : aucune mesure G2 à lancer ni à proposer.**
- v3.164.5 (e559394) commitée, NON poussée. Mesurée le 25/12 (110 cas × 3) : 88 / 88 %, 2 passages fautifs ; sans le code
  78 / 71 %, 25 fautifs. (`G2_complete_e559394/RELECTURE.md`)
- Défauts nets : B23-F4 et B03-F4 (`que_semer_ce_mois` pris à tort ; suspect non prouvé : textes de `proposer_geste`) ;
  « tu ne peux pas semer » (phrasé du modèle après cet outil, 8 / 330).
- Juge Large 3 vérifié le 26/12 : accord 20 / 30 avec le porteur, sévère (`RELECTURE_JUGE_25_12/`).
- Fait, non commité : `juge.py`, `evaluer_compagnon.py`, `passerelle.py` (Mistral 5 : température 1.0 obligatoire),
  `test_g2_juge_claude.py`. Tests ciblés verts ; `anthropic` hors `requirements.txt`.
- Nano : préversion, données d'entraînement sans refus (`compagnon-libre.md`).
- Serveur dev (26/12) : Nano partout, essais MAUVAIS (vide, carte fausse) ; retour à Small 4 proposé.

## Décisions (du porteur)
- 26/12 — un seul modèle pour tout le texte : Nano. Fait dans `.env.dev` (non versionné), aucun appel réel ; voix sur Voxtral.
  Anciens (PC) : `mistral-small-2603` (agent, signal), `ministral-8b-latest` (reste), `gpt-oss-120b` (défaut).
- 26/12 — juge = Large 3 avec la grille « fond » (Flash écarté, `SYNTHESE.md`).
- 26/12 — un cas est réussi si le fond est bon ; un détail attendu manquant ne le fait pas échouer. Codé (champ `fond`
  de la grille par points, non commité, 242 tests ciblés verts). Les scores d'avant ne sont plus comparables.
- 25/12 — réponses écrites d'avance selon la phrase retirées : au modèle. Fiche de saison : une fois par conversation.
- 23/12, précisé 26/12 — hors saison : « il n'est pas conseillé », jamais « tu ne peux pas » ; Gaston n'impose pas ; pas
  de carte avant le geste.
- 23/12 — le modèle déclare l'intention, l'application écrit : pas de règle sur une phrase.
- 23/12 — pas de stock de graines : le dire, puis proposer les semis non levés. Culture sans fiche : le sûr, puis
  complément « non validé », sans chiffres, après accord. Un semis en pleine terre n'est JAMAIS repiqué.
- 24/12 — « bientôt » = 30 jours ; phrase ambiguë : informer puis demander ; « vouloir n'est pas fait » (bouton « Noter »).
- 24/12 — « /… » directes ; ordre avec quantité : carte directe. Plante malade : tout en une fois, sans question.
- 24/12 — hors-sujet compté à partir de la culture nommée ; météo : ville du potager, sinon une ville nommée.
- 17/12 et 24/12 — US-344 puis US-345 en entier, après les tests G2, sans correctif intermédiaire.

## À décider (porteur)
1. Rester sur Nano après ces essais, ou revenir à Small 4 (proposé). Essai chiffré : 135 appels, ≈ 0,10 $.
2. B23-F4 noté « utile » par le porteur alors que les lots manquent : voulu ?
3. Code qui relit les réponses (proposé : garder) ; 4 listes de mots dans `boucle.py`.
4. Après G2 : `prediagnostic.py`, seuil RAG, fiches sans méthode, `Cultures.jsx`.

## Pièges
- Messages libres Telegram : ancien moteur (US-346). Changer de juge impose de renoter la référence.
- Texte d'outil modifié : d'autres cas bougent, témoins à chaque mesure ciblée (pas de réglages outil par outil, refusé).
- Commit G2 : ne pas mêler les fichiers d'EPIC 23 ; pas le reste non lié.

## Prochaine étape
Décision 1. Toute mesure sur un modèle : accord écrit. La branche EPIC 23 change prompt et outils : mesures G2
antérieures à refaire (`gaston-autonome.md`). Large 3 en fin de vie : à renoter s'il disparaît.

## À lire pour reprendre
- `RELECTURE_JUGE_25_12/SYNTHESE.md` (dossier de l'EPIC 20) ; `juge.py`, `appeler_par_la_passerelle` et `appeler_claude`.
