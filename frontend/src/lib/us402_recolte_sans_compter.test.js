// [US-402] Récolter en kg, en bottes ou en pieds sans compter ce qui reste : ce que la PWA dit.
import test from 'node:test'
import assert from 'node:assert/strict'
import { joursDuJournal, motDuJournal } from './journalSocle.js'
import { rangsDeLaCarte, libelleRang, libelleRangCourt, sousLibelleRang, resteDuRang, pisteDuRang, nomAccessibleRang, totalLigne, vueDuPlan } from './planVue.js'
import { enTete, texteRecolte, totalParUnite } from './suiviCulture.js'
import { carnetDeCulture, nombreDeRecoltes } from './ficheCommune.js'
import { lignesDeStock, quatreChiffres } from './stocksSocle.js'
import { lignesAuPotager } from './culturesSocle.js'
import { quantiteEnTerreEnTexte } from './saisonVue.js'
import { carteApresIssue, texteFinNotee } from './compagnon.js'

const EN_RECOLTE = {
  culture: 'carotte', variete: null, nb_plants: null, unite: 'plants', etat_reste: 'en_recolte',
  libelle_quantite: 'en récolte · 3 bottes et 2 kg récoltés', recolte_texte: '3 bottes et 2 kg récoltés',
  numeros_rangs: [1, 2], quantite_par_rang: null, mode_implantation: 'rang',
}
const EN_PLACE = { ...EN_RECOLTE, etat_reste: 'en_place', libelle_quantite: 'en place', recolte_texte: null }
const parcelle = (c) => ({
  id: 1, nom: 'Est', nb_rangs: 3, cultures: [c],
  disposition: { rangs: [{ numero: 1, places: 24, places_prises: 0, places_restantes: 24 }, { numero: 2 }, { numero: 3, libre: true }] },
})

test('CA2, CA5 : un rang en récolte dit la phrase du serveur, jamais un reste ni un zéro', () => {
  const [premier, second] = rangsDeLaCarte(parcelle(EN_RECOLTE))
  assert.equal(libelleRang(premier), 'Carotte · en récolte · 3 bottes et 2 kg récoltés')
  assert.equal(libelleRang(second), 'en récolte')
  assert.equal(libelleRangCourt(premier), 'Carotte · en récolte')
  assert.equal(sousLibelleRang(premier).quantite, 'en récolte · 3 bottes et 2 kg récoltés')
  assert.equal(resteDuRang(premier), null)
  assert.equal(pisteDuRang(premier).remplissage, 100)
  assert.equal(totalLigne(premier), '')
  assert.doesNotMatch(nomAccessibleRang(premier), /restantes|null|\b0\b/)
})

test('CA21 : un semis sans quantité est « en place »', () => {
  const [premier] = rangsDeLaCarte(parcelle(EN_PLACE))
  assert.equal(libelleRang(premier), 'Carotte · en place')
  const { nonLocalisees } = vueDuPlan({ parcelles: [], non_localisees: [EN_PLACE] })
  assert.equal(nonLocalisees[0].libelle, 'Carotte · en place')
})

test('CA5, CA7 : la fiche dit le reste sûr et ce qui a été pesé', () => {
  assert.equal(enTete({ culture: 'betterave', quantite: 14, unite: 'plants', recolte_texte: '1,5 kg récolté' }).sousTitre, '14 plants · 1,5 kg récolté')
  const s = { ...EN_RECOLTE, variete: 'Nantaise', quantite: null, recolte: { quantite: 2, unite: 'kg' } }
  assert.equal(enTete(s).sousTitre, 'Nantaise · en récolte · 3 bottes et 2 kg récoltés')
  assert.equal(texteRecolte(s), '3 bottes et 2 kg récoltés')
  assert.equal(totalParUnite(s), '3 bottes et 2 kg')
  assert.equal(totalParUnite({ recolte: { quantite: 2, unite: 'kg' } }), null)
})

