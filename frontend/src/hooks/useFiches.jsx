import { useCallback, useMemo } from 'react'
import { useCoquille } from '../context/CoquilleContext.jsx'
import FicheCommune from '../components/FicheCommune.jsx'
import FicheCatalogue from '../components/FicheCatalogue.jsx'
import CarteBilan from '../components/CarteBilan.jsx'
import RevueCloture from '../components/RevueCloture.jsx'
import { nomCulture } from '../lib/planDessus.js'

/**
 * [US-355 / CA1] Ouvrir une fiche : la même depuis le Tableau de bord, le Plan, Cultures, les Stocks et le Journal.
 * La fiche est UN occupant du panneau partagé (US-353) : panneau droit sur ordinateur, feuille sur mobile, un seul à
 * la fois (ouvrir Gaston ou une autre fiche remplace la précédente).
 *
 *  - `ouvrirCulture(selection)` : la fiche commune d'une culture (`{ culture, variete?, parcelleId?, parcelle?, rang? }`) ;
 *  - `ouvrirCatalogue(ligne, { enPlace })` : la fiche catalogue d'une espèce ; `enPlace` est la sélection de la
 *    culture déjà au potager, que « Ouvrir la culture en place » ouvre.
 *  - `ouvrirBilan({ annee, id, culture, variete?, parcelleId?, parcelle? })` : [US-369] la carte bilan d'une culture de
 *    saison (`id` = « série-parcelle ») ; sa « Fiche de la culture » ouvre la fiche commune ;
 *  - `fermer()`.
 */
export function useFiches() {
  const { ouvrirPanneau, fermerPanneau } = useCoquille()

  const ouvrirCulture = useCallback((selection, options = {}) => {
    if (!selection?.culture) return
    const cle = `${selection.serieId ?? ''}|${selection.parcelleId ?? ''}|${selection.culture}|${selection.variete || ''}`
    ouvrirPanneau({
      cle: 'fiche',
      commune: true,   // se referme au changement de vue (App.jsx)
      titre: nomCulture(selection.culture, null),
      contenu: <FicheCommune key={cle} selection={selection} onglet={options.onglet} />,
    })
  }, [ouvrirPanneau])

  const ouvrirCatalogue = useCallback((ligne, { enPlace = null } = {}) => {
    if (!ligne?.culture) return
    ouvrirPanneau({
      cle: 'catalogue',
      commune: true,
      titre: `Catalogue · ${ligne.nom}`,
      contenu: (
        <FicheCatalogue
          key={ligne.culture} ligne={ligne}
          onOuvrirEnPlace={enPlace ? () => ouvrirCulture(enPlace) : null}
        />
      ),
    })
  }, [ouvrirPanneau, ouvrirCulture])

  const ouvrirBilan = useCallback(({ annee, id, culture, variete = null, parcelleId = null, parcelle = null, serieId = null }) => {
    if (!id || annee == null) return
    ouvrirPanneau({
      cle: 'bilan',
      commune: true,
      titre: `Bilan · ${nomCulture(culture, variete)}`,
      contenu: (
        <CarteBilan
          key={`${annee}|${id}`} annee={annee} id={id}
        />
      ),
    })
  }, [ouvrirPanneau])

  // [US-374] La revue des cultures à clore, dans le même panneau que les fiches.
  const ouvrirRevue = useCallback(() => {
    ouvrirPanneau({ cle: 'cloture', commune: true, titre: 'Cultures à clore', contenu: <RevueCloture /> })
  }, [ouvrirPanneau])

  return useMemo(() => ({ ouvrirCulture, ouvrirCatalogue, ouvrirBilan, ouvrirRevue, fermer: fermerPanneau }), [ouvrirCulture, ouvrirCatalogue, ouvrirBilan, ouvrirRevue, fermerPanneau])
}

export default useFiches
