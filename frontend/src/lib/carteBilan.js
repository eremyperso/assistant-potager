// [US-369] La carte bilan d'une culture de saison : ce que la carte écrit, sans le moindre calcul de chiffre.
//
// Tout ce qui est compté (kg, pieds, rendement, durées, entonnoir de pépinière) vient de
// `GET /saisons/{annee}/cultures/{id}` (US-367) ; ce module ne fait qu'ÉCRIRE : la frise, l'entonnoir, la
// récolte, les durées, et les données manquantes ou devinées dites en clair (CA5). Pièces et bottes ne sont
// jamais converties en kg (US-036, INC-008).
import {
  STATUT_A_CLORE, STATUT_EN_COURS, STATUT_VIVACE, STATUT_TERMINEE, jourCourt, kgEnTexte, autreEnTexte,
} from './saisonVue.js'

const virgule = (n) => String(n).replace('.', ',')
const arrondi = (v, d) => Math.round(v * 10 ** d) / 10 ** d
const pluriel = (n, un, plusieurs) => (n > 1 ? plusieurs : un)

const LIBELLE_STATUT = Object.freeze({
  [STATUT_A_CLORE]: 'À clore', [STATUT_EN_COURS]: 'En cours', [STATUT_VIVACE]: 'Vivace', [STATUT_TERMINEE]: 'Terminée',
})
export const libelleDuStatut = (statut) => LIBELLE_STATUT[statut] ?? ''

const capitaliser = (t) => (t ? t.charAt(0).toUpperCase() + t.slice(1) : '')

// ── CA1 : l'en-tête ─────────────────────────────────────────────────────────────────────────

/** « Pâtisson · année 2024 » : la culture et sa variété. */
export const titreDeCarte = (c) => [capitaliser(c?.culture ?? ''), c?.variete].filter(Boolean).join(' · ')

/** Le numéro du lot d'où vient la culture, s'il y en a un (« Lot n° 11 ›» est un lien vers sa fiche). */
export const numeroDeLot = (c) => c?.pepiniere?.numero_lot ?? c?.origine?.numero_lot ?? null
export const libelleDuLot = (c) => (numeroDeLot(c) != null ? `Lot n° ${numeroDeLot(c)}` : null)

/** La parcelle, puis le statut : la ligne sous le titre. */
export function enteteDeCarte(c) {
  return {
    titre: titreDeCarte(c),
    parcelle: c?.parcelle ?? null,
    lot: libelleDuLot(c),
    numeroLot: numeroDeLot(c),
    statut: c?.statut ?? null,
    statutLibelle: libelleDuStatut(c?.statut),
  }
}

// ── CA2 : la frise des étapes datées ────────────────────────────────────────────────────────

const etapeValidee = (c, code) => (c?.etapes?.etapes ?? []).find((e) => e.code === code && e.statut === 'validee' && e.date) ?? null

/**
 * Semé, Planté, 1re récolte, Terminé : seulement ce qui est daté. Lues dans les étapes validées (US-320) ;
 * le jour du semis d'un lot est celui de l'origine, une étape prévue ou non notée n'est jamais écrite comme faite.
 */
export function friseDeBilan(c) {
  const annee = null
  const semis = c?.origine?.date_semis ?? etapeValidee(c, 'semee')?.date ?? null
  const plantee = etapeValidee(c, 'plantee')?.date ?? c?.origine?.date_plantation ?? null
  const recolte = c?.recolte?.premiere ?? etapeValidee(c, 'en_recolte')?.date ?? null
  const fin = c?.fin_notee ? c?.fin : (etapeValidee(c, 'terminee')?.date ?? null)
  const etapes = [
    { cle: 'semee', nom: 'Semé', iso: semis },
    { cle: 'plantee', nom: 'Planté', iso: plantee },
    { cle: 'en_recolte', nom: '1re récolte', iso: recolte },
    { cle: 'terminee', nom: 'Terminé', iso: fin },
  ]
  return etapes.filter((e) => e.iso).map((e) => ({ ...e, date: jourCourt(e.iso, annee) }))
}

/** L'origine d'une culture qui ne vient pas d'un lot : « Achat · 2 plants », « Semis direct ». */
export function origineEnTexte(c) {
  const type = c?.origine?.type
  if (type === 'semis_direct') return 'Semis direct'
  if (type === 'plant_achete') {
    const n = c?.en_terre?.pieds_plantes
    return n ? `Achat · ${n} ${pluriel(n, 'plant', 'plants')}` : 'Plant acheté'
  }
  return '—'
}

