// [US-374] La revue de clôture, côté écran.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { etatInitialDeRevue, demandeDeCloture, libelleDuBouton, effetEnTexte, sourceDeLaDate, motifDeFin, revueSpontanee, datePlancher } from './cloture.js'
import { motDeSaison } from './saisonVue.js'
import { validerIntention } from './intentions.js'

const patisson = { id: '1-1', culture: 'pâtisson', date_proposee: '2026-06-10', motif: 'dernier_geste', en_terre_le: '2026-06-10', vegetative: false }
const salade = { id: '2-2', culture: 'salade', date_proposee: '2026-09-20', motif: 'derniere_recolte', derniere_recolte: '2026-09-20', vegetative: true }

test('[CA2, CA3] tout est coché aux dates proposées ; une culture écartée ou décochée ne part pas', () => {
  const etat = etatInitialDeRevue([patisson, salade])
  assert.deepEqual(demandeDeCloture([patisson, salade], etat), [
    { id: '1-1', date: '2026-06-10' },
    { id: '2-2', date: '2026-09-20' },
  ])
  etat['1-1'].coche = false
  assert.equal(demandeDeCloture([patisson, salade], etat).length, 1)
  etat['2-2'].coche = false
  assert.equal(demandeDeCloture([patisson, salade], etat).length, 0)
})

test('[CA2, CA4] chaque ligne dit d’où vient la date et ce qui sera écrit, avec sa raison', () => {
  assert.match(sourceDeLaDate({ ...patisson, dernier_geste_libelle: 'plantation' }), /^dernier geste : plantation le 10/)
  assert.match(sourceDeLaDate(salade), /^dernière récolte le 20/)
  assert.deepEqual(motifDeFin(patisson), { mot: 'Fin de culture', raison: 'aucune récolte notée' })
  assert.equal(motifDeFin({ ...salade, recoltee: true }).mot, 'Récoltée en entier')
  assert.match(motifDeFin({ ...salade, nb_recoltes: 3 }).raison, /récoltes multiples/)
})

test('[CA2, CA3] le plancher suit la dernière récolte ; le bouton et la phrase annoncent l’effet', () => {
  assert.equal(datePlancher(salade), '2026-09-20')
  assert.equal(datePlancher(patisson), '2026-06-10')
  assert.equal(libelleDuBouton(2), 'Clore les 2 cultures')
  assert.equal(libelleDuBouton(0), 'Rien à clore')
  assert.match(effetEnTexte(3), /^3 cultures passeront/)
})

test('[CA6] proposée une fois, saison en cours, à qui peut écrire', () => {
  const revue = { deja_proposee: false, cultures: [patisson] }
  assert.equal(revueSpontanee({ revue, peutEcrire: true, annee: 2026, anneeEnCours: 2026 }), true)
  assert.equal(revueSpontanee({ revue, peutEcrire: false, annee: 2026, anneeEnCours: 2026 }), false)
  assert.equal(revueSpontanee({ revue, peutEcrire: true, annee: 2025, anneeEnCours: 2026 }), false)
  assert.equal(revueSpontanee({ revue: { ...revue, deja_proposee: true }, peutEcrire: true, annee: 2026, anneeEnCours: 2026 }), false)
})

test('[CA1] le Mot de Gaston ouvre la revue tant qu’il reste des cultures à clore', () => {
  const mot = motDeSaison({ synthese: { par_statut: { a_clore: 2 } }, annee: 2026 })
  assert.match(mot.texte, /2 cultures/)
  assert.deepEqual(mot.actions[0].intention, { revue: 'oui', statut: 'a_clore', annee: 2026 })
  assert.equal(motDeSaison({ synthese: { par_statut: { a_clore: 0 } }, cultures: [], annee: 2026 }), null)
  assert.equal(validerIntention('saison', { revue: 'oui' }).revue, true)
})

test('[US-378 / CA10, CA11, CA13] la note part avec sa ligne cochée seulement ; « Tout décocher »', async () => {
  const { demandeDeCloture, debutDeNote, toutCocher, toutEstCoche } = await import('./cloture.js')
  const cultures = [{ id: 'a' }, { id: 'b' }]
  const etat = { a: { coche: true, date: '2026-10-01', note: '  à refaire ' }, b: { coche: false, date: '2026-10-02', note: 'x' } }
  assert.deepEqual(demandeDeCloture(cultures, etat), [{ id: 'a', date: '2026-10-01', note: 'à refaire' }])
  assert.equal(debutDeNote({ recoltee: true }), 'Récoltée en entier : ')
  assert.equal(debutDeNote({ recoltee: false }), '')
  assert.equal(toutEstCoche(cultures, etat), false)
  assert.equal(toutEstCoche(cultures, toutCocher(etat, true)), true)
  assert.equal(toutCocher(etat, false).a.note, '  à refaire ')
})
