import { useEffect, useId, useRef, useState } from 'react'
import { ChevronDown, Info } from 'lucide-react'
import { PROVENANCES, TOUTES_LES_PROVENANCES, perimetreParDefaut } from '../lib/filtres.js'

const LIEN = 'cible-etendue font-bold text-brand-text underline underline-offset-2 hover:decoration-2'
// Changer de périmètre recharge la vue : le lien cliqué disparaît, celui qui le remplace reprend le focus.
let focusARendre = false

/**
 * La seule ligne de texte au-dessus des chiffres, à la même place dans toutes les vues d'analyse :
 * - `mention` : ce qu'il faut savoir pour ne pas mal lire les chiffres (toujours visible) ;
 * - le rappel de périmètre [US-312 / CA7] : par défaut, mesures et tests ne sont pas comptés ;
 * - `action` : `{ libelle, surClic }`, un raccourci de provenance propre à la vue ;
 * - `notes` : les définitions et règles de calcul, repliées derrière « Comment lire ».
 */
export default function RappelPerimetre({ filtres, surChangement, mention = '', action = null, notes = [] }) {
  const [ouvert, setOuvert] = useState(false)
  const id = useId()
  const lien = useRef(null)
  useEffect(() => {
    if (focusARendre && document.activeElement === document.body) lien.current?.focus({ preventScroll: true })
    focusARendre = false
  }, [])
  const parDefaut = perimetreParDefaut(filtres)
  const libelles = filtres.provenance.map((p) => PROVENANCES.find((x) => x.id === p)?.libelle.toLowerCase() || p)
  return (
    <div role="note" className="text-[12.5px] text-txt2">
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1">
        <p>
          {mention ? <>{mention} · </> : null}
          {parDefaut ? 'Mesures et tests masqués' : `Provenances comptées : ${libelles.join(', ')}`} ·{' '}
          <button ref={lien} type="button" className={LIEN} onClick={() => { focusARendre = true; surChangement({ ...filtres, provenance: parDefaut ? [...TOUTES_LES_PROVENANCES] : [] }) }}>
            {parDefaut ? 'Afficher' : "Revenir à l'usage réel"}
          </button>
          {action ? <> · <button type="button" className={LIEN} onClick={() => { focusARendre = true; action.surClic() }}>{action.libelle}</button></> : null}
        </p>
        {notes.length ? (
          <button type="button" aria-expanded={ouvert} aria-controls={id} onClick={() => setOuvert((o) => !o)}
            className="relative inline-flex min-h-[28px] items-center gap-1.5 font-semibold text-txt underline-offset-2 hover:underline">
            <Info size={15} aria-hidden="true" />Comment lire
            <ChevronDown size={14} className={ouvert ? 'rotate-180' : ''} aria-hidden="true" />
          </button>
        ) : null}
      </div>
      {notes.length ? (
        <ul id={id} hidden={!ouvert} className="mt-2 list-disc space-y-1 rounded-xl bg-card-alt py-2.5 pl-7 pr-3 text-txt">
          {notes.map((n) => <li key={n} className="max-w-[75ch]">{n}</li>)}
        </ul>
      ) : null}
    </div>
  )
}
