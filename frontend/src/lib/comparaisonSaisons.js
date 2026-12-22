// [US-370] « Comparer les saisons » : ce que le panneau montre, sans calculer un seul chiffre.
//
// Les kilos, pièces et bottes viennent de `synthese.comparaison` (service
// `bilan_saison`) ; ce module ne fait que choisir les années, ranger les lignes et les écrire.
// Maquette « Saison - Bilan EPIC 22 » : la courbe des kilos (option retenue), puis deux tableaux.
import { kgEnTexte, autreEnTexte } from './saisonVue.js'

export const NB_SAISONS_COURBE = 5

/** Les saisons à montrer (`GET /saisons`) : celles qui ont des cultures ou des kilos, de la plus ancienne à la plus récente. */
export function saisonsComparables(saisons) {
  return (saisons ?? []).filter((s) => s.kg_recoltes > 0 || s.nb_cultures > 0).sort((a, b) => a.saison - b.saison)
}

/** La saison notée qui précède `annee`, ou `null` pour la première. */
export function saisonAvant(saisons, annee) {
  const avant = saisons.filter((s) => s.saison < annee)
  return avant.length ? avant[avant.length - 1].saison : null
}

/**
 * Les points de la courbe : hauteur proportionnelle au maximum, moyenne de TOUTES les saisons, et
 * l'écart en pour cent de l'année choisie avec la précédente (`null` s'il n'y a rien à comparer).
 */
export function courbeDesSaisons(saisons, annee, { tout = false } = {}) {
  const vues = saisons.length > NB_SAISONS_COURBE && !tout ? saisons.slice(-NB_SAISONS_COURBE) : saisons
  const max = Math.max(0, ...vues.map((s) => s.kg_recoltes))
  const points = vues.map((s) => ({ annee: s.saison, kg: s.kg_recoltes, part: max ? s.kg_recoltes / max : 0 }))
  const moyenne = saisons.length ? saisons.reduce((n, s) => n + s.kg_recoltes, 0) / saisons.length : 0
  const rang = saisons.findIndex((s) => s.saison === annee)
  const choisie = saisons[rang] ?? null
  const avant = rang > 0 ? saisons[rang - 1] : null
  const ecart = choisie && avant && avant.kg_recoltes > 0
    ? Math.round(((choisie.kg_recoltes - avant.kg_recoltes) / avant.kg_recoltes) * 100) : null
  return {
    points, moyenne, partMoyenne: max ? moyenne / max : 0, kg: choisie?.kg_recoltes ?? 0,
    ecart, anneeAvant: avant?.saison ?? null,
  }
}

const nomDe = (l) => (l.variete ? `${l.culture} · ${l.variete}` : l.culture)

// Une salade ou un chou se note souvent « 3 plants » : à la récolte, un plant compte pour une pièce.
const PLANTS = new Set(['plant', 'plants', 'plante', 'plantes', 'pied', 'pieds'])

/** Les quantités comptées, par unité (pièces, bottes), sans jamais les convertir en kilos. */
function compter(autres) {
  const parUnite = new Map()
  for (const { unite, quantite } of autres ?? []) {
    const u = PLANTS.has(unite) ? 'pièces' : unite
    parUnite.set(u, (parUnite.get(u) ?? 0) + quantite)
  }
  return [...parUnite].map(([unite, quantite]) => ({ unite, quantite }))
}

/**
 * Ce qu'une année dit d'une culture dans la vue `kg` ou `autres` : une seule sorte d'unité à la fois.
 * `mention` : la culture a été récoltée, mais notée dans l'autre vue (ne pas dire « rien récolté »).
 */
function cellule(ligne, vue) {
  if (!ligne) return null
  const comptees = compter(ligne.autres)
  const pesee = ligne.kg > 0
  const kg = vue === 'kg' && pesee ? kgEnTexte(ligne.kg) : ''
  const autres = vue === 'autres' ? comptees.map(autreEnTexte) : []
  const vide = !pesee && !comptees.length
  const mention = vide || kg || autres.length ? '' : vue === 'kg' ? 'récolté, non pesé' : 'récolté, pesé en kg'
  return { kg, autres, mention, vide }
}

const valeurDe = (l, vue) => (!l ? null : vue === 'kg' ? l.kg ?? 0 : compter(l.autres).reduce((n, q) => n + q.quantite, 0))

/**
 * Les deux vues de la comparaison : `kg` (les cultures pesées une des deux années) et `autres` (celles
 * comptées en pièces ou en bottes). Une culture pesée ET comptée est dans les deux, chaque vue ne donnant
 * que son unité ; une culture dont rien n'a été récolté n'est dans aucune. `avant` vaut `null` pour la première saison notée.
 */
