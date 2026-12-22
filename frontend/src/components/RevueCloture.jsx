// [US-374] La revue des cultures à clore, d'après la « première revue dans Gaston » de la maquette
// « Saison - Bilan EPIC 22 » : la phrase de Gaston, une ligne cochée par culture avec sa date proposée,
// « Encore en place », puis « Clore les N » en une confirmation. Elle vit dans le panneau partagé (feuille sur
// mobile, panneau droit sur ordinateur) : conteneur `@container`, jamais un breakpoint de page.
import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import { api } from '../lib/api.js'
import { useDateRef } from '../context/AppContext.jsx'
import { usePotager } from '../context/PotagerContext.jsx'
import { useCoquille } from '../context/CoquilleContext.jsx'
import { symboleDeCulture } from '../lib/pictosCultures.js'
import {
  etatInitialDeRevue, datePlancher, demandeDeCloture, libelleDuBouton, dernierGesteEnTexte, origineDeLaDate,
  nomDeLigne, resultatEnTexte, SAISON_MODIFIEE,
} from '../lib/cloture.js'
import { VisageGaston } from './Gaston.jsx'
import LoadingSkeleton from './LoadingSkeleton.jsx'
import ApiError from './ApiError.jsx'

const FOCUS = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-brand'
const SECONDAIRE = `h-9 rounded-[10px] px-2.5 text-[12.5px] font-bold text-brand-text hover:bg-card-alt ${FOCUS}`

function Bulle({ children }) {
  return (
    <div className="flex items-start gap-2.5">
      <span aria-hidden="true" className="h-9 w-9 shrink-0 overflow-hidden rounded-full bg-brand-soft [&>svg]:block [&>svg]:h-full [&>svg]:w-full"><VisageGaston /></span>
      <p role="status" className="rounded-[14px] rounded-tl-[4px] bg-card-alt px-3 py-2 text-[13.5px] leading-snug text-txt">{children}</p>
    </div>
  )
}

function Ligne({ culture: c, etat, dateMax, onChange, onEcarter }) {
  return (
    <li className="border-t border-border px-3 py-2.5">
      <label className="flex min-h-[36px] cursor-pointer items-start gap-2.5">
        <input type="checkbox" checked={etat.coche} onChange={(e) => onChange({ coche: e.target.checked })}
          className={`mt-0.5 h-[18px] w-[18px] shrink-0 accent-[var(--brand)] ${FOCUS}`} />
        <span aria-hidden="true">{symboleDeCulture(c.culture, c.variete || '')}</span>
        <span className="min-w-0 text-[13px] text-txt">
          <b className="font-semibold">{nomDeLigne(c)}</b>
          <small className="block text-[12px] text-txt2">{dernierGesteEnTexte(c)}</small>
        </span>
      </label>
      <div className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1.5 pl-7">
        <label className="flex items-center gap-1.5 text-[12px] text-txt2">
          Fin le
          <input type="date" value={etat.date} min={datePlancher(c)} max={dateMax} onChange={(e) => onChange({ date: e.target.value })}
            aria-label={`Date de fin : ${nomDeLigne(c)}`}
            className={`h-9 rounded-[10px] border border-border bg-card px-2 text-[13px] text-txt ${FOCUS}`} />
        </label>
        <span className="text-[12px] text-txt2">({origineDeLaDate(c, etat.date)})</span>
        {c.vegetative && (
          <div role="group" aria-label={`Comment noter la fin : ${nomDeLigne(c)}`} className="inline-flex gap-0.5 rounded-[10px] bg-card-alt p-0.5">
            {[[false, 'Finie'], [true, 'Récoltée']].map(([valeur, libelle]) => (
              <button key={libelle} type="button" aria-pressed={etat.recoltee === valeur} onClick={() => onChange({ recoltee: valeur })}
                className={`h-8 rounded-[8px] px-2.5 text-[12px] font-semibold ${FOCUS} ${etat.recoltee === valeur ? 'bg-card text-brand-text shadow-sm' : 'text-txt2'}`}>
                {libelle}
              </button>
            ))}
          </div>
        )}
        <button type="button" onClick={onEcarter} className={`ml-auto ${SECONDAIRE}`}>Encore en place</button>
      </div>
    </li>
  )
}

