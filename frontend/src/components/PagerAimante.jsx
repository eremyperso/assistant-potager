import { useEffect, useRef, useState } from 'react'

/**
 * [US-356 / CA3, CA9] Un pager à défilement horizontal AIMANTÉ : une colonne à la fois, et des points
 * qui suivent le défilement (le courant, allongé, en vert). Toucher un point y va. Le libellé de la
 * colonne courante (« En godet · 4 ») se lit à côté des points.
 *
 * Sert au Parcours (un stade à la fois) et au registre des Lots (un filtre à la fois) sur mobile : « les
 * mêmes points que le Parcours ». `pages` : `[{ cle, libelle, contenu }]`.
 *
 * `barreCollante` : la barre des points reste en haut quand on fait défiler la colonne (Saison, d'après la maquette).
 *
 * Structure seulement — aucune donnée, aucune règle. La largeur d'une colonne est celle du pager (un
 * conteneur), jamais celle de l'écran.
 */
export default function PagerAimante({ pages, actif, onChange, etiquette = 'Colonnes', className = '', barreCollante = false }) {
  const piste = useRef(null)
  const minuterie = useRef(null)
  const image = useRef(0)
  // Défilement lancé par le code (un point, un lien) : on ne valide rien en route. Le doigt reprend
  // toujours la main (toucher, molette), sinon la piste pourrait rester figée à mi-chemin.
  const cible = useRef(null)
  const index = Math.max(0, pages.findIndex((p) => p.cle === actif))
  const indexCourant = useRef(index)
  indexCourant.current = index
  // La colonne VUE, suivie en direct pendant le défilement : les points et le libellé la montrent
  // sans attendre que le défilement s'arrête.
  const [vu, setVu] = useState(index)

  const largeur = () => piste.current?.clientWidth || 0
  const borne = (i) => Math.min(pages.length - 1, Math.max(0, i))

  // La colonne choisie ailleurs (un point, un lien) : la piste s'y rend.
  useEffect(() => {
    setVu(index)
    const el = piste.current
    const w = largeur()
    if (!el || !w) return
    if (Math.abs(el.scrollLeft - index * w) > 4) {
      cible.current = index
      el.scrollTo?.({ left: index * w, behavior: 'smooth' })
    }
  }, [index])

  // Largeur changée (rotation, onglet réaffiché après un display:none) : recaler sans animation.
  useEffect(() => {
    const el = piste.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver(() => {
      if (!el.clientWidth) return
      cible.current = null
      el.scrollLeft = indexCourant.current * el.clientWidth
    })
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  useEffect(() => () => { clearTimeout(minuterie.current); cancelAnimationFrame(image.current) }, [])

  // Le défilement s'est arrêté : valider la colonne, et finir l'aimantation si le navigateur l'a laissée en route.
  const surArret = () => {
    const el = piste.current
    const w = largeur()
    if (!el || !w) return
    const i = borne(Math.round(el.scrollLeft / w))
    if (cible.current !== null) {
      if (i === cible.current) cible.current = null
      else return
    }
    if (Math.abs(el.scrollLeft - i * w) > 2) el.scrollTo?.({ left: i * w, behavior: 'smooth' })
    if (i !== indexCourant.current && pages[i]) onChange?.(pages[i].cle)
  }

  const surDefilement = () => {
    cancelAnimationFrame(image.current)
    image.current = requestAnimationFrame(() => {
      const w = largeur()
      if (w && cible.current === null) setVu(borne(Math.round(piste.current.scrollLeft / w)))
    })
    clearTimeout(minuterie.current)
    minuterie.current = setTimeout(surArret, 120)
  }

  // « scrollend » (pas d'équivalent React 18) : validation dès l'arrêt réel ; le minuteur reste en secours.
  const arretRef = useRef(surArret)
  arretRef.current = surArret
  useEffect(() => {
    const el = piste.current
    if (!el) return
    const f = () => { clearTimeout(minuterie.current); arretRef.current() }
    el.addEventListener('scrollend', f)
    return () => el.removeEventListener('scrollend', f)
  }, [])

  const reprendLaMain = () => { cible.current = null }

  const courante = pages[vu] || pages[index]
  return (
    <div className={`min-w-0 max-w-full ${className}`}>
      <div className={barreCollante ? 'sticky top-0 z-10 -mx-4 mb-2 flex items-center gap-2.5 border-b border-border bg-bg px-4 py-2' : 'mb-2 flex items-center gap-2.5'}>
        <span className="min-w-0 flex-1 truncate text-[12.5px] font-bold text-txt" aria-live="polite">{courante?.libelle}</span>
        <div role="tablist" aria-label={etiquette} className="flex shrink-0 items-center">
          {pages.map((p, i) => (
            <button
              key={p.cle} type="button" role="tab" aria-selected={i === vu} aria-label={p.libelle}
              onClick={() => onChange?.(p.cle)}
              className="grid h-6 min-w-[22px] place-items-center"
            >
              <i className={`block h-2 rounded-full transition-all ${i === vu ? 'w-[18px] bg-brand' : 'w-2 bg-border'}`} />
            </button>
          ))}
        </div>
      </div>
      <div
        ref={piste} onScroll={surDefilement}
        onTouchStart={reprendLaMain} onPointerDown={reprendLaMain} onWheel={reprendLaMain}
        className="flex w-full min-w-0 snap-x snap-mandatory overflow-x-auto overscroll-x-contain touch-pan-x touch-pan-y [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
      >
        {pages.map((p) => (
          <section
            key={p.cle} role="tabpanel" aria-label={p.libelle} aria-hidden={p.cle !== actif}
            className="w-full min-w-0 max-w-full shrink-0 grow-0 basis-full snap-center snap-always overflow-hidden px-0.5"
          >
            {p.contenu}
          </section>
        ))}
      </div>
    </div>
  )
}