export function tableauxDeComparaison(courante, avant, { annee, anneeAvant }) {
  const lire = (lignes) => new Map((lignes ?? []).map((l) => [l.cle, l]))
  const a = lire(courante)
  const b = lire(avant)
  const kg = []
  const autres = []
  for (const cle of new Set([...a.keys(), ...b.keys()])) {
    const x = a.get(cle) ?? null
    const y = b.get(cle) ?? null
    const source = x?.culture_id ? { id: x.culture_id, annee } : y?.culture_id ? { id: y.culture_id, annee: anneeAvant } : null
    const ligne = (vue) => ({
      cle, vue, nom: nomDe(x ?? y), culture: (x ?? y).culture, variete: (x ?? y).variete ?? '', bilan: source,
      avant: cellule(y, vue), courante: cellule(x, vue), brut: { avant: y, courante: x },
      // `valeurs` : ce que le tri compare (kilos, ou quantité comptée).
      valeurs: { avant: valeurDe(y, vue), courante: valeurDe(x, vue) },
    })
    const pesee = (x?.kg ?? 0) > 0 || (y?.kg ?? 0) > 0
    const comptee = Boolean(x?.autres?.length || y?.autres?.length)
    if (pesee) kg.push(ligne('kg'))
    if (comptee) autres.push(ligne('autres'))
  }
  const ordre = (p, q) => (q.valeurs.courante ?? 0) - (p.valeurs.courante ?? 0) || p.nom.localeCompare(q.nom, 'fr')
  return { kg: kg.sort(ordre), autres: autres.sort(ordre) }
}

export const FILTRES_PRESENCE = ['toutes', 'deux', 'nouvelles', 'absentes']

/** `deux` : cultivée les deux années ; `nouvelles` : l'année choisie seule ; `absentes` : la précédente seule. */
function presence(l) {
  if (l.courante && l.avant) return 'deux'
  return l.courante ? 'nouvelles' : 'absentes'
}

export const compterPresences = (lignes) => lignes.reduce(
  (n, l) => ({ ...n, [presence(l)]: n[presence(l)] + 1 }),
  { toutes: lignes.length, deux: 0, nouvelles: 0, absentes: 0 },
)

const sansAccents = (t) => String(t).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()

/**
 * Les lignes d'un tableau, filtrées (présence, texte) puis triées sur `colonne` (`nom`, `avant`,
 * `courante`) ; une année où la culture est absente reste en bas, quel que soit le sens.
 */
export function filtrerEtTrier(lignes, { filtre = 'toutes', texte = '', colonne = 'courante', sens = 'desc' } = {}) {
  const cherche = sansAccents(texte.trim())
  const signe = sens === 'asc' ? 1 : -1
  const parNom = (p, q) => p.nom.localeCompare(q.nom, 'fr')
  return lignes
    .filter((l) => (filtre === 'toutes' || presence(l) === filtre) && sansAccents(l.nom).includes(cherche))
    .sort((p, q) => {
      if (colonne === 'nom') return signe * parNom(p, q)
      const a = p.valeurs[colonne]
      const b = q.valeurs[colonne]
      if (a == null || b == null) return (a == null) - (b == null) || parNom(p, q)
      return signe * (a - b) || parNom(p, q)
    })
}

/** Le total d'une culture pour une année : les kilos de ses variétés, ou ses pièces et ses bottes à part. */
function totalDeCulture(lignes, colonne) {
  const presentes = lignes.map((l) => l.brut[colonne]).filter(Boolean)
  if (!presentes.length) return null
  const kg = presentes.reduce((n, p) => n + (p.kg ?? 0), 0)
  return cellule({ kg, autres: presentes.flatMap((p) => p.autres ?? []) }, lignes[0].vue)
}

/**
 * Les lignes déjà filtrées et triées, regroupées par culture. Les variétés gardent leur ordre ; les
 * cultures se trient sur leur total, avec la même règle que les lignes (absente l'année triée : en bas).
 */
export function grouperParCulture(lignes, { colonne = 'courante', sens = 'desc' } = {}) {
  const parCulture = new Map()
  for (const l of lignes) {
    const cle = sansAccents(l.culture)
    if (!parCulture.has(cle)) parCulture.set(cle, [])
    parCulture.get(cle).push(l)
  }
  const somme = (ls, c) => (ls.every((l) => l.valeurs[c] == null) ? null : ls.reduce((n, l) => n + (l.valeurs[c] ?? 0), 0))
  const groupes = [...parCulture].map(([cle, ls]) => ({
    cle, nom: ls[0].culture, culture: ls[0].culture, variete: '', lignes: ls,
    avant: totalDeCulture(ls, 'avant'), courante: totalDeCulture(ls, 'courante'),
    valeurs: { avant: somme(ls, 'avant'), courante: somme(ls, 'courante') },
  }))
  return filtrerEtTrier(groupes, { colonne, sens })
}