/**
 * « Son parcours » : les étapes de la maquette, dans l'ordre, chacune avec sa date ; une étape qui doit exister mais
 * qu'on n'a pas notée est gardée, sans date, avec ce qui la dit (« non notée », « fin non notée »).
 * Semé : seulement s'il est daté (un plant acheté n'a pas de semis) ; Planté : jamais pour un semis direct.
 */
export function parcoursDeBilan(c) {
  const datees = new Map(friseDeBilan(c).map((e) => [e.cle, e]))
  const direct = c?.origine?.type === 'semis_direct'
  const voulues = [
    ['semee', 'Semé', datees.has('semee')],
    ['plantee', 'Planté', !direct],
    ['en_recolte', '1re récolte', true],
    ['terminee', 'Terminé', true],
  ]
  return voulues.filter(([, , garde]) => garde).map(([cle, nom]) => {
    const e = datees.get(cle)
    return e ? { ...e, note: null } : { cle, nom, iso: null, date: null, note: cle === 'terminee' ? 'fin non notée' : 'non notée' }
  })
}

/** La frise lue d'une traite : « Semé 1 avr. — Planté 6 juin — 1re récolte 14 août — Terminé 13 déc. ». */
export const friseEnTexte = (c) => friseDeBilan(c).map((e) => `${e.nom} ${e.date}`).join(' — ')

// ── CA3 : l'entonnoir de pépinière ──────────────────────────────────────────────────────────

const noms = (n, un, plusieurs) => `${n} ${pluriel(n, un, plusieurs)}`

/** « 4 ici, 3 parcelle 17 » : où les plants du lot sont partis. */
function repartition(p) {
  const ici = p.plantes_ici ?? 0
  const parts = ici ? [`${ici} ici`] : []
  const ailleurs = (p.ailleurs ?? []).filter((a) => a.pieds || a.parcelle)
  for (const a of ailleurs) parts.push(`${a.pieds ?? '?'} ${a.parcelle ?? 'ailleurs'}`)
  const dit = (p.ailleurs ?? []).reduce((n, a) => n + (a.pieds ?? 0), 0)
  if (!ailleurs.length && p.plantes_ailleurs) parts.push(`${p.plantes_ailleurs} ailleurs`)
  else if (p.plantes_ailleurs > dit && ailleurs.length) parts.push(`${p.plantes_ailleurs - dit} ailleurs`)
  return parts.join(', ')
}

/**
 * L'entonnoir d'une culture issue d'un lot : graines → godets → plantés → perdus en pépinière. `null` pour un
 * semis direct ou un plant acheté (aucune pépinière), et un maillon non chiffré n'est pas écrit.
 */
export function entonnoir(c) {
  const p = c?.pepiniere
  if (!p) return null
  const etapes = []
  if (p.graines_semees != null) etapes.push(noms(p.graines_semees, 'graine', 'graines'))
  if (p.godets != null) etapes.push(noms(p.godets, 'godet', 'godets'))
  const plantes = (p.plantes_ici ?? 0) + (p.plantes_ailleurs ?? 0)
  if (plantes) {
    const detail = repartition(p)
    etapes.push(`${noms(plantes, 'planté', 'plantés')}${(p.plantes_ailleurs ?? 0) > 0 && detail ? ` (${detail})` : ''}`)
  }
  if (p.perdus) etapes.push(`${p.perdus} ${pluriel(p.perdus, "perdu", "perdus")} en pépinière`)
  return etapes.length ? { lot: libelleDuLot(c), etapes, texte: etapes.join(' → ') } : null
}

// ── CA4 : la récolte ────────────────────────────────────────────────────────────────────────

/** « 2 kg » et les pièces ou bottes à part (« 2 kg · 9 bottes ») ; `''` sans récolte. */
export function quantiteRecoltee(c) {
  const r = c?.recolte ?? {}
  const parts = []
  if (r.kg > 0) parts.push(kgEnTexte(r.kg))
  for (const a of r.autres ?? []) if (a.quantite > 0) parts.push(autreEnTexte(a))
  return parts.join(' · ')
}

/** Le rendement quand le dénominateur est connu : par pied, par mètre de rang, par m². Sinon `''`. */
export function rendementDeCarte(c) {
  const r = c?.rendement ?? {}
  const dit = (v) => virgule(arrondi(v, 2))
  if (r.kg_par_pied != null) return `${dit(r.kg_par_pied)} kg par pied`
  if (r.kg_par_metre_rang != null) return `${dit(r.kg_par_metre_rang)} kg par mètre de rang`
  if (r.kg_par_m2 != null) return `${dit(r.kg_par_m2)} kg par m²`
  return ''
}

