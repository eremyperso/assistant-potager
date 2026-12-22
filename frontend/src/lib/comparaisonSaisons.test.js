import { test } from 'node:test'
import assert from 'node:assert/strict'
import { saisonsComparables, saisonAvant, courbeDesSaisons, tableauxDeComparaison, compterPresences, filtrerEtTrier } from './comparaisonSaisons.js'

const S = [{ saison: 2026, kg_recoltes: 15, nb_cultures: 2 }, { saison: 2025, kg_recoltes: 20, nb_cultures: 1 }, { saison: 2023, kg_recoltes: 0, nb_cultures: 0 }]
const tomate = (kg, pieds) => ({ cle: 'tomate|', culture: 'tomate', variete: null, kg, autres: [], pieds, kg_par_pied: pieds ? kg / pieds : null, culture_id: '1-2' })
const radis = { cle: 'radis|', culture: 'radis', variete: null, kg: 0, autres: [{ unite: 'bottes', quantite: 40 }], pieds: null, kg_par_pied: null, culture_id: '3-2' }

test('[US-370 / CA2] les années notées, rangées, et la précédente', () => {
  const s = saisonsComparables(S)
  assert.deepEqual(s.map((x) => x.saison), [2025, 2026])
  assert.equal(saisonAvant(s, 2026), 2025)
  assert.equal(saisonAvant(s, 2025), null)
})

test('[US-370 / CA2] la courbe est proportionnelle au maximum et dit l’écart', () => {
  const c = courbeDesSaisons(saisonsComparables(S), 2026)
  assert.deepEqual(c.points.map((p) => p.part), [1, 0.75])
  assert.equal(c.ecart, -25)
  assert.equal(c.anneeAvant, 2025)
  assert.equal(courbeDesSaisons(saisonsComparables(S), 2025).ecart, null)
})

test('[US-370 / Gherkin] kg par pied des deux années, bottes à part, absence dite', () => {
  const t = tableauxDeComparaison([tomate(15, 5), radis], [tomate(18.4, 6)], { annee: 2026, anneeAvant: 2025 })
  assert.equal(t.kg[0].avant.detail, '3,1 kg/pied · 6 pieds')
  assert.equal(t.kg[0].courante.detail, '3 kg/pied · 5 pieds')
  assert.deepEqual(t.autres[0].courante.autres, ['40 bottes'])
  assert.equal(t.autres[0].courante.kg, '')
  assert.equal(t.autres[0].avant, null)
  assert.deepEqual(t.autres[0].bilan, { id: '3-2', annee: 2026 })
})

test('[US-370 / CA3] rendement connu une seule des deux années : pas donné', () => {
  const t = tableauxDeComparaison([tomate(15, 5)], [tomate(18.4, null)], { annee: 2026, anneeAvant: 2025 })
  assert.equal(t.kg[0].courante.detail, '')
})

test('[US-370] filtre par présence et texte, tri par colonne, absentes en bas', () => {
  const ligne = (culture, kg) => ({ cle: `${culture}|`, culture, variete: null, kg, autres: [] })
  const { kg } = tableauxDeComparaison([ligne('tomate', 5), ligne('oignon', 9)], [ligne('tomate', 8), ligne('fève', 2)], { annee: 2026, anneeAvant: 2025 })
  const noms = (o) => filtrerEtTrier(kg, o).map((l) => l.culture)
  assert.deepEqual(noms(), ['oignon', 'tomate', 'fève'])
  assert.deepEqual(noms({ colonne: 'avant', sens: 'asc' }), ['fève', 'tomate', 'oignon'])
  assert.deepEqual(noms({ colonne: 'nom', sens: 'asc' }), ['fève', 'oignon', 'tomate'])
  assert.deepEqual(noms({ filtre: 'absentes' }), ['fève'])
  assert.deepEqual(noms({ texte: 'FEVE' }), ['fève'])
  assert.deepEqual(compterPresences(kg), { toutes: 3, deux: 1, nouvelles: 1, absentes: 1 })
})
