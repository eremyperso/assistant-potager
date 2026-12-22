import { CloudOff } from 'lucide-react'
import Avis from './Avis.jsx'
import { estVueDuJour } from '../lib/periode.js'
import { heure } from '../lib/format.js'

/** Ce qui a échoué : le serveur ne répond pas (statut 0), refuse, ou répond par une erreur. */
const titrePanne = (erreur) => (erreur.statut === 0 ? 'Serveur injoignable' : erreur.statut === 403 ? 'Accès réservé' : erreur.statut === 404 ? 'Introuvable' : 'Lecture impossible')

function Panne({ erreur }) {
  return (
    <Avis role="alert" Icone={CloudOff} titre={titrePanne(erreur)}>
      {erreur.statut === 0 ? "Aucun chiffre n'a pu être lu. Vérifiez votre connexion, puis rafraîchissez." : `${erreur.message.replace(/\.$/, '')}.${erreur.statut === 403 || erreur.statut === 404 ? '' : ' Rafraîchissez pour réessayer.'}`}
    </Avis>
  )
}

/**
 * Le cadre commun de toutes les vues : chargement, panne d'API sans valeur, dernières
 * valeurs connues avec leur heure (en gris, sans perdre en lisibilité) [US-311 / CA5, CA6]. `children()` rend le corps de la vue.
 */
export default function CadreVue({ donnees, erreur, enCours, misAJour, periode, children }) {
  if (!donnees) {
    if (erreur) return <Panne erreur={erreur} />
    return <p className="py-10 text-center text-sm text-txt2" role="status">Chargement des chiffres…</p>
  }
  const ancien = Boolean(erreur)
  const hhmm = misAJour ? heure(misAJour) : ''
  const corps = children()
  return (
    <div className="flex flex-col gap-3 tab:gap-3.5" aria-busy={enCours}>
      {ancien ? (
        <Avis role="status" Icone={CloudOff} titre={titrePanne(erreur)}>
          Voici les derniers chiffres lus, à {hhmm}.{' '}
          {estVueDuJour(periode) ? 'Nouvel essai automatique dans 1 min.' : 'Rafraîchissez pour réessayer.'}
        </Avis>
      ) : null}
      {ancien
        ? <div className="flex flex-col gap-3 grayscale tab:gap-3.5">{corps}</div>
        : corps}
    </div>
  )
}
