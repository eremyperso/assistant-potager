import { useCallback, useMemo, useState } from 'react'
import CadreVue from '../components/CadreVue.jsx'
import Carte from '../components/Carte.jsx'
import CarteGraphique from '../components/CarteGraphique.jsx'
import GabaritAnalyse from '../components/GabaritAnalyse.jsx'
import TableauDonnees from '../components/TableauDonnees.jsx'
import { useDonnees } from '../hooks/useDonnees.js'
import { versParametresApi } from '../lib/filtres.js'
import { titreSansAppel } from '../lib/periode.js'
import { NOTE_MEDIANE_P95, NOTE_TYPES } from '../lib/vocabulaire.js'
import {
  COLONNES_VERSION_CANAL, COLONNES_VERSION_TYPE, CONSEIL_MESURE, TYPE_PAR_DEFAUT, comparer, libelleVersion,
  lignesVersionCanal, lignesVersionType, modeleCourbe, noteEchantillon, periodeSansAppel, typesDisponibles, versionsParDefaut,
} from '../lib/derives.js'

const RACINE = '/admin/pilotage'

export default function Derives({ client, filtres, declencheur, signalerMaj, surFiltres }) {
  const [type, setType] = useState(TYPE_PAR_DEFAUT)
  const parametres = useMemo(() => ({ ...versParametresApi(filtres), type_courbe: type }), [filtres, type])
  const charger = useCallback(() => client.appeler(`${RACINE}/derives`, parametres), [client, parametres])
  const etat = useDonnees(charger, {
    // Changer de type ne vide pas l'écran : la courbe garde son titre (le type qu'elle montre) jusqu'à la réponse.
    cle: JSON.stringify(versParametresApi(filtres)), periode: filtres.periode, declencheur, surMiseAJour: signalerMaj,
  })

  return (
    <CadreVue {...etat} periode={filtres.periode}>
      {() => {
        const derives = etat.donnees
        const vide = periodeSansAppel(derives)
        const courbe = modeleCourbe(derives)
        const enMesure = filtres.provenance.length === 1 && filtres.provenance[0] === 'mesure'
        const faible = noteEchantillon(derives)
        return (
          // La comparaison tient la place des chiffres clés : c'est la réponse que la vue donne en premier.
          <GabaritAnalyse filtres={filtres} surFiltres={surFiltres}
            lecture={{
              action: enMesure ? null : { libelle: 'Comparer sur les mesures', surClic: () => surFiltres({ ...filtres, provenance: ['mesure'] }) },
              notes: [CONSEIL_MESURE, faible, NOTE_MEDIANE_P95, NOTE_TYPES],
            }}
            chiffres={vide ? null : <Comparaison derives={derives} type={type} surType={setType} />}
            graphique={<CarteGraphique
              titre="Jetons d'entrée par appel, jour après jour"
              sousTitre={`Médiane du type « ${derives.courbe.appel_type} » · un repère à la première apparition de chaque version${courbe.joursSansMesure ? ' · « — » : aucun appel mesuré ce jour-là' : ''}`}
              modele={courbe.modele} reperes={courbe.reperes}
              titreAccessible={`Médiane des jetons d'entrée par appel, type ${derives.courbe.appel_type}`}
              vide={vide || courbe.sansAppel} titreVide={vide ? titreSansAppel(filtres.periode) : `Aucun appel « ${derives.courbe.appel_type} » mesuré`}
              messageVide="La courbe se dessinera dès qu'un appel réussi de ce type sera mesuré."
            />}
            tableaux={vide ? null : (
              <>
                <TableauDonnees titre="Par version et par type d'appel" sousTitre="Appels réussis, versions les plus récentes" grouper noteFaible={faible}
                  premiereColonne="Version" colonnes={COLONNES_VERSION_TYPE} lignes={lignesVersionType(derives)} />
                <TableauDonnees titre="Par version et par canal : ce que coûte un échange"
                  sousTitre="Un échange = tous les appels d'une même réponse, échecs compris" grouper noteFaible={faible}
                  premiereColonne="Version" colonnes={COLONNES_VERSION_CANAL} lignes={lignesVersionCanal(derives)} messageVide="Aucun échange sur la période." />
              </>
            )}
          />
        )
      }}
    </CadreVue>
  )
}

/** Un numéro de version s'écrit à chasse fixe, comme dans les tableaux ; « avant suivi des versions » est une phrase. */
const Version = ({ version }) => (version === null ? libelleVersion(version) : <code className="font-mono">{libelleVersion(version)}</code>)

const SELECT = 'min-h-[38px] rounded-[10px] border border-border bg-card px-2.5 text-[13px] font-semibold text-txt'

