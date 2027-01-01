import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { carteSaison, piedDesTerminees, proposeLeBilan } from './accesBilan.js'
import { validerIntention, lireIntentionAdresse } from './intentions.js'

const source = (chemin) => readFileSync(new URL(chemin, import.meta.url), 'utf8')

test('[US-371 / CA1] la carte du Tableau de bord, absente sans geste dans l’année', () => {
  assert.deepEqual(carteSaison({ saison: 2026, kg_recoltes: 38, nb_cultures: 23, par_statut: { a_clore: 3 } }),
    { annee: 2026, kg: '38 kg', suite: 'récoltés · 23 cultures menées', aClore: '3 à clore' })
  assert.equal(carteSaison({ saison: 2026, kg_recoltes: 0, nb_cultures: 0 }), null)
  assert.equal(carteSaison({ saison: 2026, kg_recoltes: 1, nb_cultures: 1, par_statut: {} }).aClore, null)
})

test('[US-371 / CA2] le pied « cultures terminées cette saison »', () => {
  assert.equal(piedDesTerminees({ par_statut: { terminee: 13 } }).nombre, '13 cultures terminées')
  assert.equal(piedDesTerminees({ par_statut: { terminee: 0 } }), null)
})

test('[US-371 / CA3] « Voir le bilan » : terminée, à clore ou déjà récoltée', () => {
  assert.ok(proposeLeBilan({ statut: 'terminee', nb_recoltes: 0 }))
  assert.ok(proposeLeBilan({ statut: 'a_clore', nb_recoltes: 0 }))
  assert.ok(proposeLeBilan({ statut: 'en_cours', nb_recoltes: 2 }))
  assert.ok(!proposeLeBilan({ statut: 'en_cours', nb_recoltes: 0 }))
  assert.ok(!proposeLeBilan(null))
})

test('[US-371 / CA1, CA5, CA6] l’intention de la vue Saison, depuis un écran ou une adresse', () => {
  assert.deepEqual(validerIntention('saison', { statut: 'a_clore', parcelle: 'Nord', x: 1 }), { statut: 'a_clore', parcelle: 'Nord' })
  assert.equal(validerIntention('saison', { statut: 'n’importe' }), null)
  assert.deepEqual(lireIntentionAdresse({ pathname: '/', search: '?vue=saison&bilan=12-3&annee=2026&potager=4' }),
    { vue: 'saison', intention: { annee: 2026, bilan: '12-3' }, potager: 4 })
})

test('[US-371 / CA1-CA6] chaque écran porte son accès', () => {
  assert.match(source('../views/Dashboard.jsx'), /aller\('saison', \{ statut: 'a_clore' \}\)/)
  assert.match(source('../views/Cultures.jsx'), /aller\('saison', \{ statut: 'terminee' \}\)/)
  assert.match(source('../components/FicheCommune.jsx'), /Voir le bilan/)
  assert.match(source('../views/Journal.jsx'), /ouvrirBilan/)
  assert.match(source('../components/DetailParcelle.jsx'), /Cette saison sur cette parcelle/)
  assert.match(source('../components/CarteAEnregistrer.jsx'), /Voir le bilan/)
  assert.match(source('../views/Saison.jsx'), /Retirer le filtre/)
})
