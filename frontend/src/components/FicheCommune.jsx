import { useEffect, useRef, useState } from 'react'
import {
  X, Pencil, MapPin, Sprout, ShoppingBag, ShoppingBasket,
  Wheat, ChevronRight,
} from 'lucide-react'
import { api } from '../lib/api.js'
import { useFiches } from '../hooks/useFiches.jsx'
import { proposeLeBilan } from '../lib/accesBilan.js'
import { useDateRef } from '../context/AppContext.jsx'
import { usePotager } from '../context/PotagerContext.jsx'
import { useNavigation } from '../context/NavigationContext.jsx'
import { useCoquille } from '../context/CoquilleContext.jsx'
import { peutEnregistrer } from '../lib/gestes.js'
import { ouvrirGastonAvec, ouvrirGastonSur, publierSelection } from '../lib/contexteCompagnon.js'
import { sujetCulture } from '../lib/ouvertureGaston.js'  // [US-358]
import { origine, contexteNoter, nomEvenement, dateLisible, ETAT_A_VENIR } from '../lib/suiviCulture.js'
import {
  ONGLETS, ONGLET_SUIVI, ONGLET_REFERENCE, enteteDeFiche, emplacementDeFiche, etapeDeFiche, libelleDuBoutonNoter,
  friseDeFiche, carnetDeCulture, phraseOrigine, resoudreSelection, finDeFiche,
} from '../lib/ficheCommune.js'
import CarnetCulture, { kilosDe, kilosLisibles } from './CarnetCulture.jsx'
import { MOIS_COURTS } from '../lib/calendrierAnnee.js'
import LoadingSkeleton from './LoadingSkeleton.jsx'
import ApiError from './ApiError.jsx'
import ReferenceCulture from './ReferenceCulture.jsx'
import { Frise } from './SuiviCulture.jsx'
import { totalParUnite } from '../lib/suiviCulture.js'
import { PuceEtape, IconeLot } from './ui'
import EnTeteDeFiche from './ui/EnTeteDeFiche.jsx'

const FOCUS = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-brand'
const TITRE_BLOC = 'mb-2 mt-5 text-[11.5px] font-bold uppercase tracking-[.06em] text-txt2'
const PETIT_TITRE = 'block text-[11px] font-bold uppercase tracking-[.05em] text-txt2'
const BOUTON = `inline-flex min-h-[40px] items-center justify-center gap-1.5 rounded-full px-4 text-[13px] font-bold ${FOCUS}`
const BOUTON_PRINCIPAL = `${BOUTON} w-full min-h-[44px] bg-brand text-[14px] text-white shadow-[0_1px_2px_rgba(42,58,26,.25)] hover:bg-brand/90`
const BOUTON_SECOND = `${BOUTON} flex-1 border border-border bg-card text-txt hover:bg-card-alt`

/** « 23 nov. » depuis « 2026-11-23 » (ou aujourd'hui sans date). */
const dateCourte = (iso) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || ''))
  const d = m ? new Date(+m[1], +m[2] - 1, +m[3]) : new Date()
  return `${d.getDate()} ${MOIS_COURTS[d.getMonth()]}`
}

/** Une ligne du bloc « Où et d'où » : icône, intitulé, valeur, lien à droite (bouton s'il y a une action). */
function LigneIdentite({ Icone, intitule, valeur, precision, lien, onClick, pointille = false, teinte = 'text-txt2' }) {
  const corps = (
    <>
      <Icone size={18} aria-hidden="true" className={teinte} />
      <span className="min-w-0">
        <small className={PETIT_TITRE}>{intitule}</small>
        <b className="block text-[13.5px] font-semibold leading-snug text-txt">{valeur}</b>
        {precision && <span className="block text-[12px] text-txt2">{precision}</span>}
      </span>
      {lien ? <em className="whitespace-nowrap text-[12.5px] font-bold not-italic text-brand-text">{lien}</em> : <span />}
    </>
  )
  const classe = `grid w-full min-h-[52px] grid-cols-[22px_1fr_auto] items-center gap-2.5 px-3 py-2 text-left text-[13px] [&+&]:border-t [&+&]:border-[color:var(--bd2,var(--border))] ${pointille ? 'etape-libre' : ''}`
  return onClick
    ? <button type="button" onClick={onClick} className={`${classe} hover:bg-card-alt ${FOCUS}`}>{corps}</button>
    : <div className={classe}>{corps}</div>
}


