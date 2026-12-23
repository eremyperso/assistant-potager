// Le gabarit commun des vues d'analyse : libellés partagés, total des ventilations, côté des colonnes.
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { COLONNES_VENTILATION, modeleGraphique, tableauVentilation } from './consommation.js'
import { titreSansAppel } from './periode.js'
import { libelleCanal, libelleSerie } from './canaux.js'
import { COLONNES_ECHECS, COLONNES_ISSUES, colonnesIssues } from './fiabilite.js'
import { COLONNES_JARDINIERS, separerSansAppel } from './acteurs.js'
import { COLONNES_VERSION_CANAL, COLONNES_VERSION_TYPE, comparer } from './derives.js'
import { COLONNES_HISTORIQUE } from './seuils.js'
import { entier } from './format.js'
import { couleursDesSeries, partAmbre } from './couleurs.js'
import { NOTE_TYPES, libelleIssue } from './vocabulaire.js'

const F = JSON.parse(readFileSync(fileURLToPath(new URL('./fixtures/consommation_fixe.json', import.meta.url)), 'utf8'))
const deTexte = (colonnes) => colonnes.filter((c) => c.texte).map((c) => c.id)

test("l'absence d'appel se dit pareil dans toutes les vues", () => {
  assert.equal(titreSansAppel('aujourdhui'), "Aucun appel aujourd'hui")
  assert.equal(titreSansAppel('30j'), 'Aucun appel sur la période')
})

test('une ventilation garde une cellule par colonne et son total est la somme de ses lignes', () => {
  const { lignes, total } = tableauVentilation(F.par_type)
  assert.ok(lignes.length)
  for (const l of lignes) for (const c of COLONNES_VENTILATION) assert.ok(l.cellules[c.id] !== undefined, c.id)
  const attendues = F.par_type.lignes.filter((l) => lignes.some((x) => x.cle === l.cle))
  assert.equal(total.appels, entier(attendues.reduce((a, l) => a + l.appels, 0)))
  assert.equal(total.mediane, undefined)          // une médiane ne se somme pas
})

test('un canal porte le même nom dans les légendes et les tableaux', () => {
  assert.equal(libelleCanal('pwa'), 'Application')
  assert.equal(libelleSerie('pwa', 'canal'), 'Application')
  assert.equal(libelleSerie('mistral/mistral-small', 'modele'), 'mistral-small')
  const serie = { pas: 'jour', points: ['2026-11-09'], total: [3], series: [{ cle: 'pwa', valeurs: [3], total: 3 }] }
  assert.equal(modeleGraphique(serie, { total: [0] }, 'canal').series[0].libelle, 'Application')
})

test('les colonnes de mots et de dates sont à gauche, les nombres à droite', () => {
  assert.deepEqual(deTexte(COLONNES_ECHECS), ['type', 'modele', 'issue', 'canal'])
  assert.deepEqual(deTexte(COLONNES_ISSUES), [])
  assert.deepEqual(deTexte(COLONNES_JARDINIERS), ['inscrit', 'dernier', 'canaux'])
  assert.deepEqual(deTexte(COLONNES_HISTORIQUE), ['debut', 'valeur', 'duree', 'canaux'])
})

test('« Autres » ne prend une colonne que si une issue inconnue existe', () => {
  const ids = (...t) => colonnesIssues(...t).map((c) => c.id)
  assert.ok(!ids([{ autres: {} }], [{ autres: {} }]).includes('autres'))
  assert.ok(ids([{ autres: {} }], [{ autres: { voix_inconnue: 1 } }]).includes('autres'))
})

test('les lignes sans appel sont repliées, sauf quand aucune n\'a d\'appel', () => {
  const l = [{ id: 1, appels: 3 }, { id: 2, appels: 0 }, { id: 3, appels: 0 }]
  assert.deepEqual(separerSansAppel(l), { visibles: [l[0]], repliees: 2 })
  assert.deepEqual(separerSansAppel(l.slice(1)), { visibles: l.slice(1), repliees: 0 })
})

