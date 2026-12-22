// [US-369] La carte bilan d'une culture : ce qu'elle écrit (frise, entonnoir, récolte, manques) — `npm test`.
//
// Les chiffres viennent du serveur (US-367) : ces tests vérifient qu'on les ÉCRIT sans en déduire un seul, que
// pièces et bottes ne sont jamais converties en kg, et que le manquant ou le deviné est dit en clair (CA5).
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  enteteDeCarte, friseDeBilan, friseEnTexte, parcoursDeBilan, origineEnTexte, recolteEnTexte, entonnoir, ligneDeRecolte, dureesDeCarte, donneesADire, signauxDeCarte,
  datePourLePlan, libelleDuStatut,
} from './carteBilan.js'

const lire = (chemin) => readFileSync(new URL(chemin, import.meta.url), 'utf8')

const etape = (code, date, statut = 'validee') => ({ code, date, statut })

/** Le pâtisson de la planche centrale (scénario Gherkin de l'US). */
const patisson = (extra = {}) => ({
  id: '11-1', serie_id: 11, parcelle_id: 1, culture: 'pâtisson', variete: 'année 2024', parcelle: 'Planche centrale',
  statut: 'terminee', fin: '2026-12-13', fin_notee: true, en_terre_le: '2026-06-06',
  origine: { type: 'lot', numero_lot: 11, date_semis: '2026-04-01', date_plantation: '2026-06-06' },
  etapes: { etapes: [etape('plantee', '2026-06-06'), etape('en_recolte', '2026-08-14'), etape('terminee', '2026-12-13')] },
  pepiniere: { numero_lot: 11, graines_semees: 18, godets: 16, perdus: 9, plantes_ici: 4, plantes_ailleurs: 3,
    ailleurs: [{ parcelle_id: 17, parcelle: 'parcelle 17', pieds: 3 }] },
  en_terre: { pieds_plantes: 4 },
  recolte: { kg: 2, autres: [], nb_recoltes: 1, premiere: '2026-08-14', derniere: '2026-08-14' },
  rendement: { kg_par_pied: 0.5, kg_par_m2: null, kg_par_metre_rang: null },
  durees: { en_terre_premiere_recolte: 69, origine_premiere_recolte: 135, en_terre_fin: 190, origine_fin: 256 },
  manquants: [], gestes: Array.from({ length: 9 }, (_, i) => ({ id: i })),
  ...extra,
})

// ── CA1 : l'en-tête ─────────────────────────────────────────────────────────────────────────

test('[CA1] l\'en-tête dit la culture, la variété, la parcelle, le lot et le statut', () => {
  const t = enteteDeCarte(patisson())
  assert.equal(t.titre, 'Pâtisson · année 2024')
  assert.equal(t.parcelle, 'Planche centrale')
  assert.equal(t.lot, 'Lot n° 11')
  assert.equal(t.statutLibelle, 'Terminée')
})

test('[CA1] sans lot, pas de lien « Lot n° »', () => {
  const t = enteteDeCarte(patisson({ pepiniere: null, origine: { type: 'semis_direct', date_semis: '2026-04-01' } }))
  assert.equal(t.lot, null)
  assert.equal(t.numeroLot, null)
})

test('[CA1] les quatre statuts ont un libellé', () => {
  assert.deepEqual(['a_clore', 'en_cours', 'vivace', 'terminee'].map(libelleDuStatut), ['À clore', 'En cours', 'Vivace', 'Terminée'])
})

// ── CA2 : la frise ──────────────────────────────────────────────────────────────────────────

test('[CA2] Gherkin : Semé 1er avr. — Planté 6 juin — 1re récolte 14 août — Terminé 13 déc.', () => {
  assert.equal(friseEnTexte(patisson()), 'Semé 1er avr. — Planté 6 juin — 1re récolte 14 août — Terminé 13 déc.')
})

test('[CA2] une étape non datée ou non notée n\'est pas écrite', () => {
  const c = patisson({ fin: null, fin_notee: false, statut: 'a_clore',
    etapes: { etapes: [etape('plantee', '2026-06-06'), etape('en_recolte', null, 'prevue'), etape('terminee', null, 'non_notee')] },
    recolte: { kg: 0, autres: [], nb_recoltes: 0, premiere: null, derniere: null } })
  assert.deepEqual(friseDeBilan(c).map((e) => e.cle), ['semee', 'plantee'])
})

test('[CA2] plant acheté : ni Semé ; semis direct : Semé sans Planté', () => {
  const achete = patisson({ pepiniere: null, origine: { type: 'plant_achete', date_plantation: '2026-06-06' } })
  assert.deepEqual(friseDeBilan(achete).map((e) => e.cle), ['plantee', 'en_recolte', 'terminee'])
  const direct = patisson({ pepiniere: null, origine: { type: 'semis_direct', date_semis: '2026-05-02' },
    etapes: { etapes: [etape('semee', '2026-05-02'), etape('en_recolte', '2026-08-14')] }, fin: null, fin_notee: false })
  assert.deepEqual(friseDeBilan(direct).map((e) => e.cle), ['semee', 'en_recolte'])
})

