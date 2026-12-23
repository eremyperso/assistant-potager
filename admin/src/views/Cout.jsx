import { useCallback, useMemo, useState } from 'react'
import { AlertTriangle } from 'lucide-react'
import Avis from '../components/Avis.jsx'
import CadreVue from '../components/CadreVue.jsx'
import CarteGraphique from '../components/CarteGraphique.jsx'
import Carte from '../components/Carte.jsx'
import ChiffresCles from '../components/ChiffresCles.jsx'
import GabaritAnalyse, { Paire } from '../components/GabaritAnalyse.jsx'
import Segments from '../components/Segments.jsx'
import TableauDonnees from '../components/TableauDonnees.jsx'
import { useDonnees } from '../hooks/useDonnees.js'
import { titreSansAppel } from '../lib/periode.js'
import { versParametresApi } from '../lib/filtres.js'
import { euro } from '../lib/format.js'
import { NOTE_MEDIANE_P95 } from '../lib/vocabulaire.js'
import {
  COLONNES_ECHANGES, COLONNES_POTAGERS, DEFINITION_ACTIF, DIMENSIONS_COUT, MENTION_TARIF, aucunCout,
  avertissementNonChiffres, chiffresCles, garderPrix, lignesEchanges, lignesPotagers, lirePrix, lirePrixGarde,
  marge, modeleGraphiqueCout, texteGrille,
} from '../lib/cout.js'

const RACINE = '/admin/pilotage'

/** Les trois lectures de la vue, en parallèle. Aucune addition ici : ce que l'écran montre est ce que
 *  rendent `cout`, `series` et `ventilation` [US-313]. */
async function lire(client, parametres, dimension) {
  const [cout, serie, potagers] = await Promise.all([
    client.appeler(`${RACINE}/cout`, parametres),
    client.appeler(`${RACINE}/series`, { ...parametres, mesure: 'cout_micro_eur', dimension }),
    client.appeler(`${RACINE}/ventilation`, { ...parametres, dimension: 'potager', mesure: 'cout_micro_eur', limite: 10 }),
  ])
  return { cout, serie, potagers, dimension }
}

export default function Cout({ client, filtres, declencheur, signalerMaj, surFiltres }) {
  const [dimension, setDimension] = useState('modele')
  const parametres = useMemo(() => versParametresApi(filtres), [filtres])
  const charger = useCallback(() => lire(client, parametres, dimension), [client, parametres, dimension])
  const etat = useDonnees(charger, {
    // Changer « Ventiler par » ne vide pas l'écran : le graphique garde sa ventilation jusqu'à la réponse.
    cle: JSON.stringify(parametres), periode: filtres.periode, declencheur, surMiseAJour: signalerMaj,
  })

  return (
    <CadreVue {...etat} periode={filtres.periode}>
      {() => {
        const { cout, serie, potagers, dimension: lue } = etat.donnees
        const vide = cout.appels === 0
        const graphique = modeleGraphiqueCout(serie, lue)
        const dimensionLibelle = DIMENSIONS_COUT.find((d) => d.id === lue)?.libelle.toLowerCase()
        const horaire = serie.pas === 'heure'
        const titre = `Coût par ${horaire ? 'heure' : 'jour'}`
        const avertissement = avertissementNonChiffres(cout)
        return (
          <GabaritAnalyse filtres={filtres} surFiltres={surFiltres}
            lecture={{ mention: MENTION_TARIF.replace(/\.$/, ''), notes: [DEFINITION_ACTIF, NOTE_MEDIANE_P95, `${texteGrille(cout)}.`] }}
            alerte={avertissement ? (
              <Avis Icone={AlertTriangle} titre={avertissement.titre}>
                {avertissement.detail}{' '}
                Modèles concernés : <span className="font-mono text-[12.5px]">{avertissement.modeles.map((m) => m.texte).join(', ')}</span>.
              </Avis>
            ) : null}
            chiffres={(
              <ChiffresCles chiffres={chiffresCles(cout).map((c) => ({ ...c, vide: vide && c.id !== 'mois' && c.id !== 'projection' }))} />
            )}
            graphique={(
              <CarteGraphique
                titre={titre}
                actions={<Segments visible libelle="Ventiler par" choix={DIMENSIONS_COUT} valeur={dimension} surChoix={setDimension} />}
                modele={graphique} titreAccessible={`${titre}, ventilé par ${dimensionLibelle}`}
                formatValeur={euro} formatAxe={euro}
                vide={vide || aucunCout(serie)}
                titreVide={vide ? titreSansAppel(filtres.periode) : 'Aucun appel chiffré'}
                messageVide={vide ? undefined : 'Les appels de la période ne sont pas dans la grille tarifaire.'}
              />
            )}
            tableaux={vide ? null : (
              <>
                <TableauDonnees titre="Coût d'un échange" sousTitre="Tous les appels d'une même réponse, par canal"
                  premiereColonne="Canal" colonnes={COLONNES_ECHANGES} lignes={lignesEchanges(cout)}
                  messageVide="Aucun échange sur la période." />
                <Paire>
                  <TableauDonnees titre="Les 10 potagers les plus coûteux"
                    premiereColonne="Potager" colonnes={COLONNES_POTAGERS} lignes={lignesPotagers(potagers)} />
                  <CarteMarge cout={cout} />
                </Paire>
              </>
            )}
          />
        )
      }}
    </CadreVue>
  )
}

