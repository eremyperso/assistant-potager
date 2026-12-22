const BOUTON = {
  normal: 'min-h-[28px] px-[11px]',
  // La période : sept pixels de marge au téléphone, pour que les cinq choix tiennent à 360 px.
  serre: 'min-h-[28px] px-[7px] tab:px-[11px]',
  // Dans le panneau d'un seuil : les choix se partagent toute la largeur.
  plein: 'min-h-[36px] flex-1 px-[11px]',
}

/** Le sélecteur à segments de Pilotage : un seul choix actif, annoncé par `aria-pressed`. 34 px de haut, comme les
 *  listes et les boutons voisins. `visible` : le libellé s'écrit aussi devant les choix ; `court` sur un choix : son nom sous 600 px. */
export default function Segments({ libelle, choix, valeur, surChoix, visible = false, taille = 'normal' }) {
  const segments = (
    <div role="group" aria-label={libelle} className="flex max-w-full gap-[3px] overflow-x-auto rounded-[10px] bg-card-alt p-[3px]">
      {choix.map((c) => (
        <button key={c.id || 'defaut'} type="button" aria-pressed={valeur === c.id} onClick={() => surChoix(c.id)}
          className={`whitespace-nowrap rounded-lg text-[12.5px] font-semibold ${BOUTON[taille]} ${valeur === c.id
            ? 'bg-card text-txt shadow-[0_1px_3px_rgba(0,0,0,.12)]' : 'text-txt2 hover:text-txt'}`}>
          {c.court ? <><span className="tab:hidden">{c.court}</span><span className="hidden tab:inline">{c.libelle}</span></> : c.libelle}
        </button>
      ))}
    </div>
  )
  if (!visible) return segments
  return (
    <span className="flex max-w-full flex-wrap items-center gap-2">
      <span className="text-[12.5px] font-semibold text-txt2" aria-hidden="true">{libelle}</span>{segments}
    </span>
  )
}
