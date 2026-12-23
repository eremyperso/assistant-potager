// [US-374] La clôture assistée, d'après la section « Clôture assistée » de la maquette « Saison - Bilan EPIC 22 » :
// en-tête, la phrase de Gaston, une ligne par culture (cochée pour clore ; date proposée modifiable, motif déduit et sa
// raison ; décochée, elle reste « à clore »), une seule confirmation qui annonce l'effet, puis « Cultures closes ». Elle vit dans le panneau
// partagé (feuille sur mobile, panneau droit sur ordinateur) : conteneur `@container`, jamais un breakpoint de page.
import { useEffect, useState } from 'react'
import { Check, Wheat, X } from 'lucide-react'
import { api } from '../lib/api.js'
import { useDateRef } from '../context/AppContext.jsx'
import { usePotager } from '../context/PotagerContext.jsx'
import { useCoquille } from '../context/CoquilleContext.jsx'
import { symboleDeCulture } from '../lib/pictosCultures.js'
import {
  etatInitialDeRevue, datePlancher, demandeDeCloture, libelleDuBouton, effetEnTexte, sourceDeLaDate, motifDeFin,
  resultatEnTexte, restantesEnTexte, SAISON_MODIFIEE, NOTE_MAX, debutDeNote, toutEstCoche, toutCocher,
} from '../lib/cloture.js'
import { VisageGaston } from './Gaston.jsx'
import LoadingSkeleton from './LoadingSkeleton.jsx'
import ApiError from './ApiError.jsx'

const FOCUS = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-brand'
const LIEN = `min-h-[36px] rounded-[10px] px-1.5 text-[12.5px] font-bold text-brand-text hover:bg-card-alt ${FOCUS}`

function EnTete({ titre, sousTitre, onFermer }) {
  return (
    <header className="sticky top-0 z-20 -mx-4 border-b-2 border-brand bg-card px-4 pb-3.5 pr-14 pt-4 shadow-[0_6px_8px_-8px_rgba(22,33,12,.28)]">
      <h2 className="font-serif text-[24px] font-bold leading-[1.05] tracking-[-0.015em]">{titre}</h2>
      {sousTitre && <p className="mt-1 text-[13px] text-txt2">{sousTitre}</p>}
      <button type="button" onClick={onFermer} aria-label="Fermer la revue"
        className={`absolute right-3 top-3 grid h-9 w-9 place-items-center rounded-full bg-card-alt text-txt2 ${FOCUS}`}>
        <X size={16} aria-hidden="true" />
      </button>
    </header>
  )
}

