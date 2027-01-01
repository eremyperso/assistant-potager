// [US-370] « Comparer les saisons » : les récoltes regroupées par culture, que l'on déplie pour voir chaque variété.
// Une culture d'une seule variété n'a rien à déplier : elle ouvre directement sa carte bilan.
import { useState } from 'react'
import { ChevronRight, ArrowUp, ArrowDown, ArrowUpDown } from 'lucide-react'
import { symboleDeCulture } from '../lib/pictosCultures.js'
import { grouperParCulture } from '../lib/comparaisonSaisons.js'

const FOCUS = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand'
const nomVariete = (l) => l.variete || 'sans variété précisée'
const nbVarietes = (g) => `${g.lignes.length} variétés`
const texteDe = (c) => [c?.kg, ...(c?.autres ?? [])].filter(Boolean).join(' · ')

/** Les cultures dépliées. Une recherche déplie ce qu'elle trouve, sans oublier l'état d'avant. */
function useDepliage(groupes, texte) {
  const [ouvertes, setOuvertes] = useState(() => new Set())
  const cherche = texte.trim() !== ''
  const aDeplier = groupes.filter((g) => g.lignes.length > 1)
  const estOuverte = (cle) => cherche || ouvertes.has(cle)
  const toutOuvert = aDeplier.length > 0 && aDeplier.every((g) => estOuverte(g.cle))
  const basculer = (cle) => setOuvertes((s) => {
    const suite = new Set(s)
    if (!suite.delete(cle)) suite.add(cle)
    return suite
  })
  const toutBasculer = () => setOuvertes(toutOuvert ? new Set() : new Set(aDeplier.map((g) => g.cle)))
  return { estOuverte, basculer, toutOuvert, toutBasculer, utile: aDeplier.length > 0 && !cherche }
}

function Chevron({ ouvert, size = 16 }) {
  return <ChevronRight size={size} aria-hidden="true" className={`shrink-0 text-txt2 motion-safe:transition-transform motion-safe:duration-200 ${ouvert ? 'rotate-90' : ''}`} />
}

function BarreDOutils({ groupes, lignes, depliage }) {
  return (
    <div className="mt-3 flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5">
      <p className="text-[12.5px] text-txt2">
        {groupes.length} {groupes.length > 1 ? 'cultures' : 'culture'}, {lignes.length} {lignes.length > 1 ? 'lignes' : 'ligne'}
      </p>
      {depliage.utile && (
        <button type="button" onClick={depliage.toutBasculer} className={`min-h-[36px] rounded-[8px] px-1 text-[12.5px] font-semibold text-brand-text ${FOCUS}`}>
          {depliage.toutOuvert ? 'Tout replier' : 'Tout déplier'}
        </button>
      )}
    </div>
  )
}

function Quantite({ cellule, annee, fort = false }) {
  if (!cellule) return <i className="text-[12px] text-due-tx">pas cultivé en {annee}</i>
  if (cellule.vide) return <i className="text-[12px] text-txt2">rien récolté</i>
  if (cellule.mention) return <i className="text-[12px] text-txt2">{cellule.mention}</i>
  return <b className={`block tabular-nums text-txt ${fort ? 'text-[14.5px]' : 'font-semibold'}`}>{texteDe(cellule)}</b>
}

function EnTete({ colonne, tri, onTrier, haut, children }) {
  const actif = tri.colonne === colonne
  const Fleche = !actif ? ArrowUpDown : tri.sens === 'asc' ? ArrowUp : ArrowDown
  return (
    <th scope="col" aria-sort={actif ? (tri.sens === 'asc' ? 'ascending' : 'descending') : 'none'} style={{ top: haut }} className="sticky z-10 bg-card-alt p-0 text-left">
      <button type="button" onClick={() => onTrier(colonne)}
        className={`flex min-h-[36px] w-full items-center gap-1 px-2 text-[11px] font-bold uppercase tracking-[.04em] ${FOCUS} ${actif ? 'text-brand-text' : 'text-txt2'}`}>
        {children}<Fleche size={12} aria-hidden="true" className="shrink-0" />
      </button>
    </th>
  )
}

