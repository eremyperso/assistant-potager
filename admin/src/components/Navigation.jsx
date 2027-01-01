import { BarChart3, Bell, Euro, ShieldCheck, Sprout, TrendingUp } from 'lucide-react'
import { VUES } from '../lib/navigation.js'

const ICONES = { consommation: BarChart3, cout: Euro, fiabilite: ShieldCheck, derives: TrendingUp, potagers: Sprout, seuils: Bell }

/** Pastille chiffrée sur « Seuils » quand des alertes sont ouvertes (maquette d'US-318) : le nombre
 *  et un libellé pour les lecteurs d'écran, jamais la couleur seule. */
function Pastille({ n, surFondBandeau }) {
  if (!n) return null
  return (
    <span aria-label={`${n} alerte${n > 1 ? 's' : ''} ouverte${n > 1 ? 's' : ''}`}
      className={`grid h-[18px] min-w-[18px] place-items-center rounded-full bg-red px-[5px] text-[10.5px] font-extrabold text-bg
        ${surFondBandeau ? '' : 'absolute -top-1 left-3 [@media(max-height:480px)]:left-auto [@media(max-height:480px)]:right-3 shadow-[0_0_0_2px_var(--surface)]'}`}>
      {n}
    </span>
  )
}

/** Navigation du bandeau, à partir de 900 px (`nav:`) — structure de page, donc breakpoint d'écran. Sous 1100 px, les
 *  noms seuls (« Potagers » en court) : avec les icônes, thème et déconnexion sortaient de l'écran. */
export function NavigationBandeau({ vue, surChangement, alertesOuvertes = 0 }) {
  return (
    <nav aria-label="Vues" className="ml-2.5 hidden gap-1 nav:flex">
      {VUES.map((v) => {
        const Icone = ICONES[v.id]
        const actif = v.id === vue
        return (
          <button key={v.id} type="button" onClick={() => surChangement(v.id)} aria-current={actif ? 'page' : undefined}
            className={`relative flex items-center gap-1.5 whitespace-nowrap rounded-[10px] px-[11px] py-2 text-[13.5px] ${actif
              ? 'bg-header-glass font-bold text-header-txt' : 'font-medium text-header-txt hover:bg-header-glass'}`}>
            <Icone size={16} className="hidden min-[1100px]:block" aria-hidden="true" />
            {v.libelleLong === v.libelle ? v.libelle : (
              <><span className="min-[1100px]:hidden">{v.libelle}</span><span className="hidden min-[1100px]:inline">{v.libelleLong}</span></>
            )}
            {v.id === 'seuils' ? <Pastille n={alertesOuvertes} surFondBandeau /> : null}
          </button>
        )
      })}
    </nav>
  )
}

/** Barre d'onglets basse, sous 900 px : six entrées courtes, pastille sur « Seuils ». Téléphone tenu en largeur
 *  (480 px de haut au plus) : icône et nom sur une ligne, pour laisser la hauteur aux chiffres. */
export function BarreBasse({ vue, surChangement, alertesOuvertes = 0 }) {
  return (
    <nav aria-label="Vues"
      className="marge-sure sticky bottom-0 z-20 flex border-t border-border bg-surface pb-[max(12px,var(--safe-bottom))] nav:hidden [@media(max-height:480px)]:pb-[var(--safe-bottom)]">
      {VUES.map((v) => {
        const Icone = ICONES[v.id]
        const actif = v.id === vue
        return (
          <button key={v.id} type="button" onClick={() => surChangement(v.id)} aria-label={v.libelle} aria-current={actif ? 'page' : undefined}
            className={`flex min-h-[56px] flex-1 flex-col items-center gap-[3px] pt-[9px] text-[10px] [@media(max-height:480px)]:min-h-[44px] [@media(max-height:480px)]:flex-row [@media(max-height:480px)]:justify-center [@media(max-height:480px)]:gap-2 [@media(max-height:480px)]:pt-0 [@media(max-height:480px)]:text-[11px] ${actif ? 'font-bold text-brand-text' : 'font-medium text-txt2 hover:text-txt'}`}>
            <span className="relative block">
              <Icone size={21} aria-hidden="true" className={actif ? 'text-brand' : ''} />
              {v.id === 'seuils' ? <Pastille n={alertesOuvertes} /> : null}
            </span>
            {v.court}
          </button>
        )
      })}
    </nav>
  )
}
