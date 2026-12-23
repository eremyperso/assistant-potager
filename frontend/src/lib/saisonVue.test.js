// [US-368] La vue Saison : colonnes, groupements, textes — `npm test`.
//
// Les chiffres viennent du serveur (US-367) : ces tests vérifient qu'on les RANGE et qu'on les ÉCRIT sans en
// déduire un seul (CA8), et que pièces et bottes ne sont jamais converties en kg (CA3).
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  colonnesDeSaison, colonneInitiale, groupesDeColonne, cadreDesKilos, ligneDeContexte, texteColonneVide,
  productionEnTexte, rendementEnTexte, quantiteEnTerreEnTexte, donneeManquante, periodeEnTexte, depuisAnnee,
  repondALaRecherche, kgEnTexte, jourCourt, jourLong, GROUPEMENTS, groupementInitial, motDeSaison,
} from './saisonVue.js'

const lire = (chemin) => readFileSync(new URL(chemin, import.meta.url), 'utf8')

const c = (id, statut, extra = {}) => ({
  id, statut, culture: 'Tomate', variete: 'Cœur de bœuf', parcelle: 'Serre', famille: 'Solanacées',
  en_terre_le: '2026-05-02', fin: null, en_terre: { pieds_plantes: 6 }, recolte: { kg: 0, autres: [] },
  recolte_saison: { kg: 0, autres: [] }, rendement: {}, manquants: [], ...extra,
})

// ── CA3 : le cadre des kilos, pièces et bottes à part ───────────────────────────────────────

test('[CA3] le cadre dit « 38 kg récoltés en 2026 » ; pièces et bottes dessous, jamais converties', () => {
  const cadre = cadreDesKilos({
    saison: 2026, kg_recoltes: 38,
    recoltes_en_pieces: [{ culture: 'Ail', unite: 'pièces', quantite: 45 }, { culture: 'Radis', unite: 'bottes', quantite: 40 }, { culture: 'Laitue', unite: 'pièces', quantite: 8 }],
  })
  assert.equal(cadre.texteKg, '38 kg')
  assert.equal(cadre.libelle, 'récoltés en 2026')
  assert.deepEqual(cadre.autres, ['53 pièces', '40 bottes'])
  assert.equal(cadre.kg, 38)   // les pièces ne s'ajoutent jamais aux kg
  assert.equal(cadre.vide, false)
})

test('[CA3] rien de pesé ni de compté : le cadre le dit, il ne montre pas « 0 kg » comme une mesure', () => {
  assert.equal(cadreDesKilos({ saison: 2026, kg_recoltes: 0, recoltes_en_pieces: [] }).vide, true)
  assert.equal(cadreDesKilos({ saison: 2026, kg_recoltes: 0, recoltes_en_pieces: [{ unite: 'bottes', quantite: 2 }] }).vide, false)
})

test('[CA3] kg au dixième, virgule française', () => {
  assert.equal(kgEnTexte(0.5), '0,5 kg')
  assert.equal(kgEnTexte(2), '2 kg')
  assert.equal(kgEnTexte(18.44), '18,4 kg')
})

// ── CA4 : le kanban des statuts ─────────────────────────────────────────────────────────────

const saisonEnCours = [
  c(1, 'a_clore'), c(2, 'a_clore'), c(3, 'a_clore'),
  c(4, 'en_cours'), c(5, 'en_cours'), c(6, 'vivace'), c(7, 'vivace'),
  ...Array.from({ length: 13 }, (_, i) => c(10 + i, 'terminee', { fin: '2026-10-01' })),
]

test('[CA4] saison en cours : À clore en tête, puis En cours, Vivaces, Terminées, avec leur compte', () => {
  const colonnes = colonnesDeSaison(saisonEnCours, { annee: 2026, anneeEnCours: 2026 })
  assert.deepEqual(colonnes.map((x) => x.titre), ['À clore · 3', 'En cours · 2', 'Vivaces · 2', 'Terminées · 13'])
  assert.equal(colonneInitiale(colonnes), 'a_clore')
})