/** Les étapes d'une culture sans étape notée : la frise est là, toute grisée (cas « à placer »). */
const ETAPES_SANS_SUIVI = ['plantee', 'croissance', 'en_recolte', 'terminee']
const friseGrisee = () => ETAPES_SANS_SUIVI.map((cle) => ({
  cle, nom: nomEvenement(cle), etat: ETAT_A_VENIR, date: '', variante: 'plein', aConfirmer: false,
}))

/**
 * [US-355 / CA1, CA2] La fiche commune d'une culture : la même ouverte depuis le Tableau de bord, le Plan, Cultures,
 * les Stocks et le Journal (feuille sur mobile, panneau droit sur ordinateur — le panneau partagé la porte).
 *
 * L'onglet **Suivi** reprend le suivi de culture (US-322) : la frise des étapes, le carnet de la culture
 * (`GET /historique` filtré) et l'origine. L'onglet **Référence** reprend la fiche culture (US-207).
 *
 * `selection` : `{ culture, variete?, parcelleId?, parcelle?, rang?, quantiteTexte?, origineTexte? }`. Sans
 * `parcelleId` la culture n'a pas encore de place : la fiche le dit, sans étape. Une lecture à la fois par onglet,
 * aucune règle recalculée ici : l'étape, « à confirmer » et le cumul récolté viennent du serveur.
 * `publier` : le Plan relaie la culture choisie à la barre basse « Noter » (US-325). `onVoirAuPlan` : le Plan ouvre
 * lui-même la parcelle ; `sansLienPlace` : le Plan affiche déjà le retour vers la parcelle ; ailleurs, « Voir au plan → » referme la fiche et ouvre le Plan sur la parcelle.
 */
/** [US-371 / CA3] « Voir le bilan » : le serveur dit la saison, le statut et les récoltes de la culture. */
function AccesAuBilan({ selection, suivi, dateRef, potagerId }) {
  const { ouvrirBilan } = useFiches()
  const serie = suivi?.serie_id ?? suivi?.etapes?.serie_id ?? selection.serieId
  const parcelle = selection.parcelleId ?? suivi?.parcelle_id
  const id = serie != null && parcelle != null ? `${serie}-${parcelle}` : null
  const [acces, setAcces] = useState(null)
  useEffect(() => {
    let annule = false
    setAcces(null)
    if (id) api.accesAuBilan(id, dateRef, potagerId).then((r) => { if (!annule) setAcces(r) }).catch(() => {})
    return () => { annule = true }
  }, [id, dateRef, potagerId])
  if (!proposeLeBilan(acces)) return null
  return (
    <button
      type="button"
      onClick={() => ouvrirBilan({ annee: acces.annee, id: acces.id, culture: selection.culture, variete: selection.variete })}
      className="mt-3 flex min-h-[54px] w-full items-center gap-2.5 rounded-[14px] border border-brand bg-brand-soft px-3 py-2 text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand"
    >
      <Wheat size={18} aria-hidden="true" className="shrink-0 text-brand-text" />
      <span className="min-w-0 flex-1">
        <b className="block text-[13.5px] text-brand-text">Voir le bilan</b>
        <small className="block text-[12px] text-txt2">Ce que la culture a donné cette saison</small>
      </span>
      <ChevronRight size={16} aria-hidden="true" className="shrink-0 text-txt2" />
    </button>
  )
}

