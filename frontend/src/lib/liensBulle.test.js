import { test } from 'node:test'
import assert from 'node:assert/strict'
import { placerLiens } from './liensBulle.js'
import { filDepuisHistorique } from './compagnon.js'

const texte = 'Bilan\n\n🌱 2 cultures\n1 en cours\n\n📝 À compléter\nFin à noter\n\n🔎 À regarder\nradis : rien\nradis : encore'
const lien = (url, sous, extra = {}) => ({ url, libelle: url, sous, ...extra })

test('[US-378 / CA1] un lien suit le bloc de sa ligne, pas la ligne', () => {
  const { morceaux, restes } = placerLiens(texte, [lien('saison', '🌱 2 cultures'), lien('revue', '📝 À compléter')])
  assert.deepEqual(morceaux.map((m) => m.type), ['texte', 'lien', 'texte', 'lien', 'texte'])
  assert.ok(morceaux[0].texte.endsWith('1 en cours'))
  assert.ok(morceaux[2].texte.endsWith('Fin à noter'))
  assert.equal(restes.length, 0)
})

test('[US-378 / CA2] chaque ligne de « À regarder » devient un lien', () => {
  const { morceaux } = placerLiens(texte, [
    lien('a', 'radis : rien', { ligne: true }), lien('b', 'radis : encore', { ligne: true }),
  ])
  assert.deepEqual(morceaux.filter((m) => m.type === 'ligne').map((m) => [m.texte, m.lien.url]),
    [['radis : rien', 'a'], ['radis : encore', 'b']])
})

test('[US-378 / CA3, CA4] sans repère le lien reste en bas ; une ligne absente n’affiche rien', () => {
  const { morceaux, restes } = placerLiens('Bonjour', [{ url: 'x', libelle: 'x' }, lien('y', 'absente', { ligne: true })])
  assert.deepEqual(restes.map((l) => l.url), ['x'])
  assert.deepEqual(morceaux, [{ type: 'texte', texte: 'Bonjour' }])
})

test('[US-378 / CA4] les liens de l’historique reviennent dans le fil', () => {
  const liens = [lien('u', 'r')]
  const fil = filDepuisHistorique({ echanges: [{ jardinier: 'q', compagnon: 'r', liens }, { jardinier: 'q', compagnon: 'r' }] })
  assert.deepEqual(fil[1].liens, liens)
  assert.equal('liens' in fil[3], false)
})
