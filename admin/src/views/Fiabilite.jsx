import { useCallback, useMemo, useState } from 'react'
import CadreVue from '../components/CadreVue.jsx'
import CarteGraphique from '../components/CarteGraphique.jsx'
import Carte from '../components/Carte.jsx'
import ChiffresCles from '../components/ChiffresCles.jsx'
import GabaritAnalyse from '../components/GabaritAnalyse.jsx'
import GrilleChaleur from '../components/GrilleChaleur.jsx'
import Segments from '../components/Segments.jsx'
import TableauDonnees from '../components/TableauDonnees.jsx'
import { useDonnees } from '../hooks/useDonnees.js'
import { titreSansAppel } from '../lib/periode.js'
import { versParametresApi } from '../lib/filtres.js'
import { jourBref } from '../lib/format.js'
import { NOTE_MEDIANE_P95, NOTE_TYPES, mentionComparaison } from '../lib/vocabulaire.js'
import {
  COLONNES_ECHECS, NOTE_LATENCE, chiffresCles, colonnesIssues, lignesEchecs, lignesIssues, modeleGraphiqueIssues,
  periodeSansAppel, texteLatenceEchecs, titreGrille,
} from '../lib/fiabilite.js'

const RACINE = '/admin/pilotage'

/** Deux lectures en parallèle : la fiabilité (bandeau, tableaux, grille, échecs) et la série des issues par
 *  jour. Les taux et les latences sont ceux de l'API [US-314]. */
async function lire(client, parametres) {
  const [fiabilite, serie] = await Promise.all([
    client.appeler(`${RACINE}/fiabilite`, parametres),
    client.appeler(`${RACINE}/series`, { ...parametres, mesure: 'appels', dimension: 'issue' }),
  ])
  return { fiabilite, serie }
}

export default function Fiabilite({ client, filtres, declencheur, signalerMaj, surFiltres }) {
  const parametres = useMemo(() => versParametresApi(filtres), [filtres])
  const charger = useCallback(() => lire(client, parametres), [client, parametres])
  const etat = useDonnees(charger, {
    cle: JSON.stringify(parametres), periode: filtres.periode, declencheur, surMiseAJour: signalerMaj,
  })

  return (
    <CadreVue {...etat} periode={filtres.periode}>
      {() => {
        const { fiabilite, serie } = etat.donnees
        const vide = periodeSansAppel(fiabilite)
        const precedente = `${jourBref(fiabilite.periode_precedente.depuis)} – ${jourBref(fiabilite.periode_precedente.jusqu_a)}`
        const graphique = modeleGraphiqueIssues(serie)
        const colonnes = colonnesIssues(fiabilite.par_modele, fiabilite.par_type)
        const titre = `Issues des appels par ${serie.pas === 'heure' ? 'heure' : 'jour'}`
        return (
          <GabaritAnalyse filtres={filtres} surFiltres={surFiltres}
            lecture={{
              mention: [vide ? '' : mentionComparaison(precedente), texteLatenceEchecs(fiabilite)].filter(Boolean).join(' · '),
              notes: [NOTE_LATENCE, NOTE_MEDIANE_P95, NOTE_TYPES],
            }}
            chiffres={(
              <ChiffresCles chiffres={chiffresCles(fiabilite).map((c) => ({ ...c, vide }))} periodePrecedente={precedente} />
            )}
            graphique={(
              <CarteGraphique
                titre={titre}
                modele={graphique} titreAccessible={`${titre}, empilées par issue`}
                vide={vide} titreVide={titreSansAppel(filtres.periode)}
              />
            )}
            tableaux={vide ? null : (
              <>
                <TableauDonnees titre="Par modèle" premiereColonne="Modèle"
                  colonnes={colonnes} lignes={lignesIssues(fiabilite.par_modele)} />
                <TableauDonnees titre="Par type d'appel" premiereColonne="Type d'appel"
                  colonnes={colonnes} lignes={lignesIssues(fiabilite.par_type)} />
              </>
            )}
            detail={(
              <>
                <CarteQuotas grille={fiabilite.grille_quota} />
                <TableauDonnees titre="Les 20 derniers échecs" premiereColonne="Heure" colonnes={COLONNES_ECHECS} lignes={lignesEchecs(fiabilite.derniers_echecs)}
                  messageVide="Aucun échec sur la période." />
              </>
            )}
          />
        )
      }}
    </CadreVue>
  )
}

/** [CA5] Les quotas atteints, heure × jour, un modèle à la fois. */
function CarteQuotas({ grille }) {
  const [choix, setChoix] = useState('')
  const modeles = grille.modeles
  const courant = modeles.find((m) => m.modele === choix) || modeles[0]
  return (
    <Carte titre="Quotas atteints, heure par heure" sousTitre={`7 derniers jours, ${titreGrille(grille)}`}
      actions={modeles.length > 1 ? (
        <Segments libelle="Modèle" choix={modeles.map((m) => ({ id: m.modele, libelle: String(m.modele).replace(/^mistral\//, '') }))}
          valeur={courant.modele} surChoix={setChoix} />
      ) : null}>
      {courant ? (
        <GrilleChaleur jours={grille.jours} cellules={courant.cellules} titre={`Quotas de ${courant.modele}, heure par jour`} />
      ) : (
        <p className="text-[13px] text-txt2">Aucun quota atteint.</p>
      )}
    </Carte>
  )
}
