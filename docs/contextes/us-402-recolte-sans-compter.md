# us-402-recolte-sans-compter

maj : 30/12/2026 · branche : epic-23-gaston-autonome · US : 402 (PIA-383, « Revue en cours » selon l'agent)

## Objectif
Récolter en kilos, en bottes ou en pieds sans compter : un reste en pieds n'est donné que s'il est sûr, sinon « en récolte ».

## État
- Développée et documentée (v3.165.0), commitée le 30/12 (non poussée), aucune migration. Règle : `docs/domaines/plan-et-rangs.md`, § « Reste en pieds ».
- Corrigé le 30/12 après la livraison :
  - Journal : poids + pieds sur une ligne, une seule suppression (le CSV en garde deux).
  - Récolte sans variété : le bot remplissait la seule variété **nommée** en place (règle de juin) et écartait les cultures
    sans variété. Règle et menu retirés, le rattachement US-364 décide seul.
  - « bottes » et « pièces » ajoutés aux unités de la consigne du modèle (rendait « poquets ») : **non essayé avec le vrai modèle**.
- Tests ciblés verts. Suite complète non relancée depuis le retrait de la règle ; échecs restants connus avant l'US.

## Décisions du porteur
- (recette, 30/12) Nombre **et** poids dits ensemble : le nombre (pieds, bottes) l’emporte, le poids n’est pas gardé. Appliqué aux seules cultures dont la récolte arrache le pied (limite posée par Claude, annoncée).
- (recette, 30/12) Récolte comptée qui vide le stock : le bot annonce « culture terminée » (fin automatique, sans demander).
- Une culture avec variété et la même sans variété sont toutes deux proposées : on raisonne sur la culture.
- Pas de calcul de rendement pour le moment. Commit seulement à sa demande.
- Recette faite ensemble : un essai à la fois, message **toujours** dans un bloc à copier, c'est Claude qui remplit la liste.

## Choix faits pendant le développement (à confirmer)
- Le bouton date la fin à la dernière récolte de la culture, pas à celle touchée.
- Pas de bouton si deux semis de la même culture se suivent sur la même parcelle.
- Semis sans lieu : on demande où, pas combien.
- « C'est fini » deux fois : « déjà terminée depuis… ».

## Limites et défauts vus
- Perte sur un semis en graines jamais récolté : encore plafonnée (`evenements._reste_inconnu`), contre CA9.
- « crée la parcelle essai de 10 m2 » a créé une parcelle nommée « essai de » (compréhension, hors US).
- INC-031 entier ; INC-029 en partie réglé (menu de variété des récoltes retiré), à revérifier.

## Recette (`docs/RECETTE_US402_TELEGRAM.md`, potager 33 de dev)
- Recette close par le porteur (30/12) : essais 1 à 10 et 15 à 17 ✅ ; 11 à 14 et 18 à 25 **non faits** ; Journal de la PWA non vu.
- « Planche racines » a une fin de culture (30/12) : pour revoir la question de parcelle, le porteur doit d'abord envoyer
  `semé des carottes nantaises sur la planche racines` (demandé, pas encore fait).

## Prochaine étape
Réingérer le corpus d'aide ; pousser ou fusionner seulement sur demande du porteur.
