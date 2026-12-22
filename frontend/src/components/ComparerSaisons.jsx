// [US-370] « Comparer les saisons », ouvert depuis le cadre des kilos de la vue Saison (panneau partagé :
// panneau droit sur ordinateur, feuille sur mobile). La courbe des kilos par saison, puis, pour l'année
// choisie et la précédente, un tableau (en kg, ou en pièces et bottes) que l'on cherche, filtre et trie,
// regroupé par culture (`TableauParCulture`). Chaque variété ouvre sa carte bilan. En-tête commun des fiches. Il reprend « Récoltes par saison » (US-354).
import { useState, useEffect } from 'react'
import { HelpCircle, BarChart3 } from 'lucide-react'
import { api } from '../lib/api.js'
import { useFiches } from '../hooks/useFiches.jsx'
import { kgEnTexte } from '../lib/saisonVue.js'
import {
  NB_SAISONS_COURBE, FILTRES_PRESENCE, saisonsComparables, saisonAvant, courbeDesSaisons, tableauxDeComparaison,
  compterPresences, filtrerEtTrier,
} from '../lib/comparaisonSaisons.js'
import { MENTION_STATISTIQUES } from '../lib/stocksSocle.js'
import LoadingSkeleton from './LoadingSkeleton.jsx'
import ApiError from './ApiError.jsx'
import EnTeteDeFiche from './ui/EnTeteDeFiche.jsx'
import SearchField from './ui/SearchField.jsx'
import TableauParCulture from './TableauParCulture.jsx'

const L = 340
const H = 150

function Courbe({ courbe, annee, onChoisir }) {
  const { points, partMoyenne, moyenne } = courbe
  const x = (i) => (points.length > 1 ? 22 + (i * (L - 44)) / (points.length - 1) : L / 2)
  const y = (part) => H - 24 - part * (H - 44)
  const trace = points.map((p, i) => `${i ? 'L' : 'M'}${x(i)},${y(p.part)}`).join('')
  return (
    <svg viewBox={`0 0 ${L} ${H}`} className="mx-auto block w-full max-w-[420px]" role="group" aria-label={`Kilos récoltés par saison, moyenne ${kgEnTexte(moyenne)}`}>
      <path d={`${trace}L${x(points.length - 1)},${H - 24}L${x(0)},${H - 24}Z`} className="fill-due-bg" />
      <line x1="10" x2={L - 10} y1={y(partMoyenne)} y2={y(partMoyenne)} className="stroke-txt3" strokeWidth="1.5" strokeDasharray="5 4" />
      <path d={trace} fill="none" className="stroke-amber" strokeWidth="2.5" strokeLinejoin="round" />
      {points.map((p, i) => (
        <g
          key={p.annee} role="button" tabIndex={0} aria-pressed={p.annee === annee}
          aria-label={`Saison ${p.annee}, ${kgEnTexte(p.kg)}`}
          onClick={() => onChoisir(p.annee)}
          onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onChoisir(p.annee) } }}
          className="cursor-pointer focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand"
        >
          <circle cx={x(i)} cy={y(p.part)} r={p.annee === annee ? 7 : 4.5} className={`stroke-amber ${p.annee === annee ? 'fill-amber' : 'fill-card'}`} strokeWidth="2" />
          <text x={x(i)} y={H - 6} textAnchor="middle" fontSize="11" className="fill-txt2">{p.annee}</text>
          <rect x={x(i) - 20} y="0" width="40" height={H} fill="transparent" />
        </g>
      ))}
    </svg>
  )
}

const PILULE = 'h-8 rounded-[8px] px-2.5 text-[12px] font-semibold focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand'

function Segments({ libelle, options, actif, onChoisir }) {
  return (
    <div className="inline-flex flex-wrap gap-0.5 rounded-[10px] bg-card-alt p-0.5" role="group" aria-label={libelle}>
      {options.map(([v, texte]) => (
        <button key={String(v)} type="button" aria-pressed={actif === v} onClick={() => onChoisir(v)}
          className={`${PILULE} ${actif === v ? 'bg-card text-brand-text shadow-sm' : 'text-txt2'}`}>
          {texte}
        </button>
      ))}
    </div>
  )
}

