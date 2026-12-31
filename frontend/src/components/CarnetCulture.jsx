// Le carnet d'une culture (fiche culture, onglet Suivi ; maquette « Fiche culture épurée », 13/12) :
// les entrées groupées par mois, du plus récent au plus ancien. Chaque mois est replié sur son résumé
// (récoltes · kg · gestes · notes) et porte l'étape franchie ce mois-là ; on l'ouvre au toucher.
// Une ligne ouvre le Journal sur ce jour-là : c'est là que vit le détail.
import { useState } from 'react'
import {
  ChevronDown, ChevronRight, NotebookText, ShoppingBasket, Sprout, Leaf, Droplet, Euro, Gift, Skull, Scissors, Package,
  MoreHorizontal,
} from 'lucide-react'
import { PuceEtape } from './ui'

const FOCUS = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-brand'
const MOIS_LONGS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']

const ICONE_PAR_ACTION = {
  recolte: ShoppingBasket, semis: Sprout, mise_en_godet: Package, deplacement: Package, levee: Sprout,
  plantation: Leaf, repiquage: Leaf, arrosage: Droplet, vendu: Euro, don: Gift, perte: Skull, perte_godet: Skull,
  desherbage: Scissors, paillage: Scissors, fertilisation: Scissors, traitement: Scissors, taille: Scissors, tuteurage: Scissors,
}

/** « 0,9 kg » ; un titre « Récolte · 900 g » ou « Récolte · 1,2 kg » donne des kilos, sinon 0. */
export function kilosDe(titre) {
  const m = /([\d]+(?:[.,]\d+)?)\s*(kg|g)\b/.exec(String(titre || ''))
  if (!m) return 0
  const n = parseFloat(m[1].replace(',', '.'))
  return m[2] === 'g' ? n / 1000 : n
}
export const kilosLisibles = (n) => `${n.toFixed(1).replace('.', ',')} kg`

/**
 * Les lignes groupées par mois (clé « AAAA-MM »), du plus récent au plus ancien, avec leur résumé :
 * « 3 récoltes · 1,2 kg · 1 geste · 2 notes ».
 */
export function carnetParMois(lignes) {
  const tri = [...(lignes || [])].sort((x, y) => String(y.iso).localeCompare(String(x.iso)))
  const mois = []
  for (const l of tri) {
    const cle = String(l.iso || '').slice(0, 7)
    let g = mois.at(-1)
    if (!g || g.cle !== cle) { g = { cle, nom: MOIS_LONGS[+cle.slice(5, 7) - 1] || 'sans date', lignes: [] }; mois.push(g) }
    g.lignes.push(l)
  }
  for (const g of mois) {
    const rec = g.lignes.filter((l) => l.type === 'recolte')
    const kg = rec.reduce((s, l) => s + kilosDe(l.titre), 0)
    const ge = g.lignes.filter((l) => l.type === 'geste').length
    const no = g.lignes.filter((l) => l.type === 'note').length
    g.resume = [
      rec.length ? `${rec.length} récolte${rec.length > 1 ? 's' : ''}${kg ? ` · ${kilosLisibles(kg)}` : ''}` : '',
      ge ? `${ge} geste${ge > 1 ? 's' : ''}` : '',
      no ? `${no} note${no > 1 ? 's' : ''}` : '',
    ].filter(Boolean).join(' · ')
  }
  return mois
}

function Pastille({ l }) {
  if (l.type === 'note') {
    return <span className="grid h-7 w-7 place-items-center rounded-full bg-[var(--paper)] text-[#7B6A3E] shadow-[inset_0_0_0_1px_var(--paper-bd)]"><NotebookText size={14} /></span>
  }
  if (l.type === 'recolte' || l.type === 'groupe') {
    return <span className="grid h-7 w-7 place-items-center rounded-full etape-recolte"><ShoppingBasket size={14} /></span>
  }
  const Icone = ICONE_PAR_ACTION[l.action] ?? MoreHorizontal
  return <span className={`grid h-7 w-7 place-items-center rounded-full ${l.perte ? 'bg-red-soft text-red' : 'bg-card-alt text-txt2'}`}><Icone size={14} /></span>
}