test("l'échantillon faible se marque sur l'effectif, et une fois pour toutes quand toutes les lignes le sont", () => {
  assert.deepEqual([COLONNES_VERSION_TYPE, COLONNES_VERSION_CANAL].map((c) => c.filter((x) => x.effectif).map((x) => x.id)), [['appels'], ['echanges']])
  const ligne = (version, faible) => ({ version, appel_type: 'agent', appels: 5, entree_mediane: 10, entree_p95: 20, sortie_mediane: 3, taux_cache: 0.5, echantillon_faible: faible })
  const d = (faible) => ({ seuil_ecart: 0.2, par_version_et_canal: [], par_version_et_type: [ligne('1', faible), ligne('2', false)] })
  assert.equal(comparer(d(true), '1', '2', 'agent').toutesFaibles, true)
  assert.equal(comparer(d(false), '1', '2', 'agent').toutesFaibles, false)
})

test("l'écart entre « Appels » et le total d'un tableau est dit : ce sont les appels audio", () => {
  for (const v of [F.par_type, F.par_modele]) {
    const t = tableauVentilation(v)
    const audio = F.synthese.mesures.appels - Number(t.total.appels)
    assert.ok(audio > 0)
    assert.equal(t.libelleTotal, 'Total hors audio')
    assert.ok(t.sousTitre.includes(audio > 1 ? `${audio} appels audio` : "l'appel audio"))
  }
  assert.equal(tableauVentilation({ lignes: F.par_type.lignes.filter((l) => l.cle === 'agent') }).libelleTotal, undefined)
})

test("une issue a un nom en clair, une issue inconnue reste telle quelle ; les types d'appel du jeu fixe sont expliqués", () => {
  assert.equal(libelleIssue('ok'), 'Succès')
  assert.equal(libelleIssue('issue_de_demain'), 'issue_de_demain')
  for (const l of F.par_type.lignes) assert.ok(NOTE_TYPES.includes(`${l.cle} (`), l.cle)
})

test("une issue a la couleur de son sens ; une catégorie n'a jamais l'ambre ni le rouge", () => {
  const c = couleursDesSeries([{ cle: 'erreur' }, { cle: 'ok' }, { cle: 'quota' }, { cle: 'issue_de_demain' }], { issues: true })
  assert.deepEqual(c, { erreur: 'var(--issue-erreur)', ok: 'var(--issue-ok)', quota: 'var(--issue-quota)', issue_de_demain: 'var(--serie-autres)' })
  const css = readFileSync(fileURLToPath(new URL('../index.css', import.meta.url)), 'utf8')
  assert.doesNotMatch(css, /--serie-\d: var\(--(amber|red)\)/)
})

test('un modèle garde sa teinte quand il domine, et deux séries d\'un graphique ne partagent jamais la leur', () => {
  const noms = ['mistral/mistral-small-2603', 'voxtral-mini-tts-3-0', 'ministral-8b-latest', 'voxtral-mini-transcribe-3-0', 'agent']
  const seul = couleursDesSeries([{ cle: noms[0] }, { cle: 'x' }])[noms[0]]
  const tous = couleursDesSeries(noms.map((cle) => ({ cle })))
  assert.equal(tous[noms[0]], seul)
  assert.equal(new Set(Object.values(tous)).size, 5)
})

test('une case de quota reste assez claire pour son nombre', () => {
  assert.equal(partAmbre(9, 9), 50)
  assert.ok(partAmbre(1, 9) < partAmbre(5, 9))
})

test('au doigt, toute commande fait 44 px, et un champ ne fait pas zoomer iOS', () => {
  const css = readFileSync(fileURLToPath(new URL('../index.css', import.meta.url)), 'utf8')
  const doigt = css.slice(css.indexOf('@media (pointer: coarse)'))
  assert.match(doigt, /:is\(button, select, input\):not\(\.cible-etendue\) \{ min-height: 44px; min-width: 44px; \}/)
  assert.match(doigt, /:is\(select, input\):not\(\.cible-etendue\) \{ font-size: 16px; \}/)
})
