import { useCallback, useState } from 'react'
import { AlertTriangle, ArrowRight, CheckCircle2, Clock, Info, PauseCircle } from 'lucide-react'
import CadreVue from '../components/CadreVue.jsx'
import Carte from '../components/Carte.jsx'
import PanneauSeuil from '../components/PanneauSeuil.jsx'
import TableauDonnees from '../components/TableauDonnees.jsx'
import { useDonnees } from '../hooks/useDonnees.js'
import { COLONNES_HISTORIQUE, badgeEtat, depuis, envoisPeriodiques, libelleGravite, lignesHistorique } from '../lib/seuils.js'

const RACINE = '/admin/pilotage/seuils'
const ICONE_ETAT = { franchi: AlertTriangle, norme: CheckCircle2, nodata: Clock, inactif: PauseCircle }
const CLASSE_ETAT = {
  franchi: 'bg-red text-bg',
  norme: 'bg-brand-soft text-brand-text',
  nodata: 'bg-card-alt text-txt2',
  inactif: 'bg-transparent text-txt2 shadow-[inset_0_0_0_1px_var(--border)]',
}
const CLASSE_GRAVITE = { haute: 'bg-red-soft text-[var(--texte-rouge)]', moyenne: 'bg-amber-soft text-[var(--texte-ambre)]', basse: 'bg-card-alt text-txt2' }
const BADGE = 'inline-flex items-center gap-1 whitespace-nowrap rounded-full px-[9px] py-0.5 text-[11.5px] font-bold'
// Les vues que les alertes désignent (clés de `lib/navigation.js`).
const NOM_VUE = { consommation: 'Consommation', cout: 'Coût', fiabilite: 'Fiabilité', derives: 'Dérives' }

function Interrupteur({ actif, libelle, surBascule, desactive }) {
  return (
    <button type="button" role="switch" aria-checked={actif} aria-label={libelle} onClick={desactive ? undefined : surBascule} aria-disabled={desactive || undefined}
      className={`cible-etendue relative h-7 w-[46px] shrink-0 rounded-full aria-disabled:opacity-60 ${actif ? 'bg-brand' : 'bg-txt3'}`}>
      <span aria-hidden="true" className={`absolute top-[3px] h-[22px] w-[22px] rounded-full bg-surface shadow-[0_1px_3px_rgba(0,0,0,.25)] transition-[left] ${actif ? 'left-[21px]' : 'left-[3px]'}`} />
    </button>
  )
}

function LigneSeuil({ seuil, aValider, surBascule, surModifier, occupe }) {
  const { etat, libelle } = badgeEtat(seuil)
  const Icone = ICONE_ETAT[etat] || Clock
  const inactif = !seuil.actif
  return (
    <li className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-1.5 border-t border-border-soft px-0.5 py-3 first:border-t-0">
      <div className="col-span-full min-w-0 @md:col-span-1">
        <div className={`text-sm font-bold leading-snug [overflow-wrap:anywhere] ${inactif ? 'text-txt2' : 'text-txt'}`}>{seuil.libelle}</div>
        <div className="mt-0.5 text-[12.5px] text-txt2">
          Alerte si {seuil.regle}
          {aValider ? <span className="ml-1.5 rounded-full bg-amber-soft px-1.5 py-px text-[11px] font-bold text-[var(--texte-ambre)]">à valider</span> : null}
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-1.5">
        <span className={`${BADGE} ${CLASSE_GRAVITE[seuil.gravite]}`}>Gravité {libelleGravite(seuil.gravite)}</span>
        <span className={`${BADGE} ${CLASSE_ETAT[etat]}`}><Icone size={13} aria-hidden="true" />{libelle}</span>
      </div>
      {/* Carte large : les commandes à droite du seuil entier ; étroite : à droite des étiquettes. */}
      <div className="col-start-2 flex items-center gap-2 @md:row-span-2 @md:row-start-1">
        <button type="button" onClick={() => surModifier(seuil)} aria-label={`Modifier le seuil ${seuil.libelle}`}
          className="min-h-[34px] px-1.5 text-[12.5px] font-bold text-brand-text underline-offset-2 hover:underline">Modifier</button>
        <Interrupteur actif={seuil.actif} desactive={occupe} surBascule={() => surBascule(seuil)}
          libelle={`${seuil.libelle} : ${seuil.actif ? 'actif' : 'inactif'}`} />
      </div>
    </li>
  )
}

/** Le bloc rouge en tête, ou la ligne « aucune alerte ouverte » [maquette d'US-318]. */
function AlertesOuvertes({ alertes, maintenant, surVue }) {
  if (!alertes.length) {
    return (
      <p className="flex items-center gap-2.5 rounded-[14px] border border-border bg-card px-3.5 py-[11px] text-[13px] text-txt2">
        <CheckCircle2 size={18} className="shrink-0 text-brand" aria-hidden="true" />Aucune alerte ouverte.
      </p>
    )
  }
  return (
    <section aria-label="Alertes ouvertes" className="rounded-2xl border-[1.5px] border-red bg-red-soft px-3.5 py-3">
      <h2 className="flex items-center gap-2 font-serif text-base font-semibold leading-tight text-txt">
        <AlertTriangle size={18} className="text-red" aria-hidden="true" />
        {alertes.length} alerte{alertes.length > 1 ? 's' : ''} ouverte{alertes.length > 1 ? 's' : ''}
      </h2>
      {alertes.map((a) => (
        <div key={a.id} className="mt-2.5 rounded-xl border border-border bg-card px-3 py-2.5">
          <div className="text-sm font-bold [overflow-wrap:anywhere]">{a.libelle}</div>
          <dl className="mt-1.5 grid grid-cols-[auto_1fr] gap-x-3 gap-y-[3px] text-[12.5px] tabular-nums">
            <dt className="text-txt2">Mesuré</dt><dd className="font-bold">{a.mesure_texte}</dd>
            <dt className="text-txt2">Seuil</dt><dd className="font-bold">{a.seuil_texte}{a.reference_texte ? ` · moyenne 7 j : ${a.reference_texte}` : ''}</dd>
            <dt className="text-txt2">Depuis</dt><dd className="font-bold">{depuis(a.declenchee_le, maintenant)}</dd>
          </dl>
          {a.vue ? (
            <button type="button" onClick={() => surVue(a.vue)} className="mt-1 inline-flex min-h-7 items-center gap-1 text-[13px] font-bold text-brand-text underline-offset-2 hover:underline">
              Voir dans {NOM_VUE[a.vue] || a.vue}<ArrowRight size={14} aria-hidden="true" />
            </button>
          ) : null}
        </div>
      ))}
    </section>
  )
}