test('[CA4] « À clore » est masquée quand elle est vide ; pas de colonne « Toutes »', () => {
  const colonnes = colonnesDeSaison(saisonEnCours.filter((x) => x.statut !== 'a_clore'), { annee: 2026, anneeEnCours: 2026 })
  assert.deepEqual(colonnes.map((x) => x.cle), ['en_cours', 'vivace', 'terminee'])
  assert.equal(colonneInitiale(colonnes), 'en_cours')
  assert.equal(colonnes.some((x) => /toutes/i.test(x.libelle)), false)
})

test('[CA4, D2] saison passée : Terminées, Vivaces, « Continuent en 2026 » (le serveur dit « en cours » ce qui a continué)', () => {
  const colonnes = colonnesDeSaison([c(1, 'terminee'), c(2, 'vivace'), c(3, 'en_cours')], { annee: 2025, anneeEnCours: 2026 })
  assert.deepEqual(colonnes.map((x) => x.titre), ['Terminées · 1', 'Vivaces · 1', 'Continuent en 2026 · 1'])
  assert.equal(colonnes[2].cultures[0].id, 3)
})

test('[CA4] une culture « à clore » d’une saison passée garde sa colonne (sinon elle disparaîtrait)', () => {
  const colonnes = colonnesDeSaison([c(1, 'a_clore')], { annee: 2025, anneeEnCours: 2026 })
  assert.equal(colonnes[0].cle, 'a_clore')
})

test('[CA4] trois groupements, dont les icônes sont celles de la maquette : culture (carotte), parcelle (épingle), famille (arbre)', () => {
  assert.deepEqual(GROUPEMENTS.map((g) => g.libelle), ['Par culture', 'Par parcelle', 'Par famille botanique'])
  assert.equal(groupementInitial('inconnu'), 'culture')
  const src = lire('../views/Saison.jsx')
  assert.match(src, /culture: Carrot, parcelle: MapPin, famille: Network/)
  assert.match(src, /aria-pressed=\{actif\}/)
  assert.match(src, /aria-label=\{libelle\}/)
})

test('[CA4] mobile : une colonne à la fois ; tablette : deux ; ordinateur : toutes — par le pager aimanté de la Pépinière', () => {
  const src = lire('../views/Saison.jsx')
  assert.match(src, /import PagerAimante from/)
  assert.match(src, /const parPage = deuxParPage \? 2 : 1/)
  assert.match(src, /gridTemplateColumns: `repeat\(\$\{colonnes\.length\}, minmax\(0, 1fr\)\)`/)
})

// ── CA5 : une carte par culture ─────────────────────────────────────────────────────────────

test('[CA5] groupée par culture, les cultures d’un même lot partagent un en-tête « Tomate · lot n° 3 · 2 parcelles »', () => {
  const lot = { pepiniere: { numero_lot: 3 } }
  const groupes = groupesDeColonne([c(1, 'terminee', { ...lot, parcelle: 'Serre' }), c(2, 'terminee', { ...lot, parcelle: 'Planche est' }), c(3, 'terminee', { culture: 'Poireau', parcelle: 'Planche centrale' })], 'culture')
  assert.equal(groupes.length, 2)
  assert.equal(groupes.find((g) => g.cultures.length === 2).titre, 'Tomate · lot n° 3 · 2 parcelles')
  assert.equal(groupes.find((g) => g.cultures.length === 1).titre, null)
})

test('[CA5] groupée par parcelle ou par famille : « nom · n », sans parcelle ni famille en dernier', () => {
  const liste = [c(1, 'terminee', { parcelle: 'Serre' }), c(2, 'terminee', { parcelle: null }), c(3, 'terminee', { parcelle: 'Bac' })]
  assert.deepEqual(groupesDeColonne(liste, 'parcelle').map((g) => g.titre), ['Bac · 1', 'Serre · 1', 'Sans parcelle · 1'])
  assert.deepEqual(groupesDeColonne([c(1, 'terminee', { famille: null }), c(2, 'terminee')], 'famille').map((g) => g.titre), ['Solanacées · 1', 'Autres · 1'])
})

