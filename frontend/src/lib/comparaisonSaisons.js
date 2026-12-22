// [US-370] « Comparer les saisons » : ce que le panneau montre, sans calculer un seul chiffre.
//
// Les kilos, pièces, bottes, pieds et rendements viennent de `synthese.comparaison` (service
// `bilan_saison`) ; ce module ne fait que choisir les années, ranger les lignes et les écrire.
// Maquette « Saison - Bilan EPIC 22 » : la courbe des kilos (option retenue), puis deux tableaux.
import { kgEnTexte, autreEnTexte } from './saisonVue.js'

export const NB_SAISONS_COURBE = 5
const virgule = (n) => String(Math.round(n * 10) / 10).replace('.', ',')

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

/** Ce qu'une année dit d'une culture : kg, pièces et bottes à part, rendement. */
function cellule(ligne, { avecRendement }) {
  if (!ligne) return null
  const kg = ligne.kg > 0 ? kgEnTexte(ligne.kg) : ''
  const autres = (ligne.autres ?? []).map(autreEnTexte)
  let detail = ''
  if (kg && avecRendement) {
    if (ligne.kg_par_pied != null) detail = `${virgule(ligne.kg_par_pied)} kg/pied · ${ligne.pieds} ${ligne.pieds > 1 ? 'pieds' : 'pied'}`
    else if (ligne.kg_par_metre_rang != null) detail = `${virgule(ligne.kg_par_metre_rang)} kg/m de rang`
  }
  return { kg, autres, detail, vide: !kg && !autres.length }
}

const rendementConnu = (l) => l.kg_par_pied != null || l.kg_par_metre_rang != null

/**
 * Les deux tableaux de la comparaison : `kg` (une des deux années a pesé) et `autres` (pièces,
 * bottes, ou rien de récolté). `avant` vaut `null` pour la première saison notée. Le rendement
 * d'une culture cultivée les deux années n'est donné que s'il est connu les deux (CA3).
 */
export function tableauxDeComparaison(courante, avant, { annee, anneeAvant }) {
  const lire = (lignes) => new Map((lignes ?? []).map((l) => [l.cle, l]))
  const a = lire(courante)
  const b = lire(avant)
  const kg = []
  const autres = []
  for (const cle of new Set([...a.keys(), ...b.keys()])) {
    const x = a.get(cle)
    const y = b.get(cle)
    const avecRendement = !(x && y) || (rendementConnu(x) && rendementConnu(y))
    const source = x?.culture_id ? { id: x.culture_id, annee } : y?.culture_id ? { id: y.culture_id, annee: anneeAvant } : null
    const ligne = {
      cle, nom: nomDe(x ?? y), culture: (x ?? y).culture, variete: (x ?? y).variete ?? '', bilan: source,
      avant: cellule(y, { avecRendement }), courante: cellule(x, { avecRendement }),
    }
    const pese = (x?.kg ?? 0) > 0 || (y?.kg ?? 0) > 0
    // `valeurs` : ce que le tri compare (kilos d'une ligne pesée, quantité comptée sinon).
    const valeur = (l) => (!l ? null : pese ? l.kg ?? 0 : (l.autres ?? []).reduce((n, q) => n + q.quantite, 0))
    ;(pese ? kg : autres).push({ ...ligne, poids: x?.kg ?? 0, valeurs: { avant: valeur(y), courante: valeur(x) } })
  }
  const ordre = (p, q) => q.poids - p.poids || p.nom.localeCompare(q.nom, 'fr')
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