export default function FicheCommune({ selection, onglet: ongletInitial = ONGLET_SUIVI, publier = false, onVoirAuPlan = null, onLot = null, onFermer = null, sansLienPlace = false }) {
  const { dateRef } = useDateRef()
  const { potagerId, potagerActif } = usePotager()
  const { aller } = useNavigation()
  const { fermerPanneau } = useCoquille()
  const role = potagerActif?.role

  const [onglet, setOnglet] = useState(ongletInitial)
  const [referenceOuverte, setReferenceOuverte] = useState(ongletInitial === ONGLET_REFERENCE)
  const [suivi, setSuivi] = useState(null)
  const [evenements, setEvenements] = useState(null)
  const [carnetEchoue, setCarnetEchoue] = useState(false)
  const [chargement, setChargement] = useState(true)
  const [erreur, setErreur] = useState(null)
  const titre = useRef(null)
  // `sel` : la culture une fois sa place résolue. Une fiche ouverte depuis le Journal ou les Stocks ne connaît pas la
  // parcelle (`parcelleId` absent) : on la cherche dans le plan, une lecture ; `null` dit « pas encore placée ».
  const [sel, setSel] = useState(selection)
  const aUnePlace = sel.parcelleId != null

  async function charger() {
    setChargement(true)
    setErreur(null)
    setCarnetEchoue(false)
    // [US-365 / CA2, CA4] Une culture de saison : UNE lecture rend son suivi et son carnet, sans rien chercher au plan.
    if (selection.serieId != null) {
      try {
        const s = await api.suiviCulture({ serieId: selection.serieId, parcelleId: selection.parcelleId, dateRef, potagerId })
        setSel({ ...selection, culture: s.culture, variete: s.variete, parcelleId: s.parcelle_id, parcelle: s.parcelle })
        setSuivi(s)
        setEvenements(s.carnet || [])
      } catch (e) {
        setErreur(e?.message || 'Lecture impossible')
      }
      setChargement(false)
      return
    }
    let cible = selection
    if (selection.parcelleId === undefined) {
      try {
        const plan = await api.plan(dateRef, potagerId)
        cible = { ...selection, ...(resoudreSelection(plan, selection) || { parcelleId: null }) }
      } catch {
        cible = { ...selection, parcelleId: null }
      }
    }
    setSel(cible)
    const place = cible.parcelleId != null
    const params = {
      culture: cible.culture, limit: 100,
      ...(cible.parcelle && { parcelle: cible.parcelle }),   // [US-365 / CA4] jamais les gestes d'une autre parcelle
      ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }),
    }
    const [s, h] = await Promise.allSettled([
      place
        ? api.suiviCulture({ parcelleId: cible.parcelleId, culture: cible.culture, variete: cible.variete, dateRef, potagerId })
        : Promise.resolve(null),
      api.historique(params),
    ])
    if (s.status === 'rejected') setErreur(s.reason?.message || 'Lecture impossible')
    setSuivi(s.status === 'fulfilled' ? s.value : null)
    setEvenements(h.status === 'fulfilled' ? (h.value?.evenements || []) : null)
    setCarnetEchoue(h.status === 'rejected')
    setChargement(false)
  }
  useEffect(() => { charger() }, [selection.serieId, selection.parcelleId, selection.culture, selection.variete, dateRef, potagerId])   // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (!chargement) titre.current?.focus() }, [chargement])

  // [US-325 / CA3] Le plan relaie la culture lue à la barre basse « Noter ».
  useEffect(() => {
    if (!publier || !suivi) return
    const contexte = contexteNoter(suivi)
    publierSelection({ ...contexte, rang: sel.rang ?? contexte.rang, ...(suivi.est_pepiniere && { pepiniere: true }) })
  }, [suivi])   // eslint-disable-line react-hooks/exhaustive-deps

  if (chargement) return <div className="p-4"><LoadingSkeleton lines={4} /></div>
  if (erreur) return <div className="p-4"><ApiError message={erreur} onRetry={charger} /></div>

  const t = enteteDeFiche(suivi, sel)
  const place = emplacementDeFiche(suivi, sel)
  const fin = finDeFiche(suivi)   // [US-365 / CA3]
  const courante = etapeDeFiche(suivi)
  const etapes = suivi ? friseDeFiche(suivi) : friseGrisee()
  // Le carnet d'une culture de saison est déjà le sien : aucun filtre de variété ne s'y ajoute.
  const carnet = carnetDeCulture(evenements || [], { variete: selection.serieId != null ? null : sel.variete })
  // Récolte cumulée : le total du serveur, le nombre et la dernière date lus dans le carnet ; masquée à zéro.
  const recoltes = carnet.filter((l) => l.type === 'recolte').sort((x, y) => String(y.iso).localeCompare(String(x.iso)))
  const totalServeur = totalParUnite(suivi) || (suivi?.recolte?.quantite ? `${String(suivi.recolte.quantite).replace('.', ',')} ${suivi.recolte.unite}` : null)
  const totalCarnet = recoltes.reduce((n, l) => n + kilosDe(l.titre), 0)
  const totalRecolte = totalServeur || (totalCarnet ? kilosLisibles(totalCarnet) : null)
  // L'étape franchie chaque mois (étapes notées seulement), pour les blocs du carnet.
  const etapesParMois = {}
  for (const x of suivi?.etapes?.etapes || []) {
    if (!x.date || x.statut === 'prevue' || x.statut === 'non_notee') continue
    const m = String(x.date).slice(0, 7)
    ;(etapesParMois[m] ||= []).push(x.code)
  }
  const orig = suivi ? origine(suivi) : null
  const texteOrigine = orig ? phraseOrigine(orig) : (sel.origineTexte || null)
  const ecrire = peutEnregistrer(role)

  const voirAuPlan = onVoirAuPlan || (() => {
    fermerPanneau()
    aller('plan', aUnePlace ? { parcelle: sel.parcelleId } : undefined)
  })
  const ouvrirLot = onLot || ((numero) => { fermerPanneau(); aller('pepiniere', { onglet: 'parcours', lot: String(numero) }) })
  const voirLeJournal = (iso) => { fermerPanneau(); aller('journal', { culture: sel.culture, ...(iso ? { date: iso } : {}) }) }
  const noter = () => {
    if (suivi) ouvrirGastonAvec({ ...contexteNoter(suivi), rang: sel.rang ?? contexteNoter(suivi).rang })
    else ouvrirGastonSur({ sujet: sujetCulture(sel.culture, sel.variete) })   // [US-358] sans place : la culture, affichée
  }
  const choisir = (id) => {
    setOnglet(id)
    if (id === ONGLET_REFERENCE) setReferenceOuverte(true)
  }

  return (
    <article aria-label={`Fiche : ${t.titre}${sel.variete ? ` ${sel.variete}` : ''}`} className="relative px-4 pb-6 pt-0 text-txt">
      {onFermer && (
        <div className="sticky top-0 z-30 h-0">
          <button
            type="button" onClick={onFermer} aria-label="Fermer la fiche"
            className={`absolute -right-1 top-3 grid h-9 w-9 place-items-center rounded-full bg-card-alt text-txt2 ${FOCUS}`}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>
      )}
      {/* En-tête, l'étiquette de la culture : vignette ronde de 64 px cerclée de vert, nom en Lora 30 px, variété et quantité en puces */}
      <EnTeteDeFiche symbole={t.emoji} titre={t.titre} titreRef={titre} puces={t.sousTitre ? t.sousTitre.split(' · ') : []} fermable={!!onFermer} />

      {/* Où et d'où : l'emplacement (→ Plan) et l'origine (→ fiche du lot s'il y en a un). */}
      <div className="mt-3.5 overflow-hidden rounded-[14px] border border-border bg-card">
        {fin
          ? <LigneIdentite Icone={MapPin} intitule="Emplacement" valeur={fin.texte} precision={fin.parcelle} lien={place.place ? place.lien : null} onClick={place.place ? voirAuPlan : null} />
          : place.place
          ? <LigneIdentite Icone={MapPin} intitule="Emplacement" valeur={place.texte} lien={place.lien} onClick={voirAuPlan} />
          : <LigneIdentite Icone={MapPin} intitule="Emplacement" valeur="Pas encore placé" lien="Placer →" onClick={voirAuPlan} pointille />}
        {orig?.lots?.length ? orig.lots.map((l) => (
          <LigneIdentite
            key={l.numeroLot} Icone={IconeLot} teinte="text-[color:var(--parcelle-pep-t)]"
            intitule="Origine" valeur={l.titre} precision={l.precision}
            lien="Voir le lot →" onClick={() => ouvrirLot(l.numeroLot)} />
        )) : (orig || texteOrigine) && (
          <LigneIdentite
            Icone={orig?.type === 'pepiniere' ? IconeLot : orig?.type === 'achat' ? ShoppingBag : Sprout}
            teinte={orig?.type === 'pepiniere' ? 'text-[color:var(--parcelle-pep-t)]' : 'text-txt2'}
            intitule="Origine" valeur={orig ? orig.titre : texteOrigine} precision={orig?.type === 'pepiniere' ? (suivi?.origine?.date_semis ? `semé le ${dateLisible(suivi.origine.date_semis)}` : null) : (orig?.detail || null)}
            lien={orig?.numeroLot != null ? 'Voir le lot →' : null}
            onClick={orig?.numeroLot != null ? () => ouvrirLot(orig.numeroLot) : null} />
        )}
      </div>

      {/* Statut à date : l'étape et depuis quand (ou son échéance). */}
      <div className="mt-3.5">
        <small className={`${PETIT_TITRE} mb-1.5`}>Au {dateCourte(dateRef)}</small>
        <div className="flex flex-wrap items-center gap-2 text-[13px] text-txt2">
          {courante.aucune ? (
            <>
              <span className="inline-flex items-center rounded-full bg-card-alt px-2.5 py-0.5 text-[11.5px] font-semibold text-txt2">{courante.texte}</span>
              <span>{courante.precision}</span>
            </>
          ) : (
            <>
              <PuceEtape etape={courante.cle} prevue={courante.prevue} />
              <span className={courante.due ? 'font-semibold text-due-tx' : ''}>{courante.texte}</span>
            </>
          )}
        </div>

        {/* Récolte cumulée : le total en gros, le nombre de récoltes et la dernière date. */}
        {totalRecolte && (
          <div className="mt-2.5 flex items-center gap-2.5 rounded-xl bg-[color:var(--recolte-fond,#FEF3E6)] px-3 py-2.5">
            <ShoppingBasket size={22} aria-hidden="true" className="shrink-0 text-[#9A5B12]" />
            <b className="text-[20px] font-bold leading-none text-txt">{totalRecolte}</b>
            <span className="text-[12.5px] leading-snug text-txt2">
              récoltés{recoltes.length > 0 && <> en <strong className="font-semibold text-txt">{recoltes.length} récolte{recoltes.length > 1 ? 's' : ''}</strong><br />dernière le {dateCourte(recoltes[0].iso)}</>}
            </span>
          </div>
        )}
      </div>

      {/* Actions : une principale selon le statut, deux au plus à côté ; toutes ouvrent Gaston, sauf « Placer ». */}
      {ecrire && (!fin || fin.aLiberer) && (() => {
        const placer = !place.place
        const termine = courante.cle === 'terminee'
        const enRecolte = courante.cle === 'en_recolte'
        const [principale, secondes] = placer ? [['Placer sur le plan', voirAuPlan, MapPin], ['Noter']]
          : courante.due ? [[libelleDuBoutonNoter(suivi), noter, Pencil], ['Autre note']]
          : enRecolte ? [['Noter une récolte', noter, ShoppingBasket], ['Autre geste', 'Fin de culture']]
          : termine ? [['Libérer le rang', noter, Sprout], ['Noter']]
          : [['Noter', noter, Pencil], []]
        const [libelle, action, Icone] = principale
        return (
          <div className="mt-3.5 flex flex-col gap-2">
            <button type="button" onClick={action} className={BOUTON_PRINCIPAL}><Icone size={16} aria-hidden="true" />{libelle}</button>
            {secondes.length > 0 && (
              <div className="flex gap-2">
                {secondes.map((l) => <button key={l} type="button" onClick={noter} className={BOUTON_SECOND}>{l}</button>)}
              </div>
            )}
          </div>
        )
      })()}

      {/* [US-371 / CA3] Une culture terminée, à clore ou déjà récoltée ouvre sa carte bilan. */}
      <AccesAuBilan selection={selection} suivi={suivi} dateRef={dateRef} potagerId={potagerId} />

      {/* Suivi / Référence : deux onglets soulignés, l'actif porte le trait vert. */}
      <div role="tablist" aria-label="Fiche" className="mt-4 flex gap-[3px] rounded-xl bg-card-alt p-[3px]">
        {ONGLETS.map((o) => (
          <button
            key={o.id} type="button" role="tab" id={`fiche-onglet-${o.id}`} aria-selected={onglet === o.id}
            aria-controls={`fiche-corps-${o.id}`} onClick={() => choisir(o.id)}
            className={`min-h-[38px] flex-1 rounded-[10px] text-[13px] font-semibold ${FOCUS} ${onglet === o.id ? 'bg-surface text-txt shadow-card' : 'text-txt2'}`}
          >
            {o.label}
          </button>
        ))}
      </div>

      <div role="tabpanel" id={`fiche-corps-${ONGLET_SUIVI}`} aria-labelledby={`fiche-onglet-${ONGLET_SUIVI}`} hidden={onglet !== ONGLET_SUIVI}>
        <h3 className={TITRE_BLOC}>Étapes</h3>
        <Frise etapes={etapes} />

        <CarnetCulture lignes={carnetEchoue ? [] : carnet} etapesParMois={etapesParMois} echoue={carnetEchoue} onReessayer={charger}
          onOuvrir={voirLeJournal} classeTitre={TITRE_BLOC} />
      </div>

      {referenceOuverte && (
        <div role="tabpanel" id={`fiche-corps-${ONGLET_REFERENCE}`} aria-labelledby={`fiche-onglet-${ONGLET_REFERENCE}`} hidden={onglet !== ONGLET_REFERENCE} className="mt-4">
          <ReferenceCulture
            key={`${sel.culture}-${sel.variete || ''}`}
            culture={sel.culture} varieteInitiale={sel.variete || ''} dateRef={dateRef} potagerId={potagerId}
            parcelleId={sel.parcelleId ?? null} ecran="cultures"
            onOuvrirLot={ouvrirLot}
          />
        </div>
      )}
    </article>
  )
}
