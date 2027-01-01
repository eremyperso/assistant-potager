// En-tête commun des fiches de culture (carte bilan, fiche du Plan, fiche d'un lot de la Pépinière), d'après la
// maquette « Saison - Bilan » : vignette ronde de 64 px cerclée de vert, nom en Lora 30 px, puces (variété, quantité).
// Le cerclage est un `style` : une ombre en valeur arbitraire Tailwind (« 0 0 0 3px var(--card), … ») est prise pour
// une couleur d'ombre et n'est jamais dessinée.
const CERCLE_VERT = '0 0 0 3px var(--card), 0 0 0 4.5px var(--brand), var(--shadow)'

export function VignetteDeCulture({ symbole }) {
  return (
    <span
      aria-hidden="true" style={{ boxShadow: CERCLE_VERT }}
      className="mx-[5px] grid h-16 w-16 shrink-0 place-items-center rounded-full bg-[color-mix(in_srgb,var(--brand-deep)_10%,var(--brand-soft))] text-[36px]"
    >{symbole}</span>
  )
}

/** `marge` : le débord latéral de la fiche (« -mx-4 px-4 » ou « -mx-5 px-5 ») ; `fermable` réserve la place du bouton ✕. */
export default function EnTeteDeFiche({ symbole, titre, puces = [], titreRef = null, marge = '-mx-4 px-4', fermable = true, children = null }) {
  return (
    <header className={`sticky top-0 z-20 flex items-center gap-3.5 border-b-2 border-brand bg-card pb-3.5 pt-4 shadow-[0_6px_8px_-8px_rgba(22,33,12,.28)] ${marge} ${fermable ? 'pr-11' : ''}`}>
      <VignetteDeCulture symbole={symbole} />
      <div className="min-w-0 flex-1">
        <h2 ref={titreRef} tabIndex={titreRef ? -1 : undefined} className="font-serif text-[30px] font-bold leading-[1.05] tracking-[-0.015em] [text-wrap:balance] focus:outline-none">{titre}</h2>
        {puces.length > 0 && (
          <p className="mt-1.5 flex flex-wrap items-center gap-1.5">
            {puces.map((x) => <span key={x} className="rounded-full bg-card-alt px-2.5 py-0.5 text-[13px] font-semibold text-txt">{x}</span>)}
          </p>
        )}
        {children}
      </div>
    </header>
  )
}