/** « 2 kg · 1 récolte · 0,5 kg par pied », ou « Aucune récolte notée ». */
/** La récolte en trois morceaux, pour la carte : la quantité, le nombre de récoltes, le rendement. */
export function recolteEnTexte(c) {
  const n = c?.recolte?.nb_recoltes ?? 0
  return { quantite: quantiteRecoltee(c), recoltes: n ? `${n} ${pluriel(n, 'récolte', 'récoltes')}` : '', rendement: rendementDeCarte(c),
    avecKgEtAutres: (c?.recolte?.kg ?? 0) > 0 && (c?.recolte?.autres ?? []).some((a) => a.quantite > 0) }
}

export function ligneDeRecolte(c) {
  const quantite = quantiteRecoltee(c)
  const n = c?.recolte?.nb_recoltes ?? 0
  if (!quantite && !n) return 'Aucune récolte notée'
  return [quantite, n ? `${n} ${pluriel(n, 'récolte', 'récoltes')}` : '', rendementDeCarte(c)].filter(Boolean).join(' · ')
}

/**
 * Les durées, depuis la plantation (plant ou lot) ou depuis le semis (semis direct) : « 69 jours de la plantation
 * à la 1re récolte ». `null` pour une durée que le serveur ne donne pas.
 */
export function dureesDeCarte(c) {
  const d = c?.durees ?? {}
  const planté = c?.origine?.type !== 'semis_direct'
  const depuis = planté ? 'de la plantation' : 'du semis'
  const premiere = planté ? d.en_terre_premiere_recolte : d.origine_premiere_recolte
  const fin = planté ? d.en_terre_fin : d.origine_fin
  const jours = (n) => `${n} ${pluriel(n, 'jour', 'jours')}`
  const lignes = []
  if (premiere != null) lignes.push(`${jours(premiere)} ${depuis} à la 1re récolte`)
  if (fin != null) lignes.push(`${jours(fin)} ${depuis} à la fin`)
  return lignes
}

// ── CA5 : ce qui manque et ce qui a été deviné, dit en clair ────────────────────────────────

const MANQUE_PAR_CODE = Object.freeze({
  fin_non_notee: 'Fin non notée',
  pieds_non_notes: 'Nombre de pieds non noté',
  semis_non_chiffre: 'Quantité semée non notée',
  recolte_sans_poids: 'Récolte sans poids',
})

/**
 * Les données manquantes et les rattachements devinés, tels que le serveur les libelle (« récolte rattachée par la
 * parcelle »), la première lettre en capitale. Un libellé connu garde sa forme ; le nombre est ajouté quand il y en a.
 */
export function donneesADire(c) {
  // [US-373] Ce qu'un signal chiffré dit déjà n'est pas répété.
  const couverts = new Set((c?.signaux ?? []).flatMap((s) => s.couvre ?? []))
  return (c?.manquants ?? []).filter((m) => !couverts.has(m.code)).map((m) => {
    const base = MANQUE_PAR_CODE[m.code] ?? capitaliser(m.libelle ?? '')
    const nombre = m.nombre > 1 && !/\d/.test(base) ? ` (${m.nombre})` : ''
    return { code: m.code, texte: `${base}${nombre}`, devine: String(m.code).includes('_rattachee_') }
  })
}

/**
 * Les signaux d'US-373 (écart au calendrier, fin notée longtemps après la dernière récolte…) : l'encart ne s'affiche
 * que si le serveur en donne (`signaux`), sans rien en déduire ici.
 */
export function signauxDeCarte(c) {
  return (c?.signaux ?? [])
    .map((s) => (typeof s === 'string' ? { texte: s } : { texte: s.libelle ?? s.texte ?? '' }))
    .filter((s) => s.texte)
}

// ── CA6 : les liens ─────────────────────────────────────────────────────────────────────────

/**
 * Le Plan s'ouvre à la date de la culture seulement pour une saison PASSÉE (maquette « Au plan, à cette date ») :
 * sa dernière récolte, sinon le jour où elle est entrée en terre. Saison en cours : le Plan d'aujourd'hui.
 */
export function datePourLePlan(c, annee = null, anneeEnCours = null) {
  if (annee == null || anneeEnCours == null || annee >= anneeEnCours) return null
  return c?.recolte?.derniere ?? c?.en_terre_le ?? null
}
