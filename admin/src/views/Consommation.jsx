import { useCallback, useMemo, useState } from 'react'
import BlocAudio from '../components/BlocAudio.jsx'
import CadreVue from '../components/CadreVue.jsx'
import CarteGraphique from '../components/CarteGraphique.jsx'
import ChiffresCles from '../components/ChiffresCles.jsx'
import GabaritAnalyse, { Paire } from '../components/GabaritAnalyse.jsx'
import Segments from '../components/Segments.jsx'
import TableauDonnees from '../components/TableauDonnees.jsx'
import { useDonnees } from '../hooks/useDonnees.js'
import { titreSansAppel } from '../lib/periode.js'
import { versParametresApi } from '../lib/filtres.js'
import { jourBref } from '../lib/format.js'
import { NOTE_MEDIANE_P95, NOTE_TYPES, mentionComparaison } from '../lib/vocabulaire.js'
import {
  COLONNES_VENTILATION, DIMENSIONS, blocAudio, chiffresCles, modeleGraphique, periodeSansAppel, tableauGraphique,
  tableauVentilation,
} from '../lib/consommation.js'

const RACINE = '/admin/pilotage'

/** Les cinq lectures de la vue, en parallèle. Rien ici n'additionne : ce que l'écran montre est
 *  ce que rendent les routes d'agrégats [US-312 / CA10]. */
async function lire(client, parametres, dimension) {
  const [synthese, serieEntree, serieCache, parType, parModele] = await Promise.all([
    client.appeler(`${RACINE}/synthese`, parametres),
    client.appeler(`${RACINE}/series`, { ...parametres, mesure: 'jetons_entree', dimension }),
    client.appeler(`${RACINE}/series`, { ...parametres, mesure: 'jetons_cache' }),
    client.appeler(`${RACINE}/ventilation`, { ...parametres, dimension: 'appel_type', mesure: 'jetons_entree', limite: 20 }),
    client.appeler(`${RACINE}/ventilation`, { ...parametres, dimension: 'modele', mesure: 'jetons_entree', limite: 20 }),
  ])
  return { synthese, serieEntree, serieCache, parType, parModele, dimension }
}

export default function Consommation({ client, filtres, declencheur, signalerMaj, surFiltres }) {
  const [dimension, setDimension] = useState('')
  const parametres = useMemo(() => versParametresApi(filtres), [filtres])
  const charger = useCallback(() => lire(client, parametres, dimension), [client, parametres, dimension])
  const etat = useDonnees(charger, {
    // Changer « Ventiler par » ne vide pas l'écran : le graphique garde sa ventilation jusqu'à la réponse.
    cle: JSON.stringify(parametres), periode: filtres.periode, declencheur, surMiseAJour: signalerMaj,
  })

  return (
    <CadreVue {...etat} periode={filtres.periode}>
      {() => {
        const { synthese, serieEntree, serieCache, parType, parModele, dimension: lue } = etat.donnees
        const vide = periodeSansAppel(synthese)
        const graphique = modeleGraphique(serieEntree, serieCache, lue)
        const precedente = `${jourBref(synthese.periode_precedente.depuis)} – ${jourBref(synthese.periode_precedente.jusqu_a)}`
        const titre = `Jetons d'entrée par ${graphique.pas === 'heure' ? 'heure' : 'jour'}`
        const dimensionLibelle = DIMENSIONS.find((d) => d.id === lue)?.libelle.toLowerCase()
        return (
          <GabaritAnalyse filtres={filtres} surFiltres={surFiltres}
            lecture={{ mention: vide ? '' : mentionComparaison(precedente), notes: [NOTE_TYPES, NOTE_MEDIANE_P95] }}
            chiffres={<ChiffresCles chiffres={chiffresCles(synthese).map((c) => ({ ...c, vide }))} periodePrecedente={precedente} />}
            graphique={(
              <CarteGraphique
                titre={titre}
                actions={<Segments visible libelle="Ventiler par" choix={DIMENSIONS} valeur={dimension} surChoix={setDimension} />}
                modele={graphique} tableau={tableauGraphique(graphique)} titreAccessible={`${titre}, ventilés par ${dimensionLibelle}`}
                vide={vide} titreVide={titreSansAppel(filtres.periode)}
              />
            )}
            tableaux={vide ? null : (
              <>
                <TableauDonnees titre="Par type d'appel" premiereColonne="Type d'appel" {...tableauVentilation(parType)} colonnes={COLONNES_VENTILATION} />
                <Paire large>
                  <TableauDonnees titre="Par modèle" premiereColonne="Modèle" {...tableauVentilation(parModele)} colonnes={COLONNES_VENTILATION} />
                  <BlocAudio audio={blocAudio(synthese, parType)} />
                </Paire>
              </>
            )}
          />
        )
      }}
    </CadreVue>
  )
}
