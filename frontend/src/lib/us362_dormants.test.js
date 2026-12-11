// [US-362] Les lots dormants dans le Parcours : cartes, compte, filtre, repli, Mot de Gaston, Gaston.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import {
  dormantsAffiches, carteDormant, titreBandeau, definitionDormant, bandeauDeplie, lireRepli, ecrireRepli,
  phraseCloture, sujetMiseEnTerre, placementDuLot, contexteDuLot, bilanMiseEnTerre, parcellesProposees,
} from './dormants.js'
import { motDuParcours } from './pepiniereSocle.js'
import { phraseOuverture } from './ouvertureGaston.js'
import { barreDeContexte, ouvertureDuPanneau } from './contexteCompagnon.js'
import { validerIntention } from './intentions.js'
import { kanban } from './parcours.js'

const dormant = (id, numero, culture, surcharge = {}) => ({
  lot: { id, numero, culture, variete: 'Vert petit de Paris', date_semis: '2026-04-15' },
  emplacement_id: 1, jours_sans_geste: 196, dernier_geste: '2026-05-11',
  reste: { godets: 5, graines: null, unite: 'graines' }, a_des_godets: true, ...surcharge,
})
const lot = (id, numero, culture, surcharge = {}) => ({
  lot_id: id, semis_id: numero + 100, numero_lot: numero, culture, stock_residuel_godet: 5, graines_semees: 5,
  graines_non_soldees: 0, date_semis: '2026-04-15', date_derniere_mise_en_godet: '2026-05-11', nb_mises_en_godet: 1,
  plants_obtenus: 5, date_dernier_geste: '2026-05-11',
  echeances: { dormance: { est_dormant: true, seuil_jours: 60 } }, ...surcharge,
})

const CORNICHON = dormant('semis-103', 3, 'cornichon')
const BASILIC = dormant('semis-127', 27, 'basilic', {
  emplacement_id: null, jours_sans_geste: 144, dernier_geste: '2026-07-02',
  reste: { godets: null, graines: 10, unite: 'graines' }, a_des_godets: false,
})
const PARCOURS = {
  pepinieres: [{ id: 1, nom: 'Serre chaude', type_pepiniere: 'chaude' }, { id: 2, nom: 'Châssis froid', type_pepiniere: 'froide' }],
  etiquettes: [], dormants: [CORNICHON, BASILIC],
}
const carte = () => carteDormant(CORNICHON, lot('semis-103', 3, 'cornichon'), PARCOURS)

test('CA1 : la carte dit culture, numéro, godets, semis, pépinière, jours et dernier geste', () => {
  const c = carte()
  assert.equal(c.nom, 'Cornichon')
  assert.equal(c.numero, 3)
  assert.equal(c.reste, '5 godets')
  assert.equal(c.sousTitre, 'Vert petit de Paris · semé le 15 avril')
  assert.equal(c.jours, 'Sans geste depuis 196 j')
  assert.equal(c.lieu, 'Serre chaude')
  assert.equal(c.dernier, 'Dernier geste : mise en godet le 11 mai')
})

test('CA7 : le lecteur d’écran entend ce qu’est le lot et depuis combien de jours', () => {
  assert.equal(carte().libelle, 'Lot dormant numéro 3, cornichon, reste 5 godets, sans geste depuis 196 jours')
})

test('CA3 : deux gestes avec des godets, seul « Clôturer » avec des graines', () => {
  assert.deepEqual(carte().gestes.map((g) => g.code), ['mettre_en_terre', 'cloturer'])
  const basilic = carteDormant(BASILIC, lot('semis-127', 27, 'basilic', { stock_residuel_godet: 0, graines_non_soldees: 10 }), PARCOURS)
  assert.deepEqual(basilic.gestes.map((g) => g.code), ['cloturer'])
  assert.equal(basilic.lieu, 'Sans emplacement')
})

test('CA2, CA5 : le compte suit le filtre par pépinière et la recherche', () => {
  assert.equal(dormantsAffiches(PARCOURS).length, 2)
  assert.deepEqual(dormantsAffiches(PARCOURS, { filtre: 'Serre chaude' }), [CORNICHON])
  assert.deepEqual(dormantsAffiches(PARCOURS, { filtre: 2 }), [])
  assert.deepEqual(dormantsAffiches(PARCOURS, { q: '#27' }), [BASILIC])
  assert.equal(titreBandeau(1), '1 lot dormant')
  assert.equal(titreBandeau(3), '3 lots dormants')
})

test('le seuil annoncé est celui du serveur', () => {
  assert.equal(definitionDormant([lot('a', 1, 'chou')]), 'Rien noté depuis plus de 60 jours, aucune mise en terre prévue')
  assert.equal(definitionDormant([]), 'Rien noté depuis longtemps, aucune mise en terre prévue')
})

test('CA4 : un dormant n’entre dans aucune colonne', () => {
  assert.ok(kanban(PARCOURS).colonnes.every((c) => c.total === 0))
})

test('replié, le bandeau le reste jusqu’à ce qu’un nouveau lot devienne dormant', () => {
  assert.equal(bandeauDeplie(null, ['a']), true)
  assert.equal(bandeauDeplie(['a', 'b'], ['a']), false)
  assert.equal(bandeauDeplie(['a'], ['a', 'c']), true)
})

test('le repli se garde par potager, et survit à un stockage illisible', () => {
  const m = new Map()
  const s = { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => m.set(k, v), removeItem: (k) => m.delete(k) }
  ecrireRepli(s, 1, ['a'])
  assert.deepEqual(lireRepli(s, 1), ['a'])
  assert.equal(lireRepli(s, 2), null)
  ecrireRepli(s, 1, null)
  assert.equal(lireRepli(s, 1), null)
  assert.equal(lireRepli({ getItem: () => '{' }, 1), null)
})

