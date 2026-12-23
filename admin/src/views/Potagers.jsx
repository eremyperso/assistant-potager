import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { ArrowLeft } from 'lucide-react'
import CadreVue from '../components/CadreVue.jsx'
import CarteGraphique from '../components/CarteGraphique.jsx'
import ChiffresCles from '../components/ChiffresCles.jsx'
import GabaritAnalyse, { Paire } from '../components/GabaritAnalyse.jsx'
import Segments from '../components/Segments.jsx'
import TableauDonnees from '../components/TableauDonnees.jsx'
import { useDonnees } from '../hooks/useDonnees.js'
import { titreSansAppel } from '../lib/periode.js'
import { versParametresApi } from '../lib/filtres.js'
import { euro, entier } from '../lib/format.js'
import { NOTE_MEDIANE_P95, NOTE_TYPES } from '../lib/vocabulaire.js'
import {
  COLONNES_JARDINIERS, COLONNES_PARTAGE, COLONNES_POTAGERS, COLONNES_REPARTITION, DEFINITION_ACTIF, ONGLETS, TRIS,
  aucunAppel, chiffresBandeau, lignesJardiniers, lignesPartage, lignesPotagers, lignesRepartition, modeleAppels,
  modeleCout, pc, regleUsageElevee, resumeEchange, separerSansAppel, texteIssues,
} from '../lib/acteurs.js'

const RACINE = '/admin/pilotage'

/** La liste de l'onglet, ou la fiche ouverte : une seule lecture, celle de l'API [US-319]. */
async function lire(client, parametres, onglet, fiche) {
  return client.appeler(fiche ? `${RACINE}/${fiche.onglet}/${fiche.id}` : `${RACINE}/${onglet}`, parametres)
}

function Liste({ donnees, onglet, ouvrir, tri, setTri, setOnglet, deplie, setDeplie, filtres, surFiltres }) {
  const potagers = onglet === 'potagers'
  const { bandeau } = donnees
  const vide = donnees.lignes.every((l) => !l.appels)
  const { visibles, repliees } = separerSansAppel(donnees.lignes)
  const montrees = deplie ? donnees.lignes : visibles
  const nom = `${repliees > 1 ? `les ${repliees} ` : 'le '}${potagers ? 'potager' : 'jardinier'}${repliees > 1 ? 's' : ''} sans appel`
  const lignes = (potagers ? lignesPotagers(montrees, tri) : lignesJardiniers(montrees, tri))
    .map((l) => (l.automatique ? l : { ...l, surOuvrir: (x) => ouvrir({ onglet, id: x.id }) }))
  return (
    <GabaritAnalyse filtres={filtres} surFiltres={surFiltres}
      lecture={{ notes: [DEFINITION_ACTIF, regleUsageElevee(bandeau), NOTE_MEDIANE_P95] }}
      chiffres={(
        <ChiffresCles chiffres={chiffresBandeau(bandeau).map((c) => ({ ...c, vide: vide && c.id !== 'potagers' && c.id !== 'jardiniers' }))} />
      )}
      tableaux={(
        <TableauDonnees
          titre={potagers ? 'Potagers' : 'Jardiniers'}
          sousTitre={vide ? `${titreSansAppel(filtres.periode)} : tous les chiffres sont à zéro.` : null}
          actions={(
            <>
              <Segments libelle="Liste" choix={ONGLETS} valeur={onglet} surChoix={setOnglet} />
              <Segments visible libelle="Trier par" choix={TRIS} valeur={tri} surChoix={setTri} />
            </>
          )}
          premiereColonne={potagers ? 'Potager' : 'Adresse e-mail'}
          colonnes={potagers ? COLONNES_POTAGERS : COLONNES_JARDINIERS} lignes={lignes} messageVide="Aucun élément à afficher."
          pied={repliees ? (
            <button type="button" aria-expanded={deplie} onClick={() => setDeplie((d) => !d)} className="mt-1 min-h-[34px] px-2 text-[13px] font-bold text-brand-text underline-offset-2 hover:underline">
              {deplie ? 'Masquer' : 'Afficher'} {nom}
            </button>
          ) : null} />
      )}
    />
  )
}

/** Le retour à la liste : hors du cadre de lecture, donc là aussi pendant le chargement et si la fiche est introuvable.
 *  Il prend le focus à l'ouverture : la ligne cliquée n'existe plus. */
function Retour({ onglet, surRetour }) {
  const bouton = useRef(null)
  useEffect(() => { bouton.current?.focus({ preventScroll: true }) }, [])
  return (
    <button ref={bouton} type="button" onClick={surRetour} className="-mb-2 flex min-h-[38px] items-center gap-1.5 self-start text-[13px] font-bold text-brand-text underline-offset-2 hover:underline">
      <ArrowLeft size={16} aria-hidden="true" />{onglet === 'potagers' ? 'Tous les potagers' : 'Tous les jardiniers'}
    </button>
  )
}

