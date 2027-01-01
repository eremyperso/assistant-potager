import { Component } from 'react'
import { AlertTriangle } from 'lucide-react'
import Avis from './Avis.jsx'

/**
 * Une vue qui plante ne vide pas l'écran : la navigation reste, et la vue dit quoi faire. Changer `cle`
 * (autre vue, autres filtres, « Rafraîchir ») retente l'affichage.
 */
export default class GardeFou extends Component {
  state = { erreur: null }

  static getDerivedStateFromError(erreur) { return { erreur } }

  componentDidUpdate(avant) {
    if (this.state.erreur && avant.cle !== this.props.cle) this.setState({ erreur: null })
  }

  render() {
    if (!this.state.erreur) return this.props.children
    return (
      <Avis role="alert" Icone={AlertTriangle} titre="Cette vue n'a pas pu s'afficher">
        Les données reçues ne sont pas celles attendues. Rafraîchissez, ou ouvrez une autre vue. Détail : {String(this.state.erreur.message)}
      </Avis>
    )
  }
}