function Ligne({ culture: c, etat, dateMax, onChange }) {
  const symbole = symboleDeCulture(c.culture, c.variete || '')
  const nom = `${c.culture}${c.variete ? ` ${c.variete}` : ''}`
  const titre = (
    <>
      <b className="inline-block font-semibold first-letter:uppercase">{nom}</b>{c.parcelle ? ` · ${c.parcelle}` : ''}
    </>
  )

  const { mot, raison } = motifDeFin(c)
  const Icone = c.recoltee ? Wheat : Check
  return (
    <li className={`flex flex-col gap-2 border-t border-border p-3 first:border-t-0 ${etat.coche ? '' : 'opacity-60'}`}>
      <label className="flex cursor-pointer items-start gap-2 text-[13.5px]">
        <input type="checkbox" checked={etat.coche} onChange={(e) => onChange({ coche: e.target.checked })}
          className={`mt-px h-5 w-5 shrink-0 accent-[var(--brand)] ${FOCUS}`} />
        <span aria-hidden="true">{symbole}</span>
        <span className="min-w-0">
          {titre}
          <small className="block text-[12px] text-txt2">{etat.coche ? sourceDeLaDate(c) : 'Reste « à clore »'}</small>
        </span>
      </label>
      {etat.coche && (
        <>
        <label className="ml-7 inline-flex items-center gap-2 text-[12.5px] text-txt2">
          Fin le
          <input type="date" value={etat.date} min={datePlancher(c)} max={dateMax} onChange={(e) => onChange({ date: e.target.value })}
            aria-label={`Date de fin : ${nom}`}
            className={`min-h-[38px] rounded-[10px] border border-border bg-card px-2 text-[13px] text-txt ${FOCUS}`} />
        </label>
        <p className="ml-7 flex items-start gap-1.5 text-[12.5px]">
          <Icone size={15} aria-hidden="true" className="mt-px shrink-0 text-brand-text" />
          <span>{c.recoltee ? <>Notée « <b>{mot}</b> »</> : mot}<span className="text-txt2"> · {raison}</span></span>
        </p>
        {/* [US-378 / CA10] La note : à la demande, propre à sa culture, facultative. */}
        {etat.noteOuverte ? (
          <div className="ml-7 @max-[320px]:ml-0">
            <label className="block text-[12px] font-semibold text-txt2">
              Votre note <span className="font-normal">facultative</span>
              <textarea rows={2} maxLength={NOTE_MAX} value={etat.note ?? ''} autoFocus placeholder="Ce que vous en retenez"
                onChange={(e) => onChange({ note: e.target.value })} aria-label={`Votre note : ${nom}`}
                className={`mt-1 w-full resize-y rounded-[10px] border border-border bg-card px-2.5 py-2 text-[13px] font-normal leading-snug text-txt ${FOCUS}`} />
            </label>
            <p className="mt-0.5 break-words text-[11.5px] text-txt2">
              {(etat.note ?? '').length} / {NOTE_MAX} · s’écrira : « {debutDeNote(c)}<i>votre note</i> »
            </p>
          </div>
        ) : (
          <button type="button" onClick={() => onChange({ noteOuverte: true })} aria-label={`Ajouter une note : ${nom}`}
            className={`ml-7 self-start ${LIEN}`}>+ Ajouter une note</button>
        )}
        </>
      )}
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

  async function clore() {
    setEnvoi(true); setErreur(null)
    try {
      const retour = await api.cloreCultures(demandeDeCloture(revue.cultures, etat), dateRef, potagerId)
      const noms = Object.fromEntries(revue.cultures.map((c) => [c.id, [c.culture, c.variete, c.parcelle].filter(Boolean).join(' · ')]))
      setResultat({ closes: retour.closes.length, refus: retour.refus.map((r) => ({ ...r, nom: noms[r.id] ?? r.id })) })
      modifie()
    } catch (e) { setErreur(e?.message || 'Clôture impossible') }
    finally { setEnvoi(false) }
  }

  const cultures = revue?.cultures ?? []
  const nombre = revue ? demandeDeCloture(cultures, etat).length : 0
  const restantes = cultures.length - (resultat?.closes ?? 0)
  const saison = revue ? `saison ${revue.date_ref.slice(0, 4)}` : ''
  const closes = resultat?.closes > 0

  return (
    <article aria-label="Cultures à clore" className="feuille-etroite @container relative flex flex-col px-4 pb-6 text-txt">
      <EnTete onFermer={fermerPanneau}
        titre={closes ? 'Cultures closes' : 'Cultures à clore'}
        sousTitre={closes ? `Saison ${revue.date_ref.slice(0, 4)}`
          : cultures.length ? `${cultures.length} ${cultures.length > 1 ? 'cultures' : 'culture'} sans fin notée · ${saison}` : null} />

      {!revue && !erreur && <div className="mt-3.5"><LoadingSkeleton lines={4} /></div>}
      {!revue && erreur && <div className="mt-3.5"><ApiError message={erreur} onRetry={charger} /></div>}

      {revue && resultat && (
        <>
          {closes && (
            <div role="status" className="mt-5 flex flex-col items-center gap-1.5 rounded-[14px] border-[1.5px] border-dashed border-border px-3.5 py-6 text-center text-[12.5px] text-txt2">
              <Check size={28} aria-hidden="true" className="text-brand" />
              <b className="font-serif text-[16px] font-semibold text-txt">{resultatEnTexte(resultat.closes)}</b>
              <span>Leurs récoltes restent comptées ; chaque fin est notée au carnet de la culture, à sa date.</span>
              {restantes > 0 && <span>{restantesEnTexte(restantes)}</span>}
            </div>
          )}
          {resultat.refus.length > 0 && (
            <>
              <ul role="alert" className="mt-3.5 flex flex-col gap-1.5 rounded-[14px] border border-due-bd bg-due-bg px-3 py-2.5 text-[13px]">
                {resultat.refus.map((r) => <li key={r.id}><b>{r.nom}</b> : {r.raison}</li>)}
              </ul>
              <button type="button" onClick={() => { setResultat(null); setRevue(null); charger() }} className={`mt-2 self-center ${LIEN}`}>Revenir à la liste</button>
            </>
          )}
        </>
      )}

      {revue && !resultat && (
        <>
          <div className="mt-3.5 flex items-start gap-2.5">
            <span aria-hidden="true" className="h-[38px] w-[38px] shrink-0 overflow-hidden rounded-full bg-brand-soft [&>svg]:block [&>svg]:h-full [&>svg]:w-full"><VisageGaston /></span>
            <p role="status" className="rounded-[14px] rounded-tl-[4px] bg-card-alt px-3 py-2 text-[13px] leading-snug">
              {cultures.length ? 'Je propose une date pour chacune : la dernière récolte, sinon le dernier geste. Vous pouvez la changer avant de confirmer.'
                : 'Rien à clore : je n’ai plus de culture à vous proposer.'}
            </p>
          </div>
          {cultures.length > 0 && (
            <>
              <button type="button" onClick={() => setEtat((e) => toutCocher(e, !toutEstCoche(cultures, e)))}
                className={`mt-2.5 self-end ${LIEN}`}>{toutEstCoche(cultures, etat) ? 'Tout décocher' : 'Tout cocher'}</button>
              <ul className="mt-1 overflow-hidden rounded-[14px] border border-border">
                {cultures.map((c) => etat[c.id] && (
                  <Ligne key={c.id} culture={c} etat={etat[c.id]} dateMax={revue.date_ref}
                    onChange={(partiel) => changer(c.id, partiel)} />
                ))}
              </ul>
              {erreur && <p role="alert" className="mt-2 text-[13px] text-due-tx">{erreur}</p>}
              <div className="mt-3.5 flex flex-col gap-2">
                <p className="text-center text-[12.5px] text-txt2">{effetEnTexte(nombre)}</p>
                <button type="button" onClick={clore} disabled={!nombre || envoi}
                  className={`h-11 w-full rounded-[12px] bg-brand text-[14px] font-bold text-white disabled:opacity-60 dark:text-bg ${FOCUS}`}>
                  {envoi ? 'Enregistrement…' : libelleDuBouton(nombre)}
                </button>
              </div>
            </>
          )}
        </>
      )}
    </article>
  )
}
