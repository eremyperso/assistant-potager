// [US-365] La fiche d'une culture terminée : ce que le Journal ouvre et ce que la fiche dit.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { finDeFiche, resoudreSelection, emplacementDeFiche } from './ficheCommune.js'
import { joursDuJournal } from './journalSocle.js'

const source = (chemin) => readFileSync(new URL(chemin, import.meta.url), 'utf8')
const geste = (extra) => ({ id: 1, date: '2026-08-14', type_action: 'recolte', culture: 'pâtisson', quantite: 2, unite: 'kg', ...extra })
const selection = (e) => joursDuJournal([e], new Date(2026, 11, 17))[0].gestes[0].selection

test('[CA2] un geste du Journal ouvre sa culture de saison', () => {
  assert.deepEqual(
    selection(geste({ parcelle: 'planche centrale', serie_id: 12, serie_parcelle_id: 3 })),
    { culture: 'pâtisson', variete: null, serieId: 12, parcelleId: 3 },
  )
})

test('[CA2] sans culture de saison, le geste garde sa culture et sa parcelle', () => {
  assert.deepEqual(
    selection(geste({ parcelle: 'planche centrale', serie_id: null })),
    { culture: 'pâtisson', variete: null, parcelle: 'planche centrale' },
  )
})

test('[CA2] jamais « la même culture ailleurs »', () => {
  const plan = { parcelles: [{ id: 17, nom: 'Parcelle 17', cultures: [{ culture: 'pâtisson' }] }] }
  assert.equal(resoudreSelection(plan, { culture: 'pâtisson', parcelle: 'Planche centrale' }), null)
  assert.equal(resoudreSelection(plan, { culture: 'pâtisson', parcelle: 'Parcelle 17' }).parcelleId, 17)
})

test('[CA3] « Terminée le 13 décembre », avec la parcelle où elle était', () => {
  const s = { en_place: false, terminee_le: '2026-12-13', parcelle: 'Planche centrale', etapes: { a_liberer: false } }
  assert.deepEqual(finDeFiche(s), { texte: 'Terminée le 13 décembre', parcelle: 'Planche centrale', aLiberer: false })
})

test('[CA3] soldée sans fin de culture : le rang reste à libérer', () => {
  assert.equal(finDeFiche({ en_place: false, terminee_le: '2026-11-20', etapes: { a_liberer: true } }).aLiberer, true)
})

test('[CA5, CA6] ni « Terminée » sans place, ni « Terminée » en place à la date lue', () => {
  assert.equal(finDeFiche(null), null)
  assert.equal(finDeFiche({ parcelle: 'Planche centrale' }), null)
  assert.equal(finDeFiche({ en_place: true, terminee_le: null }), null)
  assert.equal(emplacementDeFiche(null, { culture: 'basilic' }).texte, 'Pas encore placé')
})

test('[CA2, CA4] la fiche lit la série et son carnet, le Journal demande les séries', () => {
  const f = source('../components/FicheCommune.jsx')
  assert.match(f, /serieId: selection\.serieId/)
  assert.match(f, /setEvenements\(s\.carnet/)
  assert.match(source('../views/Journal.jsx'), /series: true/)
  assert.match(source('./api.js'), /serie_id: serieId/)
})