function Fiche({ fiche, donnees, filtres, surFiltres }) {
  const potager = fiche.onglet === 'potagers'
  const entite = potager ? donnees.potager : donnees.utilisateur
  const partage = potager ? donnees.membres : donnees.potagers
  const g = donnees.graphique
  const sansAppel = aucunAppel(g)
  const echange = resumeEchange(donnees.echange)
  const chiffres = [
    { id: 'cout', libelle: 'Coût de la période', texte: euro(entite.cout_micro_eur), note: `${entier(entite.appels)} appel${entite.appels > 1 ? 's' : ''}` },
    { id: 'echange', libelle: "Coût médian d'un échange", texte: echange.texte, note: echange.note },
    { id: 'issues', libelle: "Taux d'échec", texte: pc(entite.taux_echec), note: texteIssues(donnees.issues) },
    { id: 'part', libelle: 'Part du coût de la plateforme', texte: pc(entite.part_cout) },
  ]
  return (
    <GabaritAnalyse filtres={filtres} surFiltres={surFiltres} lecture={{ notes: [NOTE_TYPES] }}
      chiffres={(
        <>
          <div>
            <h2 className="font-serif text-lg font-semibold leading-tight text-txt [overflow-wrap:anywhere]">{entite.libelle}</h2>
            <p className="mt-0.5 text-xs text-txt2">
              {potager ? `${entier(entite.membres)} membre${entite.membres > 1 ? 's' : ''}` : `${entier(entite.potagers)} potager${entite.potagers > 1 ? 's' : ''}`}
              {entite.usage_eleve ? ' · usage élevé' : ''}
            </p>
          </div>
          <ChiffresCles chiffres={chiffres} />
        </>
      )}
      graphique={sansAppel ? (
        <CarteGraphique titre="Appels par jour" modele={modeleAppels(g)} vide titreVide={titreSansAppel(filtres.periode)} />
      ) : (
        <Paire>
          <CarteGraphique titre="Coût par jour" modele={modeleCout(g)} formatValeur={euro} formatAxe={euro} />
          <CarteGraphique titre="Appels par jour" modele={modeleAppels(g)} />
        </Paire>
      )}
      tableaux={(
        <>
          <TableauDonnees titre={potager ? 'Membres et part de la consommation' : 'Potagers et part de la consommation'}
            sousTitre="Part du coût (des appels quand rien n'est chiffré)" premiereColonne={potager ? 'Adresse e-mail' : 'Potager'}
            colonnes={COLONNES_PARTAGE} lignes={lignesPartage(partage)} messageVide="Personne pour l'instant." />
          {sansAppel ? null : <Paire>
            <TableauDonnees titre="Par type d'appel" premiereColonne="Type d'appel" colonnes={COLONNES_REPARTITION} lignes={lignesRepartition(donnees.par_type)} />
            <TableauDonnees titre="Par canal" premiereColonne="Canal" colonnes={COLONNES_REPARTITION} lignes={lignesRepartition(donnees.par_canal, true)} />
          </Paire>}
        </>
      )}
    />
  )
}

export default function Potagers({ client, filtres, lieu, declencheur, signalerMaj, surFiltres, surVue }) {
  const onglet = lieu.onglet || 'potagers'
  const [tri, setTri] = useState('cout')
  const [deplie, setDeplie] = useState(false)
  // La fiche ouverte vit dans l'adresse : elle se copie, et « précédent » revient à la liste.
  const fiche = useMemo(() => (lieu.id === null ? null : { onglet, id: lieu.id }), [onglet, lieu.id])
  const derniere = useRef(null)
  const listeQuittee = useRef(null)
  const parametres = useMemo(() => versParametresApi(filtres), [filtres])
  const charger = useCallback(() => lire(client, parametres, onglet, fiche), [client, parametres, onglet, fiche])
  const etat = useDonnees(charger, {
    cle: JSON.stringify([parametres, onglet, fiche && [fiche.onglet, fiche.id]]), periode: filtres.periode, declencheur, surMiseAJour: signalerMaj,
  })
  const ouvrir = useCallback((cible) => surVue('potagers', cible), [surVue])

  // De retour sur la liste, le focus et le défilement reprennent sur la ligne quittée ; d'une liste à l'autre, sur le choix fait.
  const listeLue = !fiche && Boolean(etat.donnees?.lignes)
  useEffect(() => {
    if (fiche) { derniere.current = fiche; return }
    if (!listeLue) return
    // Juste après le clic, l'ancienne liste est encore là : on attend les données de la nouvelle.
    if (listeQuittee.current && listeQuittee.current !== etat.donnees) {
      listeQuittee.current = null
      document.querySelector('main [aria-label="Liste"] [aria-pressed="true"]')?.focus({ preventScroll: true })
    }
    if (!derniere.current) return
    const { onglet: o, id } = derniere.current
    derniere.current = null
    if (o === onglet) [...document.querySelectorAll(`main [data-ligne="${id}"]`)].find((b) => b.offsetParent)?.focus()
  }, [fiche, listeLue, onglet, etat.donnees])

  return (
    <>
      {fiche ? <Retour key={`${fiche.onglet}/${fiche.id}`} onglet={onglet} surRetour={() => ouvrir({ onglet })} /> : null}
      <CadreVue {...etat} periode={filtres.periode}>
      {() => {
        const d = etat.donnees
        const pret = fiche ? Boolean(d.potager || d.utilisateur) : Boolean(d.lignes)
        if (!pret) return <p className="py-10 text-center text-sm text-txt2" role="status">Chargement des chiffres…</p>
        const communs = { donnees: d, filtres, surFiltres }
        return fiche
          ? <Fiche {...communs} fiche={fiche} />
          : <Liste {...communs} onglet={onglet} ouvrir={ouvrir} tri={tri} setTri={setTri} deplie={deplie} setDeplie={setDeplie}
            setOnglet={(o) => { if (o === onglet) return; listeQuittee.current = d; setDeplie(false); ouvrir({ onglet: o }) }} />
      }}
      </CadreVue>
    </>
  )
}
