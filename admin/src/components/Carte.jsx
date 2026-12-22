/**
 * La carte de Pilotage : titre, sous-titre, actions à droite, contenu. Toutes les cartes des vues passent
 * par elle, pour un seul niveau de titre (`h2`, sous le `h1` du bandeau) et un seul en-tête.
 * `@container` : le contenu s'adapte à la largeur de la carte, pas à celle de l'écran.
 */
export default function Carte({ titre, sousTitre, actions = null, children }) {
  return (
    <section aria-label={titre} className="@container min-w-0 rounded-2xl border border-border bg-card p-3.5 shadow-card">
      <div className={`mb-2.5 flex flex-wrap justify-between gap-x-3 gap-y-2 ${sousTitre ? 'items-start' : 'items-center'}`}>
        <div className="min-w-0">
          <h2 className="font-serif text-base font-semibold leading-tight text-txt">{titre}</h2>
          {sousTitre ? <p className="mt-0.5 max-w-[75ch] text-xs text-txt2">{sousTitre}</p> : null}
        </div>
        {actions ? <div className="flex max-w-full flex-wrap items-center gap-2">{actions}</div> : null}
      </div>
      {children}
    </section>
  )
}