/** Le tableau d'aujourd'hui, une ligne de total par culture ; ses variétés se déplient juste dessous. */
export default function TableauParCulture({ lignes, annee, anneeAvant, tri, onTrier, onOuvrir, haut, texte }) {
  const groupes = grouperParCulture(lignes, tri)
  const depliage = useDepliage(groupes, texte)
  const td = 'px-2 py-[7px] text-left align-top'
  const annees = (l, fort) => (
    <>
      {anneeAvant && <td className={td}><Quantite cellule={l.avant} annee={anneeAvant} fort={fort} /></td>}
      <td className={td}><Quantite cellule={l.courante} annee={annee} fort={fort} /></td>
    </>
  )
  return (
    <>
      <BarreDOutils groupes={groupes} lignes={lignes} depliage={depliage} />
      <div className="mt-1 overflow-clip rounded-[12px] border border-border bg-card">
        <table className="w-full table-fixed border-collapse text-[12.5px]">
          <colgroup><col className="w-[42%]" /></colgroup>
          <thead>
            <tr>
              <EnTete colonne="nom" tri={tri} onTrier={onTrier} haut={haut}>Culture</EnTete>
              {anneeAvant && <EnTete colonne="avant" tri={tri} onTrier={onTrier} haut={haut}>{anneeAvant}</EnTete>}
              <EnTete colonne="courante" tri={tri} onTrier={onTrier} haut={haut}>{annee}</EnTete>
            </tr>
          </thead>
          {groupes.map((g) => {
            const seule = g.lignes.length === 1 ? g.lignes[0] : null
            const ouvert = !seule && depliage.estOuverte(g.cle)
            const contenu = (
              <>
                <span aria-hidden="true" className="w-5 shrink-0 text-center text-[15px]">{symboleDeCulture(g.culture, seule?.variete)}</span>
                <span className="min-w-0 break-words">
                  <span className="block text-[13.5px] font-bold text-txt">{g.culture}</span>
                  <small className="block text-[11.5px] font-normal text-txt2">{seule ? seule.variete : nbVarietes(g)}</small>
                </span>
              </>
            )
            const bouton = `flex min-h-[36px] w-full items-start gap-1 text-left ${FOCUS}`
            return (
              <tbody key={g.cle} className="border-t border-border">
                <tr className={ouvert ? 'bg-brand-soft' : ''}>
                  <th scope="row" className={td}>
                    {seule && !seule.bilan ? <span className="flex min-h-[36px] items-start gap-1 pl-5">{contenu}</span> : (
                      <button type="button" className={`${bouton} ${seule ? 'pl-5' : ''}`} aria-expanded={seule ? undefined : ouvert}
                        onClick={() => (seule ? onOuvrir(seule) : depliage.basculer(g.cle))}>
                        {!seule && <span className="mt-[3px]"><Chevron ouvert={ouvert} /></span>}{contenu}
                      </button>
                    )}
                  </th>
                  {annees(g, true)}
                </tr>
                {ouvert && g.lignes.map((l) => (
                  <tr key={l.cle} className="border-t border-border-soft bg-card">
                    <th scope="row" className={`${td} break-words pl-[52px] font-normal`}>
                      {l.bilan
                        ? <button type="button" onClick={() => onOuvrir(l)} className={`min-h-[36px] text-left font-semibold text-brand-text ${FOCUS}`}>{nomVariete(l)}</button>
                        : nomVariete(l)}
                    </th>
                    {annees(l, false)}
                  </tr>
                ))}
              </tbody>
            )
          })}
        </table>
        {!groupes.length && <p className="border-t border-border-soft px-2 py-3 text-[12.5px] text-txt2">{texte.trim() ? 'Aucune culture ne correspond.' : 'Aucune récolte notée.'}</p>}
      </div>
    </>
  )
}