export default function RevueCloture() {
  const { dateRef } = useDateRef()
  const { potagerId } = usePotager()
  const { fermerPanneau } = useCoquille()
  const [revue, setRevue] = useState(null)
  const [etat, setEtat] = useState({})
  const [erreur, setErreur] = useState(null)
  const [envoi, setEnvoi] = useState(false)
  const [resultat, setResultat] = useState(null)

  async function charger() {
    setErreur(null)
    try {
      const lue = await api.revueDeCloture(dateRef, potagerId)
      setRevue(lue)
      setEtat(etatInitialDeRevue(lue.cultures))
    } catch (e) { setErreur(e?.message || 'Lecture impossible') }
  }
  useEffect(() => { charger() }, [dateRef, potagerId]) // eslint-disable-line react-hooks/exhaustive-deps

  const changer = (id, partiel) => setEtat((e) => ({ ...e, [id]: { ...e[id], ...partiel } }))
  const modifie = () => window.dispatchEvent(new CustomEvent(SAISON_MODIFIEE))

  async function ecarter(c) {
    setErreur(null)
    try {
      await api.encoreEnPlace(c.id, dateRef, potagerId)
      setRevue((r) => ({ ...r, cultures: r.cultures.filter((x) => x.id !== c.id) }))
      modifie()
    } catch (e) { setErreur(e?.message || 'Impossible d’écarter cette culture') }
  }

  async function clore() {
    setEnvoi(true); setErreur(null)
    try {
      const retour = await api.cloreCultures(demandeDeCloture(revue.cultures, etat), dateRef, potagerId)
      const noms = Object.fromEntries(revue.cultures.map((c) => [c.id, nomDeLigne(c)]))
      setResultat({ closes: retour.closes.length, refus: retour.refus.map((r) => ({ ...r, nom: noms[r.id] ?? r.id })) })
      modifie()
    } catch (e) { setErreur(e?.message || 'Clôture impossible') }
    finally { setEnvoi(false) }
  }

  const cultures = revue?.cultures ?? []
  const nombre = revue ? demandeDeCloture(cultures, etat).length : 0

  return (
    <article aria-label="Cultures à clore" className="@container relative flex flex-col gap-3 px-4 pb-6 pt-4 text-txt">
      <header className="flex items-center gap-2 pr-10">
        <h2 className="font-serif text-[22px] font-bold leading-tight">Cultures à clore</h2>
        <button type="button" onClick={fermerPanneau} aria-label="Fermer la revue"
          className={`absolute right-3 top-3 grid h-9 w-9 place-items-center rounded-full bg-card-alt text-txt2 ${FOCUS}`}>
          <X size={16} aria-hidden="true" />
        </button>
      </header>

      {!revue && !erreur && <LoadingSkeleton lines={4} />}
      {!revue && erreur && <ApiError message={erreur} onRetry={charger} />}

      {revue && resultat && (
        <>
          <Bulle>{resultatEnTexte(resultat.closes)}</Bulle>
          {resultat.refus.length > 0 && (
            <ul role="alert" className="flex flex-col gap-1.5 rounded-[14px] border border-due-bd bg-due-bg px-3 py-2.5 text-[13px]">
              {resultat.refus.map((r) => <li key={r.id}><b>{r.nom}</b> : {r.raison}</li>)}
            </ul>
          )}
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={fermerPanneau} className={`h-10 flex-1 rounded-[12px] bg-brand px-4 text-[13.5px] font-bold text-white dark:text-bg ${FOCUS}`}>Fermer</button>
            {resultat.refus.length > 0 && <button type="button" onClick={() => { setResultat(null); setRevue(null); charger() }} className={SECONDAIRE}>Revenir à la liste</button>}
          </div>
        </>
      )}

      {revue && !resultat && (cultures.length === 0 ? <Bulle>Rien à clore : je n’ai plus de culture à vous proposer.</Bulle> : (
        <>
          <Bulle>
            {cultures.length > 1 ? `${cultures.length} cultures n’ont pas de fin notée.` : 'Une culture n’a pas de fin notée.'} Je propose une date pour chacune : la dernière récolte, sinon le dernier geste.
          </Bulle>
          <div className="overflow-hidden rounded-[14px] border border-border bg-card">
            <h3 className="px-3 py-2 text-[11px] font-bold uppercase tracking-[.05em] text-txt2">À clore</h3>
            <ul>
              {cultures.map((c) => etat[c.id] && (
                <Ligne key={c.id} culture={c} etat={etat[c.id]} dateMax={revue.date_ref}
                  onChange={(partiel) => changer(c.id, partiel)} onEcarter={() => ecarter(c)} />
              ))}
            </ul>
          </div>
          {erreur && <p role="alert" className="text-[13px] text-due-tx">{erreur}</p>}
          <button type="button" onClick={clore} disabled={!nombre || envoi}
            className={`sticky bottom-3 h-11 rounded-[12px] bg-brand text-[14px] font-bold text-white shadow-card disabled:opacity-60 dark:text-bg ${FOCUS}`}>
            {envoi ? 'Enregistrement…' : libelleDuBouton(nombre)}
          </button>
        </>
      ))}
    </article>
  )
}
