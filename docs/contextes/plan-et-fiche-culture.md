# plan-et-fiche-culture

maj : 24/12/2026 (dernier travail : 13/12) · branche : design/impeccable à l'époque · US : aucune

## Objectif
Plan mobile et ordinateur, fiche culture : lisibles d'un coup d'œil, ma parcelle d'abord.

## État
- Fait : plan mobile replié derrière « Plan », « à faire » en cadre et pastille, Plan ordinateur en deux colonnes,
  fiche culture refaite d'après la maquette « Fiche culture - epuree ».
- Non vérifié (avis porteur attendu) : sombre, 768 et ordinateur de la fiche ; animation du plan (rejouer à chaque
  « Noter » ?) ; « en_recolte » affiché brut (données factices de l'aperçu ?) ; lisibilité du bouton de culture.

## Décisions (porteur)
- 11/12 — « ma parcelle d'abord » ; toucher un rang → fiche du rang avec « Noter » bien visible.
- 11/12 — vocabulaire « à faire », pas « dû » ; voix et Gaston au centre, fiches à la demande.
- 12/12 — cadre « Aujourd'hui au potager » retiré du Plan ordinateur.

## À décider (porteur)
- Sans ce cadre, le Plan ne liste plus lots prêts ni cultures sans parcelle : voulu ? Sinon supprimer
  `AujourdhuiPotager.jsx` et le code du glisser.

## Restes
- Plan agrandi (échelle, noms coupés), aide appui long, cibles « ◉ » et « × » sous 44 px.
- La fiche du rang (US-322) offre-t-elle « Noter » ?
- Relire les fiches `doc_app` du Plan et de la culture (US-099) ; recette sur le vrai Plan ; contraste `txt3`.
- En-tête de fiche agrandi (30 px contre 21 dans `DESIGN.md`) ; aligner `FicheCatalogue` ?
- `DESIGN.md`, `PRODUCT.md`, ordre des écrans (`docs/PROTOCOLE_IMPECCABLE.md`) à relire.

## Prochaine étape
Recette à l'écran par le porteur.

## À lire pour reprendre
- `docs/domaines/plan-et-rangs.md` · `frontend/CLAUDE.md`
- Détail d'origine : [archive](../CARNET_HISTORIQUE.md#migration-contextes-2412), « Pense-bêtes »