/** [CA6] Le prix d'abonnement envisagé : gardé sur l'appareil, jamais envoyé ni enregistré. */
function CarteMarge({ cout }) {
  const stockage = typeof window !== 'undefined' ? window.localStorage : null
  const [texte, setTexte] = useState(() => (stockage ? lirePrixGarde(stockage) : ''))
  const prix = lirePrix(texte)
  const resultat = useMemo(() => marge(prix, cout.par_jardinier), [prix, cout.par_jardinier])
  const surSaisie = (e) => { setTexte(e.target.value); if (stockage) garderPrix(stockage, e.target.value) }
  const illisible = texte.trim() !== '' && prix === null

  return (
    <Carte titre="Marge d'un abonnement" sousTitre="Le prix saisi reste sur cet appareil.">
      <label className="flex flex-wrap items-center gap-2 text-[13px] text-txt">
        <span className="font-semibold">Prix d'abonnement mensuel envisagé</span>
        <span className="flex items-center gap-1.5">
          <input type="text" inputMode="decimal" value={texte} onChange={surSaisie} placeholder="3,00" aria-invalid={illisible}
            className="min-h-[38px] w-24 rounded-[10px] border border-border bg-card px-2.5 text-right text-[14px] font-semibold tabular-nums text-txt placeholder:font-normal placeholder:text-txt2" />
          <span aria-hidden="true">€ / mois</span>
        </span>
      </label>
      {illisible ? <p role="alert" className="mt-1.5 text-xs font-semibold text-[color:var(--ecart-defavorable)]">Prix illisible : écrivez un montant, par exemple 3 ou 2,50.</p> : null}

      {cout.par_jardinier.nb === 0 ? (
        <p className="mt-2.5 text-[13px] text-txt2">Aucun jardinier actif sur la période : pas de marge à calculer.</p>
      ) : resultat ? (
        <>
          <dl className="mt-3 grid gap-2.5 @sm:grid-cols-2 tabular-nums">
            <LigneMarge titre="Jardinier actif médian" ligne={resultat.mediane} />
            <LigneMarge titre="Jardinier au P95" ligne={resultat.p95} />
          </dl>
          <p className="mt-2.5 text-xs text-txt2">Coût d'un jardinier actif ramené à 30 jours.</p>
        </>
      ) : null}
    </Carte>
  )
}

function LigneMarge({ titre, ligne }) {
  if (!ligne) return <div className="rounded-xl bg-card-alt px-3 py-2.5 text-[13px] text-txt2">{titre} : non chiffré</div>
  return (
    <div className="rounded-xl bg-card-alt px-3 py-2.5">
      <dt className="text-xs text-txt2">{titre}</dt>
      <dd className="mt-0.5 text-xl font-bold text-txt">
        {ligne.texte}
        <small className={`ml-2 text-xs font-bold ${ligne.positive ? 'text-brand-text' : 'text-[color:var(--ecart-defavorable)]'}`}>{ligne.positive ? 'marge' : 'perte'}</small>
      </dd>
      <dd className="text-xs text-txt2">coût mensuel {ligne.cout}</dd>
    </div>
  )
}
