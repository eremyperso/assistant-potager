import { test } from 'node:test'
import assert from 'node:assert/strict'
import { saisonsComparables, saisonAvant, courbeDesSaisons, tableauxDeComparaison, compterPresences, filtrerEtTrier, grouperParCulture } from './comparaisonSaisons.js'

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

test('[US-370 / Gherkin] les kilos seuls, sans pieds ni rendement ; bottes à part, absence dite', () => {
  const t = tableauxDeComparaison([tomate(15, 5), radis], [tomate(18.4, 6)], { annee: 2026, anneeAvant: 2025 })
  assert.deepEqual(t.kg.map((l) => l.culture), ['tomate'])
  assert.deepEqual(t.kg[0].avant, { kg: '18,4 kg', autres: [], mention: '', vide: false })
  assert.deepEqual(t.autres.map((l) => l.culture), ['radis'])
  assert.deepEqual(t.autres[0].courante, { kg: '', autres: ['40 bottes'], mention: '', vide: false })
  assert.equal(t.autres[0].avant, null)
  assert.deepEqual(t.autres[0].bilan, { id: '3-2', annee: 2026 })
})

test('[US-370] une culture pesée et comptée est dans les deux vues, chacune avec son unité', () => {
  const oignon = (kg, plants) => ({ cle: 'oignon|', culture: 'oignon', variete: null, kg, autres: plants ? [{ unite: 'plants', quantite: plants }] : [] })
  const t = tableauxDeComparaison([oignon(4.8, 50)], [oignon(0, 30)], { annee: 2026, anneeAvant: 2025 })
  assert.deepEqual([t.kg[0].courante.kg, t.kg[0].courante.autres], ['4,8 kg', []])
  assert.equal(t.kg[0].avant.mention, 'récolté, non pesé')
  assert.deepEqual([t.autres[0].courante.kg, t.autres[0].courante.autres], ['', ['50 pièces']])
  assert.deepEqual(t.autres[0].valeurs, { avant: 30, courante: 50 })
})

test('[US-370] un plant récolté compte pour une pièce ; sans récolte, aucune ligne', () => {
  const salade = { cle: 'salade|', culture: 'salade', variete: null, kg: 0, autres: [{ unite: 'plants', quantite: 10 }, { unite: 'pièces', quantite: 2 }] }
  const chou = { cle: 'chou|', culture: 'chou', variete: null, kg: 0, autres: [] }
  const t = tableauxDeComparaison([salade, chou], null, { annee: 2026, anneeAvant: null })
  assert.deepEqual(t.kg, [])
  assert.deepEqual(t.autres[0].courante.autres, ['12 pièces'])
  assert.equal(t.autres.length, 1)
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

test('[US-370] regroupement par culture : totaux, tri sur le total, absente en bas', () => {
  const v = (culture, variete, kg, autres = []) => ({ cle: `${culture}|${variete}`, culture, variete, kg, autres, pieds: 2, kg_par_pied: kg / 2 })
  const { kg } = tableauxDeComparaison(
    [v('tomate', 'cerise', 2), v('tomate', 'ananas', 4.5, [{ unite: 'pièces', quantite: 3 }]), v('oignon', 'blanc', 6)],
    [v('tomate', 'cerise', 1), v('fève', 'longue', 3)], { annee: 2026, anneeAvant: 2025 })
  const groupes = grouperParCulture(filtrerEtTrier(kg))
  // L'oignon (6 kg) passe devant chaque tomate seule, pas devant leur total.
  assert.deepEqual(groupes.map((g) => g.culture), ['tomate', 'oignon', 'fève'])
  assert.deepEqual(groupes[0].lignes.map((l) => l.variete), ['ananas', 'cerise'])
  assert.deepEqual(groupes[0].courante, { kg: '6,5 kg', autres: [], mention: '', vide: false })
  assert.equal(groupes[0].avant.kg, '1 kg')
  assert.equal(groupes[1].avant, null)
  assert.equal(groupes[2].courante, null)
  const parNom = grouperParCulture(kg, { colonne: 'nom', sens: 'asc' })
  assert.deepEqual(parNom.map((g) => g.culture), ['fève', 'oignon', 'tomate'])
})