test('CA7 : poids et pieds, une seule récolte au carnet de la fiche', () => {
  const evenements = [
    { id: 8, type_action: 'recolte', date: '2026-06-10', quantite: 6, unite: 'pieds' },
    { id: 7, type_action: 'recolte', date: '2026-06-10', quantite: 1.5, unite: 'kg', accompagne_id: 8 },
    { id: 5, type_action: 'recolte', date: '2026-06-01', quantite: 2, unite: 'kg', accompagne_id: null },
  ]
  assert.deepEqual(carnetDeCulture(evenements).map((l) => l.titre), ['Récolte · 6 pieds et 1,5 kg', 'Récolte · 2 kg'])
  assert.equal(nombreDeRecoltes(evenements), 2)
  // Le jumeau hors de la page lue : le poids reste visible seul.
  assert.equal(carnetDeCulture(evenements.slice(1)).length, 2)
})

test('CA5 : Cultures et Stocks gardent la culture en récolte, sans la compter', () => {
  const plan = { parcelles: [parcelle(EN_RECOLTE)] }
  assert.equal(lignesAuPotager(plan, { cultures: [] })[0].quantiteTexte, 'en récolte · 3 bottes et 2 kg récoltés')
  const lignes = lignesDeStock(plan, [])
  assert.equal(lignes.length, 1)
  assert.equal(lignes[0].droite, 'en récolte')
  assert.equal(lignes[0].detail, '3 bottes et 2 kg récoltés')
  assert.equal(quatreChiffres(lignes, 0, 2026).plants, 0)
  assert.equal(lignesDeStock({ parcelles: [parcelle(EN_PLACE)] }, [])[0].detail, 'semé en terre')
})

test('CA5 : Ma saison ne présente pas les pieds installés comme un reste', () => {
  const c = { en_terre: { pieds_plantes: 40 }, manquants: [{ code: 'pieds_recoltes_inconnus' }] }
  assert.equal(quantiteEnTerreEnTexte(c), '40 pieds installés')
  assert.equal(quantiteEnTerreEnTexte({ en_terre: { pieds_plantes: 40 } }), '40 pieds')
  // Reste connu : le même qu'au plan ; une culture terminée garde ce qui était en terre.
  const comptee = { en_terre: { pieds_plantes: 20, pieds_recoltes: 6 }, statut: 'en_cours' }
  assert.equal(quantiteEnTerreEnTexte(comptee), '14 pieds sur 20')
  assert.equal(quantiteEnTerreEnTexte({ ...comptee, statut: 'terminee' }), '20 pieds')
})

test('CA11, CA12 : la carte reçoit « C\'était la dernière » et dit ce qui a été noté', () => {
  const recolte = { evenement_id: 3, culture: 'carotte', parcelle: 'Est', libelle: "C'était la dernière" }
  assert.deepEqual(carteApresIssue({ id: 1 }, { carte: { etat: 'confirmee' }, dernieres: [recolte] }).dernieres, [recolte])
  assert.equal('dernieres' in carteApresIssue({ id: 1 }, { carte: { etat: 'confirmee' }, dernieres: [] }), false)
  assert.equal(texteFinNotee({ culture: 'carotte', deja: false }), 'Carotte : fin de culture notée')
  assert.equal(texteFinNotee({ culture: 'carotte', deja: true }), 'Carotte : déjà terminée')
})

test('[CA7] le Journal montre une récolte pesée et comptée sur une ligne', () => {
  const evenements = [
    { id: 2, type_action: 'recolte', date: '2026-06-10', culture: 'betterave', quantite: 6, unite: 'pieds', accompagne_id: null },
    { id: 1, type_action: 'recolte', date: '2026-06-10', culture: 'betterave', quantite: 1.5, unite: 'kg', accompagne_id: 2 },
  ]
  const [jour] = joursDuJournal(evenements, new Date('2026-06-10'))
  assert.equal(jour.gestes.length, 1)
  assert.match(jour.gestes[0].titre, /6 pieds et 1,5 kg/)
  assert.match(JSON.stringify(motDuJournal(evenements)), /1 récolte \(/)
})