test('la confirmation dit ce qui sera noté perdu', () => {
  assert.equal(phraseCloture(carte()), 'Clôturer le lot #3 ? Ce qui reste (5 godets) sera noté perdu. Le lot passe dans « Terminés ».')
})

test('le Mot de Gaston nomme le plus ancien dormant et mène à sa carte', () => {
  const mot = motDuParcours({ lots: [], alertes: new Map(), parcours: PARCOURS })
  assert.equal(mot.texte, '**Le cornichon (lot #3) est sans geste depuis 196 jours** : encore 5 godets en serre chaude. Le mettre en terre ou le clôturer ?')
  assert.equal(mot.actions[0].libelle, 'Voir le lot')
  assert.deepEqual(validerIntention('pepiniere', mot.actions[0].intention), { onglet: 'parcours', dormant: 'semis-103' })
})

test('des graines seulement : Gaston ne propose que de clôturer', () => {
  const mot = motDuParcours({ lots: [], alertes: new Map(), parcours: { ...PARCOURS, dormants: [BASILIC] } })
  assert.match(mot.texte, /10 graines non levées\. Le clôturer \?$/)
})

test('sans dormant, le Mot de Gaston revient aux lots à régler', () => {
  const alertes = new Map([['x', { code: 'sans_emplacement' }]])
  const mot = motDuParcours({ lots: [{ lot_id: 'x', culture: 'chou-fleur' }], alertes, parcours: { dormants: [] } })
  assert.match(mot.texte, /1 lot à régler/)
})

test('« Mettre en terre » : Gaston s’ouvre sur le lot et demande où', () => {
  const sujet = sujetMiseEnTerre(carte())
  const ouverture = ouvertureDuPanneau({ contexte: null, sujet })
  assert.equal(barreDeContexte(null, ouverture.sujet).texte, 'Lot #3 · Cornichon · 5 godets')
  assert.equal(
    phraseOuverture({ sujet: ouverture.sujet }),
    'Le lot #3 attend depuis 196 jours : 5 godets de cornichon en serre chaude. Où les mettez-vous en terre ?',
  )
  // Une réponse libre ne perd pas le lot : son numéro part, et rien d'autre.
  assert.deepEqual(contexteDuLot(ouverture.sujet), { numero_lot: 3 })
})

test('un autre sujet de lot n’envoie toujours rien au serveur (US-358)', () => {
  assert.equal(contexteDuLot({ type: 'lot', numero: 3 }), undefined)
})

test('une parcelle touchée propose la plantation du lot, sur cette parcelle', () => {
  const [parcelle] = parcellesProposees({ parcelles: [{ id: 7, nom: 'Planche centrale' }, { id: 8, nom: 'Serre', est_pepiniere: true }] })
  const p = placementDuLot(sujetMiseEnTerre(carte()), parcelle)
  assert.deepEqual(p.contexte, { parcelle_id: 7 })
  assert.deepEqual(p.carte, {
    culture: 'cornichon', variete: 'Vert petit de Paris', quantite: 5, unite: 'plants', numero_lot: 3, sans_rang: true,
  })
})

test('la mise en terre confirmée s’annonce avec ce qui peut s’annuler', () => {
  const confirmees = [{
    carte: { items: [{ action: 'plantation', _lot_numero: 3, quantite: 3, parcelle: 'Planche centrale' }] },
    issue: { enregistres: [{ event_id: 41 }] },
  }]
  assert.deepEqual(bilanMiseEnTerre(3, confirmees), { numero: 3, evenements: [41], texte: 'Lot #3 mis en terre : 3 plants, planche centrale.' })
  assert.equal(bilanMiseEnTerre(9, confirmees), null)
})

test('CA8 : le bandeau est au-dessus du kanban, mobile et ordinateur', () => {
  const source = readFileSync(new URL('../components/OngletParcours.jsx', import.meta.url), 'utf8')
  assert.ok(source.indexOf('{bandeau}') < source.indexOf('<PagerAimante'))
  assert.ok(source.lastIndexOf('{bandeau}') < source.indexOf('role="table"'))
})

test('CA7 : le bandeau annonce son état déplié, la carte porte un libellé complet', () => {
  const source = readFileSync(new URL('../components/BandeauDormants.jsx', import.meta.url), 'utf8')
  assert.match(source, /aria-expanded=\{deplie\}/)
  assert.match(source, /aria-label=\{carte\.libelle\}/)
})

test('[CA5] la parcelle factice « Non localisé » se lit « Sans emplacement », sans « en non localisé »', () => {
  const parcours = {
    pepinieres: [{ id: 9, nom: 'Non localisé' }],
    dormants: [{
      lot: { id: 'semis-90', numero: 90, culture: 'potiron', variete: null, date_semis: '2026-04-01' },
      emplacement_id: 9, jours_sans_geste: 178, dernier_geste: '2026-06-15',
      reste: { graines: 9, godets: 3, unite: 'plants' }, a_des_godets: true,
    }],
  }
  const carte = carteDormant(parcours.dormants[0], undefined, parcours)
  assert.equal(carte.lieu, 'Sans emplacement')
  assert.equal(sujetMiseEnTerre(carte).miseEnTerre.emplacement, null)
  assert.doesNotMatch(motDuParcours({ lots: [], alertes: new Map(), parcours }).texte, /non localisé/i)
})