function EnvoisPeriodiques({ reglages, canaux }) {
  return (
    <Carte titre="Envois périodiques">
      <ul>
        {envoisPeriodiques(reglages, canaux).map((e) => (
          <li key={e.id} className="flex items-center justify-between gap-3 border-t border-border-soft px-0.5 py-2.5 first:border-t-0">
            <span>
              <b className="block text-sm">{e.titre}</b>
              <small className="text-xs text-txt2">{e.detail}</small>
              {e.actif && !e.canalJoignable ? <small className="block text-xs font-semibold text-[var(--texte-rouge)]">Aucun destinataire joignable sur ce canal.</small> : null}
            </span>
            <span className={`${BADGE} ${e.actif ? 'bg-brand-soft text-brand-text' : 'bg-card-alt text-txt2'}`}>
              {e.actif ? <CheckCircle2 size={13} aria-hidden="true" /> : <PauseCircle size={13} aria-hidden="true" />}{e.actif ? 'Activé' : 'Désactivé'}
            </span>
          </li>
        ))}
      </ul>
      <p className="mt-2 flex items-start gap-2 text-xs text-txt2">
        <Info size={14} className="mt-px shrink-0" aria-hidden="true" />
        <span>Réglés par la configuration du serveur (<code className="font-mono">PILOTAGE_RESUME_QUOTIDIEN</code>, <code className="font-mono">PILOTAGE_BILAN_HEBDO</code>).</span>
      </p>
    </Carte>
  )
}

export default function Seuils({ client, declencheur, signalerMaj, surVue }) {
  const [occupe, setOccupe] = useState(false)
  const [edition, setEdition] = useState(null)
  const [recharge, setRecharge] = useState(0)
  const [erreur, setErreur] = useState('')
  const charger = useCallback(() => client.appeler(RACINE), [client])
  const etat = useDonnees(charger, { cle: 'seuils', periode: 'aujourdhui', declencheur: declencheur + recharge, surMiseAJour: signalerMaj })

  const enregistrer = useCallback(async (id, corps) => {
    await client.modifier(`${RACINE}/${id}`, corps)
    setRecharge((n) => n + 1)
  }, [client])

  const basculer = useCallback(async (seuil) => {
    setOccupe(true)
    setErreur('')
    try { await enregistrer(seuil.id, { actif: !seuil.actif }) } catch (e) { setErreur(`« ${seuil.libelle} » n'a pas été modifié. ${(e.message || 'Raison inconnue').replace(/\.$/, '')}. Réessayez.`) } finally { setOccupe(false) }
  }, [enregistrer])

  return (
    <CadreVue {...etat} periode="aujourdhui">
      {() => {
        const { seuils, alertes_ouvertes: ouvertes, alertes, reglages, canaux } = etat.donnees
        const maintenant = new Date()
        const actifs = seuils.filter((s) => s.actif).length
        // « à valider » sur chaque ligne ne distingue rien quand toutes le sont : dit une fois, en tête.
        const tousAValider = seuils.length > 1 && seuils.every((s) => s.a_valider)
        const courant = edition ? seuils.find((s) => s.id === edition) : null
        return (
          <>
            <AlertesOuvertes alertes={ouvertes} maintenant={maintenant} surVue={surVue} />
            {erreur ? <p role="alert" className="rounded-xl border border-red bg-red-soft px-3 py-2 text-[13px] font-semibold text-txt">{erreur}</p> : null}

            <div className="grid gap-3 tab:gap-3.5 nav:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)] nav:items-start">
              <Carte titre="Seuils"
                sousTitre={[
                  `${actifs} actif${actifs > 1 ? 's' : ''} sur ${seuils.length}`,
                  tousAValider ? 'toutes les valeurs sont à valider' : '',
                  reglages.alertes ? 'alerte par Telegram et par e-mail' : "envois éteints (PILOTAGE_ALERTES=non) : les alertes s'affichent ici sans être envoyées",
                  'aucune alerte sous 20 appels mesurés',
                ].filter(Boolean).join(' · ')}>
                <ul>
                  {seuils.map((s) => <LigneSeuil key={s.id} seuil={s} aValider={s.a_valider && !tousAValider} occupe={occupe} surBascule={basculer} surModifier={(x) => setEdition(x.id)} />)}
                </ul>
              </Carte>

              <EnvoisPeriodiques reglages={reglages} canaux={canaux} />
            </div>

            <TableauDonnees titre="Historique des alertes" premiereColonne="Indicateur" colonnes={COLONNES_HISTORIQUE} lignes={lignesHistorique(alertes, maintenant)}
              messageVide="Aucune alerte n'a encore été déclenchée." />
            {courant ? <PanneauSeuil key={courant.id} seuil={courant} surFermer={() => setEdition(null)} surEnregistrer={enregistrer} /> : null}
          </>
        )
      }}
    </CadreVue>
  )
}