test('[CA5] période : « 6 juin → 13 déc », « depuis le 10 juin », vivace « plantée en 2024 »', () => {
  assert.equal(periodeEnTexte(c(1, 'terminee', { en_terre_le: '2026-06-06', fin: '2026-12-13' }), 2026), '6 juin → 13 déc.')
  assert.equal(periodeEnTexte(c(1, 'en_cours', { en_terre_le: '2026-06-10' }), 2026), 'depuis le 10 juin')
  assert.equal(periodeEnTexte(c(1, 'vivace', { en_terre_le: '2024-04-02' }), 2026), 'plantée en 2024')
  assert.equal(periodeEnTexte(c(1, 'vivace', { en_terre_le: '2026-04-10' }), 2026), 'plantée le 10 avr.')
  // Une fin dans une autre année dit son année.
  assert.equal(periodeEnTexte(c(1, 'terminee', { en_terre_le: '2025-07-01', fin: '2026-03-20' }), 2025), '1er juil. → 20 mars 2026')
})

test('[CA5, D2] « depuis 2025 » : la culture est venue de l’année d’avant', () => {
  assert.equal(depuisAnnee(c(1, 'en_cours', { en_terre_le: '2025-10-18' }), 2026), 2025)
  assert.equal(depuisAnnee(c(1, 'en_cours', { en_terre_le: '2026-10-18' }), 2026), null)
})

test('[CA5, Gherkin] le pâtisson : « 4 pieds · 2 kg · 0,5 kg/pied », lus du serveur, sans calcul', () => {
  const patisson = c(1, 'terminee', { culture: 'Pâtisson', en_terre: { pieds_plantes: 4 }, recolte_saison: { kg: 2, autres: [] }, rendement: { kg_par_pied: 0.5 } })
  assert.equal(quantiteEnTerreEnTexte(patisson), '4 pieds')
  assert.equal(quantiteEnTerreEnTexte({ en_terre: { pieds_plantes: 4, pieds_perdus: 1 } }), '3 pieds sur 4')
  assert.equal(quantiteEnTerreEnTexte({ en_terre: { pieds_plantes: 2, pieds_perdus: 2 } }), '0 pied sur 2')
  assert.equal(productionEnTexte(patisson), '2 kg')
  assert.equal(rendementEnTexte(patisson), '0,5 kg/pied')
})

test('[CA5] le rendement n’est dit que si le serveur le donne ; par mètre de rang à défaut du pied', () => {
  assert.equal(rendementEnTexte(c(1, 'terminee', { rendement: { kg_par_pied: null, kg_par_metre_rang: 0.7 } })), '0,7 kg/m de rang')
  assert.equal(rendementEnTexte(c(1, 'terminee', { rendement: {} })), '')
})

test('[CA5] pièces et bottes sont écrites telles quelles, jamais en kg', () => {
  const ail = c(1, 'terminee', { recolte_saison: { kg: 0, autres: [{ unite: 'pièces', quantite: 45 }] } })
  assert.equal(productionEnTexte(ail), '45 pièces')
  assert.equal(productionEnTexte(c(1, 'terminee', { recolte_saison: { kg: 0, autres: [{ unite: 'bottes', quantite: 1 }] } })), '1 botte')
})

test('[CA5] la donnée manquante est nommée, jamais un blanc ni un zéro', () => {
  assert.equal(donneeManquante(c(1, 'en_cours')), 'aucune récolte notée')
  assert.equal(donneeManquante(c(1, 'a_clore', { manquants: [{ code: 'fin_non_notee' }] })), 'fin non notée')
  assert.equal(donneeManquante(c(1, 'terminee', { manquants: [{ code: 'recolte_sans_poids' }] })), 'récolte sans poids')
  assert.equal(donneeManquante(c(1, 'terminee', { recolte_saison: { kg: 2, autres: [] } })), '')
})

test('[CA5] la recherche trouve une culture, une variété ou une parcelle, sans accent ni casse', () => {
  const x = c(1, 'en_cours', { culture: 'Pâtisson', variete: 'Blanc', parcelle: 'Planche centrale' })
  assert.equal(repondALaRecherche(x, 'patisson'), true)
  assert.equal(repondALaRecherche(x, 'CENTRALE'), true)
  assert.equal(repondALaRecherche(x, 'courge'), false)
  assert.equal(repondALaRecherche(x, ''), true)
})

// ── CA2 : l'en-tête, selon la règle des temps ───────────────────────────────────────────────

