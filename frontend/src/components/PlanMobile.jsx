// [US-329] Le Plan sur mobile. Refondu le 11/12/2026 (Impeccable, esquisse A « Ma parcelle d'abord ») :
// petit plan pour choisir, parcelle courante en grand, « à faire » marqué sur le rang, précédente/suivante.
// Les notes M1-M6 ci-dessous décrivent la version d'US-329 dont les pièces sont reprises.
//
// M1 bandeau « Au 23 novembre · fond … » (US-360 / CA2), M2 mini-plan (le dessin d'US-327 réduit, sans
// libellés, avec sa rose des vents), M3 « ? Légende ⌄ » repliable (US-352) et l'appui long,
// M4 « N à confirmer » / « N à libérer » (US-328), M5 les parcelles dans l'ordre du chemin, une
// ligne de 54 px par culture, M6 les pépinières et leurs lots. Pas de modification ici.
import { useEffect, useMemo, useRef, useState } from 'react'
import BoutonParcelle from './ui/BoutonParcelle'
import { ChevronLeft, ChevronRight, CircleHelp, Clock, Map as IconePlan, Maximize2, Sprout } from 'lucide-react'
import { ParcellePlan, RoseDesVents, ordreDArrivee } from './PlanDessin.jsx'
import PlanAgrandi from './PlanAgrandi.jsx'
import { LegendeCommune, IconeLot } from './ui'
import { IconeEtape } from './ui/EtapeCulture.jsx'
import { classesSegment, VARIANTE_PLEIN } from '../lib/etapes.js'
import {
  echelleMiniPlan, hauteurMaxMiniPlan, idCarteChemin, TEXTE_LOTS_PEPINIERE, TEXTE_A_FAIRE,
  aFaireParParcelle, culturesAFaire, parcelleDeDepart, voisinesDuChemin, grouperParRang,
} from '../lib/planMobile.js'
import { infobulleRang } from '../lib/planSocle.js'  // [US-360]

const FOCUS = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-brand'

/** M5 : une ligne de culture (≥ 54 px), ou un rang libre. */
export function LigneChemin({ ligne, onOuvrir }) {
  if (ligne.libre) {
    return (
      <li className="flex min-h-[54px] items-center gap-3 px-3 text-[13px] text-txt2" aria-label={ligne.nomAccessible}>
        <span className="w-8 shrink-0 text-[12px] font-bold">{ligne.rang}</span>
        <span aria-hidden="true" className="etape-libre h-[26px] w-[26px] shrink-0 rounded-[6px]" />
        <span>{ligne.nom}</span>
      </li>
    )
  }
  const barre = ligne.etape ? classesSegment(ligne.etape, ligne.variante || VARIANTE_PLEIN) : 'bg-card border border-border'
  return (
    <li>
      <button type="button" aria-label={ligne.nomAccessible} onClick={() => onOuvrir?.(ligne.selection)}
        className={`flex w-full min-h-[54px] items-center gap-3 px-3 py-1.5 text-left hover:bg-card-alt ${FOCUS}`}>
        <span className="w-8 shrink-0 text-[12px] font-bold text-txt2">{ligne.rang}</span>
        {/* [US-360 / CA3] Appui long sur la pastille : l'étape, sans ouvrir la fiche. */}
        <span aria-hidden="true" data-tip={infobulleRang({ nom: ligne.nom, etape: ligne.etape, prevu: ligne.prevu || ligne.aConfirmer })}
          className={`inline-flex h-[26px] w-[26px] shrink-0 items-center justify-center rounded-[6px] ${barre}`}>
          <IconeEtape etape={ligne.etape} taille={14} />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[14px] font-semibold text-txt">
            <span aria-hidden="true" className="mr-1">{ligne.emoji}</span>{ligne.nom}
          </span>
          {ligne.detail && <span className="block truncate text-[12px] text-txt2">{ligne.detail}</span>}
        </span>
        {ligne.aConfirmer && (
          <span aria-hidden="true"
            className="etape-pastille-texte shrink-0 rounded-full border border-dashed border-current px-2 py-0.5 text-[11px] font-bold">
            À confirmer
          </span>
        )}
      </button>
    </li>
  )
}

