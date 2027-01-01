// [US-371] Les accès au bilan : ce que disent la carte du Tableau de bord, le pied de Cultures et la
// fiche commune. Aucun chiffre calculé : tout vient de `GET /saisons/{annee}` (US-367).
import { kgEnTexte } from './saisonVue.js'

const pluriel = (n, un, plusieurs) => (n > 1 ? plusieurs : un)

/** La carte « Saison » du Tableau de bord, ou `null` pour un potager sans geste dans l'année (CA1). */
export function carteSaison(synthese) {
  if (!synthese) return null
  const nb = synthese.nb_cultures ?? 0
  const kg = Number(synthese.kg_recoltes) || 0
  if (!nb && !kg) return null
  const aClore = synthese.par_statut?.a_clore ?? 0
  return {
    annee: synthese.saison,
    kg: kgEnTexte(kg),
    suite: `récoltés · ${nb} ${pluriel(nb, 'culture menée', 'cultures menées')}`,
    aClore: aClore ? `${aClore} à clore` : null,
  }
}

/** « 13 cultures terminées cette saison » (CA2), ou `null` quand il n'y en a aucune. */
export function piedDesTerminees(synthese) {
  const n = synthese?.par_statut?.terminee ?? 0
  return n ? { nombre: `${n} ${pluriel(n, 'culture terminée', 'cultures terminées')}`, suite: ' cette saison' } : null
}

/** La fiche propose « Voir le bilan » : culture terminée, à clore ou déjà récoltée (CA3). */
export const proposeLeBilan = (acces) => !!acces
  && (acces.statut === 'terminee' || acces.statut === 'a_clore' || acces.nb_recoltes > 0)
