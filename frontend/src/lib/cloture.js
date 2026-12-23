// [US-374] La revue de clôture : ce qui se calcule à l'écran (sélection, demande envoyée, libellés). Les cultures,
// leurs dernières dates et la date proposée viennent du serveur (`GET /saisons/cloture`).
import { jourCourt } from './saisonVue.js'

/** Tout est coché d'entrée, à la date proposée (maquette « Clôture assistée »). */
export const etatInitialDeRevue = (cultures) => Object.fromEntries(
  (cultures ?? []).map((c) => [c.id, { coche: true, date: c.date_proposee, ecartee: !!c.ecartee }]),
)

/** La date la plus ancienne que le serveur accepte : la dernière récolte, sinon la mise en terre. */
export const datePlancher = (c) => c.derniere_recolte || c.en_terre_le

/** La demande de clôture : les lignes cochées et non écartées, avec une date. */
export function demandeDeCloture(cultures, etat) {
  return (cultures ?? []).flatMap((c) => {
    const e = etat?.[c.id]
    return e?.coche && !e.ecartee && e.date ? [{ id: c.id, date: e.date }] : []
  })
}

export function libelleDuBouton(nombre) {
  if (!nombre) return 'Rien à clore'
  return nombre > 1 ? `Clore les ${nombre} cultures` : 'Clore la culture'
}

/** La phrase au-dessus du bouton : ce que la confirmation va faire. */
export function effetEnTexte(nombre) {
  if (!nombre) return 'Aucune culture ne passera en « Terminées ».'
  return `${nombre} ${nombre > 1 ? 'cultures passeront' : 'culture passera'} en « Terminées ». Les récoltes ne changent pas.`
}

/** D'où vient la date proposée : « dernière récolte le 12 oct. », « dernier geste : plantation le 10 juin ». */
export function sourceDeLaDate(c) {
  if (c.motif === 'derniere_recolte') return `dernière récolte le ${jourCourt(c.date_proposee)}`
  const geste = c.dernier_geste_libelle ? ` : ${c.dernier_geste_libelle}` : ''
  return `dernier geste${geste} le ${jourCourt(c.date_proposee)}`
}

/** Le mot qui sera écrit au carnet et sa raison. Le serveur décide (`recoltee`), l'écran le dit. */
export function motifDeFin(c) {
  if (c.recoltee) return { mot: 'Récoltée en entier', raison: 'culture récoltée d’un coup' }
  if (!c.derniere_recolte) return { mot: 'Fin de culture', raison: 'aucune récolte notée' }
  const jour = jourCourt(c.derniere_recolte)
  return { mot: 'Fin de culture', raison: c.nb_recoltes > 1 ? `récoltes multiples, la dernière le ${jour}` : `une récolte, le ${jour}` }
}

export const nomDeLigne = (c) => [`${c.culture}${c.variete ? ` ${c.variete}` : ''}`, c.parcelle].filter(Boolean).join(' · ')

/** Le titre de l'encart « après la confirmation ». */
export const resultatEnTexte = (closes) => `${closes} ${closes > 1 ? 'cultures passées' : 'culture passée'} en « Terminées »`

export const ecarteesEnTexte = (nombre) => nombre > 1
  ? `${nombre} laissées « encore en place » : elles reviendront au prochain geste.`
  : '1 laissée « encore en place » : elle reviendra au prochain geste.'

/** [CA6] La clôture s'ouvre d'elle-même une fois par potager, sur la saison en cours, à qui peut écrire. */
export const revueSpontanee = ({ revue, peutEcrire, annee, anneeEnCours }) =>
  !!(peutEcrire && annee === anneeEnCours && revue && !revue.deja_proposee && revue.cultures?.some((c) => !c.ecartee))

/** L'événement qui dit à la vue Saison qu'une clôture ou une date a changé. */
export const SAISON_MODIFIEE = 'potager:saison:modifiee'
