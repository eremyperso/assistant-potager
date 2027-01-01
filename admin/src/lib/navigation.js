// Les six vues de l'application [US-311 / CA4]. Les six sont livrées (US-312 à US-316, US-319) ;
// `VueEnAttente` annonce l'US d'une vue qui ne le serait pas encore.
// La vue courante vit dans le fragment (#/cout), les filtres dans la requête : les deux se
// copient avec l'adresse.
//
// libelleLong : le nom complet, dans le bandeau (≥ 900 px) ; court : celui de la barre basse.

export const VUES = [
  { id: 'consommation', libelle: 'Consommation', libelleLong: 'Consommation', court: 'Conso', us: 'US-312' },
  { id: 'cout', libelle: 'Coût', libelleLong: 'Coût', court: 'Coût', us: 'US-313' },
  { id: 'fiabilite', libelle: 'Fiabilité', libelleLong: 'Fiabilité', court: 'Fiabilité', us: 'US-314' },
  { id: 'derives', libelle: 'Dérives', libelleLong: 'Dérives', court: 'Dérives', us: 'US-315' },
  { id: 'potagers', libelle: 'Potagers', libelleLong: 'Potagers et jardiniers', court: 'Potagers', us: 'US-319' },
  { id: 'seuils', libelle: 'Seuils', libelleLong: 'Seuils', court: 'Seuils', us: 'US-316' },
]
export const VUE_DEFAUT = 'consommation'

/**
 * Le lieu ouvert : `#/cout`, et dans « Potagers et jardiniers » la liste et la fiche : `#/potagers/12`,
 * `#/potagers/jardiniers`, `#/potagers/jardiniers/7`. Un numéro, jamais un nom ni une adresse e-mail.
 * Ce qui n'est pas reconnu retombe sur la liste, ou sur la vue par défaut.
 */
export function lieuDepuisFragment(fragment) {
  const [id, ...reste] = String(fragment || '').replace(/^#\/?/, '').split('?')[0].split('/')
  const vue = VUES.some((v) => v.id === id) ? id : VUE_DEFAUT
  if (vue !== 'potagers') return { vue, onglet: null, id: null }
  const jardiniers = reste[0] === 'jardiniers'
  const numero = jardiniers ? reste[1] : reste[0]
  return { vue, onglet: jardiniers ? 'utilisateurs' : 'potagers', id: /^\d{1,15}$/.test(numero || '') ? Number(numero) : null }
}

export const vueDepuisFragment = (fragment) => lieuDepuisFragment(fragment).vue

export function versFragment({ vue, onglet = null, id = null }) {
  if (vue !== 'potagers') return `#/${vue}`
  return ['#', vue, onglet === 'utilisateurs' ? 'jardiniers' : null, id].filter((x) => x !== null).join('/')
}

export const vue = (id) => VUES.find((v) => v.id === id) || VUES[0]
