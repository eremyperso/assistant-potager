// Bouton d'accès à une parcelle : un seul dessin dans toute l'application (pastille cerclée vert, nom en gras).
import { MapPin } from 'lucide-react'

const FOCUS = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-brand'

/**
 * Pastille d'accès à une parcelle. `avant` / `apres` encadrent l'icône de lieu et le nom (chevrons de navigation).
 * `active` la remplit en vert et pose aria-current. `icone` remplace la punaise (lot de pépinière).
 */
export default function BoutonParcelle({ nom, onClick, active = false, avant, apres, icone = null, className = '', ...reste }) {
  return (
    <button type="button" onClick={onClick} aria-current={active ? 'true' : undefined} {...reste}
      className={`inline-flex min-h-[40px] min-w-0 items-center justify-center gap-1.5 rounded-full border-2 border-brand px-3.5 text-[14px] font-bold ${active ? 'bg-brand text-white' : 'bg-card text-brand-text hover:bg-brand-soft'} ${FOCUS} ${className}`}>
      {avant}
      {icone ?? <MapPin size={15} aria-hidden="true" className="shrink-0" />}
      <span className="truncate">{nom}</span>
      {apres}
    </button>
  )
}
