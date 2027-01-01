import { useCallback, useEffect, useState } from 'react'
import { depuisRecherche, versRecherche } from '../lib/filtres.js'
import { lieuDepuisFragment, versFragment } from '../lib/navigation.js'

const lire = () => ({ filtres: depuisRecherche(window.location.search), lieu: lieuDepuisFragment(window.location.hash) })
const adresseDe = ({ filtres, lieu }) => `${versRecherche(filtres)}${versFragment(lieu)}`

/** Filtres (requête) et lieu — vue, liste, fiche — (fragment) lus dans l'adresse et réécrits à chaque
 *  changement [US-311 / CA4] : l'adresse se copie, se met en favori, survit au rechargement. Aller
 *  ailleurs ajoute une étape à l'historique, « précédent » y revient ; changer un filtre n'en ajoute pas. */
export function useAdresse() {
  const [adresse, setAdresse] = useState(lire)

  useEffect(() => {
    // `popstate` et `hashchange` arrivent ensemble : la même adresse ne relance pas deux lectures.
    const relire = () => setAdresse((avant) => { const suite = lire(); return adresseDe(suite) === adresseDe(avant) ? avant : suite })
    window.addEventListener('popstate', relire)
    window.addEventListener('hashchange', relire)
    return () => {
      window.removeEventListener('popstate', relire)
      window.removeEventListener('hashchange', relire)
    }
  }, [])

  const { filtres, lieu } = adresse
  const changerFiltres = useCallback((suite) => {
    const a = { lieu, filtres: typeof suite === 'function' ? suite(filtres) : suite }
    window.history.replaceState(null, '', `${window.location.pathname}${adresseDe(a)}`)
    setAdresse(a)
  }, [filtres, lieu])

  /** `cible` : `{ onglet, id }` dans « Potagers et jardiniers » ; sans elle, la vue s'ouvre sur sa liste. */
  const aller = useCallback((vue, cible = {}) => {
    const a = { filtres, lieu: { vue, onglet: cible.onglet || null, id: cible.id ?? null } }
    if (versFragment(a.lieu) === versFragment(lieu)) return
    window.history.pushState(null, '', `${window.location.pathname}${adresseDe(a)}`)
    setAdresse(a)
  }, [filtres, lieu])

  return { filtres, lieu, changerFiltres, aller }
}
