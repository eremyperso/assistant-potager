// [US-357 / CA5, CA6] La carte « À enregistrer » : tout ce que Gaston a compris dans un même tour,
// en UNE carte à confirmer — bord vert de 1,5 px, titre sur fond `brand-soft`, une ligne par
// proposition (`CarteProposition`), puis **Corriger** et **Confirmer** (40 px).
//
// La carte est une PRÉSENTATION : chaque ligne reste une proposition du serveur. Elle ne confirme
// rien d'elle-même — « Confirmer » appelle `onConfirmer(cartes)`, que l'écran exécute proposition
// par proposition par le chemin existant (`lib/carteAEnregistrer.confirmerEnSerie`). Aucune écriture
// sans ce geste.
import { useState } from 'react'
import { Check, CheckCheck, Pencil, Wheat } from 'lucide-react'
import { useFiches } from '../hooks/useFiches.jsx'
import CarteProposition from './CarteProposition.jsx'
import { etatCarte, messageErreur, texteFinNotee } from '../lib/compagnon.js'
import { cartesAConfirmer, carteACorriger, carteEnAttente, questionDeCarte, TITRE_CARTE } from '../lib/carteAEnregistrer.js'

const BOUTON_SUITE = 'inline-flex min-h-[40px] items-center justify-center gap-1.5 rounded-full border-[1.5px] border-brand bg-card px-3.5 text-[13px] font-semibold text-brand-text hover:bg-brand-soft disabled:opacity-40'

/** [US-402 / CA11, CA12] « C'était la dernière », facultatif : un appui note la fin de cette seule culture. */
function DerniereRecolte({ recolte, nommer, onDerniere, onBilans }) {
  const [etat, setEtat] = useState({})
  const noter = async () => {
    setEtat({ occupe: true })
    try {
      const fin = await onDerniere(recolte.evenement_id)
      setEtat({ fin })
      onBilans(fin.bilans ?? [])
    } catch (err) {
      setEtat({ erreur: messageErreur(err) })
    }
  }
  if (etat.fin) return <p role="status" className="py-1 text-[13px] font-semibold text-brand-text">{texteFinNotee(etat.fin)}</p>
  return (
    <>
      <button type="button" disabled={Boolean(etat.occupe)} onClick={noter} className={BOUTON_SUITE}>
        <CheckCheck size={14} aria-hidden="true" />{recolte.libelle}{nommer ? ` : ${[recolte.culture, recolte.parcelle].filter(Boolean).join(' · ')}` : ''}
      </button>
      {etat.erreur && <p role="alert" className="text-[12.5px] text-red">{etat.erreur}</p>}
    </>
  )
}

export default function CarteAEnregistrer({ cartes, occupe = false, onCorriger, onConfirmer, onAbandonner, onDerniere }) {
  const enAttente = carteEnAttente(cartes)
  const aConfirmer = cartesAConfirmer(cartes)
  const aCorriger = carteACorriger(cartes)
  // [US-364 / CA3] « Quels pâtissons ? » : un bouton par culture remplace « Confirmer ».
  const question = questionDeCarte(cartes)
  // [US-371 / CA6] Les cultures dont la fin vient d'être notée proposent leur carte bilan.
  const { ouvrirBilan } = useFiches()
  const [bilansApresFin, setBilansApresFin] = useState([])
  const bilans = [...cartes.flatMap((c) => c.bilans ?? []), ...bilansApresFin]
  const dernieres = cartes.flatMap((c) => c.dernieres ?? [])

  return (
    <section
      className="@container/carte self-stretch overflow-hidden rounded-[14px] border-[1.5px] border-brand bg-card"
      aria-label={TITRE_CARTE}
      data-carte="a-enregistrer"
    >
      <h3 className="bg-brand-soft px-3 py-2 text-[12px] font-bold text-brand-deep">{TITRE_CARTE}</h3>

      <ul className="px-3 py-1.5">
        {cartes.map((carte) => <CarteProposition key={carte.id} carte={carte} />)}
      </ul>

      {dernieres.length > 0 && (
        <div className="flex flex-col gap-1.5 px-3 pb-3">
          {dernieres.map((r) => (
            <DerniereRecolte key={r.evenement_id} recolte={r} nommer={dernieres.length > 1} onDerniere={onDerniere}
              onBilans={(b) => setBilansApresFin((avant) => [...avant, ...b])} />
          ))}
        </div>
      )}

      {bilans.length > 0 && (
        <div className="flex flex-col gap-1.5 px-3 pb-3">
          {bilans.map((b) => (
            <button key={b.id} type="button" onClick={() => ouvrirBilan({ annee: b.annee, id: b.id, culture: b.culture, variete: b.variete })}
              className={BOUTON_SUITE}>
              <Wheat size={14} aria-hidden="true" />Voir le bilan{bilans.length > 1 ? ` : ${[b.culture, b.parcelle].filter(Boolean).join(' · ')}` : ''}
            </button>
          ))}
        </div>
      )}

      {enAttente && (
        <div className="flex flex-col gap-2 px-3 pb-3">
          {question && (
            <div className="flex flex-col gap-1.5" role="group" aria-label={question.question} data-question="rattachement">
              <p className="text-[13px] font-semibold text-txt">{question.question}</p>
              {question.options.map((option) => (
                <button
                  key={option.numero}
                  type="button"
                  disabled={occupe}
                  onClick={() => onConfirmer?.([{ ...question.carte, choixRetenu: option.numero }])}
                  className="inline-flex min-h-[40px] items-center justify-center rounded-full border-[1.5px] border-brand bg-card px-3.5 text-[13px] font-semibold text-brand-text hover:bg-brand-soft disabled:opacity-40"
                >
                  {option.libelle}
                </button>
              ))}
            </div>
          )}
          <div className="flex gap-2">
            <button
              type="button"
              disabled={occupe || !aCorriger}
              onClick={() => onCorriger?.(aCorriger)}
              className="inline-flex min-h-[40px] flex-1 items-center justify-center gap-1.5 rounded-full border-[1.5px] border-brand bg-card px-3.5 text-[13px] font-semibold text-brand-text hover:bg-brand-soft disabled:opacity-40"
            >
              <Pencil size={14} aria-hidden="true" />
              Corriger
            </button>
            {!question && <button
              type="button"
              disabled={occupe || aConfirmer.length === 0}
              onClick={() => onConfirmer?.(aConfirmer)}
              className="inline-flex min-h-[40px] flex-1 items-center justify-center gap-1.5 rounded-full border-[1.5px] border-brand bg-brand px-3.5 text-[13px] font-semibold text-white hover:opacity-95 disabled:opacity-40 dark:text-bg"
            >
              <Check size={14} aria-hidden="true" />
              Confirmer
            </button>}
          </div>
          <button
            type="button"
            disabled={occupe}
            onClick={() => onAbandonner?.(cartes.filter((c) => !etatCarte(c).finale))}
            className="self-center rounded-full px-3 py-1 text-[12px] font-semibold text-txt3 hover:text-txt2 disabled:opacity-40"
          >
            Abandonner
          </button>
        </div>
      )}
    </section>
  )
}