// ── CA3 : l'entonnoir ───────────────────────────────────────────────────────────────────────

test('[CA3] Gherkin : 18 graines → 16 godets → 7 plantés (4 ici, 3 parcelle 17) → 9 perdus en pépinière', () => {
  assert.equal(entonnoir(patisson()).texte, '18 graines → 16 godets → 7 plantés (4 ici, 3 parcelle 17) → 9 perdus en pépinière')
})

test('[CA3] absent pour un semis direct ou un plant acheté', () => {
  assert.equal(entonnoir(patisson({ pepiniere: null })), null)
})

test('[CA3] tout planté ici : pas de parenthèse ; destination sans nom : « ailleurs »', () => {
  const ici = patisson({ pepiniere: { numero_lot: 3, graines_semees: 6, godets: 6, perdus: 0, plantes_ici: 6, plantes_ailleurs: 0, ailleurs: [] } })
  assert.equal(entonnoir(ici).texte, '6 graines → 6 godets → 6 plantés')
  const sans = patisson({ pepiniere: { numero_lot: 3, graines_semees: 6, godets: 6, perdus: 1, plantes_ici: 2, plantes_ailleurs: 3 } })
  assert.equal(entonnoir(sans).texte, '6 graines → 6 godets → 5 plantés (2 ici, 3 ailleurs) → 1 perdu en pépinière')
})

// ── CA4 : la récolte ────────────────────────────────────────────────────────────────────────

test('[CA4] Gherkin : 2 kg · 1 récolte · 0,5 kg par pied', () => {
  assert.equal(ligneDeRecolte(patisson()), '2 kg · 1 récolte · 0,5 kg par pied')
})

test('[CA4] pièces et bottes à part, jamais en kg ; rendement au m² ou au mètre de rang quand il est connu', () => {
  const c = patisson({ recolte: { kg: 2.4, autres: [{ unite: 'bottes', quantite: 3 }], nb_recoltes: 2 },
    rendement: { kg_par_pied: null, kg_par_m2: 1.6, kg_par_metre_rang: null } })
  assert.equal(ligneDeRecolte(c), '2,4 kg · 3 bottes · 2 récoltes · 1,6 kg par m²')
  const rang = patisson({ rendement: { kg_par_pied: null, kg_par_m2: null, kg_par_metre_rang: 0.8 } })
  assert.match(ligneDeRecolte(rang), /0,8 kg par mètre de rang/)
  const pieces = patisson({ recolte: { kg: 0, autres: [{ unite: 'pièces', quantite: 8 }], nb_recoltes: 1 }, rendement: {} })
  assert.equal(ligneDeRecolte(pieces), '8 pièces · 1 récolte')
})

test('[CA4] pas de rendement quand le dénominateur est inconnu ; pas de récolte dite sans récolte', () => {
  assert.equal(ligneDeRecolte(patisson({ rendement: {} })), '2 kg · 1 récolte')
  assert.equal(ligneDeRecolte(patisson({ recolte: { kg: 0, autres: [], nb_recoltes: 0 }, rendement: {} })), 'Aucune récolte notée')
})

test('[CA4] durées : de la plantation pour un plant, du semis pour un semis direct', () => {
  assert.deepEqual(dureesDeCarte(patisson()), ['69 jours de la plantation à la 1re récolte', '190 jours de la plantation à la fin'])
  const direct = patisson({ pepiniere: null, origine: { type: 'semis_direct' } })
  assert.deepEqual(dureesDeCarte(direct), ['135 jours du semis à la 1re récolte', '256 jours du semis à la fin'])
  assert.deepEqual(dureesDeCarte(patisson({ durees: {} })), [])
})

// ── CA5 : le dit en clair ───────────────────────────────────────────────────────────────────

test('[CA5] fin non notée et rattachement deviné sont dits en clair', () => {
  const c = patisson({ manquants: [
    { code: 'fin_non_notee', libelle: 'fin non notée' },
    { code: 'recolte_rattachee_parcelle', libelle: 'récolte rattachée par la parcelle', nombre: 1, gestes: [3] },
  ] })
  const dits = donneesADire(c)
  assert.equal(dits[0].texte, 'Fin non notée')
  assert.equal(dits[1].texte, 'Récolte rattachée par la parcelle')
  assert.equal(dits[1].devine, true)
  assert.equal(dits[0].devine, false)
})

test('[CA5] l\'encart des signaux n\'existe que si le serveur en donne', () => {
  assert.deepEqual(signauxDeCarte(patisson()), [])
  assert.deepEqual(signauxDeCarte(patisson({ signaux: [{ libelle: 'Fin notée 4 mois après la dernière récolte' }, 'Récolte tardive'] })).map((s) => s.texte),
    ['Fin notée 4 mois après la dernière récolte', 'Récolte tardive'])
})

