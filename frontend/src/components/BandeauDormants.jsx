// [US-362] Les lots dormants, en tête du Parcours : un bandeau repliable, une carte par lot oublié.
//
// La carte ne se lit pas comme une cinquième étape : bordure en pointillés, sablier, emoji grisé,
// aucune pastille d'étape — et « Sans geste depuis 196 j » en toutes lettres (CA7 : jamais la couleur
// seule). Deux gestes au plus : « Mettre en terre » (Gaston, qui propose et attend « Confirmer ») et
// « Clôturer », confirmé sur la carte. Tout vient de `lib/dormants.js`.
import { useEffect, useRef } from 'react'
import { ChevronDown, ChevronUp, Hourglass, MapPin, Sprout } from 'lucide-react'
import { IconeLot } from './ui'
import { phraseCloture, titreBandeau } from '../lib/dormants.js'

const BOUTON = 'inline-flex items-center justify-center gap-1.5 rounded-[10px] px-3 text-[12.5px] font-bold focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:opacity-40'
const PRINCIPAL = 'bg-brand text-white hover:opacity-95 dark:text-bg'
const SECONDAIRE = 'border-[1.5px] border-brand bg-card text-brand-text hover:bg-brand-soft'

/** Les deux gestes d'un dormant — les mêmes sur la carte et dans la fiche du lot. */
export function GestesDormant({ carte, bureau, occupe = false, onMettreEnTerre, onCloturer }) {
  const hauteur = bureau ? 'min-h-[38px]' : 'min-h-[42px]'
  return (
    <div className="mt-1 flex flex-wrap gap-1.5">
      {carte.gestes.map((g) => (
        <button
          key={g.code} type="button" disabled={occupe} aria-label={g.ariaLabel}
          onClick={() => (g.code === 'mettre_en_terre' ? onMettreEnTerre(carte) : onCloturer(carte))}
          className={`${BOUTON} ${hauteur} ${g.principal ? PRINCIPAL : SECONDAIRE}`}
        >
          {g.code === 'mettre_en_terre' && <Sprout size={15} aria-hidden="true" />}
          {g.libelle}
        </button>
      ))}
    </div>
  )
}