test('[CA2] « Au 13 décembre » pour la saison en cours ; une saison passée va du 1er janvier au 31 décembre', () => {
  assert.equal(ligneDeContexte({ annee: 2026, anneeEnCours: 2026, dateRef: '2026-12-13' }), 'Au 13 décembre')
  assert.equal(ligneDeContexte({ annee: 2025, anneeEnCours: 2026, dateRef: '2026-12-13' }), 'Saison 2025 · du 1er janvier au 31 décembre')
  assert.equal(jourLong('2026-12-01'), '1er décembre')
  assert.equal(jourCourt('2026-06-06'), '6 juin')
})

// ── CA7 : les états vides ───────────────────────────────────────────────────────────────────

test('[CA7] une colonne vide dit l’état ET le contexte (la saison ou l’année)', () => {
  assert.deepEqual(texteColonneVide('a_clore', { annee: 2026, anneeEnCours: 2026 }), { titre: 'Rien à clore', phrase: 'Toutes les cultures cette saison ont leur fin notée.' })
  assert.match(texteColonneVide('terminee', { annee: 2026, anneeEnCours: 2026 }).phrase, /cette saison pour l’instant\.$/)
  assert.match(texteColonneVide('vivace', { annee: 2025, anneeEnCours: 2026 }).phrase, /en 2025\.$/)
  assert.equal(texteColonneVide('suite', { annee: 2025, anneeEnCours: 2026 }).phrase, 'Aucune culture de 2025 ne continue en 2026.')
})

test('[CA7] l’encart vide a une hauteur fixe de 184 px et le potager sans geste est accueilli', () => {
  const src = lire('../views/Saison.jsx')
  assert.match(src, /role="status" className="flex h-\[184px\]/)
  assert.match(src, /Votre saison commence ici/)
  assert.match(src, /Noter un premier geste/)
  assert.match(src, /Comparer les saisons : il faut au moins deux saisons notées/)
})

// ── CA1, CA8, CA9 : câblage ─────────────────────────────────────────────────────────────────

test('[CA8] la vue lit uniquement les routes d’US-367 pour ses chiffres (/saisons, /saisons/{annee})', () => {
  const src = lire('../views/Saison.jsx')
  assert.match(src, /api\.saisons\(dateRef, potagerId\)/)
  assert.match(src, /api\.saison\(annee, dateRef, potagerId\)/)
  assert.doesNotMatch(src, /statsVarietes|api\.plan\(/)
  const api = lire('./api.js')
  assert.match(api, /`\/saisons\$\{qs\(/)
  assert.match(api, /`\/saisons\/\$\{annee\}\$\{qs\(/)
})

test('[CA9] le Mot de Gaston de la vue passe par la coquille, sa règle est celle d’US-373', () => {
  const src = lire('../views/Saison.jsx')
  assert.match(src, /motDeSaison\(/)
})

test('[CA6] une carte est un bouton qui ouvre la culture ; [CA1] la vue est branchée à la place de Stocks', () => {
  assert.match(lire('../views/Saison.jsx'), /<button\s+type="button" onClick=\{onOuvrir\}/)
  assert.match(lire('../App.jsx'), /saison: \(props\) => <Saison \{\.\.\.props\} \/>/)
  assert.doesNotMatch(lire('../App.jsx'), /Stocks/)
})

// ── US-373 : le Mot de Gaston de la vue Saison ──────────────────────────────
test('US-373 CA4 : les cultures à clore priment sur les fins notées tard', () => {
  const tardive = { id: '1-1', culture: 'pâtisson', signaux: [{ code: 'fin_tardive' }] }
  const mot = motDeSaison({ synthese: { par_statut: { a_clore: 3 } }, cultures: [tardive], annee: 2026 })
  assert.equal(mot.texte, '**3 cultures n’ont pas de fin notée.** Je les passe en revue ?')
  assert.deepEqual(mot.actions, [{ libelle: 'Passer en revue', vue: 'saison', intention: { revue: 'oui', statut: 'a_clore', annee: 2026 } }])
})

test('US-373 CA4 : sans culture à clore, la fin notée tard ; sinon rien', () => {
  const tardive = { id: '1-1', culture: 'pâtisson', signaux: [{ code: 'fin_tardive' }] }
  const mot = motDeSaison({ synthese: { par_statut: {} }, cultures: [tardive], annee: 2026 })
  assert.deepEqual(mot.actions[0].intention, { bilan: '1-1', annee: 2026 })
  assert.equal(motDeSaison({ synthese: { par_statut: {} }, cultures: [{ signaux: [] }], annee: 2026 }), null)
})