function SelectVersion({ libelle, versions, valeur, surChange }) {
  return (
    <label className="flex flex-col gap-1 text-xs text-txt2">
      <span className="font-semibold">{libelle}</span>
      <select className={SELECT} value={valeur === null ? '__aucune__' : valeur ?? ''}
        onChange={(e) => surChange(e.target.value === '__aucune__' ? null : e.target.value)}>
        {versions.map((v) => <option key={String(v)} value={v === null ? '__aucune__' : v}>{libelleVersion(v)}</option>)}
      </select>
    </label>
  )
}

/** [CA4, CA5] Deux versions côte à côte, l'écart en pourcentage, mis en évidence au-delà de 20 %. Le type d'appel choisi ici
 *  vaut aussi pour la courbe : un seul réglage pour les deux. */
function Comparaison({ derives, type, surType }) {
  const [choix, setChoix] = useState(null)
  const types = typesDisponibles(derives)
  const versions = derives.versions
  const defaut = useMemo(() => versionsParDefaut(derives, type), [derives, type])
  const a = choix?.a ?? defaut?.a
  const b = choix?.b ?? defaut?.b
  const comparable = versions.length >= 2
  const resultat = comparable && a !== undefined && b !== undefined ? comparer(derives, a, b, type) : null

  return (
    <Carte titre="Comparer deux versions"
      sousTitre={comparable ? `Écart mis en évidence au-delà de ${Math.round(derives.seuil_ecart * 100)} %` : null}>
      <div className="mb-3 grid grid-cols-1 gap-2.5 tab:grid-cols-3">
        {comparable ? (
          <>
            <SelectVersion libelle="Version de référence" versions={versions} valeur={a} surChange={(v) => setChoix({ a: v, b })} />
            <SelectVersion libelle="Version comparée" versions={versions} valeur={b} surChange={(v) => setChoix({ a, b: v })} />
          </>
        ) : null}
        <label className="flex flex-col gap-1 text-xs text-txt2">
          <span className="font-semibold">Type d'appel</span>
          <select className={SELECT} value={type} onChange={(e) => { surType(e.target.value); setChoix(null) }}>
            {types.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </label>
      </div>
      {!comparable ? (
        <p className="text-[13px] text-txt2">Une seule version sur la période : rien à comparer. Élargissez la période.</p>
      ) : resultat === null || resultat.sansDonnees ? (
        <p className="text-[13px] text-txt2">Aucun appel « {type} » mesuré pour l'une de ces versions.</p>
      ) : (
        <>
          {resultat.toutesFaibles ? <p className="mb-2 text-[13px] text-txt">Échantillon faible sur toutes les lignes (moins de {derives.seuil_echantillon} appels ou échanges) : écarts donnés à titre indicatif.</p> : null}
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-[13px] tabular-nums">
              <thead>
                <tr>
                  <th scope="col" className="border-b border-border px-2 py-1.5 text-left text-[11.5px] font-bold text-txt2">Indicateur</th>
                  <th scope="col" className="border-b border-border px-2 py-1.5 text-right text-[11.5px] font-bold text-txt2"><Version version={a} /></th>
                  <th scope="col" className="border-b border-border px-2 py-1.5 text-right text-[11.5px] font-bold text-txt2"><Version version={b} /></th>
                  <th scope="col" className="border-b border-border px-2 py-1.5 text-right text-[11.5px] font-bold text-txt2">Écart</th>
                </tr>
              </thead>
              <tbody>
                {resultat.lignes.map((l) => (
                  <tr key={l.id} className={`[&:last-child>*]:border-b-0 ${l.enEvidence ? 'bg-card-alt' : ''}`}>
                    <th scope="row" className="border-b border-border-soft px-2 py-2 text-left font-normal text-txt">{l.libelle}</th>
                    <td className="border-b border-border-soft px-2 py-2 text-right">{l.a}</td>
                    <td className="border-b border-border-soft px-2 py-2 text-right">{l.b}</td>
                    <td className="border-b border-border-soft px-2 py-2 text-right">
                      {l.faible ? (
                        <span className="text-txt2">{l.ecart.texte}{resultat.toutesFaibles ? null : <><b aria-hidden="true">*</b><span className="sr-only"> (échantillon faible)</span></>}</span>
                      ) : (
                        <b className={l.enEvidence ? (l.ecart.jugement === 'favorable' ? 'text-brand-text' : 'text-[color:var(--ecart-defavorable)]') : 'font-semibold text-txt2'}>
                          {l.ecart.texte}
                          {l.enEvidence ? <em className="ml-1.5 font-bold not-italic">· {l.ecart.jugement === 'favorable' ? 'favorable' : 'défavorable'}</em> : null}
                        </b>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!resultat.toutesFaibles && resultat.lignes.some((l) => l.faible) ? <p className="mt-2 text-xs text-txt2">* {noteEchantillon(derives)}</p> : null}
        </>
      )}
    </Carte>
  )
}
