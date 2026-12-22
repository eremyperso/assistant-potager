// [US-374] La revue de clôture, côté écran.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { etatInitialDeRevue, demandeDeCloture, libelleDuBouton, origineDeLaDate, revueSpontanee, datePlancher } from './cloture.js'
import { motDeSaison } from './saisonVue.js'
import { validerIntention } from './intentions.js'

const patisson = { id: '1-1', culture: 'pâtisson', date_proposee: '2026-06-10', motif: 'dernier_geste', en_terre_le: '2026-06-10', vegetative: false }
const salade = { id: '2-2', culture: 'salade', date_proposee: '2026-09-20', motif: 'derniere_recolte', derniere_recolte: '2026-09-20', vegetative: true }

test('[CA2, CA3] tout est coché aux dates proposées ; « récoltée » ne part que pour une végétative', () => {
  const etat = etatInitialDeRevue([patisson, salade])
  etat['1-1'].recoltee = true
  etat['2-2'].recoltee = true
  assert.deepEqual(demandeDeCloture([patisson, salade], etat), [
    { id: '1-1', date: '2026-06-10', recoltee: false },
    { id: '2-2', date: '2026-09-20', recoltee: true },
  ])
  etat['1-1'].coche = false
  assert.equal(demandeDeCloture([patisson, salade], etat).length, 1)
})

test('[CA2] la date modifiée se dit, et son plancher suit la dernière récolte', () => {
  assert.equal(origineDeLaDate(salade, '2026-09-20'), 'dernière récolte')
  assert.equal(origineDeLaDate(salade, '2026-10-01'), 'date choisie')
  assert.equal(datePlancher(salade), '2026-09-20')
  assert.equal(datePlancher(patisson), '2026-06-10')
  assert.equal(libelleDuBouton(2), 'Clore les 2')
})

test('[CA6] proposée une fois, saison en cours, à qui peut écrire', () => {
  const revue = { deja_proposee: false, cultures: [patisson] }
  assert.equal(revueSpontanee({ revue, peutEcrire: true, annee: 2026, anneeEnCours: 2026 }), true)
  assert.equal(revueSpontanee({ revue, peutEcrire: false, annee: 2026, anneeEnCours: 2026 }), false)
  assert.equal(revueSpontanee({ revue, peutEcrire: true, annee: 2025, anneeEnCours: 2026 }), false)
  assert.equal(revueSpontanee({ revue: { ...revue, deja_proposee: true }, peutEcrire: true, annee: 2026, anneeEnCours: 2026 }), false)
})

test('[CA1] le Mot de Gaston ouvre la revue ; les cultures écartées n’y comptent plus', () => {
  const mot = motDeSaison({ synthese: { par_statut: { a_clore: 3 }, a_proposer: 2 }, annee: 2026 })
  assert.match(mot.texte, /2 cultures/)
  assert.deepEqual(mot.actions[0].intention, { revue: 'oui', statut: 'a_clore', annee: 2026 })
  assert.equal(motDeSaison({ synthese: { par_statut: { a_clore: 1 }, a_proposer: 0 }, cultures: [], annee: 2026 }), null)
  assert.equal(validerIntention('saison', { revue: 'oui' }).revue, true)
})