// ── CA6 : carnet et Plan ────────────────────────────────────────────────────────────────────

test('[CA6] le Plan s\'ouvre à la date de la culture pour une saison passée seulement', () => {
  assert.equal(datePourLePlan(patisson(), 2025, 2026), '2026-08-14')
  assert.equal(datePourLePlan(patisson({ recolte: { derniere: null } }), 2025, 2026), '2026-06-06')
  assert.equal(datePourLePlan(patisson(), 2026, 2026), null)
  assert.equal(datePourLePlan(patisson()), null)
})

test('[maquette] son parcours garde l\'étape non notée et la dit ; Planté absent d\'un semis direct, Semé d\'un plant acheté', () => {
  const aClore = patisson({ fin: null, fin_notee: false, statut: 'a_clore', recolte: { kg: 0, autres: [], nb_recoltes: 0 },
    etapes: { etapes: [etape('plantee', '2026-06-06')] } })
  assert.deepEqual(parcoursDeBilan(aClore).map((e) => [e.cle, e.note]),
    [['semee', null], ['plantee', null], ['en_recolte', 'non notée'], ['terminee', 'fin non notée']])
  const direct = patisson({ pepiniere: null, origine: { type: 'semis_direct', date_semis: '2026-05-02' } })
  assert.deepEqual(parcoursDeBilan(direct).map((e) => e.cle), ['semee', 'en_recolte', 'terminee'])
  const achete = patisson({ pepiniere: null, origine: { type: 'plant_achete', date_plantation: '2026-06-06' }, en_terre: { pieds_plantes: 2 } })
  assert.deepEqual(parcoursDeBilan(achete).map((e) => e.cle), ['plantee', 'en_recolte', 'terminee'])
  assert.equal(origineEnTexte(achete), 'Achat · 2 plants')
  assert.equal(origineEnTexte(direct), 'Semis direct')
})

test('[maquette] la récolte en trois morceaux : quantité, récoltes, rendement', () => {
  assert.deepEqual(recolteEnTexte(patisson()), { quantite: '2 kg', recoltes: '1 récolte', rendement: '0,5 kg par pied', avecKgEtAutres: false })
})

// ── CA7 : cas de rendu ──────────────────────────────────────────────────────────────────────

test('[CA7] culture en cours et culture à clore : récolte absente dite, fin non notée dite', () => {
  const enCours = patisson({ statut: 'en_cours', fin: null, fin_notee: false, recolte: { kg: 0, autres: [], nb_recoltes: 0 }, rendement: {}, durees: {},
    etapes: { etapes: [etape('plantee', '2026-06-06')] } })
  assert.equal(ligneDeRecolte(enCours), 'Aucune récolte notée')
  assert.equal(friseEnTexte(enCours), 'Semé 1er avr. — Planté 6 juin')
  const aClore = patisson({ statut: 'a_clore', fin: null, fin_notee: false, manquants: [{ code: 'fin_non_notee', libelle: 'fin non notée' }] })
  assert.equal(donneesADire(aClore)[0].texte, 'Fin non notée')
})

// ── Le rendu : container queries, panneau partagé, aucune règle de calcul ───────────────────
// (Des `includes` et non des expressions régulières : Tailwind lit ces fichiers et s'étrangle sur leurs échappements.)

test('[CA type] la carte est un conteneur, sans breakpoint de page', () => {
  const src = lire('../components/CarteBilan.jsx')
  assert.equal(src.includes('@container'), true)
  for (const bp of ['sm:', 'md:', 'lg:', 'xl:']) assert.equal(src.includes(` ${bp}`) || src.includes(`"${bp}`), false, bp)
})

test('[CA6] la carte est servie par le panneau partagé et la vue Saison l\'ouvre', () => {
  assert.equal(lire('../hooks/useFiches.jsx').includes("cle: 'bilan'"), true)
  assert.equal(lire('../views/Saison.jsx').includes('ouvrirBilan('), true)
  assert.equal(lire('../lib/api.js').includes('cultureDeSaison'), true)
})

test('[CA6] le carnet est dans la carte, mois repliés, lu par la culture de saison (serie_id)', () => {
  const src = lire('../components/CarteBilan.jsx')
  assert.equal(src.includes("import CarnetCulture from './CarnetCulture.jsx'"), true)
  assert.equal(src.includes('serieId: c.serie_id'), true)
  assert.equal(src.includes('moisOuverts'), false)
})

test('US-373 : une donnée manquante déjà dite par un signal n’est pas répétée', () => {
  const c = { manquants: [{ code: 'fin_non_notee', libelle: 'fin non notée' }], signaux: [{ libelle: 'Fin non notée : …', couvre: ['fin_non_notee'] }] }
  assert.deepEqual(donneesADire(c), [])
  assert.equal(signauxDeCarte(c).length, 1)
})