function CarteDormant({
  carte, bureau, ecriture, aConfirmer, enEvidence, occupe, erreur, dateGeste,
  onOuvrir, onMettreEnTerre, onCloturer, onRenoncer, onConfirmer,
}) {
  const ref = useRef(null)
  const renoncerRef = useRef(null)
  // « Voir le lot » et « Clôturer » depuis la fiche : la carte demandée est amenée en vue.
  useEffect(() => {
    if (!enEvidence && !aConfirmer) return
    const calme = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    ref.current?.scrollIntoView?.({ block: 'center', behavior: calme ? 'auto' : 'smooth' })
    // [CA7] « Clôturer » disparaît au profit de la confirmation : le focus la suit, sur « Annuler ».
    const cible = aConfirmer ? renoncerRef.current : ref.current
    cible?.focus?.({ preventScroll: true })
  }, [enEvidence, aConfirmer])

  return (
    <article
      ref={ref} tabIndex={-1} aria-label={carte.libelle} data-evidence={enEvidence || undefined}
      className={`flex h-full min-w-0 flex-col gap-[5px] rounded-[12px] border-[1.5px] bg-surface py-2.5 pl-3 pr-2.5 text-left outline-none ${
        enEvidence ? 'dormant-en-evidence border-solid border-brand shadow-[0_0_0_3px_rgba(74,124,34,.25)]' : 'border-dashed border-[#8E9A82]'
      }`}
    >
      <div className="flex min-w-0 items-center gap-2">
        <span aria-hidden="true" className="text-[20px] opacity-85 grayscale-[.6]">{carte.emoji}</span>
        <button
          type="button" onClick={() => onOuvrir(carte)}
          className="min-w-0 flex-1 truncate text-left text-[14px] font-semibold text-txt underline decoration-[#C9D0BF] underline-offset-[3px] focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand"
        >
          {carte.nom}
        </button>
        {carte.numero != null && (
          <span className="inline-flex items-center gap-[3px] text-[11.5px] font-bold text-txt2">
            <IconeLot size={14} aria-hidden="true" />#{carte.numero}
          </span>
        )}
      </div>
      {/* Chaque carte a les mêmes lignes, à la même hauteur, quelles que soient ses données. */}
      <small className="truncate text-[12px] text-txt2" title={carte.sousTitre}>{carte.sousTitre || '\u00a0'}</small>
      <div className="flex min-h-[32px] items-center gap-2">
        <span className="inline-flex shrink-0 items-center gap-[5px] whitespace-nowrap rounded-full bg-[#E5E9DE] py-[3px] pl-[7px] pr-[9px] text-[12px] font-bold text-[#36412D] dark:bg-[#2A3326] dark:text-txt">
          <Hourglass size={13} aria-hidden="true" />{carte.jours}
        </span>
        {/* Un reste long passe sur deux lignes à côté du badge, sans pousser le reste de la carte. */}
        <span className="min-w-0 text-[12.5px] font-bold leading-[1.25] text-txt">Reste {carte.reste}</span>
      </div>
      <span className="flex min-w-0 items-center gap-1 text-[12px] text-txt2">
        <MapPin size={13} aria-hidden="true" className="shrink-0" /><span className="truncate">{carte.lieu}</span>
      </span>
      <small className="truncate text-[12px] text-txt2" title={carte.dernier ?? undefined}>{carte.dernier ?? '\u00a0'}</small>

      <div className="mt-auto">
      {aConfirmer ? (
        <div role="group" aria-label={`Confirmer la clôture du lot ${carte.numero}`} className="mt-1 rounded-[10px] bg-card-alt px-2.5 py-2">
          <p className="text-[12.5px] font-semibold leading-snug text-txt">{phraseCloture(carte, dateGeste)}</p>
          {erreur && <p role="alert" className="mt-1 text-[12.5px] font-semibold text-red">{erreur}</p>}
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            <button ref={renoncerRef} type="button" disabled={occupe} onClick={onRenoncer}className={`${BOUTON} ${bureau ? 'min-h-[38px]' : 'min-h-[42px]'} ${SECONDAIRE}`}>
              Annuler
            </button>
            <button type="button" disabled={occupe} onClick={() => onConfirmer(carte)} className={`${BOUTON} ${bureau ? 'min-h-[38px]' : 'min-h-[42px]'} ${PRINCIPAL}`}>
              Clôturer le lot
            </button>
          </div>
        </div>
      ) : ecriture && (
        <GestesDormant carte={carte} bureau={bureau} occupe={occupe} onMettreEnTerre={onMettreEnTerre} onCloturer={onCloturer} />
      )}
      </div>
    </article>
  )
}

/**
 * [CA2] Sans dormant, rien n'est rendu. `deplie` et `onBasculer` : le repli, gardé par la page.
 */
export default function BandeauDormants({
  cartes, definition, deplie, onBasculer, aConfirmer = null, enEvidence = null, ...carteProps
}) {
  if (!cartes.length) return null
  return (
    <section aria-label="Lots dormants" className="@container/dormants rounded-[14px] border-[1.5px] border-dashed border-[#8E9A82] bg-surface">
      <button
        type="button" onClick={onBasculer} aria-expanded={deplie}
        className="flex min-h-[54px] w-full items-center gap-2.5 rounded-[14px] px-3 py-[9px] text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand"
      >
        <span aria-hidden="true" className="grid h-9 w-9 shrink-0 place-items-center rounded-[10px] bg-[#E5E9DE] text-[#36412D] dark:bg-[#2A3326] dark:text-txt">
          <Hourglass size={19} />
        </span>
        <span className="min-w-0 flex-1">
          <b className="block text-[14px] text-txt">{titreBandeau(cartes.length)}</b>
          <small className="block text-[12px] text-txt2">{definition}</small>
        </span>
        <span className="inline-flex items-center gap-1 whitespace-nowrap text-[12.5px] font-bold text-brand-text">
          {deplie ? 'Masquer' : 'Afficher'}
          {deplie ? <ChevronUp size={16} aria-hidden="true" /> : <ChevronDown size={16} aria-hidden="true" />}
        </span>
      </button>
      {deplie && (
        <div className="grid grid-cols-1 gap-2 px-2.5 pb-2.5 @[600px]/dormants:grid-cols-2 @[900px]/dormants:grid-cols-3">
          {cartes.map((carte) => (
            <CarteDormant
              key={carte.cle} carte={carte}
              aConfirmer={aConfirmer === carte.cle} enEvidence={enEvidence === carte.cle}
              {...carteProps}
              erreur={aConfirmer === carte.cle ? carteProps.erreur : null}
            />
          ))}
        </div>
      )}
    </section>
  )
}