/** M5 / M6 : la carte d'une parcelle (ou d'une pépinière) dans le chemin. */
function CarteChemin({ parcelle, enEvidence, onOuvrir, onDetail, onLot, onPepiniere }) {
  return (
    <section id={idCarteChemin(parcelle.id)} tabIndex={-1} aria-label={`${parcelle.nom}, ${parcelle.sousTitre}`}
      className={`carte-chemin scroll-mt-3 overflow-hidden rounded-xl border border-border bg-card ${FOCUS}${enEvidence ? ' en-evidence' : ''}`}>
      <header className="flex items-center gap-2 border-b border-border px-3 py-2">
        <div className="min-w-0 flex-1">
          <h3 className="truncate text-[14.5px] font-bold text-txt">{parcelle.nom}</h3>
          <p className="text-[12px] text-txt2">
            {parcelle.sousTitre}{!parcelle.placee && ' · pas encore sur le plan'}
          </p>
        </div>
        {parcelle.pepiniere ? (
          <button type="button" onClick={() => onPepiniere?.()}
            className={`min-h-[44px] shrink-0 rounded-lg px-2 text-[12.5px] font-semibold text-brand-text hover:underline ${FOCUS}`}>
            Ma pépinière
          </button>
        ) : (
          <button type="button" onClick={() => onDetail?.(parcelle)} aria-label={`Détail de ${parcelle.nom}`}
            className={`inline-flex min-h-[44px] shrink-0 items-center gap-0.5 rounded-lg border border-border px-2.5 text-[12.5px] font-semibold text-txt hover:border-brand ${FOCUS}`}>
            Détail <ChevronRight size={14} aria-hidden="true" />
          </button>
        )}
      </header>
      {parcelle.pepiniere ? (
        <>
          {parcelle.lots.length > 0 ? (
            <ul className="divide-y divide-border">
              {parcelle.lots.map((lot) => (
                <li key={lot.cle}>
                  <button type="button" aria-label={lot.nomAccessible} onClick={() => onLot?.(lot)}
                    className={`flex w-full min-h-[54px] items-center gap-3 px-3 py-1.5 text-left hover:bg-card-alt ${FOCUS}`}>
                    <span className="inline-flex w-auto min-w-[24px] shrink-0 items-center gap-[3px] text-[12px] font-bold text-txt2"><IconeLot />{lot.numero != null ? lot.numero : '—'}</span>
                    <span aria-hidden="true" className="text-[18px] leading-none">{lot.emoji}</span>
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-[14px] font-semibold text-txt">
                        {lot.nom}{lot.variete && <span className="font-normal text-txt2"> {lot.variete}</span>}
                      </span>
                      {lot.detail && <span className="block truncate text-[12px] text-txt2">{lot.detail}</span>}
                    </span>
                    <ChevronRight size={16} aria-hidden="true" className="shrink-0 text-txt3" />
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="px-3 py-3 text-[12.5px] text-txt2">Aucun lot en cours.</p>
          )}
          <p className="flex items-center gap-1.5 border-t border-border px-3 py-2 text-[12px] text-txt2">
            <Sprout size={13} aria-hidden="true" />{TEXTE_LOTS_PEPINIERE}
          </p>
        </>
      ) : parcelle.lignes.length > 0 ? (
        <ul className="divide-y divide-border">
          {parcelle.lignes.map((l) => <LigneChemin key={l.cle} ligne={l} onOuvrir={onOuvrir} />)}
        </ul>
      ) : (
        <p className="px-3 py-3 text-[12.5px] text-txt2">Rien en place.</p>
      )}
    </section>
  )
}


const CLE_DERNIERE = 'plan-mobile-derniere-parcelle'
const lireDerniere = () => {
  try { const v = sessionStorage.getItem(CLE_DERNIERE); return v == null ? null : JSON.parse(v) } catch { return null }
}
const retenirDerniere = (id) => { try { sessionStorage.setItem(CLE_DERNIERE, JSON.stringify(id)) } catch { /* privé */ } }

/** Une culture (ou un reste libre) dans un rang. « À faire » : cadre d'encre épais + pastille pleine,
 * hors des couleurs d'étape pour rester lisible au soleil et sans la couleur (critique 12/12, F1). */
function OccupantRang({ ligne, aFaire, onOuvrir }) {
  if (ligne.libre) {
    return (
      <div className="etape-libre flex min-h-[44px] items-center rounded-[9px] px-2.5 text-[13.5px] text-txt2" aria-label={ligne.nomAccessible}>
        {ligne.nom}
      </div>
    )
  }
  // Sur une couleur d'étape, l'encre reste sombre dans les deux thèmes (même règle que --etape-*-t).
  const fond = ligne.etape ? `${classesSegment(ligne.etape, ligne.variante || VARIANTE_PLEIN)} text-[#2A3A1A]` : 'bg-card border border-border text-txt'
  const cadre = aFaire ? ' outline outline-[3px] outline-offset-[2px] outline-txt' : ''
  return (
    <button type="button" onClick={() => onOuvrir?.(ligne.selection)}
      aria-label={`${ligne.nomAccessible}${aFaire ? `, ${TEXTE_A_FAIRE}` : ''}`}
      data-tip={infobulleRang({ nom: ligne.nom, etape: ligne.etape, prevu: ligne.prevu || ligne.aConfirmer })}
      className={`relative flex w-full min-h-[48px] items-center gap-2.5 rounded-[9px] px-2.5 py-1.5 text-left ${fond}${cadre} ${FOCUS}`}>
      <span className="min-w-0 flex-1">
        <span className="block truncate text-[14px] font-semibold">
          <span aria-hidden="true" className="mr-1">{ligne.emoji}</span>{ligne.nom}
        </span>
        {ligne.detail && <span className="block truncate text-[12px]">{ligne.detail}</span>}
      </span>
      {aFaire && (
        <span aria-hidden="true" className="inline-flex shrink-0 items-center gap-1 rounded-full bg-[#2A3A1A] px-2 py-0.5 text-[12px] font-bold text-white">
          <Clock size={12} strokeWidth={2.5} />{TEXTE_A_FAIRE}
        </span>
      )}
    </button>
  )
}

/**
 * [Plan, 12/12] Les parcelles hors du plan : une ligne, des boutons francs pour les ouvrir, l'explication
 * à la demande (?). Partagé par l'ordinateur (avec « Placer ») et le téléphone (« à placer sur ordinateur »).
 */
export function HorsPlan({ parcelles, choisie = null, onChoisir, action = null, aide }) {
  const aideRef = useRef(null)
  // L'aide se referme au clic ailleurs et à Échap (focus rendu au « ? »).
  useEffect(() => {
    const fermer = (e) => {
      const d = aideRef.current
      if (!d?.open) return
      if (e.type === 'keydown' && e.key === 'Escape') { d.open = false; d.querySelector('summary')?.focus() }
      else if (e.type === 'pointerdown' && !d.contains(e.target)) d.open = false
    }
    document.addEventListener('pointerdown', fermer)
    document.addEventListener('keydown', fermer)
    return () => { document.removeEventListener('pointerdown', fermer); document.removeEventListener('keydown', fermer) }
  }, [])
  if (!parcelles?.length) return null
  const n = parcelles.length
  return (
    <section aria-labelledby="hors-plan-titre" data-hors-plan=""
      className="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-xl border border-brand/60 bg-brand-soft/40 px-3 py-2">
      <h2 id="hors-plan-titre" className="flex items-center gap-1.5 text-[13px] font-bold text-txt">
        Hors du plan<span className="text-txt2">· {n}</span>
      </h2>
      <details ref={aideRef} className="group relative">
        <summary aria-label="Pourquoi hors du plan ?"
          className={`grid h-8 w-8 cursor-pointer list-none place-items-center rounded-full text-txt2 hover:text-txt [&::-webkit-details-marker]:hidden ${FOCUS}`}>
          <CircleHelp size={16} aria-hidden="true" />
        </summary>
        <p className="absolute left-0 top-full z-30 mt-1 w-[260px] rounded-lg border border-border bg-card p-2.5 text-[12.5px] text-txt2 shadow-lg">
          {n > 1 ? 'Ces parcelles existent avec leurs cultures, mais leur place n’est pas encore dessinée.' : 'Cette parcelle existe avec ses cultures, mais sa place n’est pas encore dessinée.'} {aide}
        </p>
      </details>
      <ul className="flex flex-wrap gap-2" aria-label="Parcelles hors du plan">
        {parcelles.map((p) => {
          const active = p.id === choisie
          return (
            <li key={p.id}>
              <BoutonParcelle nom={p.nom} active={active} onClick={() => onChoisir?.(p.id)}
                aria-label={`Ouvrir ${p.nom}, hors du plan`} />
            </li>
          )
        })}
      </ul>
      {action && <div className="ml-auto">{action}</div>}
    </section>
  )
}

/** Un numéro de rang et ses occupants, empilés sous lui (critique 12/12, F3). */
function RangGroupe({ groupe, rang = 0, cles, onOuvrir }) {
  return (
    <li className="rang-lu flex items-start gap-2" style={{ '--rang': Math.min(rang, 8) }}>
      <span aria-hidden="true"
        className={`mt-3 grid h-6 w-6 shrink-0 place-items-center rounded-full text-[12px] font-bold ${groupe.numero ? 'bg-white/80 text-[#2A3A1A]' : 'invisible'}`}>
        {groupe.numero}
      </span>
      <div className="flex min-w-0 flex-1 flex-col gap-1.5">
        {groupe.lignes.map((l, i) => (
          <OccupantRang key={l.selection?.cle || `${l.nom}-${i}`} ligne={l}
            aFaire={Boolean(l.selection?.cle && cles.has(l.selection.cle))} onOuvrir={onOuvrir} />
        ))}
      </div>
    </li>
  )
}

/**
 * [Esquisse A, 11/12/2026] « Ma parcelle d'abord » : le plan en bandeau pour se repérer, la parcelle
 * courante en grand (nommée, rangs numérotés, « à faire » visible), puis la précédente / la suivante du chemin.
 * Le détail de ce qui est à faire s'ouvre en touchant le rang ; « Noter » reste le bouton central (contexte = parcelle). Toucher un rang ouvre sa fiche (panneau du bas).
 * `chemin` : `parcellesDuChemin(plan)` ; `taches` : `tachesDuPlan(plan)`.
 */
/**
 * La parcelle lue rang par rang : nom collant, rangs groupés par numéro, précédente / suivante.
 * Partagée par le chemin mobile et la colonne de droite du Plan sur ordinateur (porteur, 12/12).
 */
export function ParcelleLue({
  parcelle, cles, titre, precedente, suivante, onChoisir, onOuvrir, onDetail, onLot, onPepiniere,
  boutonPlan = null, idTitre = 'plan-mobile-titre',
}) {
  const groupes = !parcelle.pepiniere ? grouperParRang(parcelle.lignes) : []
  return (
      <section key={parcelle.id} id={idCarteChemin(parcelle.id)} aria-labelledby={idTitre} className="parcelle-lue flex flex-col gap-2.5">
        {/* Le nom reste en haut pendant qu'on lit les rangs (critique 12/12, F5). */}
        <header className="sticky top-0 z-10 -mx-1 flex items-end justify-between gap-2 bg-bg px-1 pb-1.5 pt-1">
          <div className="min-w-0">
            <h2 id={idTitre} ref={titre} tabIndex={-1}
              className="truncate font-serif text-[26px] font-bold leading-tight text-txt outline-none">{parcelle.nom}</h2>
            <p className="text-[12.5px] text-txt2">
              {parcelle.sousTitre}{!parcelle.placee && ' · pas encore sur le plan'}
            </p>
          </div>
          <div className="flex shrink-0 gap-1.5">
            {boutonPlan}
            {parcelle.pepiniere ? (
              <button type="button" onClick={() => onPepiniere?.()}
                className={`inline-flex min-h-[44px] items-center rounded-full border border-border bg-card px-3 text-[13px] font-semibold text-brand-text ${FOCUS}`}>
                Ma pépinière
              </button>
            ) : (
              <button type="button" onClick={() => onDetail?.(parcelle)} aria-label={`Détail de ${parcelle.nom}`}
                className={`inline-flex min-h-[44px] items-center gap-0.5 rounded-full border border-border bg-card px-3 text-[13px] font-semibold text-txt ${FOCUS}`}>
                Détail <ChevronRight size={14} aria-hidden="true" />
              </button>
            )}
          </div>
        </header>

        {parcelle.pepiniere ? (
          <CarteChemin parcelle={parcelle} enEvidence={false} onOuvrir={onOuvrir} onDetail={onDetail} onLot={onLot} onPepiniere={onPepiniere} />
        ) : groupes.length > 0 ? (
          <ul className="parcelle-etiquette flex flex-col gap-2 rounded-[14px] border-2 p-2" aria-label={`Rangs de ${parcelle.nom}`}>
            {groupes.map((g, i) => <RangGroupe key={g.numero || `seul-${i}`} rang={i} groupe={g} cles={cles} onOuvrir={onOuvrir} />)}
          </ul>
        ) : (
          <p className="rounded-xl border border-border bg-card px-3 py-3 text-[13px] text-txt2">Rien en place.</p>
        )}

        {/* Précédente / suivante restent à portée du pouce, au-dessus de la barre basse (F4). */}
        <nav aria-label="Parcourir le chemin" className="sticky bottom-0 z-10 -mx-1 flex justify-between gap-2 bg-bg px-1 pb-2 pt-1.5">
          {[{ p: precedente, sens: 'prec' }, { p: suivante, sens: 'suiv' }].map(({ p, sens }) => (
            p ? (
              <BoutonParcelle key={sens} nom={p.nom} onClick={() => onChoisir(p.id)} className="min-h-[44px] max-w-[48%]"
                aria-label={`${sens === 'prec' ? 'Parcelle précédente' : 'Parcelle suivante'} : ${p.nom}`}
                avant={sens === 'prec' ? <ChevronLeft size={15} aria-hidden="true" className="shrink-0" /> : undefined}
                apres={sens === 'suiv' ? <ChevronRight size={15} aria-hidden="true" className="shrink-0" /> : undefined} />
            ) : <span key={sens} />
          ))}
        </nav>
      </section>
  )
}

export default function PlanMobile({
  bandeau, rose = null, trouvees = null, formes, emprise, angle = 0, chemin, taches, largeur,
  onOuvrir, onDetail, onLot, onPepiniere, onParcelleCourante, annoncer, horsPlan = [],
}) {
  const [choisie, setChoisie] = useState(null)
  const [agrandi, setAgrandi] = useState(false)
  // Le petit plan est replié par défaut : il sert à voyager, pas à lire la parcelle (porteur, 12/12).
  const [planOuvert, setPlanOuvert] = useState(false)
  const titre = useRef(null)
  // [Arrivée du plan] Nouvelles formes (plan relu) : on rejoue l'arrivée en remontant le dessin.
  const compteur = useRef(0)
  const passage = useMemo(() => (compteur.current += 1), [formes])
  const ordres = useMemo(() => ordreDArrivee(formes), [formes])
  const hauteurEcran = typeof window !== 'undefined' ? window.innerHeight : 0
  const u = echelleMiniPlan(emprise, largeur, hauteurMaxMiniPlan(hauteurEcran))
  const visibles = useMemo(() => chemin.filter((p) => !trouvees || trouvees.has(p.id)), [chemin, trouvees])
  const aFaire = useMemo(() => aFaireParParcelle(taches), [taches])
  // La parcelle courante : celle choisie si elle est encore visible, sinon celle de départ.
  const idCourant = visibles.some((p) => p.id === choisie) ? choisie : parcelleDeDepart(visibles, aFaire, lireDerniere())
  const parcelle = visibles.find((p) => p.id === idCourant) || null
  const ici = (parcelle && aFaire.get(parcelle.id)) || []
  const cles = culturesAFaire(ici)
  const { precedente, suivante } = voisinesDuChemin(visibles, idCourant)
  // Le « Noter » central de la barre basse prend la parcelle affichée pour contexte (pas de second bouton).
  useEffect(() => { onParcelleCourante?.(parcelle) }, [parcelle?.id]) // eslint-disable-line react-hooks/exhaustive-deps

  // Changer de parcelle : la retenir, ramener son nom en haut, y porter le focus et l'annoncer.
  const choisir = (id) => {
    const p = visibles.find((x) => x.id === id)
    if (!p) return
    setChoisie(id)
    setPlanOuvert(false)
    retenirDerniere(id)
    const reduit = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    requestAnimationFrame(() => {
      titre.current?.scrollIntoView?.({ behavior: reduit ? 'auto' : 'smooth', block: 'nearest' })
      titre.current?.focus?.({ preventScroll: true })
    })
    const n = (aFaire.get(id) || []).length
    annoncer?.(`${p.nom} affichée${n ? `, ${n} ${TEXTE_A_FAIRE}` : ''}`)
  }
  const choisirDepuisAgrandi = (forme) => { setAgrandi(false); setTimeout(() => choisir(forme.id), 0) }

  const avecPlan = u > 0 && formes.length > 0

  return (
    <div className="flex min-w-0 flex-col gap-3">
      <HorsPlan parcelles={horsPlan.filter((p) => visibles.some((v) => v.id === p.id))} choisie={idCourant} onChoisir={choisir}
        aide="Le dessin se fait sur ordinateur." />
      <div className="min-w-0 text-[12.5px] text-txt2" data-bandeau-plan="">
        <b className="font-bold text-txt">{bandeau.date}</b>{bandeau.fond ? ` · ${bandeau.fond}` : ''}
        {bandeau.dimension && <span className="ml-2">{bandeau.dimension}</span>}
      </div>

      {/* Le petit plan, déplié à la demande : la parcelle courante y est surlignée, celles qui ont du
          « à faire » portent une marque ; toucher une parcelle la choisit et replie le plan. */}
      {avecPlan && planOuvert && (
        <div id="plan-mobile-mini" className="flex flex-col gap-2">
          <div className="relative mx-auto" style={{ width: emprise.longueur * u, maxWidth: '100%' }}>
            <div className="plan-cadre relative overflow-hidden rounded-xl" style={{ width: '100%', height: emprise.largeur * u }}>
              <div key={passage} className="plan-entre absolute inset-0" style={{ ...(angle ? { transform: `rotate(${angle}deg)` } : {}), '--n': Math.min(formes.length, 12) }}>
                {formes.filter((f) => f.actif).map((forme) => (
                  <ParcellePlan key={forme.id} forme={forme} u={u} mini ordre={Math.min(ordres.get(forme.id) ?? 0, 12)} parcelleChoisie={idCourant}
                    estompee={Boolean(trouvees) && !trouvees.has(forme.id)} onParcelle={(f) => choisir(f.id)} />
                ))}
                {formes.filter((f) => f.actif && (aFaire.get(f.id) || []).length > 0).map((f) => (
                  <span key={`af-${f.id}`} aria-hidden="true" data-marque-a-faire=""
                    className="pointer-events-none absolute z-20 grid h-[18px] w-[18px] place-items-center rounded-full bg-[#2A3A1A] text-white ring-2 ring-white"
                    style={{ left: f.x * u + f.w * u - 11, top: f.y * u - 7 }}>
                    <Clock size={11} strokeWidth={2.75} />
                  </span>
                ))}
              </div>
              <RoseDesVents rose={rose} petite />
            </div>
          </div>
          <button type="button" onClick={() => setAgrandi(true)} aria-label="Agrandir le plan"
            className={`inline-flex min-h-[44px] items-center justify-center gap-1.5 self-center rounded-full border border-border bg-card px-3.5 text-[13px] font-semibold text-txt ${FOCUS}`}>
            <Maximize2 size={15} aria-hidden="true" />Agrandir
          </button>
        </div>
      )}
      {agrandi && (
        <PlanAgrandi formes={formes} emprise={emprise} angle={angle}
          onChoisir={choisirDepuisAgrandi} onClose={() => setAgrandi(false)} />
      )}

      {!parcelle ? (
        <p className="rounded-xl border border-border bg-card px-3 py-3 text-[13px] text-txt2">Aucune parcelle à afficher.</p>
      ) : (
        <ParcelleLue parcelle={parcelle} cles={cles} titre={titre} precedente={precedente} suivante={suivante}
          onChoisir={choisir} onOuvrir={onOuvrir} onDetail={onDetail} onLot={onLot} onPepiniere={onPepiniere}
          boutonPlan={avecPlan && (
            <button type="button" onClick={() => setPlanOuvert((o) => !o)}
              aria-expanded={planOuvert} aria-controls="plan-mobile-mini" aria-label={planOuvert ? 'Replier le plan' : 'Voir le plan'}
              className={`inline-flex min-h-[44px] items-center gap-1 rounded-full border px-3 text-[13px] font-semibold ${planOuvert ? 'border-brand bg-brand text-white' : 'border-border bg-card text-txt'} ${FOCUS}`}>
              <IconePlan size={15} aria-hidden="true" />Plan
            </button>
          )} />
      )}

      <LegendeCommune sujet="un rang ou une pastille" />
    </div>
  )
}
