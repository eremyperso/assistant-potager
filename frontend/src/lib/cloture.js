// [US-374] La revue de clôture : ce qui se calcule à l'écran (sélection, demande envoyée, libellés). Les cultures,
// leurs dernières dates et la date proposée viennent du serveur (`GET /saisons/cloture`).
import { jourCourt } from './saisonVue.js'

/** Tout est coché d'entrée, à la date proposée, « finie » (maquette « revue des cultures à clore »). */
export const etatInitialDeRevue = (cultures) => Object.fromEntries(
  (cultures ?? []).map((c) => [c.id, { coche: true, date: c.date_proposee, recoltee: false }]),
)

/** La date la plus ancienne que le serveur accepte : la dernière récolte, sinon la mise en terre. */
export const datePlancher = (c) => c.derniere_recolte || c.en_terre_le

/** La demande de clôture : les seules lignes cochées, encore présentes, avec une date. */
export function demandeDeCloture(cultures, etat) {
  return (cultures ?? []).flatMap((c) => {
    const e = etat?.[c.id]
    return e?.coche && e.date ? [{ id: c.id, date: e.date, recoltee: !!(c.vegetative && e.recoltee) }] : []
  })
}

export function libelleDuBouton(nombre) {
  if (!nombre) return 'Rien de coché'
  return nombre > 1 ? `Clore les ${nombre}` : 'Clore la culture'
}

/** « Dernier geste le 20 sept. » et d'où vient la date proposée. */
export const dernierGesteEnTexte = (c) => `Dernier geste le ${jourCourt(c.dernier_geste)}`
export const origineDeLaDate = (c, date) => {
  if (date !== c.date_proposee) return 'date choisie'
  return c.motif === 'derniere_recolte' ? 'dernière récolte' : 'dernier geste'
}

export const nomDeLigne = (c) => [`${c.culture}${c.variete ? ` ${c.variete}` : ''}`, c.parcelle].filter(Boolean).join(' · ')

/** Ce que Gaston dit du résultat : le nombre clos, sans chiffre quand rien n'a été écrit. */
export function resultatEnTexte(closes) {
  if (!closes) return 'Rien n’a été clos.'
  return closes > 1 ? `${closes} cultures sont closes et passent en « Terminées ».` : 'La culture est close et passe en « Terminées ».'
}

/** [CA6] La clôture s'ouvre d'elle-même une fois par potager, sur la saison en cours, à qui peut écrire. */
export const revueSpontanee = ({ revue, peutEcrire, annee, anneeEnCours }) =>
  !!(peutEcrire && annee === anneeEnCours && revue && !revue.deja_proposee && revue.cultures?.length)

/** L'événement qui dit à la vue Saison qu'une clôture ou une date a changé. */
export const SAISON_MODIFIEE = 'potager:saison:modifiee'