// La hauteur de l'en-tête de la fiche (son titre tient sur une ou deux lignes) : les en-têtes du tableau
// se collent juste dessous.
function useHauteurDeLEnTete() {
  const [racine, setRacine] = useState(null)
  const [hauteur, setHauteur] = useState(0)
  useEffect(() => {
    const entete = racine?.querySelector('header')
    if (!entete) return undefined
    const mesurer = () => setHauteur(entete.offsetHeight)
    mesurer()
    const observateur = new ResizeObserver(mesurer)
    observateur.observe(entete)
    return () => observateur.disconnect()
  }, [racine])
  return [setRacine, hauteur]
}

export default function ComparerSaisons({ anneeInitiale, dateRef, potagerId }) {
  const { ouvrirBilan } = useFiches()
  const [racine, hauteurEnTete] = useHauteurDeLEnTete()
  const [annee, setAnnee] = useState(anneeInitiale)
  const [tout, setTout] = useState(false)
  const [saisons, setSaisons] = useState(null)
  const [lignes, setLignes] = useState(null)
  const [erreur, setErreur] = useState(null)
  const [essai, setEssai] = useState(0)
  const [unite, setUnite] = useState('kg')
  const [filtre, setFiltre] = useState('toutes')
  const [texte, setTexte] = useState('')
  const [tri, setTri] = useState({ colonne: 'courante', sens: 'desc' })

  useEffect(() => {
    let annule = false
    setErreur(null)
    api.saisons(dateRef, potagerId)
      .then((r) => { if (!annule) setSaisons(saisonsComparables(r?.saisons)) })
      .catch((e) => { if (!annule) setErreur(e.message) })
    return () => { annule = true }
  }, [dateRef, potagerId, essai])

  const choisie = saisons?.some((s) => s.saison === annee) ? annee : saisons?.[saisons.length - 1]?.saison ?? null
  const anneeAvant = saisons ? saisonAvant(saisons, choisie) : null

  useEffect(() => {
    if (choisie == null) return undefined
    let annule = false
    setLignes(null)
    Promise.all([choisie, anneeAvant].map((a) => (a == null ? null : api.saison(a, dateRef, potagerId))))
      .then(([c, p]) => {
        if (!annule) setLignes({ annee: choisie, courante: c?.synthese?.comparaison, avant: p?.synthese?.comparaison })
      })
      .catch((e) => { if (!annule) setErreur(e.message) })
    return () => { annule = true }
  }, [choisie, anneeAvant, dateRef, potagerId, essai])

  if (erreur) return <div className="p-4"><ApiError message={erreur} onRetry={() => setEssai((n) => n + 1)} /></div>
  if (!saisons) return <div className="p-4"><LoadingSkeleton lines={4} /></div>
  if (!saisons.length) return <div className="p-4 text-[13px] text-txt2">Aucune saison n’est encore notée.</div>

  const courbe = courbeDesSaisons(saisons, choisie, { tout })
  const tableaux = lignes?.annee === choisie
    ? tableauxDeComparaison(lignes.courante, lignes.avant, { annee: choisie, anneeAvant }) : null
  const ouvrir = (l) => ouvrirBilan({ annee: l.bilan.annee, id: l.bilan.id, culture: l.culture, variete: l.variete || null })

  // L'unité montrée : celle demandée, ou l'autre quand la demandée n'a aucune ligne.
  const uniteVue = tableaux && !tableaux[unite].length ? (unite === 'kg' ? 'autres' : 'kg') : unite
  const toutes = tableaux?.[uniteVue] ?? []
  const presences = compterPresences(toutes)
  const filtreVu = anneeAvant != null && presences[filtre] ? filtre : 'toutes'
  const lignesVues = filtrerEtTrier(toutes, { filtre: filtreVu, texte, ...tri })
  const trier = (colonne) => setTri((t) => (t.colonne === colonne
    ? { colonne, sens: t.sens === 'asc' ? 'desc' : 'asc' }
    : { colonne, sens: colonne === 'nom' ? 'asc' : 'desc' }))
  const LIBELLES = { toutes: 'Toutes', deux: 'Les 2 années', nouvelles: `Que ${choisie}`, absentes: `Que ${anneeAvant}` }

  return (
    <div ref={racine} className="@container/comparer px-4 pb-6 pt-0">
      <EnTeteDeFiche symbole={<BarChart3 size={30} className="text-brand-text" />} titre="Comparer les saisons" puces={['Récoltes par culture']} />

      <div className="mt-3">
        <Courbe courbe={courbe} annee={choisie} onChoisir={setAnnee} />
        <p className="flex flex-wrap items-baseline gap-x-2 text-[13px] text-txt2">
          <b className="font-serif text-[22px] text-txt">{kgEnTexte(courbe.kg)}</b>en {choisie}
          {courbe.ecart != null ? (
            <em className={`font-bold not-italic ${courbe.ecart >= 0 ? 'text-brand-text' : 'text-due-tx'}`}>
              {courbe.ecart >= 0 ? '▲' : '▼'} {Math.abs(courbe.ecart)} % <span className="font-normal text-txt2">comparé à {courbe.anneeAvant}</span>
            </em>
          ) : courbe.anneeAvant == null && <em className="text-txt3">première saison notée</em>}
        </p>
        {saisons.length > NB_SAISONS_COURBE && (
          <div className="mt-2 inline-flex gap-0.5 rounded-[10px] bg-card-alt p-0.5" role="group" aria-label="Période">
            {[[false, `${NB_SAISONS_COURBE} dernières saisons`], [true, `Tout (${saisons.length} saisons)`]].map(([v, libelle]) => (
              <button key={libelle} type="button" aria-pressed={tout === v} onClick={() => setTout(v)}
                className={`h-8 rounded-[8px] px-2.5 text-[12px] font-semibold ${tout === v ? 'bg-card text-brand-text shadow-sm' : 'text-txt2'}`}>
                {libelle}
              </button>
            ))}
          </div>
        )}
      </div>

      {anneeAvant == null ? (
        <p className="mt-3 flex items-center gap-1.5 rounded-[10px] bg-card-alt px-2.5 py-2 text-[12.5px] text-txt2">
          <HelpCircle size={15} aria-hidden="true" className="shrink-0" />
          {choisie} est votre première saison notée : pas de comparaison possible.
        </p>
      ) : (
        <p className="mt-3.5 text-[12.5px] font-bold text-txt">{choisie} comparé à {anneeAvant} · dépliez une culture, touchez une variété pour sa carte bilan</p>
      )}

      {!tableaux ? <LoadingSkeleton lines={4} /> : (
        <>
          <div className="mt-2.5 flex flex-col items-start gap-2">
            <SearchField value={texte} onChange={setTexte} placeholder="Culture ou variété" wide className="w-full" />
            {tableaux.kg.length > 0 && tableaux.autres.length > 0 && (
              <Segments libelle="Unité" actif={uniteVue} onChoisir={setUnite}
                options={[['kg', `En kg (${tableaux.kg.length})`], ['autres', `Pièces et bottes (${tableaux.autres.length})`]]} />
            )}
            {anneeAvant != null && (
              <Segments libelle="Présence" actif={filtreVu} onChoisir={setFiltre}
                options={FILTRES_PRESENCE.filter((f) => presences[f]).map((f) => [f, `${LIBELLES[f]} (${presences[f]})`])} />
            )}
          </div>
          <TableauParCulture lignes={lignesVues} annee={choisie} anneeAvant={anneeAvant} tri={tri} onTrier={trier} onOuvrir={ouvrir} texte={texte} haut={hauteurEnTete} />
        </>
      )}
      <p className="mt-3 text-[12px] text-txt2">{MENTION_STATISTIQUES}</p>
    </div>
  )
}