/** Une ligne : date, pastille, titre et mot ; toute la ligne ouvre le Journal ce jour-là. */
function Ligne({ l, onOuvrir }) {
  const titre = l.type === 'note' ? 'Note' : l.titre
  return (
    <li>
      <button type="button" onClick={() => onOuvrir(l.iso)} aria-label={`${titre}, ${l.date} : voir dans le Journal`}
        className={`group grid w-full grid-cols-[28px_1fr_auto] items-start gap-2 rounded-[10px] px-1.5 py-2 text-left hover:bg-card-alt ${FOCUS}`}>
        <span aria-hidden="true"><Pastille l={l} /></span>
        <span className="min-w-0 pt-1">
          <b className={`block text-[13.5px] font-semibold leading-tight ${l.perte ? 'text-red' : 'text-txt'}`}>{titre}</b>
          {l.detail && <small className="mt-0.5 block text-[12px] text-txt2">{l.detail}</small>}
          {l.texte && <span className="note-carnet-texte mt-0.5 block">{l.texte}</span>}
        </span>
        <span className="inline-flex items-center gap-0.5 pt-1.5 text-[12px] font-semibold tabular-nums text-txt2">
          {+String(l.iso).slice(8, 10) || ''}
          <ChevronRight size={13} aria-hidden="true" className="text-txt3 opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100" />
        </span>
      </button>
    </li>
  )
}

/** Un mois : replié sur son nom, l'étape franchie et le résumé ; ouvert, ses lignes. */
function Mois({ g, etapes, onOuvrir }) {
  const [ouvert, setOuvert] = useState(false)
  return (
    <section className="mt-2 overflow-hidden rounded-[14px] border border-border bg-card">
      {/* Une seule ligne, hauteur fixe : le résumé s'abrège (nom complet au survol) */}
      <button type="button" aria-expanded={ouvert} onClick={() => setOuvert((o) => !o)}
        className={`flex h-[46px] w-full items-center gap-2 px-3 text-left ${ouvert ? 'bg-card-alt' : 'hover:bg-card-alt'} ${FOCUS}`}>
        <span className="shrink-0 font-serif text-[15px] font-semibold capitalize">{g.nom}</span>
        {(etapes || []).map((cle) => <PuceEtape key={cle} etape={cle} petite className="shrink-0" />)}
        <span title={g.resume} className="min-w-0 flex-1 truncate text-right text-[12px] text-txt2">{g.resume}</span>
        <ChevronDown size={16} aria-hidden="true" className={`shrink-0 text-txt2 transition-transform ${ouvert ? 'rotate-180' : ''}`} />
      </button>
      {ouvert && (
        <ul className="px-1.5 pb-1">
          {g.lignes.map((l) => <Ligne key={l.cle} l={l} onOuvrir={onOuvrir} />)}
        </ul>
      )}
    </section>
  )
}

/**
 * Le carnet : titre et lien « Journal → », puis un bloc par mois, tous repliés.
 * `etapesParMois` : { « AAAA-MM » : [clé d'étape franchie ce mois-là] }.
 * `onOuvrir(iso?)` ouvre le Journal sur la culture (et sur ce jour quand une ligne est touchée).
 */
export default function CarnetCulture({ lignes, etapesParMois = {}, echoue, onReessayer, onOuvrir, classeTitre }) {
  const mois = carnetParMois(lignes)
  return (
    <section aria-labelledby="carnet-titre">
      <div className="flex items-baseline justify-between gap-2">
        <h3 id="carnet-titre" className={classeTitre}>Carnet{lignes?.length ? ` · ${lignes.length}` : ''}</h3>
        <button type="button" onClick={() => onOuvrir()}
          className={`inline-flex min-h-[32px] items-center gap-0.5 rounded-full px-2 text-[12.5px] font-bold text-brand-text hover:bg-brand-soft ${FOCUS}`}>
          Journal<ChevronRight size={14} aria-hidden="true" />
        </button>
      </div>
      {echoue ? (
        <p className="text-[12.5px] text-txt2">
          Le carnet n’a pas pu être lu.{' '}
          <button type="button" onClick={onReessayer} className={`font-semibold text-brand-text underline ${FOCUS}`}>Réessayer</button>
        </p>
      ) : mois.length === 0 ? (
        <p className="text-[12.5px] text-txt2">Rien de noté pour l’instant. Ce que vous direz à Gaston s’affichera ici, mois par mois.</p>
      ) : (
        mois.map((g) => <Mois key={g.cle} g={g} etapes={etapesParMois[g.cle]} onOuvrir={onOuvrir} />)
      )}
    </section>
  )
}
